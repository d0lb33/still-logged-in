#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/content build/generated
python3 tools/cook_mesh.py
cp data/nav.bin build/content/
tools/cook_textures.sh
tools/cook_audio.sh
tools/shaders.sh
