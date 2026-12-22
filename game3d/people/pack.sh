#!/bin/zsh
# people/pack.sh [paint]: the clothes as they last fell, with the head as people/face.sh last made it -> packs/people/walkers. paint: the cloth's pictures again
cd "${0:A:h}/.."; P=/opt/miniconda3/bin/python3; M=()
[[ " $* " == *" paint "* ]] && { $P people/coat_paint.py >/dev/null; M=(maps) }
$P people/dress.py jules 0 16 32 48 | grep -E "ready|Err" & $P people/dress.py jules_idle_pocket 0 32 | grep -E "ready|Err"; wait
people/turn.sh -b --factory-startup -P people/thin.py 2>&1 | grep -E "Error|line"; $P people/send.py jules pose=idle_pocket ${MAPS:+maps} $M 2>&1 | grep -vE "slopes|light through"
