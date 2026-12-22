#!/bin/bash
# The whole way for one person, each step timed.  hands/make.sh WHO [first step]     steps: base rig nails joints paint grip look reach side bake anim export (reach and side: only for the player)
# What everybody shares (src.npz, base.npz) is made only if it is missing. HANDS_OUT and HANDS_PACK as in hands/persons.py. PYTHON and BLENDER name the programs if they are somewhere else.
set -eo pipefail
cd "$(dirname "$0")/.."; who=${1:?whose hands? a name from hands/persons.py}; from=${2:-base}; PY=${PYTHON:-/opt/miniconda3/bin/python3}; B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
out=${HANDS_OUT:-build/hands}; log="$out/make_$who.log"; mkdir -p "$out/shots" "$out/maps"; : > "$log"
player=$(cd hands && $PY -c "import persons; print(persons.PEOPLE[persons.asked()]['set'] == 'player')" "$who"); go=
step() { n=$1; shift; [ "$n" = "$from" ] && go=1; [ -n "$go" ] || return 0; a=$SECONDS; echo "== $*" >> "$log"; "$@" >> "$log" 2>&1 || { echo "$n FAILED: see $log"; tail -5 "$log"; exit 1; }; echo "$n $((SECONDS - a)) s"; }
shared() { [ -f "$out/src.npz" ] || "$B" -b --factory-startup --disable-autoexec -P hands/source.py; [ -f "$out/base.npz" ] || $PY hands/base.py; }
grips=ear,phone; [ "$player" = True ] && grips=phone,ear,key,wheel,wall,handle,brake,gear,crank,pick,side
step base shared
step rig $PY hands/rig.py "$who"
step nails $PY hands/nails.py "$who"
step joints $PY hands/seejoints.py "$who"
step paint $PY hands/paint.py "$who"
step grip $PY hands/grip.py "$who"
step look $PY hands/see.py "$who" $grips "grips_$who"
if [ "$player" = True ]; then step reach $PY hands/reach.py "$who"; step side $PY hands/reach.py "$who" side; fi
step bake $PY hands/bake.py "$who"
step anim $PY hands/anim.py "$who"
step export $PY hands/export.py "$who" maps
[ -n "$go" ] || { echo "there is no step called $from"; exit 1; }
