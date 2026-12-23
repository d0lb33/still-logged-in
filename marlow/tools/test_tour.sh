#!/bin/bash
# Run from a cooked checkout on a Mac with Metal. Nothing goes to the app's
# Application Support directory or the signed bundle.
# MARLOW_TOUR_RELOAD=1 reloads two extra checkpoints and revisits the booth.
# MARLOW_TOUR_EARLY=1 tests the alternate conversation and Thursday recording.
# MARLOW_TOUR_FERRY=1 takes Ferry Road instead of the suggested route.
# MARLOW_TOUR_CRASHES=1 has a crash every twenty seconds of the drive, whatever is being said.
set -euo pipefail
cd "$(dirname "$0")/.."
out="$PWD/build/tour-story"
mkdir -p "$out"
export MARLOW_SAVE_DIR="$out/saves"
clang++ -std=c++17 -O1 -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG \
    -Ithird_party/sokol -Ibuild/generated -Isrc tests/episode_tour.mm \
    src/{walk,assets,renderer,felled,dark,rooms,characters,roads,vehicles,bent,drive,crash,blocks,atmosphere,pond,glass,rays,hud,story,story_ui,narration}.cpp \
    -framework AppKit -framework Metal -framework QuartzCore -o "$out/episode_tour"
cd build
"$out/episode_tour" 2>&1 | tee "$out/episode_tour.log"
