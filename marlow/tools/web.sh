#!/bin/bash
# Compile the shared game, stage the browser player and generate the city packs.
set -eo pipefail
cd "$(dirname "$0")/.."
if ! command -v emcmake >/dev/null; then
    sdk="${EMSDK:-$PWD/build/emsdk}"
    if [[ ! -f "$sdk/emsdk_env.sh" ]]; then
        echo "Activate Emscripten or install emsdk under build/emsdk. See platforms/PORTS.md." >&2
        exit 1
    fi
    EMSDK_QUIET=1 source "$sdk/emsdk_env.sh" >/dev/null
fi
set -u
if [[ ! -s build/content/street.bin || ! -s build/content/rays.bin || ! -s build/content/v-cabin.array || ! -s build/content/a_quay.tex || ! -s build/original/h_quay.tex ]]; then
    tools/prepare.sh
else
    tools/episode.sh
    tools/shaders.sh
fi
mkdir -p build/web
emcmake cmake -S . -B build/wasm -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build/wasm --target marlow --parallel "${JOBS:-8}"
tools/web_poster.sh
cp platforms/web/{index.html,player.css,player.js} build/web/
python3 tools/stage_mobile.py
python3 tools/pack_web.py "$@"
echo "Ready in build/web. Run python3 -m http.server 8058 --bind 127.0.0.1 --directory build/web"
