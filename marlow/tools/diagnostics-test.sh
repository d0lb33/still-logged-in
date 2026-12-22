#!/bin/bash
# Add --gpu to exercise real Metal command buffers on a Mac with GPU access.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
flags=(-std=c++17 -fobjc-arc -Wall -Wextra -Werror)
xcrun --sdk iphoneos clang++ "${flags[@]}" -target arm64-apple-ios17.0 -fsyntax-only \
    -Ithird_party/sokol -Isrc -DSOKOL_METAL src/MarlowDiagnostics.mm
xcrun --sdk macosx clang++ "${flags[@]}" tests/diagnostics.mm \
    -framework Foundation -framework Metal -o build/diagnostics-test
build/diagnostics-test "$@"
