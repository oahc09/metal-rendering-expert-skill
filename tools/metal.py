#!/usr/bin/env python3
"""Metal PR01 offline checks (stdlib only, no driver or SDK calls)."""
import argparse
import json
import platform
import re
import shutil
import sys
sys.dont_write_bytecode = True
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODES = {"PASS": 0, "FAIL": 1, "INVALID": 2, "UNKNOWN": 3, "ERROR": 4}


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def result(status, message, *, rules=(), refs=(), unknown=(), next_check="", **extra):
    return dict(schema_version=1, status=status, message=message, rule_ids=list(rules),
                evidence_refs=list(refs), unknowns=list(unknown), next_check=next_check, **extra)


def route(query):
    q = query.casefold()
    metal_context = re.search(r"metal|\bmtl\w*|\bmsl\b|apple gpu", q)
    other = re.search(r"vulkan|opengl|gles|direct3d|d3d12|webgpu|wgsl", q)
    depth = ("深度" in q and "后处理" in q) or ("depth" in q and "post" in q)
    if not metal_context and (other or not depth):
        return result("UNKNOWN", "No Metal context", unknown=["target backend"], intent="outside", mode="advice")
    case = None
    if "sdl" in q and re.search(r"zero pitch|pitch\s*[:=]?\s*0\b|零步长", q):
        case = "constant-vertex"
    elif ("cube" in q or "立方" in q) and ("blit" in q or "拷贝" in q) and (
            "y face" in q or "y 面" in q or "y面" in q):
        case = "cube-blit"
    case_ref = "patterns/sdl-metal.md#" + case if case else None
    for intent, module, terms in read(ROOT / "rules/routes.json"):
        if any(t in q for t in terms):
            supplements = ["M05", "M06"] if intent == "diagnosis" and depth else []
            return result("PASS", "Static route", refs=["rules/routes.json"] + ([case_ref] if case_ref else []), intent=intent,
                          modules=[module] + supplements, mode="advice", **({"case_ids": [case]} if case else {}),
                          next_check="Identify actual queue, platform, affected object and available evidence.")
    if case:
        return result("PASS", "Known backend diagnostic case", refs=[case_ref], intent="diagnosis",
                      modules=["M07"], case_ids=[case], mode="advice",
                      next_check="Run the named case controls before attributing the symptom to this cause.")
    if re.fullmatch(r"MTL\w+(?:\.\w+)?", query):
        return result("PASS", "Check exact API name", intent="api", modules=["M01"], mode="advice",
                      refs=["rules/routes.json"])
    return result("UNKNOWN", "No matching intent", unknown=["intent"], intent="unknown", mode="advice")


def api(query):
    db = read(ROOT / "registry/api-index.json")
    for symbol in db["symbols"]:
        if query == symbol["objc"] or query == symbol["swift"]:
            return result("PASS", symbol["meaning"], refs=[symbol["url"]], snapshot=db["snapshot"],
                          evidence_level=db["kind"], symbol=symbol, unknown=["target SDK", "device support"],
                          next_check="Check deployment target, target SDK headers and actual device.")
    return result("UNKNOWN", "Name not in the verified offline snapshot; do not generate a declaration.",
                  rules=["R01"], snapshot=db["snapshot"], unknown=[query], next_check="Inspect target SDK declaration.")


def graph(frame):
    if not isinstance(frame, dict) or type(frame.get("schema_version")) is not int or frame["schema_version"] != 1:
        raise ValueError("frame schema_version must be integer 1")
    resources, passes = frame.get("resources"), frame.get("passes")
    if not isinstance(resources, list) or not isinstance(passes, list) or not passes:
        raise ValueError("resources and nonempty passes must be arrays")
    def table(rows):
        out = {}
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"] or row["id"] in out:
                raise ValueError("invalid or duplicate id")
            out[row["id"]] = row
        return out
    rtab, ptab = table(resources), table(passes)
    for p in passes:
        for key in ("reads","writes"):
            ids=p.get(key, [])
            if not isinstance(ids,list) or not all(isinstance(x,str) and x in rtab for x in ids):
                raise ValueError("unknown resource or malformed " + key)
        if "stores" in p:
            stores = p["stores"]
            if not isinstance(stores, dict) or not all(
                    rid in p.get("writes", []) and isinstance(action, str)
                    for rid, action in stores.items()):
                raise ValueError("stores must map written attachment IDs to string actions")
    if frame.get("queue") != "MTLCommandQueue":
        return result("UNKNOWN", "This checker only covers ordered legacy single-queue input.",
                      unknown=["queue semantics"], next_check="Capture actual dependencies.")
    last, edges, violations, missing = {}, [], [], set()
    for pid, p in ptab.items():
        for rid in p.get("reads", []):
            if rid not in last:
                missing.add("prior producer: " + rid)
                continue
            prev = last[rid]
            edge = [prev["id"], rid, pid]
            edges.append(edge)
            r = rtab[rid]
            if r.get("samples") != 1 or type(r.get("samples")) is not int:
                missing.add("single-sample attachment required: " + rid)
                continue
            if r.get("storage") == "memoryless":
                violations.append({"rule":"R07","edge":edge})
            elif r.get("storage") not in ("private","shared","managed"):
                missing.add("storage: " + rid)
            action = prev.get("stores", {}).get(rid, prev.get("store"))
            if action == "dontCare":
                violations.append({"rule":"R25","edge":edge})
            elif action != "store":
                missing.add("store or resolve semantics: " + prev["id"] + "/" + rid)
        for rid in p.get("writes", []):
            last[rid] = p
    flags = sorted(set(v["rule"] for v in violations))
    return result("FAIL" if flags else "UNKNOWN" if missing else "PASS",
                  "Static attachment persistence only; not a frame or hardware verdict.",
                  rules=flags, refs=["registry/api-index.json"], unknown=sorted(missing),
                  next_check="Check usage, format compatibility, bindings, lifetime and actual dependencies before device validation.",
                  edges=edges, violations=violations, evidence_level="STATIC", runtime="NOT_RUN")


def run(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=("route","api","graph","doctor","validate","report","capability","abi","bandwidth","advise","submission"))
    ap.add_argument("input", nargs="?")
    ap.add_argument("--text", action="store_true")
    args = ap.parse_args(argv)
    try:
        if (args.input is None) != (args.command == "doctor"):
            raise ValueError("route/api/graph require one input; doctor takes none")
        if args.command=="submission":
            from frame_ring import replay
            try:
                status,issues,stats,missing=replay(read(args.input))
            except OSError as exc:
                raise ValueError(str(exc)) from exc
            obj=result(status,"Host trace ownership and state replay only, not command buffer execution.",
                       rules=["R08"] if issues and issues[0]["reason"] in ("slot still owned","unexpected slot generation","shutdown needs drained owner slots","no matching slot owner","completion must name a submitted slot") else [], refs=["https://developer.apple.com/documentation/metal/synchronizing-cpu-and-gpu-work"],
                       issues=issues,stats=stats,unknown=missing,evidence_level="REPLAY",runtime="NOT_RUN",
                       next_check="Independently associate actual command-buffer callbacks with the frame owner on the target device.")
        elif args.command=="advise":
            from advise import assess
            try:
                summary,missing,recommendation=assess(read(args.input))
            except OSError as exc:
                raise ValueError(str(exc)) from exc
            obj=result("UNKNOWN" if missing else "PASS","Paired sample arithmetic only; no independent device/quality verification.",
                       refs=["acceptance/pr01-gates.json"],unknown=missing,summary=summary,
                       recommendation=recommendation,evidence_level="REPLAY",adoption_eligible=False,runtime="NOT_RUN",
                       next_check="Verify raw timestamps, settings, capture identity and visual reference. Do not infer power or GPU performance from synthetic input.")
        elif args.command in ("abi","bandwidth"):
            try:
                data=read(args.input)
            except OSError as exc:
                raise ValueError(str(exc)) from exc
            if args.command=="abi":
                from msl.abi import analyze
                status,layout,missing,issues=analyze(data)
                obj=result(status,"Standard MSL layout compared to supplied host layout; no shader compilation.",
                           rules=["R10"] if issues else [],refs=["https://developer.apple.com/metal/Metal-Shading-Language-Specification.pdf"],
                           unknown=missing,layout=layout,issues=issues,evidence_level="STATIC",runtime="NOT_RUN",
                           next_check="Use actual Apple target SDK and compiler to confirm layout; do not substitute host arithmetic for target acceptance.")
            else:
                from bandwidth import estimate
                rows,total,second,unknown=estimate(data)
                obj=result("UNKNOWN" if unknown else "PASS","Logical uncompressed traffic for supplied transfer counts.",
                           refs=["https://developer.apple.com/videos/play/wwdc2020/10632/"],unknown=unknown,
                           attachment_bytes_per_frame=rows,bytes_per_frame=total,bytes_per_second=second,
                           measured_dram_bytes_per_second=None,evidence_level="CALCULATED",runtime="NOT_RUN",
                           next_check="Measure actual Apple counters using fixed workload and quality before any performance claim.")
        elif args.command == "capability":
            from capability import decide
            try:
                status,failed,unknown=decide(read(args.input))
            except OSError as exc:
                raise ValueError(str(exc)) from exc
            obj=result(status,"Offline replay of supplied device facts, not a device test.",
                       rules=(["R02"] if status!="PASS" else []), refs=["registry/api-index.json"],
                       unknown=unknown, failed_conditions=failed, evidence_level="REPLAY", runtime="NOT_RUN",
                       fallback="Use a compatible persistent depth attachment; separately verify its format and lifetime.",
                       next_check="Verify SDK, OS, GPU family, requested sample count and actual allocation on the same device.")
        elif args.command in ("validate","report"):
            from receipt import inspect_set
            try:
                f=Path(args.input)
                index=read(f)
                if not isinstance(index,dict):raise ValueError("index must be an object")
                index["_root"]=str(f.resolve().parent)
                issues, count=inspect_set(index)
            except OSError as exc:
                raise ValueError(str(exc)) from exc
            obj=result("FAIL" if issues else "PASS","Receipt integrity only; provenance fields are declarations, not proof of a physical run.",
                       rules=["R30"] if issues else [], refs=[f.name], issues=issues, unique_runs=count,
                       runtime="NOT_RUN", release_eligible=False, next_check="Independently verify hardware provenance and inspect artifacts.")
        elif args.command == "graph":
            try:
                frame=read(args.input)
            except OSError as exc:
                raise ValueError(str(exc)) from exc
            obj=graph(frame)
        elif args.command == "doctor":
            obj=result("UNKNOWN","Tool discovery is not device acceptance.", unknown=["device runtime"],
                       host=platform.system(), xcrun_on_path=bool(shutil.which("xcrun")), runtime="NOT_RUN",
                       next_check="Compile using the target Apple SDK; independently query a real MTLDevice.")
        else:
            obj=(route if args.command == "route" else api)(args.input)
    except (UnicodeError, ValueError) as exc:
        obj=result("INVALID", str(exc))
    except OSError as exc:
        obj=result("ERROR", "Offline package dependency missing: " + str(exc))
    print("\n".join(k+": "+json.dumps(v, ensure_ascii=False) for k,v in obj.items()) if args.text
          else json.dumps(obj, ensure_ascii=False))
    return CODES[obj["status"]]


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
