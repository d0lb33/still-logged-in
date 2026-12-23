#!/bin/bash
# Works out what can be seen from where, after the blocks are packed and joined. Run it again whenever a block changes; until then that block is drawn whole.
set -eo pipefail
cd "$(dirname "$0")/.."
air=(); for f in Engine/*.metal; do s=$(basename "$f" .metal); if xcrun metal -std=metal3.1 -c "$f" -o "build/$s.air" 2>"build/$s.metal.log"; then air+=("build/$s.air"); else echo "left out: $f" >&2; fi; done
xcrun metallib "${air[@]}" -o build/mac.metallib
swiftc -O -suppress-warnings -swift-version 5 -parse-as-library Engine/*.swift City/Ground.swift City/CityGround.swift City/Car.swift City/Crush.swift City/Smash.swift Harness/see.swift -module-name see -o build/see
exec build/see packs/marlow packs/city build/mac.metallib Harness/see.metal "$@"
