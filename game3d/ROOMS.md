# Building a room

One Python file per room in `rooms/`. It models everything in code, names what can be touched, and ends with `finish()`. `rooms/lobby.py` is the finished example: read it, `blender/kit.py` and `blender/deco.py` before starting. `DESIGN.md` has the floor plan, the story and the tone. `CLAUDE.md` at the project root has the modelling standard. All three are binding.

```bash
SHOT=enter,dark RES=1280 SAMPLES=64 /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P rooms/NAME.py > build/NAME.log 2>&1
```
Writes `build/NAME/scene.blend`, `meta.json` and the named shots as PNG. `SAVE=0` skips saving the scene while you try things.

## What the game can draw
- `mat()` for nearly everything: a scan laid in metres, plus dirt, wear and stains. `color` is what the surface averages to, linear. Give each real substance one material and reuse it. Under 60 materials a room.
- `glow()` for anything that shines, in a named layer. `glass()` for thin glass. `panel()` with `mat(image=...)` for pictures, signs and pages: its picture fills the panel. `unique()` only for a hero object that truly needs a hand-made `Graph` shader.
- Never use hair, particles, volumes, or displacement. Model it or leave it out.
- Scanned models come in with `place(name, loc, turn, scale)`. Keep `wet=0` indoors. Only for things nobody studies.
- No text as geometry beyond a few big letters. Paint signs in `blender/art.py`-style with your own file `blender/art_NAME.py`, output to `art/NAME_*.png`, up to 2048 px, and look at them.

## Budget
At most 350,000 triangles a room (auditorium 600,000), counted by the `ROOM` line (faces; quads count double). Spend them where the player stands close. Small far things need few sides: `lathe(..., sides=12)`, `tube(res=2)`.

## Light
Layers fade separately. The first, `night`, is all that is left when the power fails: moon, street, exit signs, screens on batteries. Make it readable: about a tenth of the lit room, with one thing for the eye to walk toward. Every lit shape needs a real lamp in it. One warm source, one cold, deep shade between. Beautiful first, frightening second, never flat, never black.

## Things the player uses
`use(id, center, size, label, reach, record)`: label is what a thumb would call it. `record` is the id of the story record it opens (see `src/story`). `door(...)`, `slide(...)` for things that open, `node(...)` with `use(..., node=, lift=True)` for things that lift into the hand; those must be fully modelled, back and underside included. `walk()` for every floor, with its sound: terrazzo, carpet, boards, metal, tile, wet_pavement. `spot()` for where the story puts the player. `sound()` for what hums or drips. `probe()` for two to four places reflections are taken from, each with the box of walls round it.

## Standard
Look at the pictures with the Read tool after every change, from where a person 1.6 m tall would stand, and from 40 cm away for anything touchable. Compare with the approved exterior (`films/look/renders/marlow_front_4k_v2.png`), the lobby shots in `build/lobby`, and the paintings in `assets/`. Ask: is that a photograph? Fix floating parts, parts that cut through each other, bare walls, clean edges, repeated copies, and anything that looks like a box. Expect eight or more rounds. A room tells its story with nobody in it.

## Rules
- No people, no bodies, no blood. Never Ruth's face. Jules is a woman, she/her. Nothing in a room gives away a later clue: check the record's `unlock`. No real brands.
- Edit only your own `rooms/` file(s), your own `blender/art_NAME.py`, `art/NAME_*` and `scans/own_*` you create. If kit or deco lacks something, write it in your room file and mention it.
- One Blender at a time per builder: others share the graphics chip. No downloads, no installs, no git commands. Stop only processes you started.
- No names of AI models or of the user in any file.
