#!/bin/bash
# Drives itself through the city and saves pictures:  tools/roam.sh OUTFOLDER W H from=x,y to=x,y [view=cabin] [every=3] [top=50] [for=60] [walk=1] [draw=0]
set -eo pipefail
cd "$(dirname "$0")/.."
air=(); for f in Engine/*.metal; do s=$(basename "$f" .metal); if xcrun metal -std=metal3.1 -c "$f" -o "build/$s.air" 2>"build/$s.metal.log"; then air+=("build/$s.air"); else echo "left out: $f" >&2; fi; done
xcrun metallib "${air[@]}" -o build/mac.metallib
swiftc -O -suppress-warnings -swift-version 5 -parse-as-library Engine/*.swift City/Ground.swift City/CityGround.swift City/Car.swift City/Crush.swift City/Smash.swift City/Posts.swift city/Life*.swift City/Shards.swift City/Wreck.swift City/Pileup.swift City/Din.swift City/Rig.swift City/Route.swift City/Traffic.swift City/Loose.swift City/CarVoice.swift City/Radio.swift City/Entrance.swift City/Roam.swift Harness/drive.swift -module-name drive -o build/drive
exec build/drive packs/marlow packs/city build/mac.metallib "$@"
