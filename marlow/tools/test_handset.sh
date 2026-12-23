#!/bin/bash
# The two phones, from a cooked checkout on a Mac with Metal. Nothing goes to the
# app's Application Support directory.
#   shell      how the glass moves, against the numbers of the Swift game
#   pages      every page laid out, against the places the Swift game has them
#   handset    played with a finger, on every shape of screen; pictures and a log each
# Usage: tools/test_handset.sh ["scenes" ["sizes"]]
# BUILD and GENERATED name another folder to run in (with its own `content`) and other generated headers.
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
build="${BUILD:-$root/build}"
generated="${GENERATED:-build/generated}"
scenes="${1:-car booth ring drive seven lookout heard}"
# Points: phones on their side and upright, the two screens of an iPhone Duo both ways, a window.
# What the edges of each keep (top,right,bottom,left): the Duo's are from its simulator, with the
# status bar away as the game has it. Its outer screen has the camera in one long side.
edges() {
    case "$1" in
        466x678) echo 0,84,34,0;; 678x466) echo 0,0,34,84;; 951x669 | 669x951) echo 0,0,34,0;;
        844x390) echo 0,47,21,47;; 390x844) echo 47,0,34,0;; *) echo 0,0,0,0;;
    esac
}
export -f edges
sizes="${2:-844x390 390x844 667x375 375x667 466x678 678x466 951x669 669x951 1440x900}"
out="$build/handset"
mkdir -p "$out/obj" "$out/pages"
for file in "$build"/content/{phone.bin,phone.art,jules_hands.bin,episode.ui}; do
    if [[ ! -s "$file" ]]; then echo "Missing $file" >&2; exit 1; fi
done
flags=(-std=c++17 -O1 -Wall -Wextra -Wno-missing-field-initializers -DSOKOL_METAL -DSOKOL_DEBUG -Ithird_party/sokol -I"$generated" -Ibuild/generated -Isrc)
kits=(-framework AppKit -framework Metal -framework MetalFX -framework QuartzCore -framework CoreText)
clang++ -std=c++17 -O1 -Isrc tests/shell.cpp -o "$out/shell"
"$out/shell" tests/shell-swift.txt
clang++ "${flags[@]}" -fobjc-arc tests/phone_pages.mm src/{story,story_ui,assets,companion,boarding}.cpp "${kits[@]}" -o "$out/pages/test"
(cd "$build"; "$out/pages/test" "$out/pages" "$root/tests/phone-pages-swift.json")
names=(walk assets renderer felled dark rooms characters roads vehicles bent drive boarding seating companion crash blocks atmosphere pond glass rays hud story story_ui narration ambience din)
printf '%s\n' "${names[@]}" | xargs -P 8 -I{} clang++ "${flags[@]}" -c src/{}.cpp -o "$out/obj/{}.o"
objects=("${names[@]/%/.o}")
clang++ "${flags[@]}" -fobjc-arc tests/handset.mm src/enlarge.mm "${objects[@]/#/$out/obj/}" "${kits[@]}" -o "$out/test"
one() {
    local at="$2/$3-$4"
    mkdir -p "$at/saves"; rm -f "$at/saves"/*
    if (cd "$1"; MARLOW_SAVE_DIR="$at/saves" "$2/test" "$2" "$3" "$4" 2 -edges "$(edges "$4")" >"$at.log" 2>&1); then tail -1 "$at.log"
    else echo "$3 $4 failed"; grep "WRONG\|FAULT" "$at.log" | head -8; tail -1 "$at.log"; return 1; fi
}
export -f one
for size in $sizes; do for scene in $scenes; do echo "$scene $size"; done; done |
    xargs -P 6 -L 1 bash -c 'one "$0" "$1" "$2" "$3"' "$build" "$out"
