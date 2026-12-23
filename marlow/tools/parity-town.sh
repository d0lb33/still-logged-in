#!/bin/bash
# Hours of driving over the whole city by itself, native and ours with the same dice: every lane, anything at random,
# backwards, stood everywhere, up Signal Hill, crashed and driven away from. Counts whatever no car and no camera should do.
#   tools/parity-town.sh [minutes a run, 60]
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD; work=$root/${WORK:-build/work/town}; mkdir -p "$work/packs"
pack="${PACK:-build/input/game3d/packs/city}"; ln -sfn "$(cd "$pack" && pwd)" "$work/packs/city"
G=../game3d
swiftc -O -wmo -swift-version 5 -suppress-warnings -parse-as-library -o $work/town-swift $G/city/{Ground,CityGround,Route,Car,Crush,Smash,Rig,Traffic}.swift $G/Bench/town.swift
clang++ -std=c++17 -O2 -Wall -Wextra -Wno-format-security -Isrc tests/city/{parts,town}.cpp src/{walk,drive,boarding,seating,companion,crash,assets}.cpp -framework CoreFoundation -o $work/town-cpp
rm -f $work/{swift,cpp}-*.txt
for m in roads wild back spots hill crash; do for s in 1 2; do echo $m $s ${1:-60}; done; done |
  WORK=$work ROOT=$root xargs -P 12 -L 1 sh -c 'cd $WORK && ./town-swift $0 $1 $2 > swift-$0-$1.txt 2>&1; cd $ROOT/build && $WORK/town-cpp $0 $1 $2 > $WORK/cpp-$0-$1.txt 2>&1'
python3 - "$work" <<'PY'
import collections, glob, sys
count, end = {}, {}
for who in ('swift', 'cpp'):
    lines = [l for p in glob.glob(f'{sys.argv[1]}/{who}-*.txt') for l in open(p)]
    count[who] = collections.Counter(l.split('\t')[1] for l in lines if l.startswith('FAULT'))
    end[who] = sum(' hours, ' in l for l in lines)
    print(who, *(l.strip() for l in lines if l.startswith('away')), sep='; ')
bad = end['cpp'] < 12 or end['swift'] < 12
print('%-12s native  ours' % '')
for k in sorted(set(count['swift']) | set(count['cpp'])):
    a, b = count['swift'][k], count['cpp'][k]
    # The metal is chaotic, so the two count different crashes: not the same number, but as rare.
    worse = b > a + 3 * (a + 1) ** .5 + 3
    bad |= worse
    print('%-12s %6d %5d %s' % (k, a, b, 'BAD' if worse else ''))
sys.exit(bad)
PY
# And the game itself without a picture, as Bench/play.sh: through the traffic, stood in a lane, out and in all over the city, on foot at walls.
clang++ -std=c++17 -O2 -Wall -Wextra -Wno-format-security -Ithird_party/sokol -Isrc tests/city/play.cpp src/{roads,walk,drive,boarding,seating,companion,crash,assets}.cpp -framework CoreFoundation -o $work/play
for m in trips rest doors feet; do for s in 1 2 3; do echo $m $s ${1:-60}; done; done |
  WORK=$work ROOT=$root xargs -P 12 -L 1 sh -c 'cd $ROOT/build && $WORK/play $0 $1 $2 > $WORK/play-$0-$1.txt 2>&1 || echo "FAULT	broke" >> $WORK/play-$0-$1.txt'
grep -h " hours, " $work/play-*.txt
python3 - $work/play-*.txt <<'PY'
import collections, sys
# What the native game may do in as many hours; everything else never.
most = {'skips': 3, 'in wall': 2, 'through': 2, 'put onto': 2, 'rolls': 1, 'in own car': 1, 'jam': 30}
n = collections.Counter(l.rstrip().split('\t')[1] for p in sys.argv[1:] for l in open(p) if l.startswith('FAULT'))
for k, c in n.items(): print('BAD ' if c > most.get(k, 0) else '    ', k, c, 'at most', most.get(k, 0))
sys.exit(any(c > most.get(k, 0) for k, c in n.items()))
PY
