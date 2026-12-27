"""Replay declared frame-slot ownership and encoder events on a host. No GPU operations."""
def replay(data):
    if not isinstance(data,dict) or type(data.get("schema_version")) is not int or data["schema_version"]!=1:
        raise ValueError("invalid submission schema")
    if data.get("queue")!="MTLCommandQueue":
        return "UNKNOWN",[],{},["only declared ordered traditional queue supported"]
    n=data.get("slots")
    if type(n)is not int or not 1<=n<=3:raise ValueError("slots must be 1..3")
    events=data.get("events")
    if not isinstance(events,list) or len(events)>50000:raise ValueError("events must be a bounded array")
    slots=[None]*n;generations=[0]*n;last_id=-1;complete=cancelled=errors=peak=0;ended=False
    def fail(index,kind,slot):
        return "FAIL",[{"event_index":index,"reason":kind,"slot":slot}],{},[]
    for i,event in enumerate(events):
        if not isinstance(event,dict):raise ValueError("invalid event")
        action=event.get("action")
        if ended:return fail(i,"event after shutdown",None)
        if action=="shutdown":
            if any(slots):return fail(i,"shutdown needs drained owner slots",None)
            ended=True;continue
        slot=event.get("slot")
        gen=event.get("generation")
        if type(slot)is not int or not 0<=slot<n or type(gen)is not int or gen<1:
            raise ValueError("invalid slot or generation")
        s=slots[slot]
        if action=="acquire":
            if s:return fail(i,"slot still owned",slot)
            if gen!=generations[slot]+1:return fail(i,"unexpected slot generation",slot)
            frame=event.get("frame")
            if type(frame)is not int or frame<=last_id:raise ValueError("frame acquisition IDs must increase")
            last_id=frame;generations[slot]=gen;slots[slot]={"state":"recording","encoded":False}
        else:
            if not s or gen!=generations[slot]:
                return fail(i,"no matching slot owner",slot)
            phase=s["state"]
            if action=="begin_encoder":
                if phase!="recording":return fail(i,"encoder must begin in recording state",slot)
                s["state"]="encoding"
            elif action=="end_encoder":
                if phase!="encoding":return fail(i,"no active encoder to finish",slot)
                s.update(state="recording",encoded=True)
            elif action=="submit":
                if phase!="recording" or not s["encoded"]:
                    return fail(i,"submit requires completed encoding",slot)
                s["state"]="submitted"
            elif action=="cancel":
                if phase!="recording":return fail(i,"cancel requires unsubmitted closed encoders",slot)
                reason=event.get("reason")
                if reason not in ("no_drawable","aborted","shutdown"):raise ValueError("unknown cancel reason")
                slots[slot]=None;cancelled+=1
            elif action=="complete":
                if phase!="submitted":return fail(i,"completion must name a submitted slot",slot)
                status=event.get("status")
                if status not in ("success","error"):raise ValueError("completion status required")
                slots[slot]=None;complete+=1;errors+=status=="error"
            else:raise ValueError("unknown frame event action")
        peak=max(peak,sum(s is not None and s["state"]=="submitted" for s in slots))
    stats={"completed":complete,"cancelled_before_submit":cancelled,"completion_errors":errors,
           "peak_submitted":peak,"last_generation":generations,"owned_slots":sum(s is not None for s in slots),"shutdown":ended}
    if not ended:return "UNKNOWN",[],stats,["no explicit drained shutdown in trace"]
    return "PASS",[],stats,[]
