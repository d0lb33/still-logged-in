#!/bin/bash
# The mixer with no sound card: levels, silence, clicks, side, pitch, ducking, loops and what it costs.
#   test_sound.sh            the checks alone
#   test_sound.sh --native   also renders the same scenes with the Swift engine and compares them (a Mac, a few minutes)
# SANITIZE=1 runs under the address and undefined behaviour sanitizers, SANITIZE=thread under the thread sanitizer.
set -euo pipefail
cd "$(dirname "$0")/.."
work=build/work/sound-test
mkdir -p "$work/cpp"
[[ -s build/content/sounds.bank && -s build/content/sounds.dat ]] || python3 tools/cook_sounds.py
flags=(-std=c++17 -Wall -Wextra -O2 -Isrc)
case "${SANITIZE:-0}" in
    1) flags+=(-g -fsanitize=address,undefined -fno-omit-frame-pointer) ;;
    thread) flags+=(-g -fsanitize=thread) ;;
esac
[[ "$(uname -s)" == Darwin ]] && flags+=(-framework CoreFoundation) || flags+=(-pthread)
"${CXX:-clang++}" "${flags[@]}" tests/sound_test.cpp src/assets.cpp -o "$work/sound_test"
# The game's side of it: a walk, a drive, a room and the story's own sounds. It needs the city's ground and the story's voices.
if [[ -s build/content/episode.pcm && -s build/generated/story_data.hpp ]]; then
    "${CXX:-clang++}" "${flags[@]}" -Ithird_party/sokol -Ibuild/generated tests/ambience_test.cpp src/{ambience,din,narration,assets,drive,boarding,seating,companion,crash,walk}.cpp -o "$work/ambience_test"
    (cd build && "../$work/ambience_test")
fi
if [[ "${1:-}" != --native ]]; then cd build; exec "../$work/sound_test"; fi

game="$(cd "${STORY_ROOT:-../game3d}" && pwd)"
mkdir -p "$work/native/assets"
ln -sfn "$game/audio" "$work/native/assets/audio"
ln -sfn "$game/Engine/sounds.json" "$work/native/assets/sounds.json"
cp tests/sound/reference.swift "$work/main.swift"
swiftc -suppress-warnings -O -swift-version 5 -o "$work/reference" "$game"/Engine/Sound.swift "$game"/city/{CarVoice,Radio,Ground,Crush,Smash,Wreck,Din}.swift "$work/main.swift"
"$work/reference" "$work/native" "$game/packs/city/frames.json"
(cd build && "../$work/sound_test" --write "../$work/cpp")      # after the native one, which writes down the crash it folded
python3 tests/sound/compare.py "$work/cpp" "$work/native"
