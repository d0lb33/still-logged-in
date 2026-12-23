"""What the iPhone and Android apps carry: build/mobile/content, with those pictures
squeezed that lose nothing one could see (tools/squeeze_phone.py).

    python3 tools/stage_phone.py                      build/phone/content for the iPhone
    python3 tools/stage_phone.py --android-dir DIR    the same for the APK, and the plain pictures in DIR/plain
                                                      for a phone which can not read ASTC

Run tools/stage_mobile.py first.
"""
import argparse
import os
from pathlib import Path

import squeeze_phone

BUILD = Path(__file__).resolve().parents[1] / "build"


def lay(files, dest):
    """`dest` holds links to exactly these files."""
    dest.mkdir(parents=True, exist_ok=True)
    for old in dest.iterdir():
        if old.is_file() and old.name not in files:
            old.unlink()
    for name, path in files.items():
        target = dest / name
        if target.exists():
            if target.samefile(path):
                continue
            target.unlink()
        os.link(path, target)


def listed(folder):
    return {p.name: p for p in folder.iterdir() if p.is_file() and not p.name.startswith(".")}


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--android-dir", type=Path)
    android = cli.parse_args().android_dir
    source, small = BUILD / "mobile/content", BUILD / "phone-astc"
    squeeze_phone.build(source, small)
    plain, squeezed = listed(source), listed(small)
    if android:
        plain["spill.bin"] = BUILD / "content/spill.bin"        # the iPhone never needs it
        lay({**plain, **squeezed}, android)
        lay({name: plain[name] for name in squeezed}, android / "plain")
    else:
        lay({**plain, **squeezed}, BUILD / "phone/content")
        lay(listed(source / "metal"), BUILD / "phone/content/metal")
