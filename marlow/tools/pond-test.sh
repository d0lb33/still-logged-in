#!/bin/bash
# Requires Mac Metal, the offline cook and the pinned shader compiler.
set -euo pipefail
cd "$(dirname "$0")/.."
out=build/pond-test
mkdir -p "$out"
"${SHDC:-build/tools/sokol-shdc}" -i shaders/pond.glsl -o "$out/pond.glsl.h" --ifdef --no-log-cmdline \
    -l metal_macos:metal_ios:metal_sim:hlsl5:glsl300es:glsl410
clang++ -std=c++17 -Wall -Wextra -Ithird_party/sokol -Isrc -I"$out" -DSOKOL_METAL -DSOKOL_DEBUG \
    -fobjc-arc -O1 tests/pond.mm src/{pond,assets,walk,drive,boarding,seating,companion,crash}.cpp -framework Foundation -framework Metal -o "$out/test"
(cd build && pond-test/test)
