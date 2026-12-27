"""Host-only evidence-integrity checker. A valid receipt is not a signed or independently observed run."""
import hashlib
import json
import re
from pathlib import Path


def inspect_set(bundle):
    if not isinstance(bundle,dict) or bundle.get("schema_version") != 1 or type(bundle.get("schema_version")) is not int:
        raise ValueError("invalid receipt index version")
    root=Path(bundle["_root"]).resolve()
    expected=bundle.get("expected")
    if not isinstance(expected,dict):
        raise ValueError("missing expected pin set")
    for field,n in (("skill_commit",40),("tests_commit",40),("package_sha256",64)):
        if not isinstance(expected.get(field),str) or not re.fullmatch(r"[0-9a-f]{%d}"%n,expected[field]):
            raise ValueError("missing exact "+field)
    if expected.get("suite") not in ("host","runtime"):
        raise ValueError("expected suite required")
    indexes=bundle.get("receipts")
    if not isinstance(indexes,list) or not indexes:
        raise ValueError("expected receipt list")
    def asset(base, rel):
        if not isinstance(rel,str) or not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise ValueError("artifacts must be local relative paths")
        full=(base/rel).resolve()
        if base.resolve() not in full.parents:
            raise ValueError("artifact is not a child of the receipt directory")
        return full
    issues=[];seen=set()
    for path in indexes:
        receipt=asset(root,path)
        if not receipt.is_file():
            issues.append("missing receipt");continue
        m=json.loads(receipt.read_text(encoding="utf-8"))
        if not isinstance(m,dict):
            raise ValueError("receipt must be an object")
        run=m.get("run_id")
        if not isinstance(run,str) or not run.strip():
            issues.append("missing run_id")
        elif run in seen:
            issues.append("duplicate run_id: "+run)
        else:
            seen.add(run)
        if any(m.get(k)!=expected[k] for k in ("skill_commit","tests_commit","package_sha256")):
            issues.append("revision mismatch")
        if m.get("status")!="PASS":
            issues.append("nonpassing receipt")
        suite=m.get("suite")
        if suite!=expected["suite"]:
            issues.append("requested suite mismatch")
        if suite not in ("host","runtime"):
            issues.append("unsupported suite");continue
        if suite=="runtime" and (m.get("device_kind")!="physical" or m.get("backend") not in ("Metal","Metal4")):
            issues.append("runtime lacks physical Metal device provenance")
        artifacts=m.get("artifacts")
        if not isinstance(artifacts,list):
            raise ValueError("artifacts must be an array")
        required={"run-log"} if suite=="host" else {"run-log","reference-image","actual-image","diff-image","numeric-diff","device-probe"}
        roles=set();paths=set()
        for a in artifacts:
            if not isinstance(a,dict) or not isinstance(a.get("role"),str):raise ValueError("malformed artifact")
            full=asset(receipt.parent,a.get("path"))
            if full in paths or a["role"] in roles:issues.append("duplicate artifact path or role")
            roles.add(a["role"]);paths.add(full)
            if not full.is_file() or full.stat().st_size==0:
                issues.append("missing or empty artifact: "+a["role"]);continue
            with full.open("rb") as f:
                digest=hashlib.sha256()
                for piece in iter(lambda:f.read(131072),b""):digest.update(piece)
            if a.get("sha256")!=digest.hexdigest():issues.append("artifact digest mismatch")
        if not required<=roles:issues.append("missing roles: "+",".join(sorted(required-roles)))
    return sorted(set(issues)),len(seen)
