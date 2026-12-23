"""How the cars are put together, and what stands on the pavements and gives way.

    python3 tools/cook_crash.py [the baked city pack]

Writes build/content/frames.dat and uproot.dat, plain text read by
src/crash.cpp, in the order of frames.json and uproot.json. How the posts are
drawn is cooked elsewhere, from the same triangles; here they only say where a
falling post can touch something, where its middle is and how it resists being
turned (Room.lift in Engine/Felled.swift), whole and as it is cut off.
"""
import json
import sys

import numpy as np
from pathlib import Path

root = Path(__file__).resolve().parents[1]
city = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "build/input/game3d/packs/city"
out = root / "build/content"


def save(name, lines):
    """Whole or not at all: a game may be reading the old one."""
    new = out / (name + ".new")
    new.write_text("\n".join(lines) + "\n")
    new.replace(out / name)


def words(*a):
    return " ".join(repr(float(x)) if isinstance(x, float) else str(x) for x in a)


frames = json.loads((city / "frames.json").read_text())
lines = [words("frames", len(frames))]
for name, f in sorted(frames.items()):
    lines.append(words(name, len(f["rows"]), float(f["mass"]), *f["cell"], len(f["roof"])))
    for k in ("rows", "half", "low", "mid", "top"):
        lines.append(words(*map(float, f[k])))
    for j, r in sorted(f["roof"].items(), key=lambda x: int(x[0])):
        lines.append(words(int(j), *map(float, r)))
    lines += [words(*map(float, h)) for h in f["hubs"]]
save("frames.dat", lines)

# Below it breaks, above it falls, folded at bumper height: Posts.make. cut, open, kink
MAKES = {"tall": (.021, .16, .10), "old": (.205, .315, 0), "signal": (.215, .335, .08), "mast": (.04, -1, .10),
         "sign": (.015, .24, .14), "meter": (.045, .24, .07), "box": (.01, .1, 0), "hydrant": (.0335, .115, 0), "phone": (.04, -1, 0)}


def split(t, z):
    """Triangles under and over a height; those it runs through are cut in two."""
    d = t[:, :, 2] - z
    under, over = (d <= 0).all(1), (d >= 0).all(1) & ~(d <= 0).all(1)
    halves = ([t[under]], [t[over]])
    for q, e in zip(t[~under & ~over], d[~under & ~over]):
        u, o = [], []
        for i in range(3):
            j = (i + 1) % 3
            if e[i] <= 0:
                u.append(q[i])
            if e[i] >= 0:
                o.append(q[i])
            if e[i] * e[j] < 0:
                m = q[i] + (q[j] - q[i]) * (e[i] / (e[i] - e[j]))
                u.append(m)
                o.append(m)
        for side, half in zip((u, o), halves):
            half += [np.array([[side[0], side[k], side[k + 1]]]) for k in range(1, len(side) - 1)]
    return np.concatenate(halves[0]), np.concatenate(halves[1])


def lift(t, make=None):
    near = lambda z: np.zeros_like(z)
    if make:
        cut, open_, kink = make
        t = split(t, open_ if open_ > cut else cut)[1]
        if kink:
            for z in (.25, .42, .55, .68, .90):
                t = np.concatenate(split(t, z))
            low = min(.36, .55 - max(open_, 0))
            near = lambda z: np.maximum(0, 1 - np.abs(z - .55) / np.where(z < .55, low, .36))
    # Its weight lies in its skin.
    w = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    w = w / w.sum()
    g = t.mean(1)
    middle = w @ g
    r = g - middle
    turn = np.eye(3) * (w @ ((r * r).sum(1) + .0004)) - (r * w[:, None]).T @ r
    # The points that stick out, slice by slice.
    p = t.reshape(-1, 3)
    lo, hi = p[:, 2].min(), p[:, 2].max()
    n = max(2, min(20, int((hi - lo) / .40)))
    touch = []
    for s in range(n):
        a, b = lo + (hi - lo) * s / n, lo + (hi - lo) * (s + 1) / n
        slab = p[(p[:, 2] >= a - 1e-4) & (p[:, 2] <= b + 1e-4)]
        if not len(slab):
            continue
        for d in ((1, 0, .1), (-1, 0, .1), (0, 1, .1), (0, -1, .1)):
            q = slab[np.argmax(slab @ np.array(d))]
            if all(((q - k) ** 2).sum() >= .0016 for k in touch):
                touch.append(q)
    out = [str(len(touch))] + [f"{x:.4f}" for q in touch for x in q] + [f"{x:.5f}" for x in middle]
    out += [f"{max(x, 0) if i < 3 else x:.6g}" for i, x in enumerate((turn[0, 0], turn[1, 1], turn[2, 2], turn[0, 1], turn[0, 2], turn[1, 2]))]
    return " ".join(out + [f"{w @ near(t[:, :, 2]).mean(1):.5f}"])


numbers = np.fromfile(city / "uproot.bin", "<u4")
meshes = {}


def triangles(e):
    if e["block"] not in meshes:
        b = (city / "tiles" / e["block"] / "room.mesh").read_bytes()
        nv, ni = np.frombuffer(b, "<u4", 2)
        points = np.frombuffer(b, np.uint8, nv * 28, 8).reshape(-1, 28)[:, :12].copy().view("<f4").astype(float)
        meshes[e["block"]] = points, np.frombuffer(b, "<u4", ni, 8 + nv * 28)
    points, order = meshes[e["block"]]
    t = numbers[e["first"]:e["first"] + e["count"]].astype(int)
    return points[order[t[:, None] * 3 + np.arange(3)]] - np.array(e["at"])


posts = json.loads((city / "uproot.json").read_text())
lines = [words("uproot", len(posts))]
for e in posts:
    lines.append(words(e["block"], e["kind"], e.get("look") or "-", *map(float, e["at"]), float(e["r"]), float(e["high"]),
                       e["lamp"], len(e["signals"]), *e["signals"]))
    t = triangles(e)
    lines += [lift(t), lift(t, MAKES[e["kind"]]) if e["kind"] in MAKES else "0"]
# What a broken car throws about: Shards. How thick each piece lies.
bits = {}
for q in json.loads((city / "things/debris/room.json").read_text())["parts"]:
    if q["node"].startswith("deb."):
        bits[q["node"]] = max(bits.get(q["node"], 0), abs(q["lo"][2]), abs(q["hi"][2]))
bits |= {f"leaf{i}": .004 for i in range(4)}          # off the bushes, made in cook_felled.py
lines += [words("bits", len(bits))] + [words(k, float(v)) for k, v in sorted(bits.items())]
save("uproot.dat", lines)
print(f"crashes: {len(frames)} kinds of car, {len(posts)} things on the pavements")
