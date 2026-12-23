#!/bin/bash
# Offscreen Mac Metal checks. Consume the existing cook without regenerating it.
set -euo pipefail
cd "$(dirname "$0")/.."
out=build/handset
mkdir -p "$out"
for file in build/content/episode.ui build/generated/{story_data.hpp,story_ui.glsl.h}; do
    if [[ ! -s "$file" ]]; then echo "Missing $file" >&2; exit 1; fi
done
clang++ -std=c++17 -O1 -Wall -Wextra -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG \
    -Ithird_party/sokol -Ibuild/generated -Isrc tests/handset.mm src/{story,story_ui,assets}.cpp \
    -framework AppKit -framework Metal -framework QuartzCore -o "$out/test"
cd build
./handset/test | tee handset/targets.txt
