#!/bin/bash
# The native game beside tests/bodies.mm: tools/test_bodies.sh first, then this. Pictures and numbers into $WORK/swift.
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD"; game="${GAME:-$root/build/input/game3d}"; packs="${PACKS:-$root/build/input/game3d/packs}"
work="${WORK:-$root/build/people}"; mkdir -p "$work/src" "$work/swift"; work="$(cd "$work" && pwd)"
rm -f "$work"/src/*
cp "$game"/Engine/*.{swift,metal,h} "$work/src/"
for f in Ground CityGround Car Crush Smash Posts Shards Wreck Pileup Din Rig Route Traffic Loose CarVoice Radio Entrance Boarding Companion Seating Roam; do cp "$game/city/$f.swift" "$work/src/"; done
perl -pi -e 's/^( *)private (let|var) (?=.*\b(ring|sh)\b)/$1$2 /; s/^( *)private struct (FaceU|FaceRig|AirU|Lobe|Place)\b/$1struct $2/' "$work/src/Face.swift"
cp "$game/Slice/Lips.swift" "$work/src/"
# What a photographer needs to set, and to read.
sed -i '' 's/private(set) var clock: Float = 40/var clock: Float = 40/; s/private(set) var farDoor/var farDoor/; s/private var from = Lens(), blend: Float = 1, door: Float = 0/var from = Lens(), blend: Float = 1, door: Float = 0/; s/private struct Lens/struct Lens/; s/private func dress/func dress/' "$work/src/Roam.swift"
sed -i '' -E 's/^( *)private (struct (Walker|Limb|Now|Float4x4Box)|final class Float4x4Box|let memory|var states|var pal)/\1\2/' "$work/src/Jules.swift"
ln -sfn "$game/people_export" "$work/people_export"
cd "$work"
if [ ! -f mac.metallib ] || [ -n "$(find "$game/Engine" -name '*.metal' -newer mac.metallib)" ]; then
    for f in src/*.metal; do s=$(basename "$f" .metal); xcrun metal -std=metal3.1 -c "$f" -o "$s.air" & done; wait
    xcrun metallib ./*.air -o mac.metallib; rm -f ./*.air
fi
swiftc -O -suppress-warnings -swift-version 5 -parse-as-library src/*.swift "$root/tests/parity/people.swift" -module-name people -o people-swift
exec ./people-swift "$packs/marlow" "$packs/city" mac.metallib "${SCRIPT:-cpp/bodies.txt}" swift "$@"
