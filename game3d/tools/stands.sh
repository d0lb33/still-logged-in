#!/bin/bash
# tools/stands.sh [NAME...]   does everything stand where it could stand? NAME: a room, or city/BLOCK. Without names: all of them. Needs build/NAME/scene.blend, which modelling leaves behind.
# What it finds that is right goes into tools/stands.json with the reason. tools/check.sh repeats what is still open.
cd "$(dirname "$0")/.."; set -- "$@"; B=/Applications/Blender.app/Contents/MacOS/Blender; mkdir -p build/stands
if [ "$1" = -one ]; then set -- "$2"; l="build/stands/$(echo "$1" | tr / -).log"; "$B" -b "build/$1/scene.blend" --disable-autoexec -P tools/stands.py > "$l" 2>&1; grep -E "STANDS-SUM" "$l" || echo "FAILED: $1 could not be looked through, see $l"; exit; fi
[ $# -gt 0 ] || set -- $(ls -d build/*/scene.blend build/city/*/scene.blend | sed 's|build/||; s|/scene.blend||' | grep -vE '^(stand|test)$')
printf '%s\n' "$@" | xargs -P "${LANES:-4}" -I{} tools/stands.sh -one {}
