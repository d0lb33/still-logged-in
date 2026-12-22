#!/bin/zsh
# Render every opening film. Frames already on disk are skipped, so this can be stopped and resumed.
cd "${0:A:h}"
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
run() { $B -b --factory-startup -P render.py -- "$@" 2>&1 | grep --line-buffered -E '^FILM|Error|Traceback'; }
for shape in tall wide; do
  for film in marlow tide; do run $film $shape; done
  run pineglass $shape --shots mast,car_radio,booth,title
done
# The meters in this shot are driven by levels.json, which score.py writes.
until [[ -f levels.json ]]; do sleep 5; done
for shape in tall wide; do run pineglass $shape --shots tape; done
echo FILMS DONE
