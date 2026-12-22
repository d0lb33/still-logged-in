# source tools/turn.sh   gives: turn (wait for one of the baking places), done_turn, and packing COMMAND... (one at a time: packs share files)
# BAKES=n sets how many bake at once. Four keeps this Mac's graphics chip busy without starving anybody.
turn() {
  while :; do
    for i in $(seq "${BAKES:-4}"); do if mkdir "build/.bake-$i" 2>/dev/null; then place="build/.bake-$i"; trap done_turn EXIT; return; fi; done
    sleep 0.5
  done
}
done_turn() { [ -z "${place:-}" ] || rmdir "$place" 2>/dev/null; place=; }
packing() { /usr/bin/lockf -k build/.packing "$@"; }
