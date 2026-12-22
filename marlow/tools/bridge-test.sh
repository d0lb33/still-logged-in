#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/swift-modules
for platform in "iphoneos arm64-apple-ios17.0" "macosx arm64-apple-macos14.0"; do
    sdk="${platform% *}"
    xcrun --sdk "$sdk" swiftc -typecheck -target "${platform#* }" \
        -module-cache-path build/swift-modules -import-objc-header src/MarlowBridge.h tests/BridgeCheck.swift
    echo "Swift bridge OK on $sdk"
done
