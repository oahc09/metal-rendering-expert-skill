"""Reproducible arithmetic for paired frame-time records, no device/performance certification."""
import math
from statistics import median

def percentile(arr,p):
    a=sorted(arr)
    return a[math.ceil(len(a)*p)-1]

def assess(d):
    if not isinstance(d,dict) or type(d.get("schema_version")) is not int or d["schema_version"]!=1:
        raise ValueError("unsupported profile schema")
    if d.get("metric")!="gpu_time_ms":
        return {},["gpu_time_ms measured timestamps"],"INSUFFICIENT"
    ps=d.get("pairs")
    if not isinstance(ps,list) or not 5<=len(ps)<=20:return {},["5..20 paired runs"],"INSUFFICIENT"
    if d.get("conditions_match") is not True:
        return {},["matched device, OS, build, settings, power and thermal conditions"],"INSUFFICIENT"
    if d.get("quality_pass") is not True:
        return {},["independent quality assessment"],"KEEP_BASELINE"
    gains=[];regressions=[];out=[];run_ids=set();order=set()
    for p in ps:
        if not isinstance(p,dict):raise ValueError("pair must be an object")
        sequence=p.get("order")
        if sequence not in ("AB","BA"):return {},["record AB or BA for each pair"],"INSUFFICIENT"
        order.add(sequence)
        if p.get("warmup_frames_each")!=120:return {},["120 warmup frames for each arm"],"INSUFFICIENT"
        stat=[]
        for name in ("baseline","candidate"):
            r=p.get(name)
            if not isinstance(r,dict):raise ValueError("each arm requires run_id and frame_times_ms")
            rid=r.get("run_id")
            if not isinstance(rid,str) or not rid or rid in run_ids:raise ValueError("missing or duplicate run_id")
            run_ids.add(rid)
            samples=r.get("frame_times_ms")
            if not isinstance(samples,list) or len(samples)!=600:
                return {},["600 frame samples per arm"],"INSUFFICIENT"
            if not all(type(v) in (float,int) and 0<v<=600000 and math.isfinite(v) for v in samples):
                raise ValueError("non-finite, zero or implausible time sample")
            stat.append({"p50":percentile(samples,.50),"p95":percentile(samples,.95),"p99":percentile(samples,.99)})
        base,candidate=stat
        gain=(base["p50"]-candidate["p50"])/base["p50"]*100
        regression=(candidate["p95"]-base["p95"])/base["p95"]*100
        gains.append(gain);regressions.append(regression);out.append({"baseline":base,"candidate":candidate})
    if len(order)!=2:return {},["include both AB and BA"],"INSUFFICIENT"
    summary={"pair_stats":out,"median_gain_pct":median(gains),"improving_pairs":sum(x>0 for x in gains),
             "worst_pair_p95_regression_pct":max(regressions),"energy_saving_pct":None}
    meets=median(gains)>=5 and sum(x>0 for x in gains)>=max(4,math.ceil(.8*len(gains))) and max(regressions)<=3+1e-10
    # Evidence source is an unverified declaration: a favorable calculation is only a candidate for further review.
    return summary,[],"VERIFY_CANDIDATE_EVIDENCE" if meets else "KEEP_BASELINE"
