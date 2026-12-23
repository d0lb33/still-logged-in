#!/bin/bash
# Draws the open city as the native game's tour photographed it: build/work/city/shots.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/work/city/shots
clang++ -std=c++17 -O2 -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG -Ithird_party/sokol ${GENERATED:+-I$GENERATED} -Ibuild/generated -Isrc tests/city/shots.mm \
    src/{walk,assets,renderer,felled,dark,rooms,characters,roads,vehicles,bent,drive,boarding,seating,companion,crash,blocks,atmosphere,pond,glass,rays,hud}.cpp src/enlarge.mm \
    -framework AppKit -framework Metal -framework MetalFX -framework QuartzCore -o build/work/city/shots/run
(cd build && ./work/city/shots/run)
