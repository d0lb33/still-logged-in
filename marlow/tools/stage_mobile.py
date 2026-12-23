"""Stage the mobile asset pack without texture levels the mobile renderer skips."""
import argparse
from pathlib import Path
import filecmp
import os
import shutil
import struct
import tempfile

from room_chunks import validate_rooms


def trim_texture(path, output):
    limit = None
    if path.name.startswith('t_'): limit = 1024
    if path.name.startswith('c_'): limit = 768
    if path.stem in ('front', 'facade'): limit = 2048
    if path.stem in ('slab-color', 'slab-shape', 'tar-color', 'tar-shape', 'water'): limit = 1024
    if not limit:
        return
    with path.open('rb') as stream:
        w, h, n = struct.unpack('<III', stream.read(12))
        if path.name.startswith('c_') and w >= 2048:       # the leaves: tools/cook_city.py
            return
        form, n = n & ~0xffff, n & 0xffff       # src/pixels.hpp: light in t_, four bytes a dot too
        while n > 1 and max(w, h) > limit:
            stream.seek(4 * w * h, os.SEEK_CUR)
            w, h, n = max(1, w // 2), max(1, h // 2), n - 1
        if stream.tell() > 12:
            with output.open('xb') as tmp:
                tmp.write(struct.pack('<III', w, h, n | form))
                shutil.copyfileobj(stream, tmp)


def stage(source, dest, apple=True):
    dest.mkdir(parents=True, exist_ok=True)
    if source.samefile(dest):
        raise ValueError('Mobile staging must be separate from the desktop pack')
    total = 0
    with tempfile.TemporaryDirectory(dir=dest) as directory:
        staging = Path(directory)
        validate_rooms(source)
        for f in source.iterdir():
            if not f.is_file() or f.name.startswith('.') or f.name == 'nav.bin':
                continue
            # The same pictures lie beside it as ASTC, which every iPhone reads.
            if apple and f.name == 'spill.bin' and (source / 'spill.astc').is_file():
                (dest / f.name).unlink(missing_ok=True)
                continue
            target = dest / f.name
            total += f.stat().st_size
            copy = staging / f.name
            if f.suffix == '.tex':
                trim_texture(f, copy)
            # A previous mobile pack may still share an inode with desktop.
            # Only replace directory entries, never write through those links.
            if copy.exists():
                if target.exists() and filecmp.cmp(copy, target, shallow=False):
                    continue
                copy.chmod(0o644)
            else:
                if target.exists() and target.samefile(f):
                    continue
                os.link(f, copy)
            copy.replace(target)
    # Only remove obsolete products from this script's generated staging directory.
    for f in dest.iterdir():
        if f.is_file() and not (source / f.name).exists():
            f.unlink()
    # The Metal renderer reads the original compressed theater maps on Apple
    # family 6 and later. Browser and APK packagers take the flat files only.
    metal = source / 'metal'
    if apple and metal.is_dir():
        target = dest / 'metal'
        target.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target) as directory:
            for f in metal.iterdir():
                if f.is_file() and not f.name.startswith('.'):
                    staged_file = Path(directory) / f.name
                    os.link(f, staged_file)
                    staged_file.replace(target / f.name)
        for f in target.iterdir():
            if f.is_file() and not (metal / f.name).is_file():
                f.unlink()
        print(f"Apple theater maps {sum(f.stat().st_size for f in target.iterdir() if f.is_file())/1048576:.1f} MiB")
    staged = sum(f.stat().st_size for f in dest.iterdir() if f.is_file())
    print(f'Mobile assets {staged/1048576:.1f} MiB, trimmed {(total-staged)/1048576:.1f} MiB')


if __name__ == '__main__':
    build = Path(__file__).resolve().parents[1] / 'build'
    cli = argparse.ArgumentParser()
    cli.add_argument('--android-dir', type=Path)
    args = cli.parse_args()
    stage(build / 'content', args.android_dir or build / 'mobile/content', not args.android_dir)
