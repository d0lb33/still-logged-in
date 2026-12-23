#!/bin/zsh
# Is driving without a crash the same to the last bit?   Bench/same.sh
set -e
cd "${0:A:h}/.."
mkdir -p build/bench
swiftc -O -wmo -swift-version 5 -parse-as-library -o build/bench/was City/Ground.swift Bench/CarWas.swift Bench/same.swift
swiftc -O -wmo -swift-version 5 -parse-as-library -D NOW -o build/bench/now City/Ground.swift City/Car.swift City/Crush.swift City/Smash.swift Bench/same.swift
build/bench/was; build/bench/now
