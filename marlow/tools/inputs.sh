#!/bin/bash
# Freezes what the cook reads in build/input/game3d: the native game as this checkout has it in git, the finished art
# included (in git since build 13). Work going on in the native game's own folder never leaks into ours.
#   tools/inputs.sh              run it after each merge of main
#   tools/inputs.sh --need       only when there is no copy yet
# Copies are clones on APFS and take no room until one side changes.
set -euo pipefail
cd "$(dirname "$0")/.."
out=build/input/game3d
[[ "${1:-}" != --need || ! -d "$out/packs" ]] || exit 0
for need in packs/city/tiles packs/marlow packs/people; do
    [[ -d ../game3d/$need ]] || { echo "No game3d/$need in this checkout: is it a sparse one, or older than build 13?" >&2; exit 1; }
done
new=build/input/new; rm -rf "$new"; mkdir -p "$new"
python3 - "$new" <<'PY'
import shutil, subprocess, sys
from pathlib import Path
native, new, made = Path('../game3d'), Path(sys.argv[1]), set()
clone = None
if sys.platform == 'darwin':
    import ctypes
    clone = ctypes.CDLL(None).clonefile
for name in subprocess.check_output(['git', 'ls-files', '-z'], cwd=native).decode().split('\0'):
    if not name or name.startswith(('releases/', 'build/')):
        continue
    a, b = native / name, new / name
    if b.parent not in made:
        b.parent.mkdir(parents=True, exist_ok=True); made.add(b.parent)
    if not clone or clone(str(a).encode(), str(b).encode(), 0):
        shutil.copy2(a, b)
PY
rm -rf "$out"; mv "$new" "$out"
git -C .. log -1 --format='%h %s' -- game3d | tee build/input/FROM
