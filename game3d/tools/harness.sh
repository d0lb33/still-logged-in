#!/bin/bash
# Build the Mac test bench: tools/harness.sh
set -eo pipefail
cd "$(dirname "$0")/.."
air=(); for f in Engine/*.metal; do s=$(basename "$f" .metal); if xcrun metal -std=metal3.1 -c "$f" -o "build/$s.air" 2>"build/$s.metal.log"; then air+=("build/$s.air"); else echo "left out: $f" >&2; fi; done
xcrun metallib "${air[@]}" -o build/mac.metallib
swiftc -O Engine/Sight.swift Engine/Thin.swift Engine/Room.swift Engine/Street.swift Engine/City.swift Engine/Renderer.swift Harness/main.swift -o build/harness
