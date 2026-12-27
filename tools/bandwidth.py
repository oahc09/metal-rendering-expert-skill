"""Nominal attachment-byte calculation; not a physical memory bandwidth estimate."""
FORMAT={"rgba8unorm":4,"bgra8unorm":4,"rgba16Float":8,"rgba32Float":16,"depth32Float":4,"r8unorm":1,"rg16Float":4}

def positive(v,limit):
    if type(v)is not int or not 1<=v<=limit:raise ValueError("invalid integer extent, fps, or sample count")
    return v

def estimate(data):
    if not isinstance(data,dict) or type(data.get("schema_version")) is not int or data["schema_version"]!=1:
        raise ValueError("invalid traffic schema")
    fps=positive(data.get("fps"),1000);rows=data.get("attachments")
    if not isinstance(rows,list) or len(rows)>128:raise ValueError("invalid attachment list")
    result={};unknown=[];seen=set()
    for row in rows:
        if not isinstance(row,dict):raise ValueError("invalid attachment")
        name=row.get("id")
        if not isinstance(name,str) or not name or name in seen:raise ValueError("invalid or duplicate attachment id")
        seen.add(name)
        width=positive(row.get("width"),32768);height=positive(row.get("height"),32768)
        samples=positive(row.get("samples"),16)
        if samples not in (1,2,4,8,16):raise ValueError("invalid sample count")
        count=row.get("logical_transfers")
        if type(count)is not int or not 0<=count<=128:raise ValueError("invalid transfer count")
        fmt=row.get("format")
        if not isinstance(fmt,str) or fmt not in FORMAT:
            unknown.append(name+": bytes per sample unknown");continue
        result[name]=width*height*FORMAT[fmt]*samples*count
    frame=None if unknown else sum(result.values())
    return result,frame,None if frame is None else frame*fps,unknown
