#!/bin/bash
# Sam and Jules on their feet, at the car and in it, by the production renderer.
# Run from a cooked checkout on a Mac with Metal, after tools/shaders.sh.
# Then tests/parity/people.sh for the native game's pictures, and tests/parity/people.py to compare them.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/people
clang++ -std=c++17 -O2 -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG -DPEOPLE_TEST \
    -Ithird_party/sokol -Ibuild/generated -Isrc tests/bodies.mm \
    src/{walk,assets,renderer,felled,dark,rooms,characters,roads,vehicles,bent,drive,boarding,seating,companion,crash,blocks,atmosphere,pond,glass,rays,hud}.cpp src/enlarge.mm \
    -framework AppKit -framework Metal -framework MetalFX -framework QuartzCore -o build/people/bodies
ln -sfn ../content build/people/content
cd build/people
./bodies "${1:-cpp}" "${@:2}"
