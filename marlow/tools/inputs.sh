#!/bin/bash
# Freezes what the cook reads in build/input/game3d, so work going on in the native game's own folder never leaks
# into ours: everything in git comes from this checkout, the baked packs from where they were baked.
#   tools/inputs.sh [GAME3D]     default ../../Still Logged In/game3d. Run it after each merge of main.
#   tools/inputs.sh --need       only when there is no copy yet
# That folder may hold bakes that are not in main yet. Then the packs inside the newest released app beside it are
# taken (RELEASE=path.ipa names another one, RELEASE=none takes the folder as it is).
# Copies are clones on APFS and take no room until one side changes.
set -euo pipefail
cd "$(dirname "$0")/.."
out=build/input/game3d
if [[ "${1:-}" == --need ]]; then [[ -d "$out/packs" ]] && exit 0; shift; fi
baked="${1:-../../Still Logged In/game3d}"
[[ -d "$baked/packs/city/tiles" && -d "$baked/packs/people" ]] || { echo "No baked packs in $baked. Pass a game3d directory that has them." >&2; exit 1; }
new=build/input/new; rm -rf "$new"; mkdir -p "$new"
clone() { cp -cRp "$1" "$2" 2>/dev/null || cp -Rp "$1" "$2"; }
for part in packs people_export; do [[ -e "$baked/$part" ]] && clone "$baked/$part" "$new/$part"; done
release="${RELEASE:-$(ls -t "$baked"/../releases/StillLoggedIn-City-unsigned-build*.ipa 2>/dev/null | head -1)}"
# Is the folder what this checkout is about? The one baked file git knows tells: then nothing is taken from the release.
[[ -n "${RELEASE:-}" ]] || ! cmp -s "$baked/packs/city/uproot.json" ../game3d/packs/city/uproot.json || release=none
if [[ -n "$release" && "$release" != none ]]; then
    python3 - "$release" "$new/packs" <<'PY'
import sys, zipfile, zlib
from pathlib import Path
packs, changed = Path(sys.argv[2]), 0
with zipfile.ZipFile(sys.argv[1]) as app:
    for item in app.infolist():
        inner = item.filename.partition('.app/packs/')[2]
        if not inner or item.is_dir():
            continue
        path = packs / inner
        if path.is_file() and path.stat().st_size == item.file_size and zlib.crc32(path.read_bytes()) == item.CRC:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.unlink(missing_ok=True)        # a clone: never written through
        path.write_bytes(app.read(item))
        changed += 1
print(changed, 'files as released in', Path(sys.argv[1]).name)
PY
fi
# What git knows wins over what lies in that folder.
(cd ../game3d && git ls-files -z | grep -zvE '^(releases|build)/' | rsync -a --files-from=- --from0 ./ "$OLDPWD/$new/")
rm -rf "$out"; mv "$new" "$out"
{ git -C .. log -1 --format='%h %s' -- game3d; echo "baked: $(cd "$baked" && pwd)"; echo "release: ${release:-none}"; } | tee build/input/FROM
