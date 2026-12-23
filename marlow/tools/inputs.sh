#!/bin/bash
# Freezes what the cook reads in build/input/game3d, so work going on in the native game's own folder never leaks
# into ours: everything in git comes from this checkout, the baked packs from where they were baked.
#   tools/inputs.sh [GAME3D]     default ../../Still Logged In/game3d. Run it after each merge of main.
#   tools/inputs.sh --need       only when there is no copy yet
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
# What git knows wins over what lies in that folder.
(cd ../game3d && git ls-files -z | grep -zvE '^(releases|build)/' | rsync -a --files-from=- --from0 ./ "$OLDPWD/$new/")
rm -rf "$out"; mv "$new" "$out"
{ git -C .. log -1 --format='%h %s' -- game3d; echo "baked: $(cd "$baked" && pwd)"; } | tee build/input/FROM
