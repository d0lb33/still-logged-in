# The engine: MIT License

## What this covers

Only these files. A folder means the code in it (`.swift`, `.metal`, `.h`, `.c`, `.py`, `.sh`, `.mjs`), now and as it changes.

| Path | What it is |
|---|---|
| `game3d/Engine/`, except `sounds.json` | Metal renderer, rain, wet glass, faces, hands, car interior light, sound engine |
| `game3d/city/*.swift` | Car physics, traffic, routes, camera, minimap, radio |
| `game3d/App/Governor.swift` | Keeps the frame rate steady as the phone warms up |
| `game3d/Slice/Lips.swift` | Plays lip movement on a face |
| `game3d/Harness/`, `game3d/Bench/`, `game3d/Sandbox/` | Test benches and the face sandbox |
| `game3d/people_export/` | Prepares faces for the engine |
| `game3d/people/skin.c`, `game3d/people/cloth/_j_cloth.c` | Skin map helpers and the cloth solver |
| `game3d/blender/`: `bake.py`, `bake_city.py`, `pack.py`, `pack_city.py`, `squeeze.py`, `fetch.py`, `kit.py`, `thing.py`, `city.py` | Baking, packing and modelling kits |
| `game3d/tools/`, except `game3d/tools/audio/` | Build, check and picture tools |
| `game3d/tools/audio/lab.py`, `game3d/tools/audio/lips.py`, `tools/audio/synth.py` | Sound synthesis and lip sync |
| `benchmark/Engine/`, `benchmark/Harness/`, `benchmark/tools/` | The first version of the renderer |

**Not covered, even inside these files:** the story, character and place names, descriptions of places, dialogue, and any picture, model, sound or recording. Those belong to the Game (see `LICENSE`). Replace them with your own.

## License

MIT License

Copyright (c) 2026 d0lb33

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
