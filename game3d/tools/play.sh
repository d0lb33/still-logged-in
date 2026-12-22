#!/bin/bash
# tools/play.sh                 plays the whole story twice, once for each ending
# tools/play.sh "walk lobby 2"  goes round one room, touching everything, with two deductions already made
set -eo pipefail
cd "$(dirname "$0")/.."
for s in Room Street City; do xcrun metal -std=metal3.1 -c Engine/$s.metal -o build/$s.air; done
xcrun metallib build/Room.air build/Street.air build/City.air -o build/mac.metallib
swiftc -O -suppress-warnings -swift-version 5 Engine/*.swift Game/*.swift Story/*.swift Player/main.swift -o build/player
exec build/player "$(pwd -P)" "$@"
