#!/bin/zsh
set -e
cd "${0:A:h}/.."
mkdir -p build/bench
swiftc -O -wmo -swift-version 5 -parse-as-library -o build/bench/kinds City/Ground.swift City/Car.swift City/Crush.swift City/Smash.swift Bench/kinds.swift
build/bench/kinds packs/city/frames.json
