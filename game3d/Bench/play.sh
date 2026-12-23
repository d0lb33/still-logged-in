#!/bin/zsh
# The whole game without a phone or a picture: traffic, crashes, doors, being put back.   Bench/play.sh [minutes a run, 40]
export SWIFT_DETERMINISTIC_HASHING=1          # the same run every time
cd "${0:a:h}/.."
out=build/town; mkdir -p $out/air; rm -f $out/play-*.txt(N)
for f in Engine/*.metal; do xcrun metal -std=metal3.1 -c $f -o $out/air/${f:t:r}.air 2>/dev/null || { echo "BAD $f does not compile"; exit 1 }; done
xcrun metallib $out/air/*.air -o $out/mac.metallib
# from a copy: others may be at work on the same files
src=$out/src; rm -rf $src; mkdir -p $src; cp Engine/*.swift city/{Ground,CityGround,Car,Crush,Smash,Posts,Shards,Wreck,Pileup,Din,Rig,Route,Traffic,Loose,CarVoice,Radio,Entrance,Companion,Boarding,Seating,Roam}.swift Bench/play.swift $src/
swiftc -O -wmo -suppress-warnings -swift-version 5 -parse-as-library $src/*.swift -module-name play -o $out/play || exit 1
for m in trips rest doors feet; do for s in 1 2 3; do echo "$m $s ${1:-40}"; done; done | xargs -P 12 -L 1 sh -c "$out/play \$0 \$1 \$2 > $out/play-\$0-\$1.txt 2>&1 || echo 'FAULT	broke' >> $out/play-\$0-\$1.txt"
grep -h hours $out/play-*.txt
cat $out/play-*.txt | grep "^FAULT" | awk -F'\t' '{n[$2]++} END{
  # what may happen in nine runs of an hour (rare, and looked at on 23 December 2026); everything else never
  m["skips"]=3; m["in wall"]=2; m["through"]=2; m["put onto"]=2; m["rolls"]=1; m["in own car"]=1; m["jam"]=30      # a jam is told every 5 s: one that lasts 4 minutes, with the player standing in it
  for(k in n){ b=n[k]>m[k]; bad+=b; printf "%s%-12s %d (at most %d)\n", b?"BAD ":"    ", k, n[k], m[k] } if(bad) exit 1; print "all good" }' 
