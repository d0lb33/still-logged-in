#!/bin/bash
# tools/sandbox.sh [open]   builds build/sandbox/People.app: every finished face, in the game's own renderer, on this Mac. "open" starts it.
# A face is finished when its folder has a face.json and a face.bin. Looked for in packs/people, build/visage, build/faces and build/faces/try; of two with the same name the newer one is taken.
# The app is made in a side folder and put in its place only if it starts, so the last good one can always be opened.
set -eo pipefail
cd "$(dirname "$0")/.."
o=build/sandbox; w=$o/work; mkdir -p $w; S=$w/src; rm -rf $S; mkdir -p $S; cp -R Engine $S/Engine; mkdir -p $S/people_export; cp people_export/*.h $S/people_export/
# changes to the face renderer that are not in Engine yet
v=build/visage; if [ -d $v/Engine ]; then cp $v/Engine/* $S/Engine/; cp $v/people_export/*.h $S/people_export/; fi
app=$w/People.app; rm -rf $app; mkdir -p $app/Contents/MacOS $app/Contents/Resources/{voice,people,cast}; R=$app/Contents/Resources
shaders() { local air=() f s; for f in "$1"/*.metal Sandbox/*.metal; do s=$(basename "$f" .metal); if xcrun metal -std=metal3.1 -c "$f" -o "$w/$s.air" 2>"$w/$s.log"; then air+=("$w/$s.air"); else echo "left out: $f"; fi; done; xcrun metallib "${air[@]}" -o $R/sandbox.metallib; }
build() { swiftc -O -wmo -suppress-warnings -swift-version 5 -parse-as-library "$@" Slice/Lips.swift Sandbox/*.swift -module-name People -o $app/Contents/MacOS/People; }
# others are at work in Engine: if all of it does not fit together, try without the hands, and then with the last that did
if build $S/Engine/*.swift >$w/swift.log 2>&1 || build $(ls $S/Engine/*.swift | grep -v "Hands") >$w/swift1.log 2>&1; then shaders $S/Engine; new=1
elif [ -d $o/engine ] && { build $o/engine/*.swift || build $(ls $o/engine/*.swift | grep -v "Hands"); } >$w/swift2.log 2>&1; then echo "with the engine as it last worked"; shaders $o/engine
else grep error: $w/swift.log | sort -u | head -20; exit 1; fi
for f in packs/people/*/face.json build/visage/*/face.json build/faces/*/face.json build/faces/try/*/face.json; do
    d=$(dirname "$f"); n=$(basename "$d"); [ -f "$d/face.bin" ] || continue
    if [ ! -f "$R/people/$n/face.json" ] || [ "$f" -nt "$R/people/$n/face.json" ]; then rm -rf "$R/people/$n"; cp -cpR "$d" "$R/people/$n"; echo "face: $n from $d"; fi
done
cp people/cast/*.json $R/cast/; cp packs/city/film.lut $R/; cp Slice/lips.json Slice/voices.json $R/; cp audio/voice/*.m4a $R/voice/; if [ -d SandboxPhone/touch ]; then cp -R SandboxPhone/touch $R/touch; fi; pwd > $R/project
cat > $app/Contents/Info.plist <<P
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>CFBundleExecutable</key><string>People</string><key>CFBundleIdentifier</key><string>game.stillloggedin.sandbox</string><key>CFBundleName</key><string>People</string><key>CFBundlePackageType</key><string>APPL</string><key>CFBundleShortVersionString</key><string>2.0</string><key>LSMinimumSystemVersion</key><string>14.0</string><key>NSHighResolutionCapable</key><true/><key>NSLocalNetworkUsageDescription</key><string>To ask your voice studio for new lines.</string></dict></plist>
P
codesign -s - --force $app 2>/dev/null
# every face has to give a picture
for d in $R/people/*/; do n=$(basename "$d"); rm -f $w/try-$n.png; $app/Contents/MacOS/People -shot "$PWD/$w/try-$n.png" -who $n -size 400x400 >$w/try.log 2>&1 || true
    [ -f $w/try-$n.png ] || { echo "$n does not start; the last app is kept"; tail -3 $w/try.log; exit 1; }; done
[ -n "$new" ] && { rm -rf $o/engine $o/people_export; cp -R $S/Engine $o/engine; cp -R $S/people_export $o/people_export; }
rm -rf $o/People.app; mv $app $o/People.app; rm -rf $o/Sam.app; ln -s People.app $o/Sam.app; echo "built $o/People.app"          # Sam.app is what it was called when there was one head
if [ "$1" = open ]; then open $o/People.app; fi
