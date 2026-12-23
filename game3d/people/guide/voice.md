# Voice and lips

How somebody gets a voice, how their lines are recorded, and how the face moves to them. Back to [the index](README.md).

## Voicemail opening · Jules E

The opening uses Jules 01 E, source 14, with Sam. This edit has 214 playable IDs, including 140 Jules lines, and 200 stereo room returns. The direct and room clips start together. Use the checked-in dialogue, face data and evidence recording as a set. The first 15 minutes are interactive, with optional lines and mutually exclusive branches.

The street scene now plays `s.maya`, **`j.reply`**, then `s.jules`. The gaps in `Slice/voices.json` give Jules 170 ms to answer and Sam 330 ms before he repeats her name. The Swift sequence includes this turn. On the C++ branch, check `marlow/src/story.cpp` for `j.reply`. If absent, run `git apply --check game3d/tools/audio/Street-CPP.patch` from the repository root and apply [the patch](../../tools/audio/Street-CPP.patch) once. Recook dialogue, audio and handset data from the same updated game3d tree. Check the street exchange, the kettle, the release and Take Seven during playback.

### Future recordings

The original reference pair and legacy take numbers below predate this edit. Keep the original files intact. The selected performance uses composite cuts. Running the old batch commands directly can restore the earlier Jules or lose the edits. The private production workspace is **Voicemail Audio / E Production**. Start with its README, Takes.csv and build.py. Use its raw/pair.wav and pair.txt in an isolated take folder, with Sam as speaker 0 and Jules as speaker 1 for both j. and x. IDs. For solo Jules, use the matching raw/solo pair. The clean WAVs, studio references and raw sessions stay outside this repository.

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
- **The pair**, `build/voice/talks/pair.wav` and `pair.txt`: one sample with Sam and then Jules, and its words. The owner approved these two voices. Never replace it.
- **No speech recognition.** The owner has asked us not to use it and to let him be the judge. The words are known, so the tools only look for where each one is. (`voices.py`, for one person's runs, still needs Apple's recogniser and refuses to start without the word `recogniser`. Ask him first.)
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

The whole text is said in one go, up to three times; the take whose sound fits the written words best is kept, and the face is worked out. Look at it in the sandbox: `tools/sandbox.sh open`, type the sentence, "Say it".

**D. Write the scene.** Two people talking are one scene in `Slice/lines.py`, never separate lines:

```
talk("walk", 3, """
s.parked | [low, looking at the city] Leave it running a minute. It's warm.
~J | [quiet] Okay. Take your time.
s.walk | [low, making up his mind] I'm going to walk from here.""")
```

The number is the take that is in the game. A turn that starts with `~` is said so that the other has something to answer; it is not kept. For an answer the player chooses, begin the scene with the lines that lead into it, as `~` turns. Letters are `s` for Sam and `j` for Jules.

**E. Record, choose, listen, put it in:**

```
python3 tools/audio/talk.py record walk +2      two takes, one after the other: never two at a time
python3 tools/audio/talk.py rank walk           how well each fits its words, and what is odd; lower is better
python3 tools/audio/talk.py hear walk /tmp/walk.m4a
python3 tools/audio/talk.py make walk           sound, words, pauses and faces into the game
```

Write the number of the take you chose into `Slice/lines.py` before `hear` and `make`. A changed word or direction is a new scene to the studio: its old takes no longer count. `rank` cannot tell good acting from bad.

`make` writes `"gap"` into `Slice/voices.json`: seconds from the end of the line before to the start of this one, as it was acted. The game plays it so. If a take runs on without a pause, `PAUSE` in `talk.py` says how long it should be. `kettle` is the take the owner picked: never record it again.

`python3 tools/audio/lips.py only s.walk` makes the face of single lines again; without `only` it makes them all. Two people must not run these tools at the same time: they write the same files.

**F. Lines for when somebody pulls at the face** in the sandbox: add them to `LINES` in `SandboxPhone/touch.py` and run it.

## 4. The knobs

**The voice** is one description of up to 350 letters. Say, in this order: age and sex or neither, pitch, pace, texture (hoarse, clear, breathy), manner, where they are from in general words. Two or three qualities work; ten cancel each other out.

**The direction** stands in square brackets at the start of a turn. One a turn, a few plain words about a state or something they are doing: `[low, dry]`, `[quiet, thinking]`, `[low, to the window]`. For this game: low, dry, held back; nobody performs the grief. Leave out `[pause]`, `[long pause]` and `[long breath]`: with them a ten-second scene became 82 seconds of drifting. These change more than the reading:

| Word in the direction | What else it does |
|---|---|
| whisper, barely, under the breath, very soft | 5 dB quieter, smaller mouth |
| shout | 3 dB louder |

**Where it is heard** (`LOUD` in `voices.py`, `tools/audio/acting/room.py`):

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
| Two people sound as if they are in different rooms, and answer too late | each line was recorded alone, and the game waited a fixed time | record the whole scene with both voices; keep its pauses as `gap` |
| A turn is missing, or comes in the other voice | it was one or two words ("Me too.") | a whole sentence ("Yeah. I called it too."); `rank` shows "the other voice?" |
| A take runs on for a minute | pause or breath tags, or a long scene | take them out; split the scene and repeat the last line as a `~` turn |
| Neighbouring lines differ in loudness | each was levelled alone | `make` keeps them within 1.5 dB of each other, tops under -3 dB |
| A direction is spoken aloud | it was a sentence, not a state | two or three words |
| "9:12" is read in several ways | digits | write it as it is said, or add it to `NUM` in `voices.py` |
| The mouth makes the wrong sounds on a name | the word is not in the table | `lips.py one` names the guessed words; add them to `SAID` in `lips.py` |
| Lips barely move, or gape | recorded at another loudness | measure the person (step E, the list in `make()`) |
| The mouth shuts and opens like a puppet's | only loudness was used | never use `mouth` in `voices.json` for a face near the camera; that is what `lips.json` is for |
| The face starts before the sound | the track begins half a second early on purpose, with the breath | start the sound at 0, the track at −0.5 (`lead`) |

## 6. Before it goes into the game

- [ ] `talk.py rank` names nothing serious in the chosen take. Have the scene heard by a person: the tools know where the words are, not whether it is well acted.
- [ ] `python3 tools/audio/lips.py look o.late` draws the line with its sounds marked, in `build/lips/look`. Lips closed on every p, b and m.
- [ ] In the sandbox at half speed: closed lips on p, b, m; teeth on the lip for f and v; the jaw does not chatter.
- [ ] The line has a cause the player can see, and a subtitle. Nobody speaks out of nowhere.
- [ ] The voice was made from words, not from a recording, and is like nobody real.
- [ ] The credit "Built with Fish Audio" is still in the app and in the release notes. The licence is free below US$500,000 of yearly revenue.
