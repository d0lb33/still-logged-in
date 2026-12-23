"""The materials as the native game ships them: the artists' ASTC blocks, not one of them touched.

The cooks unpack every material to plain dots, smaller, for chips that can not read ASTC
(Windows, some browsers and Android phones). Everybody else gets the blocks themselves:
sharper, in the colours the native game has, and in less memory.

keep() is called by the cooks and lays each picture whole in build/original, under the name
of its plain copy: the names count the pack's materials, so both must be made together.
The baked light of the city's blocks is h_<tile>.tex here and t_<tile>.tex plainly: not
every chip that reads ASTC reads light in it. src/blocks.cpp chooses.
cut() lays them for a phone: large sizes are left out until the picture takes no more
memory than the plain one did there, but never so many that it has fewer dots. The plain
ones were unpacked from these very sizes, so nothing can look worse than it did.
src/pixels.hpp says how the head of such a file is read. Without the cooks, this lays
the four pictures of the road that cook_textures.swift unpacks.
"""
from pathlib import Path
import struct

BUILD = Path(__file__).resolve().parents[1] / "build"
ORIGINAL = BUILD / "original"
UNTOUCHED = 1 << 26
FORMS = {0x93b0: (4, 1 << 30), 0x93b2: (5, 1 << 29), 0x93b4: (6, 1 << 28)}
SRGB = 0x20                 # what the sRGB twin's number has more
COLOUR = 1 << 27
BRIGHT = 1 << 23            # not colours but light, of any strength
PLAIN = 1 << 25 | 1 << 24   # of the plain ones: other than four bytes of colour


def lengths(width, height, levels, side):
    at = [(max(1, width >> i), max(1, height >> i)) for i in range(levels)]
    return [16 * -(-w // side) * -(-h // side) for w, h in at]


def blocks(path):
    """Header and blocks of a KTX picture, largest size first."""
    data = path.read_bytes()
    fields = struct.unpack_from("<12s13I", data)
    if fields[0] != b"\xabKTX 11\xbb\r\n\x1a\n" or fields[1] != 0x04030201 or fields[9:12] != (0, 0, 1):
        raise ValueError(f"{path} is not one flat KTX picture")
    kind, width, height, levels = fields[5], *fields[7:9], fields[12]
    colour = kind not in FORMS
    side, bit = FORMS[kind - SRGB if colour else kind]
    # The number is the same with and without. What Apple's tool notes in the file tells them apart.
    bright = BRIGHT if b"ASTC6x6_HDR" in data[64:64 + fields[13]] else 0
    at, out = 64 + fields[13], bytearray(struct.pack("<3I", width, height, levels | bit | UNTOUCHED | bright | (COLOUR if colour else 0)))
    for length in lengths(width, height, levels, side):
        if struct.unpack_from("<I", data, at)[0] != length:
            raise ValueError(f"{path}: unexpected size")
        out += data[at + 4:at + 4 + length]
        at += 4 + length
    if at != len(data):
        raise ValueError(f"{path}: something follows the picture")
    return bytes(out)


def put(path, data):
    if path.exists() and path.stat().st_size == len(data) and path.read_bytes() == data:
        return
    temporary = path.with_suffix(".new")
    temporary.write_bytes(data)
    temporary.replace(path)


def keep(pictures, family=None):
    """`pictures`: name of the plain copy -> KTX file. Older ones named family* are dropped."""
    ORIGINAL.mkdir(parents=True, exist_ok=True)
    for name, path in pictures.items():
        put(ORIGINAL / name, blocks(Path(path)))
    if family:
        for old in ORIGINAL.glob(family + "*"):
            if old.name not in pictures:
                old.unlink()


def names(source):
    """The pictures in `source` that have an original."""
    if not ORIGINAL.is_dir():
        raise SystemExit("No build/original. Run tools/prepare.sh")
    return sorted(p.name for p in ORIGINAL.iterdir() if p.suffix == ".tex" and (source / p.name).is_file())


def lights(source):
    """The blocks' own light, for which `source` has a plain copy under another name."""
    return {f"h_{p.name[2:]}": ORIGINAL / f"h_{p.name[2:]}" for p in source.glob("t_*.tex")}


def trimmed(plain, share=1):
    """The original of `plain` without the sizes too large for the memory `plain` takes, or a `share`th of it."""
    data = (ORIGINAL / plain.name).read_bytes()
    width, height, levels = struct.unpack_from("<3I", data)
    flags, levels = levels & ~0xffff, levels & 0xffff
    side = next(s for s, bit in FORMS.values() if flags & bit)
    sizes = lengths(width, height, levels, side)
    with plain.open("rb") as stream:
        w, h, n = struct.unpack("<3I", stream.read(12))
    if n & ~0xffff & ~PLAIN:
        raise ValueError(f"{plain} is not a plain picture")
    room, skip = (plain.stat().st_size - 12) / share * 1.001, 0      # the smallest sizes still take a whole block each
    while (skip + 1 < levels and sum(sizes[skip:]) > room and
           (width >> skip + 1) >= w and (height >> skip + 1) + 1 >= h):     # 985 dots halve to 492, or to 493
        skip += 1
    head = struct.pack("<3I", width >> skip, height >> skip, levels - skip | flags)
    return head + data[12 + sum(sizes[:skip]):]


def from_size(path, limit):
    """The picture without the sizes above `limit`."""
    data = path.read_bytes()
    width, height, levels = struct.unpack_from("<3I", data)
    flags, levels = levels & ~0xffff, levels & 0xffff
    sizes = lengths(width, height, levels, next(s for s, bit in FORMS.values() if flags & bit))
    skip = next(i for i in range(levels) if max(width, height) >> i <= limit)
    return struct.pack("<3I", width >> skip, height >> skip, levels - skip | flags) + data[12 + sum(sizes[:skip]):]


def cut(source, target):
    """The originals of the pictures in `source`, for a phone, in `target`."""
    target.mkdir(parents=True, exist_ok=True)
    before = after = 0
    found = names(source)
    for old in target.iterdir():
        if old.name not in found:
            old.unlink()
    for name in found:
        put(target / name, trimmed(source / name))
        before += (source / name).stat().st_size
        after += (target / name).stat().st_size
    print(f"{len(found)} pictures with the native game's own blocks: {after/1048576:.0f} MiB, plainly {before/1048576:.0f}.")


if __name__ == "__main__":
    keep({f"{name}.tex": BUILD.parents[1] / f"benchmark/Assets/{name}.ktx" for name in ("tar-color", "tar-shape", "slab-color", "slab-shape")})
