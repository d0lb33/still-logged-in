#!/bin/bash
# Works out what can be seen from where, after the blocks are packed and joined. Run it again whenever a block changes; until then that block is drawn whole.
set -eo pipefail
cd "$(dirname "$0")/.."
for s in Room Street City; do xcrun metal -std=metal3.1 -c Engine/$s.metal -o build/$s.air 2>/dev/null; done
xcrun metallib build/Room.air build/Street.air build/City.air -o build/mac.metallib
swiftc -O -suppress-warnings -swift-version 5 -parse-as-library Engine/*.swift City/Ground.swift City/CityGround.swift Harness/see.swift -module-name see -o build/see
exec build/see packs/marlow packs/city build/mac.metallib Harness/see.metal "$@"
