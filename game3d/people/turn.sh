#!/bin/zsh
# people/turn.sh ARGS...: runs Blender with these arguments, at most three of ours at a time.
while [ $(ps -axo args | grep -c '^/Applications/Blender.app/Contents/MacOS/Blender -b.* people/') -ge 3 ]; do sleep 2; done
exec /Applications/Blender.app/Contents/MacOS/Blender "$@"
