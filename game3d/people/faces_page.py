"""Heads side by side, in the game's own drawing: python3 people/faces_page.py OUT.png NAME NAME ... Needs build/sandbox/People.app (tools/sandbox.sh); a copy of it is used, with the heads as people/face.sh last made them."""
import shutil, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
R = Path(__file__).resolve().parents[1]; A = R / "build/people/People.app"; out, who = Path(sys.argv[1]), sys.argv[2:]; W, H = 520, 600
if not A.exists(): shutil.copytree(R / "build/sandbox/People.app", A, symlinks=True)
for n in who:
    d = A / "Contents/Resources/people" / n
    if d.exists(): shutil.rmtree(d)
    shutil.copytree(R / "build/faces" / n, d, ignore=shutil.ignore_patterns("in"))
rows = (("studio", 0), ("studio", -45), ("seat", -30)); o = Image.new("RGB", (W * len(who), H * len(rows)))
for i, n in enumerate(who):
    for k, (place, turn) in enumerate(rows):
        f = R / f"build/people/tmp/one_{n}.png"; f.unlink(missing_ok=True); subprocess.run([A / "Contents/MacOS/People", "-shot", f, "-who", n, "-still", "-size", f"{W}x{H}", "-light", place, "-round", str(turn), "-far", "0.72"], capture_output=True)
        if f.exists(): p = Image.open(f).convert("RGB"); ImageDraw.Draw(p).text((8, 8), n, fill="white"); o.paste(p, (i * W, k * H))
        else: print(n, "gave no picture")
o.save(out); print(out, o.size)
