# Still Logged In

## Modelling: make it ourselves, and make it better
You are an expert Blender modeller. Don't be scared to create assets that beat what can be found online. The approved Marlow exterior was modelled in code (`films/look/marlow_front.py`) and it is the bar.

- **Model by hand** anything the story touches, anything the player sees up close, and anything that gives a place its character: phones, keys, the projector, the photo booth, seats, doors, the board, the lectern, the tin, the cat. Do not settle for a generic download there.
- **Use scans** (Poly Haven, CC0, in `films/look/scans` and `game3d/scans`) for raw surfaces and for background clutter nobody inspects. If a scanned prop is weaker than the scene around it, replace it with our own.
- Work from how the real object is made: seams, screws, folded edges, bevels, thickness, wear where hands go, dirt where they don't. No perfect edges, no repeated copies without variation, no floating or intersecting parts.
- Render it, look at the picture, and fix what looks wrong. Several rounds. Compare it with the approved exterior and the reference pictures in `assets/`. "Good for a game" is not the standard; "is that a photograph?" is.

## The game now
- iPhone-only first-person investigation game in `game3d/`. Read `game3d/DESIGN.md` before working on it.
- `src/` is the earlier React Native game. Its story text is canon. Don't edit `src/`, `films/` or `benchmark/` for 3D work.
- Jules is a woman, she/her. No body, no gore, never Ruth's face, no spoilers before their unlock.
- Don't regenerate the puzzle clips (`take`, `ovation`, `rain`, `van`, `signal-*`, `tide-*`) or `src/waveforms.json`.
- Never overwrite a file in `releases/`. Say plainly what was not tested on a real iPhone.
