#!/bin/bash
# Prefer the gameplay captures from tools/weather-tour.sh and tools/test.sh.
# A clean checkout can use the original film artwork without a Metal device.
set -euo pipefail
cd "$(dirname "$0")/.."
out="${1:-build/web}"
mkdir -p "$out"
cp ../game3d/Phone/PhoneAssets/InstrumentSerif-{Regular.ttf,LICENSE.txt} "$out/"
poster() {
    local target="$1" source
    shift
    for source in "$@" ../films/look/renders/marlow_front_4k_v2.png; do
        if [[ -s "$source" ]]; then break; fi
    done
    if command -v sips >/dev/null; then
        sips -s format jpeg -s formatOptions 93 -Z 1920 "$source" --out "$out/$target.jpg" >/dev/null
    elif command -v magick >/dev/null; then
        magick "$source" -resize '1920x1920>' -quality 93 "$out/$target.jpg"
    else
        ffmpeg -v error -y -i "$source" -frames:v 1 -q:v 2 "$out/$target.jpg"
    fi
}
poster poster build/weather-frames/frame-0000.png build/weather-preview/frame-0000.png build/arrival.png
poster poster-tall build/mobile/portrait.png build/portrait.png
