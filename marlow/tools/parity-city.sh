#!/bin/bash
# Drives the native car and ours with the same thumbs, and reports how far apart they end up.
set -euo pipefail
cd "$(dirname "$0")/.."
work=build/work/city; mkdir -p "$work"
pack="${PACK:-build/input/game3d/packs/city}"
G=../game3d/city
swiftc -O -wmo -swift-version 5 -suppress-warnings $G/{Ground,CityGround,Car,Crush,Smash,Rig}.swift tests/city/main.swift -o $work/car-swift
clang++ -std=c++17 -O2 -Wall -Wextra -Isrc tests/city/car.cpp src/{walk,drive,boarding,seating,companion,crash,assets}.cpp -framework CoreFoundation -o $work/car-cpp
python3 -c "
import json,sys
c=json.load(open(sys.argv[1]+'/city.json'))
for e in c['edges']:
    if e['road']=='hill':
        for p in e['points']: print(*p)" "$pack" > $work/hill.txt
$work/car-swift "$pack" > $work/car-swift.txt
(cd build && work/city/car-cpp work/city/hill.txt > work/city/car-cpp.txt)
$work/car-swift "$pack" -0.00001 > $work/car-aside.txt
python3 tests/city/compare.py $work/car-swift.txt $work/car-cpp.txt $work/car-aside.txt

# The same evening of traffic, second by second, and every loose thing knocked over.
swiftc -O -wmo -swift-version 5 -suppress-warnings $G/{Ground,CityGround,Route,Car,Crush,Smash,Traffic}.swift tests/city/traffic/main.swift -o $work/traffic-swift
swiftc -O -wmo -swift-version 5 -suppress-warnings $G/{Ground,CityGround,Route,Car,Crush,Smash,Traffic,Loose}.swift tests/city/loose/main.swift -o $work/loose-swift
for n in traffic loose; do
  clang++ -std=c++17 -O2 -Wall -Wextra -ffp-contract=off -Isrc tests/city/{parts,$n}.cpp src/{walk,drive,boarding,seating,companion,crash,assets}.cpp -framework CoreFoundation -o $work/$n-cpp
done
for seed in 1984 7 3; do
  $work/traffic-swift "$pack" "${SECONDS_OF_TRAFFIC:-600}" $seed build/content > $work/traffic-swift.txt
  (cd build && work/city/traffic-cpp "${SECONDS_OF_TRAFFIC:-600}" $seed > work/city/traffic-cpp.txt)
  python3 tests/city/compare_traffic.py $work/traffic-swift.txt $work/traffic-cpp.txt
done
$work/loose-swift "$pack" build/content > $work/loose-swift.txt
(cd build && work/city/loose-cpp > work/city/loose-cpp.txt)
python3 - $work/loose-swift.txt $work/loose-cpp.txt <<'PY'
import math, sys
a, b = ([line.split() for line in open(p)] for p in sys.argv[1:])
assert [r[:3] for r in a] == [r[:3] for r in b], 'other things moved'
assert sum(p[3:5] != q[3:5] for p, q in zip(a, b)) < 5, 'they came to rest, or were heard, at other times'
far = max(math.dist([float(x) for x in p[5:8]], [float(x) for x in q[5:8]]) for p, q in zip(a, b))
print('loose things:', len(a), 'positions, worst', round(far, 4), 'm')
sys.exit(far > .05)
PY

# What the guide says on the way from everywhere to everywhere. The native
# classes sit among the views, so their lines are taken out of that file.
{ echo 'import QuartzCore'; echo 'import simd'; sed -n '/^struct CityPlace/,/^enum CityGlyph/p' $G/MapViews.swift | sed '$d'; } > $work/words.swift
swiftc -O -swift-version 5 -suppress-warnings $G/{Ground,CityGround}.swift $work/words.swift tests/city/guide/main.swift -o $work/guide-swift
clang++ -std=c++17 -O2 -Wall -Wextra -Isrc tests/city/{parts,guide}.cpp src/{walk,drive,boarding,seating,companion,crash,assets}.cpp -framework CoreFoundation -o $work/guide-cpp
$work/guide-swift "$pack" > $work/guide-swift.txt
(cd build && work/city/guide-cpp > work/city/guide-cpp.txt)
python3 - $work/guide-swift.txt $work/guide-cpp.txt <<'PY'
import re, sys
number = re.compile(r'-?\d+\.\d\d(?!\d)')
a, b = (open(p).read().splitlines() for p in sys.argv[1:])
assert len(a) == len(b), (len(a), len(b))
worst = 0
for p, q in zip(a, b):
    assert number.sub('#', p) == number.sub('#', q), (p, q)
    worst = max([worst] + [abs(float(x) - float(y)) for x, y in zip(number.findall(p), number.findall(q))])
print('guide:', len(a), 'lines the same, worst number', round(worst, 3))
sys.exit(worst > .8)
PY
