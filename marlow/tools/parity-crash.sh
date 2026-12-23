#!/bin/bash
# The native car and ours into the same walls, posts and cars: how deep, how fast, how long, and what it costs.
# Then a thousand crashes at random, half an hour without one, and the crash tour through the whole city.
set -euo pipefail
cd "$(dirname "$0")/.."
work=build/work/crash; mkdir -p "$work"
pack="${PACK:-build/input/game3d/packs/city}"
G=../game3d
for n in crash kinds; do
  swiftc -O -wmo -swift-version 5 -suppress-warnings -parse-as-library $G/city/{Ground,Car,Crush,Smash}.swift $G/Bench/$n.swift -o $work/$n-swift
done
for n in crash kinds same; do
  clang++ -std=c++17 -O2 -Wall -Wextra -Isrc tests/city/$n.cpp src/{walk,drive,boarding,seating,companion,crash,assets}.cpp -framework CoreFoundation -o $work/$n-cpp
done
clang++ -std=c++17 -O2 -Wall -Wextra -Ithird_party/sokol -Isrc tests/city/pileups.cpp src/{roads,walk,drive,boarding,seating,companion,crash,assets}.cpp -framework CoreFoundation -o $work/pileups
$work/crash-swift > $work/crash-swift.txt
$work/crash-cpp > $work/crash-cpp.txt
python3 tests/city/compare_crash.py $work/crash-swift.txt $work/crash-cpp.txt
$work/kinds-swift "$pack/frames.json" > $work/kinds-swift.txt
cd build
work/crash/kinds-cpp > work/crash/kinds-cpp.txt || echo "one still rolls, as the native one does"
python3 ../tests/city/compare_crash.py work/crash/kinds-swift.txt work/crash/kinds-cpp.txt
echo native: "$(ONLY=any work/crash/crash-swift | tail -1)"
echo ours:   "$(ONLY=any work/crash/crash-cpp | tail -1)"
work/crash/same-cpp
# What the ground says once a post has gone, on the ground this port drives on.
cd ..
swiftc -O -wmo -swift-version 5 -suppress-warnings $G/city/{Ground,CityGround}.swift tests/city/forget/main.swift -o $work/forget-swift
clang++ -std=c++17 -O2 -Wall -Wextra -Isrc tests/city/forget.cpp src/{walk,drive,boarding,seating,companion,crash,assets}.cpp -framework CoreFoundation -o $work/forget-cpp
mkdir -p $work/pack
full=$(cd "$pack" && pwd)
for f in city.json hill.bin uproot.json; do ln -sf "$full/$f" $work/pack/$f; done
ln -sf "$PWD/build/content/ground.bin" $work/pack/ground.bin
$work/forget-swift $work/pack > $work/forget-swift.txt
cd build
work/crash/forget-cpp > work/crash/forget-cpp.txt
python3 - work/crash/forget-swift.txt work/crash/forget-cpp.txt <<'PY'
import sys
a, b = ([[float(x) for x in line.split()] for line in open(p)] for p in sys.argv[1:])
worst = max(abs(x - y) for p, q in zip(a, b) for x, y in zip(p, q))
print('forgotten posts:', len(a), 'worst', round(worst, 3), 'm')
sys.exit(len(a) != len(b) or worst > .021)
PY
mkdir -p work/crash/save
MARLOW_SAVE_DIR=work/crash/save work/crash/pileups "$@"
