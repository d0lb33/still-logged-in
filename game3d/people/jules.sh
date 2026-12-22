#!/bin/zsh
# people/jules.sh: Jules from start to finish: walk, clothes, hair, together
cd "${0:A:h}/.."; P=/opt/miniconda3/bin/python3; $P -I people/walk.py jules Rushed:0.75 Neutral:0.25 | tail -3; $P people/cloth/_j_drape.py walk_jules | grep -v hung; $P people/waves.py jules | tail -1; $P people/cast.py jules | tail -1; $P people/dress.py jules 0 16 32 48
