# The Last Showing, in first person

iPhone only. Swift, SwiftUI and our own Metal engine, grown from `benchmark/`. No React Native, no third-party packages. iOS 17+, iPhone 12 and newer. This folder never edits `src/`, `films/` or `benchmark/`; it copies what it needs.

**The promise.** You are Jules. You read your dead sister's messages, then you have to walk to the places in them, in the dark, with a phone torch. L.A. Noire's patience, a horror game's nerves, no monsters. The fear is that somebody you love did this and that the building remembers it.

> **The story is now `STORY.md`, and the first fifteen minutes are `SLICE.md`** (22 December 2026). Where the story parts below disagree with them, they win: one phone, and the kitchen comes last. Work on the slice goes in the order `SLICE.md` gives. Step 1, the sound-only test, is the `Voicemail` app: `listen/`, `tools/audio/listen.py`, `tools/voicemail.sh`. Its recording is the real two-hour file the game will use. Spoken lines are subtitles for now.

## Tone rules
- Quiet dread. Never gore, never a body, never a jump scare that lies. Every sound has a cause you can find.
- No one speaks for Jules. Thoughts are one short line at the bottom of the picture, first person, dry, in the voice of `src/story`.
- Do not show Maya dead, Ruth's face, or any killer in motion. People appear as photographs, voices, text, or a back in a dark seat.
- Jules is a woman, she/her. Existing story text (`src/story/*.ts`) is canon and is quoted verbatim. New text may be added, never contradicting it.
- Nothing solves itself. Finding a thing opens its record. The player pins two records and connects them.

## The night
11:08 PM, Friday October 2. Rain. The fire service latched the booth stair door open at 9:26. The police have gone; they think Maya slipped. The Marlow's lights were left on because nobody knew who should turn them off.

| # | Chapter | Where | What happens | Deduction (canon) |
|---|---|---|---|---|
| 1 | Last call | Kitchen | The old phone rattles on the counter. Read it. A spoon by the bowl skitters off the counter if nudged: the same clatter as the stream. Olive mews twice. | `ovation` + `take` |
| 2 | Impact | Street, alley | Take the Marlow's front key from the hook (tag in Maya's writing: "Front. Sticks. Lift and push."). Walk up in the rain. The alley: torn awning, police tape, the cake van with its window out, still playing five notes when touched. Look up at the balcony. | `rain` + `van` |
| 3 | Upstairs | Front doors, lobby, offices | The building Jules could not enter. The fire photographs are in the lobby. Key tray under Kit's light board, the nail for pass 24 in the cash office, a wet ring under the pass, the card reader on the stair door. | `door` + `handover` |
| 4 | The Marlow | Stairs, booth, balcony, auditorium | Three flights in the dark. Maya's booth as she left it: green shirt, chair, phone on the desk, chalk height marks on the jamb. The projector still throws white onto the empty screen. The balcony rail. Seat B14 springs up by itself. | `broadcast` + `five` |
| 5 | Six minutes | Passage, manager's office | The side exit, the chain's scars on the push bars, the convex mirror that shows it from the box office. Payroll book p. 92. | `incident` + `rota` or `ruthTape` |
| 6 | After hours | Lobby photo booth | Green button twice. The machine kept the pictures. | `print` + `jam` |
| 7 | The empty seat | Auditorium | Set the photo booth clock right, name a suspect. When it is Ruth, you go back in and seat B14 is down. Somebody is sitting in it, back to you, against the white screen. You hear rings. The confession (`solution`), line by line, at walking distance. | accusation |
| 8 | Right beside you | Kitchen | Home. Dad's call. The masking tape on the tin. Two endings, then the optional night shift film on the kitchen wall. | ending |

Wrong accusations use `rebuttals`. The night shift optional case (`stars`, `nightshift`, `tincan`) stays: the biscuit tin is behind the towels in the kitchen's linen cupboard.

## Done means
The first story can be played from the first buzz of the phone to either ending, in the 3D rooms, on an iPhone, with nothing missing and nothing that can trap the player. An automatic play-through walks the real collision map, uses the real doors and objects, makes every deduction, takes both endings, quits and resumes at every step, and tries things in the wrong order.

## Evidence is in the rooms
The phone is one witness. The building is the other. Every deduction needs at least one thing the player found by walking up to it, and that evidence is not on the phone until it has been found (then it is filed there, so it can be reread).

| Found in the world | Where |
|---|---|
| `take` | the spoon on the kitchen tiles |
| `van` | the cake van in the alley |
| `door` | the card reader by the stairs |
| `handover` | pass 24 on its nail, or the key tray |
| `broadcast` | the television nobody turned off |
| `five` | the cassette recorder in the booth |
| `incident` | the side exit |
| `rota`, `ruthTape` | the ledger and the tape in the manager's office |
| `print`, `jam` | the photo booth |
| `plan`, `film`, `room`, `speech`, `bird`, `regulars`, `tincan` | balcony door, projector, booth desk, lectern, seat B14, snack counter, linen cupboard |

`ovation`, `rain`, the messages, mail, notes and feed stay on the phone. A place never gives a record before its `unlock`: touched early it gives a thought, and the player is not told that they missed something. Rooms also hold small things that are nobody's record (a wet ring under a pass, a pale patch where a picture hung, chalk heights on a jamb). Noticing them earns a line from Jules and warms the hints. If the player is lost for a while, "Where next?" points to a place, then to a thing, then says it plainly.

## Stories are packs
The app is an engine plus story packs. Nothing about the Marlow is written into the engine. A pack is one folder: `pack.json` (id, title, version, engine version it needs, rooms, how rooms join, what each touchable thing does, beats), `story.json` (the text), `rooms/`, `materials/`, `audio/`, `phone/`. The game opens a pack from any folder it is given, so later ones can be downloaded instead of shipped. Saves are kept per pack and name the pack version. Rooms made for one pack may be reused by another. For now the first pack ships inside the app; downloading is not built.

Adding a place to a story:
1. Model it in `rooms/NAME.py` with `blender/kit.py`. A door that leads to another room is made by one of the two rooms; that room calls `behind(...)` so the far side of the door gets light.
2. `tools/room.sh NAME` models, bakes and packs it (`SKIP_MODEL=1` to bake again, `tools/floors.sh NAME` for the walkable floor alone).
3. In `pack.json`: add it to `rooms` and `joins`. `door` is the door's use; `glass` shows the next room through a shut door, `near` only from that many metres; `ahead` names rooms to fetch early; `levels` choose the light by what has happened.
4. Say what each thing does in `things`, what must be out of the way first in `behind`, which doors are shut until when in `locks`, and what happens by itself in `events`.
5. `tools/check_pack.py`, then `tools/play.sh "walk NAME 0"`: it touches everything and complains about what it cannot reach. `tools/play.sh` plays the whole story to both endings; `tools/play.sh "wander 0"` pokes at everything on the way.
6. `tools/tour.sh` photographs every screen of the app.

## The world
Metres, Z up, one shared coordinate system for the theatre. The front faces -Y. Zones load two or three at a time and meet at doors.

| Zone | Bounds (inside faces) | Floor z |
|---|---|---|
| `street` | the approved exterior, already built | road 0, pavement 0.16 |
| `alley` | x -13 to -8.5, y -3 to 34 | 0.10, falls to a drain |
| `lobby` | x -4.4 to 7.8, y 0.9 to 11.0; stairwell bites out x 5.4 to 7.8, y 6 to 11. Photo booth in the corner by the front wall, x 5.63 to 7.73, y 0.97 to 1.79 | 0.16 |
| `offices` | cash office x -7.8 to -4.6, y 6.5 to 10.8; manager's office x -7.8 to -4.6, y 1.6 to 6.3; doors onto the lobby at x -4.5, y 8.2 and y 4.0 | 0.16 |
| `passage` | x -8.5 to 7.8, y 11.2 to 12.6: the dark strip between lobby and house. Side exit at x -8.5, y 11.9 opens to the alley | 0.16 |
| `house` | auditorium x -9 to 9, y 12.8 to 38; ceiling to 9; screen at y 37; stage y 34 to 38, z -0.2 | 0.16 at the back to -1.3 at the front |
| `upstairs` | stairwell x 5.4 to 7.8, y 6 to 11, z 0.16 to 7.6; landing passage x 2 to 5.4, y 6 to 7.4; booth x -8.2 to 2, y 5.6 to 12.4; balcony x -10.3 to -8.4, y 7.6 to 10.2. Ports in the booth's front wall look down into the house | 7.6 |
| `kitchen` | its own world: x 0 to 5.2, y 0 to 4.4, ceiling 2.7, sink window on the +Y wall | 0 |

Doors: front entrance (three pairs, y 0.75, x -2.12, 0, 2.12), office doors, stair door (x 6.6, y 6.0), lobby to passage (y 11.1, x -2.6 and 2.6, pairs), passage to house (y 12.7, x -2.6 and 2.6, pairs, porthole windows), side exit, booth door (x 2.0, y 6.7), balcony door (x -8.3, y 8.9, sticks).

The balcony stands directly above the alley awning, about four metres from the side exit. Maya fell almost where Inez could not get out. Let the player notice.

## Light
Each zone bakes two or three layers the engine can fade: `night` (moon, street, exit signs), `lit` (house lights, practicals) and at most one special (`screen` in the house, `tv`, `neon`). At chapter 4 the building's power drops to `night` and the torch matters. Exit signs stay on. The torch is one real spotlight with shadows.

Exposure is set per zone so night reads as night but the eye always has something to follow: one warm source, one cold source, deep shadow between.

## Controls
Left thumb walks, right thumb looks, both anywhere on their half. Tap a thing to use it. A small dot marks something in reach. Pinch is a focus zoom. Doors follow the finger: drag to swing them. Objects lift into the hand and turn with a finger. The phone comes up from the bottom edge or its button; the room keeps breathing behind it. VoiceOver, Reduce Motion, captions for every sound that matters, a "Where next?" hint that uses the canon hints.
