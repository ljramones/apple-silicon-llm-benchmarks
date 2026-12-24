"""Offline analysis for the prospectively declared 16,000-in/128-out workload."""
import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for harness in (HERE, HERE.parent / "harness", HERE.parent.parent / "harness"):
    if (harness / "analyze.py").is_file():
        sys.path.insert(0, str(harness))
        break
from analyze import NS, ORDER, comparison, crossover, energy, envelope


def read_csv(path):
    if not path.exists():
        return []
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def fixed(directory):
    powers = {}
    for interval in read_csv(directory / "power.csv"):
        powers.setdefault(interval["request_id"], []).append(interval)
    cells, observations, exclusions = {}, {}, {}
    seen = set()
    seen_ids = set()
    for row in read_csv(directory / "requests.csv"):
        if row["scored"] != "1":
            continue
        phase, block, pos = row["phase"], int(row["block"]), int(row["position"])
        arm, rid = row["arm"], row["request_id"]
        key = phase, block, pos
        if (phase not in ("latency", "energy") or not 1 <= block <= len(ORDER)
                or not 1 <= pos <= 4 or arm != ORDER[block - 1][pos - 1]):
            raise ValueError("Unexpected scheduled cell: " + rid)
        if not rid or rid in seen_ids or key in seen:
            raise ValueError("Duplicate or unidentified scored cell: " + rid)
        seen_ids.add(rid)
        seen.add(key)
        if (row["qualified"], row["completed"], row["input_ids"], row["output_ids"]) != ("1", "1", "16000", "128"):
            exclusions[rid] = row.get("exclusion") or "host, completion or native work count failed"
            continue
        start, end = int(row["submit_ns"]), int(row["complete_ns"])
        if end <= start:
            raise ValueError("Invalid request interval: " + rid)
        metrics = {"wall_s": (end - start) / NS}
        if row.get("first_id_ns"):
            first_id = int(row["first_id_ns"])
            if not start < first_id <= end:
                raise ValueError("Invalid first ID: " + rid)
            metrics["ttft_s"] = (first_id - start) / NS
            if row.get("last_id_ns"):
                last_id = int(row["last_id_ns"])
                if not first_id < last_id <= end:
                    raise ValueError("Invalid last ID: " + rid)
                metrics["decode_tps"] = 127 * NS / (last_id - first_id)
        if row.get("first_chunk_ns"):
            first = int(row["first_chunk_ns"])
            if not start <= first <= end:
                raise ValueError("Invalid first chunk: " + rid)
            metrics["first_chunk_s"] = (first - start) / NS
        for name in ("native_reported_ttft_s", "native_decode_tps", "native_prefill_tps"):
            if row.get(name):
                value = float(row[name])
                if math.isfinite(value) and value > 0:
                    metrics[name] = value
        if row.get("native_prefill_ns"):
            duration = int(row["native_prefill_ns"])
            if duration <= 0:
                raise ValueError("Invalid measured prefill duration: " + rid)
            metrics["prefill_tps"] = 16000 * NS / duration
        if phase == "energy":
            try:
                if any(int(row[side + "_end_ns"]) - int(row[side + "_start_ns"]) < 10 * NS for side in ("pre", "post")):
                    raise ValueError("missing ten-second idle bracket")
                metrics["energy"] = energy(powers.get(rid, []), row)
                metrics["net_j"] = metrics["energy"]["net_j"]
            except (KeyError, ValueError, TypeError) as exc:
                metrics["energy_unavailable"] = str(exc)
        observations[rid] = metrics
        cells[key] = row, metrics

    arm_metrics = {}
    for phase, names in (("latency", ("wall_s", "first_chunk_s", "native_reported_ttft_s", "native_prefill_tps", "native_decode_tps")), ("energy", ("net_j", "wall_s"))):
        arm_metrics[phase] = {a: {name: envelope([m[name] for (p, _, _), (r, m) in cells.items()
                                               if p == phase and r["arm"] == a and name in m])
                                  for name in names} for a in "AB"}
    overhead = {a: envelope([d["wall_s"] / cells["latency", b, k][1]["wall_s"]
                             for (phase, b, k), (r, d) in cells.items() if phase == "energy"
                             and r["arm"] == a and ("latency", b, k) in cells]) for a in "AB"}
    timing = {}
    for name, orientation in (("first_chunk_s", "wall_s"), ("ttft_s", "ttft_s"), ("prefill_tps", "prefill_tps"),
                              ("decode_tps", "decode_tps"), ("native_reported_ttft_s", "ttft_s"),
                              ("native_prefill_tps", "prefill_tps"), ("native_decode_tps", "decode_tps")):
        selected = {key: (r, {orientation: m[name]}) for key, (r, m) in cells.items() if name in m}
        timing[name] = comparison(selected, orientation, "latency", fixed=True)
    return {"scope": "fixed-work backend plus artifact; 16,000 native input IDs and 128 native output IDs",
            "completed_summary_efficiency_claims": False, "physical_hardware_conclusions": False,
            "observations": len(cells), "requests": observations, "exclusions": exclusions, "by_arm": arm_metrics,
            "latency": comparison(cells, "wall_s", "latency", fixed=True),
            "timing_comparisons": timing, "observed_id_crossover": crossover(cells),
            "net_energy_per_fixed_request": comparison(cells, "net_j", "energy", fixed=True),
            "sampled_over_unsampled_wall": overhead}


if __name__ == "__main__":
    print(json.dumps(fixed(Path(sys.argv[1])), indent=2, allow_nan=False))
