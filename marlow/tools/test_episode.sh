#!/bin/bash
# Offline checks for the same cues, subtitles and cooked audio the game uses.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
generated="${GENERATED:-build/generated}"
export GENERATED="$generated"
if [[ ! -s "$generated/story_data.hpp" ]]; then
    if [[ -n "${STORY_ROOT:-}" ]]; then python3 tools/cook_dialogue.py "$STORY_ROOT"
    else python3 tools/cook_dialogue.py
    fi
fi
if [[ ! -s build/content/episode.pcm || ! -s build/content/episode.ima ]]; then
    bash tools/episode.sh
fi

python3 - <<'PY'
from pathlib import Path
import re
import struct

import os
source = Path('src/story.cpp').read_text(encoding='utf-8')
data = Path(os.environ['GENERATED'], 'story_data.hpp').read_text(encoding='utf-8')
voices = {k: float(t) for k, t in re.findall(r'\{"([^"]+)", \{"[^"]+", ([.0-9]+),', data)}
bank = Path('build/content/episode.pcm').read_bytes()
magic, n, tape_rate = struct.unpack_from('<4sII', bank)
assert magic == b'MRV3' and tape_rate == 32000
offset = 12
clips = {}
for _ in range(n):
    name, frames, rate, wide, form = struct.unpack_from('<48s4I', bank, offset)
    key = name.rstrip(b'\0').decode()
    assert key and key not in clips and frames > 0, key
    if key in voices: assert (rate, wide, form) == (48000, 1, 0), key
    elif key.endswith('_air'): assert (rate, wide, form) == (24000, 2, 2) and key[:-4] in voices, key
    else: assert rate in (22050, 48000) and wide == 1 and form < 2, key
    clips[key] = frames / rate
    offset += 64 + wide * (2 * frames if form == 0 else (frames + 2040) // 2041 * 1024 if form == 1 else (frames + 125) // 126 * 128)
assert offset == len(bank)
# Literal voice and sound IDs in the script, plus runtime-composed stair cues.
cues = set(re.findall(r'"((?:[sj]\.|vm|line_|ring_|score_|ui_|phone_|keys_|door_|car_door_|take_|rain_)[a-z0-9_.]*)"', source))
cues -= {'score_ring_', 'vm.marlow'}
spoken = {k for k in cues if k == 'vm' or k.startswith(('j.', 's.'))}
assert spoken and not (spoken - voices.keys()), f'No subtitle data for {spoken - voices.keys()}'
cues.update(f'score_ring_{i}' for i in range(1,5))
cues.update(('bed_lobby','bed_stairs','bed_booth'))
required = cues | voices.keys()
assert not (required - clips.keys()), f'Audio missing for {required - clips.keys()}'
for key, seconds in voices.items():
    # A line lasts until the room around it has rung out, or as long as the voice where there is none.
    assert abs(clips.get(key + '_air', clips[key]) - seconds) < .05, f'{key} audio is out of sync'
    assert clips[key] <= seconds + .05, f'{key} is cut short'
home = Path('../game3d/audio/voice')
if home.is_dir():
    recorded = {p.name[:-8] for p in home.glob('*_air.m4a')} & voices.keys()
    assert recorded == {k[:-4] for k in clips if k.endswith('_air')}, 'Rooms missing or left over'
print(f'{len(voices)} voices aligned, {sum(k.endswith("_air") for k in clips)} with their room, {len(cues)} required cues found in {n} clips.')
PY

compiler="${CXX:-clang++}"
flags=(-std=c++17 -Wall -Wextra -O1 -Isrc -I"$generated")
if [[ "${SANITIZE:-0}" == 1 ]]; then
    flags+=(-g -fsanitize=address,undefined -fno-omit-frame-pointer)
fi
"$compiler" "${flags[@]}" src/{story,companion,boarding,seating}.cpp tests/story_test.cpp -o build/story_test
build/story_test

if [[ "$(uname -s)" == Darwin ]]; then flags+=(-framework CoreFoundation); fi
"$compiler" "${flags[@]}" src/narration.cpp src/assets.cpp tests/narration_test.cpp -o build/narration_test
cd build
if [[ -s episode-cook/recording.wav ]] && command -v ffmpeg >/dev/null; then
    ffmpeg -loglevel error -y -i episode-cook/recording.wav -ss 784.5 -t 1 -f s16le episode-cook/check.raw
    ./narration_test episode-cook/check.raw
else
    ./narration_test
fi
