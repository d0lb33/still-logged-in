# Frozen on 2026-12-23

The C++ engine rests until the Swift game is final. It then takes over everything pushed to main since, in one go.

**It matches Swift Build 13** (main at `8d9fcef`). Build 14 and later are not in it. In scope are "Voicemail" and the free
city; the eight-chapter case is not.

## Starting again

1. Merge main, then `tools/inputs.sh` (dates what changed, so that the cook sees it) and `tools/prepare.sh`.
   From nothing this takes a few minutes. Code and `build/content` must come from the same state: old files are refused,
   and the screen stays black.
2. `git diff 8d9fcef..origin/main -- game3d/App game3d/Engine game3d/Slice game3d/city` is the list of what to port.
   `node tools/lockstep/lockstep.mjs` (from `marlow/`) says the same part by part, and which new files belong to none yet.
   After porting one: `node tools/lockstep/lockstep.mjs agree seats`. `make` then builds every platform that is behind.
3. Compare: `tests/parity/swift.sh`, `cpp.sh`, `pairs.py` for the street (`views.txt`), `VIEWS=hill.txt` for the hill,
   `tests/parity/rooms.py` for the rooms. Then every script in `tools/` named `test*` and `parity-*`.
   `test_sound.sh`, `parity-city.sh` and the evening test go by the clock: repeat them alone if they fail on a busy Mac.
4. `tools/apple.sh both`, `tools/web.sh`, `tools/win-cross.sh`, `tools/android-test.sh`, then `tools/package.sh --all`.
   `node tools/lockstep/lockstep.mjs make` runs the first four, and the tests that belong to each, where something changed.

## Known differences from Swift

- The phone in the hand: cracks a little too bright, the case too dark in the street.
- Clothes of the people in the street: 1024 dots, Swift 2048.
- The lit lobby (3.0 of 255 on average): Swift keeps a direction for each layer of light, C++ one for all.
- Teal gloss paint upstairs: its reflections are stored in 8 bits.
- Materials on iPhone are cut to 1024 dots: 90% of Swift's fine detail on the hill. Whole ones cost 75-130 MB of memory and
  175 MB of app (`cut()` in `tools/originals.py`).
- MetalFX is Apple's. Windows, Android and browsers only stretch the picture: about half of Swift's fine detail when the
  picture is drawn smaller than the screen.
- The bounce at the edges of the map is left out.
- Not compared closely: laptop, signs, wrecks, picture sizes of loose things.
- The brick and pavement right beside the Marlow are smoother: those plates are cooked at 1024 dots, Swift has 4096
  (`tools/cook_textures.swift`, `tools/stage_mobile.py`).
- From the seat on the move: the mirror is about 15% darker and the streaks of rain are longer.
- Driving through the city at twice the usual speed, two blocks once came 0.2 and 0.5 s late. A second run was clean, and
  the cause is not known.

## Never tried

No real iPhone except by the user, no Android phone, no Windows PC. In mobile Safari an early version closed itself while
loading; it needs much less memory since, but nobody has confirmed that it stays open now.
