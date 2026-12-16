#!/usr/bin/env python3
import argparse
from pathlib import Path
CHUNK=2_000_000_000
BLOCK=1_048_576
p=argparse.ArgumentParser()
p.add_argument("source");p.add_argument("--output-dir",default="release-assets")
a=p.parse_args();src=Path(a.source);out=Path(a.output_dir);out.mkdir(parents=True,exist_ok=True)
with src.open("rb") as f:
 if f.read(2)!=b"3.": raise SystemExit("expected prefix 3.")
 pos=1;count=0;dst=None
 try:
  while True:
   if dst is None or count==CHUNK:
    if dst:
     dst.close();Path(dst.name).rename(out/f"pi-hex-{start:010d}-{pos-1:010d}.txt")
    start=pos;count=0;dst=(out/f".part-{start}.tmp").open("wb")
   data=f.read(min(BLOCK,CHUNK-count))
   if not data: break
   data=data.replace(b"\n",b"").replace(b"\r",b"")
   if any(x not in b"0123456789abcdefABCDEF" for x in data): raise SystemExit("invalid hex character")
   dst.write(data);count+=len(data);pos+=len(data)
  if dst:
   dst.close()
   if count: Path(dst.name).rename(out/f"pi-hex-{start:010d}-{pos-1:010d}.txt")
   else: Path(dst.name).unlink(missing_ok=True)
 finally:
  if dst and not dst.closed: dst.close()
