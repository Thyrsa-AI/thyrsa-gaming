#!/usr/bin/env python3
"""check_retention.py - keep the newest check runs whole; pack older runs' pictures into one tar per run.

Check shots add up fast (hundreds of MB a build). This keeps the newest KEEP runs untouched and, for older runs, moves every
picture/video into ARCHIVE/<run>.tar (one file per run, kind to disks short of inodes). tar --remove-files deletes each original
only after writing it; the tar is then listed back and checked file by file. Text files (reports, sheets/INDEX) stay in place,
with PACKED.txt saying how to restore:  tar -xf ARCHIVE/<run>.tar -C RUNS

Usage: check_retention.py RUNS ARCHIVE [--keep 5] [--apply]     (default: dry run)
"""
import argparse, subprocess
from pathlib import Path

HEAVY = {".png", ".jpg", ".jpeg", ".mp4", ".webm", ".exr"}

def heavy_files(run):
    return sorted(p for p in run.rglob("*") if p.is_file() and p.suffix.lower() in HEAVY and p.parent.name != "sheets")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("runs"); ap.add_argument("archive")
    ap.add_argument("--keep", type=int, default=5); ap.add_argument("--apply", action="store_true"); a = ap.parse_args()
    root, arch = Path(a.runs).resolve(), Path(a.archive).resolve()
    runs = sorted((p for p in root.iterdir() if p.is_dir()), key=lambda p: p.name)
    old = runs[:-a.keep] if a.keep > 0 else runs
    todo = [(r, hf, sum(p.stat().st_size for p in hf)) for r in old for hf in [heavy_files(r)] if hf]
    print(f"{len(runs)} runs; keeping the newest {a.keep} whole; {len(todo)} older runs to pack, {sum(t[2] for t in todo) / 1e9:.2f} GB")
    if not a.apply:
        for r, hf, size in todo[:5]: print(f"  would pack {r.name}: {len(hf)} files, {size / 1e6:.0f} MB")
        print("dry run: add --apply to pack"); return 0
    arch.mkdir(parents=True, exist_ok=True); freed = 0; bad = 0
    for r, hf, size in todo:
        tar = arch / f"{r.name}.tar"; rel = [str(p.relative_to(root)) for p in hf]
        if tar.exists(): print(f"  {r.name}: {tar.name} already exists, skipped"); continue
        lst = arch / f".{r.name}.list"; lst.write_text("\n".join(rel) + "\n")
        res = subprocess.run(["tar", "-cf", str(tar), "-C", str(root), "--remove-files", "-T", str(lst)], capture_output=True, text=True)
        listed = set(subprocess.run(["tar", "-tf", str(tar)], capture_output=True, text=True).stdout.split("\n")); lst.unlink()
        missing = [x for x in rel if x not in listed]
        if res.returncode != 0 or missing:
            bad += 1; print(f"  {r.name}: CHECK FAILED ({res.stderr.strip()[:120]}; {len(missing)} missing): inspect {tar}"); continue
        (r / "PACKED.txt").write_text(f"pictures packed into {tar} ({len(rel)} files). Restore: tar -xf {tar} -C {root}\n")
        freed += size; print(f"  packed {r.name}: {len(rel)} files, {size / 1e6:.0f} MB")
    print(f"freed {freed / 1e9:.2f} GB"); return 1 if bad else 0

if __name__ == "__main__": raise SystemExit(main())
