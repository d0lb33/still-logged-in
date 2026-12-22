#!/bin/zsh
# people/turn.sh ARGS...: runs Blender with these arguments once nobody else on this Mac is using it.
while ps -axo args | grep -q '^/Applications/Blender.app/Contents/MacOS/Blender -b'; do sleep 4; done
exec /Applications/Blender.app/Contents/MacOS/Blender "$@"
