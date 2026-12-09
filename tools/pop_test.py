#!/usr/bin/env python3
"""pop_test.py - find sudden jumps ("pops") in a time-lapse of a day cycle.

Reads a folder of frames (frame_000.png, frame_001.png, ... sorted by name), takes the mean luminance of each frame and
looks at the step between neighbouring frames. A step is a POP when it is
  - more than --rel (default 2.5%) of the whole range of luminance across all frames, AND
  - more than --ratio (default 3) times the larger of its two neighbouring steps.
A smooth sunset has big but steady steps; a pop is one step much bigger than the steps around it.

Usage:
  python3 tools/pop_test.py <frames-folder> [--cyclic] [--pattern 'frame_*.png'] [--rel 0.025] [--ratio 3]
  python3 tools/pop_test.py --values lum.txt      one luminance number per line (no Pillow needed)
--cyclic treats the last frame as the neighbour of the first (a full 24-hour loop).
Exit 0 = no pops, 1 = pops found, 2 = could not read the input. Needs Pillow for images (pip install pillow).
"""
import argparse, glob, os, sys


def luminance(path):
    from PIL import Image, ImageStat  # imported here so --values works without Pillow
    with Image.open(path) as im:
        im = im.convert("L")
        im.thumbnail((256, 256))
        return ImageStat.Stat(im).mean[0] / 255.0


def find_pops(values, rel=0.025, ratio=3.0, cyclic=False):
    """Return a list of (i, step) where the step from frame i to frame i+1 is a pop."""
    n = len(values)
    if n < 3:
        return []
    rng = max(values) - min(values)
    if rng <= 0:
        return []
    m = n if cyclic else n - 1                      # number of steps
    steps = [abs(values[(i + 1) % n] - values[i]) for i in range(m)]
    pops = []
    for i, s in enumerate(steps):
        nb = []
        if cyclic or i > 0:
            nb.append(steps[(i - 1) % m])
        if cyclic or i < m - 1:
            nb.append(steps[(i + 1) % m])
        biggest = max(nb) if nb else 0.0
        if s > rel * rng and s > ratio * biggest:
            pops.append((i, s))
    return pops


def main(argv=None):
    ap = argparse.ArgumentParser(description="Report sudden jumps between frames of a time-lapse.")
    ap.add_argument("folder", nargs="?", help="folder of frames")
    ap.add_argument("--pattern", default="frame_*.png")
    ap.add_argument("--values", help="text file with one luminance value per line instead of images")
    ap.add_argument("--rel", type=float, default=0.025, help="minimum step as a fraction of the whole range")
    ap.add_argument("--ratio", type=float, default=3.0, help="minimum step as a multiple of the larger neighbour step")
    ap.add_argument("--cyclic", action="store_true", help="the frames loop (last frame is next to the first)")
    a = ap.parse_args(argv)

    if a.values:
        with open(a.values) as f:
            values = [float(x) for x in f.read().split()]
        names = [str(i) for i in range(len(values))]
    elif a.folder:
        files = sorted(glob.glob(os.path.join(a.folder, a.pattern)))
        if len(files) < 3:
            print(f"pop_test: need at least 3 frames matching {a.pattern} in {a.folder}")
            return 2
        try:
            values = [luminance(f) for f in files]
        except ImportError:
            print("pop_test: Pillow is not installed (pip install pillow), or pass --values")
            return 2
        names = [os.path.basename(f) for f in files]
    else:
        ap.print_help()
        return 2

    pops = find_pops(values, a.rel, a.ratio, a.cyclic)
    rng = max(values) - min(values)
    print(f"pop_test: {len(values)} frames, luminance range {rng:.4f}, pop threshold {a.rel * rng:.4f} and {a.ratio:g}x neighbours")
    for i, s in pops:
        j = (i + 1) % len(values)
        print(f"  POP {names[i]} -> {names[j]}: step {s:.4f} ({values[i]:.4f} -> {values[j]:.4f})")
    print("pop_test: CLEAN" if not pops else f"pop_test: {len(pops)} pop(s)")
    return 1 if pops else 0


if __name__ == "__main__":
    sys.exit(main())
