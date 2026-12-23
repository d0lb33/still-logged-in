#!/bin/zsh
# people/body.sh NAME [from=STEP] [only=STEP] [head] [sit]     a whole person, from people/cast/NAME.json to packs/people/walkers. See people/guide/body.md.
# A step inside "if" does not stop at its first failure: chain its commands with &&.
# Steps, in order: neck head walk fall dress thin pack. The head is made by people/face.sh the first time; say head to have it made again.
# sit: also in a car, at the wheel and as a passenger -> packs/people/riders. For somebody already made: only=sit
set -e; set -o pipefail
cd "${0:A:h}/.."; P=${PYTHON:-/opt/miniconda3/bin/python3}; name=$1; [[ -n "$name" ]] || { echo "whose? people/body.sh NAME"; exit 1 }; shift
from=; only=; head=; sit=; for a in "$@"; do case $a in from=*) from=${a#*=};; only=*) only=${a#*=};; head) head=1;; sit) sit=1;; *) echo "what is $a?"; exit 1;; esac; done
steps="neck head walk fall dress thin pack"; [[ -n "$sit" || "$from$only" == sit ]] && steps+=" sit"; for s in $from $only; do [[ " $steps " == *" $s "* ]] || { echo "no step $s; there are: $steps"; exit 1 }; done
export PERSON=$name; mkdir -p build/people/coat build/people/tmp; log=build/people/tmp/log-$name; mkdir -p "$log"; t0=$SECONDS
stand=$($P -c "import sys; sys.path.insert(0, 'people'); import describe as d; d.body('$name'); print(d.moves('$name')[1])")
more=(${=$($P -c "import sys; sys.path.insert(0, 'people'); import describe as d; print(*('${name}_' + m for m in d.body('$name')['more']))")})          # a run, hands in the pockets after a while, ...
step() {
    local s=$1; shift; if [[ -n "$only" ]]; then [[ "$only" == "$s" ]] || return 0; elif [[ -n "$from" ]]; then [[ "$from" == "$s" ]] || return 0; from=; fi
    local t=$SECONDS; if "$@" >"$log/$s.log" 2>&1; then echo "$s: $((SECONDS - t)) s"; else echo "$s stopped. $log/$s.log ends with:"; tail -4 "$log/$s.log"; exit 1; fi
}
# shoes and painted cloth belong to everybody: made the first time somebody wears them
wear=(${=$($P -c "import sys; sys.path.insert(0, 'people'); import describe as d; b = d.body('$name'); print(b['shoes'], b['coat'], b['trousers'])")})
neck() { local c; { [[ -f build/people/$wear[1].npz ]] || $P people/boots.py } && for c in $wear[2] $wear[3]; do [[ -f art/people/${c}_color.png ]] || $P people/coat_paint.py $c || return 1; done && $P people/cloth/ring.py $name }
head() { if [[ -n "$head" || ! -f build/people/${name}_rest.npz ]]; then people/face.sh $name; else echo "already there"; fi }
walk() { local m; for m in $name $stand $more; do $P -I people/walk.py $m || return 1; done }
fall() { local m i; local -a a; for m in $name $stand $more; do $P people/cloth/_j_drape.py walk_$m & a+=$!; done; for i in $a; do wait $i || return 1; done }
dress() { $P people/dress.py $name 0 16 32 48 && $P people/dress.py $stand 0 32 }
thin() { people/turn.sh -b --factory-startup -P people/thin.py && [[ -f build/people/thin_$name.npz ]] }
pack() { $P people/send.py $name }
sit() { $P people/sit.py $name }
for s in ${=steps}; do step $s $s; done
grep -h "^triangles\|^a round\|^pictures" "$log/pack.log" 2>/dev/null || true
if [[ -z "$only" || "$only" == pack ]]; then echo "$name is in ${PACKS:-packs}/people/walkers after $((SECONDS - t0)) s."; fi
