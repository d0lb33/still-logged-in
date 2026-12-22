"""Places a walker can see but never reach: open ground under the sky that is shut off from the streets.   /opt/miniconda3/bin/python3 city/cut_off.py [least m2]
Run after city/join.py. Prints each, largest first, and marks them on build/cut_off.png."""
import json, struct, sys
import numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage as nd
R = Path(__file__).resolve().parents[1]; F = 0.25; least = float(sys.argv[1]) if len(sys.argv) > 1 else 12
c = json.loads((R / "packs/city/city.json").read_text()); X0, Y0, X1, Y1 = c["bounds"]
W, H = round((X1 - X0) / F), round((Y1 - Y0) / F)
solid = np.zeros((H, W), bool)
for b in c["blocks"]:
    q = np.load(R / "build/city" / b["name"] / "solid.npz")["cells"]; i, j = q[:, 0] // 2 - round(X0 / F), q[:, 1] // 2 - round(Y0 / F); k = (i >= 0) & (i < W) & (j >= 0) & (j < H); solid[j[k], i[k]] = True
d = (R / "packs/city/ground.bin").read_bytes(); g = np.frombuffer(d[8:], "u1").reshape(H, W, 3); free = g[..., 0] > 0
d = (R / "packs/city/roof.bin").read_bytes(); w, h = struct.unpack("<II", d[:8]); roof = np.kron(np.frombuffer(d[8:], "<f2").reshape(h, w), np.ones((2, 2)))[:H, :W]
sky = roof < -50
from PIL import ImageDraw
def mask(shapes):
    im = Image.new("L", (W, H)); dr = ImageDraw.Draw(im)
    for s in shapes:
        p = s["poly"] if isinstance(s, dict) else s
        if len(p) > 2: dr.polygon([((x - X0) / F - 0.5, (y - Y0) / F - 0.5) for x, y in p], fill=1)
        for hole in (s.get("holes", []) if isinstance(s, dict) else []): dr.polygon([((x - X0) / F - 0.5, (y - Y0) / F - 0.5) for x, y in hole], fill=0)
    return np.array(im) > 0
land = mask([c["land"]]) & ~mask([c["canal"], c["water"]])
wide = nd.distance_transform_edt(~solid) * F > 0.30                       # room for a body
reach = nd.binary_dilation(free, iterations=2)
lab, n = nd.label(wide & land & ~reach & sky)
size = np.bincount(lab.ravel()) * F * F
im = np.stack([np.where(free, 90, np.where(solid, 200, 25)).astype(np.uint8)] * 3, -1)
for k in np.argsort(-size):
    if k == 0 or size[k] < least: continue
    y, x = np.nonzero(lab == k); px, py = X0 + (x.mean() + .5) * F, Y0 + (y.mean() + .5) * F
    here = min(c["blocks"], key=lambda b: np.hypot(max(b["box"][0] - px, px - b["box"][2], 0), max(b["box"][1] - py, py - b["box"][3], 0)))["name"]
    print(f"{size[k]:7.0f} m2  {here:13s} middle {px:7.1f} {py:7.1f}   x {X0 + x.min() * F:.0f}..{X0 + x.max() * F:.0f}  y {Y0 + y.min() * F:.0f}..{Y0 + y.max() * F:.0f}"); im[lab == k] = (255, 60, 40)
Image.fromarray(im[::-1]).save(R / "build/cut_off.png")
