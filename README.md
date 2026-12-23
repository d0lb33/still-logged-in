# Still Logged In

A first-person mystery for iPhone, set in one harbor city, at night, in the rain. It runs on its own Metal engine, written in Swift with no third-party packages.

![The Marlow theatre on closing night, with rain on the street](previews/3d/theatre.jpg)

**Story one: The Last Showing.** Your sister Maya died on closing night at the Marlow, the theatre your family runs. The police say she fell. You are Jules, and you keep calling her phone to hear her voicemail. Then somebody declines the call.

> [!NOTE]
> This is a work in progress. The first fifteen minutes play from start to finish, and you can drive and walk around the city. The game isn't in the App Store, and there's no download here yet.

> [!WARNING]
> **Spoilers.** This repository holds the whole story, including who did it. Stay out of `src/story`, `playtests`, `game3d/packs`, `game3d/Slice` and the `.md` files in `game3d` if you want to play it first.

## What's in it

| | |
|---|---|
| ![Driving in the rain, with wipers clearing the windshield](previews/3d/driving.jpg) | ![Raindrops on the paint of a parked car](previews/3d/car.jpg) |
| ![A hand holding a phone in the theatre lobby](previews/3d/phone.jpg) | ![Sam, a character with round glasses and a short beard](previews/3d/sam.jpg) |

*All pictures are from the game's engine, running on a Mac. The hand and Sam's face are still being fitted into the game.*

- **An open city.** 28 blocks to drive and walk, with traffic, people on foot, a minimap and a car radio.
- **Rain that behaves like water.** It bounces off the ground, rings the puddles, beads on paint and gets pushed off the windshield by the wipers.
- **A theatre to search.** Explore its rooms by flashlight. What you find goes with what's on your sister's phone.
- **Voices, score and sound** placed in the space around you, with subtitles.
- **Models made in code.** Blender scripts build the theatre, streets, cars and props. Scanned surfaces from Poly Haven add texture.

## Requirements

| To | You need |
|---|---|
| Play | iPhone 12 or newer, iOS 17 or newer, about 2 GB of space |
| Work on the code | A Mac with Xcode 27 and [XcodeGen](https://github.com/yonaskolb/XcodeGen) |
| Make rooms, city blocks and characters | Blender 5.3 and Python 3 with NumPy and Pillow |

## Work on it

> [!IMPORTANT]
> **This is big: about 4 GB to download with `git clone --depth 1`, 9 GB on disk.** The finished rooms, city blocks and people are in `game3d/packs`, so a fresh copy builds. For the code alone, clone with `--filter=blob:none --no-checkout`, run `git sparse-checkout set --no-cone '/*' '!/game3d/packs/' '!/game3d/art/'`, then `git checkout main`.

Check the Swift code against the iPhone SDK. This works in a fresh copy:

```bash
game3d/tools/check.sh
```

Build it for the Mac or as an unsigned iPhone app:

```bash
game3d/tools/app.sh mac
```

```bash
game3d/tools/app.sh ios
```

The scripts that make the art are here too, and they take many hours to run. They need the surface scans, which `game3d/blender/fetch.py` downloads. Some of them expect Python in `/opt/miniconda3` and Blender in `/Applications`. Start with [ROOMS.md](game3d/ROOMS.md) for rooms and [CITY.md](game3d/CITY.md) for the city. Both contain story details.

## Find your way around

| Path | What's there |
|---|---|
| `game3d/Engine` | The Metal renderer, rain, wet glass, faces, hands and sound |
| `game3d/city` | Driving, traffic, routes and the minimap, plus the scripts that build each block |
| `game3d/App`, `Game`, `Phone` | The iPhone app, its rules and the phone you carry |
| `game3d/Slice` | The first fifteen minutes (spoilers) |
| `game3d/rooms`, `things`, `people`, `hands` | Scripts that model the rooms, vehicles, characters and hands |
| `game3d/blender`, `tools` | Modeling, baking, packing, building and testing |
| `game3d/audio`, `art` | Sounds, voices, music and pictures |
| `benchmark` | The first test of the engine: one street, one theatre |
| `films` | The Blender scenes that set the look |
| `releases` | Notes for each test build |
| `src`, `assets`, `App.tsx` | The original Expo app. See [OLD-APP.md](OLD-APP.md) |

## License

- **The engine is free to use.** The renderer, driving, traffic, rain, sound engine and build tools are under the MIT License. [LICENSE-ENGINE.md](LICENSE-ENGINE.md) lists exactly which files.
- **The game is not.** You may read it, and build and play it yourself. You may not redistribute it or reuse its story, characters, art, voices, music or sounds. See [LICENSE](LICENSE).
- Some parts come from other people and keep their own licenses. See [THIRD-PARTY.md](THIRD-PARTY.md).
