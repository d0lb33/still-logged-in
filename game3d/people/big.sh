#!/bin/zsh
# people/big.sh NAME OUT LIGHT VIEW: one close-up, 3840 high
cd "${0:A:h}/.."; NAME=$1 OUT=$2 LIGHT=$3 VIEWS=$4 RES=3840 SAMPLES=${5:-160} LOOK=${LOOK:-14,-1} /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P people/cast_shot.py 2>&1 | grep -E "Error|line [0-9]|SHOT"
