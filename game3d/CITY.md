# The city

The open world. One small harbour city, driven and walked, always night, always raining. The Marlow stands in it at 0, 0. Every later story happens somewhere in these streets, so nothing here belongs to one story only.

Read this, `ROOMS.md` (rules and standard), `blender/kit.py`, `blender/city.py`, and `CLAUDE.md` at the project root before building. The bar is the approved exterior, `films/look/renders/marlow_front_4k_v2.png`. "Is that a photograph?" from a car at 40 km/h, from the pavement at 1.6 m, and from the hill.

## The plan
`city/plan.png` is the map; `city/plan.json` is the truth (made by `city/plan.py`, roads and kerbs by `city/ground.py`). Metres, Z up, +Y is north, the sea is south and east. Road surface z 0, pavements and lots z 0.16 (`G`); north of y 243 the ground climbs, ask `height(x, y)`. Traffic keeps right. American-style city: dollars, fire hydrants, yellow centre lines, zebra crossings. English spelling of "Harbour". The city has no name; districts do.

| Block | What it is |
|---|---|
| marlow | Theatre Row. The approved theatre and its row stand here already |
| terrace, flatiron | Passage Terrace; the wedge-shaped Flatiron with a clock |
| quay, ferry, market, mole, cannery_quay | the waterfront: Maya's quay, the ferry pier and terminal, the fish quay, the mole and its lighthouse, the cannery's wharf |
| bellrow, arcade | Bell Street market: shops, a diner, the covered arcade |
| gusset, millrow, print | old brick: the Gusset's tight corner bar, Mill Row lofts, the printworks |
| station, tv | the bus station with its clock; Harbor TV with its mast and red lamps |
| cannery, westbank, depot, gasworks | the industrial west across the canal bridges |
| hospital, park, hotel, crescent | St Brannoc's; the gardens with a bandstand; the Meridian Hotel; a curved terrace of tall houses |
| coastrow, seaview, cliffs | seafront hotels and houses, a closed-up funfair front, the cliff road |
| hill, beyond | the reservoir and its road; Signal Hill, the transmitter and the lookout over everything |

## How a block is drawn
A block is baked like a room: one 4096 light sheet, real bounced light, then streamed in as the player comes near. The bake sees the neighbours too, so their light falls on your walls.

- `block(name)` lays roads, paint, kerbs, paving, street lamps (post and light), drains, signals, the sky and the moon. You build on the lots and dress the pavements. **Cover every lot completely**: buildings, yards, alleys, all with a floor at z 0.16. No holes, nothing over the kerb line except awnings and signs above 2.6 m.
- `for f in fronts("bell"): with f.at(s): ...` puts you on the building line: x to the right, -Y toward the street.
- `with near(60): ...` for fine work, drawn only within so many metres. The shell (walls, roofs, big shapes, window panes, signs) has none and must look right without the fine work.
- `room_pane(...)` behind glass gives a lit room with real depth. About one home window in four is lit, fewer on upper floors, offices mostly dark, curtains and blinds varied.
- `thing(name, x, y, z, yaw, paint)` parks a finished vehicle. `loose(kind, x, y)` marks a light object that can be knocked flying.
- Backs count: every facade that can be seen from a road, a yard you can walk into, or the hill needs finishing. Roofs are seen from the hill: tar, slates, tanks, vents, chimneys, parapets.
- Light: sodium orange over the big roads, warm lanterns on Harbour, Lantern and Bell Streets, cold tubes in yards and depots, coloured signs doing the painting. Wet ground doubles all of it. Every light has a lamp. Leave dark places between. Emitters: `glow()`, plus `light()` where a glow alone would be noisy, all in layer "night".

## Budgets
- 260,000 triangles a block, of which at most 90,000 without `near()`. Few materials: 40 at most a block, shared by name across the city so the game loads each once. Use the names in `facade.py`, `shops.py`, `street.py`; do not make a near-copy.
- Pictures (signs, posters): one sheet a block, `art/city_NAME.png`, 2048 at most, used through `mat(image=...)`; shared ones live in the shop kit's sheets.
- Repeated parts share one mesh (`put(mesh, ...)`); vary them by which, where, colour and age.

## Kits
| File | Holds |
|---|---|
| `blender/facade.py` | buildings: walls, windows, doors, cornices, balconies, fire escapes, roofs and what stands on them |
| `blender/shops.py` | shopfronts, signs, neon, awnings, posters, interiors for the big windows |
| `blender/street.py` | lamps, signals, street names, hydrants, benches, bins, bollards, railings, shelters, kiosks, trees, drains |
| `things/*.py` with `blender/thing.py` | vehicles and loose things |

A shop bay is an opening from the floor (z 0 in the building's own frame) to 3.75 m, between piers. `facade` leaves it open, with the wall ending cleanly at y 0..0.30. `shops` fills it: glass at y 0.25, stall riser and pilasters within y 0..0.30, nothing forward of y -0.35 but signs, awnings and lamps. Storeys: ground 4.0 m, others 3.3 m.

## Vehicles
`things/NAME.py`, built with `blender/thing.py`. Origin on the ground under the middle, nose toward -Y, left-hand drive. Parts that move are named with `part()`. `Body paint` is the one material whose colour the game changes. Nothing real: no real make, badge, or shape that could be mistaken for one.

## Standard and rules
As in `ROOMS.md`: look at your pictures after every change, many rounds; no perfect edges; no repeated copies side by side without variation; nothing floating or cutting through. No real brands, no spoilers, no people with readable faces, no names of AI models or of the user. Edit only your own files. One Blender at a time per builder. No downloads, installs or git. Stop only processes you started.

## Working on a block
Write `city/blocks/NAME.py`:

    import sys; from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
    from city import *          # block, fronts, at, near, box, mat, glass, glow, light, tube, put, thing, loose, deck, sound, spot, shot, finish ...
    import facade as F, shops, street as S
    b = block("NAME")           # b["lot"], b["fronts"], b["box"], b["poly"], b["pavement"], b["road"]; outlines are lists of [x, y]
    ...
    finish()

- Look: `AROUND=1 SAVE=0 SHOT=a,b RES=1600 SAMPLES=48 Blender -b --factory-startup -P city/blocks/NAME.py` renders the views you defined with `shot(name, eye, aim, lens)`. Real eyes: 1.6 m on the pavement, 1.3 m in the road (a car) with a 24 mm lens, and from above for gaps. Blender is `/Applications/Blender.app/Contents/MacOS/Blender`.
- Save and check: `tools/block.sh -m NAME` (writes `build/city/NAME/scene.blend`, which your neighbours' `AROUND=1` then shows). Bake: `SAMPLES=64 tools/block.sh -b NAME`; bakes queue for the graphics chip, so bake a block only when it is right, and at most twice. The final bakes are done centrally.
- Live, after baking: `tools/harness.sh` once, then `build/harness packs/marlow build/mac.metallib OUT.png 1600 740 city=packs/city eye=x,y,z look=x,y,z fov=60` shows the real game's picture. Neighbours may still be plain stand-in houses.
- Budget check: the `ROOM` line and `F.COUNT`; count triangles by reach yourself. No reach at all: 90,000 at most. In all 260,000. Materials 40 at most (the kits' own names count): choose 3 or 4 wall materials and 4 to 6 kinds of shop a block.
- Party walls: `left=False/right=False` or the neighbour's height, `back=False` only when nothing can see it. The Marlow's own row, kerb and lamps already stand in block marlow (`marlow.stand()` shows them; never save them).
- Vehicles to park with `thing()`: sedan, hatch, coupe, estate, taxi, van, pickup, lorry, bus, police. 14,000 triangles each at most and all of them share one mesh, so they are cheap to repeat; vary `paint`. Park in the bay beside the kerb: centre of the car 1.05 m out from the kerb line, nose with the traffic (traffic keeps right), only on roads whose plan has parking bays (`PLAN["edges"]`, width 11.5 or more and lanes 1), never within 8 m of a crossroads or a zebra, never in a bus stop (`PLAN["stops"]`), a few centimetres and a degree or two of variation. If a road is narrower, park in yards instead. If a vehicle folder has no `parked.blend` yet, use another.
- Trees on pavements need `wall=`. `cables` go outside `at()`. Statue: only where your brief says so. Walkers need a clear 1.6 m along every pavement.
- `deck(points)` makes a pier or landing stage walkable. Water is at z -1.7: quay walls go down to -3.
- `sound(id, (x, y, z), name, volume)`: a point sound that plays when near. Names: see `Engine/sounds.json`.
- Things a later detective story could use are welcome and cheap: a phone box, a half-open gate, a bricked-up door, a boarded window, a number on a wall. Nothing that explains itself.
- Shared kits, `city.py`, `plan.py` and other people's blocks are read-only. If a kit has a fault, work round it in your own file and name it in your report.
- Rendering is shared by about eleven builders: keep test pictures at 1600 wide and 48 samples or fewer until the last round.
- The baker keeps what can be seen from any road, pavement, yard, alley, arcade or `deck()` a person can walk to (it walks there itself, from the pavement, one metre at a time; glass and anything solid at 0.6 or 1.3 m stops it). No `node()` names, no `meta["yards"]` are needed for that. The bake log says how many square metres of yard it reached.
