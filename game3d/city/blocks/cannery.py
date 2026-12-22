"""The old cannery: a packing hall and a tinning hall under saw-tooth roofs, a cold store on the canal, a boiler house and its chimney, a shell with
no roof, and between them a yard that a car can cross from Cannery Road (y 69.5) to Harbour Street (x -244.4).
  AROUND=1 SAVE=0 SHOT=a,b RES=1600 SAMPLES=48 Blender -b --factory-startup -P city/blocks/cannery.py      DAY=1: plain light"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import *  # noqa: E402,F401,F403
import facade as F  # noqa: E402
import shops  # noqa: E402
import street as S  # noqa: E402
import _canal_parts as Q  # noqa: E402
from _canal_parts import side, front, strut, tube_lamp, shade_lamp, word, coping  # noqa: E402

b = block("cannery")
yard(bpy.data.materials["Street setts"])
Q.words("cannery")
s = F.Soup("cannery")
rng = s.rng
W0, E0, N0 = -281.3, -224.5, 139.9                 # the lot: x W0..E0, y 0..N0
PACK, COLD, LONG, TIN, SHELL, BOIL = (W0, -250.0, 0.0, 30.0), (-238.5, E0, 0.0, 46.0), (-238.5, E0, 46.0, 84.0), (W0, -246.0, 84.0, N0), (-246.0, E0, 104.0, N0), (-273.0, -259.0, 46.0, 60.0)


def on(rect, k):
    t, l = side(rect, k)
    return s.turn(*t), l


def win(x, state="old", w=3.6, z=1.5, h=4.1, rise=0.45, **kw):
    return dict(x=x, z=z, w=w, h=h, rise=rise, kind="win", state=state, **kw)


def as_(o, kind, **kw):
    return {**o, "kind": kind, **kw}


with s.turn(0, 0, G):
    # ------------------------------------------------------------ the packing hall, on the corner of Harbour Street
    H = 7.9
    t, L = on(PACK, "s")
    with t:
        p = L / 5
        c = [(i + 0.5) * p for i in range(5)]
        front(s, L, H, [win(c[0], "dim"), win(c[1], "old"), dict(x=c[2], z=0, w=3.3, h=4.2, rise=0.42, kind="door", door="loading", color="Verdigris"), win(c[3], "lit"), as_(win(c[4]), "boards")],
              piers=[0.29] + [i * p for i in range(1, 5)] + [L - 0.29], anchors=(6.0,))
        s.box("Paint dark", c[2] - 7.6, c[2] + 7.6, -0.27, -0.14, 5.72, 7.28, "")                        # the long board with their name
        for z in (5.66, 7.22):
            s.box("Paint cream", c[2] - 7.68, c[2] + 7.68, -0.31, -0.12, z, z + 0.12, "")
        word(s, "merrow", c[2], 5.86, w=10.8, y=-0.28)
        for x in (c[2] - 4.6, c[2], c[2] + 4.6):
            shade_lamp(s, x, 7.62, -0.18, 0.95, 130)
        word(s, "lights", c[2] + 2.35, 1.75, w=0.95, y=-0.03)
        with s.near(150): F.downpipe(s, 2 * p + 0.45, 0, H - 0.6, 0.0)
        with s.near(150): F.downpipe(s, 4 * p + 0.45, 0, H - 0.6, 0.0)
    t, L = on(PACK, "w")
    with t:
        p = L / 5
        c = [(i + 0.5) * p for i in range(5)]
        front(s, L, H, [as_(win(c[0]), "brick"), win(c[1], "dead"), dict(x=c[2], z=0, w=2.6, h=3.4, rise=0.35, kind="door", door="roller"), win(c[3], "old"), win(c[4], "dim")],
              piers=[0.29] + [i * p for i in range(1, 5)] + [L - 0.29], anchors=(6.3,))
        s.box("Brick soot", 0, L, 0, 0.34, H, H + 0.34, "b")
        coping(s, (0, 0.17, H + 0.40), (L, 0.17, H + 0.40))
        with s.near(150): F.downpipe(s, p + 0.45, 0, H - 0.6)
        with s.near(150): F.downpipe(s, 3 * p + 0.45, 0, H - 0.6)
        tube_lamp(s, c[2], 3.95, watts=170)
    t, L = on(PACK, "e")
    with t:
        p = L / 5
        c = [(i + 0.5) * p for i in range(5)]
        front(s, L, H, [as_(win(c[0]), "sheet"), win(c[1], "dead"), win(c[2], "old"), dict(x=c[3], z=0, w=3.0, h=3.9, rise=0.4, kind="door", door="roller"), win(c[4], "lit")],
              piers=[0.29] + [i * p for i in range(1, 5)] + [L - 0.29])
        tube_lamp(s, c[3], 4.5, watts=190)
        with s.near(150): F.downpipe(s, 2 * p + 0.45, 0, H - 0.6)
    t, L = on(PACK, "n")
    with t:
        p = L / 5
        c = [(i + 0.5) * p for i in range(5)]
        front(s, L, H, [win(c[0], "lit"), dict(x=c[1], z=0, w=3.3, h=4.2, rise=0.42, kind="door", door="loading", color="Verdigris"), win(c[2], "lit"), win(c[3], "dead"), as_(win(c[4]), "boards")],
              piers=[0.29] + [i * p for i in range(1, 5)] + [L - 0.29])
        tube_lamp(s, c[1], 4.75, watts=210)
        word(s, "one", c[1] + 2.5, 2.7, h=1.3)
        with s.near(150): F.downpipe(s, 3 * p + 0.45, 0, H - 0.6)
    with s.turn(PACK[0], PACK[2]):
        Q.sawtooth(s, PACK[1] - PACK[0], PACK[3], H, 5, 3.3, state=lambda i, k: "lit" if (i in (1, 4) and k < 5) or (i == 3 and k in (2, 3)) else "dead" if i == 0 else "old")

    # ------------------------------------------------------------ the office, three floors of being kept waiting
s.flush("Cannery")
with at(W0, 39.4, G, -90):
    F.building(9.4, 9.5, 3, "italianate", 7, "doors", left=True, right=8.2, back=True, wall="Brick soot", lit=0.3, fire=0, oriel=0, porch=1)
s.rng = rng
with s.turn(0, 0, G):
    with s.turn(W0, 39.4, 0, -90):
        word(s, "office", 1.35, 3.55, w=1.5, y=-0.06)

    # ------------------------------------------------------------ the cold store, three floors on the canal
    H, R = 11.0, 4.4
    P3 = (0.29, 4.8, 9.2, 13.71)
    def tall(x, k, state="old", kind="win"):
        return dict(x=x, z=(1.3, 4.75, 8.15)[k], w=1.75, h=2.15, rise=0.32, kind=kind, state=state)
    def hatch(x, k):
        return dict(x=x, z=(0.0, 4.45, 7.85)[k], w=2.3 if k == 0 else 1.75, h=3.2 if k == 0 else 2.45, rise=0.32, kind="door", door="plank" if k else "loading", color="Crane paint" if k else "Verdigris")
    t, L = on(COLD, "s")
    with t:
        front(s, L, H, [tall(2.6, 0, "dim"), tall(2.6, 1, kind="brick"), tall(2.6, 2), hatch(7, 0), hatch(7, 1), hatch(7, 2), tall(11.4, 0, kind="boards"), tall(11.4, 1, "lit"), tall(11.4, 2, "dead")],
              m="Brick red", arch="Brick soot", piers=P3, anchors=(4.1, 7.5))
        g = [(0, H - 0.01), (L, H - 0.01), (L, H + 0.45), (L - 0.9, H + 0.45), (L / 2 + 0.9, H + R + 0.55), (L / 2 + 0.9, H + R + 1.25), (L / 2 - 0.9, H + R + 1.25), (L / 2 - 0.9, H + R + 0.55), (0.9, H + 0.45), (0, H + 0.45)]
        s.prism("Brick red", g, 0, 0.36, ends=2)
        for a, c in zip(g[2:], g[3:]):
            if abs(a[0] - c[0]) > 0.1:
                coping(s, (a[0], 0.18, a[1] + 0.05), (c[0], 0.18, c[1] + 0.05), 0.52, 0.13)
        word(s, "fish", L / 2, H + 0.55, w=4.5, y=-0.02)
        word(s, "cold", 2.75, 7.05, w=3.5)
        word(s, "two", 11.4, 7.05, h=0.9)
        s.box("Old timber", L / 2 - 0.12, L / 2 + 0.12, -1.35, 0.3, H + 0.02, H + 0.30, "")                 # the hoist
        s.lathe("Rust iron", L / 2, -1.1, [(0.0, H - 0.34), (0.12, H - 0.30), (0.13, H - 0.16), (0.0, H - 0.10)], 8)
        s.tube("Ironwork", [(L / 2, -1.1, H - 0.2), (L / 2, -1.1, 7.0)], 0.013, 4)
        s.tube("Ironwork", [(L / 2, -1.1, 7.0), (L / 2 + 0.09, -1.1, 6.9), (L / 2 + 0.05, -1.1, 6.78), (L / 2 - 0.06, -1.1, 6.80)], 0.02, 5)
        shade_lamp(s, L / 2, 4.0, 0, 0.8, 230)
        word(s, "hoist", L / 2 + 1.85, 1.9, w=0.72, y=-0.03)
        with s.near(150): F.downpipe(s, 4.5 - 0.35, 0, H - 0.6)
    for k in "ew":
        t, L = on(COLD, k)
        with t:
            p = L / 9
            ops = []
            for i in range(9):
                x = (i + 0.5) * p
                for f in range(3):
                    if k == "w" and f == 1 and i in (5,):
                        continue                                              # the conveyor comes in here
                    q = rng.random()
                    if i in (2, 6):
                        ops.append(hatch(x, f))
                    elif k == "w" and f == 0 and i == 4:
                        ops.append(hatch(x, 0))
                    else:
                        ops.append(tall(x, f, "lit" if (k, i, f) in (("e", 3, 1), ("e", 4, 1), ("w", 1, 1), ("w", 7, 0), ("e", 8, 0)) else "dead" if q < 0.3 else "old", "brick" if 0.42 < q < 0.52 else "boards" if q > 0.88 else "win"))
            front(s, L, H, ops, m="Brick red", arch="Brick soot", piers=[0.29] + [i * p for i in range(1, 9)] + [L - 0.29], anchors=(4.1, 7.5))
            for i in (1, 4, 7):
                with s.near(150): F.downpipe(s, i * p + 0.45, 0, H - 0.5)
            s.tube("Ironwork", [(0, -0.30, H + 0.02), (L, -0.30, H + 0.02)], 0.08, 6, caps=True)
            for i in (2, 6) if k == "e" else ():                              # timber lucams that lean out over the water
                x = (i + 0.5) * p
                z0, z1, o = 7.55, 11.2, 1.75
                for q, yaw in ((-1, 0), (1, 0)):
                    s.box("Old timber", x + q * 1.15 - 0.03, x + q * 1.15 + 0.03, -o, 0, z0, z1, "kb")
                s.box("Old timber", x - 1.18, x - 0.62, -o - 0.04, -o + 0.02, z0, z1, "k"); s.box("Old timber", x + 0.62, x + 1.18, -o - 0.04, -o + 0.02, z0, z1, "k")
                s.box("Old timber", x - 0.62, x + 0.62, -o - 0.04, -o + 0.02, z1 - 0.9, z1, "k")
                s.quad("Paint dark", (x - 0.62, -o + 0.05, z0), (x + 0.62, -o + 0.05, z0), (x + 0.62, -o + 0.05, z1 - 0.9), (x - 0.62, -o + 0.05, z1 - 0.9))
                s.box("Old timber", x - 1.18, x + 1.18, -o, 0.0, z0 - 0.07, z0, "k")
                s.prism("Old timber", [(x - 1.2, z1), (x + 1.2, z1), (x, z1 + 1.15)], -o - 0.02, 1.2, ends=1)
                for q in (-1, 1):
                    a, c, d, e = (x + q * 1.42, -o - 0.28, z1 - 0.12), (x + q * 1.42, 2.4, z1 - 0.12), (x, 2.4, z1 + 1.26), (x, -o - 0.28, z1 + 1.26)
                    F._slope(s, "Slate", *((c, a, e, d) if q < 0 else (a, c, d, e)))
                    strut(s, "Old timber", (x + q * 1.0, 0, z0 - 1.5), (x + q * 1.0, -o + 0.2, z0 - 0.1), 0.14, 0.14)
                    strut(s, "Paint cream", (x + q * 1.42, -o - 0.28, z1 - 0.17), (x, -o - 0.28, z1 + 1.21), 0.05, 0.18)
                s.box("Old timber", x - 0.1, x + 0.1, -o - 0.75, 0, z1 - 0.75, z1 - 0.53, "")
                s.tube("Ironwork", [(x, -o - 0.6, z1 - 0.7), (x, -o - 0.6, 2.6 if i == 2 else 5.4)], 0.013, 4)
                s.lathe("Rust iron", x, -o - 0.6, [(0.0, (2.6 if i == 2 else 5.4) - 0.3), (0.07, (2.6 if i == 2 else 5.4) - 0.22), (0.05, 2.6 if i == 2 else 5.4), (0.0, (2.6 if i == 2 else 5.4) + 0.05)], 8)
            if k == "e":
                shade_lamp(s, 2.5 * p + 1.9, 4.1, 0, 0.9, 260)
                shade_lamp(s, 6.5 * p + 1.9, 4.1, 0, 0.9, 260)
            else:                                                             # a tin roof over the siding
                a, c = 3.6 * p, 8.9 * p
                Q.sheets(s, "Corrugated", (a, -3.1, 4.25), (c, -3.1, 4.25), (c, 0.0, 4.62), (a, 0.0, 4.62), 0.25)
                s.quad("Corrugated", (c, -3.1, 4.22), (a, -3.1, 4.22), (a, 0.0, 4.59), (c, 0.0, 4.59))
                strut(s, "Rust iron", (a, -3.05, 4.15), (c, -3.05, 4.15), 0.10, 0.16)
                n = 5
                for i in range(n):
                    x = a + 0.4 + (c - a - 0.8) * i / (n - 1)
                    strut(s, "Rust iron", (x, 0, 4.50), (x, -3.05, 4.14), 0.07, 0.10)
                    strut(s, "Rust iron", (x, 0, 3.2), (x, -1.9, 4.24), 0.06, 0.06)
                for x in (a + 5, a + 14, a + 22):
                    with s.turn(x, 0, 0):
                        s.tube("Street cold tube", [(-0.6, -1.7, 4.12), (0.6, -1.7, 4.12)], 0.022, 6, caps=True)
                        s.box("Zinc", -0.66, 0.66, -1.78, -1.62, 4.15, 4.24, "")
                        Q.lamp(s, (0, -1.7, 4.02), WHITE, 210, 0.25, "spot", (0, -2.1, 0), 165)
    with s.turn(COLD[0], 0):                                                  # its slates, and the gable over the lower shed
        L, D = 14.0, 46.0
        k = R / 7
        for q in (0, 1):
            x0, x1 = (-0.25, 7.0) if q == 0 else (14.25, 7.0)
            e = H + 0.15 - 0.25 * k
            v = (x0, D - 0.36, e), (x0, 0.36, e), (x1, 0.36, H + R + 0.15), (x1, D - 0.36, H + R + 0.15)
            v = v if q == 0 else (v[1], v[0], v[3], v[2])
            F._slope(s, "Slate", *v); F._slipped(s, *v, n=26)
        s.tube("Slate", [(7, 0.3, H + R + 0.16), (7, D - 0.3, H + R + 0.16)], 0.12, 6, caps=True)
        for y in (9, 21, 34):
            for x in (3.4, 10.6):
                z = H + 0.15 + (3.4 if x < 7 else 14 - x) * k
                s.box("Zinc", x - 0.5, x + 0.5, y - 0.9, y + 0.9, z - 0.35, z + 0.30, "b")
                s.quad("Window glass", (x - 0.42, y - 0.82, z + 0.31), (x + 0.42, y - 0.82, z + 0.31), (x + 0.42, y + 0.82, z + 0.31), (x - 0.42, y + 0.82, z + 0.31))
        F.vents(s, 7, 28, H + R + 0.05, 2, 0.5)
    t, L = on(COLD, "n")
    with t:
        s.wall("Brick red", 0, L, 5.8, H)
        s.prism("Brick red", [(0, H - 0.01), (L, H - 0.01), (L, H + 0.45), (L / 2, H + R + 0.65), (0, H + 0.45)], 0, 0.36, ends=2)
        coping(s, (0, 0.18, H + 0.5), (L / 2, 0.18, H + R + 0.70), 0.52, 0.13); coping(s, (L, 0.18, H + 0.5), (L / 2, 0.18, H + R + 0.70), 0.52, 0.13)

    # ------------------------------------------------------------ the long shed behind it
    H = 6.5
    for k in "ew":
        t, L = on(LONG, k)
        with t:
            p = L / 7
            ops = []
            for i in range(7):
                x = (i + 0.5) * p
                if k == "w" and i in (1, 4) or k == "e" and i == 5:
                    ops.append(dict(x=x, z=0, w=3.1, h=3.9, rise=0.4, kind="door", door="roller" if i != 4 else "loading", color="Hull plate"))
                else:
                    ops.append(win(x, "lit" if (k, i) in (("e", 1), ("e", 2), ("w", 2)) else "dead" if i in (0, 6) else "old", w=3.2, z=1.6, h=3.5, rise=0.4))
            front(s, L, H, ops, piers=[0.29] + [i * p for i in range(1, 7)] + [L - 0.29])
            for i in (2, 5):
                with s.near(150): F.downpipe(s, i * p + 0.45, 0, H - 0.5)
            tube_lamp(s, (5.5 if k == "e" else 4.5) * p, 4.55, watts=200)
    t, L = on(LONG, "n")
    with t:
        front(s, L, H, [win(2.6, "old", 2.6, 1.6, 3.4), dict(x=7, z=0, w=3.4, h=4.2, rise=0.4, kind="door", door="roller"), win(11.4, "lit", 2.6, 1.6, 3.4)], piers=(0.29, 4.8, 9.2, L - 0.29))
        tube_lamp(s, 7, 4.8, watts=200)
    with s.turn(LONG[0], LONG[2]):
        Q.monitor(s, 14.0, 38.0, H, 2.5, 3.6, 1.6, state=lambda i, q: "lit" if i in (2, 3, 4) else "dead" if i > 8 else "old", gables=(False, True))

    # ------------------------------------------------------------ the tinning hall, nine teeth along Cannery Road
    H = 6.9
    t, L = on(TIN, "w")
    with t:
        p = L / 9
        ops = []
        for i in range(9):
            x = (i + 0.5) * p
            o = win(x, ("old", "dead", "old", "lit", "old", "dead", "dim", "old", "old")[i], w=3.5, z=1.6, h=3.9)
            ops.append(as_(o, "brick") if i == 1 else as_(o, "boards") if i == 5 else dict(x=x, z=0, w=3.0, h=3.8, rise=0.4, kind="door", door="roller") if i == 4 else as_(o, "sheet") if i == 7 else o)
        front(s, L, H, ops, piers=[0.29] + [i * p for i in range(1, 9)] + [L - 0.29], anchors=(5.9,))
        for i in (2, 5, 8):
            with s.near(150): F.downpipe(s, i * p + 0.45, 0, H - 0.5)
        tube_lamp(s, 4.5 * p, 4.4, watts=180)
    t, L = on(TIN, "n")
    with t:
        p = L / 6
        c = [(i + 0.5) * p for i in range(6)]
        front(s, L, H, [win(c[0], "dead"), win(c[1], "old"), dict(x=c[2], z=0, w=3.2, h=4.0, rise=0.4, kind="door", door="loading", color="Hull plate"), win(c[3], "lit"), win(c[4], "dim"), as_(win(c[5]), "brick")],
              piers=[0.29] + [i * p for i in range(1, 6)] + [L - 0.29], anchors=(5.9,))
        shade_lamp(s, c[2], 4.75, 0, 0.9, 260)
        with s.near(150): F.downpipe(s, p + 0.45, 0, H - 0.5); F.downpipe(s, 4 * p + 0.45, 0, H - 0.5)
    t, L = on(TIN, "s")
    with t:
        p = L / 6
        c = [(i + 0.5) * p for i in range(6)]
        front(s, L, H, [win(c[0], "old"), dict(x=c[1], z=0, w=3.3, h=4.2, rise=0.42, kind="door", door="loading", color="Verdigris"), win(c[2], "lit"), win(c[3], "lit"), dict(x=c[4], z=0, w=3.3, h=4.2, rise=0.42, kind="door", door="roller"), win(c[5], "dead")],
              piers=[0.29] + [i * p for i in range(1, 6)] + [L - 0.29])
        s.box("Brick soot", 0, L, 0, 0.34, H, H + 0.34, "b")
        coping(s, (0, 0.17, H + 0.40), (L, 0.17, H + 0.40))
        tube_lamp(s, c[1], 4.8, watts=230); tube_lamp(s, c[4], 4.8, watts=230)
        word(s, "three", c[4] - 2.45, 2.7, h=1.3)
        with s.near(150): F.downpipe(s, 2 * p + 0.45, 0, H - 0.6); F.downpipe(s, 5 * p + 0.45, 0, H - 0.6)
    t, L = on(TIN, "e")
    with t:
        p = L / 9
        front(s, L, H, [win((0 + 0.5) * p, "old"), dict(x=1.5 * p, z=0, w=2.6, h=3.4, rise=0.35, kind="door", door="roller"), win(2.5 * p, "dead"), win(4.5 * p, "dim"), as_(win(5.5 * p), "brick"), win(6.5 * p, "old"), win(7.5 * p, "dead")],
              piers=[0.29] + [i * p for i in range(1, 9)] + [L - 0.29])
    with s.turn(TIN[1], TIN[2], 0, 90):
        Q.sawtooth(s, N0 - 84, TIN[1] - TIN[0], H, 9, 3.2, state=lambda i, k: "lit" if i in (2, 5, 6) and k > 2 or i == 8 and k in (1, 2, 5, 6, 7) else "dead" if i in (1, 4) else "old")

    # ------------------------------------------------------------ the shell: walls, five trusses, sky
    H, T, R = 7.4, 0.42, 5.0
    x0, x1, y0, y1 = SHELL
    for k, rot in (("n", 0), ("s", 0)):
        t, L = on(SHELL, k)
        with t:
            p = L / 5
            c = [(i + 0.5) * p for i in range(5)]
            ops = [dict(x=q, z=1.7, w=2.5, h=4.0, rise=0.6, kind="void") for q in c]
            if k == "n":
                ops[1] = as_(ops[1], "boards"); ops[2] = dict(x=c[2], z=0, w=3.0, h=4.0, rise=0.5, kind="door", door="loading", color="Hull plate"); ops[3] = as_(ops[3], "win", state="dead")
            else:
                ops[2] = dict(x=c[2], z=0, w=3.0, h=4.0, rise=0.5, kind="void"); ops[4] = as_(ops[4], "brick")
            front(s, L, H, ops, m="Brick common", arch="Brick red", piers=[0.29] + [i * p for i in range(1, 5)] + [L - 0.29], back=T, anchors=(6.2,))
            m, r = L / 2, 1.15                                               # a gable with a round window that has lost its glass
            zc = H + 1.9
            ring = [(m + r * math.cos(a), zc + r * math.sin(a)) for a in np.linspace(math.pi / 2, math.pi * 1.5, 13)]
            top = [(m, H + R + 0.5), (0, H + 0.45), (0, H - 0.01), (m, H - 0.01)]
            left = [(m, H + R + 0.5)] + ring + [(m, H - 0.01), (0, H - 0.01), (0, H + 0.45)]
            s.prism("Brick common", left, 0, T, ends=2, off=(2.2, 0, 0))
            s.prism("Brick common", [(2 * m - a, z) for a, z in left], 0, T, ends=2, off=(2.2, 0, 0))
            s.arch("Brick red", [(m + r * math.cos(a), zc + r * math.sin(a)) for a in np.linspace(-0.001, math.pi * 2 - 0.001, 25)], 0.24, -0.03, 0.02, ends=False)
            for q in (0, L):
                coping(s, (q, T / 2, H + 0.5), (m, T / 2, H + R + 0.55), 0.56, 0.13)
            if k == "n":
                shade_lamp(s, c[2], 4.7, 0, 0.9, 200)
    t, L = on(SHELL, "e")
    with t:
        p = L / 6
        front(s, L, H, [dict(x=(i + 0.5) * p, z=1.7, w=3.0, h=4.0, rise=0.6, kind=("void", "void", "boards", "void", "brick", "void")[i]) for i in range(6)], m="Brick common", arch="Brick red", piers=[0.29] + [i * p for i in range(1, 6)] + [L - 0.29], back=T, anchors=(6.2,))
        s.box("Brick common", 0, L, 0, T, H, H + 0.02, "b")
        x = 0.0
        while x < L:                                                         # its top courses have been coming down for years
            n = min(rng.uniform(0.5, 1.6), L - x); s.box("Brick common", x, x + n, 0.0, T, H, H + rng.choice((0.0, 0.08, 0.15, 0.22, 0.30)) + 0.02, "b"); x += n
    m = (x0 + x1) / 2
    s.reach = 220
    for i in range(5):
        y = y0 + 4.6 + i * (y1 - y0 - 9.2) / 4
        a, c, r = (x0 + 0.4, y, H - 0.1), (x1 - 0.4, y, H - 0.1), (m, y, H + R - 0.1)
        for e in (a, c):
            strut(s, "Rust iron", e, r, 0.10, 0.16)
            q = [np.array(e) + (np.array(r) - np.array(e)) * t for t in (0.33, 0.66)]
            f = [np.array(e) + (np.array((m, y, H - 0.1)) - np.array(e)) * t for t in (0.33, 0.66)]
            for u, v in ((q[0], f[0]), (q[1], f[1]), (f[0], q[1]), (f[1], np.array(r))):
                strut(s, "Rust iron", u, v, 0.06, 0.06)
        strut(s, "Rust iron", a, c, 0.08, 0.10)
        strut(s, "Rust iron", (m, y, H - 0.1), r, 0.06, 0.06)
    for q in (-1, 1):
        for t in (0.12, 0.42, 0.72, 0.97):
            a = np.array((m + q * (m - x0 - 0.4) * (1 - t), 0, H - 0.1 + (R) * t + 0.12))
            for i in range(4):
                if rng.random() < 0.8:
                    ya, yb = y0 + 4.6 + i * 6.675, y0 + 4.6 + (i + 1) * 6.675
                    drop = rng.random() < 0.15
                    strut(s, "Old timber", a + (0, ya - 0.2, 0), a + (0, yb + 0.2, -0.9 if drop else 0), 0.10, 0.15)
        for i, (t0, t1) in ((0, (0.1, 0.75)), (3, (0.4, 1.0)), (1, (0.68, 1.0))):
            ya = y0 + 4.6 + i * 6.675 + rng.uniform(0, 2)
            f = lambda t, y: (m + q * (m - x0 - 0.4) * (1 - t), y, H + R * t + 0.12)
            v = f(t0, ya), f(t0, ya + 3.6), f(t1, ya + 3.6), f(t1, ya)
            F._slope(s, "Rust iron", *(v if q > 0 else (v[1], v[0], v[3], v[2])))
    for i in range(9):                                                       # what came down, where it came down
        a = rng.uniform(x0 + 2, x1 - 2); y = rng.uniform(y0 + 3, y1 - 3); u = rng.uniform(0, 3.1); l = rng.uniform(1.2, 2.4)
        strut(s, rng.choice(("Old timber", "Rust iron")), (a - l * math.cos(u), y - l * math.sin(u), 0.08), (a + l * math.cos(u), y + l * math.sin(u), rng.uniform(0.1, 0.9)), 0.14, 0.18, True)

    s.reach = 0

    # ------------------------------------------------------------ the boiler house and the chimney
    H = 9.6
    for k in "swne":
        t, L = on(BOIL, k)
        with t:
            p = L / 3
            c = [(i + 0.5) * p for i in range(3)]
            o = [win(q, ("dead", "old", "dim")[i] if k != "e" else ("old", "lit", "old")[i], w=2.5, z=2.2, h=5.6, rise=0.9) for i, q in enumerate(c)]
            if k == "s":
                o[1] = dict(x=c[1], z=0, w=3.2, h=4.4, rise=0.42, kind="door", door="roller")
            if k == "e":
                o[1] = dict(x=c[1], z=6.0, w=2.5, h=2.0, rise=0.5, kind="win", state="lit")
            front(s, L, H, o, m="Brick red", arch="Brick soot", piers=[0.29, p, 2 * p, L - 0.29])
            if k == "s":
                tube_lamp(s, c[1], 5.0, watts=220)
            if k in "we":
                with s.near(150): F.downpipe(s, p + 0.45, 0, H - 0.5)
    with s.turn(BOIL[0], BOIL[2]):
        Q.monitor(s, 14.0, 14.0, H, 2.6, 3.4, 1.7, m="Slate", wall="Brick red", state=lambda i, q: "dead")
    CX, CY, TOP = -254.9, 53.0, 37.0
    s.box("Brick red", BOIL[1] - 0.05, CX - 2.0, CY - 1.0, CY + 1.0, 1.9, 4.3, "lr")                     # the flue, on its arch
    for y in (CY - 0.75, CY + 0.75):
        s.box("Brick red", BOIL[1] + 1.0, BOIL[1] + 1.4, y - 0.25, y + 0.25, 0, 1.9, "tb")
    with s.turn(CX, CY):
        s.box("Dressed stone", -2.3, 2.3, -2.3, 2.3, 0, 0.55, "b")
        s.box("Brick red", -2.15, 2.15, -2.15, 2.15, 0.55, 5.6, "tb")
        sq = [(-2.15, 2.15), (-2.15, -2.15), (2.15, -2.15), (2.15, 2.15)]
        s.sweep("Dressed stone", sq, [(0, 5.3), (0.10, 5.4), (0.22, 5.62), (0.22, 5.84), (0.0, 6.0), (-0.3, 6.06)], closed=True, caps=False)
        for k, yaw in enumerate((0, 90, 180, 270)):                                                     # sunk panels
            with s.turn(0, 0, 0, yaw):
                for x in (-1.05, 1.05):
                    s.box("Brick soot", x - 0.7, x + 0.7, -2.2, -2.15, 1.2, 4.6, "k")
        rad = lambda z: 1.93 - (z - 6.0) / (TOP - 6.0) * 0.72
        z = [6.0 + (TOP - 6.0) * i / 6 for i in range(7)]
        Q.drum(s, "Brick red", 0, 0, [(rad(q), q) for q in z], 24)
        Q.drum(s, "Brick red", 0, 0, [(rad(TOP - 3.1), TOP - 3.1), (rad(TOP) + 0.16, TOP - 3.0), (rad(TOP) + 0.16, TOP - 2.7), (rad(TOP) + 0.02, TOP - 2.6)], 24)
        Q.drum(s, "Brick red", 0, 0, [(rad(TOP) + 0.02, TOP - 1.2), (rad(TOP) + 0.14, TOP - 1.0), (rad(TOP) + 0.26, TOP - 0.7), (rad(TOP) + 0.26, TOP + 0.0)], 24)
        Q.drum(s, "Dressed stone", 0, 0, [(rad(TOP) + 0.26, TOP), (rad(TOP) + 0.34, TOP + 0.03), (rad(TOP) + 0.30, TOP + 0.20), (rad(TOP) - 0.25, TOP + 0.24), (rad(TOP) - 0.28, TOP - 1.2)], 24)
        s.lathe("Paint dark", 0, 0, [(0, TOP - 1.0), (rad(TOP), TOP - 1.0)][::-1], 12)
        for q in np.arange(8.2, TOP - 3.5, 2.55):
            r = rad(q) + 0.018
            Q.drum(s, "Rust iron", 0, 0, [(r - 0.02, q), (r, q), (r, q + 0.11), (r - 0.02, q + 0.11)], 24)
            with s.near(120):
                s.box("Rust iron", -0.09, 0.09, -r - 0.05, -r + 0.02, q - 0.01, q + 0.12, "k")
        for i, c in enumerate("MERROW"):                                                                 # read from the street, from the bridge, from the hill
            z1 = TOP - 4.3 - i * 3.62
            for mid in (-55, 145):
                Q.word_round(s, "letter " + c, 0, 0, rad(z1 - 3.0), rad(z1), z1 - 3.0, z1, mid, 2.62)
        with s.turn(0, 0, 0, 100):
            n = 10
            for i in range(n):                                                                           # iron rungs up the side, in lengths that follow the batter
                za, zb = 6.2 + (TOP - 6.4) * i / n, 6.2 + (TOP - 6.4) * (i + 1) / n
                for q in (-0.21, 0.21):
                    strut(s, "Rust iron", (q, -rad(za) - 0.15, za), (q, -rad(zb) - 0.15, zb), 0.05, 0.025)
                with s.near(90):
                    for j in range(10):
                        z = za + (zb - za) * j / 10
                        s.tube("Rust iron", [(-0.21, -rad(z) - 0.15, z), (0.21, -rad(z) - 0.15, z)], 0.012, 3)
        s.tube("Ironwork", [(0.9, 0.9, TOP), (0.9, 0.9, TOP + 2.2)], 0.02, 5, caps=True)
        s.tube("Zinc", [(rad(6) * 0.72, -rad(6) * 0.72, 6.0), (rad(TOP) * 0.74, -rad(TOP) * 0.74, TOP)], 0.016, 4)

    # ------------------------------------------------------------ overhead: the gallery between the halls, pipes on trestles, the coal belt
    with s.near(170):
        y0, y1, z0, z1 = 17.4, 20.0, 4.75, 7.15
        x0, x1 = PACK[1], COLD[0]
        s.box("Rust iron", x0, x1, y0, y1, z0 - 0.04, z0, "lr")
        for y, k in ((y0, 0), (y1, 1)):
            with s.turn(x0 if not k else x1, y, z0, 0 if not k else 180):
                L = x1 - x0
                n = 5
                ops = [((i + 0.5) * L / n - 0.62, (i + 0.5) * L / n + 0.62, 1.05, 1.85, 0) for i in range(n)]
                s.wall("Corrugated", 0, L, 0, 2.35, ops)
                for i, o in enumerate(ops):
                    Q.works_window(s, (o[0] + o[1]) / 2, o[2], 1.24, 0.8, 0, "lit" if i in (1, 2) and not k else "dead" if i == 3 else "old", "Zinc", 0.02, (0.41, 0.4))
                for q in (0.35, 0.62):
                    s.quad("Rust iron", (L * q, -0.012, 0), (L * q + 0.9, -0.012, 0), (L * q + 0.9, -0.012, 1.0), (L * q, -0.012, 1.0))
                for zz, h in ((-0.16, 0.22), (2.3, 0.12)):
                    strut(s, "Rust iron", (0, -0.05, zz), (L, -0.05, zz), 0.12, h)
        ym = (y0 + y1) / 2
        for q in (-1, 1):
            v = (x0, ym + q * 1.5, z1 - 0.08), (x1, ym + q * 1.5, z1 - 0.08), (x1, ym, z1 + 0.42), (x0, ym, z1 + 0.42)
            Q.sheets(s, "Corrugated", *(v if q < 0 else (v[1], v[0], v[3], v[2])), 0.3)
        for y in (y0 + 0.15, y1 - 0.15):                                         # legs, clear of the drive
            for x in (x0 + 0.45, x1 - 0.35):
                strut(s, "Rust iron", (x, y, 0), (x, y, z0 - 0.05), 0.18, 0.18, up=(0, 1, 0))
            strut(s, "Rust iron", (x0 + 0.45, y, 3.6), (x0 + 1.7, y, z0 - 0.1), 0.10, 0.10)
            strut(s, "Rust iron", (x1 - 0.35, y, 3.6), (x1 - 1.6, y, z0 - 0.1), 0.10, 0.10)
        with s.turn(x0 + 4.6, y0 - 0.25, z0 - 0.16):
            s.box("Zinc", -0.7, 0.7, -0.10, 0.10, -0.08, 0.02, ""); s.tube("Street cold tube", [(-0.6, 0, -0.11), (0.6, 0, -0.11)], 0.022, 6, caps=True)
            Q.lamp(s, (0, 0, -0.2), WHITE, 260, 0.25, "spot", (0, 0.4, -4), 165)
        for i, (y, z, r) in enumerate(((60.4, 5.5, 0.21), (60.9, 5.42, 0.12), (61.25, 5.38, 0.08))):         # steam pipes over the drive
            s.tube("Zinc" if i == 0 else "Rust iron", [(-259.4, y, z), (-256.6, y, z), (-238.6, y, z)], r, 8)
            with s.near(90):
                for x in np.arange(-258, -239, 2.4):
                    s.tube("Rust iron", [(x, y, z), (x + 0.09, y, z)], r + 0.035, 8, caps=True)
        for x in (-250.6, -238.95):
            for y in (60.0, 61.6):
                strut(s, "Rust iron", (x, y, 0), (x, y, 5.3), 0.14, 0.14, up=(0, 1, 0))
            strut(s, "Rust iron", (x, 59.9, 5.18), (x, 61.7, 5.18), 0.12, 0.16)
            strut(s, "Rust iron", (x, 60.0, 2.6), (x, 61.6, 5.1), 0.06, 0.06)
        strut(s, "Rust iron", (-250.6, 60.0, 5.16), (-238.95, 60.0, 5.16), 0.10, 0.16); strut(s, "Rust iron", (-250.6, 61.6, 5.16), (-238.95, 61.6, 5.16), 0.10, 0.16)
        a, c = np.array((-276.0, 62.6, 0.75)), np.array((-262.2, 62.6, 8.3))                                 # the coal belt
        Q.lattice(s, "Rust iron", a, c, 0.95, 0.55, 14, 0.07, 0.045)
        strut(s, "Street rubber", a + (0, 0, 0.36), c + (0, 0, 0.36), 0.62, 0.02); strut(s, "Street rubber", a - (0, 0, 0.12), c - (0, 0, 0.12), 0.62, 0.015)
        with s.near(70):
            for i in range(15):
                q = a + (c - a) * i / 14
                s.tube("Rust iron", [q + (0, -0.42, 0.33), q + (0, 0.42, 0.33)], 0.045, 6)
        for t in (0.42, 0.78):
            q = a + (c - a) * t
            for y in (-0.8, 0.8):
                strut(s, "Rust iron", (q[0], q[1] + y * 1.3, 0), (q[0], q[1] + y * 0.55, q[2] - 0.2), 0.12, 0.12, up=(0, 1, 0))
            strut(s, "Rust iron", (q[0], q[1] - 0.95, q[2] * 0.3), (q[0], q[1] + 0.8, q[2] * 0.75), 0.06, 0.06)
        s.box("Corrugated", -263.4, -260.6, 60.0, 63.6, 7.6, 10.2, ""); s.prism("Corrugated", [(60.0, 10.2), (63.8, 10.2), (63.8, 10.26), (60.0, 10.9)], -263.6, -260.4, "x", ends=2)
        for x in (-263.2, -260.8):
            strut(s, "Rust iron", (x, 63.4, 0), (x, 63.4, 7.6), 0.16, 0.16, up=(0, 1, 0)); strut(s, "Rust iron", (x, 60.1, 4.2), (x, 63.3, 7.5), 0.08, 0.08)
        s.lathe("Paint dark", -276.4, 62.2, [(1.9, 0.0), (1.5, 0.25), (0.9, 0.62), (0.4, 0.86), (0.0, 0.95)], 11)                 # and the last of the coal

    # ------------------------------------------------------------ the walls and the gates
    with s.turn(W0, 65.6, 0, -90):
        F.wall_strip(s, 26.2, 2.9, "Brick soot", glass_=True)
        word(s, "gate", 1.9, 1.15, w=1.25, y=-0.012)
    with s.turn(W0, 84.0, 0, -90):
        F.wall_strip(s, 10.6, 2.9, "Brick soot", glass_=True)
    for y in (65.95, 73.05):
        s.box("Brick soot", W0 - 0.08, W0 + 0.72, y - 0.4, y + 0.4, 0, 3.5, "b"); s.box("Dressed stone", W0 - 0.16, W0 + 0.80, y - 0.48, y + 0.48, 3.5, 3.72, "")
        s.lathe("Dressed stone", W0 + 0.32, y, [(0.16, 3.72), (0.12, 3.80), (0.27, 3.98), (0.29, 4.10), (0.20, 4.30), (0.0, 4.38)], 10)
    with s.turn(W0 + 0.2, 72.55, 0, -90):
        Q.gate(s, 6.1, 2.8, 3.05, 0.12, "iron", None, 92, True)
        pass
    arch = [(W0 + 0.32, 66.24 + 6.52 * t, 4.35 + 0.95 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 13)]
    for x, y, z in (arch[0], arch[-1]):                                      # its feet stand on the piers, inside the stone balls
        s.tube("Ironwork", [(x, y, 3.70), (x, y, z + 0.64)], 0.035, 5)
    s.tube("Ironwork", arch, 0.04, 5); s.tube("Ironwork", [(x, y, z + 0.62) for x, y, z in arch], 0.03, 5)
    with s.near(90):
        for (x, y, z) in arch[1:-1]:
            s.tube("Ironwork", [(x, y, z), (x, y, z + 0.62)], 0.012, 4)
    with s.turn(W0 + 0.32, 69.5, 5.24, -90):
        s.lathe("Ironwork", 0, 0, [(0.05, -0.45), (0.19, -0.40), (0.22, -0.05), (0.06, 0.06), (0.0, 0.1)], 8); s.lathe("Lantern mantle", 0, 0, [(0.0, -0.50), (0.05, -0.47), (0.05, -0.42)], 6)
        Q.lamp(s, (0, 0, -0.62), LANTERN, 420, 0.08)
    for x in (-249.55, -238.95):                                             # Harbour Street gate: ten metres between brick posts
        s.box("Brick red", x - 0.42, x + 0.42, -0.05, 0.79, 0, 3.6, "b"); s.box("Dressed stone", x - 0.5, x + 0.5, -0.13, 0.87, 3.6, 3.82, "")
        s.lathe("Dressed stone", x, 0.37, [(0.16, 3.82), (0.12, 3.90), (0.27, 4.08), (0.29, 4.20), (0.20, 4.40), (0.0, 4.48)], 10)
    with s.turn(-249.05, 0.35):
        Q.gate(s, 9.6, 2.8, 4.8, 0.12, "sheet", None, 91, True)

    # ------------------------------------------------------------ the siding: seventy metres of it, going nowhere at both ends
    with s.near(120):
        for x in (-241.15, -239.72):
            s.box("Rust iron", x - 0.035, x + 0.035, 5.2, 80.6, -0.02, 0.018, "b"); s.box("Paint dark", x + (0.04 if x < -240 else -0.10), x + (0.10 if x < -240 else -0.04), 5.2, 79, 0.001, 0.006, "b")
        with s.turn(-240.43, 80.6):                                              # the buffer
            for x in (-0.72, 0.72):
                s.tube("Rust iron", [(x, 0, 0), (x, 0.7, 0.10), (x, 1.15, 0.55), (x, 1.25, 1.15)], 0.05, 5)
                strut(s, "Rust iron", (x, 1.2, 1.0), (x, 2.4, 0.0), 0.10, 0.10)
            s.box("Hull plate", -1.15, 1.15, 0.92, 1.18, 0.82, 1.22, "")
            for x in (-0.86, 0.86):
                s.tube("Rust iron", [(x, 0.92, 1.02), (x, 0.62, 1.02), (x, 0.60, 1.02), (x, 0.56, 1.02)], 0.07, 8)
                s.tube("Rust iron", [(x, 0.62, 1.02), (x, 0.56, 1.02)], 0.19, 10, caps=True)
            s.lathe("Signal red", 0, 1.05, [(0, 1.27), (0.055, 1.29), (0.055, 1.38), (0.0, 1.41)], 8); s.box("Ironwork", -0.07, 0.07, 0.98, 1.12, 1.22, 1.27, "")
            Q.lamp(s, (0, 0.85, 1.45), (1.0, 0.06, 0.03), 14, 0.05)
        with s.turn(-240.43, 75.6):                                              # an open wagon that missed the last train
            for y in (-1.6, 1.6):
                s.tube("Rust iron", [(-0.85, y, 0.46), (0.85, y, 0.46)], 0.06, 6)
                for x in (-0.72, 0.72):
                    s.tube("Rust iron", [(x - 0.05, y, 0.46), (x + 0.05, y, 0.46)], 0.46, 16, caps=True); s.tube("Rust iron", [(x * 0.94 - 0.02, y, 0.46), (x * 0.94 + 0.02, y, 0.46)], 0.50, 16, caps=True)
                    q = 1.02 if x > 0 else -1.02
                    s.box("Rust iron", q - 0.05, q + 0.05, y - 0.16, y + 0.16, 0.32, 0.86, "")
                    with s.near(50):
                        for zz in range(5):
                            s.box("Ironwork", q - 0.05, q + 0.05, y - 0.5 + zz * 0.04, y + 0.5 - zz * 0.04, 0.68 + zz * 0.035, 0.70 + zz * 0.035, "")
            for x in (-1.05, 1.05):
                strut(s, "Rust iron", (x, -2.75, 0.96), (x, 2.75, 0.96), 0.09, 0.24)
            s.box("Old timber", -1.18, 1.18, -2.8, 2.8, 1.06, 1.14, "")
            for y in (-2.8, 2.8):
                s.box("Hull plate", -1.18, 1.18, y - 0.08, y + 0.08, 0.80, 1.12, "")
                for x in (-0.86, 0.86):
                    o = 0.42 if y > 0 else -0.42
                    s.tube("Rust iron", [(x, y, 0.98), (x, y + o, 0.98)], 0.06, 8); s.tube("Rust iron", [(x, y + o, 0.98), (x, y + o * 1.12, 0.98)], 0.18, 10, caps=True)
            for x in (-1.18, 1.18):
                for i in range(4):
                    s.box("Old timber", x - 0.03, x + 0.03, -2.78, 2.78, 1.15 + i * 0.235, 1.15 + i * 0.235 + 0.215, "")
                for y in (-2.7, -0.75, 0.75, 2.7):
                    s.box("Rust iron", x + (0.03 if x > 0 else -0.07), x + (0.07 if x > 0 else -0.03), y - 0.06, y + 0.06, 0.90, 2.10, "")
            for y in (-2.78, 2.78):
                for i in range(4):
                    s.box("Old timber", -1.15, 1.15, y - 0.03, y + 0.03, 1.15 + i * 0.235, 1.15 + i * 0.235 + 0.215, "")

# ---------------------------------------------------------------- the canal side
with s.turn(E0, 0, G, 90):                                                   # one lamp for every thirty paces of quay
    for y, z in ((4.0, 3.4), (22.5, 3.5), (43.2, 3.4), (59.0, 4.9), (81.2, 4.9)):
        Q.shade_lamp(s, y, z, -0.14, 0.8, 270)
    for y in (108.8, 125.2, 137.2):
        Q.shade_lamp(s, y, 3.9, -0.14, 0.8, 230)
    Q.shade_lamp(s, 90.0, 2.45, 0.0, 0.6, 190)
with s.turn(LONG[0], LONG[3], G, -90):
    Q.shade_lamp(s, 5.4, 4.6, -0.14, 0.9, 260)                               # over the wagon
with s.turn(TIN[0], TIN[2], G):
    Q.shade_lamp(s, 17.65, 4.4, -0.14, 0.95, 320); Q.shade_lamp(s, 29.4, 4.4, -0.14, 0.95, 280)
with s.turn(BOIL[1], BOIL[2], G, 90):
    Q.shade_lamp(s, 12.4, 4.6, -0.14, 0.9, 240)
with s.turn(-233.2, 114.6, G):                                               # somebody keeps a fire in a drum, out of the wind
    Q.barrel(s, 0, 0, 0, 0.29, 0.86, "Rust iron")
    s.lathe("Lantern mantle", 0, 0, [(0.265, 0.79), (0.18, 0.85), (0.0, 0.88)], 9)
    for i in range(5):
        strut(s, "Old timber", (0.12 * math.cos(i * 1.3), 0.12 * math.sin(i * 1.3), 0.7), (0.24 * math.cos(i * 1.3 + 2), 0.24 * math.sin(i * 1.3 + 2), 1.12 + 0.05 * i), 0.05, 0.04, True)
    Q.lamp(s, (0, 0, 1.12), (1.0, 0.42, 0.10), 520, 0.16, name="Fire drum")
    Q.case(s, 1.25, -0.5, 0, 0.6, 0.45, 0.42, 24); Q.case(s, -1.1, 0.75, 0, 0.55, 0.4, 0.38, -40)
with s.turn(-222.0, -2.2, 0, 90):
    Q.quay_wall(s, 142.6, ladders=(16.5, 52.0, 88.0, 121.0))
with s.turn(-222.0, 0, 0, 90):
    for y in (6.0, 21.5, 37.0, 60.0, 76.0, 100.0, 118.0, 133.0):
        Q.bollard(s, y, 0.34, G, 0.15, 0.5)
    for y in (13.2, 30.4, 66.0, 94.0):
        Q.tyre(s, y, 0.0, -0.55)
with s.turn(E0, 84.0, G, 90):
    F.wall_strip(s, 20.0, 2.6, "Brick common", gaps=[(7.0, 11.6)])
    Q.gate(s, 4.5, 2.5, 9.3, 0.15, "iron", None, 80, True)
    word(s, "hoist", 5.6, 1.4, w=0.7, y=-0.015)
with s.turn(-235.5, 97.5, G):                                                # a boiler, drawn like a tooth and left where it lay
    P = [[(x, 1.18 * r * math.cos(a), 1.35 + 1.18 * r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 21)] for x, r in ((-3.0, 0.0), (-2.96, 0.55), (-2.80, 0.9), (-2.55, 1.0), (-1.2, 1.0), (-1.2, 1.015), (-1.05, 1.015), (-1.05, 1.0), (0.6, 1.0), (0.6, 1.015), (0.75, 1.015), (0.75, 1.0), (2.3, 1.0), (2.55, 0.9), (2.72, 0.55), (2.76, 0.0))]
    Q.grid(s, "Rust iron", P)
    s.lathe("Rust iron", -0.2, 0, [(0.42, 2.40), (0.42, 2.85), (0.50, 2.86), (0.50, 2.93), (0.0, 2.95)], 12)
    s.tube("Rust iron", [(-3.0, 0.0, 1.1), (-3.12, 0.0, 1.1)], 0.34, 12, caps=True)
    for x in (-1.9, 1.6):
        s.prism("Old timber", [(-1.0, 0), (1.0, 0), (0.95, 0.42), (0.45, 0.30), (-0.45, 0.30), (-0.95, 0.42)], x - 0.16, x + 0.16, "x", ends=2)

# ---------------------------------------------------------------- the yard's litter
with s.turn(-251.2, 56.8, G, 38): Q.flood(s, 8.4, 900)
with s.turn(-268.4, 82.9, G, 8): Q.flood(s, 8.0, 800)
with s.turn(-241.8, 103.2, G, 20): Q.flood(s, 7.2, 420)
with s.turn(0, 0, G):
    Q.sheeted(s, -256.2, 34.6, 0, 3.2, 2.2, 1.7, 4, 3)
    Q.case(s, -266.6, 31.35, 0, 1.4, 1.0, 1.1, 3); Q.case(s, -265.0, 31.3, 0, 1.2, 0.9, 0.9, -6); Q.case(s, -266.3, 31.4, 1.1, 1.1, 0.8, 0.8, 11)
    for x, y in ((-251.2, 41.0), (-251.9, 41.2), (-251.4, 41.8), (-277.8, 75.0), (-278.5, 75.3)):
        Q.barrel(s, x, y, 0, m=rng.choice(("Hull plate", "Rust iron", "Verdigris")))
    Q.barrel(s, -250.9, 43.6, 0, m="Rust iron", lie=True, yaw=70)
    Q.sheeted(s, -231.8, 87.2, 0, 2.6, 1.7, 1.3, 88, 8)
s.flush("Cannery")

for i, (n, big) in enumerate((((6, 5, 6), 0), ((6, 6, 5), 1), ((5, 5, 4), 2))):
    o = Q.tins(*n, seed=i, gone=(0.0, 0.1, 0.25)[i], label=("Hull plate", "Paint cream", "Hull plate")[i])
    spots = [[(-254.0, 82.4, 2), (-255.2, 82.3, -4), (-258.8, 82.5, 1), (-248.6, 31.6, 88), (-270.2, 82.3, 90)], [(-256.5, 82.6, 6), (-260.1, 82.2, -3), (-248.7, 33.2, 91), (-271.6, 82.6, 2)], [(-262.2, 82.4, 14), (-248.6, 34.9, 80), (-243.0 + 4.0, 47.2 - 100, 0)]][i]
    base = [(q.matrix_world.copy(), q) for q in o]
    for x, y, a in spots[1:]:
        if y > 0:
            Q.stamp(o, x, y, G, a)
    x, y, a = spots[0]
    for m0, q in base:
        q.matrix_world = Matrix.Translation((x, y, G)) @ Matrix.Rotation(math.radians(a), 4, "Z") @ m0

Q.far(thing("lorry", -266.5, 39.0, G, 96, (0.030, 0.052, 0.050)))
with at(-271.0, 33.4, G, 4): S.skip("olive", True)
with at(-248.35, 38.6, G, -90): S.pallets(6, 3)
with at(-265.4, 82.9, G, 0): S.pallets(4, 5)
with at(-242.2 - 14, 44.6, G, 180): S.dumpster("grey", 0.6)
with at(-228.6, 101.6, G, 0): S.sacks(4, 2)
with at(-240.6, 89.5, G, 0): S.shrub(1.3, 3)

# in the shell the ground has taken its own back
with at(-237.0, 126.0, G): S.tree("bare", 7.5, 4)
for i, (x, y) in enumerate(((-243.2, 113.0), (-229.0, 118.4), (-231.0, 134.0), (-242.0, 134.6), (-227.2, 108.4))):
    with at(x, y, G, i * 70): S.shrub(1.0 + 0.2 * (i % 3), i)
with at(-245.9, 121.0, G, 90): S.ivy((6.0, 6.2), 2, 0.3)
with at(-224.95, 131.0, G, -90): S.ivy((5.0, 6.4), 5, 0.3)
S.grass_tufts([(-245.4, 105.2, G), (-245.4, 138.8, G)], 0.5, 2)
S.grass_tufts([(-225.4, 138.6, G), (-225.4, 105.0, G)], 0.5, 3)
S.grass_tufts([(-238.3, 85.2, G), (-238.3, 88.0, G)], 0.4, 4)

# ---------------------------------------------------------------- pavements
with at(-259.8, -4.25, G, 180): S.hydrant("red")
with at(-272.4, -0.62, G, 0): S.bench(1.8, True, None, 2)
with at(-277.6, -4.2, G, 180): S.bin_cast("green")
with at(-252.0, -0.35, G, 0): S.cabinet(1.25, "grey")
with at(-229.2, -0.75, G, 3): S.crates(5, 4)
with at(-227.4, -4.25, G, 180): S.bollard("iron")
with at(-250.9, -4.35, G): S.bollard("stone")
with at(-237.4, -4.35, G): S.bollard("stone")
with at(-283.9, 22.0, G, 90): S.hydrant("yellow")
with at(-281.65, 55.0, G, -90): S.sacks(3, 9)
with at(-283.85, 64.9, G): S.bollard("stone")
with at(-283.85, 74.0, G): S.bollard("stone")
with at(-270.0, 140.35, G, 180): S.dumpster("green", 0.8)
with at(-254.6, 142.9, G, 0): S.hydrant("red")
with at(-232.6, 140.45, G, 180): S.sacks(3, 5)
for k, x, y in (("barrel", -249.9 + 1.2, 24.4), ("crate", -257.6, 0.0 - 0.8), ("crate", -258.4, -0.7), ("cone", -247.6, 27.9), ("barrel", -278.2, 80.9), ("bin", -283.7, 31.0), ("bag", -250.6, 45.6), ("crate", -264.0, 80.4)):
    loose(k, x, y)

# ---------------------------------------------------------------- pictures
shot("harbour", (-232, -20.5, 1.3), (-262, 4, 7), 24)
shot("corner", (-292.5, -20.0, 1.3), (-268, 14, 7), 24)
shot("road", (-292, 40, 1.3), (-281, 78, 6), 24)
shot("road2", (-287.5, 128, 1.3), (-280, 84, 6), 24)
shot("gate", (-293.5, 69.0, 1.5), (-262, 66, 7), 24)
shot("yard", (-277.5, 68.8, 1.76), (-246, 58, 6), 22)
shot("yard2", (-244.6, 62.0, 1.76), (-247, 12, 5), 24)
shot("yard3", (-246.0, 4.0, 1.5), (-244, 60, 7), 22)
shot("tins", (-251.6, 77.6, 1.7), (-262, 83.4, 2.0), 24)
shot("siding", (-243.8, 66.5, 1.6), (-240.2, 81, 1.4), 28)
shot("towpath", (-223.1, 142.0, 1.76), (-224.6, 80, 4.5), 24)
shot("towpath2", (-223.0, 2.5, 1.76), (-224.4, 60, 5.5), 22)
shot("across", (-200.6, 36.0, 1.76), (-224, 52, 5), 22)
shot("across2", (-200.6, 118.0, 1.76), (-224, 112, 5), 22)
shot("park", (-216, 151.5, 1.3), (-250, 139, 6.5), 24)
shot("park2", (-287, 152.5, 1.3), (-256, 138, 6), 24)
shot("shell", (-235.0, 101.5, 1.76), (-235.5, 124, 5), 20)
shot("above", (-210, -40, 62), (-254, 62, 0), 30)
shot("above2", (-318, 176, 62), (-252, 78, 0), 30)
shot("plan", (-253, 69, 190), (-253, 70, 0), 36, res=(16, 16))
Q.thin({"Street hydrant": 90, "Street skip": 170, "Street tree": 220, "Street shrub": 120, "Street bench": 120, "Street bin": 100, "Street pallets": 120, "Facade Paint cream": 170, "Facade Ironwork": 150})
Q.thrift()
Q.look()
Q.tally()
import _lamps; _lamps.night()
finish()
