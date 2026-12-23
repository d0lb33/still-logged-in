#!/bin/zsh
# Builds and drives the test car. Numbers on the screen, paths in build/bench/car, pictures beside them.   Bench/car.sh [part of a test's name]
set -e
cd "${0:A:h}/.."
mkdir -p build/bench/car
swiftc -O -wmo -swift-version 5 -parse-as-library -o build/bench/car/drive City/Ground.swift City/Car.swift City/Crush.swift City/Smash.swift City/Rig.swift Bench/car.swift
build/bench/car/drive "$@"
