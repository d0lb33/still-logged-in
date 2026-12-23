"""A whole scene in one run, then cut into the game's lines, only in the silences between people or lines.
A script is [(line id or "", speaker, text with directions)]. Speaker 0 is the voice asked for; speaker 1 is somebody the studio makes up, so that there is someone to answer."""
import difflib, json, numpy as np, studio as S, ear as E, drift as D, lips as Lp
from pathlib import Path
def script(L): return " ".join(f"<|speaker:{s}|>{t}" for _, s, t in L) if any(s for _, s, _ in L) else " ".join(t for _, _, t in L)
SOFT = {"shed": "she", "shes": "she", "youd": "you", "youre": "you", "youve": "you", "id": "i", "ive": "i", "hed": "he", "theyd": "they", "theyve": "they", "standing": "stand", "thats": "that", "its": "it", "were": "we", "weve": "we", "wed": "we", "whos": "who", "oclock": "o clock", "gonna": "going to", "wanna": "want to", "cause": "because", "nother": "another", "mom": "moms", "sams": "sam", "ones": "one", "yep": "yeah"}
def soft(t): return " ".join(SOFT.get(w, w) for w in E.V.bare(t).split()).split()          # "she'd" said the way people say it is heard as "she"
def words_of(f): return spread(E.V.heard([f]).get(str(f), {}))
def spread(H): return [(w, q["a"] + (q["b"] - q["a"]) * i / len(ws), q["a"] + (q["b"] - q["a"]) * (i + 1) / len(ws)) for q in H.get("words", []) for ws in [soft(q["w"])] for i, w in enumerate(ws)]
def cuts(f, L, who="Sam", H=None):
    """-> sound, [[id, speaker, first word, last word, cut from, cut to]], how right the words are (0..1), what is missing, the shortest silence that was cut in.
    Every cut lies at the quietest instant of the longest silence between two lines: the breath before a line stays with that line, and the room runs on."""
    x = E.V.load(f); W = words_of(f) if H is None else spread(H["apple"]); want = [(w, k) for k, (_, _, t) in enumerate(L) for w in soft(E.V.plain(t))]; m = difflib.SequenceMatcher(None, [w for w, _ in want], [w[0] for w in W], False)
    if H is not None:                                       # whichever recogniser heard more of it gives the times
        W2 = spread(H["whisper"]); m2 = difflib.SequenceMatcher(None, [w for w, _ in want], [w[0] for w in W2], False)
        if sum(b.size for b in m2.get_matching_blocks()) > sum(b.size for b in m.get_matching_blocks()): W, m = W2, m2
    hit, lost = {}, {}
    ok = set()
    for a, b, n in m.get_matching_blocks():
        for i in range(n): hit.setdefault(want[a + i][1], []).append(W[b + i]); ok.add(a + i)
    for i, (w, k) in enumerate(want):
        if i not in ok: lost.setdefault(L[k][0] or k, []).append(w)
    T = len(x) / 48000; o = [[i, s, hit[k][0][1] if k in hit else None, hit[k][-1][2] if k in hit else None, 0, T] for k, (i, s, t) in enumerate(L)]
    if any(q[2] is None for q in o) and any(q[2] is not None for q in o):                                                   # a line nobody heard: the run is read again without it
        keep = [l for q, l in zip(o, L) if q[2] is not None]
        if keep: return cuts(f, keep, who, H)
    if any(q[2] is None for q in o): return x, o, m.ratio(), lost, 0
    # The recogniser's word times are smeared by up to a quarter of a second. The sounds themselves are found again, and the lines' first and last ones used.
    try:
        ws = [(w, k) for k, (_, _, t) in enumerate(L) for w in Lp.words(E.V.plain(t))]; sp = []; at = {k: [q for q in hit[k]] for k in hit}
        for k in range(len(L)):
            n = sum(1 for _, j in ws if j == k); a, b = o[k][2], o[k][3]; g = at[k]; sp += [(g[i][1], g[i][2]) if len(g) == n else (a, b) for i in range(n)]
        X = Lp.features(x); r = Lp.align(X, [Lp.said(w)[0] for w, _ in ws], Lp.ear_of("all").score(X), sp, 0.4)[0]
        for wi, p, st, t0, t1, t2, t3 in r:
            if p == "sil": continue
            k = ws[wi][1]; a, b = t0 * 0.005, t3 * 0.005; z = o[k]
            if len(z) == 6: z += [a, b]
            z[6], z[7] = min(z[6], a), max(z[7], b)
        for z in o:
            if len(z) == 8: z[2], z[3] = z[6], z[7]; del z[6:]
    except Exception as err: print("  aligner:", type(err).__name__, err)
    e = E.level(x, 960); P = E.pauses(x, 30, 0.05); worst = 99; ours = lambda z: bool(z[0]) and z[1] == 0          # between two lines that are both thrown away it does not matter
    for a, b in zip(o[:-1], o[1:]):
        near = [(min(q, b[2] + .15) - max(p, a[3] - .2), p, q) for p, q in P if q > a[3] - .2 and p < b[2] + .1 and p > a[2]]; near = [n for n in near if n[0] > 0]
        if not near: worst = 0 if ours(a) or ours(b) else worst; a[5] = b[4] = (a[3] + b[2]) / 2; continue
        _, p, q = max(near); i, j = int(p * 100) + 1, max(int(q * 100), int(p * 100) + 2); c = (i + int(e[i:j].argmin())) / 100; a[5] = b[4] = c; worst = min(worst, q - p) if ours(a) or ours(b) else worst
    return x, o, m.ratio(), lost, worst
def report(f, L, who, path=None):
    x, o, ok, bad, gap = cuts(f, L); r = dict(f=f, ok=ok, bad=bad, gap=gap, o=o, sec=len(x) / 48000)
    mine = [q for q in o if q[1] == 0 and q[2] is not None]; per = []
    for q in mine:
        y = x[int(q[4] * 48000):int(q[5] * 48000)]
        if len(y) > 9600: per.append((q[0], D.drift(y, who, path), E.measure(y)))
    if per:
        y = np.concatenate([x[int(q[4] * 48000):int(q[5] * 48000)] for q in mine]); m = E.measure(y); d = D.drift(y, who, path); r.update(range=m["range"], move=m["move"], loud=m["loud"], st=d["st"], colour=d["colour"], per=per, hz=m["hz"], bright=d["bright"])
        z = [q for q in o if q[1] == 1 and q[2] is not None]
        if z: r["other"] = E.measure(np.concatenate([x[int(q[4] * 48000):int(q[5] * 48000)] for q in z]))["hz"]
    return r
def show(n, r): print(f"{n:10} {r['sec']:5.1f}s words {r['ok']:.2f} {r['bad']} gap {r['gap']:.2f} | hz {r.get('hz',0):.0f} (other {r.get('other',0):.0f}) drift {r.get('st',0):+.1f} st colour {r.get('colour',0):.1f} bright {r.get('bright',0):.2f} | range {r.get('range',0):.1f} move {r.get('move',0):.2f} loud {r.get('loud',0):.1f} | " + " ".join(f"{i}:{d['st']:+.1f}/{m['range']:.0f}" for i, d, m in r.get("per", [])), flush=True)
