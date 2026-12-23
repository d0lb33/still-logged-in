"""Holds the C++ renders against the native ones, a stretch at a time: level, and level in seven bands.

    compare.py CPP_FOLDER NATIVE_FOLDER"""
import struct
import sys
from pathlib import Path

import numpy as np

cpp, native = map(Path, sys.argv[1:3])
R = 44100
edges = [40, 120, 300, 800, 2000, 4500, 9000, 16000]
# scene, seconds in a stretch, what is dropped from its start while one thing gives way to the next
scenes = [("run_inside", 0, 0), ("run_outside", 0, 0), ("sweep_on", 5.5, 0), ("sweep_off", 5.5, 0), ("sweep_cabin", 5.5, 0), ("roads", 6, 1), ("hits", 2.5, 0),
          ("passing", 0, 0), ("districts", 8, 2), ("things", 4, .5), ("tails", 2, 0), ("strikes", 2.5, 0), ("crash_seat", 0, 0), ("crash_street", 0, 0), ("crash_spoken", 0, 0), ("score", 10, 3), ("radio", 6, 1)]
cuts = {"run_inside": [0, 6, 19, 27, 33, 36, 38, 43, 46], "run_outside": [0, 6, 19, 27, 33, 36, 38, 43, 46], "crash_seat": [0, .5, 1.5, 3, 7], "crash_street": [0, .5, 1.5, 3, 7], "crash_spoken": [0, .5, 1.5, 3, 7], "passing": [0, 3, 6, 9, 12, 15, 18, 23, 30]}


def read(path):
    data = path.read_bytes()
    at, shape = 12, None
    while at + 8 <= len(data):
        tag, n = struct.unpack_from("<4sI", data, at)
        at += 8
        if tag == b"fmt ":
            shape = struct.unpack_from("<HHI", data, at)
        if tag == b"data":
            assert shape[1:] == (2, R), shape
            return np.frombuffer(data[at:at + n // 8 * 8], "<f4").reshape(-1, 2).T.astype(float)
        at += n + (n & 1)
    raise ValueError(path)


db = lambda p: 10 * np.log10(np.maximum(p, 1e-12))


def look(x):
    n = min(8192, x.shape[1])
    w = np.hanning(n)
    level, side = db((x**2).mean()), db((x[0]**2).mean()) - db((x[1]**2).mean())
    x = np.pad(x, ((0, 0), (n // 2, n // 2)))       # or what begins with the stretch is heard without its attack
    s = sum((np.abs(np.fft.rfft(x[:, i:i + n] * w))**2).sum(0) for i in range(0, x.shape[1] - n + 1, n // 2))
    f = np.fft.rfftfreq(n, 1 / R)
    # The bands are weighed against the whole, so an empty band does not count for as much as a full one.
    return level, np.array([s[(f >= a) & (f < b)].sum() for a, b in zip(edges, edges[1:])]) / s.sum(), side


loud, tone, wrong = [], [], 0
for name, step, skip in scenes:
    a, b = read(cpp / f"{name}.wav"), read(native / f"{name}.wav")
    end = min(a.shape[1], b.shape[1]) / R
    marks = cuts.get(name) or list(np.arange(0, end + .01, step))
    for u, v in zip(marks, marks[1:]):
        pair = [look(x[:, int((u + skip) * R):int(min(v, end) * R)]) for x in (a, b)]
        if max(pair[0][0], pair[1][0]) < -75:
            continue
        d = pair[0][0] - pair[1][0]
        heard = np.maximum(pair[0][1], pair[1][1]) > .003        # bands within 25 dB of the whole
        bands = np.where(heard, db(pair[0][1]) - db(pair[1][1]), 0)
        side = pair[0][2] - pair[1][2]
        bad = abs(d) > 2.5 or np.abs(bands).max() > 5 or abs(side) > 3
        wrong += bad
        loud.append(abs(d))
        tone += list(np.abs(bands[heard]))
        print(f"{name:12s}{u:5.1f}-{v:4.1f} s  cpp {pair[0][0]:6.1f}  native {pair[1][0]:6.1f}  {d:+5.1f} dB   bands " + " ".join(f"{x:+5.1f}" if h else "    ." for x, h in zip(bands, heard)) + f"   side {side:+4.1f}{'  <--' if bad else ''}")
print(f"{len(loud)} stretches: level differs by {np.mean(loud):.2f} dB on average, {max(loud):.1f} at most; bands by {np.mean(tone):.2f}, {max(tone):.1f} at most. {wrong} outside 2.5 dB, 5 dB a band and 3 dB of side.")
