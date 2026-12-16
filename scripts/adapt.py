#!/usr/bin/env python3
"""Conservative online runtime model for a 20-minute pi calculation budget."""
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

# Historical successful Calculate-step measurements recovered from Actions logs.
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

# Add only successful measurements from the post-calculation invocation.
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
    # Keep the latest 12 observations so changes in runner performance are
    # reflected quickly instead of being diluted by old measurements.
    valid = [(int(n), float(t)) for n, t in samples
             if isinstance(n, (int, float)) and isinstance(t, (int, float))
             and n > 0 and t > 0 and math.isfinite(t)]

    # A persisted state can contain repeated measurements for only one
    # precision. Add known historical points so the regression has an
    # independent x-coordinate instead of producing an empty slope list.
    if len({n for n, _ in valid}) < 2:
        valid = historical_samples + valid

    # Keep recent measurements, but retain at least one point per precision.
    by_digits = {}
    for n, t in valid:
        by_digits[n] = t
    valid = list(by_digits.items())[-12:]
    points = [(math.log(n), math.log(t)) for n, t in valid]

    if len(points) < 2:
        target = a.initial
    else:
        slopes = [(y2 - y1) / (x2 - x1)
                  for (x1, y1), (x2, y2) in combinations(points, 2)
                  if x1 != x2]
        # Defensive fallback: never index an empty slope collection.
        if slopes:
            alpha = min(1.60, max(0.80, sorted(slopes)[len(slopes) // 2]))
        else:
            alpha = 1.0
        intercept = sorted(y - alpha * x for x, y in points)[len(points) // 2]

        # Upper residual quantile compensates for the model's typical
        # underprediction. With few samples, use a deliberately cautious
        # residual instead of trusting a noisy fitted line.
        residuals = sorted(y - (intercept + alpha * x) for x, y in points)
        q_index = min(len(residuals) - 1, math.ceil(0.80 * len(residuals)) - 1)
        slow_bias = max(0.0, residuals[q_index])

        # Reserve 10% of the 20-minute calculation window for runner variance.
        # Prediction is calibrated against the slower-side residual distribution.
        budget = max(1.0, a.target_seconds * 0.90)
        predicted = math.exp((math.log(budget) - intercept - slow_bias) / alpha)
        target = max(1, int(predicted))

        # Avoid a sudden large jump when the model has little recent evidence.
        previous = int(state.get("last_measured_digits", state.get("digits", 0)))
        if previous > 0:
            target = min(target, max(1, int(previous * 1.50)))

        state["model"] = {
            "method": "rolling Theil-Sen log-log regression with 80th-percentile slow residual",
            "alpha": alpha,
            "intercept": intercept,
            "slow_bias_log_seconds": slow_bias,
            "budget_seconds": budget,
            "sample_count": len(points),
            "window_samples": len(valid),
            "predicted_digits": target,
        }
        with open(a.state, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)

print(f"next_digits={target}")
with open("next_digits.txt", "w", encoding="ascii") as f:
    f.write(str(target))
