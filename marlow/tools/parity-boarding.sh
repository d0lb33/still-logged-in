#!/bin/bash
# Getting in and out of the car, the eye on the way, and Sam on his own feet: the
# native code and ours with the same walls and the same dice, number by number.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-build/work/boarding}; mkdir -p "$work"
G=../game3d/city
{ echo 'final class Jules { static let friend = 8999, figure = 9000; var friendly = true; func call() {}; var poses: [Int: Pose] = [:]; typealias V3 = SIMD3<Float>'
  sed -n '/^    struct Pose {/,/^    }/p' ../game3d/Engine/Jules.swift; echo '}'; } > $work/jules.swift
{ echo 'import simd'; cat $work/jules.swift; } > $work/j.swift && mv $work/j.swift $work/jules.swift
swiftc -O -wmo -swift-version 5 -suppress-warnings $G/{Boarding,Seating,Companion}.swift $work/jules.swift tests/city/boarding/main.swift -o $work/boarding-swift
clang++ -std=c++17 -O2 -Wall -Wextra -ffp-contract=off -Isrc tests/city/boarding.cpp src/{boarding,seating,companion}.cpp -o $work/boarding-cpp
$work/boarding-swift > $work/swift.txt & $work/boarding-swift 0.00001 > $work/aside.txt & $work/boarding-cpp > $work/cpp.txt; wait
python3 - $work/swift.txt $work/cpp.txt $work/aside.txt <<'PY'
import re, sys
number = re.compile(r'-?\d+\.\d{4}')
def read(p):
    hands, sam = [], {}
    run = -1
    for l in open(p).read().splitlines():
        w = l.split()
        if w[0] == 'near': run = int(w[1])
        (sam.setdefault(run, []) if w[0] in ('sam', 'sound') else hands).append(l)
    return hands, sam
def far(a, b):
    worst = 0
    for p, q in zip(a, b):
        if number.sub('#', p) != number.sub('#', q): return 99
        worst = max([worst] + [abs(float(x) - float(y)) for x, y in zip(number.findall(p), number.findall(q))])
    return worst if len(a) == len(b) else 99
def ends(rows):         # what he did, in order, and what was heard of the door
    o = []
    for r in rows:
        w = r.split()
        k = w[3] if w[0] == 'sam' else w[1]
        if k != 'step' and (not o or o[-1] != k): o.append(k)
    return o
a, b, c = map(read, sys.argv[1:])
hands = far(a[0], b[0])
kept = [r for r in a[1] if far(a[1][r], b[1][r]) < .02]
self = [r for r in a[1] if far(a[1][r], c[1][r]) < .02]
other = [r for r in a[1] if ends(a[1][r]) != ends(b[1][r])]
odd = [r for r in a[1] if ends(a[1][r]) != ends(c[1][r])]
print('in and out,', len(a[0]), 'lines, worst', round(hands, 4))
print('Sam on his feet: the same to 2 cm all the way in', len(kept), 'of', len(a[1]), 'walks; the native game against itself, 0.01 mm aside:', len(self))
print('walks that went another way:', other, '; against itself:', odd)
sys.exit(hands > .002 or len(kept) < len(self) - 5 or len(other) > len(odd) + 2)
PY
