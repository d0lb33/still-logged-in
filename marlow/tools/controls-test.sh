#!/bin/bash
# Offscreen UIKit smoke test on macOS. No simulator, application window or game assets.
set -euo pipefail
cd "$(dirname "$0")/.."
out=build/controls-test
mkdir -p "$out"
sdk=$(xcrun --sdk macosx --show-sdk-path)
support="$sdk/System/iOSSupport"
target="$(uname -m)-apple-ios17.0-macabi"

xcrun --sdk macosx clang -target "$target" -isysroot "$sdk" \
    -iframework "$support/System/Library/Frameworks" -isystem "$support/usr/include" \
    -c tests/ControlsStub.m -o "$out/ControlsStub.o"
xcrun --sdk macosx swiftc -target "$target" -sdk "$sdk" \
    -Fsystem "$support/System/Library/Frameworks" -I "$support/usr/include" -L "$support/usr/lib" \
    -module-cache-path "$out/modules" -swift-version 5 -parse-as-library \
    -import-objc-header tests/ControlsStub.h src/ios/ButtonSurface.swift src/ios/DriveControls.swift src/ios/StoryOverlay.swift src/ios/FreeRoamControls.swift \
    tests/ControlsCheck.swift "$out/ControlsStub.o" -o "$out/ControlsCheck"
"$out/ControlsCheck"
