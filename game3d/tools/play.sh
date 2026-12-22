#!/bin/bash
# tools/play.sh                 plays the whole story twice, once for each ending
# tools/play.sh "walk lobby 2"  goes round one room, touching everything, with two deductions already made
set -eo pipefail
cd "$(dirname "$0")/.."
air=(); for f in Engine/*.metal; do s=$(basename "$f" .metal); if xcrun metal -std=metal3.1 -c "$f" -o "build/$s.air" 2>"build/$s.metal.log"; then air+=("build/$s.air"); else echo "left out: $f" >&2; fi; done
xcrun metallib "${air[@]}" -o build/mac.metallib
swiftc -O -suppress-warnings -swift-version 5 Engine/*.swift Game/*.swift Story/*.swift Player/main.swift -o build/player
exec build/player "$(pwd -P)" "$@"
