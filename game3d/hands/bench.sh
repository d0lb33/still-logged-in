#!/bin/bash
# The bench: the hands alone in the game's own engine, on this Mac.  hands/bench.sh   then   build/hands/hands OUT.png W H who=NAME clip=phone_hold ...  (all words: the top of Harness/hands.swift)
# Engine/ is only read. A shader file that does not compile at the moment is left out.
set -eo pipefail
cd "$(dirname "$0")/.."; o=build/hands/bench; mkdir -p $o; air=()
for f in Engine/*.metal; do s=$(basename "$f" .metal); if xcrun metal -std=metal3.1 -c "$f" -o "$o/$s.air" 2> "$o/$s.log"; then air+=("$o/$s.air"); else echo "left out: $f (see $o/$s.log)" >&2; fi; done
xcrun metallib "${air[@]}" -o build/hands/hands.metallib
cp Harness/hands.swift $o/bench.swift          # hands.swift and Hands.swift would write the same hands.o on this disk
swiftc -O -suppress-warnings -swift-version 5 -parse-as-library Engine/*.swift $o/bench.swift -module-name hands -o build/hands/hands
echo built build/hands/hands
