"""Where the recogniser heard something else: which words does the SOUND fit better, the written ones or the heard ones?
The model of the sounds is the one the faces use (learned from many takes). Positive = the written words fit better, in log likelihood per 10 ms of the doubtful stretch."""
import difflib, numpy as np, ear as E, lips as Lp
def fits(X, like, a, b, words):
    i, j = max(0, int(a * 200)), min(len(X), int(b * 200) + 1); w = Lp.words(" ".join(words))
    if not w: return float(like[i:j, Lp.PI["sil"] * 3 + 1].sum()), j - i
    try: r = Lp.align(X[i:j], [Lp.said(v)[0] for v in w], like[i:j]); return r[1] * (j - i), j - i
    except Exception: return -1e9, j - i
def doubts(x, H, text):
    """[(written, heard, from, to, how much better the written words fit)]"""
    want = Lp.words(E.V.plain(text)); W = [(w, q["a"] + (q["b"] - q["a"]) * k / len(ws), q["a"] + (q["b"] - q["a"]) * (k + 1) / len(ws)) for q in H.get("words", []) for ws in [Lp.words(q["w"])] if ws for k, w in enumerate(ws)]
    got = [w[0] for w in W]; T = len(x) / 48000; X = Lp.features(x); like = Lp.ear_of("all").score(X); out = []
    for op, a, b, c, d in difflib.SequenceMatcher(None, want, got, False).get_opcodes():
        if op == "equal": continue
        a0, b0, c0, d0 = max(0, a - 1), min(len(want), b + 1), max(0, c - 1), min(len(got), d + 1)              # one known word on either side holds the ends
        t0 = W[c0][1] - 0.1 if c0 < len(W) else T - 1; t1 = W[d0 - 1][2] + 0.1 if d0 > 0 else 1; t0, t1 = max(0, t0), min(T, max(t1, t0 + .3))
        p, n = fits(X, like, t0, t1, want[a0:b0]); q, _ = fits(X, like, t0, t1, got[c0:d0]); out.append((" ".join(want[a:b]) or "-", " ".join(got[c:d]) or "-", round(t0, 2), round(t1, 2), round((p - q) / n * 2, 2)))
    return out
def ask(f, text): x = E.V.load(f); return doubts(x, E.V.heard([f]).get(str(f), {}), text)
