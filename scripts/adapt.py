#!/usr/bin/env python3
"""Plan incremental binary-precision runs from measured checkpoint-to-checkpoint cost.

Each sample records the actual interval computed in one run.  The predictor
therefore models the cost difference between the old and new total precision,
not the cost of recomputing the entire result from zero.
"""
import argparse
import json
import math
import os
import statistics

parser = argparse.ArgumentParser()
parser.add_argument("--state", default="state.json")
parser.add_argument("--initial", type=int, default=8000)
parser.add_argument("--target-seconds", type=float, default=1800)
parser.add_argument("--max-runs", type=int, default=0)
parser.add_argument("--elapsed", type=float, default=0)
parser.add_argument("--completed-bits", type=int, default=0)
args = parser.parse_args()

try:
    with open(args.state, encoding="utf-8") as f:
        state = json.load(f)
except (FileNotFoundError, json.JSONDecodeError):
    state = {}

if state.get("radix") != 2:
    state = {"radix": 2, "bits": 0, "runs": 0, "samples": []}

# A completed run is measured from the precision stored in the plan made
# immediately before that run. Ignore legacy [total_bits, seconds] samples:
# they do not contain the starting precision and cannot describe incremental
# checkpoint work correctly.
raw_sample_count = len(state.get("samples", []))
samples = [s for s in state.get("samples", []) if isinstance(s, dict)]
if args.elapsed > 0 and args.completed_bits > 0 and math.isfinite(args.elapsed):
    start = int(state.get("plan", {}).get(
        "current_bits", state.get("last_measured_bits", state.get("bits", 0))
    ))
    end = int(args.completed_bits)
    if end > start and args.elapsed > 0:
        samples.append({
            "start_bits": start,
            "end_bits": end,
            "elapsed_seconds": float(args.elapsed),
        })
        samples = samples[-30:]
        state.update(
            radix=2,
            bits=end,
            runs=int(state.get("runs", 0)) + 1,
            samples=samples,
            last_measured_bits=end,
            last_elapsed=float(args.elapsed),
            last_success=True,
        )

if args.max_runs and int(state.get("runs", 0)) >= args.max_runs:
    raise SystemExit("stop=max_runs")

def work(n):
    """Smooth proxy for the aggregate binary-splitting arithmetic cost."""
    x = max(2.0, float(n))
    lx = math.log(x)
    return x * lx**3 * max(1.0, math.log(lx))

rates = []
valid_samples = []
for sample in samples:
    try:
        start = int(sample["start_bits"])
        end = int(sample["end_bits"])
        elapsed = float(sample["elapsed_seconds"])
    except (KeyError, TypeError, ValueError):
        continue
    if start < 0 or end <= start or elapsed <= 0 or not math.isfinite(elapsed):
        continue
    delta_work = work(end) - work(start)
    if delta_work > 0 and math.isfinite(delta_work):
        rates.append(elapsed / delta_work)
        valid_samples.append(sample)

current = int(state.get("last_measured_bits", state.get("bits", 0)))
budget = max(1.0, args.target_seconds * 0.90)

if not rates:
    # Start with a meaningful measurement of the actual binary-splitting path.
    increment = max(32, args.initial) if current == 0 else max(32, args.initial)
    method = "initial measurement; no valid incremental timing samples"
    predicted_seconds = None
    rate = None
else:
    # Median of recent per-work-unit costs is robust to noisy hosted runners.
    recent_rates = rates[-7:]
    rate = statistics.median(recent_rates)
    remaining_work = budget / rate

    # Invert work(current + increment) - work(current) = remaining_work.
    if work(current + 1) - work(current) > remaining_work:
        raise SystemExit("stop: even one additional bit exceeds the time budget")
    low = 1
    high = max(2, current or args.initial)
    while work(current + high) - work(current) < remaining_work:
        high *= 2
        if high >= 10**15:
            high = 10**15
            break
    while low < high:
        mid = (low + high + 1) // 2
        if work(current + mid) - work(current) <= remaining_work:
            low = mid
        else:
            high = mid - 1
    increment = low

    # Limit extrapolation from sparse data, but scale the cap with the actual
    # previous increment (not total precision). This prevents wild jumps while
    # allowing rapid growth as measurements accumulate.
    previous_increment = 0
    if valid_samples:
        previous_increment = int(valid_samples[-1]["end_bits"]) - int(valid_samples[-1]["start_bits"])
    if previous_increment > 0:
        increment = min(increment, previous_increment * 8)

    method = "median measured seconds per incremental binary-splitting work"
    predicted_seconds = rate * (work(current + increment) - work(current))

if increment < 1:
    raise SystemExit("stop: measured runtime indicates no additional bit fits the time budget")

next_bits = current + increment
state["model"] = {
    "method": method,
    "valid_incremental_samples": len(valid_samples),
    "legacy_samples_ignored": raw_sample_count - len(valid_samples),
    "complexity_proxy": "F(n)=n*log(n)^3*max(1,log(log(n)))",
    "median_seconds_per_work_unit": rate,
    "target_seconds": budget,
    "predicted_seconds": predicted_seconds,
}
state["plan"] = {
    "current_bits": current,
    "additional_bits": increment,
    "next_bits": next_bits,
}

os.makedirs(os.path.dirname(args.state) or ".", exist_ok=True)
with open(args.state, "w", encoding="utf-8") as f:
    json.dump(state, f, indent=2)

print(f"current_bits={current}")
print(f"additional_bits={increment}")
print(f"next_bits={next_bits}")
if predicted_seconds is not None:
    print(f"predicted_seconds={predicted_seconds:.3f}")
with open("next_bits.txt", "w", encoding="utf-8") as f:
    f.write(str(next_bits))
with open("additional_bits.txt", "w", encoding="utf-8") as f:
    f.write(str(increment))
