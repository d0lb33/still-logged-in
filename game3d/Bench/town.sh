#!/bin/zsh
# The car in the whole city without a phone: every lane, anything at random, backwards, stood everywhere, crashed and driven away.
#   Bench/town.sh [minutes a run, 180]      says BAD and fails if there is more of anything than there was on 23 December 2026
cd "${0:a:h}/.."
out=build/town; mkdir -p $out; rm -f $out/*.txt(N)
swiftc -O -wmo -swift-version 5 -parse-as-library -o $out/town city/Ground.swift city/CityGround.swift city/Route.swift city/Car.swift city/Crush.swift city/Smash.swift city/Rig.swift city/Traffic.swift Bench/town.swift || exit 1
for m in roads wild back spots crash hill; do for s in 1 2 3 4 5; do f=60; [ $s = 4 ] && f=30; [ $s = 5 ] && f=0; echo "$m $s ${1:-180} $f"; done; done | xargs -P 14 -L 1 sh -c "$out/town \$0 \$1 \$2 \$3 > $out/\$0-\$1.txt 2>&1 || echo 'FAULT	broke' >> $out/\$0-\$1.txt"
grep -h hours $out/*.txt | awk '{h+=$4;k+=$6} END{print h" hours, "k" km"}'; grep -h "away from" $out/*.txt
cat $out/*.txt | grep "^FAULT" | awk -F'\t' '{n[$2]++} END{
  # what may happen in 75 hours (rare, or a judgement of the test); everything else never
  m["trapped"]=60; m["hops"]=200; m["held"]=50; m["sunk"]=300; m["spin"]=35; m["shove"]=15; m["creeps"]=20; m["stuck"]=12; m["launch"]=3; m["inwall"]=3; m["eye jump"]=750; m["eye wall"]=180; m["eye in car"]=3; m["eye near"]=0; m["eye above"]=0; m["flies"]=1
  for(k in n){ b=n[k]>m[k]; bad+=b; printf "%s%-12s %d (at most %d)\n", b?"BAD ":"    ", k, n[k], m[k] } if(bad) exit 1; print "all good" }'
