#!/bin/bash
# The C++ half of the comparison. Same arguments as swift.sh. Only what changed is compiled again.
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD"; work="${WORK:-$root/build/work/picture}"; mkdir -p "$work/shaders" "$work/obj" "$work/cpp"
# OVERLAY: a folder with changed copies of files that belong to somebody else, to try a patch on.
if [ -n "${OVERLAY:-}" ]; then for f in shaders/*.glsl; do [ -f "$OVERLAY/$(basename "$f")" ] || ln -s "$root/$f" "$OVERLAY/"; done; fi
for pass in street vehicles pond glass characters rooms; do
    out="$work/shaders/$pass.glsl.h"; from="${OVERLAY:-shaders}/$pass.glsl"
    if [ ! -f "$out" ] || [ -n "$(find shaders ${OVERLAY:-} -name '*.glsl' -newer "$out")" ]; then
        # Others work on these files too. While one does not build, its last good copy stands in, and that is said.
        if build/tools/sokol-shdc -i "$from" -o "$out.new" --ifdef --no-log-cmdline -l metal_macos; then
            if cmp -s "$out.new" "$out"; then rm "$out.new"; else mv "$out.new" "$out"; fi
        else
            rm -f "$out.new"; [ -f "$out" ] && echo "STALE: $pass.glsl does not build, using the last good one" || exit 1
        fi
    fi
done
flags=(-std=c++17 -O2 -fobjc-arc -DSOKOL_METAL -Ithird_party/sokol "-I$work/shaders" -Ibuild/generated -Isrc)
build() { # source: again when it, a header or a shader is newer than its object
    o="$work/obj/$(basename "$1").o"
    if [ -n "${OVERLAY:-}" ] && [ -f "$OVERLAY/$(basename "$1")" ]; then set -- "$OVERLAY/$(basename "$1")"; fi
    if [ ! -f "$o" ] || [ "$1" -nt "$o" ] || [ -n "$(find src "$work/shaders" -maxdepth 1 \( -name '*.hpp' -o -name '*.h' -o -name '*.inl' \) -newer "$o")" ]; then
        clang++ "${flags[@]}" -c "$1" -o "$o.new" && mv "$o.new" "$o" || case "$1" in
            *walk.cpp|*rooms.cpp|*characters.cpp|*roads.cpp|*narration.cpp|*ambience.cpp|*vehicles.cpp|*drive.cpp)
                [ -f "$o" ] && echo "STALE: $1 does not build, using the last good one" ;;
            *) touch "$work/failed" ;;
        esac
    fi
}
rm -f "$work/failed"
n=0
for f in tests/parity.mm src/{walk,assets,renderer,felled,dark,rooms,characters,roads,narration,ambience,din,vehicles,bent,drive,boarding,seating,companion,crash,blocks,atmosphere,pond,glass,rays}.cpp src/enlarge.mm; do
    build "$f" & n=$((n+1)); [ $((n%4)) -ne 0 ] || wait
done
wait
[ ! -e "$work/failed" ]
clang++ "$work"/obj/*.o -framework AppKit -framework Metal -framework MetalFX -framework QuartzCore -o "$work/parity"
cd build
[ "${1:-}" != damage ] || exec "$work/parity" "$@"
[ "${1:-}" != build ] || exit 0
exec "$work/parity" "$root/tests/parity/${VIEWS:-views.txt}" "${STATE:-$work/swift/state.txt}" "${OUT:-$work/cpp}" "$@"
