#!/bin/bash
# Package already-built Release targets. Use --all after building Windows and Android too.
set -euo pipefail
cd "$(dirname "$0")/.."
mac=build/free-mac/Build/Products/Release/Marlow.app
phone=build/free-phone/Build/Products/Release-iphoneos/Marlow.app
codesign --verify --strict --deep "$mac"
plutil -lint "$phone/Info.plist"
[[ "$(plutil -extract CFBundleIdentifier raw "$phone/Info.plist")" == com.stillloggedin.marlow.freeroam ]]
[[ "$(plutil -extract DTPlatformName raw "$phone/Info.plist")" == iphoneos ]]
xcrun lipo "$phone/Marlow" -verify_arch arm64
if [[ -e "$phone/embedded.mobileprovision" ]] || codesign -d "$phone" 2>/dev/null; then
    echo "Build the unsigned device target with tools/apple.sh ios" >&2
    exit 1
fi
python3 tests/cast_quality.py
diff -rq build/phone/content "$phone/content"
diff -rq build/macos/content "$mac/Contents/Resources/content"

python3 - "$mac" "$phone" "$@" <<'PY'
from concurrent.futures import ThreadPoolExecutor
import hashlib
import plistlib
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

mac, phone = map(Path, sys.argv[1:3])
ports = sys.argv[3:] == ['--all']
if sys.argv[3:] and not ports:
    sys.exit('Usage: tools/package.sh [--all]')
with (phone/'Info.plist').open('rb') as info:
    build = int(plistlib.load(info)['CFBundleVersion'])
out = Path(f'build/releases/Voicemail-{build:02d}')
out.mkdir(parents=True,exist_ok=True)

def archive(name, entries):
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        target = Path(tmp)/name
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=2) as z:
            for src, base in entries:
                if src.is_file():
                    z.write(src, base)
                else:
                    if not src.is_dir():
                        raise FileNotFoundError(src)
                    for path in sorted(src.rglob('*')):
                        if base == 'content' and (path.suffix == '.astc' or path.parent.name == 'metal'):
                            continue
                        if path.is_file() and not path.name.startswith('.'):
                            z.write(path, Path(base)/path.relative_to(src))
        with zipfile.ZipFile(target) as z:
            bad = z.testzip()
            if bad:
                raise ValueError('Archive failed integrity check on ' + bad)
        return target.replace(out/name)

with ThreadPoolExecutor(max_workers=3) as pool:
    packages = [
        pool.submit(archive, f'Marlow-Voicemail-{build:02d}-unsigned.ipa', [(phone,'Payload/Marlow.app')]),
        pool.submit(archive, 'Marlow-Voicemail-macOS.zip', [(mac,'Marlow.app')]),
    ]
    if ports:
        packages.append(pool.submit(archive,'Marlow-Voicemail-Windows-x64.zip',[
            (Path('build/windows/marlow.exe'),'marlow.exe'),(Path('build/content'),'content')]))
    files = [job.result() for job in packages]
if ports:
    apk, droid = Path('build/droid/marlow-arm64-debug.apk'), Path('build/droid/assets/content')
    with zipfile.ZipFile(apk) as z:
        if z.testzip() or any(z.read('assets/content/'+p.relative_to(droid).as_posix()) != p.read_bytes()
                             for p in droid.rglob('*') if p.is_file() and not p.name.startswith('.')):
            raise ValueError('Rebuild the Android package with tools/android-test.sh')
    files.append(shutil.copyfile(apk, out/'Marlow-Voicemail-Android-arm64.apk'))
with (out/'SHA256SUMS').open('w') as checksums:
    for file in files:
        digest = hashlib.sha256()
        with file.open('rb') as data:
            for block in iter(lambda: data.read(1024*1024), b''):
                digest.update(block)
        print(digest.hexdigest(), file.name, sep='  ', file=checksums)
        print(f'{file} ({file.stat().st_size/1048576:.1f} MiB)')
PY
