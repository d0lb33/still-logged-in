# Clothes, wet cloth, sitting in the car, standing

For somebody the player sits beside or stands in front of. The clothes are cut from paper patterns, sewn and hung on the body by the computer, and then really fall: no fold is drawn. Passers-by in the street are made another way ([body.md](body.md)).

All commands run from `game3d/`. A new person in our jacket, T-shirt, trousers and boots takes about four minutes of computing for each pose. The work is in looking at the pictures. A new kind of garment takes a day.

## 1. What you get

![A man from the street at one metre, the same man in the car, and the worked example on a body of another build](clothes.jpg)

Left and middle is somebody of the game, in the game's engine. Right is `example`, the worked example of this page: an invented woman, 1.64 m tall. She is in no scene. Only the settings in step 1 differ. The grey head and hand are the plain body the cloth lies on; they are not in the finished files.

A finished pose is two folders in `packs/city/things/`:

| Folder | For | Points, triangles | Pictures in memory |
|---|---|---|---|
| `NAME_seat` | the passenger seat, 0.7 m from the driver's eye. With hands in the lap and the belt | 115,000; 181,000 | 119 MB |
| `NAME_seat_light` | the same on a small phone | 37,000; 56,000 | 32 MB |
| `NAME_stand`, `NAME_look` | in the street: phone at the ear; phone lowered, looking up. The other hand is in the jacket pocket | 68,000; about 100,000 | 87 MB |
| `NAME_stand_light`, `NAME_look_light` | the same on a small phone | 25,500; about 34,000 | 24 MB |

In each: `room.mesh` and `room.json` (shape, materials), `jacket`, `trousers`, `bits` (shirt, boots, snaps, belt) and for the seat `hands`, each as `-c.ktx` (colour, wetness) and `-s.ktx` (relief, roughness), and `light.ktx` (the shade baked into the folds).

**There is no head in it, and standing there is no right hand.** They are [face.md](face.md) and [hands.md](hands.md), and the engine puts the three together. `build/people/NAME_body_contract.json` says where they join.

Packs and `build/` are not in git: the scripts make them again.

## 2. What you need first

**From the other pages, for this person**

| What | From | Until you have it |
|---|---|---|
| `build/people/NAME_neck_head.npz`, the skin of head and neck | face.md. `wear.collar` must be `"body"` | `"neck": "sam"` in the settings |
| `build/hands/rig_NAME.npz`, `grip_NAME.json`, `maps/NAME_uv.npz` | hands.md, up to the step `grip` | `"hands": "sam"` |
| `art/NAME_hold.json`, the right wrist with the phone, for the poses `stand` and `look` | agreed with whoever makes the hands (step 5) | leave it out: the pose guesses |

**Shared by everybody, never made again for a person**

| What | Where |
|---|---|
| The two bodies, man and woman (Human Base Meshes, Blender Studio, CC0; see Credits in [PEOPLE.md](../../PEOPLE.md)) | `build/people/bodies.npz`, made once by `people/bodies.py` |
| Skeleton and poses | `things/_sam_rig.py` |
| Paper patterns, seams, how each piece hangs at first | `things/_sam_cut.py` |
| The cloth itself, and what it falls against | `things/_sam_cloth.c`, `things/_sam_drape.py` |
| Boots on a last | `things/_sam_boots.py` |
| Meshes, stitching, weave, water | `things/_sam_finish.py` |
| Baked shade, packing | `things/_sam_pack.py` |

The files are called `_sam_` because he was the first. They work for everybody: each takes `who=NAME`, or `WHO=NAME` in front of the command.

**Not used any more:** `_sam_body.py`, `_sam_cloth.py`, `_sam_build.py`, `_sam_look.py` and `_sam_parts.py` made an early stand-in. Their file `art/sam_standin_parts.npz` (29 MB) is not in git. Nothing on this page needs it. If you want to look at the old stand-in: `/opt/miniconda3/bin/python3 things/_sam_parts.py` writes it from `build/people`.

**Programs:** Blender 5.3, Python with numpy, scipy and PIL, `clang`, and Xcode's `TextureConverter`. If they are elsewhere: `PYTHON=... BLENDER=... things/_sam_all.sh ...`.

## 3. The steps

### Step 1: the settings

Give `people/cast/NAME.json` a part `clothes`. Everything you leave out is as Sam has it. This is the example, whole:

```json
"clothes": {
  "hands": "example", "neck": "sam",
  "body": {"base": "female", "tall": 1.0, "arms": 0.04, "legs": 0.0, "trunk": 0.0, "waist": 0.0},
  "size": {"jacket": [1.04, 1.0], "trousers": [1.06, 0.95], "shirt": [1.04, 1.0]},
  "sleeve": 0.78,
  "look": {
    "soak": -0.12,
    "jacket":   {"dry": [0.105, 0.115, 0.070], "damp": [0.062, 0.068, 0.041], "thread": [0.16, 0.13, 0.07]},
    "trousers": {"dry": [0.085, 0.060, 0.045], "damp": [0.045, 0.031, 0.023], "thread": [0.10, 0.07, 0.05]},
    "shirt":    {"dry": [0.42, 0.20, 0.13],    "damp": [0.20, 0.080, 0.050],  "thread": [0.38, 0.18, 0.12]},
    "skin": [0.30, 0.17, 0.11]}}
```

To try something without touching the cast, keep it in any file and put `CAST=FILE` in front of the command.

### Everything at once

```
things/_sam_all.sh NAME look            # seat, stand or look
things/_sam_all.sh NAME look finish     # from that step on
PACKS=build/try things/_sam_all.sh NAME look      # packs somewhere else
```

It stops at the first failure and says where the log is. **Use `PACKS` whenever the app is being built, and until somebody has looked at the result.** Copy the folder in afterwards. The pack that was there before is moved to `W/old/`, about 110 MB each time: clear that out by hand now and then. Change a folder's name only by packing again: the pictures' paths are written in `room.json`.

### One by one

`W` is `build/wardrobe/NAME` (for Sam `build/wardrobe`). Times are from a Mac Studio with other work going on.

| # | Step | Command, with `WHO=NAME` in front | Time | Writes | It should look like |
|---|---|---|---|---|---|
| 1 | `body` | `/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P things/_sam_rig.py` | 1 s | `W/weights.npz`, `W/pose_*.npy` | "no bone 0"; the eyes at the height you expect |
| 2 | `lap` (seat only) | `/opt/miniconda3/bin/python3 things/_sam_hands.py` | not timed | `art/NAME_lap.json`, `W/hands.npz` | it prints how far the hands are bent at the wrist: Sam's are 19 and 8 degrees |
| 3 | `fall` | `/opt/miniconda3/bin/python3 things/_sam_drape.py look` (seat: `"seat a"`) | 2 to 2.5 min | `W/base_look.npz` | see step 3 below |
| 4 | `refine` | the same with `refine` at the end | 40 to 55 s | `W/coarse_look.npz` | "cuff ... is moved by" at most 25 mm (6 to 22 so far) |
| 5 | `contract` | `/opt/miniconda3/bin/python3 things/_sam_contract.py` | 1 s | `build/people/NAME_body_contract.json` | tell whoever makes the face and the hands |
| 6 | `finish` | `/opt/miniconda3/bin/python3 things/_sam_finish.py look` | 45 s | `W/out/look/` | |
| 7 | `head` | `/opt/miniconda3/bin/python3 things/_sam_pack.py look head` | 1 s | `W/out/look/head.npz` | |
| 8 | `shade` | `/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P things/_sam_pack.py -- look` | 10 to 15 s | `W/out/look/shade_*.exr` | |
| 9 | `pack` | `/opt/miniconda3/bin/python3 things/_sam_pack.py look` | 6 s | the two folders | "68026 points", about 100,000 triangles |

What to run again after a change:

| Changed | From step |
|---|---|
| `body`, `size`, the cut, a pose | `body` or `fall` |
| the neck or the hands of this person | `refine` |
| `look` (colours, wetness) | `finish` |
| only the packing | `pack` |

**Step 3, how the cloth falls.** The pieces are cut flat at a thread every 5 mm, stand round the body like boards, and the seams pull them together. Then the body moves from standing with its arms out into the pose, and the cloth goes with it. Order: trousers, shirt, jacket; each falls on the ones before. In the car the seat pushes from below and behind, and the belt goes on when the body sits. The four numbers it prints are how far threads are stretched: least, middle, 99 of 100, most. The middle must be 1.00 to 1.01 standing and below 1.10 sitting. A "most" of 2 in a few threads of a seam is normal.

**Step 4, the small folds.** The same paper is cut again, laid exactly where the first fall ended, and settles for half a second. Now the cuffs close round the real wrists and the open front falls apart. `base_` is kept, so you can repeat this step as often as you like. The result comes out a little different each time you repeat step 3. If a fall is approved, keep `base_POSE.npz`.

**Step 5, the joins.** The contract holds, for every pose, matrices from the head's own space (0 between the pupils) to where the skull, the neck and the chest carry it; the same for the hands; and rings round neck and wrists. Order of work with the others: contract, then the hands find the wrist that puts the phone at the ear (`hands/ear.py`), that wrist goes into `art/NAME_hold.json`, then `fall` again. The file has one entry for each pose:

```json
{"look": {"turn": [[..3 numbers..], [..], [..]], "at": [x, y, z]}}
```

`turn` has thumb, back of the hand and fingers as columns; `at` is the wrist in metres. Then the elbow must agree: `hands/anim.py` prints its elbow, and it must be the contract's within a millimetre.

**Look at it before you go on.** Steps 1 to 4 are half the time, and nothing after them can mend a bad fall:

```
/opt/miniconda3/bin/python3 things/_sam_see.py NAME look          # stand, seat_a; with `base` the first fall alone
```

This writes `W/seen.png`: the body in clay with the clothes on it, from four sides. Toes that show through the boots do not matter: there is no body in the finished files. For the seat, add `eye,lap` to see it from where the driver sits.

### A new kind of garment

All in `things/_sam_cut.py`, in metres, as a tailor would:

1. A function that returns the pieces and the seams. A piece is a set of named edges, drawn with u to the right and v up as you look at the outside. A seam is a pair of names: `("frontL.side", "back.left")`. Both sides should be equally long, within a few millimetres. Where one is meant to be gathered, make the other shorter on purpose: the neckband is 10 percent shorter than the neck, an elastic cuff 23 percent shorter than its sleeve.
2. Its name in `Cut.__init__`, and in `hang()` where each piece stands before it falls: outside the body everywhere, never through it.
3. In `things/_sam_drape.py`, `make()`: weight of the wet cloth in kg per square metre, how hard the threads pull along and across, stiffness, thickness. In `fall()` and `refine()`: what it can touch.
4. In `things/_sam_finish.py`: which edges get a hem and stitching, and an entry in `LOOK`.

Run `/opt/miniconda3/bin/python3 things/_sam_cut.py` after every change: it lists the two lengths of every seam.

### Hems, seams and stitching

The cloth has no thickness while it falls. Afterwards `hems()` in `_sam_finish.py` folds a real second layer inside every open edge (2 mm at a hem), the collar becomes two layers, and pocket welts, snaps with a rim and laces are set on. Stitches are drawn into the relief at 4096, 3.4 mm long, running along the paper's own edges, with the cloth drawn in a little round each.

### Soaked cloth

Four things make cloth look wet, and they are all needed:

- **Darker**: `damp` is about half of `dry`, never black.
- **It lies on what is below**: standing water pulls thin cloth on to the skin (`cling` and `stick` in the drape). The shirt shows the skin through where the gap is under 4 mm.
- **It hangs**: wet weight, few and long folds.
- **Only patches shine.** Water stands where the cloth faces the sky, runs down in streaks and leaves a tide line where it is half dry. Everything else keeps the roughness of cotton.

Inside the car the roughness is 0.53 to 0.58. In the street it is 0.78 to 0.93, because big lamps shine from all sides there. The pose decides which one is used.

### Step 10: in the game

Sitting: `Roam.seat` names the folder and `Roam.passenger` puts it in the car. Breathing, the sway in corners and the shiver are not in the files. `Sit` in `Engine/Cabin.swift` works out four numbers in every picture, and `sitting()` in `Engine/Cabin.metal` moves the points: the chest up to 5.5 mm, the shoulders up to 24 mm; the lap, legs and feet stay. The head goes along with `Sit.moved(Sit.eyes, sit.now)`. Another person needs nothing new, as long as the eyes are at (-0.36, 0.19, 1.18) in the car's space.

Standing: `Roam.bystander = .init(thing: "NAME_stand", at: ..., facing: ...)`. The figure looks along -Y at `facing: 0`. A new person needs:

1. The names in `Roam.cast`.
2. In `Roam.stance`, for each pose, `chest` and `skull` from the contract and the movement of the hand (`ear_talk`, `phone_read`).
3. The face and the hands loaded as in `Roam.openSam`. That function still loads one person only.

The engine then bends the neck by what lies between chest and skull (`FaceModel.bow`), draws the hand at the body's place turned half round (`HandModel.other`), and puts nodding and talking on top.

## 4. The knobs

In `clothes` of `people/cast/NAME.json`. Colours are light as numbers from 0 to 1, not the numbers of a colour picker.

| To get | Change | From .. to |
|---|---|---|
| a man's or a woman's build | `body.base` | `male`, `female`. The joints follow by themselves |
| taller, shorter | `body.tall` | 0.95 .. 1.12. The man's body is 1.68 m at 1, the woman's 1.64. Garments, poses and boots follow |
| thinner, heavier limbs | `body.arms`, `body.legs` | 0.15 slim, 0 as sculpted, -0.15 heavy |
| thinner, heavier trunk | `body.trunk`, `body.waist` | 0.08 slim, 0 as sculpted, -0.12 heavy |
| bigger or smaller boots | `body.foot` | 0.85 .. 1.08 of Sam's; if left out they go with the legs |
| a garment wide or tight, long or short | `size.jacket`, `size.trousers`, `size.shirt`: wide, long | 0.94 .. 1.12, on top of the height. Wide +0.04 for each step heavier |
| shorter sleeves when standing | `sleeve` | 0.75 .. 1.0. The arm is bent there, and what is too much piles up above the cuff |
| another colour | `look.jacket.dry`, `.damp`, `.thread` | `damp` 0.5 to 0.6 of `dry`. Sum of the three below 0.03 becomes a black hole at night |
| duller, shinier in the car | `look.jacket.rough`: dry, wet | wet 0.45 .. 0.65 |
| duller, shinier in the street | `look.jacket.street` | 0.78 .. 0.95 |
| paler or darker in the street only | `look.jacket.dim` | 0.7 .. 1 for each colour. For blue cloth under blue lamps |
| wetter, drier | `look.soak` | -0.5 dry, 0 soaked after hours of rain, 0.3 dripping |
| skin seen through the wet shirt | `look.skin` | the person's own, from the face's `skin` |
| sticking plaster on a finger | `plaster` | `true`, `false` |

A setting that only one script needs, such as the snaps done up (`SNAPS`, `OPEN` in `_sam_drape.py`), stays in that script until a second person needs another value. Then use `S.me("name", old_value)` there.

## 5. What went wrong before

### The join with the neck

This cost more rounds than all the cloth together.

| How it looked | Why | Cure |
|---|---|---|
| A black ring between neck and collar | The face's neck ended above the real collar. It had been cut to fit the white shirt of the studio bust | `wear.collar: "body"` in the cast, pack the face again (see face.md, "A black gap inside the collar"), and `shirt = false` on the `FaceModel`. The skin must go on at least 15 mm below the neckband |
| Neck comes through the collar | The clothes were fitted to an older face | Run `refine` again: it lays shirt and collar against `NAME_neck_head.npz` |
| Neck and head slide apart when he looks up | The whole head was turned, neck included | `chest` places the head, and the neck bends to `skull`: both from the contract |
| The bend disappeared when he spoke | Talking sets the head's turn afresh in every picture | The bend is kept by itself (`bow`), and talking comes on top |
| His head jumped when the player walked past in front of him | He looked left or right, with nothing between | The turn now grows with the angle |

### Hands and sleeves

| How it looked | Why | Cure |
|---|---|---|
| Bare forearm drawn over the sleeve, the phone out of place | The player's hands are drawn in front of everything | `close = false` for everybody else |
| Skin beside the cuff although both were right by themselves | Hand and sleeve had different elbows | Turn the forearm in the drape exactly as the engine does (`held()`), and compare: we got 0.0 mm |
| Cuffs fell flat and twisted | An elastic cuff was hung like any other piece | It is a round tube above the wrist from the first moment, and is only drawn in at the end |
| The sleeve crumpled into black pockets above the cuff | Too much sleeve for a bent arm | `sleeve` 0.86 and less; `comb()` smooths what is still knotted, `clear()` lifts it off the skin |
| The hand in the pocket tore the front | It went through the front instead of in behind it | The front may not touch the hand; a flat inner hand holds it open (`pocketed()`) |

### Cloth and paint

| How it looked | Why | Cure |
|---|---|---|
| Leather or oilcloth in the street | The car's roughness under street lamps | The values for the street. Look at it under the lamps before you judge |
| Bright blue jacket | Blue cloth under blue-white lamps | `dim` |
| Black figure | `damp` too dark | Wet cotton is half as light as dry, not a tenth |
| Dents all over the shoulders | Drops drawn as relief that was too wide | Small drops, only on what faces the sky |
| Laces and boot shafts through the trouser hem | Two finished things put together | Laces above the hem are left out, and the hem is laid over the boot before it settles |
| Trouser hems in a knot above the boots | Too long, or boots too big for the legs | `size.trousers`, second number, and `body.foot` |
| Belt inside the jacket | It was laid on before he sat | It goes on over the jacket at the end |

### Tools

| What happened | Cure |
|---|---|
| The engine could not read `room.json` | A point had become "not a number" in the cloth. Never use a distance from the hull where it found nothing: check the sign first. `pack` output with `nan` in it must not be copied |
| "Could not find resource ..." when a folder was renamed | The names of the pictures are in `room.json`. Pack again |
| Half a pack in the app: somebody packed while the app was being built | `PACKS` |
| A script deleted and made folders in the wrong place | The project folder has spaces in its name. Quote every path, and never delete a folder whose name comes from a variable: move the old one aside |
| Two pictures of the same thing differ and nobody knows why | Change one thing at a time, and keep the last picture |
| Is everybody else still the same after a change in these scripts? | Run `refine` for an old person with the old and the new scripts in two separate folders, and compare the points. It must be 0.000 mm |

## 6. Before the person goes into the game

- [ ] The clay picture from four sides: no skin through cloth except where it should be, no knot, feet on the ground.
- [ ] Three distances in the street, both poses: 1, 3 and 9 m, under warm light and in the dark of a crossing. Is that a photograph?
- [ ] In the car from the driver's eye, with the roof lamp on and off.
- [ ] The neck, close, from the driver's side and in the street from below: closed all round.
- [ ] Both wrists: skin goes into the cuff, no gap and no skin outside.
- [ ] With the head turning and talking, and getting in and out of the car once.
- [ ] Both versions, full and light, looked at.
- [ ] Cost on a Mac Studio at 1920 x 886, in the street with face and hands together: about 2.4 ms more for the full one and 1.2 ms for the light one. Measure three times, and take the smallest: other programs use the graphics chip too.
- [ ] `tools/check.sh` is quiet.
- [ ] The person is invented, and nothing in the files or on this page tells the story.
- [ ] Seen on a real iPhone. A Mac does not show how warm the phone gets.
