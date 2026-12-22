#!/bin/bash
# tools/room.sh ROOM [size] [samples]   model, bake and pack one room. Bakes wait their turn for the graphics chip.
set -eo pipefail
cd "$(dirname "$0")/.."
B=/Applications/Blender.app/Contents/MacOS/Blender
R=$1
[ "$SKIP_MODEL" = 1 ] || SHOT= $B -b --factory-startup -P "rooms/$R.py" > "build/$R.log" 2>&1
grep -E "^ROOM|rror" "build/$R.log" || true
if [ "$SKIP_MODEL" != 1 ] && grep -qE "^[A-Za-z]*Error|^Traceback" "build/$R.log"; then echo "FAILED: $R would not model, see build/$R.log"; exit 1; fi
while ! mkdir build/.bake 2>/dev/null; do sleep 2; done
trap 'rmdir build/.bake' EXIT
$B -b "build/$R/scene.blend" -P blender/bake.py -- "${2:-4096}" "${3:-256}" ${4:-} > "build/$R-bake.log" 2>&1
grep -E "^(joined|eyes|kept|unwrapped|walk|light|probes|mesh|hero|DONE)|rror" "build/$R-bake.log"
$B -b --factory-startup -P blender/pack.py -- marlow "$R" > "build/$R-pack.log" 2>&1
grep -E "^(room|FAILED|materials|$R)|rror" "build/$R-pack.log"
