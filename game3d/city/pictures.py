"""Broken glass, crumbs, coolant, cracked paving: from drawings to small textures. /opt/miniconda3/bin/python3 city/pictures.py DRAWINGS OUT
Hair-thin lines must not drown further off, so the red of the first two smaller sizes takes the brightest of four and the later ones a little more than the mean; that is why every size is squeezed by itself and then put together."""
import struct, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image
SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
GLASS = ("windscreen_crack", "side_crumbs")            # looked at from half a metre; what lies on the road is not
for name, lines in dict(windscreen_crack=True, side_crumbs=True, crumbs=False, coolant=False, paving=True).items():
    a = np.asarray(Image.open(SRC / f"{name}.png").convert("RGB")).astype(np.float32); head = None; levels = []
    with tempfile.TemporaryDirectory() as t:
        for k in range(7):
            p, q = Path(t) / f"{k}.png", Path(t) / f"{k}.ktx"
            Image.fromarray(a.clip(0, 255).round().astype(np.uint8)).save(p)
            subprocess.run(["xcrun", "TextureConverter", f"--compression_format={'ASTC4x4' if name in GLASS else 'ASTC6x6'}", "--compression_quality=Production", "--wrap_mode=Clamp", f"--output={q}", str(p)], check=True, stdout=subprocess.DEVNULL)
            d = q.read_bytes(); n = struct.unpack_from("<I", d, 60)[0]; at = 64 + n; size = struct.unpack_from("<I", d, at)[0]
            head = head or bytearray(d[:64]); levels.append(d[at + 4:at + 4 + size])
            s = a[:a.shape[0] // 2 * 2, :a.shape[1] // 2 * 2]; four = np.stack([s[0::2, 0::2], s[1::2, 0::2], s[0::2, 1::2], s[1::2, 1::2]])
            b = four.mean(0)
            if lines: b[..., 0] = four[..., 0].max(0) if k < 2 else np.minimum(255, b[..., 0] * 1.25)
            a = b
    struct.pack_into("<I", head, 56, len(levels)); struct.pack_into("<I", head, 60, 0)
    (OUT / f"{name}.ktx").write_bytes(bytes(head) + b"".join(struct.pack("<I", len(l)) + l for l in levels))
    print(name, a.shape, len(levels), sum(map(len, levels)) // 1024, "KB")
