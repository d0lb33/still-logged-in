#!/bin/zsh
# people/all.sh: shape, skin, eyes and hair of the hero, in order
cd "${0:A:h}"; PY=/opt/miniconda3/bin/python3; $PY head.py && $PY eye.py && $PY hair.py && $PY skin.py ${1:-hero}
