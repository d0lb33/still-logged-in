"""tools/sheet.py RUN OUT [from] [count] [columns]   the automatic player's pictures on one page"""
import sys, glob
from PIL import Image, ImageDraw
run, out = sys.argv[1:3]; a, n, k = (int(x) for x in (sys.argv[3:] + ["0", "12", "3"][len(sys.argv) - 3:]))
f = sorted(glob.glob(f"build/play/{run}/*.png"))[a:a + n]
W, H = 1920 // k, 1080 // k
o = Image.new("RGB", (W * k, H * ((len(f) + k - 1) // k)))
for i, p in enumerate(f):
    o.paste(Image.open(p).convert("RGB").resize((W, H)), (i % k * W, i // k * H))
    ImageDraw.Draw(o).text((i % k * W + 8, i // k * H + 6), p.split("/")[-1], fill=(255, 255, 0))
o.save(out)
