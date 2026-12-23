"""Judges lines, not takes: every take of a run is gone through, a stall between two lines is cut out, and each line that is whole and clear by itself is kept to choose from.
The run then comes from the one take that has most of it, best played. What that take lacks comes from another one that matches it in pitch, colour and room.   harvest.py [run ...]     harvest.py count"""
import collections, json, sys, numpy as np, studio as S, ear as E, cut as C, two, drift as D, perform as P
STALL = 2.8                                                                          # nobody waits longer than this in the middle of a scene: what is longer is a stall, and becomes one second
def tidy(f):
    """The take without its stalls. They are cut in the middle of the silence, with the room running on over the join."""
    g = f.with_name(f.stem + "~.wav")
    if g.exists(): return g
    x = E.V.load(f); n = len(x) / 48000; bits = []; at = 0; z = 480; long = [(a, b) for a, b in E.pauses(x, 30, STALL)]
    if not long: return f
    for a, b in long:
        i, j = int((a + .5) * 48000), int((b - .5) * 48000)
        if b > n - .3: bits.append(x[at:i]); at = len(x); break
        bits.append(x[at:i]); at = j
    if at < len(x): bits.append(x[at:])
    y = bits[0]; w = np.linspace(0, 1, z)
    for q in bits[1:]:
        if len(q) > z and len(y) > z: y = np.concatenate([y[:-z], y[-z:] * np.sqrt(1 - w) + q[:z] * np.sqrt(w), q[z:]])
    E.V.write(g, y, "-c:a", "pcm_f32le"); return g
def texts(name):
    who, _, T = P.RUNS[name]; o = {}
    for n in range(4): _, t, text = P.script(name, n); o[text] = t
    for i, p in T:
        if i in "=>": continue
        i = i.partition("@")[0]; o[p] = [(i, 0, p)]
    return o
def files(name):
    v = P.VOICE.get(P.RUNS[name][0], P.RUNS[name][0])
    for text, t in texts(name).items():
        for f in sorted(S.TAKES.glob(S.hashlib.sha1(f"{v}|{text}".encode()).hexdigest()[:14] + "_*[0-9].wav")): yield f, t
def lines(name, f, t):
    """-> the good lines of one take, and why the others are not"""
    who = P.RUNS[name][0]; g = tidy(f); k = f"{g.name}|{g.stat().st_size}"; ck = "L3|" + k + "|" + str(len(t)); good, bad = {}, {}
    if ck in cache: return cache[ck]
    h = two.book.get(k); whole = two.norm(E.V.plain(" ".join(p for _, _, p in t)))
    if h is None:
        a = E.V.heard([g]).get(str(g), {}); h = dict(apple=a, whisper=a if not two.missed(whole, a)[0] else two.whisper(g)); two.book[k] = h
    x, o, *_ = C.cuts(g, t, who, h); e = E.level(x, 960); o = [q for q in o if q[2] is not None]; T = {i: p for i, s, p in t if i and not s}; todo = []
    for i, s, a, b, u, v in o:
        if s or not i: continue
        y = x[int(u * 48000):int(v * 48000)]; why = []; n = len(two.norm(E.V.plain(T[i]))); top = np.percentile(e[int(a * 100):max(int(b * 100), int(a * 100) + 4)], 95)
        for c, name_ in ((u, "start"), (v, "end")):
            q = e[max(0, int(c * 100) - 3):int(c * 100) + 4]
            if .05 < c < len(x) / 48000 - .05 and len(q) and q.min() > top - 24: why.append(f"no silence at its {name_}")
        if len(y) < 4800: bad[i] = ["empty"]; continue
        m = E.measure(y); d = D.drift(y, who, P.REF[who]); lo, hi = P.REACH[who]; L = E.pauses(y, 30, .2); gap = max((q - p for p, q in L if p > .1 and q < len(y) / 48000 - .1), default=0)
        said = float((e[int(a * 100):max(int(b * 100), int(a * 100) + 1)] > top - 26).sum()) / 100
        if not .09 * n < said + .12 < .75 * n + .9: why.append(f"{said:.1f} s of voice for {n} words")
        if b - a > .5 and m["hz"] and not lo <= d["st"] <= hi: why.append(f"voice {d['st']:+.0f} st")
        if gap > STALL: why.append("a long silence in it")
        if i in P.LIMIT and b - a > P.LIMIT[i]: why.append("too long for its place")
        if why: bad[i] = why; continue
        good[i] = dict(id=i, f=g.name, a=a, b=b, u=u, v=v, st=float(d["st"]), colour=float(d["colour"]), floor=float(m["floor"]), range=float(m["range"]), loud=float(m["loud"]),
            score=float(min(m["range"], 13) / 13 + min(m["move"], 4) / 5 + min(m["loud"], 26) / 26 - .12 * max(0, abs(d["st"]) - 1.5) - .1 * max(0, d["colour"] - 3)))
    for i, j in ((i, None) for i in list(good)):
        q = good[i]; r = P.alone(None, dict(f=g.name, o=[[i, 0, q["a"], q["b"], q["u"], q["v"]]]), {i: T[i]})
        if r: bad[i] = [f"unclear alone: {r[0][1]} heard as {r[0][2]!r}"]; del good[i]
    cache[ck] = (good, bad); return good, bad
CACHE = S.TAKES.parent / "lines.json"; cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
def keep(): CACHE.write_text(json.dumps(cache, default=float)); two.BOOK.write_text(json.dumps(two.book))
def ours(name): return [i.partition("@")[0] for i, _ in P.RUNS[name][2] if i not in ("=", ">")]
def harvest(name):
    G = {}; W = collections.defaultdict(collections.Counter)
    for f, t in files(name):
        g, b = lines(name, f, t)
        if g: G[f.name] = g
        for i, w in b.items(): W[i].update(w)
    keep(); return G, W
def choose(name, G):
    want = ours(name)
    if not G: return [], want, 0
    first = max(G, key=lambda f: (sum(i in G[f] for i in want), sum(q["score"] for q in G[f].values()) / len(G[f]))); base = float(np.median([q["st"] for q in G[first].values()])); room = float(np.median([q["floor"] for q in G[first].values()])); o, miss = [], []
    for i in want:
        if i in G[first]: o.append(G[first][i]); continue
        c = [g[i] for g in G.values() if i in g]; fit = [q for q in c if abs(q["st"] - base) <= 1.5 and abs(q["floor"] - room) <= 6]
        if fit: o.append(max(fit, key=lambda q: q["score"] - .3 * abs(q["st"] - base)))
        elif len(c) >= 4 or name.startswith(("lobby", "stairs", "booth", "touch")) and c: q = min(c, key=lambda q: abs(q["st"] - base)); o.append(q) if abs(q["st"] - base) <= 3 else miss.append(i)       # never heard next to the others
        else: miss.append(i)
    return o, miss, len({q["f"] for q in o})
def best(name, full=3, most=8, single=8, more=0):
    """more: so many new takes in any case"""
    who = P.RUNS[name][0]; v = P.VOICE.get(who, who); T = {i.partition("@")[0]: p for i, p in P.RUNS[name][2] if i not in ("=", ">")}; made = 0
    G, W = harvest(name); o, miss, n = choose(name, G); have = sum(1 for _ in files(name)); k = 0; full = max(full, have + more)
    if have < full or miss:
        while (have < full or miss) and (k < single + most):
            talk = any(i == ">" for i, _ in P.RUNS[name][2])
            if have < (most if talk else full): text = [(P.script(name, have)[2], have), (P.script(name, have + 1)[2], have + 1)]
            else: text = [(T[i], j) for i in miss for j in (k, k + 1)]
            k += 2; S_ = P.cf.ThreadPoolExecutor(2); [q for q in S_.map(lambda a: attempt(v, *a), text)]; made += len(text)
            G, W = harvest(name); o, miss, n = choose(name, G); have = sum(1 for _ in files(name))
    P.book[name] = dict(pieces=o, say=T, missing=miss, takes=have, over=1); P.BOOK.write_text(json.dumps(P.book, indent=1, default=float))
    s = [q["st"] for q in o]; print(f"{'ok  ' if not miss else 'MISS'} {name:18} {len(o)}/{len(T)} lines from {n} take(s) of {have} ({made} new)  st {min(s, default=0):+.1f}..{max(s, default=0):+.1f} range {np.mean([q['range'] for q in o]) if o else 0:.1f}" + (f"  missing {({i: dict(W[i].most_common(3)) for i in miss})}" if miss else ""), flush=True)
def attempt(v, text, n):
    try: return S.take(v, text, n)
    except RuntimeError as e: print("   studio:", str(e)[:100], flush=True)
if __name__ == "__main__":
    a = sys.argv[1:]; J = list(P.RUNS)
    if a[:1] == ["count"]:
        got = tot = 0; left = []
        for n in J:
            G, W = harvest(n); o, miss, k = choose(n, G); got += len(o); tot += len(ours(n)); left += miss
            if G: print(f"{n:16} {len(o)}/{len(ours(n))} from {k} of {sum(1 for _ in files(n))} takes", {i: dict(W[i].most_common(2)) for i in miss}, flush=True)
        print("ON DISK", got, "of", tot)
    else:
        for n in a or J:
            if n in P.FIXED: continue
            if not a and "pieces" in P.book.get(n, {}) and not P.book[n]["missing"] and P.same(n): continue
            best(n)
        print("END", flush=True)
