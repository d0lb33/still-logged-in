#!/bin/bash
# tools/app.sh mac   builds the app to try on this Mac
# tools/app.sh ios   builds the unsigned iPhone app
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "$1" = mac ]; then
  target=air64-apple-ios17.0-macabi; sdk=$(xcrun --sdk macosx --show-sdk-path); dest='platform=macOS,variant=Mac Catalyst'
  sign=(CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual)
else
  target=air64-apple-ios17.0; sdk=$(xcrun --sdk iphoneos --show-sdk-path); dest='generic/platform=iOS'
  sign=(CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY=)
fi
xcrun metal -target "$target" -std=metal3.1 -isysroot "$sdk" -c Engine/Shaders.metal -o build/scene.air
xcrun metallib build/scene.air -o build/scene.metallib
xcodegen generate --quiet
xcodebuild -project MarlowBenchmark.xcodeproj -scheme MarlowBenchmark -configuration Release -destination "$dest" \
  -derivedDataPath "build/derived-$1" COMPILER_INDEX_STORE_ENABLE=NO "${sign[@]}" build > "build/xcode-$1.log" 2>&1 || {
    grep -E "error|warning: unre" "build/xcode-$1.log" | sort -u | head -40; exit 1; }
grep -E "\.swift.*warning" "build/xcode-$1.log" | sort -u | head || true
echo "built $1"
