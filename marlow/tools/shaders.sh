#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
tool="${SHDC:-build/tools/sokol-shdc}"
if [[ ! -x "$tool" ]]; then
    [[ "$(uname -sm)" == "Darwin arm64" ]] || { echo 'Set SHDC to the path of sokol-shdc' >&2; exit 1; }
    mkdir -p build/tools
    curl -fLsS --retry 2 https://raw.githubusercontent.com/floooh/sokol-tools-bin/4f5b2796806875dcf0a5a5dfa9f9dab462726a5e/bin/osx_arm64/sokol-shdc -o "$tool.tmp"
    echo "54b98765886f4abd3bb86ffcf8c75c5073073a7fb009e7f693fb2f4d9ce3baa6  $tool.tmp" | shasum -a 256 -c -
    chmod +x "$tool.tmp"
    mv "$tool.tmp" "$tool"
fi
mkdir -p build/generated
"$tool" -i shaders/street.glsl -o build/generated/street.glsl.h --ifdef --no-log-cmdline -l metal_macos:metal_ios:metal_sim:hlsl5:glsl300es:glsl410
for pass in vehicles hud pond glass rooms characters story_ui; do
    "$tool" -i "shaders/$pass.glsl" -o "build/generated/$pass.glsl.h" --ifdef --no-log-cmdline -l metal_macos:metal_ios:metal_sim:hlsl5:glsl300es:glsl410
done
