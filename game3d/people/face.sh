#!/bin/bash
# people/face.sh NAME [from=STEP] [only=STEP] [try]     one head, from people/cast/NAME.json to a face the game can draw: build/faces/NAME
# Steps, in order: shape skin crease hair wet cast rest pack. See people/guide/face.md.
# try: writes everything to build/faces/try/NAME instead of build/people, art/people and build/faces/NAME.
set -eo pipefail
cd "$(dirname "$0")/.."
P=${PYTHON:-/opt/miniconda3/bin/python3}; name=$1; shift || { echo "whose? people/face.sh NAME"; exit 1; }
from=; only=; try=; for a in "$@"; do case $a in from=*) from=${a#*=};; only=*) only=${a#*=};; try) try=1;; *) echo "what is $a?"; exit 1;; esac; done
out=build/faces/$name; if [ -n "$try" ]; then out=build/faces/try/$name; mkdir -p "$out/in"; export PEOPLE_OUT="$PWD/$out/in" PEOPLE_ART="$PWD/$out/in"; fi
$P people/describe.py "$name"          # says what is wrong with the description, or which shared files are missing
steps="shape skin crease hair wet cast rest pack"; for s in $from $only; do [[ " $steps " = *" $s "* ]] || { echo "no step $s; there are: $steps"; exit 1; }; done
t0=$SECONDS; log=build/faces/tmp/log-$name; mkdir -p "$log"
step() {
    local s=$1; shift; if [ -n "$only" ]; then [ "$only" = "$s" ] || return 0; elif [ -n "$from" ]; then [ "$from" = "$s" ] || return 0; from=; fi
    local t=$SECONDS; if "$@" >"$log/$s.log" 2>&1; then echo "$s: $((SECONDS - t)) s"; else echo "$s stopped. $log/$s.log ends with:"; tail -4 "$log/$s.log"; exit 1; fi
}
step shape $P -I people/facekit.py "$name"
step skin $P people/skin.py "$name" "${name}_neck"
step crease $P people/crease.py "$name"
step hair $P people/strands.py "$name"
step wet $P people/wet.py "$name"
step cast $P people/cast.py "$name"
step rest $P people/cast.py "$name" rest
if [ -n "$try" ]; then step pack $P people_export/face.py "$name" "$out/in" "$out"; else step pack $P people_export/face.py "$name"; fi
echo "$name is in $out after $((SECONDS - t0)) s. tools/sandbox.sh open shows them."
