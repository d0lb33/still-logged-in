#!/bin/bash
# Cross-compile the Windows player with Zig's bundled MinGW toolchain.
set -euo pipefail
cd "$(dirname "$0")/.."
zig="${ZIG:-build/zig-tools/ziglang/zig}"
if ! command -v "$zig" >/dev/null; then
    echo 'Set ZIG to a Zig executable or follow platforms/PORTS.md.' >&2
    exit 1
fi

export ZIG_GLOBAL_CACHE_DIR="$PWD/build/zig-cache"
export ZIG_LOCAL_CACHE_DIR="$PWD/build/zig-local"
export TMPDIR="$PWD/build/zig-temp"
mkdir -p "$TMPDIR" build/zig-obj build/windows

target=(-target x86_64-windows-gnu -O2)
flags=(-DNDEBUG -DSOKOL_D3D11 -Ithird_party/sokol -Ibuild/generated)
objects=(build/zig-obj/sokol.o)
"$zig" cc "${target[@]}" "${flags[@]}" -std=c11 -c src/sokol.c -o "${objects[0]}"
# The same list as every CMake build: CMakeLists.txt is the only place to add a file.
names="$(sed -n '/^target_sources(marlow /,/)/p' CMakeLists.txt | grep -o 'src/[a-z_]*\.cpp' | sed 's|src/||; s|\.cpp||')"
[[ -n "$names" ]] || { echo 'No sources found in CMakeLists.txt' >&2; exit 1; }
for name in $names; do
    obj="build/zig-obj/$name.o"
    "$zig" c++ "${target[@]}" "${flags[@]}" -std=c++17 -c "src/$name.cpp" -o "$obj"
    objects+=("$obj")
done
"$zig" c++ "${target[@]}" -s -Wl,--subsystem,windows "${objects[@]}" \
    -ld3d11 -ldxgi -lkernel32 -luser32 -lshell32 -lgdi32 -lole32 -o build/windows/marlow.exe
echo 'Built build/windows/marlow.exe'
