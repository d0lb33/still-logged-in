# Weather

One place sets it (`Engine/Weather.swift`), everybody else asks. In code: `city.rain.weather`.

## Quantities
| Name | Unit | Today's story |
|---|---|---|
| `rain` | 0 none, 1 the story's rain, 1.75 downpour | 1 |
| `drop` | size of the drops: 0.5 drizzle, 1 rain, 1.8 downpour | 1 |
| `fog` | 0 the story's air, 1 thick fog | 0 |
| `mist` | 0 to 1, low over quay and hill (kept, not drawn yet) | 0.35 |
| `wind`, `veer` | mean m/s; radians it has turned from the east | 1.15, 0 |
| `storm` | 0 to 1, how near the lightning is | 0 |
| `moon`, `cloud` | 0 to 1; cloud 1 = closed sky | 0, 1 |
| `warm` | degrees: how far the windows steam up, how thick breath is (both behind `Weather.brews`) | 7 |
| `wet`, `pond` | the ground: 1 = the story's street, its puddles. Follow from the rain; an aim cannot set them | 1, 1 |

## Asking
- `weather.now`: round the lens. `weather.at(place)`: anywhere; it can rain on the quay and not yet on the hill.
- `weather.wind(at:)`, `weather.gust(at:)`: m/s; 0 lull to 1 gust. In shaders `windAt(place, f)`, `wetAt(place, f)`.
- `weather.age(place)`: seconds since a front came over it, below 0 before.
- `renderer.lightning.onFlash { toward, metres }`, `.onThunder { loudness, metres, toward }` when the sound arrives.

## Setting
- `aim(state, within: seconds, breath:)`: gets there from wherever it is now, then breathes round it.
- `approach(state, in: seconds)`: the same as a front from the sea, seen before it arrives.
- `set(state)`: at once; only for a new scene behind black, or a loaded game.
- `wanders = true`: goes its own way. `turn(to: .fog)`: the player's choice.

## A story's weather
One line for each scene in `Slice/Sky.swift`:

    .street: Sky(aim: .init(rain: 1.25, drop: 1.2, wind: 3.4), within: 40)

`rumbles: [70, 210]` is far thunder, so many seconds into the scene, without a flash.

## Rules
- `weather.speech = true` while anybody speaks, a recording plays or a phone rings; `weather.hush(8)` after a discovery. Then no flash and no thunder.
- Never more than three flashes in one second. "Reduce flashes": one soft glow, no bolt.
- In the story the tyres hold as in the rain, whatever the weather. Only free roam changes grip.
- `Effort.air` 3 to 0: 0 is the old haze. `Effort.bolts` false: no lightning and no moon shadows.
- `Engine/Shade.swift` draws the shadows of any far light: moon and lightning share one picture. A sun can use it too.

## Sizes and switches
- `Weather.brews` (off; `-brews YES`): cloud wall, lull and first gust, waves, steamed windows, breath by cold. On only once the player has seen them.
- Small phones: fog in 3.5 MB and flashes without shadows of their own; middle 11 MB, large 29 MB, the lightning's shadows 16 MB more.
- `Effort.bolts` false: moon shadows go over 1.5 s, unseen; thunder still comes on time.
- The fog is filled inside the rain's compute pass (`Rain.also`): a pass of its own cost more than the work in it.
- `renderer.lightning.onComing(at, far, way, loud, after)`: called at the flash, so a sound can be made ready.

## Added after the first films
- **The wall**: `frontWall` in `Engine/Air.h`. A strong front (at least 0.25 more rain than here) stands over the sea as rolled cloud, 16 s ahead of its rain. One surface, no volume. From afar it is drawn further off than the rain is, or it would never be low over the sea. The curtain of rain under it is `behindRain`.
- **The lull and the first gust**: `Weather.local`. The wind falls from 52 s to 15 s before the rain, then the first gust comes. Its sound: `Roam.weather`.
- **Waves at the quay**: `City/Surge.swift`, from 3 m/s of wind; sound `wave_slap`. Small ones, and every 6 to 11 s one that comes over the wall.
- **Steamed windows**: `Roam.hear` sets `glass.mist`, 0.45 is an ordinary wet night, at most 0.72; the sides before the windscreen, an open window clears them.
- **At the quay**: The boats at the quay roll in `Engine/Room.metal` (their places are written there: change them with `city/blocks/quay.py`).
- **Rain in veils** above 3 m/s: `fallVertex` in `Engine/Rain.metal`.
- **Rain by what it falls on**: `City/Patter.swift`, sounds `rain_*`. Streets dry first under roofs (`shelterAt`), gutters swell (`waterAt`).
- **Far, silent lightning** (over 3 km) may show while somebody waits for an answer: `weather.waiting`, set in `Slice/Sky.swift`.
