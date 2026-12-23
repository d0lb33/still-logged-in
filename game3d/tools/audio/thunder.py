"""Thunder and gusts of wind, made from nothing: no recording of anybody's.
Every few metres of a jagged channel give a short crack; each arrives when its own distance says, and the air takes the high notes off the far ones.

    /opt/miniconda3/bin/python3 tools/audio/thunder.py AUDIO_FOLDER SOUNDS_JSON"""
import json, os, subprocess, sys, tempfile
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

SR, C = 44100, 343.0


def filt(x, kind, f, n=2): return sosfilt(butter(n, f, kind, fs=SR, output="sos"), x)


def walk(rng, start, way, step, n, bend):
    way = way / np.linalg.norm(way); p = [np.array(start, float)]; d = way.copy()
    for _ in range(n):
        d = d * 0.72 + way * 0.28 + rng.normal(0, bend, 3); d /= np.linalg.norm(d)
        p.append(p[-1] + d * step)
    return np.array(p)


def thunder(seed, far, seconds):
    rng = np.random.default_rng(seed)
    main = walk(rng, [far, 0, 0], np.array([rng.uniform(-.3, .3), rng.uniform(-.3, .3), 1.0]), 3.0, 420, .42)
    parts = [(main, 1.0)]
    for _ in range(5):
        a = main[rng.integers(80, 400)]
        parts.append((walk(rng, a, np.array([rng.uniform(-1, 1), rng.uniform(-1, 1), -.5]), 3.0, int(rng.integers(60, 170)), .45), .35))
    # through the cloud: this is what rolls on
    for _ in range(3): parts.append((walk(rng, main[-1], np.array([rng.uniform(-.6, 1.4), rng.uniform(-1, 1), rng.uniform(-.05, .15)]), 6.0, int(rng.integers(250, 520)), .40), .55))
    n = int(seconds * SR); bands = 7; edges = np.geomspace(90, 9000, bands); lanes = np.zeros((bands, n + SR))
    first = min(np.linalg.norm(p, axis=1).min() for p, _ in parts)
    for p, loud in parts:
        # several strokes down the same path
        for late, big in [(0, 1), (rng.uniform(.05, .12), .5), (rng.uniform(.16, .3), .35)]:
            r = np.linalg.norm(p, axis=1); i = (((r - first) / C + late + .004) * SR).astype(int); ok = i < n
            # a bit that lies across the line of hearing cracks, one that lies along it only mutters
            d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; across = np.sqrt(1 - np.clip((d * p / r[:, None]).sum(1), -1, 1) ** 2)
            a = loud * big * (.25 + across ** 3) * first / r * rng.uniform(.5, 1.5, len(r)) * rng.choice([-1, 1], len(r), p=[.25, .75])
            lane = np.clip(np.searchsorted(edges, 3.6e6 / r ** 1.05 * rng.uniform(.6, 1.6, len(r))), 0, bands - 1)
            for b in range(bands):
                m = ok & (lane == b); np.add.at(lanes[b], i[m], a[m])
    # one crack: up, down through nothing, back. longer from far away
    out = np.zeros(n + SR)
    for b in range(bands):
        w = int(SR * np.interp(edges[b], [90, 9000], [.014, .0022])); wave = np.linspace(1, -1, w) * np.hanning(w) ** .25
        out += filt(fftconvolve(lanes[b], wave)[:n + SR], "low", min(edges[b] * 1.6, 12000)) * (edges[b] / 90) ** (.75 if far < 1000 else .4)
    # houses and hills give it back
    e = int(3.2 * SR); echo = rng.normal(0, 1, e) * (rng.random(e) < .012) * np.exp(-np.arange(e) / SR * 1.5); echo[0] = 6
    out = fftconvolve(out, echo)[:n]
    # the deep part a small loudspeaker cannot give is folded up a little, so that it is there on a phone too
    low = filt(out, "low", 130); s = np.abs(low).max() + 1e-9
    out = filt(out + .55 * filt(np.tanh(low / s * 3) * s, "band", [110, 480]), "high", 28)
    # what the ear does with a very loud thing
    out /= np.abs(out).max(); env = np.sqrt(filt(out ** 2, "low", 3, 1).clip(1e-9)); out = np.tanh(out / (env ** .45 + .03) * .55)
    if far < 1000:                                       # close by it tears first, like cloth, and then it hits
        m = int(.55 * SR); t = np.arange(m) / SR; x = filt(rng.normal(0, 1, m), "band", [900, 9000]); grain = np.interp(t, np.arange(0, .56, .006), rng.random(94) ** 3)
        out *= .72; out[:m] += x / np.abs(x).max() * grain * np.exp(-((t - .10) / .16) ** 2) * 1.6
    out *= np.minimum(1, (n - np.arange(n)) / (SR * 2.5)) ** 1.5
    return out / np.abs(out).max() * .93


def gust(seed, seconds=7.0):
    """It comes from far, leans on everything, goes by."""
    rng = np.random.default_rng(seed); n = int(seconds * SR); t = np.arange(n) / SR; x = rng.normal(0, 1, n)
    swell = np.interp(t, [0, 2.2, 3.4, 4.4, seconds], [0, .55, 1, .7, 0]) ** 1.6
    f = filt(rng.normal(0, 1, n), "low", 5, 1); flutter = 1 + .25 * f / f.std()
    body = filt(x, "band", [90, 420]) + filt(x, "band", [420, 1500]) * swell * .8 + filt(x, "band", [1500, 5200]) * swell ** 2 * .45
    o = body * swell * np.clip(flutter, .3, 2); return o / np.abs(o).max() * .85


def main():
    folder, book_path = sys.argv[1:3]
    made = {
        "thunder_near": ([thunder(s, 380 + 90 * k, 11) for k, s in enumerate((11, 23, 37))], dict(gain=6, near=40.0, about="Lightning close by", caption="[A crack of thunder.]")),
        "thunder_mid": ([thunder(s, 1500 + 300 * k, 14) for k, s in enumerate((41, 53, 67))], dict(gain=2, near=40.0, about="Lightning over the harbour", caption="[Thunder.]")),
        "thunder_far": ([thunder(s, 4200 + 800 * k, 17) for k, s in enumerate((71, 83, 97))], dict(gain=-4, near=40.0, about="Lightning far out", caption="[Distant thunder.]")),
        "wind_gust": ([gust(s) for s in (101, 113, 127, 139)], dict(gain=-9, near=6.0, about="A gust of wind")),
    }
    book = json.load(open(book_path))
    for name, (takes, more) in made.items():
        files = []
        for i, x in enumerate(takes, 1):
            f = f"{name}_{i}.caf"; files.append(f)
            with tempfile.TemporaryDirectory() as d:
                w = os.path.join(d, "a.wav"); wavfile.write(w, SR, (x * 32767).astype(np.int16))
                subprocess.run(["afconvert", "-f", "caff", "-d", "alac", w, os.path.join(folder, f)], check=True)
            c = np.abs(np.fft.rfft(x)) ** 2; q = np.fft.rfftfreq(len(x), 1 / SR); k = np.argmax(np.abs(x)) / SR
            print(f"{f}: loudest at {k:.2f} s, middle note {q[np.searchsorted(np.cumsum(c), c.sum() / 2)]:.0f} Hz, above 1 kHz {c[q > 1000].sum() / c.sum() * 100:.1f} %")
        book["sounds"][name] = dict(file=files[0], files=files, kind="emitter", loop=False, stream=False, seconds=round(len(takes[0]) / SR, 3), **more)
    json.dump(book, open(book_path, "w"), indent=1, ensure_ascii=False)


main()
