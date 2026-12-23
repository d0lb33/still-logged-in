"""Cuts the chosen runs into the game's lines and puts each voice in its place.   mix.py
build/voice/clean/ID.wav: the line alone, mono (faces, the recording). audio/voice/ID.m4a: the voice itself, mono, which the game puts where the person is. audio/voice/ID_air.m4a: the room around it, stereo, which stays put when the head turns.
Levels: one gain for a whole run, so that a line said low stays low. cuts.json: which run and take each line was cut from, and where."""
import json, re, sys, subprocess, numpy as np
from pathlib import Path
import studio as S, ear as E, cut as C, room as Q, voices as V, lips as Lp, perform as P, two
from scipy import signal
SR = 48000; db = lambda x: 10 ** (x / 20)
LOUD = dict(V.LOUD); LOUD.update(car=-19.5, car_near=-20.5, lobby=-21, booth=-21, stairs=-21.5, room=-22, close=-21, street=-21, street_near=-20.5)
def words_in(x, a, b, phr, H):
    """When each phrase begins and ends, in seconds from a: every sound is found again in the slice."""
    y = x[int(a * SR):int(b * SR)]; W = [w for p in phr for w in Lp.words(E.V.plain(p))]; n = [len(Lp.words(E.V.plain(p))) for p in phr]
    if not W: return [(0.0, len(y) / SR)] * len(phr)
    G = [(w, q["a"] + (q["b"] - q["a"]) * i / len(ws) - a, q["a"] + (q["b"] - q["a"]) * (i + 1) / len(ws) - a) for q in H.get("words", []) for ws in [Lp.words(q["w"])] if ws for i, w in enumerate(ws)]; G = [g for g in G if g[2] > -.1 and g[1] < b - a + .1]; import difflib; sp = [None] * len(W); T = b - a
    for i, j, k in difflib.SequenceMatcher(None, W, [g[0] for g in G], False).get_matching_blocks():
        for m in range(k): sp[i + m] = (max(0, G[j + m][1]), min(T, G[j + m][2]))
    for i in range(len(sp)):
        if sp[i] is None: lo = max([q[1] for q in sp[:i] if q] + [0]); hi = min([q[0] for q in sp[i + 1:] if q] + [T]); sp[i] = (min(lo, hi), max(lo, hi))
    X = Lp.features(y); r = Lp.align(X, [Lp.said(w)[0] for w in W], Lp.ear_of("all").score(X), sp, .4)[0]; t = {}
    for wi, p, st, t0, t1, t2, t3 in r:
        if p != "sil": u = t.setdefault(wi, [t0 * .005, t3 * .005]); u[1] = t3 * .005
    o, k = [], 0
    for m in n: o.append((t[k][0], t[k + m - 1][1]) if m else (o[-1][1] if o else 0, o[-1][1] if o else 0)); k += m
    return o
def ends(x, u, v, a, b):
    """The line's own sound between two cuts: from its breath to the end of its last sound, never more than 0.7 s before the first word or 1.2 s after the last."""
    e = E.level(x, 960); top = np.percentile(e, 97); i, j = int(u * 100), min(int(v * 100), len(e)); on = np.where(e[i:j] > top - 43)[0]
    if len(on) == 0: return a, b
    return max(u, a - .7, min(a - .03, (i + on[0]) / 100 - .05)), min(v, b + 1.2, max(b + .08, (i + on[-1]) / 100 + .14))
def close(x, u, v, a, b):
    """The same, but it ends where the sound of the line itself ends: whatever comes after a fifth of a second of silence is somebody else's."""
    e = E.level(x, 960); top = np.percentile(e, 97); off = e < top - 40; i, j, p, q = int(u * 100), min(int(v * 100), len(e)), int(a * 100), int(b * 100); k = min(q + 6, j)
    while k < j and not off[k:k + 20].all(): k += 1
    h = max(p - 3, i)
    while h > i and not off[max(i, h - 22):h].all(): h -= 1
    return max(u, a - .7, h / 100 - .03), min(v, b + 1.2, max(b + .08, k / 100 + .1))
def edges(y, a=.012, b=.07): y = np.asarray(y, float).copy(); k = int(a * SR); y[:k] *= np.linspace(0, 1, k); k = int(b * SR); y[-k:] *= np.linspace(1, 0, k) ** 1.4; return y
def phone_band(y): return E.db(np.sqrt((signal.sosfilt(signal.butter(3, 420, "high", fs=SR, output="sos"), y) ** 2).mean()))          # what is left of it on a phone's small speaker
def far(x, where):
    """What distance and glass do to the voice itself."""
    if where in ("car", "car_near"): return V.peak(V.S.low(x, 11000, 1), 210, 1.2, 1.2)
    if where == "street": return V.S.low(V.S.high(x, 110, 1), 7800, 1)
    if where == "close": return V.peak(x, 180, 1.0)
    return x
# How much louder a place is than LOUD says, in dB. A soft line gets all of it, a loud one less, because nothing goes over -1 dB: `push` holds the tops down gently instead of cutting them off.
MORE = dict(car=5, car_near=5, street=5, street_near=5, phone=5, close=3, line_near=3, line=3, room=3, lobby=3, booth=4, stairs=3)          # the user's own setting for the car: the room around the voice stays as it was
def push(z, more, top=-1.0):
    if not more: return z
    z = np.asarray(z, float) * db(more); lim = db(top); n = int(.006 * SR); a = np.abs(z); from_ = lim * db(-5)                          # from 5 dB under the top it begins to hold
    want = np.where(a > from_, (from_ + (lim - from_) * np.tanh((a - from_) / (lim - from_))) / np.maximum(a, 1e-9), 1.0)
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    g = minimum_filter1d(want, 2 * n + 1); r = np.exp(-1 / (.09 * SR)); slow = signal.lfilter([1 - r], [1, -r], g[::-1], zi=[r * g[-1]])[0][::-1]; g = uniform_filter1d(np.minimum(g, slow), n); return z * g
FLAT = {"phone", "line", "radio", "tape", "tape_far", "kitchen", "dry"}                                                # heard through something, or inside the recording: one channel, as they were
def flat(x, where):
    keep = V.squeeze; V.squeeze = lambda y, *a, **k: y
    try: return V.place(x, where)
    finally: V.squeeze = keep
def aac(p, y, rate, ch): p.parent.mkdir(parents=True, exist_ok=True); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(ch), "-i", "pipe:0", "-c:a", "aac", "-b:a", rate, "-movflags", "+faststart", str(p)], input=np.asarray(y, np.float32).T.copy().tobytes(), check=True)
def cut(names, clean, voice):
    """The lines of these runs, cut, placed and written. -> for each line what voices.json says of it, where it was cut, its levels"""
    book, cuts = {}, {}; chosen = json.loads(P.BOOK.read_text()); audit = []
    for name in names:
        who, where, T = P.RUNS[name]
        if name not in chosen: print("  no take for", name); continue
        d = chosen[name]; from_ = {}
        for q in d.get("pieces") or [dict(id=i, f=d["f"], a=a, b=b, u=u, v=v) for i, s, a, b, u, v in d["o"] if i and not s]: from_.setdefault(q["f"], []).append(q)
        for f, mine in from_.items():                                                                                   # nearly always one take; each take has its own gain
            f = S.TAKES / f; x = E.V.load(f); H = two.book.get(f"{f.name}|{f.stat().st_size}", {}); H = H or dict(whisper=E.V.heard([f]).get(str(f), {})); span = {}
            for q in mine:
                i, a, b, u, v = q["id"], q["a"], q["b"], q["u"], q["v"]
                span[i] = (0, len(x) / SR) if name == "breath" else (max(u, a - .05), min(v, b + .12)) if i in P.LIMIT else (ends if name in P.FIXED else close)(x, u, v, a, b)          # inside the recording there is no room for a breath
            own = np.concatenate([x[int(a * SR):int(b * SR)] for a, b in span.values()]); lifted, up = Q.lift(own); k = 0; piece = {}
            for i, (a, b) in span.items(): n = int(b * SR) - int(a * SR); piece[i] = lifted[k:k + n]; k += n
            l0 = V.S.loudness(np.stack([lifted, lifted])); ref = phone_band(lifted)
            for i, y in piece.items():
                place = P.L[i][1]; a, b = span[i]; phr = P.L[i][2]; g = -20 - l0; soft = max(0, min(10, (ref - 7) - phone_band(y))) if name != "breath" else 0; y = edges(y) * db(g + soft)          # a line more than 7 dB under its run would be lost on a phone: it is raised to that
                over = V.S.loudness(np.stack([y, y])) + 15; y = y * db(-max(0, over)) if name != "breath" else y                                     # and one that is more than 5 dB over it comes down to that
                V.write(clean / f"{i}.wav", Q.ceiling(y), "-c:a", "pcm_f32le"); t = words_in(x, a, b, phr, H["whisper"] if H["whisper"].get("words") else H.get("apple", {})) if name != "breath" else [(0, b - a)]
                lead = .12 if place == "radio" else 0; G = LOUD[place] + 20
                if place in FLAT: z = flat(y, place); z = z * db(LOUD[place] - V.S.loudness(np.stack([z, z]))) if place not in ("dry", "kitchen") else z; z = Q.ceiling(push(z, MORE.get(place, 0))); aac(voice / f"{i}.m4a", z, "112k", 1); sec = len(z) / SR
                else:
                    z = signal.sosfilt(signal.butter(2, 70, "high", fs=SR, output="sos"), far(y, place)) * db(G); air = Q.air(z, place); m = max(1, np.abs(z).max() / .93); aac(voice / f"{i}.m4a", Q.ceiling(push(z, MORE.get(place, 0))), "112k", 1); aac(voice / f"{i}_air.m4a", air, "80k", 2); sec = air.shape[1] / SR
                book[i] = dict(who=who, where=place, seconds=round(sec, 2), spoken=round(len(y) / SR + lead, 2), words=[dict(text=(lambda s: s[:1].upper() + s[1:])(E.V.plain(p)), at=round(max(0, u) + lead, 2), to=round(v + lead, 2)) for p, (u, v) in zip(phr, t) if re.search(r"\w", E.V.plain(p))], mouth=[q for p in V.mouth(y) for q in p] if who == "Sam" else [])
                cuts[i] = dict(run=name, file=f.name, start=round(a, 3), end=round(b, 3)); audit.append((i, who, place, V.S.loudness(np.stack([y, y])), phone_band(y), soft, up))
    return book, cuts, audit
def main():
    book, cuts, audit = cut(P.RUNS, V.CLEAN, V.OUT)
    old = json.loads((S.G / "Slice/voices.json").read_text()); book = {**old, **book}; cuts = {**(json.loads((V.HERE / "cuts.json").read_text()) if (V.HERE / "cuts.json").exists() else {}), **cuts}          # the talks (talk.py) stay as they are
    order = {i: book[i] for i in P.L if i in book}; (S.G / "Slice/voices.json").write_text(json.dumps(order, ensure_ascii=False, separators=(",", ":"))); (V.HERE / "cuts.json").write_text(json.dumps(cuts, indent=1)); json.dump(audit, open(S.RUNS / "levels.json", "w"), default=float)
    print(len(book), "lines,", round(sum(b["spoken"] for b in book.values())), "s of speech; quietest on a phone's speaker:", sorted(((round(a[4], 1), a[0]) for a in audit))[:6])
if __name__ == "__main__": main()
