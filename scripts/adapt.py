#!/usr/bin/env python3
"""Choose the next binary-bit precision from measured Arb/FLINT runtimes.

arb_const_pi uses the Chudnovsky series with binary splitting above its
small precomputed-table range.  Its asymptotic cost is quasi-linear; the
proxy below models M(n) * log(n)^2 with a near-linear multiplication model.
Measured samples remain authoritative and the growth cap limits extrapolation.
"""
import argparse
import json
import math
import statistics

p = argparse.ArgumentParser()
p.add_argument("--state", default="state.json")
p.add_argument("--initial", type=int, default=1000)
p.add_argument("--target-seconds", type=int, default=1800)
p.add_argument("--max-runs", type=int, default=0)
p.add_argument("--elapsed", type=float, default=0)
p.add_argument("--completed-bits", type=int, default=0)
a = p.parse_args()

try:
    with open(a.state, encoding="utf-8") as f:
        state = json.load(f)
except (FileNotFoundError, json.JSONDecodeError):
    state = {}

if state.get("radix") != 2:
    state = {"radix": 2, "bits": 0, "runs": 0, "samples": []}

samples = state.get("samples", [])
if a.elapsed > 0 and a.completed_bits > 0 and math.isfinite(a.elapsed):
    samples.append([a.completed_bits, a.elapsed])
    samples = samples[-30:]
    state.update(
        radix=2,
        bits=a.completed_bits,
        runs=int(state.get("runs", 0)) + 1,
        samples=samples,
        last_measured_bits=a.completed_bits,
        last_elapsed=a.elapsed,
        last_success=True,
    )

if a.max_runs and int(state.get("runs", 0)) >= a.max_runs:
    raise SystemExit("stop=max_runs")

# arb_const_pi uses a precomputed table below roughly 4600 bits.
# The C program requests 1 bit per requested precision unit, so ignore timings
# below 4800 bits when fitting the large-precision computation.
model_samples = [
    (int(n), float(t))
    for n, t in samples
    if int(n) >= 4800 and float(t) > 0 and math.isfinite(float(t))
]

def complexity(n):
    x = max(2.0, float(n))
    lx = math.log(x)
    # M(n) ~= n log(n) log(log(n)); arb's binary-splitting
    # constant computation adds approximately two logarithmic levels.
    return x * lx**3 * max(1.0, math.log(lx))

last = int(state.get("last_measured_bits", state.get("bits", 0)))
budget = max(1.0, a.target_seconds * 0.90)

if not model_samples:
    # Force one measurement beyond the static-table fast path.
    target = max(1, a.initial)
    if last and last < 4800:
        target = max(target, 8000)
    elif last:
        target = min(max(target, last + 1), last * 2)
    state["model"] = {
        "method": "algorithm-aware warm-up",
        "usable_samples": 0,
        "table_samples_excluded": len(samples),
        "target_seconds": budget,
    }
else:
    # Fit elapsed ~= fixed overhead + coefficient * complexity(n).
    # Pairwise slopes (Theil-Sen) and median intercept reduce sensitivity
    # to noisy hosted-runner timings and occasional outliers.
    points = [(complexity(n), t, n) for n, t in model_samples]
    slopes = []
    for i in range(len(points)):
        for j in range(i + 1, len(points)):
            dx = points[j][0] - points[i][0]
            if dx > 0:
                slopes.append((points[j][1] - points[i][1]) / dx)
    positive_slopes = [v for v in slopes if v > 0 and math.isfinite(v)]
    if positive_slopes:
        coeff = statistics.median(positive_slopes)
        intercept = statistics.median(t - coeff * x for x, t, _ in points)
        intercept = max(0.0, intercept)
    else:
        coeff = statistics.median(t / x for x, t, _ in points)
        intercept = 0.0

    available = max(1.0, budget - intercept)
    target_complexity = available / max(coeff, 1e-300)

    # Invert the complexity model with binary search.
    lo = max(n for _, _, n in points)
    hi = max(lo + 1, lo * 2)
    while complexity(hi) < target_complexity and hi < 10**15:
        hi *= 2
    hi = min(hi, 10**15)
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if complexity(mid) < target_complexity:
            lo = mid
        else:
            hi = mid
    target = max(1, lo)

    # Avoid large jumps based on sparse/noisy samples.
    if last:
        target = min(target, max(last + 1, int(last * 2)))
    state["model"] = {
        "method": "Theil-Sen fit of Arb binary-splitting complexity",
        "usable_samples": len(points),
        "table_samples_excluded": len(samples) - len(points),
        "complexity": "n*log(n)^3*log(log(n))",
        "coefficient": coeff,
        "fixed_overhead_seconds": intercept,
        "target_seconds": budget,
        "predicted_bits": target,
    }

# Report the plan as an increment from the current completed precision.
current = max(0, last)
additional = max(1, target - current) if current else target
next_bits = current + additional
state["plan"] = {
    "current_bits": current,
    "additional_bits": additional,
    "next_bits": next_bits,
}

with open(a.state, "w", encoding="utf-8") as f:
    json.dump(state, f, indent=2)
print(f"current_bits={current}")
print(f"additional_bits={additional}")
print(f"next_bits={next_bits}")
with open("next_bits.txt", "w", encoding="utf-8") as f:
    f.write(str(next_bits))
with open("additional_bits.txt", "w", encoding="utf-8") as f:
    f.write(str(additional))
