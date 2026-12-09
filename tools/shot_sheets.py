#!/usr/bin/env python3
"""shot_sheets.py - one picture per area: this build next to the last two builds that have the same views.

Usage: shot_sheets.py RUN_DIR
  RUN_DIR holds one build's CheckShots output (PNGs + shot_plan.json); its sibling folders are earlier builds (sorted by name,
  so name runs by date: 20260101-120000). Writes RUN_DIR/sheets/: 00-overview.jpg (every view of this build, grouped by area,
  with frame times), <NN>-<area>.jpg (two builds ago | last build | this build) and INDEX.txt. Needs Pillow.
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H, PAD, LAB = 640, 360, 8, 26

def build_of(run):
    """the build label: RUN/build.txt if your build script writes one (e.g. "b42 v1.3.0"), else the folder name"""
    f = run / "build.txt"
    return f.read_text().strip().splitlines()[0][:40] if f.exists() and f.read_text().strip() else run.name

def font(sz):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",):
        try: return ImageFont.truetype(f, sz)
        except Exception: pass
    return ImageFont.load_default()

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    run = Path(sys.argv[1]).resolve(); ROOT = run.parent
    plan = run / "shot_plan.json"
    if not plan.exists(): print(f"sheets: no shot_plan.json in {run.name} (CheckShots ran without a plan)"); return
    shots = json.loads(plan.read_text())["shots"]
    prev = [r for r in sorted(ROOT.iterdir(), key=lambda p: p.name) if r.name < run.name and (r / "shot_plan.json").exists()][-2:]
    cols = prev + [run]; labels = [build_of(r) for r in prev] + [build_of(run) + " (this build)"]
    out = run / "sheets"; out.mkdir(exist_ok=True)
    areas = []
    for s in shots:
        key = ("focus-" + s["set"]) if s["set"] != "core" else s["area"]
        if key not in areas: areas.append(key)
    idx = [f"run {run.name} | columns: {' | '.join(labels)}"]
    f1, f2 = font(18), font(15)
    for n, area in enumerate(areas, 1):
        rows = [s for s in shots if (("focus-" + s["set"]) if s["set"] != "core" else s["area"]) == area]
        sheet = Image.new("RGB", (len(cols) * (W + PAD) + PAD, LAB + len(rows) * (H + LAB + PAD) + PAD), (255, 255, 255))
        d = ImageDraw.Draw(sheet)
        for c, lab in enumerate(labels): d.text((PAD + c * (W + PAD), 4), lab, font=f1, fill=(176, 140, 52) if c == len(cols) - 1 else (90, 90, 90))
        for r, s in enumerate(rows):
            y = LAB + r * (H + LAB + PAD); ms = s.get("ms", -1)
            d.text((PAD, y + 4), s["file"][:-4] + (f"   {ms:.1f} ms a frame" if ms and ms > 0 else ""), font=f2, fill=(17, 17, 17))
            for c, col in enumerate(cols):
                p = col / s["file"]; x = PAD + c * (W + PAD)
                if p.exists(): sheet.paste(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), (x, y + LAB))
                else: d.rectangle((x, y + LAB, x + W, y + LAB + H), outline=(200, 200, 200)); d.text((x + 12, y + LAB + 12), "not in that build", font=f2, fill=(150, 150, 150))
        name = f"{n:02d}-{area}.jpg"; sheet.save(out / name, quality=86)
        idx.append(f"{name}: {len(rows)} views")
    # 00-overview: every view of THIS build on one page, grouped by area, with its frame time (the one picture to open first)
    tw, th, cols_n = 384, 216, 5; groups = [(a, [s for s in shots if (("focus-" + s["set"]) if s["set"] != "core" else s["area"]) == a]) for a in areas]
    rows_n = sum((len(g) + cols_n - 1) // cols_n for _, g in groups); ov = Image.new("RGB", (PAD + cols_n * (tw + PAD), LAB + rows_n * (th + LAB + PAD) + len(groups) * LAB + PAD), (255, 255, 255))
    d = ImageDraw.Draw(ov); y = 4; d.text((PAD, y), f"{labels[-1]}: {len(shots)} views", font=f1, fill=(176, 140, 52)); y += LAB
    for a, g in groups:
        d.text((PAD, y), a.upper(), font=f1, fill=(17, 17, 17)); y += LAB
        for k, s in enumerate(g):
            x = PAD + (k % cols_n) * (tw + PAD); yy = y + (k // cols_n) * (th + LAB + PAD); p = run / s["file"]
            if p.exists(): ov.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (x, yy))
            ms = s.get("ms", -1); d.text((x, yy + th + 3), s["file"][:-4][:34] + (f"  {ms:.0f} ms" if ms and ms > 0 else ""), font=f2, fill=(90, 90, 90))
        y += ((len(g) + cols_n - 1) // cols_n) * (th + LAB + PAD)
    ov.save(out / "00-overview.jpg", quality=84)
    ms = [s["ms"] for s in shots if s.get("ms", -1) > 0]
    if ms: idx.append(f"speed (core views): average {sum(ms) / len(ms):.1f} ms, worst {max(ms):.1f} ms ({max(shots, key=lambda s: s.get('ms', -1))['file']})")
    (out / "INDEX.txt").write_text("\n".join(idx) + "\n")
    print(f"sheets: {len(areas)} area sheets -> {out} (vs {', '.join(labels[:-1]) or 'no earlier plan builds yet'})")

if __name__ == "__main__": main()
