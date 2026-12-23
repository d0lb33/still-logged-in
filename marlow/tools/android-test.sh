#!/bin/bash
# Mac-only local build. Never reads a personal signing key or connects to a device.
set -euo pipefail
cd "$(dirname "$0")/.."
export ANDROID_NDK_HOME="${ANDROID_NDK_HOME:-$PWD/build/ndk/android-ndk-r30}"
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
export JAVA_HOME="${JAVA_HOME:-/Applications/Android Studio.app/Contents/jbr/Contents/Home}"
export TMPDIR="$PWD/build/droid/tmp"
mkdir -p "$TMPDIR"
bt="$ANDROID_HOME/build-tools/36.1.0"
jar="$ANDROID_HOME/platforms/android-36.1/android.jar"
llvm="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/darwin-x86_64/bin"

cmake -S . -B build/droid -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-26 -DANDROID_STL=c++_static
cmake --build build/droid --parallel 3

out="$PWD/build/droid"
unsigned="$out/marlow-arm64-unsigned.apk"
debug="$out/marlow-arm64-debug.apk"
lib=lib/arm64-v8a/libmarlow.so
mkdir -p "$out/payload/lib/arm64-v8a"
"$llvm/llvm-strip" --strip-unneeded "$out/$lib" -o "$out/payload/$lib"
# CMake refreshes the mobile payload even when the shared library is current.
mobile="$out/assets/content"
python3 - "$bt/aapt2" "$jar" "$out" "$mobile" "$out/payload/$lib" <<'PY'
import os, subprocess, sys, tempfile
from pathlib import Path
tool, jar, output, mobile, library = sys.argv[1:]
out = Path(output)
with tempfile.TemporaryDirectory(dir=out/'tmp') as root:
    content = Path(root)/'content'
    content.mkdir()
    for src in Path(mobile).iterdir():
        if src.is_file() and not src.name.startswith('.'):
            os.link(src, content/src.name)
    # AAssetManager supports compressed files. Keep full-resolution faces
    # and check the actual aligned APK against the install size limit.
    subprocess.run([tool, 'link', '-I', jar, '--manifest', 'platforms/droid/AndroidManifest.xml',
                    '-A', root, '-o', out/'base.apk'], check=True)
PY
(cd "$out/payload" && zip -0 -X "$out/base.apk" "$lib")
base_bytes="$(stat -f %z "$out/base.apk")"
echo "base.apk: $base_bytes bytes"
if (( base_bytes >= 2147483648 )); then
    echo "base.apk must be smaller than 2 GiB" >&2
    exit 1
fi
"$bt/zipalign" -f -P 16 4 "$out/base.apk" "$unsigned"
"$bt/zipalign" -c -P 16 4 "$unsigned"

# A new temporary signing identity is generated every run. Only APK files leave the build folder.
keydir="$(mktemp -d "$TMPDIR/sign.XXXXXXXX")"
trap 'unlink "$keydir/debug.p12" 2>/dev/null || true; rmdir "$keydir"' EXIT
export MARLOW_LOCAL_PASS="$(openssl rand -hex 32)"
"$JAVA_HOME/bin/keytool" -genkeypair -noprompt -keystore "$keydir/debug.p12" \
  -alias localtest -keyalg RSA -keysize 2048 -validity 3650 -storetype PKCS12 \
  -storepass:env MARLOW_LOCAL_PASS -dname 'CN=Local Debug, O=Marlow Test'
"$bt/apksigner" sign --ks "$keydir/debug.p12" --ks-pass env:MARLOW_LOCAL_PASS \
  --v4-signing-enabled false --out "$debug" "$unsigned"
unset MARLOW_LOCAL_PASS
"$bt/apksigner" verify --verbose "$debug"
"$bt/zipalign" -c -P 16 4 "$debug"
python3 - "$debug" "$out/payload/$lib" "$mobile" <<'PY'
import sys, zipfile
from pathlib import Path
if Path(sys.argv[1]).stat().st_size >= 2**31:
    raise SystemExit('Signed APK must be smaller than 2 GiB')
with zipfile.ZipFile(sys.argv[1]) as apk:
    content = {'assets/content/' + p.name: p for p in Path(sys.argv[3]).iterdir() if p.is_file() and not p.name.startswith('.')}
    packed = {name for name in apk.namelist() if name.startswith('assets/content/')}
    assert packed == set(content), set(content) ^ packed
    for name, file in content.items():
        assert apk.read(name) == file.read_bytes(), name
    assert apk.read('lib/arm64-v8a/libmarlow.so') == Path(sys.argv[2]).read_bytes()
    print('Verified arm64 library and', len(content), 'assets.')
PY
ls -lh "$unsigned" "$debug"
