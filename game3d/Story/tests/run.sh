#!/bin/bash
# Builds the rules with the tests and runs them on this Mac. No simulator needed.
set -e
cd "$(dirname "$0")/.."
out="$(mktemp -d)"
trap 'rm -rf "$out"' EXIT
swiftc -swift-version 5 -enable-bare-slash-regex -target "$(uname -m)-apple-macosx14.0" -o "$out/tests" Story.swift StoryPack.swift Casebook.swift CaseStore.swift tests/main.swift
"$out/tests" "${1:-../packs/marlow}"
