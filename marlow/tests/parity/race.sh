#!/bin/bash
# race.sh a,b,c [rounds]: GPU time of both engines in turn, the middle of all rounds' medians.
# Run swift.sh and cpp.sh first. Set SWIFT_PACKS to game3d/packs. NOSWIFT=1: C++ only.
cd "$(dirname "$0")/../../build"; w=work/picture; P="${SWIFT_PACKS:-/Volumes/Developer/Investigate/Still Logged In/game3d/packs}"
mkdir -p $w/dbg/so $w/dbg/co
for i in $(seq ${2:-3}); do
 [ -n "$NOSWIFT" ] || (cd $w; ./parity-swift "$P/marlow" "$P/city" mac.metallib ../../../tests/parity/views.txt dbg/so time=100 only=$1 2>/dev/null | sed 's/^/S /')
 $w/parity ../tests/parity/views.txt $w/swift/state.txt $w/dbg/co time=100 only=$1 2>/dev/null | grep quick | sed 's/^/C /'
done | python3 -c '
import sys,statistics as t
d={}
for l in sys.stdin:
    p=l.split(); d.setdefault(p[1],{}).setdefault(p[0],[]).append(float(p[7].strip(",")))
for n,v in d.items():
    c=t.median(v["C"]); s=t.median(v["S"]) if "S" in v else 0
    print(f"{n:14} S {s:.2f} C {c:.2f}  {c/s if s else 0:.2f}   ", v)'
