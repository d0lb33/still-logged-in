#!/bin/bash
# tools/ipa.sh BUILD_NUMBER   packages the unsigned iPhone app into releases/. Never overwrites one.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$(pwd -P); n=$1; name="TheLastShowing-3D-unsigned-build$n.ipa"; out="$root/../releases/$name"
[ ! -e "$out" ] || { echo "$name already exists" >&2; exit 1; }
! ls -d build/.bake* >/dev/null 2>&1 || { echo "a room is still being baked" >&2; exit 1; }
/opt/miniconda3/bin/python3 tools/check_pack.py
sed -i '' "s/CURRENT_PROJECT_VERSION: .*/CURRENT_PROJECT_VERSION: \"$n\"/" project.yml
rm -rf build/derived-ios build/ipa
tools/app.sh ios
mkdir -p build/ipa/Payload build/ipa/check
ditto --norsrc --noextattr build/derived-ios/Build/Products/Release-iphoneos/StillLoggedIn.app build/ipa/Payload/StillLoggedIn.app
(cd build/ipa && ditto -c -k --norsrc --noextattr --keepParent Payload "$name" && unzip -tq "$name" && unzip -q "$name" -d check)
app=build/ipa/check/Payload/StillLoggedIn.app
plutil -lint "$app/Info.plist"
[ "$(plutil -extract CFBundleVersion raw "$app/Info.plist")" = "$n" ]
[ "$(plutil -extract CFBundleIdentifier raw "$app/Info.plist")" = com.stillloggedin.game ]
[ "$(plutil -extract DTPlatformName raw "$app/Info.plist")" = iphoneos ]
xcrun lipo "$app/StillLoggedIn" -verify_arch arm64
xcrun vtool -show-build "$app/StillLoggedIn" | grep -E "platform|minos"
! codesign -d "$app" >/dev/null 2>&1
[ ! -e "$app/embedded.mobileprovision" ] && [ -s "$app/Assets.car" ]
find "$app" -name "*.metallib" -size +0 | grep -q .
diff -rq packs/marlow "$(find "$app" -type d -name marlow | head -1)"          # every room, exactly as baked
cp "build/ipa/$name" "$out"
(cd ../releases && shasum -a 256 "$name" | tee "$name.sha256")
ls -lh "$out"
rm -rf build/ipa
