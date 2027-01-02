"""Black-box workflow: deferred color/depth and two upstream Metal triage cases."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
CLI = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tools/metal.py"

frame = {
    "schema_version": 1, "queue": "MTLCommandQueue",
    "resources": [{"id": rid, "storage": "private", "samples": 1} for rid in ["albedo", "depth"]],
    "passes": [
        {"id": "gbuffer", "writes": ["albedo", "depth"], "store": "store", "stores": {"depth": "dontCare"}},
        {"id": "fog", "reads": ["albedo", "depth"]},
    ],
}

def check(name, cmd, arg, code, predicate):
    proc = subprocess.run([sys.executable, str(CLI), cmd, arg], capture_output=True, text=True)
    row = json.loads(proc.stdout)
    ok = proc.returncode == code and predicate(row)
    print(f"{'PASS' if ok else 'MISS'} {name}: {row['status']} rc={proc.returncode}")
    return ok

def replay(name, override, code, assertion):
    f = copy.deepcopy(frame)
    override(f)
    with tempfile.TemporaryDirectory() as d:
        file = Path(d) / "scene.json"
        file.write_text(json.dumps(f))
        return check(name, "graph", str(file), code, assertion)

results = []
def only_depth(r):
    return r.get("violations") == [{"rule": "R25", "edge": ["gbuffer", "depth", "fog"]}]

results.append(replay("discarded depth read by fog", lambda f: None, 1, only_depth))
results.append(replay("color-only composition", lambda f: f["passes"][1].update(reads=["albedo"]), 0, lambda r: not r["violations"]))
results.append(replay("all attachments retained", lambda f: f["passes"][0]["stores"].update(depth="store"), 0, lambda r: not r["violations"]))
results.append(replay("legacy uniform store", lambda f: f["passes"][0].pop("stores"), 0, lambda r: r["edges"] == [["gbuffer", "albedo", "fog"], ["gbuffer", "depth", "fog"]]))
results.append(replay("last producer wins", lambda f: f["passes"].insert(1, {"id": "prepass", "writes": ["depth"], "store": "store"}), 0, lambda r: ["prepass", "depth", "fog"] in r["edges"]))
def partial(f):
    f["passes"][0].pop("store")
    f["passes"][0]["stores"] = {"depth": "store"}
results.append(replay("undeclared color action", partial, 3, lambda r: any("albedo" in s for s in r["unknowns"])))
results.append(replay("misspelled attachment id", lambda f: f["passes"][0].update(stores={"deph":"store"}), 2, lambda r: True))
results.append(replay("MSAA requires resolve evidence", lambda f: f["resources"][1].update(samples=4), 3, lambda r: not r["violations"]))
for query, pattern in [("Metal SDL zero pitch sprite tint", "constant-vertex"), ("Metal cube array Y faces mirrored during blit", "cube-blit")]:
    results.append(check(query, "route", query, 0, lambda r: pattern in r.get("case_ids", [])))
results.append(check("unrelated backend", "route", "Vulkan zero pitch sprites", 3, lambda r: r.get("intent") == "outside"))
print(f"{sum(results)}/{len(results)} matched; host CLI only")
sys.exit(not all(results))
