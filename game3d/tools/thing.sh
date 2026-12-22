#!/bin/bash
# tools/thing.sh NAME...   bakes the shade of vehicles and other things that move, and packs them. They must have been modelled first (things/NAME.py).
set -o pipefail
cd "$(dirname "$0")/.."
B=/Applications/Blender.app/Contents/MacOS/Blender
mkdir -p build/city/log
for n in "$@"; do
  while ! mkdir build/.bake 2>/dev/null; do sleep 0.3; done
  trap 'rmdir build/.bake 2>/dev/null' EXIT
  $B -b "build/things/$n/scene.blend" -P blender/bake_city.py -- "${SIZE:-1024}" "${SAMPLES:-96}" ${WHAT:-} > "build/city/log/thing-$n-bake.log" 2>&1
  rmdir build/.bake; trap - EXIT
  if ! grep -q ^DONE "build/city/log/thing-$n-bake.log"; then echo "FAILED: $n would not bake"; grep -E "rror" "build/city/log/thing-$n-bake.log" | head -3; continue; fi
  $B -b --factory-startup -P blender/pack_city.py -- "things/$n" > "build/city/log/thing-$n-pack.log" 2>&1
  grep -E "^things|FAILED|rror:" "build/city/log/thing-$n-pack.log"
done
