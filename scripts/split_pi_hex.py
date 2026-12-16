#!/usr/bin/env python3
import argparse
from pathlib import Path

# Keep every GitHub Release asset comfortably below the 2 GiB limit.
CHUNK_DIGITS = 1_000_000_000
MAX_ASSET_BYTES = CHUNK_DIGITS
BLOCK_BYTES = 1_048_576
VALID_HEX = set(b"0123456789abcdefABCDEF")

parser = argparse.ArgumentParser()
parser.add_argument("source")
parser.add_argument("--output-dir", default="release-assets")
args = parser.parse_args()

source = Path(args.source)
output = Path(args.output_dir)
output.mkdir(parents=True, exist_ok=True)

# Remove stale temporary chunks from an interrupted previous run.
for stale in output.glob(".part-*.tmp"):
    stale.unlink()

with source.open("rb") as src:
    if src.read(2) != b"3.":
        raise SystemExit("expected prefix 3.")

    digit_position = 1
    chunk_start = 1
    chunk_size = 0
    destination = None

    try:
        while True:
            if destination is None:
                destination = (output / f".part-{chunk_start}.tmp").open("wb")

            raw = src.read(min(BLOCK_BYTES, MAX_ASSET_BYTES - chunk_size))
            if not raw:
                break

            data = raw.replace(b"\\n", b"").replace(b"\\r", b"")
            if any(byte not in VALID_HEX for byte in data):
                raise SystemExit("invalid hexadecimal character in input")

            if not data:
                continue

            destination.write(data)
            chunk_size += len(data)
            digit_position += len(data)

            if chunk_size == MAX_ASSET_BYTES:
                destination.close()
                end = digit_position - 1
                final_path = output / f"pi-hex-{chunk_start:010d}-{end:010d}.txt"
                Path(destination.name).rename(final_path)
                if final_path.stat().st_size > MAX_ASSET_BYTES:
                    raise SystemExit(f"asset exceeds safe size limit: {final_path}")
                destination = None
                chunk_start = digit_position
                chunk_size = 0

        if destination is not None:
            destination.close()
            if chunk_size:
                end = digit_position - 1
                final_path = output / f"pi-hex-{chunk_start:010d}-{end:010d}.txt"
                Path(destination.name).rename(final_path)
                if final_path.stat().st_size > MAX_ASSET_BYTES:
                    raise SystemExit(f"asset exceeds safe size limit: {final_path}")
            else:
                Path(destination.name).unlink(missing_ok=True)
            destination = None
    finally:
        if destination is not None and not destination.closed:
            destination.close()
