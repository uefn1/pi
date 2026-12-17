#!/usr/bin/env python3
"""Split/reassemble a large checkpoint into ordered, Release-safe raw byte parts."""
import argparse
import hashlib
import json
from pathlib import Path

LIMIT = 900_000_000
p = argparse.ArgumentParser()
p.add_argument("mode", choices=("split", "join"))
p.add_argument("source")
p.add_argument("--output-dir", default="checkpoint-parts")
p.add_argument("--output", default="checkpoint.dat")
a = p.parse_args()
src = Path(a.source)
out = Path(a.output_dir)
out.mkdir(parents=True, exist_ok=True)
if a.mode == "split":
    for old in out.glob("checkpoint-part*.part"):
        old.unlink()
    digest = hashlib.sha256()
    count = 0
    total = 0
    with src.open("rb") as f:
        while True:
            data = f.read(LIMIT)
            if not data:
                break
            name = out / f"checkpoint-part{count:05d}.part"
            name.write_bytes(data)
            digest.update(data)
            total += len(data)
            count += 1
    manifest = {"format": 1, "parts": count, "bytes": total, "sha256": digest.hexdigest()}
    (out / "checkpoint-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"split {total} bytes into {count} parts; sha256={manifest['sha256']}")
else:
    manifest_path = out / "checkpoint-manifest.json"
    if not manifest_path.exists():
        raise SystemExit("checkpoint manifest missing")
    manifest = json.loads(manifest_path.read_text())
    digest = hashlib.sha256()
    total = 0
    target = Path(a.output)
    temp = target.with_suffix(target.suffix + ".tmp")
    with temp.open("wb") as dst:
        for i in range(manifest["parts"]):
            part = out / f"checkpoint-part{i:05d}.part"
            if not part.exists():
                raise SystemExit(f"checkpoint part missing: {part.name}")
            with part.open("rb") as f:
                while True:
                    data = f.read(4 * 1024 * 1024)
                    if not data:
                        break
                    dst.write(data)
                    digest.update(data)
                    total += len(data)
    if total != manifest["bytes"] or digest.hexdigest() != manifest["sha256"]:
        temp.unlink(missing_ok=True)
        raise SystemExit("checkpoint integrity check failed (size or SHA-256 mismatch)")
    temp.replace(target)
    print(f"restored {total} bytes; sha256={digest.hexdigest()}")
