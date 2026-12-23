#!/bin/zsh
# Crashes without pictures: numbers only.   Bench/crash.sh
set -e
cd "${0:A:h}/.."
mkdir -p build/bench
swiftc -O -wmo -swift-version 5 -parse-as-library -o build/bench/crash City/Ground.swift City/Car.swift City/Crush.swift City/Smash.swift Bench/crash.swift
build/bench/crash "$@"
