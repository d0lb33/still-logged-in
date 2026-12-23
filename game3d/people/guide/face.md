# Face, hair of the head, expressions, talking

How to make a head that stands close-up: skin, eyes, teeth, hair, wrinkles that come and go, rain on the skin, and 56 movements that every recorded line can use. Back to [the index](README.md).

All commands run from `game3d/`. The computer needs about 80 seconds for a head. The work is in looking at the pictures and turning numbers: count on ten to twenty rounds.

## 1. What you get

![Sam, Jules, and Otto, the example of this page: the same makers, three description files](face.jpg)

Sam and Jules are in the game. Otto, on the right, is nobody: he was made from one file, `people/cast/otto.json`, to prove that nothing else is needed. He was tuned for two rounds only, so he shows what you have after ten minutes, not the finish line. Sam and Jules are the finish line.

A finished face is a folder of 95 to 120 MB, `build/faces/NAME/`:

| File | What it is |
|---|---|
| `face.bin` | the shape, the movements, all hair, drops and wet tracks |
| `face.json` | the list of what is where in it, and the few numbers the engine reads: hair colour, resting face, how far strands reach |
| `skin-c.ktx`, `skin-s.ktx` | the face's skin: colour with thinness, and relief with roughness |
| `neck-c.ktx`, `neck-s.ktx` | the same for the neck |
| `crease0.ktx`, `crease1.ktx` | wrinkles that appear when brows, eyes and mouth move |
| `eye.ktx` | iris, white and vessels |

`Engine/Face.swift` and `Engine/Face.metal` draw it; `people_export/Skin.h` is part of them. Folders like this are not in git: the description file and the makers are, and they make it again.

## 2. What you need first

- Xcode's command line tools, and Python with numpy, scipy and PIL. The scripts use `/opt/miniconda3/bin/python3`; if yours is elsewhere, `PYTHON=... people/face.sh NAME`. No Blender.
- `film.lut` in `packs/city`, and `Slice/lips.json` with `Slice/voices.json`, for the sandbox.

**Shared by everybody, never made again for a person**

| What | Where |
|---|---|
| The average head with 100 ways in which heads differ and 53 expressions (ICT-FaceKit, MIT; see Credits in [PEOPLE.md](../../PEOPLE.md)) | `scans/people/facekit` packed into `build/people/facekit.npz`. If it is missing, `python3 people/facekit.py NAME` packs it once |
| The face the skin is painted on, on which every place has a known address | `build/people/head.npz`, from `python3 people/head.py` |
| Irises | `art/people/eye_grey.png`, `eye_brown.png`, `eye_hazel.png`, `eye_dark.png`, from `python3 people/eye.py` |

All heads share the same numbering of points. That is why a line recorded for one person moves every face.

## 3. The steps

### Step 0: the description

Copy the file of whoever is nearest: `people/cast/sam.json` (tight curls, full beard, glasses), `jules.json` (long wet hair), `otto.json` (short grey hair, stubble), or one of the ten passers-by:

![Ten passers-by, p01 to p10](ten.jpg)

| | |
|---|---|
| `p01` 68, narrow, white bob | `p02` 55, heavy, grey hair and stubble |
| `p03` 30, long face, beard | `p04` 35, dark skin, tight curls standing up |
| `p05` 72, gaunt, bald crown with a white wreath | `p06` 45, round flat face, straight bob |
| `p07` 18, freckles, red hair | `p08` 27, long wavy hair |
| `p09` 42, broad, short curls and beard | `p10` 24, thin, small chin, blond |

They were made with the wide knobs of section 4 (`far`, `age`, `full`, `grey`). Start from them for anybody new. The file's name, in small letters, is the name every command takes. Change the numbers; section 4 explains them.

At the top: `name`, `age`, and if it is not the same as the name, `voice` ([voice.md](voice.md)). `"safeLines": ["o.late", ...]` lists the lines that give nothing of the story away; all others of theirs hide behind the spoiler switch in the sandbox.

Everything about the head stands in `"head"`. The parts `"body"` and others in the same file belong to the other pages: leave them.

### Step 1: choose the skull

```
python3 people/facekit.py look NAME              # six blends
python3 people/facekit.py look NAME 12 40 41 77  # or these
python3 people/facekit.py row NAME sam p03 p07   # finished choices side by side
```

One second. It writes `build/faces/look/NAME.png`: your measures on several base heads, in clay, from the front and from the side. Take the one you believe, and put its number in `shape.blend`. Do this before anything else: no skin saves a skull that is wrong. A blend is a random mix of measured differences. It is nobody. Never tune towards a photograph of a real person.

If they will stand beside others, use `row` before you paint anything. Bald and in clay nobody can hide behind hair: if two of them look like brothers there, they will in the game.

### Step 2: everything at once

```
people/face.sh NAME try
```

`try` writes to `build/faces/try/NAME` and touches nothing that others use. Without it, the parts go to `build/people` and `art/people`, where the body, clothes and hood are fitted to them, and the face to `build/faces/NAME`.

If something is missing or misspelt it says everything at once, before the first step. The steps, for when you change one thing:

| Step | Time | It makes | When to start from here |
|---|---|---|---|
| `shape` | 2 s | the skull, both halves slightly different, eyes, teeth, tongue, all movements | `shape` changed |
| `skin` | 45 s | colour, pores, lines, lips; face and neck | `skin`, or `hair.line` changed |
| `crease` | 2 s | the wrinkles of movement | |
| `hair` | 4 to 15 s | every strand: head, brows, lashes, beard, stubble | `hair`, `beard`, `brows`, `lashes` changed |
| `wet` | 1 s | drops and tracks, running round the hairline and through the beard | |
| `cast` | 2 s | all of it together, glasses on the nose | `wear` changed |
| `rest` | 2 s | the resting face | `rest` changed |
| `pack` | 25 s | the folder of section 1 | `eyes`, `hair.colour`, `gloss`, `root`, `tip` changed |

```
people/face.sh NAME try from=hair      # this step and all after it
people/face.sh NAME try only=pack      # this one
```

If a step stops, the end of its log is shown. The whole log is in `build/faces/tmp/log-NAME/`.

### Step 3: look

```
tools/sandbox.sh open
```

40 seconds to build, then a window with every finished face it finds in `packs/people`, `build/visage`, `build/faces` and `build/faces/try`; of two with the same name, the newer. Your person is in the list at the top right. Nothing has to be written anywhere for that. The app is swapped in only if every face gives a picture, so the last good one always starts.

- Choose a person, and somebody beside them. Two always have the same lens and light: **look at yours beside a finished one, every round.**
- **Talk**: their own lines. "Both faces make every line" lets a person without a voice say somebody else's.
- **Face**: looks, and a slider for each movement, both sides or one.
- **Light**: car at night, driving, dashboard, studio, daylight; the lamp round them; rain on the skin.
- Drag on a face to pull at the skin; beside it to walk round. Scroll to come closer. Shift walks round from anywhere, Option moves the lamp.

The same from the command line, for comparing rounds:

```
A=build/sandbox/People.app/Contents/MacOS/People
$A -shot "$PWD/out.png" -who NAME -beside sam -light seat -round -25 -zoom 2 -still
$A -shot "$PWD/out.png" -who NAME -light studio -round 180 -lamp 150,30
$A -shot "$PWD/out.png" -who NAME -set mouthSmile=.6,cheekSquint=.4
$A -film s.garden "$PWD/out.mp4" -who NAME -beside sam -chorus -size 1280x720
```

`-light` seat, drive, dash, studio, day. `-round` degrees, 0 is the front. `-zoom` 1 whole head, 3 the eyes. Give paths in full. One line played on one person switches to whose line it is; use `-beside` and `-chorus` for a borrowed one.

### Step 4: check, then for good

```
python3 people/face_check.py NAME beside=sam
```

Section 6. When it is right, once without `try`:

```
people/face.sh NAME
```

Then tell whoever makes the body and clothes: hood, collar and the light heads for distance are fitted to `build/people/NAME_head.npz`, `_neck_head.npz` and `_hair.npz`. After that, changing `shape` or the length of hair means that they fit again; `skin`, `eyes`, `brows` and `rest` do not. The game takes the folder from `packs/people/NAME`: copy it there only when everything of that person is ready.

### Pulling at the face, and the sandbox on an iPhone

Skin follows a finger or the mouse and swings back. It needs nothing from you: it works on every face. The person can answer. Put sentences for them in `LINES` in `SandboxPhone/touch.py` and run `python3 SandboxPhone/touch.py`; it asks the voice studio for what is missing and writes `SandboxPhone/touch/NAME/`. Without them they only wince.

```
tools/sandbox_phone.sh mac    # the iPhone's version of the sandbox, on this Mac
tools/sandbox_phone.sh ios    # the one for the phone
```

It takes the finished faces by itself too, but not those in `build/faces/try`.

## 4. The knobs

Everything has a sensible default except `shape.measures`, `skin.skin`, `hair.style` and `hair.line`. Millimetres where nothing else is said.

**`shape`**: `blend` any whole number. `uneven` any whole number: which way the two halves differ. `measures`: millimetres added to the average. And how far from the average the whole head goes:

| Knob | Range | What it does |
|---|---|---|
| `far` | .45 to 1, use .8 | how much people differ. 1 is as much as measured people do; .45 is what you get without it, and a crowd made with .45 is a family. No single difference ever goes past what was measured, so it stays a believable head |
| `age` | 0 to 1: .25 is 45, .6 is 55, .85 is 68, 1 is past 72 | what the years do to the shape: heavy upper lids, bags, hollow temples, the folds beside the nose and mouth, jowls, thinner lips, longer nose, loose neck. It deepens the wrinkles of movement too, and the skin gets its lines, folds and spots to match |
| `full` | -1 gaunt to 1 heavy | cheeks, jaw and under the chin |
| `ears` | 0 to 4 | ears longer by so many mm. With `age` 1 they grow by themselves |
| `apple` | 0 to 1 | the bump in the throat. 0 for most women. Left out it is 1 |

Any one of these five switches the newer way of making a head on. It also fits lids and lips to the face, keeps teeth behind them in every movement, and holds neck and shoulders near the average, because clothes are cut for that. A description without any of them comes out exactly as before, to the last bit.

| Measure | Range | |
|---|---|---|
| `nose_wide`, `nose_long`, `nose_out`, `bridge` | -4 to 8, -3 to 4, -3 to 4, -3 to 3 | |
| `mouth_wide`, `upper_lip`, `lower_lip`, `lip_out`, `philtrum` | -4 to 5, -2 to 4, -2 to 4, -2 to 2, -2 to 3 | below -1.5 the lips start to press into each other |
| `jaw_wide`, `cheek_wide`, `chin_wide`, `chin_long` | -6 to 6, -4 to 4, -3 to 4, -3 to 5 | slim and young: narrow jaw. Heavy: jaw and cheek up |
| `brow_up`, `brow_out`, `eye_wide`, `eye_open` | -3 to 2, -2 to 3, -1.5 to 1.5, -1 to 1 | |

With `far` (or any of the other four) there are more of them, and the ranges are wider, because that is how much people differ: jaw and cheeks -9 to 10, nose -5 to 8.

| Measure | Range | |
|---|---|---|
| `face_long` | -6 to 8 | brow to chin. The first thing one sees from across a street |
| `skull_wide`, `skull_high`, `skull_deep` | -5 to 5 | |
| `eye_apart`, `eye_slant` | -3 to 3, -1 to 3 | slant: outer corner up |
| `nose_tip`, `nose_hump` | -2 to 2, 0 to 3 | tip up; the hump one sees from the side |
| `jaw_low`, `chin_out` | -4 to 4 | the angle of the jaw under the ear; a chin that recedes or juts |
| `brow_ridge` | -4 to 4 | flat and smooth, or heavy over the eyes. Does more than any other for man or woman |
| `cheek_out`, `forehead_back`, `forehead_wide` | -3 to 3 | |

Without `far` you get about three quarters of what you ask: it is weighed against staying a likely face. With it you get nearly all, so ask for what you want. The `shape` log says how much. A measure nobody knows stops with a list of all.

**`skin`**

| Knob | Range | What it does |
|---|---|---|
| `skin` | three numbers, light not screen values | dark `[.16,.087,.056]`, middle `[.30,.17,.11]`, light `[.46,.30,.21]`, very pale `[.60,.41,.31]` |
| `red` | .2 dark skin, .5 light, 1 flushed | blood in nose, cheeks, ears |
| `age` | 0 to 1 | depth of lines, unevenness |
| `lines` | .4 to 1.3 | the same lines, deeper or fainter. `lines` x (.35 + `age`) near .5 is a face of 20 to 35; near 1, sixty. Above 1.2 they look carved |
| `smile_line` | 0 to 1 | only the fold from nose to mouth |
| `freckle` | 0 to 1 | freckles, a few moles |
| `pores` | .5 fine, 1 coarse | |
| `blotch` | .5 to 1 | uneven colour. Never 0: that is wax |
| `tired` | 0 to 1 | bluer, darker skin round the eyes |
| `sallow` | 0 to 1 | no blood round mouth and jaw |
| `dark` | 0, .35 for dark skin | darker lids, brow and under the eyes |
| `lips` | three numbers that multiply the skin's colour | `[.95,.63,.64]` fresh, `[.78,.60,.65]` dark |
| `cracks`, `lip_soft` | 0 to 1 | dry lips; how softly the lip's edge fades |
| `stubble` | 0 to .8 | dots and a cool shade where a beard would be. Add `beard.stubble` for the hairs |
| `old` | 0 to 1 | folds, fine crossed lines on cheeks and neck, age spots, paler skin. It follows `shape.age`; give it only to have it otherwise |
| `hidden`, `thin_nose` | 6, .5 to 1 | how close to the nostril its darkness stays; light through the nose |
| `seed` | whole number | another skin of the same kind |

**`eyes`**: `colour` grey, brown, hazel, dark. `lower` 0 to 1.2: light gathered in the lower half of the iris; pale eyes need it to be read from two metres.

**`hair`**: `style` is `coils` (tight curls, short) or `locks` (straight to wavy, any length).

`line` is where hair begins: angles round the head from the forehead (0) over the temple and ear (about 85) to the nape (180), and the height at each. Copy one and lift the first four numbers for a high forehead. A third number after the two lists, 0 to 1, makes the crown bare and leaves a wreath round the back: `[[angles], [heights], 0.96]`, with the first five heights at 120 or more (see `p05.json`).

| For `locks` | Range | |
|---|---|---|
| `part`, `part_wide`, `part_full`, `part_wander` | side in mm, .6 to 3, 2 to 6, 0 to 1 | person's left is plus. Small `part_wide` and high `part_full` close the parting; low `part_wander` keeps it straight |
| `top`, `side`, `back` | lengths | 70, 30, 34 short; 212, 158, 236 below the shoulder |
| `volume`, `wave`, `length` | 4 to 9, 0 to 5, 40 to 70 | standing off the skull; height and length of the waves |
| `ragged`, `clump` | .55 to .9, .3 dry to .8 wet | uneven ends; locks drawn to points |
| `down`, `line_rough`, `roots`, `root_colour` | 1200 to 1700, 2 to 4, .3 to .95, a dark tone of the hair | the fine hairs at the edge, its unevenness, and the shade of roots on the skin |
| `loose_wide`, `loose_full` | .5 to 1, 0 to 1.5 | single strands stuck to the face |

`colour`: black `[.02,.012,.008]`, dark brown `[.095,.043,.020]`, dark blond `[1,.76,.44]`, grey `[.80,.77,.72]`. Much of the light is lost between strands: give grey and blond lighter than you think (`[.45,.30,.16]` comes out brown). Without `colour` hair is black. `gloss` .3 to .4.

**Grey, white and blond.** Each hair keeps a random share of its colour, which is right for dark hair and wrong for light. Say what it should be:

| Knob | Range | |
|---|---|---|
| `hair.grey` | 0 to 1 | this share of the hairs is light, the others dark. `hair.colour` is then the colour of the light ones. Pepper and salt .45, white .95 |
| `hair.even` | 0 to 1 | how alike all hairs are. Blond and red .55 |
| `beard.grey`, `brows.grey` | 0 to 1 | the same for these. Without them they follow the hair. Brows stay darker for longer |

Really white is `[1.55,1.52,1.45]` with `grey` .98; light grey `[1.25,1.21,1.14]`. Yes, above 1: it makes up for the light lost between the hairs. Give white hair a light `root_colour` like `[.52,.43,.36]`, otherwise the scalp looks shaded, and `roots` .45. Blond is `[1,.67,.34]` with `even` .55.

`root` and `tip` set a strand's thickness in mm by kind: `{"brow": .033}`.

**`beard`**: `{"full": true, "long": 1}`, or `{"stubble": true}`, or leave it out. **`brows`**: `count` 800 to 1100, `mess` .2 to .5, `rise`, `wide`, `long`, `sparse` .6 to .7 (thinner towards the nose). **`lashes`**: `upper` 100 to 130, `lower` 40 to 60, and lengths. **`wear`**: `glasses`; `collar` `"body"` for everybody who will have a body.

**`rest`**: how the face hangs when nothing moves it: `eyeBlink` .15 to .20 and `browDown` .1. Leave it out and they stare. Only lids, brows and cheeks reach the engine; gaze and mouth belong to the voice.

**Recipes.** Younger: `skin.age` .1 to .2, `lines` under 1, narrow jaw, `freckle` up. Older: `shape.age` first, then `skin.age` nearly the same, `lines` 1, `blotch` 1, `lips` paler, `hair.grey`; leave lips and nose alone, the years do that. Heavy: `full` .8, `jaw_wide` 10, `cheek_wide` 7. Gaunt: `full` -.5, `cheek_wide` down. A woman, if nothing else says it: `brow_ridge` -4, `jaw_wide` and `chin_wide` down, `apple` 0, fuller lips, `eye_open` 1. **A crowd**: give every one another face length, nose, jaw, weight, age, skin, hairline and length of hair; two who share three of these look related. Tired: `tired` .75, `eyeBlink` .2, `sallow` .8. Ill: `red` .3, `sallow` 1, pale lips.

**What it cannot do yet:** pale platinum hair (white works, light blond comes out honey), hair combed over a bald crown, a double chin that hangs free, plaits, buns, curls longer than a finger's width, moustache without beard, make-up, scars. Say so before you promise one.

## 5. What went wrong before

Jules on the left as they were first, on the right after these cures. If your picture looks like the left one, it is in this list.

![Before and after](face_mistakes.jpg)

| How it looked | Why | Cure |
|---|---|---|
| Long hair ended in rows of dots | the engine took every strand for 30 mm at most | `reach` in `face.json`; the packer writes it. Only an old engine still does it |
| Hair like a cap with a bare white parting | one density up to the edge, then nothing | `down`, `line_rough`, `part_full`, `root_colour` |
| The parting zigzags like a crack | it wandered as much as a real one, in a narrower gap | `part_wander` .3 |
| A dark wedge like a scratch on the forehead | a lock with hair from both sides of the parting, drawn through the skull | locks keep to their side (done in `waves.py`) |
| Red scratches with wide shadows on the skin | single wet strands treated as thick hair | they are a kind of their own, `loose`, without shadow |
| Skin pink and even as plastic | too much blood, no zones | `red` .5, `sallow`, `tired`, `blotch` |
| Pores like a rash | coarse pores in light skin | `pores` .55 |
| Drops looked like moles | dark rim and too little light through them | brighter drops (done in the engine). Judge them in the car light |
| Brows a scribble with black cut ends | too thick, all equally dense | `root.brow` .033, `mess` .2, `sparse` .7 |
| Lips dry, with a drawn outline | lip colour too grey, edge too hard | `lips`, `cracks`, `lip_soft` |
| Dark smudge under the nostrils | the inside's darkness leaked out | `hidden` 6 |
| They stare | lids stood as wide as in the measured average | `rest` |
| Pale eyes dark from two metres | the light through the clear front was missing | `eyes.lower` |
| Halfway through a blink a black dot on the lid | the eye's clear front stood out further than the lid | the engine lays the lid over the eye (`eyeGap` in `Face.metal`) |
| Grey hair looked dark brown, white hair dark grey | the colour was right for one hair, not for many, and most hairs keep only a tenth of it | `hair.grey` or `hair.even`, and a colour above 1 for white |
| Ten strangers looked like one family | every head stayed close to the average | `shape.far` .8, and `row` before painting |
| An old person looked thirty with lines drawn on | the skull under the lines was young | `shape.age` |
| A jaw like a wooden puppet's | folds beside the mouth cut too sharp and joined to its corners | wider, shallower folds (done in `years.py`). If `age` 1 with `full` under -.5 looks carved, take less of one |
| A dark red patch under the lower lip, or only when the jaw drops | the inside of the mouth came through a flat chin | done in `meet()` in `facekit.py`, for every description with `far`. If you see it, add the movement that shows it to its list |
| White specks along the jaw of a young blond | light stubble catches the light | leave `beard` out, `skin.stubble` .2 is enough |
| Lines like cuts with a knife | `lines` x (.35 + `age`) was 1.7 | keep it near 1 |
| Skin patches on the bust's white shirt | the shoulders of a broad blend come through | `collar: "body"`. A sliver in an extreme stretch remains on the bust only |

### A black gap inside the collar

In the game a black ring stood between neck and coat. The neck was cut to fit the shirt of the bust, which sits higher than real clothes. Set `wear.collar` to `"body"`: the neck then reaches 60 mm further down, and shade from the bust's shirt is not painted on it. The bust in the sandbox still shows only its own part of the neck (`bust` in `face.json`). If you see the gap, look there first; if the neck comes through a collar instead, the clothes have to be fitted again.

### Things that vanish after a face is drawn in the city

`FaceModel.solids` and `clear` leave their own data in vertex buffer 2. The city reads that slot as "this is the mirror", so whatever is drawn next disappears. After drawing a face in the city, put it back: `var no: UInt32 = 0; e.setVertexBytes(&no, length: 4, index: 2)`.

### Mistakes of the maker, not of the face

- The sandbox says "with the engine as it last worked": your change in the engine did not compile, and you are looking at the old one. `grep error: build/sandbox/work/swift.log`.
- Change one thing at a time, keep the last picture, and compare in the same light.
- Judge in the car light and in the studio, never only close-up: the player sees them from half a metre in the dark, or two metres in the street.
- `skip=maps` of `people_export/face.py` leaves the list of pictures empty: such a folder draws a black face. It is for tests only.

## 6. Checks before the game

`python3 people/face_check.py NAME beside=sam` takes about a minute. It writes three sheets to `build/faces/check/NAME/` and tests the mouth on every recorded line. It must end with "the mouth passes": lips that meet for m, b and p without going more than 4 mm through each other, and that open and close with the other face's.

Then look, beside a finished person:

1. `views.png`: from the front, the side and **behind** (in the street the player walks behind people). No bald spot, no hair through ears or eyes, no scalp that shines through, ears free of the skull. In daylight nothing should look painted.
2. `lids.png`: eight positions of the lids. No dot on a lid, no gap at a full blink, lashes that stay on the lid.
3. `moves.png`: a smile lifts the cheeks and wrinkles the eyes; raised brows fold the forehead; teeth stay behind the lips; the tongue is inside.
4. A film of a line, sound on (`-film`, with `-chorus` for a borrowed voice). Watch it at quarter speed in the sandbox as well.
5. "As on an older iPhone" in the Light panel: still the same person.
6. Cover the other half of the picture. Is it a photograph? Then cover yours. The two must belong in the same film.
7. It is nobody. If a face reminds you of somebody real, take another `blend`.

A picture from the Mac says nothing about heat or speed on a phone. Say plainly if it was not tried on a real iPhone.
