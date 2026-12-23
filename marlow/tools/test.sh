#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
clang++ -std=c++17 -O2 -Wall -Wextra -Isrc tests/walk_test.cpp src/walk.cpp -o build/walk_test
build/walk_test data/nav.bin
clang++ -std=c++17 -O2 -Wall -Wextra -Isrc tests/glass_test.cpp -o build/glass_test
build/glass_test
clang++ -std=c++17 -O2 -Wall -Wextra -Isrc tests/drive_test.cpp src/{walk,drive,boarding,seating,companion,crash,assets}.cpp -framework CoreFoundation -o build/drive_test
(cd build && ./drive_test)
clang++ -std=c++17 -O2 -Wall -Wextra -Ithird_party/sokol -Isrc tests/touch_test.cpp src/{walk,drive,boarding,seating,companion,crash,assets}.cpp -framework CoreFoundation -o build/touch_test
build/touch_test
clang++ -std=c++17 -O2 -Wall -Wextra -Ithird_party/sokol -Isrc tests/roads_test.cpp src/{roads,walk,drive,boarding,seating,companion,crash,assets}.cpp -framework CoreFoundation -o build/roads_test
clang++ -std=c++17 -O2 -Wall -Wextra -Ithird_party/sokol -Isrc tests/city/pileups.cpp src/{roads,walk,drive,boarding,seating,companion,crash,assets}.cpp -framework CoreFoundation -o build/pileups
# Its saved evening goes beside it, never over the player's own.
mkdir -p build/roads_save
(cd build && MARLOW_SAVE_DIR=roads_save ./roads_test && MARLOW_SAVE_DIR=roads_save ./pileups 40)
# The way through the theatre and back at a walker's pace, and photographs of its rooms: build/room-*.png.
clang++ -std=c++17 -O1 -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG ${GENERATED:+-I$GENERATED} -Ithird_party/sokol -Ibuild/generated -Isrc tests/rooms.mm src/{rooms,walk,assets}.cpp -framework Metal -framework AppKit -o build/room-test
(cd build && ./room-test)
clang++ -std=c++17 -O1 -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG ${GENERATED:+-I$GENERATED} -Ithird_party/sokol -Ibuild/generated -Isrc tests/capture.mm src/{walk,assets,renderer,felled,dark,rooms,characters,roads,vehicles,bent,drive,boarding,seating,companion,crash,blocks,atmosphere,pond,glass,rays,hud}.cpp src/enlarge.mm -framework AppKit -framework Metal -framework MetalFX -framework QuartzCore -o build/capture
(cd build && ./capture "$@")
