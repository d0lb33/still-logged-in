"""Pictures for phones in the browser: 4x4 ASTC blocks, a quarter of the memory.

Baked light of any strength (front, facade, lobby, street, far, sky) comes twice: as
light in blocks, h_*.tex, for chips that read that, and under its own name as its
logarithm in bytes. The blocks' own light (t_*.tex) is not squeezed at all: lights().

The files keep their name and header. Bit 30 of the count of sizes says that
blocks follow instead of four bytes a dot (src/pixels.hpp). Needs a Mac:
TextureConverter comes with Xcode. Results are kept and made again only when
their source changes. A picture whose original blocks we have keeps those,
at a size that takes no more memory than squeezing would (tools/originals.py).
"""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np

import originals

ROOT = Path(__file__).resolve().parents[1]
WIDE = 4096
BLOCKS = 0x40000000
BRIGHT = 1 << 23
LIGHT = 1 << 25            # three nine-bit numbers and their exponent: src/pixels.hpp
PAIR = 1 << 24              # two numbers of a byte each
BAKED = ("front", "facade", "lobby", "street", "far", "sky")
LEAST = 256 * 1024          # smaller ones are not worth it
# Not colours for the graphics chip, light in another form, or read by the rain as well.
RAW = {"studio_marlow.tex", "v-street.array", "water.tex"}
LAYERED = {"actor_crowd_maps.bin", "actor_sam_maps.bin"}


def candidates(source):
    for path in sorted(source.iterdir()):
        # Directions of light: too noisy to squeeze well. Light and age: not four bytes of colour.
        if path.name.startswith(("w_", "t_", "a_")):
            continue
        layered = path.suffix == ".array" or path.name in LAYERED
        if (layered or path.suffix == ".tex" or path.name.startswith("room_maps")) and path.name not in RAW and path.stat().st_size >= LEAST:
            yield path, layered


def compress(pixels, scratch):
    """Blocks of a picture whose sides are multiples of four, row by row."""
    height, width = pixels.shape[:2]
    head = struct.pack("<12s13I", b"\xabKTX 11\xbb\r\n\x1a\n", 0x04030201, 0x1401, 1, 0x1908, 0x8058, 0x1908,
                       width, height, 0, 0, 1, 1, 0)
    plain, out = scratch / "in.ktx", scratch / "out.ktx"
    plain.write_bytes(head + struct.pack("<I", pixels.nbytes) + pixels.tobytes())
    out.unlink(missing_ok=True)
    subprocess.run(["xcrun", "TextureConverter", "--compression_format=ASTC4x4", "--compression_quality=Normal",
                    "--channel_weighting=Linear", "--alpha_mode=Preserve", "--max_mipmaps=1", f"--output={out}", plain],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    data = out.read_bytes()
    fields = struct.unpack_from("<13I", data, 12)
    if fields[4] != 0x93b0 or fields[6:8] != (width, height):
        raise ValueError("Unexpected compressed picture")
    at = 64 + fields[12]
    size, = struct.unpack_from("<I", data, at)
    if size != width * height:
        raise ValueError("Unexpected compressed size")
    return np.frombuffer(data, "u1", size, at + 4).reshape(height // 4, width // 4, 16)


def light_in(data):
    """The sizes of a picture of light, as floats."""
    width, height, levels = struct.unpack_from("<3I", data)
    if levels & ~0xffff != LIGHT:
        raise ValueError("Not a picture of light. Run tools/cook_textures.sh")
    at = 12
    for level in range(levels & 0xffff):
        w, h = max(1, width >> level), max(1, height >> level)
        bits = np.frombuffer(data, "<u4", w * h, at).reshape(h, w)
        at += w * h * 4
        yield np.stack([bits & 511, bits >> 9 & 511, bits >> 18 & 511], -1) * np.exp2((bits >> 27).astype("f4") - 24)[..., None]


def coded(data):
    """The logarithm of such a picture, four bytes a dot: radiance() in shaders/street.glsl."""
    out = bytearray(struct.pack("<3I", *struct.unpack_from("<2I", data), struct.unpack_from("<I", data, 8)[0] & 0xffff))
    for light in light_in(data):
        byte = np.full((*light.shape[:2], 4), 255, "u1")
        byte[..., :3] = np.rint((np.log2(1 + 256 * light) * (255 / 16)).clip(0, 255))
        out += byte.tobytes()
    return bytes(out)


def four(data):
    """Two bytes a dot as four."""
    pair = np.frombuffer(data, "u1", offset=12).reshape(-1, 2)
    return data[:8] + struct.pack("<I", struct.unpack_from("<I", data, 8)[0] & 0xffff) + np.pad(pair, ((0, 0), (0, 2)), constant_values=255).tobytes()


def press_light(pixels, scratch):
    """As compress(), but of light."""
    height, width = pixels.shape[:2]
    head = struct.pack("<12s13I", b"\xabKTX 11\xbb\r\n\x1a\n", 0x04030201, 0x1406, 4, 0x1908, 0x8814, 0x1908,
                       width, height, 0, 0, 1, 1, 0)
    plain, out = scratch / "in.ktx", scratch / "out.ktx"
    plain.write_bytes(head + struct.pack("<I", pixels.nbytes) + pixels.tobytes())
    subprocess.run(["xcrun", "TextureConverter", "--compression_format=ASTC4x4_HDR", "--compression_quality=Highest", "--compressor=ARM",
                    "--channel_weighting=Linear", "--max_mipmaps=1", f"--output={out}", plain],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    data = out.read_bytes()
    fields = struct.unpack_from("<13I", data, 12)
    size, = struct.unpack_from("<I", data, 64 + fields[12])
    if fields[4] != 0x93b0 or fields[6:8] != (width, height) or size != width * height:
        raise ValueError("Unexpected compressed light")
    return data[64 + fields[12] + 4:][:size]


def lights(source, target):
    """`target` gets h_NAME.tex for the baked light in `source`."""
    target.mkdir(parents=True, exist_ok=True)
    for name in BAKED:
        path, out = source / f"{name}.tex", target / f"h_{name}.tex"
        stamp = path.stat()
        if out.exists() and out.stat().st_mtime_ns == stamp.st_mtime_ns:
            continue
        data = path.read_bytes()
        width, height, levels = struct.unpack_from("<3I", data)
        blocks = bytearray(struct.pack("<3I", width, height, levels & 0xffff | BLOCKS | BRIGHT))
        with tempfile.TemporaryDirectory() as directory:
            for light in light_in(data):
                h, w = light.shape[:2]
                light = np.pad(light, ((0, -h % 4), (0, -w % 4), (0, 0)), "edge")
                blocks += press_light(np.dstack([light, np.ones(light.shape[:2], "f4")]).astype("<f4"), Path(directory))
        temporary = out.with_suffix(".new")
        temporary.write_bytes(blocks)
        os.utime(temporary, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        temporary.replace(out)


def blocks_of(name, data, layered=False, press=None):
    if name[:-4] in BAKED:
        data = coded(data)
    width, height, levels = struct.unpack_from("<3I", data)
    layers = struct.unpack_from("<I", data, 12)[0] if layered else 1
    at = 16 if layered else 12
    if levels & ~0xffff:
        raise ValueError(f"{name} is not a plain picture")
    # Lay every size of every layer out on one sheet, and cut the blocks out again.
    pieces, places, x, y, row = [], [], 0, 0, 0
    for level in range(levels):
        w, h = max(1, width >> level), max(1, height >> level)
        for _ in range(layers):
            piece = np.frombuffer(data, "u1", w * h * 4, at).reshape(h, w, 4)
            at += w * h * 4
            piece = np.pad(piece, ((0, -h % 4), (0, -w % 4), (0, 0)), "edge")
            if x + piece.shape[1] > WIDE:
                x, y, row = 0, y + row, 0
            pieces.append(piece)
            places.append((x, y))
            x += piece.shape[1]
            row = max(row, piece.shape[0])
    if at != len(data):
        raise ValueError(f"{name}: unexpected size")
    sheet = np.zeros((y + row, WIDE if y else x, 4), "u1")
    for piece, (px, py) in zip(pieces, places):
        sheet[py:py + piece.shape[0], px:px + piece.shape[1]] = piece
    # Large sheets in strips along the blocks.
    with tempfile.TemporaryDirectory() as directory:
        strips = [(press or compress)(sheet[top:top + 4096], Path(directory)) for top in range(0, sheet.shape[0], 4096)]
    blocks = np.concatenate(strips)
    out = bytearray(struct.pack("<3I", width, height, levels | BLOCKS) + data[12:16 if layered else 12])
    for piece, (px, py) in zip(pieces, places):
        out += blocks[py // 4:(py + piece.shape[0]) // 4, px // 4:(px + piece.shape[1]) // 4].tobytes()
    return out


def rooms(name, data, press=None):
    """room_maps*.bin: a head of 12 bytes, then one picture after another."""
    out, at = bytearray(data[:12]), 12
    while at < len(data):
        width, height, levels = struct.unpack_from("<3I", data, at)
        dot, form = 2 if levels & PAIR else 4, levels & (LIGHT | PAIR)
        size = 12 + sum(dot * max(1, width >> i) * max(1, height >> i) for i in range(levels & 0xffff))
        picture = data[at:at + size]
        if form and press:              # the apps have the memory for light and age as they are
            out += picture
        else:
            out += blocks_of(name, coded(picture) if form == LIGHT else four(picture) if form else picture, press=press)
        at += size
    return out


def squeeze(job):
    path, layered, target = job
    stamp = path.stat()
    if target.exists() and target.stat().st_mtime_ns == stamp.st_mtime_ns:
        return 0
    data = path.read_bytes()
    out = rooms(path.name, data) if path.name.startswith("room_maps") else blocks_of(path.name, data, layered)
    temporary = target.with_suffix(".new")
    temporary.write_bytes(out)
    os.utime(temporary, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    temporary.replace(target)
    return 1


def build(source, target):
    """`target` gets the squeezed files of `source`, under the same names."""
    target.mkdir(parents=True, exist_ok=True)
    better = originals.names(source)
    jobs = [(path, layered, target / path.name) for path, layered in candidates(source) if path.name not in better]
    names = {path.name for path, _, _ in jobs}.union(better)
    for old in target.iterdir():
        if old.name not in names and not old.name.startswith("h_"):     # lights()
            old.unlink()
    with ThreadPoolExecutor(max_workers=5) as workers:
        made = sum(workers.map(squeeze, jobs))
    for name in better:
        originals.put(target / name, originals.trimmed(source / name, 4))
    jobs += [(source / name, False, target / name) for name in better]
    before, after = (sum(p.stat().st_size for p in paths) >> 20 for paths in ([j[0] for j in jobs], [j[2] for j in jobs]))
    print(f"{len(jobs)} pictures of {source.parent.name}/{source.name}: {before} to {after} MiB, {made} made anew.")


if __name__ == "__main__":
    build(ROOT / "build/content", ROOT / "build/web-astc/full")
    build(ROOT / "build/mobile/content", ROOT / "build/web-astc/small")
