# Voice and lips

How somebody gets a voice, how their lines are recorded, and how the face moves to them. Back to [the index](README.md).

## 1. What you get

| File | What it is |
|---|---|
| `Slice/lines.py` | every spoken line of the story: who, where it is heard, the phrases with their directions |
| `audio/voice/ID.m4a` | one line, already placed in its room, car or telephone |
| `Slice/voices.json` | words and times, for the subtitles |
| `Slice/lips.json` | the face for every line, 60 times a second, and one idle track. `Slice/Lips.swift` reads it |

Outside the story, one sentence gives three files of its own: `OUT.m4a`, `OUT.wav` (clean), `OUT.json` (the face).

## 2. What you need

Shared by everybody, never made again:

- **The voice studio.** A program on the owner's Mac. Its address is in `build/voice/server`, which git ignores. Never write that address anywhere else.
- **The ear**, `build/lips/ear.npz`: how these voices make each sound. Without it `lips.py` learns it again from all the raw takes.
- **The checker**, `build/voice/hear`: Apple's speech recognition, built from `tools/audio/hear.swift`. It writes down what was really said.
- `/opt/miniconda3/bin/python3` (called `python3` below), and `ffmpeg`.

The face has to have the usual shapes (`jawOpen`, `mouthFunnel` and so on). Every face made by [face.md](face.md) has them, and the same lip track fits all of them.

## 3. The steps

All from `game3d/`.

**A. Find the voice.** Three auditions, about 18 seconds:

```
python3 tools/audio/cast.py try Rosa "Woman of about seventy, dry and unhurried, low and slightly hoarse, small-town"
```

Listen to `build/voice/cast/Rosa_1.wav`, `_2`, `_3`. Run it again for three more. Then keep one:

```
python3 tools/audio/cast.py keep Rosa 2
```

This is for good: lines recorded with one voice do not match another. `cast.py list` shows who has one.

**B. Connect the voice to the face.** In `people/cast/rosa.json` put `"voice": "Rosa"`. If it is missing, the person's `name` is used.

**C. Try one sentence.** 5 to 40 seconds, longer with more phrases:

```
python3 tools/audio/say.py build/voice/rosa_try "[dry] You're late. [amused] Again." Rosa dry
```

It records every phrase two to six times, keeps the take with the right words, and works out the face. Look at it in the sandbox: `tools/sandbox.sh open`, type the sentence, "Say it".

**D. Write the lines** in `Slice/lines.py`:

```
"o.late": ("Rosa", "room", ["[dry] You're late.", 0.5, "[amused] Again."]),
```

The numbers are seconds of silence. **E. Record them, then the faces:**

```
python3 tools/audio/voices.py
python3 tools/audio/lips.py
```

`voices.py` records only what is new. `python3 tools/audio/voices.py again o.late` throws the takes of one line away and records it afresh. Add the new name to the list in `make()` in `tools/audio/lips.py`, so that their usual loudness is measured.

Two people must not run these two at the same time: both write the same files.

**F. Lines for when somebody pulls at the face** in the sandbox: add them to `LINES` in `SandboxPhone/touch.py` and run it.

## 4. The knobs

**The voice** is one description of up to 350 letters. Say, in this order: age and sex or neither, pitch, pace, texture (hoarse, clear, breathy), manner, where they are from in general words. Two or three qualities work; ten cancel each other out.

**The direction** stands in square brackets before the phrase, and holds until the next one. Good ones are two or three plain words about a state: `[quiet, ashamed]`, `[dry]`, `[calling out softly, unsure]`. These change more than the reading:

| Word in the direction | What else it does |
|---|---|
| whisper, barely, under the breath, very soft | 5 dB quieter, smaller mouth |
| shout | 3 dB louder |

**Where it is heard** (`LOUD` and `place()` in `voices.py`):

| Place | Use |
|---|---|
| `close` | the player's own voice, thinking aloud |
| `room`, `lobby`, `stairs`, `booth`, `kitchen` | in that room |
| `car`, `car_near` | on the back seat; leaning in |
| `street`, `street_near` | outside, far or near |
| `phone`, `line` | through a telephone; `line_near` is the near end of a call |
| `radio`, `tape`, `tape_far` | police radio, recordings |
| `dry` | nothing added; for trying things |

## 5. What went wrong before

| How it looked or sounded | Why | Cure |
|---|---|---|
| Long lines lose their feeling halfway, words change | the studio is best at one thought at a time | one short phrase, one direction; the silences are put in by hand |
| A direction is spoken aloud | it was a sentence, not a state | two or three words |
| "9:12" is read in several ways | digits | write it as it is said, or add it to `NUM` in `voices.py` |
| The mouth makes the wrong sounds on a name | the word is not in the table | `lips.py one` names the guessed words; add them to `SAID` in `lips.py` |
| Lips barely move, or gape | recorded at another loudness | measure the person (step E, the list in `make()`) |
| The mouth shuts and opens like a puppet's | only loudness was used | never use `mouth` in `voices.json` for a face near the camera; that is what `lips.json` is for |
| The face starts before the sound | the track begins half a second early on purpose, with the breath | start the sound at 0, the track at −0.5 (`lead`) |

## 6. Before it goes into the game

- [ ] `voices.py` names no line with wrong words. Listen to every new line once yourself or have it heard; the checker knows words, not feeling.
- [ ] `python3 tools/audio/lips.py look o.late` draws the line with its sounds marked, in `build/lips/look`. Lips closed on every p, b and m.
- [ ] In the sandbox at half speed: closed lips on p, b, m; teeth on the lip for f and v; the jaw does not chatter.
- [ ] The line has a cause the player can see, and a subtitle. Nobody speaks out of nowhere.
- [ ] The voice was made from words, not from a recording, and is like nobody real.
- [ ] The credit "Built with Fish Audio" is still in the app and in the release notes. The licence is free below US$500,000 of yearly revenue.
