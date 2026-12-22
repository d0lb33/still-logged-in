#!/bin/bash
# tools/floors.sh ROOM...   works out again where feet can go, without baking the light again
cd "$(dirname "$0")/.."
B=/Applications/Blender.app/Contents/MacOS/Blender
for r in "$@"; do
  $B -b "build/$r/scene.blend" -P blender/bake.py -- 4096 256 nav 2>&1 | grep -E "rror" 
  $B -b --factory-startup -P blender/pack.py -- marlow "$r" 2>&1 | grep -E "FAILED|rror"
  echo "floors $r"
done
