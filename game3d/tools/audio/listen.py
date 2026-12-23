"""Maya's recording, 9:04:00 to 11:02:11 PM, as one real file, and the ring that leads to it.   python3 tools/audio/listen.py
listen/sound/recording.m4a   the whole two hours, mono
listen/sound/recording.json  its length, its subtitles (seconds from the start) and its waveform, two values a second
listen/sound/*.caf           the ring heard from five places, the line, the beep, a beep-off
The voices come from tools/audio/voices.py (build/voice/clean and Slice/voices.json); run that first. assets/rain.mp3 and assets/ovation.mp3 are only read."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from scipy import signal
HERE = Path(__file__).resolve().parent; G = HERE.parents[1]; ROOT = G.parent; OUT = G / "listen/sound"
sys.path[:0] = [str(HERE), str(ROOT / "tools/audio")]
import synth as S
S.SR = SR = 48000
rng = np.random.default_rng(904)
START, LENGTH = 9 * 3600 + 4 * 60, 7091                                # 9:04:00 PM; 1:58:11
at = lambda h, m, s=0.0: h * 3600 + m * 60 + s - START
db = lambda x: 10 ** (x / 20)


def load(p):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def cue(n): return load(G / f"audio/{n}.caf")
def rms(x): return float(np.sqrt((x ** 2).mean()) + 1e-12)
def low(x, f, o=2): return S.low(x, f, o).astype(np.float32)
def band(x, a, b, o=1): return S.band(x, a, b, o).astype(np.float32)


def wet(x, kind, k, tail=2.0):
    x = np.pad(x, (0, int(tail * SR))); return (x * (1 - k) + k * signal.fftconvolve(x, S.room(kind)[0])[:len(x)]).astype(np.float32)


tape = np.zeros(LENGTH * SR, np.float32); subs = []


def lay(x, t, gain=1.0, fade=0.0):
    x = np.asarray(x, np.float32) * gain
    if fade:
        n = min(int(fade * SR), len(x) // 2); x = x.copy(); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    i = int(t * SR); k = min(len(x), len(tape) - i); tape[i:i + k] += x[:k]


def bed(x, t0, t1, level, fade=1.0):
    """A room, for as long as it lasts: the same loop never starts twice at the same place."""
    x = x / rms(x) * level; t, step = t0, 23.0; n = int(fade * SR)
    long = int((step + fade) * SR); reps = np.tile(x, int(np.ceil(long * 2 / len(x))) + 1)
    while t < t1:
        i = int(rng.integers(0, len(x))); y = reps[i:i + long].copy(); m = min(len(y), int((t1 - t) * SR) + n); y = y[:m]; k = min(n, m // 2)
        y[:k] *= np.sin(np.linspace(0, np.pi / 2, k)); y[-k:] *= np.cos(np.linspace(0, np.pi / 2, k)); lay(y, t); t += step


def say(t, long, text, who=""): subs.append(dict(at=round(t, 2), to=round(t + long, 2), who=who, text=text))


def steps(t, kind, n, pace, gain, dark=9000, trend=1.0, jitter=0.05):
    for k in range(n):
        lay(low(cue(f"step_{kind}_{k % 6 + 1}"), dark), t, gain * trend ** k * rng.uniform(0.85, 1.1)); t += pace + rng.uniform(-jitter, jitter)
    return t


VOICES = json.loads((G / "Slice/voices.json").read_text())


def voice(name, t, who, gain=1.0, treat=None, shown=None):
    """A line on the recording, with its words under it. shown: how long the last words stay."""
    x = load(G / f"build/voice/clean/{name}.wav"); lay(treat(x) if treat else x, t, gain); w = VOICES[name]["words"]
    for k, q in enumerate(w): say(t + q["at"], max(q["to"] - q["at"] + 0.4, 1.1) if k + 1 < len(w) else max(q["to"] - q["at"] + 0.7, shown or 1.4), q["text"], who)
    return t + VOICES[name]["spoken"]


def radio(name, t):
    x = low(load(G / f"audio/voice/{name}.m4a"), 3000); lay(wet(x / np.abs(x).max(), "booth", 0.25, 0.4), t, 0.10); say(t + 0.1, VOICES[name]["spoken"] + 0.7, " ".join(q["text"] for q in VOICES[name]["words"]), "Police radio"); return t + VOICES[name]["seconds"] + 0.35


beside = lambda x: wet(x, "booth", 0.12, 0.4)                              # she is an arm's length from the phone
through = lambda x: low(wet(x, "booth", 0.30, 0.5), 2700)                   # out on the balcony, past the projector and an open door
speakers = lambda x: low(wet(np.tanh(band(x, 130, 6500) * 2.0) / 1.7, "cinema", 0.42), 3000)      # three hundred seats below, heard through the glass
rain, bow = load(ROOT / "assets/rain.mp3"), load(ROOT / "assets/ovation.mp3")
hiss = S.coloured(31, lambda f: 1 / np.sqrt(1 + (f / 900) ** 2), 1)[0].astype(np.float32)       # the phone's own microphone
reel = cue("loop_projector"); level = 0.0135
hum = band(load(G / "audio/bed_booth.m4a"), 60, 420) * 0.4 + 0.3 * hiss[:1] * 0
outside = low(cue("loop_rain_door"), 5200)
bed(hiss, 0, LENGTH, db(-62))

# 9:04 the reel
lay(cue("phone_down_1"), 0.4, 0.8); lay(cue("projector_start"), 1.0, 0.35)
T12 = at(9, 12); T17 = at(9, 17, 3)
bed(reel, 2.2, T12 - 0.3, level, 1.6)
voice("m.archive", 5.0, "Maya", 0.62, beside); say(14, 3, "[A projector runs.]")
for t in (55, 131, 214, 262): lay(low(cue(f"step_boards_{int(t) % 6 + 1}"), 3000), t, 0.10); lay(low(cue("seat_creak_1"), 2600), t + 0.7, 0.05)
# 9:09 somebody comes up
steps(at(9, 9, 2), "boards", 4, 0.62, 0.16, 2600); lay(cue("door_office_open_1"), at(9, 9, 6), 0.20)
say(at(9, 9, 6), 3, "[A latch.]"); say(at(9, 9, 12), 5, "[Two people talking under the projector. One is Maya.]"); say(at(9, 10, 20), 5, "[Still talking. The other voice can’t be made out.]")
lay(cue("door_balcony_stick_1"), at(9, 11, 40), 0.35); lay(cue("door_balcony_open"), at(9, 11, 42.5), 0.40)
say(at(9, 11, 40), 3.4, "[A door sticks, then gives way. Rain gets loud.]"); bed(outside, at(9, 11, 43), T12, 0.012, 1.2)
voice("m.pages", at(9, 11, 48) + 2.54 - VOICES["m.pages"]["spoken"], "Maya, further off", 0.55, through); say(at(9, 11, 54), 2, "[Metal rattles.]"); lay(low(cue("door_chain_rattle_1"), 3600), at(9, 11, 54), 0.16)
voice("m.push", T12 + 0.15 - VOICES["m.push"]["spoken"], "Maya", 0.85, through)
# 9:12 the clip exactly as it has always been
lay(rain, T12); T = T12 + len(rain) / SR
say(T12 + 0.3, 2.8, "[Rain. Metal rattles.]"); say(T12 + 3.2, 4.4, "[Canvas rips. Glass shatters. A horn plays five notes of Happy Birthday.]")
bed(reel, T - 0.4, T17, level * 0.9, 0.5); bed(outside, T - 0.4, T17 + 40, 0.010, 0.6)
horn = low(cue("horn_birthday_1"), 1500)
for k in range(7): lay(horn, T + 1.2 + k * 5.4, 0.10 * 0.93 ** k)
say(T + 1.0, 5, "[The horn plays it again. And again.]")
# 9:13 somebody comes back in
t = steps(at(9, 13, 0), "boards_wet", 4, 0.95, 0.34, 6000); say(at(9, 13, 0), 3.4, "[Someone comes back in.]")
say(at(9, 13, 6), 6, "[They stand still.]"); lay(low(cue("seat_creak_2"), 1400), at(9, 13, 14), 0.05)
t = steps(at(9, 13, 24), "boards_wet", 4, 0.8, 0.30, 5000, 0.9); t = steps(t, "metal", 14, 0.62, 0.20, 2600, 0.84); say(at(9, 13, 25), 5, "[They go downstairs.]")
# 9:17 the film runs out
bed(low(reel, 1500), T17, at(9, 26), level * 0.35, 0.6)
for k in range(60): lay(cue(f"tape_flap_{k % 3 + 1}"), T17 + 0.2 + k * 0.42, 0.10 * (1 if k < 8 else 0.55))
say(T17 + 0.2, 1.7, "[The film runs out. Clapping, down below.]")


def crowd(sec, per, rise):
    n = int(sec * SR); out = np.zeros(n + SR, np.float32); clap = [band(rng.standard_normal(int(0.03 * SR)) * np.exp(-np.arange(int(0.03 * SR)) / SR * 160), rng.uniform(500, 1100), rng.uniform(1700, 3600)) for _ in range(40)]
    for t in np.sort(rng.uniform(0, sec, int(per * sec))):
        if rng.random() < rise(t): c = clap[rng.integers(40)]; i = int(t * SR); out[i:i + len(c)] += c * rng.uniform(0.3, 1)
    return low(wet(out, "cinema", 0.6), 2100)


c = crowd(3.2, 260, lambda t: min(1, t / 0.6) * (1 - t / 3.4)); lay(c / np.abs(c).max(), T17 + 0.5, 0.10)
voice("m.kit", T17 + 3.4, "Maya, over the speakers", 0.55, speakers); TB = T17 + 5.4
b = low(wet(bow, "cinema", 0.45), 3400); lay(b / np.abs(b).max(), TB, 0.42)                    # the same moment as the replay's, heard through the glass
say(TB + 0.2, 2.6, "[A metallic clatter. Two high little mews. A snort.]"); voice("m.stayed", TB + 2.9, "Maya, over the speakers", 0.55, speakers)
c = crowd(62, 900, lambda t: min(1, 0.2 + t / 5) * min(1, max(0, (60 - t) / 25))); lay(c / np.abs(c).max(), TB + 4.6, 0.24)
say(TB + 6.0, 5, "[Three hundred people get to their feet.]")
house = low(load(G / "audio/bed_house.m4a"), 900); bed(house, T17 + 60, at(9, 26), 0.004, 3)
for t in (at(9, 19, 10), at(9, 21, 5)): c = crowd(7, 500, lambda t: np.sin(np.pi * t / 7)); lay(c / np.abs(c).max(), t, 0.07)
# 9:26 the police
siren = low(cue("siren_far"), 1200); lay(siren, at(9, 25, 20), 0.10, 1.0); say(at(9, 25, 22), 4, "[A siren.]")
for h, m, s, k in ((9, 26, 4, 7), (9, 26, 11, 9), (9, 29, 30, 6), (9, 36, 2, 5), (9, 48, 20, 6), (9, 57, 41, 9)): steps(at(h, m, s), "boards_wet", k, rng.uniform(0.5, 0.62), 0.34, 6000)
say(at(9, 26, 4), 4, "[Boots.]")
for h, m, s in ((9, 31, 12), (9, 44, 5)):               # a radio: the squelch and the open line, no words
    n = int(1.7 * SR); r = band(rng.standard_normal(n), 500, 2700, 2) * 0.05; r[:int(0.09 * SR)] *= 4; r[-int(0.13 * SR):] *= 5; lay(r, at(h, m, s), 0.8, 0.004)
radio("r.1", at(9, 26, 14)); radio("r.2", at(9, 26, 14) + 2.77); radio("r.3", at(9, 27, 40)); radio("r.4", at(9, 27, 40) + 4.14);          # r.1 and r.3 have to be over by then
say(at(9, 31, 12), 3, "[A police radio.]"); radio("r.5", at(9, 56, 33))
lay(cue("projector_stop"), at(9, 33, 0), 0.30); say(at(9, 33, 0), 3, "[Someone switches the projector off.]")
bed(low(reel, 1100), at(9, 26), at(9, 33, 1), level * 0.3, 0.8); lay(cue("door_balcony_close"), at(9, 58, 2), 0.3); say(at(9, 58, 2), 3, "[A door is pulled shut.]")
bed(low(outside, 900), at(9, 26), at(9, 58, 3), 0.009, 2)
steps(at(9, 58, 9), "boards_wet", 5, 0.6, 0.3, 5000); steps(at(9, 58, 13), "metal", 16, 0.55, 0.2, 2400, 0.85); say(at(9, 58, 12), 4, "[The last of them goes downstairs.]")
# nothing: the lamp, and rain on the roof
bed(hum, at(9, 58, 3), LENGTH, db(-47), 3); say(at(10, 20), 6, "[The hum of a lamp.]")
bed(low(outside, 420), at(9, 58, 3), LENGTH, db(-52), 3)
# 10:41 the chair
C = at(10, 41); lay(cue("seat_creak_3"), C, 0.34); lay(low(cue("seat_creak_1"), 3000), C + 1.5, 0.16); say(C, 3.4, "[A chair creaks.]"); say(C + 7, 4, "[Someone breathing.]")
t = C + 6
while t < LENGTH - 7:
    a, h, b, p = rng.uniform(1.3, 1.8), rng.uniform(0.1, 0.4), rng.uniform(1.7, 2.6), rng.uniform(0.9, 2.1)
    for d, lo, hi, g, peak in ((a, 700, 3400, 0.0075, 0.6), (b, 350, 2300, 0.0095, 0.25)):
        n = int(d * SR); w = np.interp(np.linspace(0, 1, n), [0, peak, 1], [0, 1, 0]) ** 1.6; lay(band(rng.standard_normal(n), lo, hi) * w, t, g * rng.uniform(0.75, 1.15) / 0.35); t += d + (h if g < 0.009 else p)
for q in (47.0, 58.5, 66.0): lay(low(cue("ring_down_%d" % (int(q) % 4 + 1)), 7000), C + q, 0.16)
say(C + 47, 4, "[Something small set down on wood.]");
for q in (190, 455, 820, 1090): lay(low(cue(f"seat_creak_{q % 4 + 1}"), 2400), C + q, 0.07)
say(C + 100, 5, "[Someone breathing.]")


# 11:02 the ring
def ring_once():
    out = np.zeros(int(2.4 * SR))
    for k, n in ((0, 76), (0.17, 83), (0.34, 80), (0.51, 88), (0.95, 76), (1.12, 83), (1.29, 80), (1.46, 91)):
        x = np.atleast_2d(S.tine(n, 0.9, 0.6)).mean(0); i = int(k * SR); j = min(len(x), len(out) - i); out[i:i + j] += x[:j]
    return (out / np.abs(out).max()).astype(np.float32)


ring = ring_once(); buzz = cue("loop_phone_buzz"); buzz = np.tile(buzz / np.abs(buzz).max(), 1 + int(2.2 * SR / len(buzz)))[:int(1.7 * SR)] * 0.35
near = ring.copy(); near[:len(buzz)] += buzz; near = np.tanh(near * 1.1)
R = LENGTH - 1.05; lay(near, R, 0.95); say(R, 1.05, "[A phone rings, very close.]")                # and the recording stops in the middle of it

top = np.abs(tape).max(); print("peak", round(float(top), 3), "clipped", int((np.abs(tape) > 1).sum()))
np.clip(tape, -0.985, 0.985, tape)
OUT.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0", "-ar", "32000", "-c:a", "aac", "-b:a", "40k", "-movflags", "+faststart", str(OUT / "recording.m4a")], input=tape.tobytes(), check=True)
w = tape[:LENGTH * SR].reshape(LENGTH * 2, SR // 2); loud = 20 * np.log10(np.sqrt((w ** 2).mean(1)) + 1e-9); peak = 20 * np.log10(np.abs(w).max(1) + 1e-9)
wave = np.clip((0.5 * loud + 0.5 * peak + 46) / 40, 0.0, 1) ** 1.25 * 0.985 + 0.015
subs.sort(key=lambda q: q["at"]); (OUT / "recording.json").write_text(json.dumps(dict(start=START, length=LENGTH, ring=R, subtitles=subs, wave=[round(float(v), 3) for v in wave]), ensure_ascii=False))
sys.path.insert(0, str(HERE)); import lab as L


def shot(name, x, peak):
    x = np.asarray(x, np.float32); x = x / np.abs(x).max() * db(peak); x[-240:] *= np.linspace(1, 0, 240)
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0", "-c:a", "pcm_s16le", "-f", "caf", str(OUT / f"{name}.caf")], input=x.tobytes(), check=True)


# the same ring, from the car to the desk: more wall, more room, less phone
shot("ring_0_street", low(wet(low(near, 520, 4), "cinema", 0.55, 0.8), 700), -20)
shot("ring_1_lobby", low(wet(low(near, 1000, 3), "hall", 0.75, 1.2), 1300), -23)
shot("ring_2_stairs", low(wet(low(near, 1800), "hall", 0.6, 1.2), 2400), -18)
shot("ring_3_landing", wet(low(near, 3200), "cinema", 0.4, 1.0), -13)
shot("ring_4_booth", wet(near, "booth", 0.12, 0.4), -6)
t = np.arange(int(2 * SR)) / SR; shot("line_ringing", low((np.sin(2 * np.pi * 440 * t) + np.sin(2 * np.pi * 480 * t)) * np.minimum(1, np.minimum(t, 2 - t) * 60) + 0.02 * rng.standard_normal(len(t)), 3200), -17)
t = np.arange(int(0.42 * SR)) / SR; shot("line_beep", np.sin(2 * np.pi * 1000 * t) * np.minimum(1, np.minimum(t, 0.42 - t) * 200), -15)
x = np.zeros(int(0.8 * SR)); t = np.arange(int(0.2 * SR)) / SR; e = np.minimum(1, np.minimum(t, 0.2 - t) * 200)
for k in (0, 0.3): i = int(k * SR); x[i:i + len(t)] += (np.sin(2 * np.pi * 480 * t) + np.sin(2 * np.pi * 620 * t)) * e
shot("line_declined", x, -18)
shot("line_open", band(rng.standard_normal(6 * SR), 300, 3000), -46)
# take 7, on the kitchen floor: the same two lines and the same spoon, before the speakers got hold of them
clip = load(ROOT / "assets/take.mp3"); near_mic = lambda x: band(wet(x, "kitchen", 0.16, 0.6), 130, 9500); k7 = np.zeros(int(15.2 * SR), np.float32)
def on7(x, t, g=1.0): i = int(t * SR); x = np.asarray(x, np.float32) * g; n = min(len(x), len(k7) - i); k7[i:i + n] += x[:n]
on7(0.0016 * hiss[:len(k7)] / rms(hiss), 0); spare = VOICES["m.spare"]["spoken"]; click = band(rng.standard_normal(int(0.012 * SR)) * np.exp(-np.arange(int(0.012 * SR)) / SR * 500), 900, 5200)
on7(near_mic(load(G / "build/voice/clean/m.spare.wav")), 0.2, 0.9); on7(click, 4.2, 0.35); on7(near_mic(load(G / "build/voice/clean/m.kit.wav")), 4.7, 0.9); on7(clip, 6.7, 0.8); on7(near_mic(load(G / "build/voice/clean/m.stayed.wav")), 9.6, 0.9); on7(click, 11.4, 0.35); on7(near_mic(load(G / "build/voice/clean/m.animal.wav")), 11.9, 0.9)
shot("take_spoken", k7, -3)
# small things of the phone's
t = np.arange(int(0.05 * SR)) / SR; shot("ui_key", (np.sin(2 * np.pi * 1150 * t) + 0.4 * np.sin(2 * np.pi * 2300 * t)) * np.exp(-t * 130), -20)
t = np.arange(int(0.16 * SR)) / SR; x = band(rng.standard_normal(len(t)), 700, 5200) * (np.exp(-t * 180) + 0.7 * np.exp(-np.maximum(0, t - 0.055) * 160) * (t > 0.055)); shot("ui_unlock", x, -14)
wetline = np.tile(cue("loop_rain_door"), 3)[:int(11 * SR)]; shot("rain_line", np.tanh(band(wetline / rms(wetline) * 0.12, 320, 3000) * 2.5), -20)
print("made", LENGTH, "s;", len(subs), "subtitles")
