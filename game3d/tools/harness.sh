#!/bin/bash
# Build the Mac test bench: tools/harness.sh
set -eo pipefail
cd "$(dirname "$0")/.."
for s in Room Street; do xcrun metal -std=metal3.1 -c Engine/$s.metal -o build/$s.air; done
xcrun metallib build/Room.air build/Street.air -o build/mac.metallib
swiftc -O Engine/Room.swift Engine/Street.swift Engine/Renderer.swift Harness/main.swift -o build/harness
