"""MSL 2026-06-04 plain scalar/vector/matrix struct calculator.

No shader execution or GPU-resource interpretation. This covers standard layout only.
"""
import re

BASE={"float":4,"half":2,"int":4,"uint":4}
TYPE=re.compile(r"(packed_)?(float|half|int|uint)([234])?(?:x([234]))?")
NAME=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,39}")

def round_up(n,a):
    return ((n+a-1)//a)*a

def item(typ):
    if not isinstance(typ,str):raise ValueError("field type must be a string")
    mt=TYPE.fullmatch(typ)
    if not mt:return None
    packed,base,n,r=mt.groups()
    s=BASE[base]
    n=int(n or 1)
    if r:
        if packed or base not in ("float","half") or n==1:return None
        size,align=item(base+r)
        return size*n,align
    if packed:
        if n==1:return None
        return s*n,s
    return s*(4 if n==3 else n),s*(4 if n==3 else n)

def analyze(data):
    if not isinstance(data,dict) or type(data.get("schema_version")) is not int or data["schema_version"]!=1:
        raise ValueError("invalid ABI version")
    rows=data.get("fields")
    if not isinstance(rows,list) or not 0<len(rows)<=128:
        raise ValueError("fields requires 1..128 plain value fields")
    if any(not isinstance(row,dict) or set(row)-{"name","type","count"} for row in rows):
        raise ValueError("unknown field metadata; no nested structs, custom alignment or pointers")
    cursor=0;align=1;result={};unknown=[]
    for row in rows:
        name=row.get("name");typ=row.get("type");n=row.get("count",1)
        if not isinstance(name,str) or not NAME.fullmatch(name) or name in result or name in unknown:
            raise ValueError("duplicate or invalid field name")
        if type(n) is not int or not 1<=n<=1024:raise ValueError("count must be integer 1..1024")
        info=item(typ)
        if info is None:
            unknown.append(name)
            # No later offsets can be trusted; still validate remaining fields.
            continue
        size,a=info
        cursor=round_up(cursor,a)
        result[name]={"offset":cursor,"element_stride":size,"size":size*n,"alignment":a}
        cursor+=size*n;align=max(align,a)
    if unknown:
        return "UNKNOWN",{},["unsupported field type: "+k for k in unknown],[]
    layout={"size":round_up(cursor,align),"alignment":align,"fields":result}
    host=data.get("host_layout")
    if host is None:
        return "UNKNOWN",layout,["independently measured host_layout"],[]
    if not isinstance(host,dict) or set(host)!={"size","alignment","offsets","strides"}:
        raise ValueError("host_layout requires size, alignment, offsets, strides")
    if any(type(host[x]) is not int or host[x]<0 for x in ("size","alignment")):
        raise ValueError("size and alignment must be nonnegative integers")
    for key in ("offsets","strides"):
        values=host[key]
        if not isinstance(values,dict) or set(values)!=set(result) or any(type(v)is not int or v<0 for v in values.values()):
            raise ValueError("invalid or incomplete independently measured "+key)
    issues=[]
    for k in ("size","alignment"):
        if host[k]!=layout[k]:issues.append(k)
    for name,field in result.items():
        for table,attr in (("offsets","offset"),("strides","element_stride")):
            if host[table][name]!=field[attr]:issues.append(name+"."+attr)
    return ("FAIL" if issues else "PASS"),layout,[],issues
