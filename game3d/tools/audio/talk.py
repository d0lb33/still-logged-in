"""Two people talk: a whole scene said in one go by both of them, then cut into the game's lines.   python3 tools/audio/talk.py COMMAND [scene ...]
  record SCENE [SCENE ...] [+N]   N more takes of each (1 if left out), one after the other: never two at a time
  rank [SCENE ...]                the takes of a scene, best fit first (lower is better), with what is odd about each
  hear SCENE OUT.m4a              the take in the game, in the car or the street, to listen to
  make [SCENE ...]                into the game: audio/voice, Slice/voices.json (words, gap), build/voice/clean, Slice/lips.json. Everything if no scene is named
The scenes are TALKS in Slice/lines.py; TAKE there says which take is used. Pauses are PAUSE below. The sample with both voices: build/voice/talks/pair.wav and pair.txt.
No recogniser: the words are known, so only their places are looked for, with the sounds lips.py knows, and pitch tells the two voices apart. It cannot tell whether a take is well acted: somebody has to listen."""
import hashlib, inspect, json, re, runpy, subprocess, sys, time, urllib.request, uuid
from pathlib import Path
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE / "acting")]
import numpy as np
from scipy import signal
import voices as V, lips as Lp, ear as E, room as Q, studio as S
SR = 48000; G = HERE.parents[1]; W = G / "build/voice/talks"; R = runpy.run_path(str(G / "Slice/lines.py")); T = R["TALKS"]; GAMES = G / "Slice/voices.json"
KETTLE = "d414573665109b_0.wav"                                              # the player's choice; its cuts are below, by hand
SPLIT, HZ = 148, 145                                                        # between Sam's pitch and Jules's
IN, LEAST, MOST = .75, .35, 1.05                                             # the longest silence inside a turn; the pause between two people when the take has none of its own
PAUSE = {"s.jules": 1.5, "s.anyway": .9, "s.a.press": .8, "s.b.go": .9, "j.b.go": 1.05, "s.b.press": .7, "s.b.play1": 1.6, "s.b.play2": .9, "j.b.fair": .7, "s.b.play3": 1.5, "s.c.go": .7, "s.c.press": .9,
 "s.c.spoon": 1.6, "j.c.knew": 1.4, "s.c.mic": 1.3, "s.c.time": 1.6, "j.c.police": .9, "s.c.no": 1.2, "j.c.who": 1.6, "s.c.three": .8, "j.c.mom": .7, "s.c.first": .9, "s.p912b": 1.3, "j.p912": .7, "s.p912c": .9, "s.d": .3, "s.d.go": 1.5, "s.d.press": .5, "j.walk": .6, "s.walk2": .8, "s.early2": .5}
HOLD = {"j.c.knew": .4, "j.d": .5}                                           # a shorter silence inside this turn
AFTER = {"s.jules": "s.maya", "s.anyway": "s.lookout", "s.d.go": "s.d", "j.c.police": "s.c.time"}          # who is before it in the game, where the take has a lead-in (~)
ANY = {"s.c.seven": .9}                                                      # after anything, a recording for example
who = lambda i: int(i.lstrip("~").lower().startswith("j")); script = lambda n: " ".join(f"<|speaker:{who(i)}|>{p}" for i, p in T[n])
lufs = lambda y: V.S.loudness(np.stack([y, y]) if y.ndim == 1 else y); dB = lambda x: 10 ** (x / 20)
def level(y): return lufs(y) if len(y) > .45 * SR else 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)
key = lambda n: hashlib.sha1((hashlib.sha1((W / "pair.wav").read_bytes()).hexdigest() + "|" + script(n)).encode()).hexdigest()[:14]
def takes(n): return sorted(W.glob(key(n) + "_*.wav"), key=lambda f: int(f.stem.split("_")[1]))
def chosen(n): return W / KETTLE if n == "kettle" else W / f"{key(n)}_{R['TAKE'][n]}.wav"


# ---------------------------------------------------------------- the studio
def record(n):
    base = (S.W / "server").read_text().strip(); k = max([int(f.stem.split("_")[1]) for f in takes(n)] + [-1]) + 1; f = W / f"{key(n)}_{k}.wav"; b = uuid.uuid4().hex; t0 = time.time()
    body = f'--{b}\r\nContent-Disposition: form-data; name="files"; filename="sample.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + (W / "pair.wav").read_bytes() + f"\r\n--{b}--\r\n".encode()
    up = json.loads(urllib.request.urlopen(urllib.request.Request(base + "/gradio_api/upload", body, {"Content-Type": f"multipart/form-data; boundary={b}"}), timeout=120).read())[0]
    e = json.loads(S.ask("/gradio_api/call/run", dict(data=[script(n), "talk", dict(path=up, meta={"_type": "gradio.FileData"}, orig_name="sample.wav"), (W / "pair.txt").read_text(), None])))["event_id"]; ev = out = None
    with urllib.request.urlopen(base + f"/gradio_api/call/run/{e}", timeout=900) as r:
        for l in r:
            l = l.decode().strip()
            if l.startswith("event:"): ev = l[6:].strip()
            elif l.startswith("data:") and ev == "error": raise RuntimeError("the studio said no")
            elif l.startswith("data:") and ev == "complete": out = json.loads(l[5:])[0]; break
    f.write_bytes(S.ask("/gradio_api/file=" + urllib.request.quote(out["path"] if isinstance(out, dict) else out))); print(n, "take", k, f"{len(V.load(f)) / SR:.0f} s of sound, {time.time() - t0:.0f} s of work", flush=True)


# ---------------------------------------------------------------- where every word is
_src = inspect.getsource(Lp.align).replace("def align(X, said, like, spans=None, slack=0.12)", "def align2(X, said, like, extra)").replace("    if spans is not None:", "    B += np.c_[extra, np.zeros(len(X))][:, wd]\n    spans = None; slack = 0\n    if spans is not None:"); exec(_src, Lp.__dict__)
_ear = None
def places(x, turns):
    """turns: [(0 Sam or 1 Jules or None, words)] -> per turn dict(a, b, hz, score, words=[(word, from, to, fit)])"""
    global _ear; _ear = _ear or Lp.ear_of("all"); L = [(w, k) for k, (s, t) in enumerate(turns) for w in Lp.words(V.plain(t))]; X = Lp.features(x); like = _ear.score(X); f = E.pitch(x); f = np.interp(np.arange(len(X)) * .5, np.arange(len(f)), np.where(f > 0, f, 0)); v = f > 60
    hi = np.clip(np.log2(np.maximum(f, 60) / SPLIT) * 4, -1, 1) * v; cost = {0: -12 * np.clip(hi, 0, 1), 1: -12 * np.clip(-hi, 0, 1), None: 0 * hi}; best = like.max(1); o = {}
    for wi, p, st, t0, t1, t2, t3 in Lp.align2(X, [Lp.said(w)[0] for w, _ in L], like, np.stack([cost[turns[k][0]] for _, k in L], 1))[0]:
        if wi < 0: continue
        q = o.setdefault(wi, [t0, t3, 0., 0]); q[1] = t3; i = Lp.PI[p] * 3
        for s, (a, b) in enumerate(((t0, t1), (t1, t2), (t2, t3))): q[2] += float((like[a:b, i + s] - best[a:b]).sum()); q[3] += b - a
    r = []
    for k, (s, t) in enumerate(turns):
        w = [(L[i][0], o[i][0] * .005, o[i][1] * .005, o[i][2] / max(1, o[i][3])) for i in range(len(L)) if L[i][1] == k]; a, b = w[0][1], w[-1][2]; g = E.pitch(x[int(a * SR):int(b * SR)]); g = g[g > 0]; r.append(dict(a=round(a, 3), b=round(b, 3), hz=round(float(np.median(g))) if len(g) > 3 else 0, score=round(float(np.mean([q[3] for q in w])), 1), words=[(p, round(u, 2), round(z, 2), round(c, 1)) for p, u, z, c in w]))
    return r
def odd(ids, P):
    """How badly a take fits its script, and why."""
    s, bad = 0, []
    for i, q in zip(ids, P):
        if i[0] == "~": continue
        w = [(a, c) for a, _, _, c in q["words"] if c < -12]; s += sum(-c - 10 for _, c in w) + 2 * max(0, -q["score"] - 5); bad += [f"{i}: " + " ".join(f"{a} {c:.0f}" for a, c in w)] if w else []
        if i != "?" and q["hz"] and (q["hz"] > HZ) != bool(who(i)): s += 60; bad.append(f"{i}: the other voice? {q['hz']} Hz")
        if len(q["words"]) / (q["b"] - q["a"]) > 7: s += 20; bad.append(f"{i}: too fast")
    return round(s, 1), bad
def unfit(x, text): return odd(["?"], places(x, [(None, text)]))[0]
def rank(n):
    ids = [i for i, _ in T[n]]; r = []
    for f in takes(n): x = V.load(f); s, bad = odd(ids, places(x, [(who(i), t) for i, t in T[n]])); r.append((s, f.stem.split("_")[1], len(x) / SR, bad))
    for s, k, sec, bad in sorted(r): print(f"{n:14s} take {k}{' (in the game)' if int(k) == R['TAKE'][n] else ''}  {s:.1f}  {sec:.1f} s ", "; ".join(bad))


# ---------------------------------------------------------------- the cut
def edges(y, a=.01, b=.05):
    import mix as M; return M.edges(y, a, b)
def turn(x, q, lo, hi, hold):
    """The turn alone: starts and ends with its own sound, long silences inside shortened."""
    e = E.level(x, 960); on = e > np.percentile(e, 97) - 40; i, j = int(q["a"] * 100), int(q["b"] * 100) + 1; k = np.where(on[i:j])[0]
    if len(k): j = i + k[-1] + 1; i = i + k[0]
    near = e > np.percentile(e[i:j], 95) - 27                                    # a breath or the tail of a word belongs to it, the hum of the take does not
    while i > lo * 100 and near[i - 1] and i > q["a"] * 100 - 25: i -= 1
    while j < min(hi * 100, len(on)) - 1 and near[j] and j < q["b"] * 100 + 35: j += 1
    a, b = max(lo, i / 100 - .03), min(hi, j / 100 + .06); y = x[int(a * SR):int(b * SR)]
    for p, r in reversed([(p, r) for p, r in E.pauses(y, 38, hold + .1) if p > .1 and r < len(y) / SR - .1]):
        cut = r - p - hold; m = (p + r) / 2; u, v = int((m - cut / 2) * SR), int((m + cut / 2) * SR); n = int(.02 * SR); z = np.linspace(0, 1, n); y = np.concatenate([y[:u - n], y[u - n:u] * (1 - z) + y[v - n:v] * z, y[v:]])
    return edges(y.copy()), a, b
def scene(n):
    """-> [dict(id, y, gap)]: every turn, its pause as it was acted, or PAUSE when the take runs on; levels within 1.5 dB of -20"""
    x = V.load(chosen(n)).astype(float)
    if n == "kettle": return kettle(x)
    P = places(x, [(who(i), t) for i, t in T[n]]); o = []; end = None
    for k, ((i, t), q) in enumerate(zip(T[n], P)):
        y, a, b = turn(x, q, o[-1]["b"] if o else 0, P[k + 1]["a"] if k + 1 < len(P) else len(x) / SR, HOLD.get(i, IN)); real = 0 if end is None else a - end; lead = k and T[n][k - 1][0][0] == "~"
        o.append(dict(id=i, text=t, y=y, b=b, gap=0 if end is None else real if .3 <= real <= 1.3 and not lead else PAUSE.get(i, float(np.clip(real, LEAST, MOST))))); end = b
    for s in (0, 1):
        own = [q for q in o if who(q["id"]) == s]; mid = np.median([level(q["y"]) for q in own] or [0])
        for q in own: l = level(q["y"]); q["y"] = q["y"] * dB(-20 + float(np.clip(.35 * (l - mid), -1.5, 1.5)) - l); q["y"] = Q.ceiling(q["y"]) if np.abs(q["y"]).max() > .86 else q["y"]; q["aim"] = level(q["y"]) + 4
    return o
def kettle(x):
    """(from, to, silence before it, dB): the clip the player approved."""
    C = {"s.a": (0, [(.05, 1.8, 0, 0)]), "j.a.go": (.75, [(2.59, 3.1, 0, 1), (4.92, 5.81, .5, 2)]), "s.a.go1": (1.1, [(7.31, 8.92, 0, 1), (9.89, 12.46, .7, 0), (13.11, 14.27, .6, 0), (14.93, 16.21, .5, 0)]), "j.a.wait": (.5, [(16.99, 17.98, 0, -4)]), "s.a.go2": (1.0, [(18.96, 19.42, 0, 3), (22.11, 23.17, 2.3, -1)])}; o = []
    for i, t in T["kettle"]:
        y = None
        for a, b, g, d in C[i][1]: z = edges(x[int(max(0, a - .05) * SR):int((b + .12) * SR)], .015, .06) * dB(d); y = z if y is None else np.concatenate([y, np.zeros(max(0, int((g - .17) * SR))), z])
        o.append(dict(id=i, text=t, y=y, gap=C[i][0] - .17, aim=-16 + float(np.clip(level(y) + 25.5, -1.5, 1.5))))
    return o


# ---------------------------------------------------------------- into the game
def spoken(y, i, text):
    P = [V.plain(p) for p in R["L"][i][2]]; return [dict(text=p, at=round(max(0, v["a"]), 2), to=round(min(len(y) / SR, v["b"]), 2)) for p, v in zip(P, places(y, [(who(i), p) for p in P]))]
def make(names):
    import mix as M; out = {}; book = json.loads(GAMES.read_text())
    for n in names:
        prev = None
        for q in scene(n):
            i, y = q["id"], q["y"]; before, prev = prev, i
            if i[0] == "~": continue
            where = R["PLACE"][n][who(i)]; V.write(V.CLEAN / f"{i}.wav", Q.ceiling(y * dB(-20 - level(y))), "-c:a", "pcm_f32le"); z = signal.sosfilt(signal.butter(2, 70, "high", fs=SR, output="sos"), M.far(y, where))
            for _ in range(4): z = M.push(z * dB(q["aim"] - level(z)), 1e-9 + 1e-4, -5.4)
            air = Q.air(z, where); f = V.OUT / f"{i}.m4a"; M.aac(f, z, "112k", 1); over = 20 * np.log10(np.abs(V.load(f)).max()) + 3.6; over = max(over, 0) + (.4 if over > -.6 else 0)          # nothing over -3 dB, after the packing too
            if over: z, air = z * dB(-over), air * dB(-over); M.aac(f, z, "112k", 1)
            M.aac(V.OUT / f"{i}_air.m4a", air, "80k", 2); r = dict(who=("Sam", "Jules")[who(i)], where=where, seconds=round(air.shape[1] / SR, 2), spoken=round(len(y) / SR, 2), words=spoken(y, i, q["text"]), mouth=[v for p in V.mouth(y) for v in p] if not who(i) else []); before = AFTER.get(i, before)
            if i in ANY: r["gap"] = {"*": ANY[i]}
            elif before and before[0] != "~": r["gap"] = {before: round(float(q["gap"]), 2)}
            out[i] = book[i] = r; print(f"{i:11s} {r['spoken']:5.2f} s  {level(V.load(f)):6.1f} LUFS  gap {r.get('gap', '-')}", flush=True)
    f = GAMES.with_suffix(".new"); f.write_text(json.dumps({i: book[i] for i in R["L"] if i in book}, ensure_ascii=False, separators=(",", ":"))); f.replace(GAMES)
    subprocess.run([sys.executable, "-W", "ignore", str(HERE / "lips.py"), "only", *out], check=True); return out
def hear(n, out):
    import mix as M; o = [q for q in scene(n) if q["id"][0] != "~"]; at, X = 1.0, []
    for q in o: at += q["gap"] if X else 0; X.append((who(q["id"]), at, q["y"])); at += len(q["y"]) / SR
    N = int((at + 1.8) * SR); z = np.zeros((2, N)); street = R["PLACE"][n][0] == "street"
    for s, kind, az in ((0, R["PLACE"][n][0], .35 if street else .6), (1, R["PLACE"][n][1], -.05 if street else -.08)):
        v = np.zeros(N)
        for w, t, y in X:
            if w == s: k = int(t * SR); v[k:k + len(y)] += y
        if v.any(): u = signal.sosfilt(signal.butter(2, 70, "high", fs=SR, output="sos"), M.far(v, kind)); z += Q.ear_pair(u, az) * .72; r = Q.air(u, kind)[:, :N]; z[:, :r.shape[1]] += r
    z = Q.ceiling(z * dB(-20 - lufs(z))); z *= min(1, dB(-3.5) / np.abs(z).max()); M.aac(Path(out), z, "192k", 2); print(out, f"{N / SR:.1f} s")
if __name__ == "__main__":
    c, a = (sys.argv[1:2] or [""])[0], sys.argv[2:]; more = next((int(q[1:]) for q in a if re.fullmatch(r"\+\d+", q)), 1); names = [q for q in a if q in T]; strange = [q for q in a if q not in T and q[0] != "+"]
    if strange and c != "hear": sys.exit(f"no such scene: {strange}. There are: {', '.join(T)}")
    if c == "record" and names and "kettle" not in names: [record(n) for _ in range(more) for n in names]
    elif c == "rank": [rank(n) for n in names or T if n != "kettle"]
    elif c == "hear" and len(names) == 1 and strange: hear(names[0], strange[0])
    elif c == "make": make(names or list(T))
    else: print(__doc__)
