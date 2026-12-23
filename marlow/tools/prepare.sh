#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ -n "${CITY_PACK:-}" ]] || tools/inputs.sh --need
city="${CITY_PACK:-build/input/game3d/packs/city}"
python="${COOK_PYTHON:-/opt/miniconda3/bin/python3}"
[[ -x "$python" ]] || python=python3
if [[ ! -s "$city/street.mesh" || ! -s "$city/city.json" || ! -d "$city/tiles" ]]; then
    echo "Set CITY_PACK to the baked game3d/packs/city directory." >&2
    exit 1
fi
mkdir -p build/content build/generated build/matplotlib
export MPLCONFIGDIR="$PWD/build/matplotlib"
"$python" tools/cook_mesh.py "$city"
"$python" tools/cook_ground.py "$city"
"$python" tools/cook_world.py "$city"
"$python" tools/cook_weather.py "$city"
"$python" tools/cook_rays.py "$city"
"$python" tools/cook_city.py "$city"
"$python" tools/cook_sight.py "$city"
"$python" tools/cook_cars.py "$city"
"$python" tools/cook_bent.py "$city"
"$python" tools/cook_loose.py "$city"
"$python" tools/cook_crash.py "$city"
"$python" tools/cook_felled.py "$city"
"$python" tools/cook_plan.py "$city"
"$python" tools/cook_signs.py
tools/cook_textures.sh
tools/cook_audio.sh "$city"
tools/episode.sh --refresh
tools/shaders.sh
