"""What can be heard in a clip whose words are known: how loud it is, and where its phrases are. No recogniser, no studio, only the file."""
import re, subprocess
import numpy as np
from scipy import signal
SR, STEP = 48000, 480                                                                   # a hundredth of a second


def load(p): return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()
def loud(x):
    """dB, a hundred times a second, of what a voice is made of."""
    y = signal.sosfilt(signal.butter(2, [120, 6000], "band", fs=SR, output="sos"), x); n = max(1, len(y) // STEP); return 10 * np.log10((y[:n * STEP].reshape(n, -1) ** 2).mean(1) + 1e-10) if len(y) >= STEP else np.full(1, -100.0)
def bare(w): return re.sub(r"[^a-z']", "", w.lower().replace("\u2019", "'"))
def syllables(w): b = bare(w); n = len(re.findall(r"[aeiouy]+", b)); return max(1, n - (n > 1 and bool(re.search(r"[^aeiouyl]e$", b))))


def voiced(x):
    """[(from, to)]: where there is a voice, joined over the little stops inside words."""
    e = loud(x); top = np.percentile(e, 95); on = e > max(top - 32, np.percentile(e, 3) + 7, -62); on = signal.medfilt(on.astype(float), 3) > 0.5; d = np.diff(np.r_[0, on.astype(int), 0]); a, b = np.where(d == 1)[0], np.where(d == -1)[0]; o = []
    for i, j in zip(a, b):
        if o and (i - o[-1][1]) < 9: o[-1][1] = j
        elif j - i >= 3: o.append([i, j])
    # a breath is air: hardly anything low in it, and it is quiet. It belongs to no phrase
    y = signal.sosfilt(signal.butter(2, [90, 700], "band", fs=SR, output="sos"), x); n = len(e); low = 10 * np.log10((y[:n * STEP].reshape(n, -1) ** 2).mean(1) + 1e-10) if len(y) >= STEP else e; r = []
    for i, j in o:
        ring = (low[i:j] > top - 20) & (low[i:j] > e[i:j] - 7)
        if ring.sum() < 4: continue
        k = np.where(ring)[0]; r.append(((i if k[0] <= 26 else i + k[0] - 14) / 100, j / 100))          # "sh" and "s" are air too, but short
    return r


def phrases(x, texts):
    """[(from, to)] for each phrase, or None and why. The gaps between them must stand out: by their length, and by leaving each phrase about the time its words need."""
    v = voiced(x); n = len(texts)
    if not v: return None, "nothing is spoken in it"
    if n == 1: return [(v[0][0], v[-1][1])], ""
    gaps = [(v[i][1], v[i + 1][0]) for i in range(len(v) - 1) if v[i + 1][0] - v[i][1] >= 0.12]
    if len(gaps) < n - 1: return None, f"{n} phrases, but only {len(gaps)} pauses in it"
    s = np.array([sum(map(syllables, t.split())) + 0.8 for t in texts]); best = []; import itertools
    if len(gaps) > 14: gaps = sorted(sorted(gaps, key=lambda g: g[0] - g[1])[:14])
    for c in itertools.combinations(range(len(gaps)), n - 1):
        cut = [v[0][0], *[t for i in c for t in gaps[i]], v[-1][1]]; q = [(cut[2 * k], cut[2 * k + 1]) for k in range(n)]; quiet = sum(b - a for i, (a, b) in enumerate(gaps) if i not in c); said = np.array([b - a - sum(h - g for i, (g, h) in enumerate(gaps) if i not in c and a <= g < b) for a, b in q]); r = np.log(np.maximum(said, 0.05) / s); r -= np.average(r, weights=s)
        best.append((sum(np.log((gaps[i][1] - gaps[i][0]) / 0.3) for i in c) * 1.0 - 2.2 * float((r ** 2 * np.minimum(s, 6)).sum() / 3) - quiet * 1.5, q))
    best.sort(key=lambda b: -b[0])
    if len(best) > 1 and best[0][0] - best[1][0] < 1.0: return None, f"{n} phrases and {len(gaps)} pauses: it could be cut in more than one way"
    q = best[0][1]; r = np.array([(b - a) / k for (a, b), k in zip(q, s)]); r /= np.median(r)
    if r.max() > 2.6 or r.min() < 0.38: return None, "one phrase would be far too long or too short for its words"
    return q, ""


def fits(x, words):
    """Do these times belong to this clip? Every phrase must begin and end at a voice's edge, or at least in a gap, and nothing loud may lie outside them."""
    v = voiced(x); w = [q for q in words if q["text"]]
    if not v or not w: return not v and not w
    if w[-1]["to"] > len(x) / SR + 0.06 or abs(w[0]["at"] - v[0][0]) > 0.16 or abs(w[-1]["to"] - v[-1][1]) > 0.22: return False
    for p, q in zip(w, w[1:]):
        inside = sum(max(0, min(b, q["at"] - 0.05) - max(a, p["to"] + 0.05)) for a, b in v)
        if inside > 0.08: return False
        if not any(b - 0.12 <= p["to"] <= b + 0.35 for _, b in v) or not any(a - 0.35 <= q["at"] <= a + 0.12 for a, _ in v): return False
    return True
