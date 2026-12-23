#!/bin/zsh
# Do cars that are hit stay cars? Numbers only.   Bench/hits.sh [all]
set -e
cd "${0:A:h}/.."
mkdir -p build/bench
swiftc -O -wmo -swift-version 5 -parse-as-library -o build/bench/hits City/Ground.swift City/Car.swift City/Crush.swift City/Smash.swift Bench/hits.swift
build/bench/hits packs/city/frames.json "$@"
