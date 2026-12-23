"""Pictures for the iPhone and Android apps: 4x4 ASTC at the best quality, and only where nobody can see it.

Those whose original blocks the native game has are not squeezed again: tools/originals.py.

Every picture is unpacked again and compared with the original dot by dot. One which
loses more than the limits below stays as it was. The results lie in build/phone-astc,
the figures of all of them in build/phone-astc.json. Needs a Mac, like squeeze_web.py.
"""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np

import originals
import squeeze_web as web

ROOT = Path(__file__).resolve().parents[1]
QUALITY = "Highest"
# Out of 255, in every channel: the mean, what one dot in a thousand may exceed, and the mean of the worst 16x16 patch.
MEAN, RARE, PATCH = .5, 8, 4
CUT = 2                     # the last channel often says where there are holes: a leaf must keep its edge
RULE = 1                    # raise it when the way of squeezing changes


def ktx(path):
    data = path.read_bytes()
    fields = struct.unpack_from("<13I", data, 12)
    at = 64 + fields[12]
    size, = struct.unpack_from("<I", data, at)
    return fields, np.frombuffer(data, "u1", size, at + 4)


class Kept:
    """Squeezes as web.compress does, better, and notes what is lost."""
    def __init__(self):
        self.lost = []

    def __call__(self, pixels, scratch):
        height, width = pixels.shape[:2]
        head = struct.pack("<12s13I", b"\xabKTX 11\xbb\r\n\x1a\n", 0x04030201, 0x1401, 1, 0x1908, 0x8058, 0x1908,
                           width, height, 0, 0, 1, 1, 0)
        plain, out, back = scratch / "in.ktx", scratch / "out.ktx", scratch / "back.ktx"
        plain.write_bytes(head + struct.pack("<I", pixels.nbytes) + pixels.tobytes())
        for path in (out, back):
            path.unlink(missing_ok=True)
        subprocess.run(["xcrun", "TextureConverter", "--compression_format=ASTC4x4", f"--compression_quality={QUALITY}",
                        "--compressor=ARM", "--decompressor=ARM", "--channel_weighting=Linear", "--alpha_mode=Preserve",
                        "--decompression_format=RGBA8", "--max_mipmaps=1", f"--decompressed={back}", f"--output={out}", plain],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        fields, blocks = ktx(out)
        if fields[4] != 0x93b0 or fields[6:8] != (width, height) or blocks.size != width * height:
            raise ValueError("Unexpected compressed picture")
        fields, seen = ktx(back)
        if fields[6:8] != (width, height) or seen.size != pixels.nbytes:
            raise ValueError("Unexpected decompressed picture")
        self.lost.append(np.abs(seen.reshape(pixels.shape).astype("i2") - pixels).astype("u1"))
        return blocks.reshape(height // 4, width // 4, 16)


def figures(lost):
    """Over each channel: the mean loss, the loss only one dot in a thousand exceeds, and the worst patch of 16x16."""
    mean, rare, patch = np.zeros(4), np.zeros(4), np.zeros(4)
    count = sum(p.shape[0] * p.shape[1] for p in lost)
    tally = np.zeros((4, 256), "i8")
    for p in lost:
        for c in range(4):
            tally[c] += np.bincount(p[..., c].ravel(), minlength=256)
        h, w = (n // 16 * 16 for n in p.shape[:2])
        if h and w:
            tiles = p[:h, :w].reshape(h // 16, 16, w // 16, 16, 4).mean(axis=(1, 3))
            patch = np.maximum(patch, tiles.max(axis=(0, 1)))
    for c in range(4):
        mean[c] = (tally[c] * np.arange(256)).sum() / count
        rare[c] = np.searchsorted(np.cumsum(tally[c]), .999 * count)
    return {"mean": mean.round(3).tolist(), "rare": rare.tolist(), "patch": patch.round(2).tolist()}


def good(found):
    return found["rare"][3] <= CUT and max(found["mean"]) <= MEAN and max(found["rare"]) <= RARE and max(found["patch"]) <= PATCH


def squeeze(job):
    path, layered, target, known = job
    stamp = path.stat()
    if known and known["from"] == [stamp.st_size, stamp.st_mtime_ns, RULE] and (target.exists() or not good(known)):
        return path.name, known, False
    data, kept = path.read_bytes(), Kept()
    out = (web.rooms(path.name, data, kept) if path.name.startswith("room_maps")
           else web.blocks_of(path.name, data, layered, kept))
    found = {"from": [stamp.st_size, stamp.st_mtime_ns, RULE], **figures(kept.lost)}
    if good(found):
        temporary = target.with_suffix(".new")
        temporary.write_bytes(out)
        temporary.replace(target)
    return path.name, found, True


def build(source, target):
    target.mkdir(parents=True, exist_ok=True)
    book = target.with_suffix(".json")
    known = json.loads(book.read_text()) if book.exists() else {}
    better = set(originals.names(source))
    jobs = [(p, layered, target / p.name, known.get(p.name)) for p, layered in web.candidates(source) if p.name not in better]
    with ThreadPoolExecutor(max_workers=4) as workers:
        done = list(workers.map(squeeze, jobs))
    names = {name for name, found, _ in done if good(found)}
    for old in target.iterdir():
        if old.name not in names:
            old.unlink()
    book.write_text(json.dumps({name: found for name, found, _ in done}, indent=0))
    size = lambda keep: sum(found["from"][0] for _, found, _ in done if good(found) == keep) / 1048576
    print(f"{len(done)} pictures measured, {sum(new for _, _, new in done)} anew: {len(names)} of them squeezed, "
          f"{size(True):.0f} to {size(True)/4:.0f} MiB. {size(False):.0f} MiB would lose too much and stay as they are.")


if __name__ == "__main__":
    build(ROOT / "build/mobile/content", ROOT / "build/phone-astc")
