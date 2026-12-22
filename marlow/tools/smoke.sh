#!/bin/bash
# Launch the actual Mac app and exercise the platform-neutral input boundary.
set -euo pipefail
cd "$(dirname "$0")/.."
build/free-mac/Build/Products/Release/Marlow.app/Contents/MacOS/Marlow --smoke | tee build/smoke.log
grep -Eq '165 frames, [1-9][0-9]*\.[0-9]+ m east' build/smoke.log
grep -q 'Bridge: driving 1, camera 0, station 1, map 0' build/smoke.log
