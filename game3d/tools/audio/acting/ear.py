"""Listening by numbers. Pitch in semitones, how loudness moves, pace, pauses, brightness, noise floor, and how American the vowels and r's are."""
import re, sys, subprocess, json, os
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"; sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
from scipy import signal
import studio, voices as V, lips as Lp
SR = 48000; HOP = 480
db = lambda x: 20 * np.log10(np.maximum(x, 1e-9))


def level(x, win=1920):
    n = len(x) // HOP + 1; c = np.cumsum(np.r_[0, np.pad(np.asarray(x, float) ** 2, (win // 2, win))]); i = np.arange(n) * HOP; return db(np.sqrt((c[i + win] - c[i]) / win))


def pitch(x):
    """Hz every 10 ms, 0 where unvoiced. Autocorrelation on 8 kHz, best path so it does not jump octaves."""
    y = signal.sosfiltfilt(signal.butter(3, [60, 900], "band", fs=SR, output="sos"), x)[::6]; sr = 8000; w = 400; n = len(x) // HOP + 1; p = np.pad(y, (w // 2, 2 * w)); f = p[np.arange(n)[:, None] * 80 + np.arange(w)]; f = f - f.mean(1, keepdims=True); h = np.hanning(w)
    s = np.fft.irfft(np.abs(np.fft.rfft(f * h, 1024)) ** 2)[:, :260]; ww = np.fft.irfft(np.abs(np.fft.rfft(h, 1024)) ** 2)[:260]; r = s / (s[:, :1] + 1e-9) / (ww / ww[0]); lo, hi = sr // 420, sr // 62; r = r[:, lo:hi + 1]; lag = np.arange(lo, hi + 1)
    r = r - 0.02 * np.log2(lag / lo)                                      # prefer the shorter period
    c = np.log2(lag); D = -1.2 * np.abs(c[:, None] - c[None]); b = r[0].copy(); back = np.zeros((n, len(lag)), int)
    for t in range(1, n): q = b[:, None] + D; back[t] = q.argmax(0); b = q.max(0) + r[t]
    k = b.argmax(); path = np.empty(n, int)
    for t in range(n - 1, -1, -1): path[t] = k; k = back[t, k]
    e = level(x); v = (r[np.arange(n), path] > 0.42) & (e[:n] > np.percentile(e, 97) - 38)
    v = signal.medfilt(v.astype(float), 5) > 0.5; return np.where(v, sr / lag[path], 0)


def pauses(x, floor=30, least=0.18):
    """Silences inside the read: [(from, to)] in seconds."""
    e = level(x); on = e > np.percentile(e, 97) - floor; k = np.where(on)[0]; o = []
    if len(k) == 0: return o
    for a, b in zip(k[:-1], k[1:]):
        if (b - a) * 0.01 >= least: o.append((a * 0.01, b * 0.01))
    return o


def measure(x):
    f = pitch(x); v = f > 0; st = 12 * np.log2(f[v] / 100) if v.sum() > 10 else np.zeros(1); e = level(x)[:len(f)]; p = pauses(x); e2 = e[v] if v.any() else e
    sp = np.abs(np.fft.rfft(x)) ** 2; hz = np.fft.rfftfreq(len(x), 1 / SR); cen = float((sp * hz)[hz < 9000].sum() / sp[hz < 9000].sum())
    return dict(sec=len(x) / SR, hz=float(np.median(f[v])) if v.any() else 0, range=float(np.percentile(st, 95) - np.percentile(st, 5)), move=float(np.std(st)), loud=float(np.percentile(e2, 95) - np.percentile(e2, 10)), pauses=len(p), still=float(sum(b - a for a, b in p)), bright=cen, floor=float(np.percentile(level(x), 3) - np.percentile(level(x), 97)))


def formants(x, t0, t1, top=5000):
    """F1 F2 F3 every 5 ms between two times, by linear prediction."""
    y = signal.resample_poly(x[max(0, int((t0 - 0.02) * SR)):int((t1 + 0.02) * SR)], 1, 4)[:]; sr = 12000; y = signal.lfilter([1, -0.95], 1, y); w = 300; out = []
    for i in range(0, len(y) - w, 60):
        f = y[i:i + w] * np.hamming(w); r = np.correlate(f, f, "full")[w - 1:w + 13]
        if r[0] < 1e-9: continue
        from scipy.linalg import solve_toeplitz
        a = solve_toeplitz(r[:12] + np.r_[r[0] * 1e-4, np.zeros(11)], r[1:13]); z = np.roots(np.r_[1, -a]); z = z[np.imag(z) > 0.01]; h = np.angle(z) * sr / 2 / np.pi; bw = -np.log(np.abs(z)) * sr / np.pi; k = np.sort(h[(h > 200) & (h < top) & (bw < 500)])
        if len(k) >= 3: out.append(k[:3])
    return np.array(out)


def accent(f, text, who="Sam"):
    """r after a vowel: F3 (Hz, lowest quarter) sinks under about 2000 in an American man's r, and stays near 2500 where the r is dropped.
    ash: F2 of the vowel in can't / asked / last. t: how long the t between vowels is, and whether it is voiced (an American one is a tap)."""
    x, _, o, _, ws = Lp.sounds_of(Path(f), text, who); r, ae, tt, ow = [], [], [], []
    for i, s in enumerate(o):
        w = ws[s["w"]] if 0 <= s["w"] < len(ws) else ""
        nxt = next((q for q in o[i + 1:] if q["p"] != "sil"), None); prv = o[i - 1] if i else None
        if (s["p"] == "ER" or (s["p"] == "R" and prv and prv["p"] in Lp.VOWELS and not (nxt and nxt["p"] in Lp.VOWELS and nxt["w"] == s["w"]))):
            F = formants(x, s["a"], max(s["b"], s["a"] + 0.05)); 
            if len(F): r.append((w, float(np.percentile(F[:, 2], 25))))
        if s["p"] == "AE" and w in ("can't", "asked", "last", "after", "half", "laugh"):
            F = formants(x, s["a"], s["b"]); 
            if len(F): ae.append((w, float(np.median(F[:, 1]))))
        if s["p"] in ("T", "DX") and prv and nxt and prv["p"] in Lp.VOWELS and nxt["p"] in Lp.VOWELS and not nxt["st"]:
            tt.append((w, s["p"], round(s["b"] - s["a"], 3)))
    return dict(r=r, ash=ae, t=tt)


def seam(x, a, b, side=0.45):
    """What changes over a join: last voiced part before a, first after b."""
    L = x[max(0, int((a - side) * SR)):int(a * SR)]; R = x[int(b * SR):int((b + side) * SR)]
    if min(len(L), len(R)) < 6000: return None
    g = lambda y: (lambda f: float(np.median(f[f > 0])) if (f > 0).sum() > 4 else 0)(pitch(y)); fl, fr = g(L), g(R)
    def tone(y):
        p = signal.welch(y, SR, nperseg=2048)[1]; h = np.fft.rfftfreq(2048, 1 / SR); return np.array([10 * np.log10(p[(h >= u) & (h < v)].sum() + 1e-14) for u, v in ((100, 400), (400, 1000), (1000, 2500), (2500, 5000), (5000, 9000), (9000, 14000))])
    A, B = tone(L), tone(R); mid = x[int(a * SR):int(b * SR)]; A0, B0 = A - A[:3].max(), B - B[:3].max()
    return dict(st=12 * abs(np.log2(fr / fl)) if fl and fr else None, db=float(abs(db(np.sqrt((L ** 2).mean())) - db(np.sqrt((R ** 2).mean())))), colour=float(np.abs(A0 - B0).mean()), dead=float((np.abs(mid) < 1e-6).mean()) if len(mid) else 0, gap=b - a)
