#!/bin/bash
# tools/room.sh ROOM [size] [samples]   model, bake and pack one room. Up to four bake at once (tools/turn.sh).
set -eo pipefail
cd "$(dirname "$0")/.."
B=/Applications/Blender.app/Contents/MacOS/Blender
R=$1
[ "$SKIP_MODEL" = 1 ] || SHOT= $B -b --factory-startup -P "rooms/$R.py" > "build/$R.log" 2>&1
grep -E "^ROOM|rror" "build/$R.log" || true
if [ "$SKIP_MODEL" != 1 ] && grep -qE "^[A-Za-z]*Error|^Traceback" "build/$R.log"; then echo "FAILED: $R would not model, see build/$R.log"; exit 1; fi
[ "$SKIP_MODEL" = 1 ] || tools/stands.sh "$R" | grep -E "STANDS|rror" | head -20 || true      # what goes through a wall, hangs in the air or stands off its wall
. tools/turn.sh; turn
$B -b "build/$R/scene.blend" -P blender/bake.py -- "${2:-4096}" "${3:-256}" ${4:-} > "build/$R-bake.log" 2>&1
grep -E "^(joined|eyes|kept|unwrapped|walk|light|probes|mesh|hero|DONE)|rror" "build/$R-bake.log"
done_turn
packing $B -b --factory-startup -P blender/pack.py -- marlow "$R" > "build/$R-pack.log" 2>&1
grep -E "^(room|FAILED|materials|$R)|rror" "build/$R-pack.log"
# The lobby is modelled on under the stairwell, where upstairs has its own floor and walls: drawn together they flicker.
[ "$R" = lobby ] && /opt/miniconda3/bin/python3 tools/clear.py lobby 5.41,6.13,9,11.4 || true
for i in 1 2 3; do /opt/miniconda3/bin/python3 tools/lift.py "$R"; done      # nothing in exactly the same place as something else
