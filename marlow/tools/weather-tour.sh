#!/bin/bash
# After preparing city content, generate 10 s of 1280x720 PNGs at 30 fps
# and stereo game.f32 at 44.1 kHz.
# --preview keeps just one frame per second and the end of each shot.
set -euo pipefail
cd "$(dirname "$0")/.."
tool="${SHDC:-build/tools/sokol-shdc}"
[[ -x "$tool" ]] || { echo 'Set SHDC to sokol-shdc or run tools/shaders.sh first.' >&2; exit 1; }
mkdir -p build/weather-tour-shaders
for pass in street vehicles pond glass characters rooms; do
    "$tool" -i "shaders/$pass.glsl" -o "build/weather-tour-shaders/$pass.glsl.h" \
        --ifdef --no-log-cmdline -l metal_macos
done
clang++ -std=c++17 -O2 -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG \
    -Ithird_party/sokol -Ibuild/weather-tour-shaders -Ibuild/generated -Isrc tests/weather-tour.mm \
    src/{walk,assets,renderer,felled,dark,rooms,characters,roads,narration,ambience,din,vehicles,bent,drive,boarding,seating,companion,crash,blocks,atmosphere,pond,glass,rays}.cpp src/enlarge.mm \
    -framework AppKit -framework Metal -framework MetalFX -framework QuartzCore -o build/weather-tour
cd build
exec ./weather-tour "$@"
