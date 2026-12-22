#!/bin/zsh
# check.sh OUT : builds the harness around the real Sound.swift, renders, then measures.
set -e
here=${0:A:h}; game=${here:h:h}; out=$1
mkdir -p $out/assets; ln -sfn $game/audio $out/assets/audio; ln -sfn $game/Engine/sounds.json $out/assets/sounds.json
swiftc -O -suppress-warnings -o $out/check $game/Engine/Sound.swift $here/check/main.swift
$out/check $out $game
/opt/miniconda3/bin/python3 $here/check/measure.py $out
