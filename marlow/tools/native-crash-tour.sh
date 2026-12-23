#!/bin/bash
# The crash tour with the native Roam, for tools/parity-crash.sh to be held against: same places, same speeds, same words.
set -euo pipefail
cd "$(dirname "$0")/.."
work="$PWD/build/work/crash/native"; mkdir -p "$work/src"
pack="${PACK:-build/input/game3d/packs/city}"; pack=$(cd "$pack" && pwd)
G="$PWD/../game3d"
rm -f "$work"/src/*
cp $G/Engine/*.swift "$work/src/"
for f in Ground CityGround Car Crush Smash Wreck Pileup Posts Shards Din Rig Route Traffic Loose CarVoice Radio Entrance Boarding Seating Companion Roam; do cp $G/city/$f.swift "$work/src/"; done
ln -sfn "$G/people_export" "$work/people_export"
for f in $G/Engine/*.metal; do xcrun metal -w -std=metal3.1 -c "$f" -o "$work/$(basename "$f" .metal).air"; done
xcrun metallib "$work"/*.air -o "$work/mac.metallib"
swiftc -O -suppress-warnings -swift-version 5 -parse-as-library "$work"/src/*.swift tests/city/pileups/main.swift -module-name parity -o "$work/run"
cd "$work"
./run "$pack/../marlow" "$pack" mac.metallib
