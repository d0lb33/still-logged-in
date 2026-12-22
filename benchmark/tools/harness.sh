#!/bin/bash
# Build the Mac test bench: tools/harness.sh
set -e
cd "$(dirname "$0")/.."
xcrun metal -std=metal3.1 -Wall -c Engine/Shaders.metal -o build/mac.air
xcrun metallib build/mac.air -o build/mac.metallib
swiftc -O Engine/Renderer.swift Harness/main.swift -o build/harness
