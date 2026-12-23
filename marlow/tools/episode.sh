#!/bin/bash
# A pre-cooked checkout needs neither the Swift game nor the authoring tools.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ -n "${CITY_PACK:-}" ]] || tools/inputs.sh --need
city="${CITY_PACK:-build/input/game3d/packs/city}"
export STORY_ROOT="${STORY_ROOT:-$city/../..}"
python="${COOK_PYTHON:-/opt/miniconda3/bin/python3}"
[[ -x "$python" ]] || python=python3
mkdir -p build/content build/generated build/matplotlib
export MPLCONFIGDIR="$PWD/build/matplotlib"
if [[ "${1:-}" == --refresh || ! -s build/generated/story_data.hpp || ! -s build/generated/things.hpp || "$STORY_ROOT/Slice/voices.json" -nt build/generated/story_data.hpp ]]; then
    python3 tools/cook_dialogue.py "$STORY_ROOT"
fi
if [[ "${1:-}" == --refresh || ! -s build/content/episode.ui || ! -s build/content/episode.pcm || ! -s build/content/episode.ima || ( -d "$STORY_ROOT/audio/voice" && ( tools/cook_episode.py -nt build/content/episode.pcm || "$STORY_ROOT/Slice/voices.json" -nt build/content/episode.pcm ) ) ]]; then
    "$python" tools/cook_episode.py
fi
# Recreate a partial cook even if its first texture survived.
missing_files() {
    local file
    for file in "$@"; do
        [[ -s "$file" ]] || return 0
    done
    return 1
}
if [[ "${1:-}" == --refresh || ( -d "$STORY_ROOT/packs/marlow" && tools/cook_rooms.py -nt build/content/room_lobby.bin ) || "$STORY_ROOT/packs/marlow/rooms/lobby/room.mesh" -nt build/content/room_lobby.bin ]] || missing_files build/content/room_{lobby,upstairs,maps0}.bin build/content/metal/{rooms,probes}.bin; then
    "$python" tools/cook_rooms.py "$STORY_ROOT/packs/marlow"
fi
if [[ "${1:-}" == --refresh ]] || missing_files build/content/actor_{jules_face,jules_groom,sam,sam_maps,sam_groom}.bin \
        build/content/actor_{sam,jules}_{skin-c,skin-s,neck-c,neck-s,crease0,crease1,eye}.bin; then
    "$python" tools/cook_characters.py "$city"
elif [[ -f "$STORY_ROOT/packs/people/sam/face.bin" && ( "$STORY_ROOT/Slice/lips.json" -nt build/content/actor_sam.bin ||
        tools/cook_characters.py -nt build/content/actor_sam_groom.bin ||
        "$STORY_ROOT/packs/people/sam/face.bin" -nt build/content/actor_sam_groom.bin ||
        "$STORY_ROOT/packs/people/jules/face.bin" -nt build/content/actor_jules_groom.bin ) ]]; then
    # Refresh paired face and groom streams together on authoring machines.
    # Builds with pre-cooked assets only can still run without the source art.
    "$python" tools/cook_characters.py "$city" --mesh-only
fi
if [[ "${1:-}" == --refresh ]] || missing_files build/content/actor_{sam,jules}_{skin-c,skin-s,neck-c,neck-s,crease0,crease1,eye}.astc; then
    python3 tools/cook_sam_astc.py "$STORY_ROOT/packs/people/sam"
    python3 tools/cook_sam_astc.py "$STORY_ROOT/packs/people/jules"
fi
# Jules's arms, and how the light of the rooms falls on them and on the phone.
if [[ "${1:-}" == --refresh || tools/cook_hands.py -nt build/content/jules_hands.bin || "$city/things/hands_jules/hands.bin" -nt build/content/jules_hands.bin ]] ||
    missing_files build/content/jules_hands.bin build/content/actor_jules_hand-{c,s,m}.{bin,astc}; then
    if [[ -d "$city/things/hands_jules" ]]; then "$python" tools/cook_hands.py "$city"; fi
fi
# The two phones, and the pictures and large letters of their pages.
if [[ "${1:-}" == --refresh || tools/cook_phone.py -nt build/content/phone.art || "$STORY_ROOT/packs/marlow/phone/held.bin" -nt build/content/phone.bin ]] || missing_files build/content/phone.{bin,art}; then
    if [[ -d "$STORY_ROOT/packs/marlow/phone" ]]; then "$python" tools/cook_phone.py "$STORY_ROOT"; fi
fi
if [[ "${1:-}" == --refresh || tools/cook_room_light.py -nt build/content/room_light.dat ]] || missing_files build/content/room_light.dat; then
    if [[ -d "$STORY_ROOT/packs/marlow" ]]; then "$python" tools/cook_room_light.py "$STORY_ROOT/packs/marlow"; fi
fi

# The pavement before the doors of the theatre, as the street has it.
if [[ "${1:-}" == --refresh || tools/cook_doorstep.py -nt build/content/doorstep.bin ]] || missing_files build/content/doorstep.bin; then
    if [[ -d "$STORY_ROOT/packs/marlow" ]]; then python3 tools/cook_doorstep.py "$STORY_ROOT/packs/marlow"; fi
fi

# The laptop in the lobby, whose clock is the story's.
if [[ "${1:-}" == --refresh || tools/cook_laptop.swift -nt build/content/laptop.dat ]] || missing_files build/content/laptop.dat; then
    if [[ -d "$STORY_ROOT/packs/marlow" ]] && command -v swiftc >/dev/null; then
        swiftc -O tools/cook_laptop.swift -o build/cook_laptop
        build/cook_laptop "$("$python" -c 'import json,sys;print(list(json.load(open(sys.argv[1]))["mats"]).index("Sound desk screen"))' "$STORY_ROOT/packs/marlow/rooms/lobby/room.json")" build/content/laptop.dat
    fi
fi

walkers="$STORY_ROOT/packs/people/walkers"
if [[ "${1:-}" == --refresh ]] || missing_files build/content/{crowd.dat,actor_crowd_maps.bin,actor_jules_body.bin,actor_sam_body.bin,actor_wear_seat_light.astc,actor_worn_seat_light.bin} build/content/actor_p{01,02,03,04,05,06,07,08,09,10}_{far,near}.bin ||
    { [[ -d "$walkers" ]] && [[ tools/cook_crowd.py -nt build/content/crowd.dat || -n "$(find "$walkers" "$walkers/../riders" -type f -newer build/content/crowd.dat -print -quit)" ]]; }; then
    "$python" tools/cook_crowd.py "$walkers"
fi

# Stage the same acknowledgements and full license notices on every platform.
for notice in credits/*.txt; do
    target="build/content/${notice##*/}"
    if ! cmp -s "$notice" "$target"; then cp "$notice" "$target"; fi
done
