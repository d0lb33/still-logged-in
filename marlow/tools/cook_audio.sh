#!/bin/sh
# All host-specific audio decoding is offline. The story's voices and what is held to the ear are cooked by
# cook_episode.py; everything else that is heard comes from here, for src/stage_sound.inl.
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/content
exec "${COOK_PYTHON:-python3}" tools/cook_sounds.py
