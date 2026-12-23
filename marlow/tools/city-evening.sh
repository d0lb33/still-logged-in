#!/bin/bash
# Plays an evening in the city with the whole Mac app, twice: the second time
# must go on where the first was left. Saves only under build/work/city.
set -euo pipefail
cd "$(dirname "$0")/.."
out=build/work/city/evening
rm -rf "$out/save"
mkdir -p "$out/save"
flags=(-O1 -DSOKOL_METAL ${GENERATED:+-I$GENERATED} -Ithird_party/sokol -Ibuild/generated -Isrc)
clang -x objective-c "${flags[@]}" -c src/sokol.c -o "$out/sokol.o"
clang++ -std=c++17 -x objective-c++ -fobjc-arc "${flags[@]}" tests/city/evening.cpp $(ls src/*.cpp | grep -v main.cpp) src/enlarge.mm src/MacControls.mm -x none "$out/sokol.o" \
    -framework AppKit -framework Metal -framework MetalFX -framework MetalKit -framework QuartzCore -framework CoreText -framework AudioToolbox -framework AVFoundation \
    -framework ImageIO -framework UniformTypeIdentifiers -o "$out/run"
cd build
export MARLOW_SAVE_DIR="$PWD/work/city/evening/save"
./work/city/evening/run
./work/city/evening/run again
