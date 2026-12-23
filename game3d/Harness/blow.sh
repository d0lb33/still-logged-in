#!/bin/bash
# Crashes the real car in the real city and saves pictures: Harness/blow.sh OUT W H key=value...
set -eo pipefail
cd "$(dirname "$0")/.."
mkdir -p build out
if [ -z "$SKIP" ]; then
air=(); for f in Engine/*.metal; do s=$(basename "$f" .metal); if [ "$f" -nt "build/$s.air" ] || [ Engine/Common.h -nt "build/$s.air" ] || [ Engine/Bent.h -nt "build/$s.air" ] || [ Engine/Dark.h -nt "build/$s.air" ] || [ -n "$ALL" ] || [ "$s" = City ]; then xcrun metal -std=metal3.1 -c "$f" -o "build/$s.air" 2>"build/$s.metal.log" || { echo "FAILED $f"; grep error "build/$s.metal.log" | head; exit 1; }; fi; air+=("build/$s.air"); done
xcrun metallib "${air[@]}" -o build/mac.metallib
swiftc -O -suppress-warnings -swift-version 5 -parse-as-library Engine/*.swift City/Ground.swift City/CityGround.swift City/Car.swift City/Crush.swift City/Smash.swift City/Posts.swift city/Life*.swift City/Shards.swift City/Wreck.swift City/Pileup.swift City/Din.swift City/Rig.swift City/Route.swift City/Traffic.swift City/Loose.swift City/CarVoice.swift City/Radio.swift City/Entrance.swift City/Roam.swift Harness/blow.swift -module-name blow -o build/blow
fi
mkdir -p build/sound; ln -sfn ../../audio build/sound/audio; ln -sfn ../../Engine/sounds.json build/sound/sounds.json
exec build/blow packs/marlow packs/city build/mac.metallib "$@"
