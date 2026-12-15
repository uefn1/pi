#!/usr/bin/env python3
"""Estimate the largest total precision that fits the target wall-clock budget."""
import argparse, json, math

p = argparse.ArgumentParser()
p.add_argument("--state", default="state.json")
p.add_argument("--initial", type=int, default=1000)
p.add_argument("--target-seconds", type=int, default=1200)
p.add_argument("--max-digits", type=int, default=100_000_000)
p.add_argument("--max-runs", type=int, default=0)
p.add_argument("--elapsed", type=float, default=0.0)
p.add_argument("--completed-digits", type=int, default=0)
a = p.parse_args()
a.initial = max(1, a.initial)
a.max_digits = max(1, a.max_digits)
try:
    with open(a.state, encoding="utf-8") as f: state = json.load(f)
except (FileNotFoundError, json.JSONDecodeError):
    state = {}

runs = int(state.get("runs", 0))
previous = int(state.get("digits", 0))
if a.elapsed > 0 and a.completed_digits > 0:
    old_n = int(state.get("last_measured_digits", 0))
    old_t = float(state.get("last_elapsed", 0.0))
    alpha = float(state.get("alpha", 1.15))
    if old_n > 0 and old_t > 0 and a.completed_digits != old_n:
        rn, rt = a.completed_digits / old_n, a.elapsed / old_t
        if rn > 0 and rt > 0 and rn != 1:
            observed = math.log(rt) / math.log(rn)
            if math.isfinite(observed):
                alpha = max(1.05, min(1.60, 0.7 * alpha + 0.3 * observed))
    state.update(digits=a.completed_digits, runs=runs + 1, alpha=alpha,
                 last_measured_digits=a.completed_digits, last_elapsed=a.elapsed,
                 last_success=True)
    previous = a.completed_digits
    with open(a.state, "w", encoding="utf-8") as f: json.dump(state, f, indent=2)

runs = int(state.get("runs", runs))
if a.max_runs and runs >= a.max_runs:
    print("stop=max_runs")
    raise SystemExit(0)

if previous >= a.max_digits:
    print("stop=max_digits")
    raise SystemExit(0)

if previous == 0:
    target = a.initial  # Initial calibration sample.
else:
    measured_n = int(state.get("last_measured_digits", previous))
    measured_t = float(state.get("last_elapsed", 0.0))
    alpha = float(state.get("alpha", 1.15))
    if measured_n < 1 or measured_t <= 0:
        target = a.initial
    else:
        # Use 85% of the target budget to leave room for runner variance.
        scale = (0.85 * a.target_seconds / measured_t) ** (1.0 / alpha)
        target = max(1, int(measured_n * scale))
target = min(target, a.max_digits)
print(f"next_digits={target}")
with open("next_digits.txt", "w", encoding="ascii") as f: f.write(str(target))
