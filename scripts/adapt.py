#!/usr/bin/env python3
"""Robustly predict a 20-minute precision from historical GitHub Actions timings."""
import argparse
import json
import math
from itertools import combinations

p = argparse.ArgumentParser()
p.add_argument("--state", default="state.json")
p.add_argument("--initial", type=int, default=1000)
p.add_argument("--target-seconds", type=int, default=1200)
p.add_argument("--max-runs", type=int, default=0)
p.add_argument("--elapsed", type=float, default=0.0)
p.add_argument("--completed-digits", type=int, default=0)
a = p.parse_args()
a.initial = max(1, a.initial)

# Measured Calculate-step timings recovered from successful historical Actions runs.
# Format: [requested decimal digits, calculation seconds].
historical_samples = [
    [41442652, 45.728400],
    [100000000, 117.417273],
    [761546281, 875.937147],
    [880389011, 1704.259739],
    [638763151, 1181.105080],
    [577834366, 1065.450974],
    [559233957, 870.035746],
    [617672059, 688.545780],
]

try:
    with open(a.state, encoding="utf-8") as f:
        state = json.load(f)
except (FileNotFoundError, json.JSONDecodeError):
    state = {}

samples = state.get("samples")
if not isinstance(samples, list) or not samples:
    samples = historical_samples.copy()

# Record this run only in the post-calculation invocation.
if a.elapsed > 0 and a.completed_digits > 0:
    sample = [int(a.completed_digits), float(a.elapsed)]
    if not any(int(x[0]) == sample[0] and abs(float(x[1]) - sample[1]) < 0.001
               for x in samples if isinstance(x, (list, tuple)) and len(x) == 2):
        samples.append(sample)
    samples = [x for x in samples
               if isinstance(x, (list, tuple)) and len(x) == 2
               and int(x[0]) > 0 and float(x[1]) > 0
               and math.isfinite(float(x[1]))][-30:]
    state["digits"] = int(a.completed_digits)
    state["runs"] = int(state.get("runs", 0)) + 1
    state["samples"] = samples
    state["last_measured_digits"] = int(a.completed_digits)
    state["last_elapsed"] = float(a.elapsed)
    state["last_success"] = True
    with open(a.state, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

runs = int(state.get("runs", 0))
if a.max_runs and runs >= a.max_runs:
    print("stop=max_runs")
    raise SystemExit(0)

if int(state.get("digits", 0)) == 0:
    target = a.initial
else:
    points = [(math.log(int(n)), math.log(float(t)))
              for n, t in samples
              if int(n) > 0 and float(t) > 0
              and math.isfinite(float(t))]
    if len(points) < 2:
        target = a.initial
    else:
        # Theil-Sen regression: median pairwise slope is resistant to noisy
        # runner timings and isolated slow/fast hosted runners.
        slopes = [(y2 - y1) / (x2 - x1)
                  for (x1, y1), (x2, y2) in combinations(points, 2)
                  if x1 != x2]
        alpha = min(1.60, max(0.80, sorted(slopes)[len(slopes) // 2]))
        intercept = sorted(y - alpha * x for x, y in points)[len(points) // 2]

        # Target 75% of the requested wall time to leave headroom for runner
        # variance, setup overhead, release upload, and workflow scheduling.
        safe_seconds = max(1.0, a.target_seconds * 0.75)
        predicted = math.exp((math.log(safe_seconds) - intercept) / alpha)
        target = max(1, int(predicted))
        state["model"] = {
            "method": "Theil-Sen log-log regression",
            "alpha": alpha,
            "intercept": intercept,
            "safe_seconds": safe_seconds,
            "sample_count": len(points),
        }
        with open(a.state, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)

print(f"next_digits={target}")
with open("next_digits.txt", "w", encoding="ascii") as f:
    f.write(str(target))
