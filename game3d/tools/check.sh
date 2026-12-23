#!/bin/bash
# Type-checks the whole app for the iPhone, without building it.
cd "$(dirname "$0")/.."
xcrun -sdk iphoneos swiftc -typecheck -suppress-warnings -swift-version 5 -target arm64-apple-ios17.0 App/*.swift Engine/*.swift Game/*.swift Story/*.swift Phone/*.swift City/*.swift Slice/*.swift listen/Recording.swift listen/Ear.swift 2>&1 | grep -E "error:" | sort -u | head -${1:-30}
# Things that go through walls, hang in the air or stand off their wall: what tools/stands.sh found when the rooms and blocks were last modelled. Quiet when all is well.
/usr/bin/python3 - <<'EE'
import glob, json, os
for f in sorted(glob.glob("build/stands/*.json")):
    j = json.load(open(f)); s = f"build/{j['room']}/scene.blend"
    if os.path.exists(s) and os.path.getmtime(s) > j["scene"] + 2: print(f"stands: {j['room']} was modelled again and not looked over: tools/stands.sh {j['room']}")
    for q in j["news"][:12]: print(f"stands: {j['room']}: {q['name']} {q['kind']} at {q['at']}" + (f" by {q['by']} m" if q["by"] else "") + (f", {q['more']}" if q["more"] else ""))
EE
