#!/usr/bin/env python3
"""Choose next total precision from measured wall-clock performance."""
import argparse, json, math, os, sys

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--state", default="state.json")
    p.add_argument("--initial", type=int, default=1)
    p.add_argument("--target-seconds", type=int, default=1200)
    p.add_argument("--max-digits", type=int, default=100_000_000)
    p.add_argument("--max-runs", type=int, default=0)
    p.add_argument("--elapsed", type=float, default=0.0)
    p.add_argument("--completed-digits", type=int, default=0)
    a = p.parse_args()
    # One decimal digit is the minimum supported precision.
    a.initial = max(1, a.initial)
    a.max_digits = max(1, a.max_digits)

    try:
        with open(a.state, encoding="utf-8") as f: old = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        old = {}

    runs = int(old.get("runs", 0)) + (1 if a.elapsed > 0 else 0)
    previous = int(old.get("digits", 0))
    if a.elapsed > 0 and a.completed_digits > 0:
        previous = a.completed_digits
        # Fit a local power law T ~= c * N^alpha. Clamp alpha to avoid
        # unstable jumps from noisy, heterogeneous hosted runners.
        alpha = float(old.get("alpha", 1.15))
        old_n = int(old.get("last_measured_digits", 0))
        old_t = float(old.get("last_elapsed", 0))
        if old_n > 0 and old_t > 0 and previous > old_n and a.elapsed > 0:
            observed = math.log(a.elapsed / old_t) / math.log(previous / old_n)
            alpha = max(1.05, min(1.60, 0.7 * alpha + 0.3 * observed))
        old.update(alpha=alpha, last_measured_digits=previous, last_elapsed=a.elapsed)
        old["runs"] = runs
        old["digits"] = previous
        old["last_success"] = True
        with open(a.state, "w", encoding="utf-8") as f: json.dump(old, f, indent=2)

    if a.max_runs and runs >= a.max_runs:
        print("stop=max_runs")
        return 0

    current = previous or a.initial
    target = a.initial if not previous else current
    elapsed = float(old.get("last_elapsed", 0))
    alpha = float(old.get("alpha", 1.15))
    if elapsed > 0:
        # Aim for 90% of the requested wall-clock budget, leaving room for overhead.
        factor = (0.90 * a.target_seconds / elapsed) ** (1.0 / alpha)
        factor = max(0.5, min(100.0, factor))
        target = max(current + 1, int(current * factor))
    target = min(max(1, target), a.max_digits)
    if previous > 0 and target <= current:
        print("stop=max_digits")
        return 0
    print(f"next_digits={target}")
    with open("next_digits.txt", "w", encoding="ascii") as f: f.write(str(target))
    return 0

if __name__ == "__main__":
    sys.exit(main())
