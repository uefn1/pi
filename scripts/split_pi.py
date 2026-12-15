#!/usr/bin/env python3
"""Split a formatted pi decimal file into 2,000,000,000-digit ASCII assets."""
import argparse
from pathlib import Path

CHUNK_DIGITS = 2_000_000_000
BLOCK = 1024 * 1024

parser = argparse.ArgumentParser()
parser.add_argument("source")
parser.add_argument("--output-dir", default="release-assets")
args = parser.parse_args()

source = Path(args.source)
outdir = Path(args.output_dir)
outdir.mkdir(parents=True, exist_ok=True)

with source.open("rb") as src:
    prefix = src.read(2)
    if prefix != b"3.":
        raise SystemExit("Expected pi output to start with '3.'")
    start = 1
    written = 0
    target = None
    try:
        while True:
            if target is None or written == CHUNK_DIGITS:
                if target is not None:
                    target.close()
                    old_path = Path(target.name)
                    new_path = outdir / f"pi-decimal-{chunk_start:010d}-{start - 1:010d}.txt"
                    old_path.rename(new_path)
                    print(f"Created {new_path.name}")
                chunk_start = start
                target = (outdir / f".pi-part-{chunk_start:010d}.tmp").open("wb")
                written = 0
            data = src.read(min(BLOCK, CHUNK_DIGITS - written))
            if not data:
                break
            data = data.replace(b"\n", b"").replace(b"\r", b"")
            if data:
                target.write(data)
                written += len(data)
                start += len(data)
        if target is not None:
            target.close()
            if written:
                old_path = Path(target.name)
                new_path = outdir / f"pi-decimal-{chunk_start:010d}-{start - 1:010d}.txt"
                old_path.rename(new_path)
                print(f"Created {new_path.name}")
            else:
                Path(target.name).unlink(missing_ok=True)
    finally:
        if target is not None and not target.closed:
            target.close()
