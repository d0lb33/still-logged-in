"""The car radio: Slack Water, one late-night programme from one tired woman, and the same records without her.

    /opt/miniconda3/bin/python3 tools/audio/radio.py cast        makes the voices (once)
    /opt/miniconda3/bin/python3 tools/audio/radio.py record      records what is missing, in the studio, one line at a time
    /opt/miniconda3/bin/python3 tools/audio/radio.py [make]      writes audio/radio/*.m4a and audio/radio/radio.json

Every voice and every note is ours. Takes are kept in build/score/takes. The records are built in RECORDS below; the
programme is cut together in PROGRAMME, which is also where its captions come from."""
import difflib, hashlib, json, re, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path
import numpy as np
import lab as L
from lab import N, T, U, SR, db

G = L.GAME; WORK = G / "build/score"; TAKES = WORK / "takes"; OUT = G / "audio/radio"; HEAR = G / "build/voice/hear"
FFMPEG = next(f for f in ("/opt/homebrew/bin/ffmpeg", "/opt/miniconda3/bin/ffmpeg") if Path(f).exists())


# ---------------------------------------------------------------- the studio
def ask(path, body=None, tries=4):
    base = (G / "build/voice/server").read_text().strip()
    for k in range(tries):
        try:
            q = urllib.request.Request(base + path, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(q, timeout=400) as f:
                return f.read()
        except urllib.error.HTTPError as e:
            if e.code == 422: print('   refused:', e.read()[:200]); raise
            time.sleep(4 * (k + 1))
        except OSError:
            time.sleep(4 * (k + 1))
    raise RuntimeError("the studio does not answer: " + path)


def load(p, sr=SR):
    r = subprocess.run([FFMPEG, "-loglevel", "error", "-i", str(p), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).astype(float)


def pitch(x):
    """Middle of the voice, in Hz, and how far it moves, in semitones."""
    x = L.low(x, 900)[:: 4]; sr = SR / 4; n = int(0.05 * sr); out = []
    top = np.abs(x).max()
    for i in range(0, len(x) - n, n // 2):
        w = x[i:i + n]
        if np.abs(w).max() < 0.15 * top: continue
        w = (w - w.mean()) * np.hanning(n); c = np.fft.irfft(np.abs(np.fft.rfft(w, 2 * n)) ** 2)[:n]
        a, b = int(sr / 420), int(sr / 65); k = a + int(np.argmax(c[a:b]))
        if c[k] > 0.42 * c[0]: out.append(sr / k)
    if len(out) < 5: return 0.0, 0.0
    return float(np.median(out)), float(12 * np.log2(np.percentile(out, 85) / np.percentile(out, 15)))


def cast(roles, tries=3):
    """roles: name -> (description, words, wanted pitch in Hz). Three auditions each; the nearest to what was asked is kept."""
    have = {v["character"] for v in json.loads(ask("/api/v1/voices"))["voices"]}; (WORK / "auditions").mkdir(parents=True, exist_ok=True)
    for name, (about, words, hz) in roles.items():
        if name in have: continue
        best = None
        for k in range(tries + 3):
            if best and k >= tries: break
            try: c = json.loads(ask("/api/v1/voice-previews", dict(description=about, preview_text=words)))
            except urllib.error.HTTPError: print("  ", name, "audition refused"); continue
            p = WORK / "auditions" / f"{name.replace(' ', '_')}_{k}.wav"; p.write_bytes(ask(c["audio_url"])); f, move = pitch(load(p))
            miss = abs(12 * np.log2(max(f, 30) / hz)) - 0.35 * min(move, 6); print(f"   {name} {k}: {f:.0f} Hz, moves {move:.1f} semitones", flush=True)
            if best is None or miss < best[0]: best = (miss, c["candidate_id"], f)
        ask("/api/v1/voices", dict(character=name, candidate_id=best[1])); print(name, f"cast at {best[2]:.0f} Hz", flush=True)


plain = lambda s: re.sub(r"\s+", " ", re.sub(r"\[.*?\]", "", s)).strip()
def bare(s):
    s = s.lower().replace("’", "'").replace("-", " ").replace("theatre", "theater").replace("harbour", "harbor").replace("alright", "all right").replace("okay", "ok").replace("10", "ten").replace("41", "forty one").replace("13", "thirteen").replace("12", "twelve").replace("11", "eleven")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z ]", "", s)).strip()


def key(who, text): return hashlib.sha1(f"{who}|{text}".encode()).hexdigest()[:14]


def record(who, text, n):
    p = TAKES / f"{key(who, text)}_{n}.wav"
    if not p.exists(): TAKES.mkdir(parents=True, exist_ok=True); p.write_bytes(ask("/api/v1/speech", dict(text=text, voice=who)))
    return p


def heard(paths):
    """What this Mac hears in each file. Kept beside the take, so it is asked once."""
    out, new = {}, []
    for p in paths:
        q = p.with_suffix(".txt")
        if q.exists(): out[p] = q.read_text()
        else: new.append(p)
    for i in range(0, len(new), 40):
        r = subprocess.run([str(HEAR), *map(str, new[i:i + 40])], capture_output=True, text=True)
        for l in r.stdout.splitlines():
            if l.startswith("{"): d = json.loads(l); p = Path(d["file"]); p.with_suffix(".txt").write_text(d["text"]); out[p] = d["text"]
    return out


def level(x, hop=0.01):
    n = N(hop); m = len(x) // n; return 10 * np.log10((x[:m * n].reshape(m, n) ** 2).mean(1) + 1e-12)


def trim(x, before=0.05, after=0.10, floor=36):
    e = level(L.high(x, 90)); on = np.where(e > max(np.percentile(e, 97) - floor, -58))[0]
    if len(on) == 0: return x
    y = x[max(0, on[0] * N(0.01) - N(before)):on[-1] * N(0.01) + N(after)].copy(); k = min(N(0.01), len(y) // 4); y[:k] *= np.linspace(0, 1, k); k = min(N(0.05), len(y) // 3); y[-k:] *= np.linspace(1, 0, k) ** 1.5
    return y


def judge(p, text, got, pace=0.50):
    """0 is perfect: the right words, no dead air, not rushed, not dragged, not clipped."""
    x = trim(load(p)); sec = len(x) / SR; want, got = bare(plain(text)), bare(got or ""); words = len(want.split())
    if not want: return abs(sec - 1.5) * 0.6 + (2 if len(got) > 12 else 0), sec, got
    c = (1 - difflib.SequenceMatcher(None, want.replace(" ", ""), got.replace(" ", "")).ratio()) * 6 + max(0, sec - (0.9 + words * pace)) * 1.6 + max(0, 0.13 * words + 0.1 - sec) * 4
    e = level(x); quiet = e < np.percentile(e, 95) - 32; run = best = 0
    for q in quiet: run = run + 1 if q else 0; best = max(best, run)
    return c + max(0, best * 0.01 - 0.5) * 2 + (1 if np.abs(x).max() > 0.995 else 0), sec, got


def session(lines, first=3, most=7, good=0.4):
    """lines: [(who, text)]. At least three takes of each, more of the ones that went wrong. One request at a time."""
    todo = list(dict.fromkeys(lines)); score = {t: {} for t in todo}
    for n in range(most):
        need = [t for t in todo if n < first or min(v[0] for v in score[t].values()) > good]
        if not need: break
        t0 = time.time(); got = [record(*t, n) for t in need]; ears = heard(got)
        for t, p in zip(need, got): score[t][p] = judge(p, t[1], ears.get(p))
        print(f"take {n + 1}: {len(need)} lines, {time.time() - t0:.0f} s", flush=True)
    for t, v in score.items():
        p = min(v, key=lambda q: v[q][0])
        if v[p][0] > 0.6: print(f"  weak {v[p][0]:.1f} {t[0]}: “{plain(t[1])}” heard “{v[p][2]}” {v[p][1]:.1f} s")


def best(who, text):
    """The best take there is, trimmed, at one loudness."""
    takes = sorted(TAKES.glob(key(who, text) + "_*.wav")); ears = heard(takes); p = min(takes, key=lambda q: judge(q, text, ears.get(q))[0]); x = trim(load(p)); return x * db(-20 - L.loudness(np.stack([x, x])))


# ---------------------------------------------------------------- who is talking
ROLES = {
    "Radio Ines": ("Warm smoky low female voice, sixty, American, late night radio, tired, kind, unhurried, close to the microphone.", "You should be asleep and so should I. Stay up with me a little while.", 165),
    "Radio Frank": ("Dry older American man, seventy, small town newsreader, precise, serious, a little frail, deadpan.", "Good evening. Here is the news from the harbour, such as it is.", 115),
    "Radio Wendell": ("Shy gentle older Black American man, sixty five, bus driver, soft, slow, a smile in his voice.", "I leave the lights on. You never know who is looking out of a window.", 105),
    "Radio Dot": ("Gruff American woman, sixty eight, runs a diner, hoarse, flat, impatient, fond underneath.", "Sit down, you are dripping on my floor. The soup is hot.", 190),
    "Radio Bright": ("Bright cheesy American man, forty, radio advert voice, big smile, too much energy.", "Come on down and see what everybody is talking about tonight.", 135),
}
I, F, W, D, B = "Radio Ines", "Radio Frank", "Radio Wendell", "Radio Dot", "Radio Bright"
NAMES = {I: "Ines, on the radio", F: "Frank, on the radio", W: "Wendell, on the phone", D: "Dot, on the radio", B: "An advert"}
SAY = dict(     # part: [(who, "[one direction] one sentence", seconds of silence after it)]
    hello=[(I, "[warm, tired, close to the microphone] This is Slack Water.", 0.6), (I, "[smiling, low] I'm Ines Calder, and you should be asleep.", 0.9), (I, "[dry, gentle] So should I.", 1.3),
           (I, "[soft, explaining] Slack water is the bit between the tides, when the harbor can't decide.", 0.6), (I, "[warm, low] We play records until it makes up its mind.", 1.1), (I, "[quiet, introducing a record] Start slow with me.", 0.2)],
    porch=[(I, "[contented, low] That was called Leave the Porch On.", 0.8), (I, "[amused] I don't know who's playing the guitar, and neither did he.", 1.4)],
    weather=[(I, "[mock formal, dry] Here is the weather.", 0.9), (I, "[deadpan] Rain.", 1.4), (I, "[reading, patient] Rain on the hill, rain on the quay, and rain in the bus station, which has a roof.", 0.9),
             (I, "[flat, amused] Tomorrow, showers, joining up.", 0.9), (I, "[confiding] There is a dry patch behind the Meridian Hotel, but it's mostly been taken.", 1.6), (I, "[soft] This next one hasn't got a beginning.", 0.2)],
    dot=[(D, "[gruff, reading from a card] Dot's All Night, on Lantern Street.", 0.35), (D, "[gruff, proud] Eggs, chowder, pie.", 0.45), (D, "[flat] Not together.", 0.6), (D, "[gruff, a little warmer] Sit as long as it rains.", 0.7), (D, "[turning away, to somebody else] Is that it?", 0.3)],
    arcade=[(B, "[bright advert voice] Tired of weather?", 0.25), (B, "[bright, sweeping] Come to the Lantern Arcade!", 0.25), (B, "[excited] Forty shops, one roof, and no puddles to speak of!", 0.15), (B, "[very fast, small print] Some puddles.", 0.4)],
    bills=[(I, "[dry] They pay for the electricity.", 0.9), (I, "[low, fond] Somebody bring the brushes in.", 0.2)],
    news1=[(I, "[quiet, professional] Here's Frank with the news, such as it is.", 1.0)],
    news2=[(F, "[measured, serious newsreader] A young woman has died after a fall at the Marlow theater.", 0.7), (F, "[measured, serious newsreader] It happened tonight, during its last ever show.", 0.8), (F, "[measured, serious newsreader] Police are treating it as an accident.", 1.0),
           (F, "[gentler, slower] We know her name, and we'll leave it with her family tonight.", 1.7), (F, "[measured newsreader, moving on] The council has looked again at the clock on the Flatiron.", 0.6), (F, "[deadpan] It remains four minutes slow.", 1.0),
           (F, "[measured newsreader] The funfair on Coast Row will not open this season.", 0.8), (F, "[deadpan] Or last season.", 1.2)],
    news3=[(I, "[quiet, sincere] Thank you, Frank.", 1.3), (I, "[soft, remembering] I saw my first picture at the Marlow.", 1.4), (I, "[very gentle, to one person] If you were there tonight, go home and put a lamp on.", 2.2)],
    call=[(I, "[brightening a little] There's somebody on the line.", 0.7), (I, "[warm] You're on Slack Water.", 0.8), (W, "[shy, on the telephone] Hello, Ines, it's the number forty-one.", 0.5), (I, "[delighted, low laugh] Wendell.", 0.6),
          (W, "[chuckling, shy] I'm at the end of the line with nobody on.", 0.6), (I, "[amused] Then why are you still driving?", 1.0), (W, "[thoughtful, gentle] Well, I leave the lights on.", 0.7), (W, "[gentle, slow] You look out of your window, and there's a bus, all lit up.", 0.8),
          (W, "[soft, embarrassed] I think that helps somebody.", 1.5), (I, "[moved, quiet] I think so too.", 1.1), (W, "[shy, changing the subject] Have you got the one with no words?", 0.6), (I, "[smiling] I've always got the one with no words.", 0.3)],
    basement=[(I, "[low, fond] Nobody knows who he is.", 0.9), (I, "[low, amused] He was in the basement when we moved in.", 1.0), (I, "[dry] On tape, I mean.", 1.5), (I, "[low, playful] Now something for the bass in your doors.", 0.2)],
    lost=[(I, "[reading a list, fond] Handed in tonight at the bus station.", 0.6), (I, "[reading a list, fond] One left shoe, a trombone, and a very good umbrella.", 1.1), (I, "[deadpan] The umbrella has gone again.", 1.7)],
    tide=[(I, "[slow, soft] High water is at ten to four.", 1.3), (I, "[very soft, kind] If you're driving round with nowhere to be, that's all right.", 1.2), (I, "[almost whispering, warm] I'll leave this on for you.", 0.3)],
)
LINES = [(w, t) for part in SAY.values() for w, t, _ in part]


# ---------------------------------------------------------------- the records
S = L.S; HZ = S.hz
def wob(n, rate, amount): k = max(4, int(n / SR * rate) + 3); return np.interp(np.linspace(0, 1, n), np.linspace(0, 1, k), L.rng.normal(0, amount, k))
def two(x): return np.stack([x, x]) if np.ndim(x) == 1 else x
def pads(m, notes, at, long, g, make=S.strings, **kw):
    for q, n in enumerate(notes): m.add(make(n, long, **kw), at, g, (q / max(1, len(notes) - 1) - 0.5) * 0.7, 0.35, "cinema")
def kick(g=1.0): t = T(0.32); return g * np.sin(TAU_ * np.cumsum(46 + 60 * np.exp(-t * 32)) / SR) * np.exp(-t * 11) * (1 - np.exp(-t * 900))
def rim(): return L.unit(L.strike(0.12, [(U(1650, 1750), 0.03, 1), (U(480, 520), 0.03, 0.6), (2900, 0.012, 0.4)], 0.3, 0.4))
def snare(): t = T(0.24); return L.unit(L.band(L.noise(0.24), 900, 7200, 1) * np.exp(-t * 20) + 0.8 * np.sin(TAU_ * 186 * t) * np.exp(-t * 26))
def hat(long=0.05): return L.unit(L.high(L.noise(long + 0.03), 6200) * np.exp(-T(long + 0.03) * (3.2 / long)))
TAU_ = 2 * np.pi


def gtr(note, long, *a): return S.guitar(note, (882 * int(np.ceil(long * 50)) + 0.2) / SR, *a)


def croon(notes, sec, vowels=("oo", "oh", "ah"), vib=34, body=1.0, slop=0.0, breath=0.05, tongue=0.25):
    """A man singing with his mouth nearly shut. notes: [(start, midi, vowel index, loud)]; a None note is a breath.
    Scoops into each note, holds it straight, then lets it shake. slop: how drunk he is."""
    t = T(sec); n = len(t); note = np.full(n, float(next(q[1] for q in notes if q[1]))); loud = np.zeros(n); mix_ = np.zeros((len(vowels), n)); shake = np.zeros(n); last = None
    for i, (at, m, v, g) in enumerate(notes):
        a = N(at); b = min(n, N(notes[i + 1][0]) if i + 1 < len(notes) else n)
        if m is None or a >= n: last = None; continue
        u = t[a:b] - at; lean = (last if last is not None else m - U(1.2, 2.2)); e = 1 - np.exp(-u / (0.055 if last is None else 0.045)); drop = slop * 0.7 * np.sin(1.3 * u + i)
        note[a:b] = lean + (m - lean) * e + drop; loud[a:b] = g * (0.8 + 0.2 * np.sin(np.pi * np.clip(u / (u[-1] + 0.01), 0, 1))); mix_[v, a:b] = 1; shake[a:b] = np.clip((u - 0.32) / 0.6, 0, 1); last = m
    for at, m, v, g in notes: loud *= 1 - tongue * np.exp(-((t - at) / 0.055) ** 2)      # each note is begun, not switched to
    def smooth(x, s): k = N(s) | 1; w = np.hanning(k); return np.convolve(np.pad(x, k // 2, "edge"), w / w.sum(), "valid")
    loud = smooth(loud, 0.07) * (1 + wob(n, 3, 0.06 + 0.12 * slop)); mix_ = np.stack([smooth(q, 0.12) for q in mix_]); shake = smooth(shake, 0.1)
    f = HZ(note + (vib * shake * np.sin(TAU_ * 5.4 * t + 1.2 * np.sin(1.1 * t)) + wob(n, 6, 7 + 16 * slop)) / 100); p = np.cumsum(f * (1 + 0.004 * L.low(L.rng.standard_normal(n), 200))) / SR % 1
    # The folds close faster than they open; louder is brighter.
    src = np.where(p < 0.60, np.maximum(0, np.sin(np.pi * p / 0.60)) ** 1.6 * (p / 0.6) ** 0.6, 0); src = src - S.low(src, 40, 1); edge = np.diff(src, prepend=0) * SR / 900; src = 0.55 * src + (0.35 + 0.5 * loud) * edge; src += breath * L.rng.standard_normal(n) * (0.3 + 0.7 * (p < 0.6))
    form = dict(m=((250, 5, 1.0), (1050, 9, 0.07), (2250, 11, 0.04)), oo=((320, 6, 1.0), (790, 9, 0.30), (2300, 12, 0.05)), oh=((450, 6, 1.0), (840, 8, 0.52), (2500, 12, 0.10)), ah=((660, 7, 1.0), (1090, 9, 0.62), (2550, 12, 0.20)))
    y = sum(w * sum(g * S.ring(src, c * body, q) for c, q, g in form[v]) for v, w in zip(vowels, mix_)); y += 0.10 * S.ring(src, 2850 * body, 9) * loud
    return S.high(y, 80) * loud


def porch():
    """Leave the Porch On. Slow soul in twelve, a little behind itself."""
    e = 0.305; bar = 12 * e; n = 23; m = S.Mix(n * bar + 5); G = [(39, (55, 58, 63)), (36, (55, 58, 60)), (41, (53, 56, 60)), (46, (53, 56, 62)), (39, (55, 58, 63)), (43, (55, 58, 62)), (44, (56, 60, 63)), (46, (56, 58, 62))]
    for b in range(n):
        lo, ch = G[b % 8]; o = b * bar; late = lambda a=0.012: L.rng.normal(0.008, a)
        if b == n - 1: lo, ch = 39, (55, 58, 63, 67)
        for k, q in enumerate((0, 1, 2, 1, 0, 1, 2, 1, 0, 1, 2, 1) if b < n - 1 else (0, 1, 2)): m.add(gtr(ch[q] + (12 if q == 0 else 0), 1.6, 4.9, 0.5, 0.35), o + k * e + max(0, late()), 0.16 * U(0.75, 1.1), -0.35, 0.35, "spring")
        if b == n - 1: m.add(S.bass(lo - 12, 4), o, 0.5, 0, 0.05, "booth"); pads(m, ch[:3], o, 5, 0.13, S.reed, attack=0.05, release=2.5); break
        m.add(S.bass(lo - (12 if lo > 40 else 0), 2.4), o + late(), 0.55, 0, 0.05, "booth"); m.add(S.bass(lo + 7 - 12, 1.3), o + 7 * e + late(), 0.36, 0, 0.05, "booth"); m.add(S.bass(G[(b + 1) % 8][0] - 12 + (0 if lo > 40 else 1), 0.7), o + 11 * e, 0.30, 0, 0.05, "booth")
        if b >= 2:
            m.add(kick(), o + late(0.006), 0.42); m.add(kick(0.6), o + 5 * e + late(0.006), 0.42)
            for h in (3, 9): m.add(rim() * 0.6 + 0.4 * two(snare())[0][: N(0.12)], o + h * e + 0.014, 0.15, 0.05, 0.4, "cinema")
            for h in range(12): m.add(S.brush(0.12, 4200, 10500, 14), o + h * e + late(0.004), 0.045 * (1.3 if h % 3 == 0 else 0.7), 0.3)
        if b >= 4: pads(m, ch, o, bar * 1.02, 0.055, S.reed, attack=0.12, release=0.4)
        if 12 <= b < 20: pads(m, [c + 12 for c in ch[:2]], o, bar + 0.8, 0.11, S.choir, attack=0.5, release=0.8, singers=4)
    # The song itself, on a guitar that leaves room for a singer who never arrives.
    tune = [(4, 0, 70, 1.2), (4, 4, 67, .8), (4, 6, 68, .6), (4, 7, 67, 1.6), (5, 2, 63, .8), (5, 5, 65, .7), (5, 6, 67, 2.4), (6, 3, 68, .7), (6, 5, 67, .6), (6, 6, 65, 1.6), (7, 1, 62, .8), (7, 3, 65, 2.2), (8, 0, 70, 1.2), (8, 4, 72, .8), (8, 6, 70, 2.0), (9, 3, 67, .8), (9, 6, 70, 2.0), (10, 1, 72, .7), (10, 3, 75, 1.8), (10, 8, 72, 1.0), (11, 0, 70, .8), (11, 2, 68, .7), (11, 4, 65, 2.4),
            (14, 0, 72, 1.6), (14, 5, 74, .7), (14, 6, 75, 2.2), (15, 3, 74, .8), (15, 6, 70, 2.2), (17, 6, 67, .7), (17, 8, 70, 2), (18, 3, 72, .8), (18, 5, 75, 2.4), (19, 0, 74, 1), (19, 3, 72, 1), (19, 6, 70, 2), (20, 3, 67, .8), (20, 6, 70, 1.2), (21, 0, 68, 1.2), (21, 4, 67, .7), (21, 6, 65, 1.8), (22, 0, 63, 4)]
    for b, k, note, long in tune: m.add(gtr(note, long + 0.8, 5.2, 0.28, 0.75), b * bar + k * e + L.rng.normal(0.02, 0.015), 0.30 * U(0.85, 1.05), 0.2, 0.45, "spring")
    return m.render()


def loops_():
    """No beginning: three short tapes of different lengths, going round until they wear out."""
    import score as C
    sec = 104; out = np.zeros((2, N(sec)))
    for long, notes, make, lv, wear in ((11.3, [(0.2, 65), (3.1, 72), (6.9, 70)], "piano", 0, 7), (8.7, [(0.0, 53), (4.2, 60)], "choir", -7, 9), (13.9, [(0.5, 77), (5.0, 79), (9.2, 74)], "bow", -8, 12), (17.2, [(0.0, 41), (8.6, 46)], "low", -5, 6)):
        m = S.Mix(long, True)
        for at, q in notes:
            if make == "piano": m.add(C.felt(q, 7, 0.4), at, 0.6, 0, 0.7, "hall")
            if make == "choir": m.add(S.choir(q, 5.4, 1.6, 2.2), at, 0.5, 0.2, 0.8, "hall")
            if make == "bow": m.add(C.bow(q, 5.2, C.swell(5.2, 0.4)), at, 0.5, -0.3, 0.9, "hall")
            if make == "low": m.add(C.bow(q, 9.5, C.swell(9.5, 0.45), 0.2), at, 0.7, 0, 0.5, "cinema")
        x = C.worn(m.render(), wear, True, 4600, -52); x = x / x.std() * db(lv); y = np.tile(x, int(sec / long) + 2)[:, L.rng.integers(0, x.shape[1]):][:, :N(sec)]; u = np.linspace(0, 1, y.shape[1])
        y = y * (1 - u) + L.low(y, 1300, 1) * u * (1 - 0.35 * np.clip(L.drift(sec, 1.1, -1.5, 1), 0, 1)); out += y
    t = np.linspace(0, sec, out.shape[1]); return out * np.minimum(1, np.minimum(t / 7, (sec - t) / 11)) ** 1.3


def brushes():
    """Three people in a room, one of them asleep. Bass, vibraphone, wire brushes."""
    q = 0.60; bars = 33; m = S.Mix(bars * 4 * q + 4); sw = lambda b, k: (b * 4 + int(k) + (0.64 if k % 1 else 0)) * q
    F = [((41, 45, 48, 50), (56, 60, 63, 67)), ((46, 50, 53, 52), (56, 60, 62, 67)), ((39, 43, 46, 48), (55, 58, 62, 65)), ((44, 48, 51, 50), (55, 60, 63, 67)), ((38, 41, 44, 43), (53, 56, 60, 65)), ((43, 47, 50, 49), (53, 56, 59, 63)), ((36, 39, 43, 45), (55, 58, 62, 63)), ((36, 34, 38, 40), (55, 58, 63, 67))]
    for b in range(bars):
        walk, ch = F[b % 8]
        if b == bars - 1: m.add(S.bass(24 + 12, 4), sw(b, 0), 0.6, 0, 0.1, "booth"); pads(m, (55, 58, 62, 67), sw(b, 0.0), 4, 0.16, S.vibes); break
        for k in range(4): m.add(S.bass(walk[k], 1.1), sw(b, k) + L.rng.normal(0.004, 0.008), 0.52 * U(0.85, 1.05), -0.05, 0.10, "booth")
        for k in (0, 2): m.add(S.brush(1.15, 1700, 8200, 2.2), sw(b, k), 0.10, 0.25, 0.12, "booth")      # round and round
        for k in (1, 1.5, 3, 3.5) if b % 4 != 3 else (1, 2.5, 3, 3.5): m.add(S.brush(0.16, 2600, 9500, 12), sw(b, k), 0.16 * (1 if k % 1 == 0 else 0.55), 0.2, 0.15, "booth")
        if b % 2 == 1: m.add(hat(0.03) * 0.7, sw(b, 1), 0.06, 0.35); m.add(hat(0.03), sw(b, 3), 0.06, 0.35)
        for k in ((1.5, 3) if b % 2 else (0, 2.5)):
            import score as C
            if 2 <= b: [m.add(C.felt(n_, 1.4, 0.34), sw(b, k) + 0.006 * j, 0.16, -0.35, 0.25, "booth") for j, n_ in enumerate(ch)]
    tune = [(0, 0, 67), (0, 1.5, 70), (0, 3, 72), (1, 1.5, 67), (1, 3, 65), (2, 0, 63), (2, 2.5, 65), (2, 3.5, 67), (3, 2, 62), (4, 0, 65), (4, 1.5, 68), (4, 3, 72), (5, 1, 71), (5, 2.5, 68), (6, 0, 67), (6, 2.5, 63), (7, 1, 62), (7, 2.5, 60)]
    solo = [(16, 0, 75), (16, 1, 74), (16, 1.5, 72), (16, 2.5, 70), (16, 3.5, 67), (17, 1, 68), (17, 2, 70), (17, 2.5, 74), (17, 3.5, 72), (18, 1.5, 70), (18, 2, 67), (18, 3, 65), (18, 3.5, 67), (19, 1.5, 72), (19, 3, 75), (20, 0, 77), (20, 1.5, 75), (20, 2.5, 72), (20, 3, 68), (21, 0.5, 71), (21, 1.5, 74), (21, 2, 77), (21, 3.5, 74), (22, 0, 75), (22, 2.5, 70), (22, 3, 67), (23, 1, 70), (23, 1.5, 68), (23, 2.5, 67)]
    for off in (0, 8, 24): solo += [(b + off, k, n_) for b, k, n_ in tune if b + off < bars - 1]
    for b, k, n_ in solo:
        if b < 16 and b >= 8 and U(0, 1) < 0.15: continue
        m.add(S.vibes(n_, 3.2, 4.2), sw(b, k) + L.rng.normal(0.012, 0.010), 0.30 * U(0.75, 1.05), 0.15, 0.3, "cinema")
    return m.render()


def echo_(x, step, back=0.55, top=2200, turns=7):
    """Tape delay: each time round it is darker."""
    d = N(step); y = np.zeros((2, x.shape[1])); z = x.copy()
    for k in range(turns):
        z = np.pad(z, ((0, 0), (d, 0)))[:, : x.shape[1]] * back; z = np.tanh(L.high(L.low(z, top, 1), 190, 1) * 1.2) / 1.2; y += z if k % 2 else z[::-1]
    return y


def dub():
    """Bass, and what is left of the rest."""
    q = 60 / 74; bars = 27; sec = bars * 4 * q + 5; dry, send = S.Mix(sec), S.Mix(sec); at = lambda b, k: (b * 4 + k) * q
    R1, R2 = [(0, 33, 1.4), (1.5, 33, .35), (2, 36, .7), (2.75, 40, .5), (3.25, 38, .5)], [(0.5, 38, .9), (1.5, 41, .6), (2.25, 40, .5), (3, 36, .5), (3.5, 35, .35)]
    for b in range(bars):
        o = L.rng.normal(0, 0.004); thin = b in (10, 11, 20)
        for k, n_, long in (R1 if b % 2 == 0 else R2):
            t = T(long * q + 0.08); f = HZ(n_); w = np.sin(TAU_ * f * t) + 0.42 * np.sin(2 * TAU_ * f * t) + 0.16 * np.sin(3 * TAU_ * f * t); dry.add(np.tanh(1.3 * w) * S.adsr(len(t), 0.008, 0.07), at(b, k) + o, 0.50)
        if b >= 2 and not thin:
            dry.add(kick(), at(b, 2), 0.62); s = two(rim())[0]; dry.add(s, at(b, 2) + 0.004, 0.24, 0.1, 0.5, "spring")
            for h in range(8): dry.add(hat(0.035 if h % 2 == 0 else 0.09), at(b, h / 2 + (0.06 if h % 2 else 0)), 0.05 if h % 2 else 0.032, 0.35)
        ch = (57, 60, 64) if b % 4 < 2 else (57, 62, 65)
        for k in (1, 3) if not thin else (1,):
            for n_ in ch: x = S.reed(n_, 0.14, 0.004, 0.05); dry.add(x, at(b, k + 0.02), 0.12, -0.3, 0.25, "spring"); (send.add(x, at(b, k + 0.02), 0.26, -0.3) if b % 4 == 3 or thin else None)
        if b % 8 == 7: send.add(two(rim())[0], at(b, 3), 0.6, 0.2); send.add(snare(), at(b, 3.5), 0.22, 0.2)
    for b, k, n_, long in ((4, 0, 76, 1.2), (4, 1.5, 74, .4), (4, 2, 72, 1.6), (6, 0, 69, .8), (6, 1, 72, .4), (6, 1.5, 74, 2), (12, 0, 81, 1.2), (12, 1.5, 79, .4), (12, 2, 76, 1.8), (14, 0, 74, .8), (14, 1, 76, .5), (14, 2, 72, 1.8), (17, 2, 69, 1.6), (18, 1, 72, 1), (21, 0, 76, 1.4), (21, 2, 74, .5), (21, 2.5, 72, 1.4), (23, 0, 69, 3)):      # a melodica with a sore throat
        x = S.reed(n_, long * q, 0.05, 0.09); x = np.tanh(L.band(x, 380, 3600, 1) * 2.4) * 0.5 + 0.02 * L.band(L.noise(len(x) / SR), 1500, 5000, 1)[: len(x)]; dry.add(x, at(b, k), 0.22, 0.25, 0.4, "spring"); send.add(x, at(b, k), 0.20, 0.25)
    d = dry.render(); w = echo_(send.render(), q * 0.75, 0.62); w += 0.4 * echo_(d * 0.12, q * 1.5, 0.5); t = np.linspace(0, sec, d.shape[1]); return (d + w) * np.minimum(1, (sec - t) / 7).clip(0, 1)


def nobody():
    """An old waltz. The words were never written down, so he hums them."""
    import score as C
    q = 0.66; bars = 36; m = S.Mix(bars * 3 * q + 4); at = lambda b, k=0: (b * 3 + k) * q
    H = [(48, (55, 60, 64)), (45, (57, 60, 64)), (50, (57, 60, 65)), (43, (55, 59, 65)), (52, (55, 59, 62)), (45, (55, 61, 64)), (50, (56, 60, 65)), (43, (55, 59, 65))]
    for b in range(bars):
        lo, ch = H[(b - 4) % 8] if b >= 4 else ((48, (55, 60, 64)), (50, (57, 60, 65)), (48, (55, 60, 64)), (43, (55, 59, 65)))[b]
        if b == bars - 1: lo, ch = 48, (55, 60, 64)
        m.add(S.bass(lo - 12, 1.8), at(b), 0.40, 0, 0.1, "cinema")
        for k in (1, 2): [m.add(C.felt(n_, 1.1, 0.42), at(b, k) + 0.008 * j, 0.13, -0.3, 0.3, "cinema") for j, n_ in enumerate(ch)]
        pads(m, [n_ + (12 if j == 0 else 0) for j, n_ in enumerate(ch)], at(b) - 0.1, 3 * q + 1.0, 0.085, S.strings, attack=0.5, release=0.9, bright=1900, players=6, vibrato=16)
        if b < 4: m.add(S.tine((76, 77, 79, 74)[b], 2, 0.5), at(b, 0), 0.10, 0.4, 0.4, "cinema"); m.add(S.tine((79, 81, 76, 71)[b], 2, 0.4), at(b, 1.5), 0.07, 0.4, 0.4, "cinema")
    A = [(0, 0, 52, 0), (0, 2, 55, 1), (1, 0, 60, 2), (1, 2, 59, 1), (2, 0, 57, 1), (2, 2, 53, 0), (3, 0, 55, 2), (4, 0, 59, 2), (4, 2, 57, 1), (5, 0, 61, 2), (5, 2, 57, 1), (6, 0, 60, 2), (6, 1, 58, 1), (6, 2, 57, 0), (7, 0, 55, 1)]
    B_ = [(0, 0, 64, 2), (0, 2, 62, 1), (1, 0, 60, 2), (1, 2, 57, 1), (2, 0, 62, 2), (2, 2, 60, 1), (3, 0, 59, 1), (4, 0, 55, 0), (4, 1, 59, 1), (4, 2, 62, 2), (5, 0, 61, 2), (5, 2, 64, 2), (6, 0, 65, 2), (6, 2, 60, 1), (7, 0, 59, 1)]
    v = []
    for start, part in ((4, A), (12, A), (20, B_), (28, A[:10])):
        v += [(at(b + start, k) + L.rng.normal(0.03, 0.03), n_, w, U(0.65, 0.95)) for b, k, n_, w in part]
        if start < 28: v.append((at(start + 7, 2.2), None, 0, 0))
    v += [(at(34, 0), 55, 1, 0.8), (at(34, 1.5), 59, 1, 0.8), (at(35, 0), 60, 0, 0.85), (at(36, 1.2), None, 0, 0)]
    m.add(croon(v, at(36, 2)), 0, 0.52, 0, 0.22, "cinema"); x = m.render().mean(0)
    # A seventy-eight, played too often: narrow, a hump in the middle, and once a turn a scratch.
    x = np.tanh(shape_(x / x.std() * 0.16, lambda f: L.hp(180, 2)(f) * L.lp(3900, 2)(f) * (1 + 0.7 * L.hump(1500, 0.8)(f))) * 1.6) / 1.4; n = len(x); t = T(n / SR)[:n]; x = np.interp(np.arange(n) + 26 * np.sin(TAU_ * 1.3 * t[:n]) + 9 * wob(n, 8, 1), np.arange(n), x)
    for k in range(int(n / SR * 1.3)): L.put(x, L.click(0.02, 900, 3800, 4, 0.002, 0.15, 0.8), k / 1.3 + 0.31, 0.035 * U(0.5, 1))
    for _ in range(int(n / SR * 11)): L.put(x, L.click(0.012, 900, 5200, 3, 0.0015, 0.12, 1.0), U(0, n / SR - 0.05), 0.05 * U(0.05, 1) ** 3)
    return two(x + 0.006 * L.band(L.rng.standard_normal(n), 500, 5200, 1))


def shape_(x, gain): return L.shape(np.pad(x, (0, 8192))[None], gain)[0][: len(x)]


def ebb():
    """The one she talks over: a harmonium, a glockenspiel with a note missing, the sea if you like."""
    import score as C
    q = 0.92; bars = 27; m = S.Mix(bars * 3 * q + 6); at = lambda b, k=0: (b * 3 + k) * q; H = [(41, (57, 60, 65)), (46, (58, 62, 65)), (38, (57, 62, 65)), (36, (55, 60, 64)), (34, (58, 62, 65)), (41, (57, 60, 65)), (43, (58, 62, 67)), (36, (58, 60, 64))]
    for b in range(bars):
        lo, ch = H[b % 8] if b < bars - 1 else (41, (57, 60, 65)); long = 3 * q + 0.35 + (4 if b == bars - 1 else 0)
        for n_ in (lo + 12, *ch):
            x = S.reed(n_, long, 0.35, 0.4 if b < bars - 1 else 3); x = x * (1 + 0.10 * np.sin(TAU_ * 0.55 * T(len(x) / SR)[: len(x)] + n_)); m.add(x + 0.012 * L.band(L.noise(len(x) / SR + 0.01), 700, 3500, 1)[: len(x)] * S.adsr(len(x), 0.4, 0.4), at(b), 0.075, 0, 0.3, "cinema")
        if b % 8 == 0: m.add(L.unit(L.strike(0.3, L.loose_modes(160, 900, 9, 0.03, 0.6), 4, 0.5)), at(b) - 0.12, 0.03)      # the pedals
    for b, k, n_ in ((1, 0, 81), (1, 2, 77), (2, 1, 76), (4, 0, 74), (4, 2, 77), (5, 0, 81), (6, 1, 79), (7, 2, 76), (9, 0, 81), (9, 2, 84), (10, 1, 81), (12, 0, 77), (12, 1, 79), (13, 0, 81), (14, 2, 74), (17, 0, 81), (17, 2, 77), (18, 1, 76), (20, 0, 74), (21, 0, 77), (22, 1, 79), (23, 2, 76), (26, 0, 77)): m.add(S.tine(n_, 3.4, 0.35), at(b, k) + L.rng.normal(0.01, 0.015), 0.13, 0.25, 0.6, "hall")
    return m.render()


RECORDS = dict(porch=(porch, "Leave the Porch On"), loops=(loops_, "Untitled, no beginning"), brushes=(brushes, "Somebody Bring the Brushes In"), nobody=(nobody, "The one with no words"), dub=(dub, "Bass in Your Doors"), ebb=(ebb, "High Water at Ten to Four"))


def press(name):
    """One record, kept in build/score/work, so the programme can be cut again without playing it all again."""
    L.seed("radio/" + name); x = RECORDS[name][0](); x = L.shape(np.pad(x, ((0, 0), (0, 8192))), lambda f: (1 - 0.62 / (1 + (f / 120) ** 2)) * L.hp(42, 2)(f))[:, : x.shape[1]]; x = L.S.limit(x * db(-20 - L.loudness(x)), -3); np.save(WORK / "work" / f"{name}.npy", x.astype(np.float32)); return name, x.shape[1] / SR


# ---------------------------------------------------------------- the desk
def telephone(x):
    p = subprocess.run([FFMPEG, "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0", "-ar", "8000", "-c:a", "libopus", "-b:a", "9k", "-application", "voip", "-f", "ogg", "pipe:1"], input=np.tanh(L.band(x, 300, 3300, 2) * 2.6).astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    y = np.frombuffer(subprocess.run([FFMPEG, "-loglevel", "error", "-i", "pipe:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], input=p, capture_output=True, check=True).stdout, np.float32).astype(float); return np.pad(y, (0, max(0, len(x) - len(y))))[: len(x)] * 0.8


def squash(x, at=-26, ratio=3.0):
    w = np.exp(-np.arange(N(0.12)) / N(0.03)); e = 10 * np.log10(L.S.signal.fftconvolve(x ** 2, w / w.sum())[: len(x)].clip(0) + 1e-10); return x * db(-np.maximum(0, e - at) * (1 - 1 / ratio))


def mike(who, x):
    """Ines is on top of the microphone in a room full of records; Frank is across the desk; Wendell is on the telephone."""
    if who == W: y = telephone(x)
    elif who == I: y = squash(x + 0.35 * L.low(x, 210, 1), -28, 3.5)
    elif who == F: y = squash(L.high(x, 95, 1) + 0.12 * L.S.signal.fftconvolve(x, L.S.room("booth")[0])[: len(x)], -26, 3)
    else: y = squash(L.high(x, 120, 1), -30, 5)
    return y * db(-18 - L.loudness(two(y)))


def cut():
    """The programme, start to finish, on one strip. What Ines says goes over the ends and the beginnings of the records, as it should."""
    rec = {n: np.load(WORK / "work" / f"{n}.npy").astype(float).mean(0) for n in RECORDS}; long = 900; voice, music, bits = np.zeros(N(long)), np.zeros(N(long)), np.zeros(N(long)); said, played, t = [], [], 0.6; L.seed("desk")
    def talk(part, at):
        for who, text, gap in SAY[part]:
            x = mike(who, best(who, text)); L.put(voice, x, at); said.append(dict(at=round(at, 2), to=round(at + len(x) / SR + 0.25, 2), who=NAMES[who], text=plain(text))); at += len(x) / SR - 0.12 + gap
        return at
    def spin(name, at, fade_in=0.0, end=None, fade_out=0.05):
        x = rec[name][: None if end is None else N(end)].copy(); a = N(fade_in); b = N(fade_out)
        if a: x[:a] *= np.sin(np.linspace(0, np.pi / 2, a))
        x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b)); L.put(music, x, at); played.append(dict(at=round(at, 2), to=round(at + len(x) / SR, 2), title=RECORDS[name][1])); return at + len(x) / SR
    needle = lambda at: (L.put(bits, L.unit(L.strike(0.3, L.loose_modes(90, 700, 9, 0.05, 0.6), 3, 0.6)), at, 0.05), [L.put(bits, L.click(0.012, 900, 5200, 3, 0.0015, 0.12, 1), at + U(0, 1.1), 0.03 * U(0.1, 1)) for _ in range(14)])
    cup = lambda at: L.put(bits, L.unit(L.strike(0.3, L.plate(1350, 0.9, 14, 0.09, 5200, 0.3), 0.4, 0.3)), at, 0.035); chair = lambda at: L.put(bits, L.unit(L.stick(0.4, lambda u: 60 + 90 * u, L.loose_modes(240, 1200, 9, 0.04, 0.5), 0.15, 0.5, lambda u: np.sin(np.pi * u / 0.4))), at, 0.025)
    # The jingle: a buoy, twice, and a tide going out. It is all they could afford.
    for at, n_, g in ((0, 65, 1), (1.05, 72, 0.8), (1.6, 70, 0.6)): L.put(bits, S.tine(n_, 4, 0.5).mean(0) + 0.5 * L.S.vibes(n_ - 12, 4).mean(0), t + at, 0.10 * g)
    L.put(bits, L.unit(L.band(L.noise(4.5), 300, 3200, 1) * np.interp(T(4.5), [0, 1.2, 4.5], [0, 1, 0]) ** 2), t + 0.3, 0.05); t = talk("hello", t + 3.0); needle(t - 1.6)
    t = spin("porch", t - 0.9); t = talk("porch", t - 5.2); cup(t - 1.0); t = talk("weather", t); t0 = t; t = spin("loops", t - 6.0, 4.0)
    t = talk("dot", t - 0.6); L.put(bits, L.unit(L.strike(0.5, L.bar(2150, 5, 0.5, 9000, 0.2), 0.15, 0.3)), t - 0.1, 0.05); t += 0.5; a0 = t; t = talk("arcade", t + 0.7); played_ad = (a0, t); t = talk("bills", t + 0.6); chair(t - 1.2)
    t = spin("brushes", t - 0.2); t = talk("news1", t - 1.6); t = talk("news2", t); t = talk("news3", t); chair(t - 1.4)
    t = talk("call", t); needle(t - 0.4); t = spin("nobody", t + 0.3); t = talk("basement", t - 1.5); t = spin("dub", t - 0.4); t = talk("lost", t - 4.0); e0 = t - 2.0; e1 = spin("ebb", e0, 1.5); talk("tide", t + 9.0); t = e1 + 1.4
    # The arcade's own music: cheerful, and it does not last.
    j = S.Mix(max(6, played_ad[1] - played_ad[0] + 0.5)); [j.add(S.reed(n_, 0.16, 0.006, 0.05), 0.24 * k, 0.16) for k, n_ in enumerate(([60, 64, 67, 72, 67, 64, 69, 72, 74, 72, 69, 65, 67, 71, 74, 79] * 6)[: int((played_ad[1] - played_ad[0]) / 0.24)])]; x = j.render().mean(0); music[N(played_ad[0]):N(played_ad[0]) + len(x)] += x * db(-27 - L.loudness(two(x)))
    n = N(t); v, u, b = voice[:n], music[:n], bits[:n]; open_ = even((level_line(v) > -46).astype(float), np.ones(N(0.5))) > 1e-4; duck = even(open_.astype(float), np.hanning(N(0.7)))
    x = v + u * db(-11 * duck) + b; room = L.band(L.rng.standard_normal(n), 90, 5000, 1) * db(-66); x = squash(x + room, -22, 2.2); x = L.high(L.low(x, 9500, 2), 70, 1); return x, sorted(said, key=lambda q: q["at"]), sorted(played, key=lambda q: q["at"])


def even(x, w): return L.S.signal.fftconvolve(x, w / w.sum(), "same")[: len(x)]
def level_line(x): c = even(x ** 2, np.ones(N(0.03))).clip(0); return 10 * np.log10(c + 1e-12)


def finish(x, lufs, name, kbps):
    x = two(x)[:1].repeat(2, 0) if np.ndim(x) == 2 else two(x)
    for _ in range(3): x = L.S.limit(x * db(lufs - L.loudness(x)), -2)
    L.write(OUT / name, x[0], kbps); return len(x[0]) / SR


def make(again=True):
    import multiprocessing as mp
    (WORK / "work").mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    want = [n for n in RECORDS if again or not (WORK / "work" / f"{n}.npy").exists()]
    with mp.Pool(6) as pool: [print(f"  {n} {s:.0f} s") for n, s in pool.imap_unordered(press, want)]
    x, said, played = cut(); sec = finish(x, -18, "slack_water.m4a", 72)
    # The other end of the dial: the same records after midnight, nobody between them.
    m = np.zeros(N(700)); t, order = 0.0, []
    for n in ("loops", "ebb", "porch", "nobody", "brushes", "dub"):
        y = np.load(WORK / "work" / f"{n}.npy").astype(float).mean(0); a = N(1.5); y[:a] *= np.linspace(0, 1, a); y[-N(3):] *= np.linspace(1, 0, N(3)); L.put(m, y, t); order.append(dict(at=round(t, 2), to=round(t + len(y) / SR, 2), title=RECORDS[n][1])); t += len(y) / SR - 1.0
    m = L.high(L.low(squash(m[: N(t)] + db(-66) * L.band(L.rng.standard_normal(N(t)), 90, 5000, 1), -22, 2.2), 9500, 2), 70, 1); other = finish(m, -19, "after_hours.m4a", 64)
    (OUT / "radio.json").write_text(json.dumps(dict(stations=[dict(id="slack", name="Slack Water", dial="91.4", file="slack_water.m4a", seconds=round(sec, 3), lines=said, music=played), dict(id="after", name="After Hours", dial="103.9", file="after_hours.m4a", seconds=round(other, 3), lines=[], music=order)]), ensure_ascii=False, indent=1) + "\n")
    print(f"Slack Water {sec / 60:.1f} min, {sum(q['to'] - q['at'] for q in said):.0f} s of talk; After Hours {other / 60:.1f} min")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "make"
    if what == "cast": cast(ROLES)
    elif what == "record": session(LINES)
    elif what == "cut": make(False)
    else: make()
