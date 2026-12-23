#!/bin/bash
# Five moments of a drive, played by the native game and by ours, side by side in build/parity/b12-drive-*.jpg:
# leaves flying off a bush, the eye beside a wall, hands on the door, over the shoulder, back in.
# RUN: the folder with content/ in it, build if not said.
# Prints where both cars and both eyes were, and fails when an eye is more than 10 cm off.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD; work=$root/${WORK:-build/work/ride}; mkdir -p "$work/src" "$work/swift" "$work/cpp" build/parity
packs="${PACKS:-$root/build/input/game3d/packs}"; G=$root/../game3d
rm -f "$work"/src/*; cp $G/Engine/*.swift "$work/src/"
for f in Ground CityGround Car Crush Smash Posts Shards Wreck Pileup Din Rig Route Traffic Loose CarVoice Radio Entrance Boarding Companion Seating Roam; do cp $G/city/$f.swift "$work/src/"; done
ln -sfn "$G/people_export" "$work/people_export"
if [ ! -f "$work/mac.metallib" ] || [ -n "$(find "$G/Engine" -name '*.metal' -newer "$work/mac.metallib")" ]; then
    for f in $G/Engine/*.metal; do xcrun metal -w -std=metal3.1 -c "$f" -o "$work/$(basename "$f" .metal).air"; done
    xcrun metallib "$work"/*.air -o "$work/mac.metallib"
fi
swiftc -O -suppress-warnings -swift-version 5 -parse-as-library "$work"/src/*.swift tests/city/ride/main.swift -module-name ride -o "$work/ride-swift"
WORK=$work tests/parity/cpp.sh build
clang++ -std=c++17 -O2 -fobjc-arc -DSOKOL_METAL -Ithird_party/sokol "-I$work/shaders" -Ibuild/generated -Isrc -c tests/city/ride.mm -o "$work/ride.o"
clang++ "$work/ride.o" $(ls "$work"/obj/*.o | grep -v /parity) -framework AppKit -framework Metal -framework MetalFX -framework QuartzCore -o "$work/ride-cpp"
(cd "$work" && ./ride-swift "$packs/marlow" "$packs/city" mac.metallib swift | tee swift.txt)
(cd "${RUN:-build}" && "$work/ride-cpp" "$work/cpp" | tee "$work/cpp.txt")
"${PYTHON:-python3}" - "$work" <<'PY'
import math, sys
from PIL import Image
w = sys.argv[1]
rows = [{l.split()[0]: [float(x) for x in l.replace('car', '').replace('eye', '').split()[1:]] for l in open(f'{w}/{n}.txt') if ' eye ' in l} for n in ('swift', 'cpp')]
bad = len(rows[1]) != 5
for n, a in rows[0].items():
    b = rows[1][n]
    car, eye = math.dist(a[:3], b[:3]), math.dist(a[4:7], b[4:7])
    bad |= eye > .1 + car
    print(f'{n:8} car {car:.3f} m, eye {eye:.3f} m, view {abs(math.remainder(a[7]-b[7], 2*math.pi)):.4f}, tilt {abs(a[8]-b[8]):.4f}, lens {abs(a[9]-b[9]):.1f}', 'BAD' if eye > .1 + car else '')
    p, q = (Image.open(f'{w}/{f}/{n}.png').convert('RGB') for f in ('swift', 'cpp'))
    both = Image.new('RGB', (p.width+q.width+8, p.height)); both.paste(p, (0, 0)); both.paste(q, (p.width+8, 0))
    both.save(f'build/parity/b12-drive-{n}.jpg', quality=90)
sys.exit(bad)
PY
