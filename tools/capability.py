"""Offline decision for one requested capability. GPU names never count as proof."""
import re

def version(s):
    if s is None:return None
    if not isinstance(s,str) or not re.fullmatch(r"[0-9]{1,3}(\.[0-9]{1,3}){0,2}",s):
        raise ValueError("version must use N, N.N or N.N.N")
    return tuple((list(map(int,s.split(".")))+[0,0])[:3])

def decide(d):
    if not isinstance(d,dict) or type(d.get("schema_version")) is not int or d["schema_version"]!=1:
        raise ValueError("expected device schema_version 1")
    if d.get("request")!="memoryless-depth-attachment":
        return "UNKNOWN",[],["requested capability outside this slice"]
    platform=d.get("platform");limits={"macOS":(11,0,0),"iOS":(10,0,0),"iPadOS":(10,0,0)}
    failed=[];missing=[]
    if not isinstance(platform,str) or platform not in limits:missing.append("target platform")
    for key in ("sdk_version","os_version"):
        v=version(d.get(key))
        if v is None:missing.append(key)
        elif isinstance(platform,str) and platform in limits and v<limits[platform]:failed.append(key+" predates memoryless")
    # All facts must describe one exact descriptor and device, not the optional display name.
    t=d.get("descriptor")
    if t is None:missing.append("descriptor")
    elif not isinstance(t,dict):raise ValueError("descriptor must be an object")
    elif t.get("pixel_format")!="depth32Float" or type(t.get("samples")) is not int or t.get("samples")!=1:
        missing.append("only single-sample depth32Float is covered")
    for k in ("apple_family_1","sample_count_supported","matching_attachment_allocated"):
        v=d.get(k)
        if v is None:missing.append(k)
        elif type(v) is not bool:raise ValueError(k+" must be boolean or null")
        elif not v:failed.append(k+" is false")
    return ("FAIL" if failed else "UNKNOWN" if missing else "PASS"),failed,missing
