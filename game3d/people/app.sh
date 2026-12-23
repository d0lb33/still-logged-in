#!/bin/bash
# people/app.sh OUTFOLDER W H from=x,y to=x,y walk=1 ...   as tools/roam.sh, but in a copy of the engine with Jules hooked in (people/hook.py), so nothing of anybody else's is touched
set -eo pipefail
cd "$(dirname "$0")/.."; A=build/people/app; mkdir -p $A/src/people_export $A/src/Engine $A/src/City $A/src/Harness $A/air
cp Engine/*.swift Engine/*.metal Engine/*.h $A/src/Engine/; cp City/*.swift $A/src/City/; cp Harness/drive.swift $A/src/Harness/; cp people_export/Skin.h $A/src/people_export/; cp $A/Jules.swift $A/Jules.metal $A/src/Engine/
[ -z "$FACES" ] || cp "$FACES"/Face.* $A/src/Engine/        # FACES=folder: somebody's newer Face.swift and Face.metal instead of the tree's
/opt/miniconda3/bin/python3 people/hook.py $A/src
air=(); for f in $A/src/Engine/*.metal; do s=$(basename "$f" .metal); if xcrun metal -std=metal3.1 -c "$f" -o "$A/air/$s.air" 2>"$A/air/$s.log"; then air+=("$A/air/$s.air"); else echo "left out: $f" >&2; grep -A3 error "$A/air/$s.log" | head -20 >&2; fi; done
xcrun metallib "${air[@]}" -o $A/mac.metallib
S=$A/src; swiftc -O -suppress-warnings -swift-version 5 -parse-as-library $S/Engine/*.swift $S/City/{Ground,CityGround,Car,Rig,Route,Traffic,Loose,CarVoice,Radio,Entrance,Roam}.swift $S/Harness/drive.swift -module-name drive -o $A/drive
[ "$1" = build ] || exec $A/drive ${PACKS:-packs}/marlow ${PACKS:-packs}/city $A/mac.metallib "$@"
