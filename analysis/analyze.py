"""Offline ANE-1 analysis. All request and power clocks are monotonic nanoseconds."""
import argparse
import csv
import itertools
import json
import math
import statistics as st
from collections import defaultdict
from pathlib import Path

NS = 1_000_000_000
ORDER = ("ABBA", "BAAB") * 3
LATENCIES = {"ttft_s", "wall_s", "net_j"}
METRICS = ("ttft_s", "wall_s", "prefill_tps", "input_per_ttft", "decode_tps", "net_j", "net_w")

def quantile(seq, q):
    vals = sorted(seq)
    i = (len(vals) - 1) * q
    lo = math.floor(i)
    return vals[lo] + (vals[math.ceil(i)] - vals[lo]) * (i - lo)

def envelope(vals):
    if not vals:
        return None
    return dict(n=len(vals), median=st.median(vals), minimum=min(vals), maximum=max(vals),
                iqr=quantile(vals, .75) - quantile(vals, .25))

def power(row):
    def val(name):
        x = float(row[name])
        if not math.isfinite(x) or x < 0:
            raise ValueError("invalid rail power")
        return x
    if row.get("combined_cpu_gpu_ane_w"):
        return val("combined_cpu_gpu_ane_w")
    return sum(val(k) for k in ("cpu_w", "gpu_w", "ane_w"))

def integral(rows, start, end):
    """Reject holes and overlaps, including at either boundary."""
    if end <= start:
        raise ValueError("empty interval")
    cursor = start
    joules = 0.
    count = 0
    for row in sorted(rows, key=lambda r: int(r["interval_start_ns"])):
        lo = max(start, int(row["interval_start_ns"]))
        hi = min(end, int(row["interval_end_ns"]))
        if lo >= hi:
            continue
        if lo != cursor:
            raise ValueError("gap/overlap in sampler coverage")
        joules += power(row) * (hi-lo)/NS
        cursor = hi
        count += 1
    if cursor != end:
        raise ValueError("incomplete sampler coverage")
    return joules, count

def energy(rows, r):
    a, b = int(r["submit_ns"]), int(r["complete_ns"])
    pre0, pre1, post0, post1 = (int(r[k]) for k in (
        "pre_start_ns", "pre_end_ns", "post_start_ns", "post_end_ns"))
    if not pre0 < pre1 <= a < b <= post0 < post1:
        raise ValueError("invalid baseline boundaries")
    pre, npre = integral(rows, pre0, pre1)
    post, npost = integral(rows, post0, post1)
    before, after = pre*NS/(pre1-pre0), post*NS/(post1-post0)
    idle = (before+after)/2
    gross, count = integral(rows, a, b)
    seconds = (b-a)/NS
    net = gross - idle*seconds
    sensitivity = {}
    cadence = int(r["cadence_ns"])
    if cadence <= 0:
        raise ValueError("invalid cadence")
    for label, delta in (("earlier", -cadence), ("later", cadence)):
        try:
            shifted, _ = integral(rows, a+delta, b+delta)
            sensitivity[label] = shifted-idle*seconds
        except (ValueError, KeyError):
            sensitivity[label] = None
    return dict(net_j=net, net_w=net/seconds, gross_j=gross, idle_pre_w=before, idle_post_w=after,
                baseline_drift_w=after-before, pre_only_j=gross-before*seconds,
                post_only_j=gross-after*seconds, samples=[npre,count,npost],
                shifted_net_j=sensitivity, positive=net>0)

def request(r, powers):
    if r["phase"] not in ("latency","energy") or r["scored"] != "1":
        return None
    if r["qualified"] != "1" or r["quality_pass"] != "1" or r["completed"] != "1":
        return None
    a, b = int(r["submit_ns"]), int(r["complete_ns"])
    n, m = int(r["input_ids"]), int(r["output_ids"])
    if n != 16000 or m < 1 or m > 128 or b<=a:
        raise ValueError("invalid request counts or wall interval")
    out = {"wall_s":(b-a)/NS}
    if r.get("first_id_ns"):
        first = int(r["first_id_ns"])
        if not a < first <= b:
            raise ValueError("invalid first ID boundary")
        out.update(ttft_s=(first-a)/NS, input_per_ttft=n*NS/(first-a))
        if m>1 and r.get("last_id_ns"):
            last = int(r["last_id_ns"])
            if not first < last <= b:
                raise ValueError("invalid last ID boundary")
            out["decode_tps"]=(m-1)*NS/(last-first)
    if r.get("first_chunk_ns"):
        chunk = int(r["first_chunk_ns"])
        if not a <= chunk <= b:
            raise ValueError("invalid first chunk boundary")
        out["first_chunk_s"] = (chunk-a)/NS
    if r.get("native_prefill_ns"):
        dur=int(r["native_prefill_ns"])
        if dur<=0:
            raise ValueError("invalid measured prefill duration")
        out["prefill_tps"]=n*NS/dur
    if r["phase"]=="energy":
        try:
            e=energy(powers, r)
            out.update(net_j=e["net_j"],net_w=e["net_w"],energy=e)
        except (ValueError,KeyError,TypeError) as exc:
            out["energy_unavailable"]=str(exc)
    return out

def comparison(cells, metric, phase, *, fixed):
    blocks, orders, partial = [], defaultdict(list), []
    for block, order in enumerate(ORDER, 1):
        logs=[]
        for left in (1,3):
            keys=[(phase,block,pos) for pos in (left,left+1)]
            if any(k not in cells for k in keys):
                continue
            (r1,d1),(r2,d2)=(cells[k] for k in keys)
            if fixed and any(int(r["output_ids"]) !=128 for r in (r1,r2)):
                continue
            if any(metric not in d or d[metric]<=0 for d in (d1,d2)):
                continue
            arms={r1["arm"]:d1[metric],r2["arm"]:d2[metric]}
            value = math.log(arms["A"])-math.log(arms["B"])
            logs.append(value if metric in LATENCIES else -value)
        if len(logs)==2:
            ratio=math.exp(st.mean(logs))
            blocks.append(ratio)
            orders[order].append(ratio)
        elif logs:
            partial.append(dict(block=block,matched_pair_ratio=math.exp(logs[0])))
    result=dict(blocks=blocks, order={k:envelope(v) for k,v in orders.items()},
                paired_partial=partial,summary=envelope(blocks),direction="unresolved")
    if len(blocks)>=2:
        # Enumerates the exact empirical block bootstrap (6^6 draws at full size).
        boot=[st.median(x) for x in itertools.product(blocks,repeat=len(blocks))]
        lo,hi=quantile(boot,.025),quantile(boot,.975)
        loo=[st.median(blocks[:i]+blocks[i+1:]) for i in range(len(blocks))]
        result.update(ci95=[lo,hi],leave_one_out=loo)
        if len(orders)==2:
            medians=[st.median(v) for v in orders.values()]
            if lo>1 and min(medians)>1: result["direction"]="ratio above parity"
            if hi<1 and max(medians)<1: result["direction"]="ratio below parity"
    return result

def crossover(cells):
    # Require complete, qualified fixed-work blocks. Resample whole blocks jointly.
    blocks=[]
    for block in range(1,len(ORDER)+1):
        rows=[cells.get(("latency",block,pos)) for pos in range(1,5)]
        if all(item and int(item[0]["output_ids"])==128 and
               {"ttft_s","decode_tps"}<=item[1].keys() for item in rows):
            blocks.append(rows)
    def project(groups):
        if not groups: return None
        def med(arm,m):
            return st.median(d[m] for group in groups for r,d in group if r["arm"]==arm)
        delta=med("A","ttft_s")-med("B","ttft_s")
        slope=1/med("B","decode_tps")-1/med("A","decode_tps")
        return 1+delta/slope if delta>0 and slope>0 else None
    point=project(blocks)
    out=dict(total_output_ids=point,blocks=len(blocks))
    if point is not None and len(blocks)>1:
        estimates=[project(draw) for draw in itertools.product(blocks,repeat=len(blocks))]
        positive=[x for x in estimates if x is not None]
        out["fraction_without_positive_crossover"]=1-len(positive)/len(estimates)
        out["conditional_ci95"]=[quantile(positive,.025),quantile(positive,.975)] if positive else None
    return out

def analyze(root):
    def read(name):
        with (root/name).open(newline="") as f:
            return list(csv.DictReader(f))
    powers=defaultdict(list)
    for p in read("power.csv"):
        powers[p["request_id"]].append(p)
    cells, diagnostics, exclusions={}, {}, []
    for r in read("requests.csv"):
        d=request(r,powers[r["request_id"]])
        if d is None:
            exclusions.append([r["request_id"],r["exclusion"] or "unqualified or unscored"])
            continue
        phase,block,pos=r["phase"],int(r["block"]),int(r["position"])
        key=(phase,block,pos)
        if not (1<=block<=6 and 1<=pos<=4 and ORDER[block-1][pos-1]==r["arm"]):
            raise ValueError("schedule mismatch")
        if key in cells or r["request_id"] in diagnostics:
            raise ValueError("duplicate included request or cell")
        cells[key]=(r,d)
        diagnostics[r["request_id"]]=d
    results={}
    for phase in ("latency","energy"):
        selected=[(r,d) for (p,_,_),(r,d) in cells.items() if p==phase]
        results[phase]={}
        for name, fixed in (("natural",False),("fixed128",True)):
            arm_data={a:[d for r,d in selected if r["arm"]==a and
                          (not fixed or int(r["output_ids"])==128)] for a in "AB"}
            results[phase][name]=dict(
                arms={a:{m:envelope([d[m] for d in ds if m in d]) for m in METRICS}
                      for a,ds in arm_data.items()},
                ratios={m:comparison(cells,m,phase,fixed=fixed) for m in METRICS if m!="net_w"})
    overhead={}
    for arm in "AB":
        ratios=[]
        for (phase,block,pos),(r,d) in cells.items():
            other=cells.get(("latency",block,pos))
            if phase=="energy" and r["arm"]==arm and other and r["output_ids"]==other[0]["output_ids"]:
                ratios.append(d["wall_s"]/other[1]["wall_s"])
        overhead[arm]=envelope(ratios)
    return dict(qualified_requests=len(cells),observations=diagnostics,exclusions=exclusions,
                pass_results=results,sampled_over_unsampled_wall=overhead,crossover=crossover(cells))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("records",type=Path)
    print(json.dumps(analyze(p.parse_args().records),indent=2,sort_keys=True,allow_nan=False))
