#!/bin/bash
# tools/app.sh mac   builds the game to try on this Mac
# tools/app.sh ios   builds the unsigned iPhone app
# SAME=1 tools/app.sh ios   the same, from the copy the last build used
# WITHOUT="packs/people" tools/app.sh ios   leaves out what is not ready to be seen
set -euo pipefail
cd "$(dirname "$0")/.."
# others keep saving while this builds, so build from a copy made in one go (on this disk a copy takes no room)
home=$PWD; mkdir -p build/frozen/build
[ "${SAME:-}" ] || for d in App Engine Game City Slice Story Phone listen audio packs project.yml; do rm -rf "build/frozen/$d"; cp -Rc "$d" "build/frozen/$d"; done
mkdir -p build/frozen/art; cp -c art/city_map.png art/city_map_clean.png build/frozen/art/
[ -d build/listen/audio ] && { mkdir -p build/frozen/build/listen; rm -rf build/frozen/build/listen/audio; cp -Rc build/listen/audio build/frozen/build/listen/audio; }
mkdir -p build/frozen/people_export; cp -c people_export/*.h build/frozen/people_export/
for d in ${WITHOUT:-}; do rm -rf "build/frozen/$d"; done
cd build/frozen
if [ "$1" = mac ]; then
  target=air64-apple-ios17.0-macabi; sdk=$(xcrun --sdk macosx --show-sdk-path); dest='platform=macOS,variant=Mac Catalyst'
  sign=(CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual)
else
  target=air64-apple-ios17.0; sdk=$(xcrun --sdk iphoneos --show-sdk-path); dest='generic/platform=iOS'
  sign=(CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY=)
fi
air=(); for f in Engine/*.metal; do s=$(basename "$f" .metal); xcrun metal -target "$target" -std=metal3.1 -isysroot "$sdk" -c "$f" -o "build/app-$s.air"; air+=("build/app-$s.air"); done
xcrun metallib "${air[@]}" -o build/game.metallib
xcodegen generate --quiet
xcodebuild -project StillLoggedIn.xcodeproj -scheme StillLoggedIn -configuration Release -destination "$dest" \
  -derivedDataPath "$home/build/derived-$1" COMPILER_INDEX_STORE_ENABLE=NO "${sign[@]}" build > "$home/build/xcode-$1.log" 2>&1 || {
    grep -E "error" "$home/build/xcode-$1.log" | sort -u | head -40; exit 1; }
echo "built $1"
