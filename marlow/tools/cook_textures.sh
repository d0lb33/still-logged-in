#!/bin/sh
# Run on an Apple silicon Mac to decompress the benchmark's ASTC HDR textures.
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/content
swiftc -module-cache-path build/swift-modules tools/cook_textures.swift -o build/cook_textures
exec build/cook_textures
