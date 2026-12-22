#!/bin/bash
# Package the unsigned iPhone app: tools/ipa.sh BUILD_NUMBER
set -euo pipefail
cd "$(dirname "$0")/.."
root=$(pwd -P); n=$1; name="MarlowBenchmark-unsigned-build$n.ipa"; out="$root/../releases/$name"
[ ! -e "$out" ] || { echo "$name already exists" >&2; exit 1; }
sed -i '' "s/CURRENT_PROJECT_VERSION: .*/CURRENT_PROJECT_VERSION: \"$n\"/" project.yml
rm -rf build/derived-ios build/ipa
tools/app.sh ios
mkdir -p build/ipa/Payload build/ipa/check
ditto --norsrc --noextattr build/derived-ios/Build/Products/Release-iphoneos/MarlowBenchmark.app build/ipa/Payload/MarlowBenchmark.app
(cd build/ipa && ditto -c -k --norsrc --noextattr --keepParent Payload "$name" && unzip -tq "$name" && unzip -q "$name" -d check)
app=build/ipa/check/Payload/MarlowBenchmark.app
plutil -lint "$app/Info.plist"
[ "$(plutil -extract CFBundleVersion raw "$app/Info.plist")" = "$n" ]
[ "$(plutil -extract CFBundleIdentifier raw "$app/Info.plist")" = com.stillloggedin.benchmark ]
[ "$(plutil -extract DTPlatformName raw "$app/Info.plist")" = iphoneos ]
! plutil -extract UIRequiresFullScreen raw "$app/Info.plist" >/dev/null 2>&1
[ "$(plutil -extract UISupportedInterfaceOrientations raw "$app/Info.plist")" = 4 ]
xcrun lipo "$app/MarlowBenchmark" -verify_arch arm64
xcrun vtool -show-build "$app/MarlowBenchmark" | grep -E "platform|minos"
! codesign -d "$app" >/dev/null 2>&1
[ ! -e "$app/embedded.mobileprovision" ] && [ -s "$app/Assets.car" ] && [ -s "$app/scene.metallib" ]
for f in Assets/*; do cmp "$f" "$app/$f"; done
cmp Resources/rain.mp3 "$app/rain.mp3"
cp "build/ipa/$name" "$out"
(cd ../releases && shasum -a 256 "$name" | tee "$name.sha256")
ls -lh "$out"
