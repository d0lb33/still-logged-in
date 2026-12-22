#!/bin/bash
# Type-checks the whole app for the iPhone, without building it.
cd "$(dirname "$0")/.."
xcrun -sdk iphoneos swiftc -typecheck -suppress-warnings -swift-version 5 -target arm64-apple-ios17.0 App/*.swift Engine/*.swift Game/*.swift Story/*.swift Phone/*.swift City/*.swift Slice/*.swift listen/Recording.swift listen/Ear.swift 2>&1 | grep -E "error:" | sort -u | head -${1:-30}
