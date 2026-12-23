"""What the iPhone, Android and Mac apps carry: the materials in the native game's own
blocks (tools/originals.py), and on phones the other pictures squeezed where they lose
nothing one could see (tools/squeeze_phone.py). The rest is as in build/mobile/content,
for the Mac as in build/content.

The blocks' light comes in the native game's ASTC too (h_*.tex), whole, and for the few
phones that do not read light in those also plainly (t_*.tex). The other baked light is
squeezed for both kinds of phone: tools/squeeze_web.py. Every Mac we build for reads them.

    python3 tools/stage_phone.py                      build/phone/content for the iPhone
    python3 tools/stage_phone.py --android-dir DIR    the same for the APK, and the plain pictures in DIR/plain
                                                      for a phone which can not read ASTC
    python3 tools/stage_phone.py --mac                build/macos/content for the Mac: every size of the originals

Run tools/stage_mobile.py first, except for the Mac.
"""
import argparse
import os
from pathlib import Path

import originals
import squeeze_phone
import squeeze_web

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
    cli.add_argument("--mac", action="store_true")
    args = cli.parse_args()
    android = args.android_dir
    if args.mac:
        source, dest = BUILD / "content", BUILD / "macos/content"
        files = {**listed(source), **{name: originals.ORIGINAL / name for name in originals.names(source)}, **originals.lights(source)}
        lay({name: path for name, path in files.items() if not (name.startswith("t_") and name.endswith(".tex"))}, dest)
        lay(listed(source / "metal"), dest / "metal")
        raise SystemExit
    source, small, whole, baked = BUILD / "mobile/content", BUILD / "phone-astc", BUILD / "phone-original", BUILD / "light/small"
    squeeze_phone.build(source, small)
    originals.cut(source, whole)
    plain, squeezed = listed(source), {**listed(small), **listed(whole)}
    squeeze_web.lights(source, baked)
    light = {**originals.lights(source), **listed(baked)}
    if android:
        plain["spill.bin"] = BUILD / "content/spill.bin"        # the iPhone never needs it
        lay({**plain, **squeezed, **light}, android)
        lay({name: plain[name] for name in squeezed}, android / "plain")
    else:
        lay({**plain, **squeezed, **light}, BUILD / "phone/content")
        lay(listed(source / "metal"), BUILD / "phone/content/metal")
