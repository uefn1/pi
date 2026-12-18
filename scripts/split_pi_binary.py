#!/usr/bin/env python3
"""Split packed binary π output into Release-safe numbered assets."""
import argparse
from pathlib import Path

LIMIT = 900_000_000
p = argparse.ArgumentParser()
p.add_argument("source")
p.add_argument("--output-dir", default="release-assets")
a = p.parse_args()
src = Path(a.source)
out = Path(a.output_dir)
out.mkdir(parents=True, exist_ok=True)
for old in out.glob("pi-binary-part*.bin"):
    old.unlink()
with src.open("rb") as f:
    index = 1
    while True:
        data = f.read(LIMIT)
        if not data:
            break
        target = out / f"pi-binary-part{index}.bin"
        target.write_bytes(data)
        if target.stat().st_size > LIMIT:
            raise SystemExit(f"asset too large: {target}")
        index += 1
if index == 1:
    raise SystemExit("binary output is empty")
print(f"split {src.stat().st_size} bytes into {index - 1} release assets")