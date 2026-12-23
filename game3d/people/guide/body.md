# Bodies: from a description to somebody who walks past in the rain

You write one small file about a person. One command makes the body, lets the clothes fall on it, puts head and hands on, and packs everything for the game. No code has to be changed for a new person.

## 1. What you get at the end

![Ten strangers from ten descriptions: 68, 55, 30, 35, 72, 45, 18, 27, 42 and 24 years old, from the front, the side and behind](body.jpg)

Somebody who walks and stands in the wet street, in one of five coats, three kinds of trousers and three kinds of shoes, with a hood up, a hat, a bag or an umbrella, drawn by `Engine/Jules.swift` and `Engine/Jules.metal` (the names are those of the first person made this way; they draw everybody). In `packs/people/walkers`:

| File | Size | What it is |
|---|---|---|
| `NAME.json` | 4 KB | what is where in the next one, and this person's colours, size, stride and pace |
| `NAME.bin` | 14 MB plain, 40 MB fine | the cloth in every picture of the movement, head, hands and boots on nine bones, hair, four versions for distance |
| `NAME_skin-*.ktx`, `NAME_neck-*.ktx` | 2 MB plain, 9 MB fine | the skin |
| `parka-*`, `jeans-*`, `hand_*`, `eye_*` | 47 MB together | shared by everybody, made once |
| `blouson-*`, `wool-*`, `hoodie-*`, `chinos-*`, `suit-*` | 5 MB each | the other cloths, shared too |

"Fine" is for somebody the player looks at for a long time. "Plain" is for passers-by. Both come out of the same steps.

| | fine | plain |
|---|---|---|
| triangles within 7 m, 18 m, 38 m, beyond | 127,000 / 16,000 / 8,400 / 1,600 | 77,000 to 113,000 / 14,000 to 22,000 / 8,000 to 12,000 / 1,500 to 3,500; bag, hat and umbrella are the difference |
| pictures of the walk and of standing | 48 and 24 | 32 and 12 |
| cloth cut every | 4.8 mm, sent every 8 mm | 8.5 mm, sent every 12.5 mm |
| hairs | 20,000 | 9,000 |

## 2. What you need before you start

- Blender 5.3 in the Applications folder, Xcode's command line tools (`clang`, `TextureConverter`), and Python with numpy, scipy and Pillow. Scripts use `/opt/miniconda3/bin/python3`; set `PYTHON=` for another one.
- The three approved sources under Credits in [PEOPLE.md](../../PEOPLE.md), unpacked in `scans/people`. They are not in git.
- A head: [face.md](face.md). `body.sh` makes it if it is not there.

Shared by everybody, made once, never again:

| File | Made by |
|---|---|
| `build/people/bodies.npz`, the measured body everybody is bent from | `people/bodies.py`, from the download named in PEOPLE.md |
| `build/people/{boots,trainers,shoes}.npz` | `people/boots.py`; `body.sh` does it if one is missing |
| `art/people/{parka,blouson,wool,hoodie,jeans,chinos,suit}_*.png`: colour, shine and height of the cloth, wet | `people/coat_paint.py CLOTH`; `body.sh` does it if one is missing |
| `build/people/hand_{hero,jules,sam}.npz`, three pairs of hands | [hands.md](hands.md) |
| the paper patterns of the clothes | `people/cloth/_j_cut.py` |
| hats, umbrella and bags | `people/worn.py`, fitted to each person while packing |

## 3. The steps

**Describe them.** Copy the file of whoever is nearest from `people/cast` to `people/cast/NAME.json` (small letters, no spaces) and change `"body"`. Everything left out gets a sensible value; `PLAIN` in `people/describe.py` lists them all. This is enough:

```json
"body": {
 "tall": 1.73,
 "walk": {"Neutral": 0.8, "Depressed": 0.2},
 "stoop": {"mid": 1, "chest": 2, "neck": 3, "head": 0},
 "coat": "blouson", "hat": "cap",
 "dye": {"coat": [0.075, 0.075, 0.078], "trousers": [0.018, 0.020, 0.026], "shirt": [0.12, 0.045, 0.035]},
 "build": {"wide": 1.0, "arm": 0, "leg": 0, "trunk": 0, "deep": 0, "belly": 0.045, "roomy": 1.06}
}
```

**Make them.**

```
people/body.sh NAME
```

| Step | Plain | Fine | What it does | Should say |
|---|---|---|---|---|
| `neck` | 1 s | 1 s | lets the T-shirt's band fall round the neck and writes that ring down; the head is made to end in it | `ring ... m across` |
| `head` | 85 s | 85 s | `people/face.sh`, only if there is no head yet | |
| `walk` | 1 s | 2 s | one double step out of recorded walks, closed to a loop, and some seconds of standing | loop jump under 15 mm; legs too short 0.0 mm |
| `fall` | 90 s | 165 s | T-shirt, trousers and coat fall on the moving body, twice: walking and standing | `loop closes to within`: middle number under 30 mm. That rest is faded out over the last third of the loop |
| `dress` | 21 to 40 s | 48 s | head, hair, hands, shoes, buttons, snaps and cords onto the moments that are looked at | |
| `thin` | 5 s | 6 s | lighter copies of head, hands and boots, in Blender | |
| `pack` | 19 s | 48 s | shade, hair, versions for distance, colours, and the files for the game | triangles, size, metres a round goes |

About three and a half minutes for a new plain person. What each step printed is in `build/people/tmp/log-NAME`.

After a change, do not start from the beginning: `people/body.sh NAME from=fall`, or `only=pack`.

| You changed | Start |
|---|---|
| `dye`, `tall`, `bag` or `backpack` | `only=pack` |
| `hat` | `from=dress`: the hair is pressed flat under it |
| `coat`, `trousers`, `shoes`, `hood`, `umbrella` | `from=walk` |
| `hands`, or the head with `people/face.sh` | `from=dress`. The pack refuses if the head is newer than the clothes |
| `walk`, `stand`, `stoop`, `weight`, `pockets`, `walk_pockets` | `from=walk` |
| `build`, `cloth` | `only=neck` with a new ring (below), then the head's `shape`, then `from=walk` |

The ring is not written twice, because head and clothes are both fitted to it. If the build changed, run `python3 people/cloth/ring.py NAME again`, and `people/face.sh NAME from=shape` after it.

**Look at them.**

```
people/app.sh build          # the test drive with your changes, 45 s
people/look.sh NAME          # front, sides and back in the street -> build/people/shots/look_NAME.png
```

To try something without touching the game's own pack, copy `packs` somewhere (`cp -Rc` takes no room) and put `PACKS=folder` before `body.sh`, `look.sh` or `app.sh`.

**In the game.** Nothing to add. The engine reads every `.json` in `packs/people/walkers`. The person the player walks as is named in `Engine/City.swift`; all others are strangers and are dealt out to the walkers of the street by number (`Jules.stranger`), sometimes in another stranger's coat colour, so that ten people look like more.

## 4. The knobs

What they wear. A word that does not exist stops `body.sh` with the list of those that do.

| Knob | One of | |
|---|---|---|
| `coat` | `parka`, `blouson`, `wool`, `hoodie`, `overshirt` (Sam's: an open collar folded over, snaps, no hood) | waxed parka to the thigh; short waxed jacket with a zip and a ribbed hem; long wool coat with five buttons, a vent and the collar up; heavy cotton with zip, cords and ribs |
| `hood` | `down`, `up` | only parka and hoodie have one. It pours: most people would have it up. Not together with a hat |
| `trousers` | `jeans`, `chinos`, `suit` | |
| `shoes` | `boots`, `trainers`, `shoes` | |
| `hat` | none, `beanie`, `cap`, `flatcap` | cut to their head and hair |
| `carry` | none, `bag`, `backpack`, `umbrella` | the bag hangs across the back on a strap that presses into the coat; the umbrella is held in the right hand, on the move and standing |

The rest.

| Knob | Range | What it does |
|---|---|---|
| `tall` | 1.55 to 1.90 m | the whole person bigger or smaller, stride included. Everybody is dressed at 1.75 m, so this costs nothing. The head grows with it; outside the range that shows |
| `cloth` | `plain`, `fine` | see section 1 |
| `hands` | `hero`, `jules`, `sam` | whose pair. The skin's colour follows the face by itself |
| `walk` | shares that add up to 1 | `Neutral` .93 m/s, `Rushed` 2.13, `Depressed` .65, `HandsInPockets` 1.03, `OnPhoneLeft`, `OnPhoneRight`. `Old` does not work: at .23 m/s it is a shuffle, and in the street it would run |
| `stand` | the same | without `Rushed` |
| pace | comes from `walk` | nobody sets it: the pack writes down how fast the recorded steps go (`pace`), and in the street they walk that fast or up to a quarter faster. Old: .7 m/s, young and in a hurry: 1.3 |
| `stoop` | -5 to 6 degrees each | `mid`, `chest`, `neck` bend forward, `head` lifts the look again. Minus stands straighter. Old: 4, 5, 5, -3 |
| `pockets` | wrist and elbow of each hand, metres, or `null` | where the hands are when they stand. `null` lets them hang. Keep left and right a little different |
| `walk_pockets` | `true` | hands in the pockets on the move too. Mix in `HandsInPockets` |
| `weight` | see `jules.json` | on one leg: which, how far the hip goes over, how the other foot stands |
| `dye` | three numbers, light, not screen values | `coat`, `trousers`, `shirt`, `shoes`, `hat`, `bag`, `backpack`, `umbrella`; what is left out keeps the colour it was painted. Black .016, dark .03, middle .08, light .18. Wet cloth is dark; above .2 it looks dry. Neon makes reds louder: a dark red coat is .055, .012, .016 |

`build`, all relative to the measured body:

| Knob | Range | |
|---|---|---|
| `wide` | .93 to 1.03 | shoulders and hips |
| `arm`, `leg`, `trunk` | -.04 heavier, 0 as measured, .15 very slim | how far the flesh goes in towards the bone |
| `waist` | 0 to .05 | the waist further in |
| `deep` | 0 to .055 | flatter from front to back |
| `belly` | 0 to .05 m | how far it stands out |
| `roomy` | 1 to 1.08 | wider paper for somebody heavier. The pictures of the cloth still fit |

**Recipes.** Old: `stoop` up, `Depressed` half or more, `tall` 3 cm less. Heavy: `belly` .045, `roomy` 1.06, `arm` and `trunk` 0. In a hurry: half `Rushed`. Young and thin: `arm` .15, `leg` .11, `wide` .93.

**Why pictures and not bones for the cloth.** Bones bend a coat like rubber. Here the cloth has really fallen, and the engine goes smoothly from one picture to the next. How far the parka is from where it really fell, between the pictures, for a quick walk: with 48 pictures 0.3 mm in the middle and under 3 mm for 99 of 100 points; with 24 it is 0.8 and 6 mm, with 16 1.3 and 11 mm. So whoever the player walks behind all the time gets 48. For a slower stranger 32 give under 1.5 mm for 99 of 100.

**Hair in the street** takes its colour from the head's description: `hair.colour`, `hair.grey`, `hair.even`, `beard.grey`, `brows.grey` ([face.md](face.md)). Brows are drawn as hairs only within 14 m and a beard within 5, and are also laid into the skin as shade, because from three metres single hairs look like dirt.

**What it costs.** On an Apple silicon Mac, a picture of 1170 x 2532, against the same picture without people, middle of 37 pictures. No iPhone has been measured.

| | milliseconds |
|---|---|
| the fine person, 3 m in front of the eye | 0.38 |
| and one plain one 1 m further on | 0.66 |
| four plain ones | 1.2 |
| ten | 1.3 |
| twenty | 1.4 |

Four cost nearly as much as twenty because those in front hide the others, and those further off are drawn with a tenth of the triangles. Each plain person takes 12 to 17 MB of memory and as much on disk, and each cloth 5 MB once. They are read when the city first asks for one; a small phone reads only four of them.

**In a car.** `people/body.sh NAME only=sit` (or the word `sit` after the name the first time) puts somebody already made into a seat: once with both hands on the wheel, once as a passenger with the hands in the lap. It takes about a minute. Their coat falls on them there; umbrella and bag are left out. `packs/people/riders/NAME.json` and `.bin` come to 1.2 MB, or 2.9 MB with a hood up, because the hair is laid again under the hood. Head, hat and hair come from the walker's own file, so pack again (`only=sit`) after `body.sh` has packed a new head.

The engine deals the people in that folder out to the traffic by the car's number. `cabins` in `Engine/Jules.swift` says for each kind of car where the seat, the wheel and the roof are; a new kind of car needs a line there, or it keeps the dark shape as its driver. The seat goes down until hat or hood fits under the roof, and whoever is still too tall for a car is not put in it. Look at them without their cars first, then through the glass:

```
people/app.sh OUT 760 700 stand=-95.6,387.1 turn=150 jam=1 brake=1 bare=1 who=NAME nobody=1 for=14 every=7 lookin=1 round=40 near=2.5 wide=36
people/app.sh OUT 760 700 cars=1 make=sedan round=62 near=2.7 high=1.3 aim=1.06 wide=32
```

**In memory.** The files are large, but the game does not hold them whole. Everybody in `packs/people/walkers` is kept light: the coarser versions, the first hairs and small pictures, about 5 MB each with the car seat, taken out of the same files by the engine. Whoever comes within 12 m (6 m in a car) is read whole and let go three seconds after they have gone; that is 14 to 30 MB for as long as they are near. `Means.size` decides how many may be whole at once: ten on foot and eight in cars, five and four, or three and two. Nothing has to be packed for this. `report=1` in the test drive says who is read and what it costs, and `-pretend 2400` at the end of the line plays a phone that gives the game 2400 MB.

**Wetness** is not made here. The painted cloth holds where water runs, and the engine wets it with the rain: runs, beads, drops from the hem.

**What it cannot do yet:** skirts, scarves, gloves, coats worn open; children; a woman's measured figure (all come from one body, and a coat hides it); sitting anywhere but in a car, and stairs; an umbrella that is folded, or that keeps the rain off whoever is under it. Say so before you promise one.

**A new coat.** Write its measures as a function in `people/cloth/_j_cut.py` beside `blouson()` and add it to `COATS`; its weight and stiffness in `people/cloth/_j_drape.py`; its colour and weave in `CLOTH` in `people/coat_paint.py`; its name in `WEAR` in `people/describe.py`. Whether it shines like wax or is dull like wool stands in `kinds` in `people/send.py`. The engine needs nothing.

## 5. What went wrong before

| How it looked | Why | Cure |
|---|---|---|
| Feet skated | the recorded stride is not what the boots do | the pack measures the stride from the planted boots; the engine holds a planted boot in its place (`plant` in `Engine/Jules.swift`) |
| Boots hovered 26 mm, or never counted as standing | the ankle was held, and the floor's height was a guess | the ball of the foot is held, and `floor` is measured and packed |
| The hood leaned left when walking and right when standing | it fell as it liked | threads hold the rim's corners even while it falls (`centred` in `_j_drape.py`) |
| Holes in the hood | cloth met itself only after hanging, and was already through | contact with itself from the first step |
| The coat rode up over the hands | fine cloth caught on the fingers in the pocket pose | pocket poses always fall at 8.5 mm |
| Sleeves pulled the whole coat up | hands pushed the coat from below | no contact between hands and coat |
| Arms like the handles of a jug | both elbows the same distance out | uneven `pockets`; keep the elbow's first number under .5 |
| The coat's back came through the hood | they fell a hair apart and are sent coarser | the pack moves the back behind the hood; the log says how far, under 15 mm |
| Bare nape, or hair inside the neck | hair was laid on another neck than the one drawn | the pack lifts it out of the skin that is drawn |
| T-shirt with skin through it at the collar | two surfaces in the same place | what lies under the shirt is coloured like the shirt |
| Dye had no effect | a second thing in the script had the same name | cured; if a colour does not arrive, look for `"dye"` in `NAME.json` |
| Hair like a bald patch, or hair beside the head | the head was made again, and only `pack` was run | `from=dress`; the pack now refuses |
| An old man scurried | short steps at the speed the city gives everybody | everybody walks at their own pace (`Jules.pace`) |
| Beard and brows like flies on the face | hairs thinner than a dot of the screen | they are shade in the skin from further off (`bearded` in `people/send.py`) |
| White hair black | each hair kept only a random share of its colour | `hair.grey` and `hair.even` reach the street too |
| Ten strangers cost as much as the rest of the street | brows, lashes and beards were drawn whole at any distance | they thin out with distance, like the hair |
| Somebody was never seen in the street | one number in their `.json` was no number, and the engine leaves such a file out without a word | the pack now refuses to write it; `people/look.sh NAME` shows somebody else if they were not read |
| A step failed and the next went on | in zsh, a function called inside `if` runs on after an error | chain commands with `&&` inside the steps of `body.sh` |
| `body.sh` stopped with "unmatched quote" | it was changed while it ran; zsh reads a script as it goes | do not edit a script that is running |
| The game stopped as soon as somebody without a parka came by | parts without a picture borrowed the parka's, and it was not loaded | cured in `Engine/Jules.swift`; packs with other coats need that version |
| Pale faces white and flat, without a nose or a mouth | the light head took the street's light evenly from all round | skin gets less of that and more from the lamps, and the brightest skin is held in (`julesFragment`) |
| Breath like a lamp in front of the face | four clouds, the same every time, glued to the walker | small, uneven, left behind in the air (`gather` in `Engine/Rain.swift`) |
| The strap of a bag vanished into the coat | it was a straight ribbon over folds | it lies on whatever of the coat stands highest under it |
| A driver's face came through the side of the hood | the head turned and the hood stayed | a hood that is up turns with the head (`up` in `people/sit.py`) |
| Heads through the roof of a car | hats and hoods were not measured | `crown` in the rider's file, and the roof's height in `cabins` |
| Everything drawn after a finished face vanished | the face leaves its own data in vertex buffer 2 | see [face.md](face.md) |
| One stiff piece of hair cost more than the coat | each hair was lit at each dot | light is worked out along the hair; far away fewer, thicker hairs are drawn |
| A white scrap on the outside of an open collar | the T-shirt is pushed inside the nearest coat, and the inside of a folded collar looks outward | the collar is left out of that (`flap` in `people/send.py`) |
| Bare skin at the nape under an open collar | the coat lies closer there than the neck does | the light neck has no back below the collar (`gone` in `people/send.py`), nor has the finished one (`high` in `Engine/Face.swift`) |
| Dark skin pale and black hair ginger under a street lamp | near a lamp a face got many times the light it can show | `most` in `Engine/Face.swift` limits it, for his hands too |

## 6. Checks before the game

1. `build/people/tmp/log-NAME/walk.log`: both feet never more than 1 mm off the ground, loop jump under 15 mm.
2. `fall.log`: the loop closes (section 3); no line says a garment stopped.
3. `people/look.sh NAME`: from behind first, since that is how strangers are mostly seen. No skin through the cloth, no hole in the hood, hair on the head and not in it, hands at the end of the sleeves.
4. Watch them move, not only stand. This follows one walker, thirty pictures a second; lay every third side by side. The boot that is down stays on its flagstone.
   `people/app.sh OUT 500 860 stand=0,8 folk=1 who=NAME follow=3 round=90 near=2.6 every=0.0333 for=1.7`
   (`follow` is which walker of the street; if something stands in the way, take another number.)
5. `tools/check.sh` and one tour, as for every change to the pack.
6. What it costs: `cost=40` instead of `folk=1` prints milliseconds with and without the people; `crowd=10` puts ten strangers right in front of the eye.
