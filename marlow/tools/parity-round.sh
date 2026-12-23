#!/bin/bash
# The way round a door that stands open: the native code and ours, from the same places (World.round).
set -euo pipefail
cd "$(dirname "$0")/.."
work="$PWD/${WORK:-build/work/round}"; mkdir -p "$work"
{ printf 'import Foundation\nimport simd\n'; sed -n '/^enum PackFault/,/^}/p;/^struct RoomFile/,/^}/p' ../game3d/Engine/Room.swift; } > $work/file.swift
grep -v 'convenience init(room: Room)' ../game3d/Game/World.swift > $work/world.swift
swiftc -O -wmo -swift-version 5 -suppress-warnings $work/{file,world}.swift tests/city/round/main.swift -o $work/round-swift
clang++ -std=c++17 -O2 -ffp-contract=off -Wno-everything -Ithird_party/sokol -I"${GENERATED:-build/generated}" -Isrc tests/city/round.cpp src/{assets,walk}.cpp -framework CoreFoundation -o $work/round-cpp
$work/round-swift "$PWD/build/input/game3d/packs/marlow/rooms" > $work/swift.txt
(cd "${BUILD:-build}" && $work/round-cpp > $work/cpp.txt)
python3 - $work/swift.txt $work/cpp.txt <<'PY'
import sys
def read(p): return {tuple(l.split()[:5]): l.split(None, 5)[5].strip() for l in open(p)}
a, b = map(read, sys.argv[1:])
both = a.keys() & b.keys()
def way(s):
    if s == 'none': return None
    n, rest = s.split(' through ')
    v = rest.replace(',', '').split()
    return [float(x) for x in v]
def same(p, q): return p == q or bool(p and q and len(p) == len(q) and max(abs(x-y) for x, y in zip(p, q)) < .002)
# Out under the marquee both ask the street's own floor.
def out(k): return any(w and w[1] < -.5 and w[-1] < .5 for w in (way(a[k]), way(b[k])))
ins = [k for k in both if not out(k)]; outs = [k for k in both if out(k)]
bad = [k for k in ins if not same(way(a[k]), way(b[k]))]
print(f'{len(ins)} places with a way in or none, the same {len(ins)-len(bad)}; {len(outs)} with a way out to the street, the same {sum(same(way(a[k]), way(b[k])) for k in outs)}, found by both {sum(a[k] != "none" and b[k] != "none" for k in outs)}')
for k in sorted(bad)[:6]: print(k, a[k][:150], '|', b[k][:150])
off = [k for k in outs if not same(way(a[k]), way(b[k]))]
for k in sorted(off)[:6]: print(k, a[k][:150], '|', b[k][:150])
sys.exit(len(bad) > .02 * len(ins) or len(off) > .02 * len(outs) or not outs or a.keys() != b.keys() or not any(a[k] != 'none' for k in ins))
PY
