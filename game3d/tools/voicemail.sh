#!/bin/bash
# tools/voicemail.sh mac|ios   builds the sound-only test (step 1 of SLICE.md)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/listen/audio
for n in car_roof_rain loop_rain_door bed_street bed_lobby bed_stairs switch_light_1 car_door_open car_door_close lock_key door_front_stuck_1 door_front_open_1 door_front_close door_office_open_1 torch_off phone_up_1 phone_buzz step_{terrazzo,boards,metal}_{1,2,3,4,5,6}; do cp audio/$n.* build/listen/audio/; done
if [ "$1" = mac ]; then dest='platform=macOS,variant=Mac Catalyst'; sign=(CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual)
else dest='generic/platform=iOS'; sign=(CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY=); fi
xcodegen generate --quiet
xcodebuild -project StillLoggedIn.xcodeproj -scheme Voicemail -configuration Release -destination "$dest" -derivedDataPath "build/derived-voicemail-$1" COMPILER_INDEX_STORE_ENABLE=NO "${sign[@]}" build > "build/xcode-voicemail-$1.log" 2>&1 || { grep -E "error" "build/xcode-voicemail-$1.log" | sort -u | head -30; exit 1; }
echo "built voicemail $1"
