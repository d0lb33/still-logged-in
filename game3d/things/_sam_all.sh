#!/bin/bash
# Somebody's clothes from the settings to the pack, each step timed.  things/_sam_all.sh NAME seat|stand|look [first step]
# steps: body fall refine contract finish head shade pack.  PACKS=folder packs somewhere else than packs/city/things (do that whenever the app is being built). CAST=file for settings outside people/cast. HANDS_OUT as in hands/persons.py.
set -eo pipefail
cd "$(dirname "$0")/.."; who=${1:?whose clothes?}; pose=${2:?seat, stand or look}; from=${3:-body}; PY=${PYTHON:-/opt/miniconda3/bin/python3}; B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
export WHO=$who; W=build/wardrobe; if [ "$who" != sam ]; then W=$W/$who; fi; mkdir -p "$W"; log="$W/make_$pose.log"; : > "$log"; fall=$pose; if [ "$pose" = seat ]; then fall="seat a"; fi; go=
step() { n=$1; shift; [ "$n" = "$from" ] && go=1; [ -n "$go" ] || return 0; a=$SECONDS; echo "== $*" >> "$log"; "$@" >> "$log" 2>&1 || { echo "$n FAILED: see $log"; tail -5 "$log"; exit 1; }; echo "$n $((SECONDS - a)) s"; }
shade() { : > "$W/out/$pose/began"; "$B" -b --factory-startup -P things/_sam_pack.py -- "$pose" && [ "$W/out/$pose/shade_light.exr" -nt "$W/out/$pose/began" ]; }      # Blender says it is well even when it is not: is the picture new?
body() { "$B" -b --factory-startup -P things/_sam_rig.py && [ -f "$W/weights.npz" ]; }
step body body
if [ "$pose" = seat ]; then step lap $PY things/_sam_hands.py; fi
step fall $PY things/_sam_drape.py "$fall"
step refine $PY things/_sam_drape.py "$fall" refine
step contract $PY things/_sam_contract.py
step finish $PY things/_sam_finish.py "$pose"
step head $PY things/_sam_pack.py "$pose" head
step shade shade
step pack $PY things/_sam_pack.py "$pose"
[ -n "$go" ] || { echo "there is no step called $from"; exit 1; }
tail -2 "$log"
