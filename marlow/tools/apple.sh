#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
platform="${1:-both}"
[[ "$platform" == mac || "$platform" == ios || "$platform" == both ]] || exit 2
[[ -s build/content/ground.tex && -s build/content/street.bin && -s build/content/tiles.bin && -s build/content/sounds.bank && -s build/content/plan.dat && -s build/content/loose.bin && -s build/content/city.font && -s build/content/airlight.bin && -s build/content/roads.dat && -s build/content/runoff.bin && -s build/content/wind.tex && -s build/content/shelter.bin && -s build/content/rays.bin && -s build/content/cabin-seen.bin && -s build/content/v-cabin.array && -s build/original/c_1.tex && -s build/original/h_quay.tex && -s build/content/a_quay.tex && -s build/original/wreck-c.tex && -s build/original/tar-color.tex && -s build/original/v-traffic_sheet.tex ]] || tools/prepare.sh
tools/episode.sh
tools/shaders.sh
python3 tools/stage_mobile.py
python3 tools/stage_phone.py
python3 tools/stage_phone.py --mac
src=../benchmark/App/Media.xcassets/AppIcon.appiconset/icon.png
if [[ ! -e build/Marlow.icns || "$src" -nt build/Marlow.icns ]]; then
    mkdir -p build/Marlow.iconset
    for size in 16 32 128 256 512; do
        sips -Z "$size" "$src" --out "build/Marlow.iconset/icon_${size}x${size}.png" >/dev/null
        sips -Z "$((size*2))" "$src" --out "build/Marlow.iconset/icon_${size}x${size}@2x.png" >/dev/null
    done
    iconutil --convert icns build/Marlow.iconset -o build/Marlow.icns
fi
xcodegen generate --quiet
build_apple() {
    local target="$1" dest="$2" dir="$3"
    shift 3
    xcodebuild -project Marlow.xcodeproj -scheme "$target" -configuration Release -destination "$dest" \
      -derivedDataPath "$PWD/build/$dir" COMPILER_INDEX_STORE_ENABLE=NO "$@" build > "build/$dir.log" 2>&1 || {
        grep -E 'error:|Undefined symbols|warning:|ld: ' "build/$dir.log" | tail -28
        exit 1
    }
    tail -3 "build/$dir.log"
}
if [[ "$platform" != ios ]]; then
    build_apple MarlowMac "platform=macOS,arch=arm64" free-mac CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual
fi
if [[ "$platform" != mac ]]; then
    build_apple MarlowPhone "generic/platform=iOS" free-phone CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY=
fi
