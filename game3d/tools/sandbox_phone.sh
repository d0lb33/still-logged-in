#!/bin/bash
# tools/sandbox_phone.sh mac|ios   the people sandbox as an app for the iPhone ("mac": the same app, to try it here).
# Takes the finished faces from packs/people, or newer ones from build/visage and build/faces, as tools/sandbox.sh does. SAME=1 builds again from the copy the last build used.
set -euo pipefail
cd "$(dirname "$0")/.."; home=$PWD; o=build/sandbox-phone
if [ -z "${SAME:-}" ]; then
  rm -rf $o/src $o/res $o/App $o/shaders; mkdir -p $o/src $o/res/{people,cast,voice} $o/App $o/shaders/people_export
  cp -Rc Engine $o/src/Engine; cp people_export/*.h $o/shaders/people_export/
  if [ -d build/visage/Engine ]; then cp build/visage/Engine/* $o/src/Engine/; cp build/visage/people_export/*.h $o/shaders/people_export/ 2>/dev/null || true; fi
  rm -f $o/src/Engine/Hands* $o/src/Engine/sounds.json; mkdir $o/src/Sandbox; cp Sandbox/Stage.swift Sandbox/*.metal $o/src/Sandbox/; cp Slice/Lips.swift SandboxPhone/App.swift $o/src/
  mkdir -p $o/shaders/Engine; mv $o/src/Engine/*.metal $o/src/Engine/*.h $o/shaders/Engine/; mv $o/src/Sandbox/*.metal $o/shaders/Engine/
  for f in packs/people/*/face.json build/visage/*/face.json build/faces/*/face.json; do
    d=$(dirname "$f"); n=$(basename "$d"); [ -f "$d/face.bin" ] || continue
    if [ ! -f "$o/res/people/$n/face.json" ] || [ "$f" -nt "$o/res/people/$n/face.json" ]; then rm -rf "$o/res/people/$n"; cp -cpR "$d" "$o/res/people/$n"; echo "face: $n from $d"; fi
  done
  cp people/cast/*.json $o/res/cast/; cp packs/city/film.lut Slice/lips.json Slice/voices.json $o/res/; cp -c audio/voice/*.m4a $o/res/voice/; cp -Rc SandboxPhone/touch $o/res/touch; cp -Rc App/Media.xcassets $o/App/; cp SandboxPhone/project.yml $o/
fi
cd $o
if [ "$1" = mac ]; then target=air64-apple-ios17.0-macabi; sdk=$(xcrun --sdk macosx --show-sdk-path); dest='platform=macOS,variant=Mac Catalyst'; sign=(CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual)
else target=air64-apple-ios17.0; sdk=$(xcrun --sdk iphoneos --show-sdk-path); dest='generic/platform=iOS'; sign=(CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY=); fi
air=(); for f in shaders/Engine/*.metal; do s=$(basename "$f" .metal); xcrun metal -target "$target" -std=metal3.1 -isysroot "$sdk" -I "$PWD" -w -c "$f" -o "shaders/$s.air"; air+=("shaders/$s.air"); done
xcrun metallib "${air[@]}" -o res/sandbox.metallib
xcodegen generate --quiet
xcodebuild -project People.xcodeproj -scheme People -configuration Release -destination "$dest" -derivedDataPath "$home/$o/derived-$1" COMPILER_INDEX_STORE_ENABLE=NO "${sign[@]}" build > xcode-$1.log 2>&1 || { grep -E "error" xcode-$1.log | sort -u | head -30; exit 1; }
echo "built $1"
