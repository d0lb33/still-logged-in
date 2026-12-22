# Hands seen close, holding things

For hands that fill part of the picture: the player's own, and those of anybody the player stands in front of. People further away keep the hands of their body ([body.md](body.md)).

All commands run from `game3d/`. A new pair takes 7 to 8 minutes of computing for somebody who stands with a phone, and about 12 for a full player's set. The work is in looking at the pictures.

## 1. What you get

![Three pairs made from the same two sculpts: Jules, Sam, and the worked example](hands.jpg)

Left and middle are two people of the game. The right hand is `example`, the worked example of this page: an invented woman of about seventy. She is in no scene. Only the numbers in one table differ.

The finished hands are a folder, `packs/city/things/hands_NAME/`, about 50 MB on disk and 60 MB in memory:

| File | What it is |
|---|---|
| `hands.bin` | shape, bones, pressed skin, movements, and the things held |
| `hands.json` | the list of what is where in it |
| `color.ktx`, `shape.ktx`, `more.ktx` | skin: colour; fine relief straight and bent; shine, hollows, stretch and nails |

These five and `Engine/Hands.swift` with `Engine/Hands.metal` belong together. Packs are not in git: scripts make them again.

## 2. What you need first

**From everybody else**

- For somebody who stands: where the body's shoulders are and where the wrists come out of the sleeves, from [clothes.md](clothes.md) and [body.md](body.md). Until you have them, borrow Sam's (`stand=dict(at="sam", ...)`).
- Blender 5.3, Xcode's command line tools (`xcrun metal`, `swiftc`, `TextureConverter`), and Python with numpy, scipy, PIL and matplotlib. If they are elsewhere: `PYTHON=... BLENDER=... hands/make.sh NAME`.
- For the bench in step 13: `packs/marlow` and `packs/city`.

**Shared by everybody, never made again for a person**

| What | Where |
|---|---|
| The two sculpts (Human Base Meshes, Blender Studio, CC0; see Credits in [PEOPLE.md](../../PEOPLE.md)) | `scans/people/bodies/files/human-base-meshes-bundle-v1.4.1/` |
| Both hands cut out, with one numbering and one picture sheet | `build/hands/src.npz`, `raw.npz`, `base.npz` |
| Eight points round each finger, eight times along it: the joints are measured from them | `hands/rings.json` (picked out once; no script makes it) |
| Joint places on each sculpt | `BASES` in `hands/persons.py` |
| Movements, props, engine code | `hands/anim.py`, `hands/anim_stand.py`, `hands/props.py`, `Engine/Hands.*` |

Because the numbering is shared, everything that works for one hand works for all.

## 3. The steps

### Step 0: the person

Copy the `example` block in `PEOPLE` in `hands/persons.py`, give it a name, change the numbers (section 4). Every script takes that name.

Choose `set`:

- `"player"`: seen from inside. Every grip and movement, thumb on the glass, own sleeve.
- `"stands"`: seen from outside. Phone at the ear (`ear_talk`) and lowered to read (`phone_read`). No sleeve: it belongs to the body.

### Everything at once

```
hands/make.sh NAME               # from the beginning
hands/make.sh NAME paint         # from that step on, after changing a number
```

The steps are called base, rig, nails, joints, paint, grip, look, reach, side, bake, anim, export.

It stops at the first failure and says where the log is. To try something without touching what the game uses:

```
HANDS_OUT=build/hands/try HANDS_PACK=build/hands/try/packs hands/make.sh NAME
```

Do that whenever the app is being built: the last step writes into `packs/`.

### One by one

Times are from a Mac Studio with other work going on.

| # | Command | Time | Writes (in `build/hands/`) | It should look like |
|---|---|---|---|---|
| 1 | `/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec -P hands/source.py` | 4 s | `src.npz` | Only if missing |
| 2 | `/opt/miniconda3/bin/python3 hands/base.py` | 2 s | `raw.npz`, `base.npz` | Only if missing |
| 3 | `/opt/miniconda3/bin/python3 hands/rig.py NAME` | 1 s | `rig_NAME.npz` | Prints finger lengths and the hand's length: 185 mm for `example`, 193 for Jules, 206 for Sam |
| 4 | `/opt/miniconda3/bin/python3 hands/nails.py NAME` | 2 s | `nails_NAME.npz`, `.png` | The black line follows the red groove round each nail, without a corner that runs away |
| 5 | `/opt/miniconda3/bin/python3 hands/seejoints.py NAME` | 1 s | `joints_NAME.png` | Red crosses in the middle of the finger at each bend, not under the pad and not in the knuckle's skin |
| 6 | `/opt/miniconda3/bin/python3 hands/paint.py NAME` | 26 s, 47 s with `age` | `maps/NAME_*.png`, `.npy` | See step 6 below |
| 7 | `/opt/miniconda3/bin/python3 hands/grip.py NAME` | 26 s, player 90 s | `grip_NAME.json` | "deepest" about -1.5 mm, "touch" between -0.8 and 0.4 (the reading thumb waits 4 to 5 mm over the glass) |
| 8 | `/opt/miniconda3/bin/python3 hands/see.py NAME ear,phone OUT` | 2 s | `shots/OUT.png` | One row a grip from four sides. No finger inside the thing, none in the air |
| 9 | `/opt/miniconda3/bin/python3 hands/reach.py NAME` and again with `side` | 30 s, 36 s | `reach_NAME.npy`, `reach_NAME_side.npy` | Player only. Jules's, which are approved: misses up to 3 mm; the phone slides 3 to 20 mm for near places and up to 43 mm for the far top corner; between neighbours never more than 13 mm. Bigger steps show as a jump |
| 10 | `/opt/miniconda3/bin/python3 hands/bake.py NAME` | 5 to 6 min, player 8 min | `bake_NAME.npz` | "left over" under about 8 mm for each grip |
| 11 | `/opt/miniconda3/bin/python3 hands/anim.py NAME` | 1 s, up to 14 s | `clips_NAME.npz` | Lists every movement with its pictures (60 a second); for `stands` also the bend at the wrist |
| 12 | `/opt/miniconda3/bin/python3 hands/export.py NAME maps` | 12 s | the pack | "wrote ..., about 25000 triangles a hand" |

What to run again after a change:

| Changed | Run again |
|---|---|
| `form`, `base` | everything from step 3 |
| `skin`, `prints` | 6, then 12 with `maps` |
| one grip | `grip.py NAME ear`, `bake.py NAME ear` (24 s), 11, 12 without `maps` (1 s) |
| `stand`, a movement | 11, 12 without `maps` |

When the grips are approved, copy `build/hands/grip_NAME.json` to `hands/grips_NAME.json`. `build/` is not in git, and a grip found again can come out a little different while the wrists were agreed for the old one. With that file there, step 7 takes the grips as they are; name one (`grip.py NAME ear`) to find it again, then copy it over. Jules and Sam have theirs.

If clothes are already fitted to somebody's hands, do not change their `form`: the cuffs are measured on `rig_NAME.npz`. Ask whoever made the clothes first.

**Step 3, age and flesh in the shape.** `form` stretches the fingers without moving the palm. `bony` pushes the finger joints out and lets the back sink in between the cords.

**Step 6, the skin.** No photographs: folds, pores, prints, veins and nails are drawn on the shape in millimetres, about 10 dots a millimetre. Look at it flat, then lit:

```
hands/maplook.sh NAME 700 900 OUT      # whole sheet, and a corner at full size -> build/hands/shots/OUT.png
/opt/miniconda3/bin/python3 hands/still.py NAME rest_NAME rest          # 23 s
POSE=rest_NAME.npz OUT=NAME LIGHT=soft,night VIEWS=back,knuck /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P hands/shot.py          # about 4 s a picture
```

`TURN=0` shows the palm. Views: `back`, `knuck`, `nails`, `side`. Lights: `soft`, `harsh`, `night`. The colour sheet looks streaky outside the hand; that is only the edge colour carried outwards.

**Steps 7 and 8, grips.** A grip is found, not posed: you say which pads should touch and roughly where, and the solver bends the joints and moves the thing until they do. Always look at step 8 before the long step 10.

**Before step 11, for somebody who stands.** The wrist must be where the sleeve ends:

```
/opt/miniconda3/bin/python3 hands/ear.py NAME
```

This reads the skull from `build/people/NAME_body_contract.json` (the file the body's maker writes) and your `ear` grip, and prints the wrist that puts the phone at the ear, ready for `hands/standing_NAME.json`. That file has the poses `stand` and `look`, each with `hand_R` as a 4 x 4 in the body's own metres; copy the form of `hands/standing_sam.json`. For `look`, choose where the phone should be and use `wrist()` in the same script. Then set `at="NAME"`, `shoulder`, `arm` and `pole` in `stand`. `anim.py` prints the elbow: agree it with whoever makes the sleeve.

### Another thing to hold

Tested with a mug. Six small additions; everything in millimetres, the thing's own middle at 0.

1. `hands/grip.py`, its shape as a distance. `turned`, `rod`, `box`, `ring` and `slate` are there. Beside `CRANK`, and in `SDF`:
   ```python
   MUG = [(30, -47), (38, -45), (41, -38), (41, 46), (39.5, 47)]          # radius, height
   mug=lambda P: turned(P, MUG)
   ```
2. `hands/grip.py`, how it is held, before `json.dump`: the fingers to begin with, how the thing lies in the hand (its x, y, z as columns), where it is, and what touches.
   ```python
   if want("mug"): o["mug"] = g.solve("mug", dict(index=(30, 44, 22, 6), middle=(32, 46, 24, 1), ring=(34, 46, 24, -4), little=(36, 44, 22, -9), thumb=(-10, 26, 4, 14, 20), cup=8), np.stack([-z, y, x], 1), (4, -58, 84), touch=[(d + ".tip", -0.6, 1.2) for d in DIG] + [(d + ".mid", -0.4, 0.8) for d in DIG[1:]] + [("palm:12,78", -0.6, 1.0), ("palm:-14,74", -0.6, 1.0)], seeds=3, free=(0.6, 0.8))
   ```
   Pads are named `index.tip`, `middle.mid`, `ring.root`, with `.side` (towards the thumb) or `.far`; `palm:x,z` is a place on the palm. `touch` takes a gap in mm: -0.6 is a pressed pad. `near` pulls a pad to a place on the thing.
3. `hands/see.py`, last line of `thing()`: `mug=g.MUG` in the dictionary. This is also what keeps light from the hand in step 10.
4. `hands/props.py`: the real mesh (`loft` of rings, in metres), its name in `goods()`, and a number for its material in `KIND`.
5. A movement, in `hands/anim.py` or `anim_stand.py`:
   ```python
   root = c.by("mug", rot(Z, 30), (0.10, 0.34, 1.12)); h = Hand(6.0); h.root["eye"] = [(0, *root)]; h.f = [(0, S("mug"))]; h.w[0] = [(0, 1)]; h.own = [(0, 1)]
   put("mug_hold", [finish(c, h, 41, loop=True)], a="mug", loop=True, elbow=[0.24, 0.04, 1.08])          # elbow: only for people seen from outside
   ```
6. The engine: in `Hands.swift` add `"mug"` to the list of grips that hold something and to the line under it that sets `shown`; in `Hands.metal` a line for the new material number.

Then `grip.py NAME mug`, `see.py NAME mug OUT`, `bake.py NAME mug`, `anim.py NAME`, `export.py NAME`. Together under a minute.

A thing that stays where it is (a wheel, a door) needs 1, 2, 3 and 5 only: give the movement `h.root["thing"]` and draw the thing yourself.

### Step 13: the bench

The hands alone in the game's engine, on the Mac. It only reads `Engine/`.

```
hands/bench.sh                                                             # 36 s, again after a change of Engine/
build/hands/hands OUT.png 1200 800 who=NAME clip=phone_hold light=room     # player
build/hands/hands OUT.png 800 700 who=NAME clip=ear_talk light=day cam=0.55,0.45,1.55 look=0.08,0.16,1.53 fov=26     # seen from outside
```

- `pack=FOLDER` shows a pack that is not in `packs/`.
- `t=0.5` is the moment; `frames=12 step=0.0333 sheet=6` makes a strip. Judge every movement as a strip.
- `list=1` prints the movements, `time=1` the cost. `light=night|room|hall|phone|day`, `touch=0.7,0.4,1` puts the thumb on the glass.

All the words are at the top of `Harness/hands.swift`.

### Step 14: in the game

```swift
let hands = try HandModel(folder: things.appending(path: "hands_NAME"), device: device, queue: queue, library: library)   // slow: away from the main thread
hands.place = body                  // the player: the eye. Somebody else: the body, turned half round (x to the right, y ahead)
hands.close = false                 // somebody else's hands, always (see section 5)
hands.sleeve = false                // somebody else's: the sleeve is part of the body
hands.play("ear_talk")
// every picture
hands.lamps = lamps; hands.even = even
hands.update(dt)
hands.prepare(commands, viewProj: viewProj)        // before the render pass
hands.solids(encoder, renderer, frame: frame)      // in it, after the room
```

The player's hands in the street, in a room and in the car: `tick`, `street(...)`, `inside(room)`. `hands.held` is where the phone or key is; `hands.touch` puts the thumb on the glass; `hands.quality = .light` is the cheaper setting for hot or old phones.

## 4. The knobs

All in `hands/persons.py`. Colours are linear light, 0 to 1, not screen colours.

| To make somebody | Change | From .. to |
|---|---|---|
| bigger, smaller | `size` | 0.94 .. 1.08 |
| long-fingered, short-fingered | `long`, `thumb` | 0.94 .. 1.10; keep the two within 0.05 |
| slender, heavy | `slim`, `little` | 0.90 slender, 1.00 as sculpted, 1.12 heavy; `little` a little less than `slim` |
| thin, bony | `bony` | 0 .. 1; 0.3 a lean adult, 0.8 old, 1 the most that still looks well |
| older | `age` 0 .. 1 (spots, crepe, ridged nails), with `bony` +0.5, `vein` 1.0 .. 1.4, `wear` 0.7 .. 0.9, `red` lower | at 50: `age` 0.35. At 70: 0.85 |
| younger | `wear` 0.2, `vein` 0.4, `bony` 0 | |
| a manual worker | `wear` | 0.3 office, 0.6 workshop, 0.9 a lifetime. Darker, shorter `edge` colour for grime |
| paler, darker | `skin`, `palm` | (0.55, 0.38, 0.28) very pale, (0.30, 0.18, 0.12) brown, (0.15, 0.08, 0.05) dark. Red highest, blue lowest. The palm is always lighter |
| dark-skinned | `dark` 1 | changes several rules at once: folds and knuckles darker, pale palm, less red. Use 1 or 0, nothing between |
| cold, flushed | `red` | 0.3 .. 1.1; for very pale skin at most 0.5, or it comes out blotchy |
| veined | `vein` | 0.3 .. 1.4 |
| freckled | `freckle` | 0 .. 0.8 |
| nails | `bed` pink of the nail, `edge` its free end | dull and yellowish when old: bed (0.58, 0.375, 0.29) |
| another person with the same numbers | `seed` | any number nobody has |
| finer or coarser prints | `prints` | 0.43 .. 0.52 mm |
| hurt finger | `plaster` | 11 the middle of the middle finger, 8 of the first, 14 of the ring finger |

**The sleeve** is made only for the player: `sleeve` is its width (0.93 slim, 1.05 loose), the cut and folds are in `hands/sleeve.py`, the shoulder in `hands/props.py`, colour and wetness in `stuffFragment` in `Hands.metal`. Its colours are those of the coat in the player's body, so change both. `hands.wet` is 0 dry to 1 soaked.

## 5. What went wrong before

**Shape and grips**

| How it looked | Cure |
|---|---|
| Phone held sideways lies slanted, thumb behind it | Start with the thumb in front and the phone's edge in the web of the thumb. Look at the grip from the player's side too |
| The phone jumps in the hand while the thumb drags over the glass | Neighbours in the thumb table are too different: read "biggest step between neighbours". Hold the fingers to their places in `reach.py` and let the phone turn less |
| Fingertip shows through the glass while the phone turns over | Open the fingers more in the middle of the movement |
| A finger fold is a sharp crease or a dent | `bake.py` was not run after the grip changed |
| A long, thin stretched nail | The groove was not found: see step 4. Set `nail` of the base sculpt a little lower or higher |
| Forearm shows over the sleeve of somebody in the street | Hands are drawn in front of everything unless told otherwise. Set `close = false` for anybody but the player |
| Wrist bent far, a gap at the cuff | The elbow of the hands and of the sleeve are not in the same place. Change `pole` in `stand` until `anim.py` prints the sleeve's elbow |
| A movement on a real thing misses it | Take radius, direction and middle from the thing's model, never by eye |

**Skin and light**

| How it looked | Cure |
|---|---|
| Even and waxy under one warm lamp | Red differences vanish in orange light. Knuckles, veins and tips must also differ in lightness and relief |
| Pink plastic in the car | It was the light: street lamps came through the roof. Tested against the windows now. If a new place looks like this, put out one lamp at a time before touching the skin |
| Hot dots along a rounded metal edge | The highlight is smaller than a dot of the picture. Shine is widened by how fast the surface turns |
| Sleeve like grey leather with rings | Folds of a sleeve run long and slanting. Only narrow wet streaks shine |

**Tools**

| What happened | Cure |
|---|---|
| Linker says a class is missing, though it is there | `Hands.swift` and `hands.swift` write the same file on a Mac disk. `hands/bench.sh` renames one |
| Metal does not compile a harmless line | `thread` is a reserved word |
| Skin painted again, but the game shows the old one | `export.py` only writes the pictures with the word `maps`. It now says ATTENTION if they are older than the paint |
| Costs jump between 0.5 and 3 ms | Something else is using the graphics chip. Measure again on a quiet Mac |

## 6. Before the person goes into the game

- [ ] `nails_NAME.png` and `joints_NAME.png` looked at.
- [ ] Every grip looked at from four sides: nothing inside the thing, no pad in the air.
- [ ] Back, palm and nails close up in soft light and at night. Is that a photograph?
- [ ] Beside the face and the neck of the same person, in the same light: one skin.
- [ ] Every movement as a strip, also from one movement into the next (`from=CLIP`).
- [ ] For somebody who stands: phone at the ear and not in the cheek; the cuff closes round the wrist; `close = false`.
- [ ] `time=1` on the bench: under 0.5 ms in the middle on a Mac Studio (Jules 0.32, Sam 0.10); under 65 MB.
- [ ] Clothes already fitted to these hands? Then `rig_NAME.npz` is unchanged (`shasum build/hands/rig_NAME.npz` before and after).
- [ ] The person is invented, and nothing in `hands/` tells the story.
- [ ] Seen on a real iPhone. The bench cannot show how warm the phone gets.
