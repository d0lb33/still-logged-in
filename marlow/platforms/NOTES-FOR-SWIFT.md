# What the C++ engine learned that the Swift game may use

Written 2026-12-23 against Build 13 of `game3d/` (`dba02c8`). The C++ engine was put on a memory diet for iPhone
Safari and then for its own iPhone and Android apps. Most of that brings C++ closer to what the Swift game already
does. This says what is worth doing in Swift, what is not, and how to prove that nothing looks or sounds worse.

## Worth doing

### 1. The same picture is loaded twice (about 66 MB)

29 `.ktx` files are byte for byte the same in `packs/marlow/materials` and `packs/city/materials` (65.96 MB together:
walnut_veneer, terrazzo_tiles, rusty_metal_04, painted_plaster_wall, own_alley_setts, marble_01, factory_brick,
concrete_wall_004 and 007, ...). `Renderer` and `City` each make their own `Shelf` (`Renderer.swift:89` and `:105`),
and `Shelf.texture` remembers pictures by their path inside its own folder (`Room.swift:36`). So whenever the Marlow's
rooms and the city are both in memory, which the walk through the doors without a load needs, these are there twice.

- Let all shelves share one table, and look pictures up by content instead of path: a hash of each file, written by the
  bake into one small JSON file, is cheapest. The table already holds its textures weakly; keep that.
- Then ship one copy of each in the app, which makes the download smaller as well.
- No picture changes. Check: `MTLDevice.currentAllocatedSize` in the lobby with the street loaded, before and after.
- Not measured: how much of the 66 MB is loaded at one moment. It is at most that.

### 2. Things a player can meet

Seen while both engines were compared line by line and picture by picture. All of them are in the Swift game too.

- **Answers in the car** can lie under the phone and door buttons on narrow upright phones (`Slice/SliceViews.swift`).
  C++ keeps them clear of both: `answers()` and `raised()` in `marlow/src/story_ui.cpp`.
- **The caption about the ringing phone** overlaps "Window" on the same phones once a line pushes it up.
- **Jules's jeans** come through the skirt of the coat after about five seconds of standing with hands in pockets
  (seen at the lookout). It is in the model or the pose, so C++ has it as well.

### 3. A habit worth copying: compare light term by term

Six faults in C++ had passed every test and many looks at pictures. They were found by drawing one part of the light at a
time (baked light alone, reflection alone, relief alone). If something in Swift looks "a little off", output
`lit.e`, `image * env` or `n` alone from `roomFragment` and look at that.

## Already as good or better in Swift: leave it

| C++ did | Swift today |
|---|---|
| Pictures as ASTC instead of four bytes a dot | All of the 1,000 or so `.ktx` in the app are ASTC 4x4, 5x5 or 6x6 already. Nothing to gain, and squeezing them again would only lose quality |
| Voices read where they lie instead of 210 MB in memory (314 to 111 MB of ordinary memory in the simulator) | Long sounds are streamed with `AVAudioFile`, short ones kept in a store of 28 MB (`Sound.swift:151`) |
| Fetch people, wrecks and voices when needed; open in six steps | `Means` and the city's streaming do this; the six steps only matter in a browser |

## If something is ever squeezed harder

The way the C++ version makes sure of the quality (`marlow/tools/squeeze_phone.py`):

1. Squeeze, unpack again, and compare every dot of every size with the original.
2. Accept a picture only if, in every channel, the mean loss is at most 0.5 of 255, 999 of 1,000 dots are within 8, and
   the worst patch of 16x16 has a mean of at most 4. 106 of 203 pictures failed and were left alone.
3. The channel that cuts holes (leaves, railings) must stay within 2. Without this rule single dots along leaves
   changed by up to 170 of 255, although the averages looked perfect.
4. Render the same fixed views from both sets and compare them, with the plain set rendered twice to know the noise.
   Result: 65 views of the street and the rooms, mean difference 0.06 of 255. 30 pictures of people: 0.10, nearly all of
   it in the walls behind them.
5. Make sure the test really reads the new files. Ours first compared a set with itself and reported a perfect zero.

## If sound is ever read straight from storage

A mapped file costs no memory of its own, but the sound card's thread must never wait for the disk. What works
(`marlow/src/narration.cpp`): touch the first 0.4 seconds of a sound when it is started, and let a thread of its own keep
four seconds ahead of everything that plays, loops included. The thread sanitizer finds nothing to complain about.
