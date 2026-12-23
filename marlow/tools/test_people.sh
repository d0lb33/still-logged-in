#!/bin/bash
# Pictures of the ten strangers from fixed places, by the production renderer.
# Run from a cooked checkout on a Mac with Metal, after tools/shaders.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/people
clang++ -std=c++17 -O2 -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG \
    -Ithird_party/sokol -Ibuild/generated -Isrc tests/people.mm \
    src/{walk,assets,renderer,felled,dark,rooms,characters,roads,vehicles,bent,drive,boarding,seating,companion,crash,blocks,atmosphere,pond,glass,rays,hud}.cpp src/enlarge.mm \
    -framework AppKit -framework Metal -framework MetalFX -framework QuartzCore -o build/people/people_test
cd build
people/people_test "${1:-people}" "${2:-}"
