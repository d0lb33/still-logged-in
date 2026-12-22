#!/bin/zsh
# test.sh OUT : the real SoundStage, CarVoice and PassingCars, a scripted drive, then numbers and pictures.
set -e
here=${0:A:h}; game=${here:h:h}; out=${1:A}
mkdir -p $out/assets; ln -sfn $game/audio $out/assets/audio; ln -sfn $game/Engine/sounds.json $out/assets/sounds.json
swiftc -suppress-warnings -O -swift-version 5 -o $out/drive $game/Engine/Sound.swift $game/city/CarVoice.swift $game/city/Ground.swift $here/test/main.swift
$out/drive $out
/opt/miniconda3/bin/python3 $here/judge.py $out
