"""Pictures onto one page:  sheet.py OUT.jpg WIDTH COLUMNS file file ..."""
import sys
from PIL import Image, ImageDraw
out, w, n, f = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
i = [Image.open(p).convert("RGB") for p in f]; i = [q.resize((w, q.height * w // q.width)) for q in i]; h = max(q.height for q in i)
o = Image.new("RGB", (w * n, h * -(-len(i) // n)))
for k, q in enumerate(i): o.paste(q, (k % n * w, k // n * h)); ImageDraw.Draw(o).text((k % n * w + w // 2 - 40, k // n * h + 4), f[k].split("/")[-1], fill=(255, 255, 0))
o.save(out, quality=90)
