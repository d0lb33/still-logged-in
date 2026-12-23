#!/bin/bash
# Run after preparing the city and generated shader headers.
# Default is the mobile renderer on Mac Metal. Add --desktop for desktop settings
# --full for the extended route,
# or --frames to keep all sampled images in build/tour-frames/.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
clang++ -std=c++17 -O2 -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG \
    -Ithird_party/sokol -Ibuild/generated -Isrc tests/tour.mm \
    src/{walk,assets,renderer,felled,dark,rooms,characters,roads,vehicles,bent,drive,boarding,seating,companion,crash,blocks,atmosphere,pond,glass,rays}.cpp src/enlarge.mm \
    -framework AppKit -framework Metal -framework MetalFX -framework QuartzCore -o build/tour
cd build
exec ./tour "$@"
