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
import subprocess, sys, zipfile
from pathlib import Path
tool, jar, output, mobile, library = sys.argv[1:]
base = Path(output)/'base.apk'
subprocess.run([tool, 'link', '-I', jar, '--manifest', 'platforms/droid/AndroidManifest.xml',
                '-o', base], check=True)
# AAPT stores the large binary meshes verbatim. AAsset_read streams deflated
# entries too, so keep every LOD and compress the cooked payload losslessly.
with zipfile.ZipFile(base, 'a', allowZip64=False) as apk:
    # The voices stay as they are, so that the system can map them (AssetView in src/assets.cpp).
    for src in sorted(Path(mobile).rglob('*')):
        if src.is_file() and not src.name.startswith('.'):
            how = zipfile.ZIP_STORED if src.name in ('episode.pcm', 'episode.ima') else zipfile.ZIP_DEFLATED
            apk.write(src, 'assets/content/'+src.relative_to(mobile).as_posix(), how, compresslevel=2)
    apk.write(library, 'lib/arm64-v8a/libmarlow.so', zipfile.ZIP_STORED)
PY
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
    content = {'assets/content/' + p.relative_to(sys.argv[3]).as_posix(): p for p in Path(sys.argv[3]).rglob('*') if p.is_file() and not p.name.startswith('.')}
    packed = {name for name in apk.namelist() if name.startswith('assets/content/')}
    assert packed == set(content), set(content) ^ packed
    for name, file in content.items():
        assert apk.read(name) == file.read_bytes(), name
    assert apk.read('lib/arm64-v8a/libmarlow.so') == Path(sys.argv[2]).read_bytes()
    print('Verified arm64 library and', len(content), 'assets.')
PY
ls -lh "$unsigned" "$debug"
