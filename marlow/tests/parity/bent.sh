#!/bin/bash
# Builds and runs tests/bent.mm: NOTES OUT.png W H [mobile] [whole] [time=frames]
# The notes come from the native game: see the head of tests/bent.mm.
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD"; work="${WORK:-$root/build/work/bent}"; mkdir -p "$work/shaders" "$work/obj"
for pass in street vehicles pond glass characters rooms; do
    out="$work/shaders/$pass.glsl.h"
    if [ ! -f "$out" ] || [ -n "$(find shaders -name '*.glsl' -newer "$work/shaders/$pass.seen" 2>/dev/null || echo new)" ]; then
        touch "$work/shaders/$pass.seen.new"
        build/tools/sokol-shdc -i "shaders/$pass.glsl" -o "$out.new" --ifdef --no-log-cmdline -l metal_macos
        if cmp -s "$out.new" "$out"; then rm "$out.new"; else mv "$out.new" "$out"; fi
        mv "$work/shaders/$pass.seen.new" "$work/shaders/$pass.seen"
    fi
done
rm -f "$work/failed"; n=0
for f in tests/bent.mm src/{walk,assets,renderer,felled,dark,rooms,characters,roads,vehicles,bent,drive,boarding,seating,companion,crash,blocks,atmosphere,pond,glass,rays,narration,ambience,din}.cpp src/enlarge.mm; do
    o="$work/obj/$(basename "$f").o"
    if [ ! -f "$o" ] || [ "$f" -nt "$o" ] || [ -n "$(find src "$work/shaders" -maxdepth 1 \( -name '*.hpp' -o -name '*.h' -o -name '*.inl' \) -newer "$o")" ]; then
        (clang++ -std=c++17 -O2 -fobjc-arc -DSOKOL_METAL -Ithird_party/sokol "-I$work/shaders" -Ibuild/generated -Isrc -c "$f" -o "$o.new" && mv "$o.new" "$o" || touch "$work/failed") &
        n=$((n+1)); [ $((n%6)) -ne 0 ] || wait
    fi
done
wait
[ ! -e "$work/failed" ]
clang++ "$work"/obj/*.o -framework AppKit -framework Metal -framework MetalFX -framework QuartzCore -o "$work/bent"
[ $# -gt 0 ] || exit 0
cd build
exec "$work/bent" "$@"
