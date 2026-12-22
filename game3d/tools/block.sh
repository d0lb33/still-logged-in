#!/bin/bash
# tools/block.sh [-m|-b] BLOCK...   model (-m only), then bake and pack (-b only) city blocks. A block without its own file gets plain houses.
# Bakes wait their turn for the graphics chip. Model a block's neighbours first: their light falls on it.
set -o pipefail
cd "$(dirname "$0")/.."
B=/Applications/Blender.app/Contents/MacOS/Blender
MODEL=1; BAKE=1
[ "$1" = -m ] && { BAKE=0; shift; }
[ "$1" = -b ] && { MODEL=0; shift; }
mkdir -p build/city/log
if [ $MODEL = 1 ]; then
  for n in "$@"; do
    f="city/blocks/$n.py"; [ -f "$f" ] || f=city/blocks/_box.py
    SHOT= AROUND= $B -b --factory-startup -P "$f" -- "$n" > "build/city/log/$n.log" 2>&1
    if grep -qE "^[A-Za-z]*Error|^Traceback" "build/city/log/$n.log" || [ ! -f "build/city/$n/scene.blend" ]; then echo "FAILED: $n would not model, see build/city/log/$n.log"; else grep -E "^ROOM" "build/city/log/$n.log"; fi
  done
fi
if [ $BAKE = 1 ]; then
  for n in "$@"; do
    while ! mkdir build/.bake 2>/dev/null; do sleep 1; done
    trap 'rmdir build/.bake 2>/dev/null' EXIT
    $B -b "build/city/$n/scene.blend" -P blender/bake_city.py -- "${SIZE:-4096}" "${SAMPLES:-160}" ${WHAT:-} > "build/city/log/$n-bake.log" 2>&1
    rmdir build/.bake 2>/dev/null; trap - EXIT
    rm -f "build/city/$n/sheet.blend"
    if ! grep -q ^DONE "build/city/log/$n-bake.log"; then echo "FAILED: $n would not bake"; grep -E "rror" "build/city/log/$n-bake.log" | head -3; continue; fi
    echo "$n: $(grep -E '^(kept|turned|unwrapped|mesh|far|light)' "build/city/log/$n-bake.log" | tr '\n' ';')"
    $B -b --factory-startup -P blender/pack_city.py -- "$n" > "build/city/log/$n-pack.log" 2>&1
    grep -E "^tiles|FAILED|rror:" "build/city/log/$n-pack.log"
  done
fi
