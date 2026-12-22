#!/bin/bash
# Build and verify a local, unsigned Release IPA with no signing identity.
# Prerequisites: Xcode with the iOS 27.1 SDK or later, CocoaPods, Node, and npm ci.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
cd "$root"
for cmd in node pod xcodebuild rsync ditto xcrun; do
  command -v "$cmd" >/dev/null || { echo "Missing $cmd" >&2; exit 1; }
done
[[ -x node_modules/.bin/expo ]] || { echo "Run npm ci first." >&2; exit 1; }
sdk=$(xcrun --sdk iphoneos --show-sdk-version)
IFS=. read -r sdk_major sdk_minor _ <<< "$sdk"
if (( sdk_major < 27 || (sdk_major == 27 && sdk_minor < 1) )); then
  echo "iPhone Duo edge-to-edge layout requires iOS SDK 27.1 or later. Found $sdk." >&2
  exit 1
fi
export EXPO_NO_TELEMETRY=1 CI=1 LANG=en_US.UTF-8
export NODE_BINARY="$(command -v node)"
export COCOAPODS_DISABLE_STATS=true
# The temporary copy keeps generated iOS sources and DerivedData isolated.
stage=$(mktemp -d "${TMPDIR:-/tmp}/still-logged-in.XXXXXXXX")
echo "Build folder $stage"
mkdir -p "$stage/app" "$stage/archive/Payload" "$root/releases"
rsync -a src assets node_modules App.tsx index.ts app.json package.json package-lock.json tsconfig.json "$stage/app/"
cd "$stage/app"
build_number=$(node -p "require('./app.json').expo.ios.buildNumber")
[[ "$build_number" =~ ^[0-9]+(\.[0-9]+){0,2}$ ]] || { echo "Invalid iOS build number" >&2; exit 1; }
node_modules/.bin/expo prebuild --platform ios --no-install
(cd ios && pod install)
export NODE_ENV=production
xcodebuild -workspace ios/StillLoggedIn.xcworkspace -scheme StillLoggedIn \
  -configuration Release -sdk iphoneos -destination 'generic/platform=iOS' \
  -derivedDataPath "$stage/derived" -jobs 8 \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY="" \
  COMPILER_INDEX_STORE_ENABLE=NO ENABLE_USER_SCRIPT_SANDBOXING=NO build > "$stage/xcodebuild.log" 2>&1 || {
    tail -50 "$stage/xcodebuild.log" >&2
    exit 1
  }
app=StillLoggedIn.app
name="StillLoggedIn-unsigned-build${build_number}.ipa"
cd "$stage/archive"
ditto --norsrc --noextattr "$stage/derived/Build/Products/Release-iphoneos/$app" "Payload/$app"
ditto -c -k --norsrc --noextattr --keepParent Payload "$stage/$name"
unzip -tq "$stage/$name"
unzip -q "$stage/$name" -d "$stage/verify"
cd "$stage/verify/Payload/$app"
plutil -lint Info.plist
[[ "$(plutil -extract CFBundleVersion raw Info.plist)" == "$build_number" ]]
[[ "$(plutil -extract DTPlatformName raw Info.plist)" == iphoneos ]]
[[ "$(plutil -extract DTSDKName raw Info.plist)" == "iphoneos$sdk" ]]
[[ "$(plutil -extract CFBundleIdentifier raw Info.plist)" == com.stillloggedin.marlow ]]
plutil -convert json -o - Info.plist | node -e '
  const assert = require("node:assert/strict");
  const plist = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
  assert(!plist.UIRequiresFullScreen, "Expected a continuously resizable scene");
  const scenes = plist.UIApplicationSceneManifest?.UISceneConfigurations?.UIWindowSceneSessionRoleApplication;
  assert(scenes?.[0]?.UISceneDelegateClassName, "Missing iOS scene delegate");
  for (const key of ["UISupportedInterfaceOrientations", "UISupportedInterfaceOrientations~ipad"]) {
    const allowed = plist[key] ?? plist.UISupportedInterfaceOrientations;
    for (const direction of ["Portrait", "PortraitUpsideDown", "LandscapeLeft", "LandscapeRight"]) {
      assert(allowed?.includes("UIInterfaceOrientation" + direction), key + " excludes " + direction);
    }
  }
'
[[ -s main.jsbundle && -s Assets.car && ! -e embedded.mobileprovision ]]
[[ -n "$(find assets -name '*.ttf' -print -quit)" ]]
[[ -n "$(find assets -name '*.mp3' -print -quit)" ]]
nm StillLoggedIn > "$stage/symbols"
grep -F 'RNCAsyncStorage' "$stage/symbols" >/dev/null
for bundle in . Frameworks/*.framework; do
  exe=$(plutil -extract CFBundleExecutable raw "$bundle/Info.plist")
  xcrun lipo -verify_arch arm64 "$bundle/$exe"
  if codesign -d "$bundle" >/dev/null 2>&1; then
    echo "Expected an unsigned bundle at $bundle" >&2
    exit 1
  fi
done
xcrun vtool -show-build StillLoggedIn
cp "$stage/$name" "$root/releases/$name"
cd "$root/releases"
shasum -a 256 "$name" | tee "$name.sha256"
echo "Verified $root/releases/$name"
echo "Build intermediates remain at $stage"
