#!/bin/bash
# tools/sandbox.sh   builds build/sandbox/Sam.app: his head in the game's own renderer, on this Mac. "open" as an argument starts it.
set -eo pipefail
cd "$(dirname "$0")/.."
o=build/sandbox; w=$o/work; mkdir -p $w; air=()
for f in Engine/*.metal Sandbox/*.metal; do
    s=$(basename "$f" .metal)
    if xcrun metal -std=metal3.1 -c "$f" -o "$w/$s.air" 2>"$w/$s.log"; then air+=("$w/$s.air"); else echo "left out: $f"; fi
done
app=$w/Sam.app; rm -rf $app; mkdir -p $app/Contents/MacOS $app/Contents/Resources/voice; R=$app/Contents/Resources
xcrun metallib "${air[@]}" -o $R/sandbox.metallib
build() { swiftc -O -wmo -suppress-warnings -swift-version 5 -parse-as-library "$@" Slice/Lips.swift Sandbox/*.swift -module-name Sam -o $app/Contents/MacOS/Sam; }
# others are at work in Engine: leave out what he does not need, and if it still does not fit, use the last that did
if build $(ls Engine/*.swift | grep -v "Hands") >$w/swift.log 2>&1; then rm -rf $o/engine; cp -R Engine $o/engine; mkdir -p $o/people_export; cp people_export/*.h $o/people_export/
elif [ -d $o/engine ] && build $(ls $o/engine/*.swift | grep -v "Hands") >$w/swift2.log 2>&1; then echo "with the engine as it last worked"; air=(); for f in $o/engine/*.metal Sandbox/*.metal; do s=$(basename "$f" .metal); xcrun metal -std=metal3.1 -c "$f" -o "$w/$s.air" 2>/dev/null && air+=("$w/$s.air"); done; xcrun metallib "${air[@]}" -o $R/sandbox.metallib
else grep error: $w/swift.log | sort -u | head -20; exit 1; fi
f=packs/people/sam; [ -f $f/face.json ] || f=build/faces/sam
cp -R $f $R/sam; cp packs/city/film.lut $R/; cp Slice/lips.json Slice/voices.json $R/; cp audio/voice/s.*.m4a $R/voice/; pwd > $R/project
cat > $app/Contents/Info.plist <<P
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>CFBundleExecutable</key><string>Sam</string><key>CFBundleIdentifier</key><string>game.stillloggedin.sandbox</string><key>CFBundleName</key><string>Sam</string><key>CFBundlePackageType</key><string>APPL</string><key>CFBundleShortVersionString</key><string>1.0</string><key>LSMinimumSystemVersion</key><string>14.0</string><key>NSHighResolutionCapable</key><true/><key>NSLocalNetworkUsageDescription</key><string>To ask your voice studio for new lines.</string></dict></plist>
P
codesign -s - --force $app 2>/dev/null
rm -f $w/try.png; $app/Contents/MacOS/Sam -shot "$PWD/$w/try.png" -size 400x400 >$w/try.log 2>&1 || true
[ -f $w/try.png ] || { echo "it builds but does not start; the last one is kept"; tail -3 $w/try.log; exit 1; }
rm -rf $o/Sam.app; mv $app $o/Sam.app; echo "built $o/Sam.app"
if [ "$1" = open ]; then open $o/Sam.app; fi
