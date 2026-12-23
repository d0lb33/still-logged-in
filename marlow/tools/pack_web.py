"""Pack Marlow's cooked, flat content directory into cacheable browser assets."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import struct
import tempfile

import squeeze_web

ROOT = Path(__file__).resolve().parents[1]
CHUNK = 24 * 1024 * 1024
# The game opens in these steps (main.cpp, opening). The page unpacks one at a
# time, so it never holds all of the files. The quay spawn sees the detailed
# streets nearest the Marlow immediately. What the game asks for by name later
# (prepareBlock) is downloaded with them and stays packed until then.
# A key with a dash comes as "astc" or "plain", one with a tilde as "hdr" or "ldr".
PARTS = (("street",), ("rooms", "rooms~"), ("people",), ("city",), ("story",),
         ("t_quay", "t_marlow", "t_gusset", "t_terrace"))
KINDS = {"-": ("astc", "plain"), "~": ("hdr", "ldr")}
JULES = ("parka", "jeans", "hand_jules", "jules_", "eye_hazel")
LEAF, LEAF_END = 1 << 20, 1024      # narration.cpp


def part(name):
    stem = name.rsplit(".", 1)[0]
    if name.startswith("metal/"):
        return "rooms~hdr"
    if name.startswith("room_maps"):
        return "rooms~ldr"
    if name.startswith("room_") and name != "room_light.dat":
        return "rooms"
    if name.startswith(("actor_jules_hand-", "jules_hands")):
        return "hands"
    if name == "actor_jules_body.bin" or name.startswith(tuple(p + q for p in ("actor_worn_", "actor_wear_") for q in JULES)):
        return "jules_body"
    if name == "actor_sam_body.bin" or name.startswith(("actor_worn_", "actor_wear_")):
        return "sam_body"
    if name.startswith("actor_jules_"):
        return "jules"
    if name.startswith("actor_sam"):
        return "sam"
    if name.startswith(("wreck", "spill")):
        return "wreck"
    if name.startswith(("long_", "bent-", "v_")):
        return stem
    if name.startswith("actor_") or name in ("phone.bin", "studio_marlow.tex", "room_light.dat"):
        return "people"
    if name.startswith(("c_", "f_", "t_", "w_", "s_")) or name == "tiles.bin":
        return "city"
    if name.startswith(("episode", "voices", "sounds", "city_map", "city.font", "phone.art")):
        return "story"
    return "street"


def label(path):
    return "metal/" + path.name if path.parent.name == "metal" else path.name


def voices(source, out):
    """The lines and the recording in pieces of a megabyte, and an index of them."""
    bank, reel = (source / "episode.pcm").read_bytes(), (source / "episode.ima").read_bytes()
    out.mkdir(parents=True, exist_ok=True)
    if bank[:4] != b"MRV3":
        raise SystemExit("Old voice bank. Run tools/episode.sh")
    count, = struct.unpack_from("<I", bank, 4)
    index, at = bytearray(bank[:12] + struct.pack("<II", len(bank), len(reel))), 12
    for _ in range(count):
        index += bank[at:at + 64]
        frames, _, wide, form = struct.unpack_from("<4I", bank, at + 48)
        at += 64 + wide * (frames * 2 if form == 0 else (frames + 2040) // 2041 * 1024 if form == 1 else (frames + 125) // 126 * 128)
    if at != len(bank):
        raise SystemExit("Invalid voice bank")
    whole = bank + bytes(-len(bank) % LEAF) + reel
    whole += bytes(-len(whole) % LEAF + LEAF_END)
    files = {"voices.idx": bytes(index)}
    for i in range(len(whole) // LEAF):
        files[f"v_{i:03}"] = whole[i * LEAF:(i + 1) * LEAF + LEAF_END]
    for old in out.iterdir():
        if old.name not in files:
            old.unlink()
    for name, data in files.items():
        (out / name).write_bytes(data)
    return [out / name for name in files]


# Nothing the browser version opens.
UNUSED = {"nav.bin", "v-probes.array", "emitters.dat", "hud.font", "episode.pcm", "episode.ima"}


def bundles(sources, spoken):
    """Files by what asks for them. Of a name in several of `sources`, the first counts; the last has every file."""
    files = {}
    for p in [*sources[-1].iterdir(), *(sources[-1] / "metal").iterdir()]:
        name = label(p)
        if p.is_file() and not p.name.startswith(".") and name not in UNUSED and p.suffix not in (".pcm", ".ulaw"):
            files[name] = next(q for q in (s / name for s in sources) if q.is_file())
    files.update((p.name, p) for p in spoken)
    result = {}
    # Strangers whole, and what each of them wears: fetched when somebody comes near.
    for i in range(1, 11):
        if f"actor_p{i:02}_near.bin" not in files:
            raise SystemExit(f"Missing whole stranger {i}. Run tools/episode.sh")
        result[f"p_{i:02}"] = [files.pop(f"actor_p{i:02}_near.bin")]
    # Every picture that lies here twice: as ASTC for browsers that read it, plainly for the others.
    friends = {name[len("actor_worn_"):-4] for name in files if name.startswith("actor_worn_")}
    astc, plain = [], []
    for name in sorted(files):
        if not name.endswith(".astc") or name.startswith("metal/"):
            continue
        stem = name[:-5]
        if stem.startswith("actor_wear_"):
            wear = stem[len("actor_wear_"):]
            if wear not in friends:
                result["wear_" + wear] = [files.pop(name)]
                continue
            other = f"actor_worn_{wear}.bin"
        else:
            other = stem + ".bin"
        if other not in files:
            raise SystemExit(f"{name} has no plain copy")
        astc.append(files.pop(name))
        plain.append(files.pop(other))
    for kind, pictures in (("astc", astc), ("plain", plain)):
        for path in pictures:
            result.setdefault(f"{part(path.name)}-{kind}", []).append(path)
    for name in ("tiles.bin", "street.bin", "ground.bin", "roads.dat", "rays.bin",
                 "vehicles.bin", "v-cabin.array", "wind.tex", "sounds.bank", "sounds.dat", "plan.dat", "loose.bin", "city.font",
                 "room_lobby.bin", "room_upstairs.bin", "actor_sam.bin", "jules_hands.bin", "phone.bin", "phone.art", "room_light.dat", "laptop.dat", "doorstep.bin",
                 "actor_jules_face.bin", "actor_jules_groom.bin", "actor_jules_body.bin", "actor_sam_body.bin",
                 "crowd.dat", "actor_crowd_maps.bin", *(f"actor_p{i:02}_far.bin" for i in range(1,11)),
                 "episode.ui", "voices.idx", "metal/rooms.bin", "metal/probes.bin", "metal/lobby.astc", "metal/upstairs.astc",
                 "frames.dat", "uproot.dat", "bent-halden.bin", "bent-haldenbay.bin", "bent-art.bin"):
        if name not in files:
            raise SystemExit(f"Missing {sources[-1] / name}. Run tools/prepare.sh first.")
    index = files["tiles.bin"].read_bytes()
    count, = struct.unpack_from("<I", index)
    if not 0 < count < 100 or len(index) != 4 + count * 40:
        raise ValueError("Invalid city block index")
    for tile, in struct.iter_unpack("<24s16x", index[4:]):
        name = tile.rstrip(b"\0").decode("ascii")
        pair = [files.pop(prefix + name + suffix) for prefix, suffix in (("w_", ".tex"), ("s_", ".bin"))
                if prefix + name + suffix in files]
        for suffix in (".bin", ".tex"):
            if "f_" + name + suffix not in files:
                raise ValueError(f"Missing distant block {name}")
            pair.append(files.pop("t_" + name + suffix))
        result["t_" + name] = pair
    for path in sorted(files.values(), key=label):
        result.setdefault(part(label(path)), []).append(path)
    if not all(key in result for step in PARTS for key in step if key[-1] not in KINDS):
        raise ValueError("The city pack is missing the Marlow spawn")
    return result


def split(paths):
    # Keep pieces in file order. A large texture may span several requests,
    # while many small sound effects can travel in a single request.
    part, remaining = [], CHUNK
    for path in paths:
        size = path.stat().st_size
        if not 0 < size <= 128 * 1024 * 1024:
            raise ValueError(f"Invalid asset size: {path}")
        offset = 0
        while offset < size:
            length = min(size - offset, remaining)
            part.append([label(path), offset, length])
            offset += length
            remaining -= length
            if remaining == 0:
                yield part
                part, remaining = [], CHUNK
    if part:
        yield part


def store(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(data)
    tmp = Path(temp.name)
    tmp.chmod(0o644)
    tmp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "build/content")
    parser.add_argument("--mobile-source", type=Path, default=ROOT / "build/mobile/content")
    parser.add_argument("--out", type=Path, default=ROOT / "build/web")
    parser.add_argument("--verify", action="store_true", help="compare every packed byte with the source")
    args = parser.parse_args()
    if not args.mobile_source.is_dir():
        raise SystemExit("Missing mobile content. Run python3 tools/stage_mobile.py first.")
    small = ROOT / "build/web-astc"
    squeeze_web.build(args.source, small / "full")
    squeeze_web.build(args.mobile_source, small / "small")
    spoken = voices(args.source, ROOT / "build/web-voices")
    # Computers get every picture as it is. Phones get blocks, which take a quarter of the memory.
    profiles = {
        "manifest": bundles([args.source], spoken),
        "mobile": bundles([args.mobile_source, args.source], spoken),
        "phone-full": bundles([small / "full", args.source], spoken),
        "phone": bundles([small / "small", args.mobile_source, args.source], spoken),
    }
    first = profiles["manifest"]
    # Put unchanged files first, so a smaller texture can't shift the
    # subsequent chunk boundaries and duplicate whole packs on the server.
    for groups in profiles.values():
        if groups.keys() != first.keys() or any([label(p) for p in groups[k]] != [label(p) for p in first[k]] for k in first):
            raise ValueError("Different city inventories. Run python3 tools/stage_mobile.py")
    for key in first:
        changing = {label(p) for i, p in enumerate(first[key]) if len({groups[key][i].stat().st_size for groups in profiles.values()}) > 1}
        for groups in profiles.values():
            groups[key].sort(key=lambda p: label(p) in changing)
    directory = args.out / "assets"
    directory.mkdir(parents=True, exist_ok=True)

    def encode(where, parts):
        raw = bytearray()
        for name, offset, length in parts:
            with where[name].open("rb") as stream:
                stream.seek(offset)
                piece = stream.read(length)
            if len(piece) != length:
                raise ValueError(f"Incomplete asset {name}")
            raw.extend(piece)
        # Use a neutral suffix so static hosts won't treat the gzip container
        # as an HTTP Content-Encoding and transparently inflate it twice.
        path = directory / (hashlib.sha256(raw).hexdigest() + ".pak")
        if not path.exists():
            store(path, gzip.compress(raw, compresslevel=3, mtime=0))
        if args.verify and gzip.decompress(path.read_bytes()) != raw:
            raise ValueError(f"Verification failed: {path}")
        return {"path": path.name, "bytes": path.stat().st_size, "parts": parts}

    descriptors = {}
    used = set()
    with ThreadPoolExecutor(max_workers=6) as workers:
        for title, groups in profiles.items():
            filename = title + ".json"
            where = {label(p): p for paths in groups.values() for p in paths}
            jobs = {key: [workers.submit(encode, where, part) for part in split(paths)]
                    for key, paths in groups.items()}
            manifest = {key: [job.result() for job in values] for key, values in jobs.items()}
            # In both kinds, or neither: the page leaves out what it does not read.
            later = [key for key in manifest if not key.startswith(("p_", "wear_", "t_")) and not any(key in step or key[:-len(kind)] in step
                     for step in PARTS for kinds in KINDS.values() for kind in kinds)]
            descriptors[filename] = {"version": 3, "parts": PARTS, "later": later, "bundles": manifest}
            used.update(chunk["path"] for chunks in manifest.values() for chunk in chunks)
            size = {k: sum(chunk["bytes"] for chunk in chunks) for k, chunks in manifest.items()}
            for astc, hdr in (("astc", "hdr"), ("plain", "ldr")):
                mine = lambda key: not key.endswith(tuple(m + k for m, kinds in KINDS.items() for k in kinds)) or key.endswith((astc, hdr))
                steps = [[k + (astc if k[-1] == "-" else hdr) if k[-1] in KINDS else k for k in step] for step in PARTS]
                launch = sum(size[k] for k in {*later, *(k for step in steps for k in step)} if mine(k))
                unpacked = [sum(p.stat().st_size for k in step for p in groups[k]) >> 20 for step in steps]
                print(f"{title}, {astc}: launch {launch/2**20:.0f} MiB, unpacked in steps of {unpacked} MiB.")
            print(f"{title}: {sum(map(len, groups.values()))} files, everything {sum(size.values())/2**20:.0f} MiB.")

    for filename, descriptor in descriptors.items():
        store(directory / filename, json.dumps(descriptor, separators=(",", ":")).encode())
    shutil.copyfile(ROOT / "platforms/web/assets.js", args.out / "assets.js")
    # What an earlier pack left behind.
    for old in directory.glob("*.pak"):
        if old.name not in used:
            old.unlink()
    print(f"Combined packages {sum((directory / name).stat().st_size for name in used)/2**20:.1f} MiB.")
    if args.verify:
        print("Every decompressed chunk matched the source.")


if __name__ == "__main__":
    main()
