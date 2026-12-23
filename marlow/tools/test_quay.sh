#!/bin/bash
# Exercise the episode's exterior route using the existing cooked city.
set -euo pipefail
cd "$(dirname "$0")/.."
for asset in roads.dat bounds.bin ground.bin hill.bin; do
    if [[ ! -s build/content/$asset ]]; then
        echo "Missing build/content/$asset. Prepare the city assets first." >&2
        exit 1
    fi
done
binary=$(mktemp "$PWD/build/quay_test.XXXXXX")
trap 'rm -f "$binary"' EXIT
flags=(-std=c++17 -O2 -Wall -Wextra -Ithird_party/sokol -Isrc)
if [[ "$(uname -s)" == Darwin ]]; then flags+=(-framework CoreFoundation); fi
"${CXX:-clang++}" "${flags[@]}" tests/quay_test.cpp src/{roads,walk,drive,boarding,seating,companion,crash,assets}.cpp -o "$binary"
(cd build && "$binary")
