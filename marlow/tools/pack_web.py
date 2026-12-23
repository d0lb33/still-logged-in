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

ROOT = Path(__file__).resolve().parents[1]
CHUNK = 24 * 1024 * 1024
# The quay spawn sees the detailed streets nearest the Marlow immediately.
START = ("base", "t_quay", "t_marlow", "t_gusset", "t_terrace")


def bundles(source):
    files = {p.name: p for p in source.iterdir() if p.is_file() and p.suffix != ".astc" and not p.name.startswith(".")
             and not (p.name.startswith("actor_p") and p.name.endswith("_near.bin"))}
    for name in ("tiles.bin", "street.bin", "ground.bin", "roads.dat", "rays.bin",
                 "vehicles.bin", "v-cabin.array", "wind.tex", "sounds.bank", "sounds.dat", "plan.dat", "loose.bin", "city.font",
                 "room_lobby.bin", "room_upstairs.bin", "actor_sam.bin", "jules_hands.bin", "room_light.dat",
                 "actor_jules_face.bin", "actor_jules_groom.bin", "actor_walker.bin", "actor_walker_maps.bin",
                 "crowd.dat", "actor_crowd_maps.bin", *(f"actor_p{i:02}_far.bin" for i in range(1,11)),
                 "episode.ui", "episode.pcm", "episode.ima",
                 "frames.dat", "uproot.dat", "bent-halden.bin", "bent-haldenbay.bin", "bent-art.bin"):
        if name not in files:
            raise SystemExit(f"Missing {source / name}. Run tools/prepare.sh first.")
    index = files["tiles.bin"].read_bytes()
    count, = struct.unpack_from("<I", index)
    if not 0 < count < 100 or len(index) != 4 + count * 40:
        raise ValueError("Invalid city block index")
    result = {}
    for tile, in struct.iter_unpack("<24s16x", index[4:]):
        name = tile.rstrip(b"\0").decode("ascii")
        pair = []
        for suffix in (".bin", ".tex"):
            if "f_" + name + suffix not in files:
                raise ValueError(f"Missing distant block {name}")
            pair.append(files.pop("t_" + name + suffix))
        result["t_" + name] = pair
    result["base"] = sorted(files.values())
    if not all(key in result for key in START):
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
            part.append([path.name, offset, length])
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
    desktop = bundles(args.source)
    mobile = bundles(args.mobile_source)
    # Put unchanged startup assets first, so a trimmed texture can't shift
    # subsequent chunk boundaries and duplicate whole packs on the server.
    if desktop.keys() != mobile.keys() or [p.name for p in desktop["base"]] != [p.name for p in mobile["base"]]:
        raise ValueError("Different city inventories. Run python3 tools/stage_mobile.py")
    resized = {p.name for p in desktop["base"]
               if p.stat().st_size != (args.mobile_source / p.name).stat().st_size}
    for profile in (desktop, mobile):
        profile["base"].sort(key=lambda p: p.name in resized)
    directory = args.out / "assets"
    directory.mkdir(parents=True, exist_ok=True)

    def encode(source, parts):
        raw = bytearray()
        for name, offset, length in parts:
            with (source / name).open("rb") as stream:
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
        for label, filename, source, groups in (
            ("Desktop", "manifest.json", args.source, desktop),
            ("Mobile", "mobile.json", args.mobile_source, mobile),
        ):
            jobs = {key: [workers.submit(encode, source, part) for part in split(paths)]
                    for key, paths in groups.items()}
            manifest = {key: [job.result() for job in values] for key, values in jobs.items()}
            descriptors[filename] = {"version": 1, "startup": START, "bundles": manifest}
            used.update(chunk["path"] for chunks in manifest.values() for chunk in chunks)
            size = {k: sum(chunk["bytes"] for chunk in chunks) for k, chunks in manifest.items()}
            launch = sum(size[k] for k in START)
            print(f"{label} {sum(map(len, groups.values()))} files, {len(groups)-1} detailed blocks. "
                  f"Launch {launch/2**20:.1f} MiB, entire city {sum(size.values())/2**20:.1f} MiB.")

    for filename, descriptor in descriptors.items():
        store(directory / filename, json.dumps(descriptor, separators=(",", ":")).encode())
    shutil.copyfile(ROOT / "platforms/web/assets.js", args.out / "assets.js")
    print(f"Combined packages {sum((directory / name).stat().st_size for name in used)/2**20:.1f} MiB.")
    if args.verify:
        print("Every decompressed chunk matched the source.")


if __name__ == "__main__":
    main()
