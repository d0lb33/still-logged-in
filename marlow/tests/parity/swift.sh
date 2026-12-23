#!/bin/bash
# Builds the native engine from copies of its sources and photographs every line of views.txt.  [only=a,b] [time=frames]
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD"; game="$root/../game3d"; packs="${PACKS:-$root/build/input/game3d/packs}"
work="${WORK:-$root/build/work/picture}"; mkdir -p "$work/src" "$work/swift"
rm -f "$work"/src/*
cp "$game"/Engine/*.{swift,metal,h} "$work/src/"
for f in Ground CityGround Car Crush Smash Posts Shards Wreck Pileup Din Rig Route Traffic Loose CarVoice Radio Entrance Boarding Companion Seating Roam; do cp "$game/city/$f.swift" "$work/src/"; done
# Only what a photographer needs to set: the clock and where the head looks.
sed -i '' 's/private(set) var clock: Float = 40/var clock: Float = 40/' "$work/src/Roam.swift"
sed -i '' 's/private(set) var farDoor/var farDoor/' "$work/src/Roam.swift"
sed -i '' 's/private(set) var look = V2()/var look = V2()/' "$work/src/Rig.swift"
sed -i '' 's/private var carried = /var carried = /' "$work/src/Rain.swift"
sed -i '' 's/private var blade: Float = 0, stroke/var blade: Float = 0, stroke/' "$work/src/Roam.swift"
ln -sfn "$game/people_export" "$work/people_export"
cd "$work"
if [ ! -f mac.metallib ] || [ -n "$(find "$game/Engine" -name '*.metal' -newer mac.metallib)" ]; then
    air=(); for f in src/*.metal; do s=$(basename "$f" .metal); xcrun metal -std=metal3.1 -c "$f" -o "$s.air"; air+=("$s.air"); done
    xcrun metallib "${air[@]}" -o mac.metallib
fi
swiftc -O -suppress-warnings -swift-version 5 -parse-as-library src/*.swift "$root/tests/parity/swift.swift" -module-name parity -o parity-swift
exec ./parity-swift "$packs/marlow" "$packs/city" mac.metallib "$root/tests/parity/${VIEWS:-views.txt}" swift "$@"
