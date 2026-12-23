#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tests/cast_quality.py
clang++ -std=c++17 -O1 -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG \
    -Ithird_party/sokol -Isrc tests/samtex.mm src/assets.cpp \
    -framework AppKit -framework Metal -framework QuartzCore -o build/test-samtex
(cd build && ./test-samtex)
