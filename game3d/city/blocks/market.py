"""The fish quay: a long open iron market hall on a stone quay built out over the water, an ice house, a net loft, three trawlers.
The quay runs x 66..168 and out to y -42; the hall x 76..136 between two rows of columns at y -30.2 and -38.8. The water is at z -1.7."""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import *  # noqa
import facade as F, shops, street as S
from _mole_kit import *  # noqa
from _mole_kit import Kit, Line, Hull
import _mole_art as art

b = block("market")
R = random.Random(31)
setts, slabs = bpy.data.materials["Street setts"], bpy.data.materials["Paving"]
F.BOOK["Street setts"] = lambda n: setts
F.BOOK["Paving"] = lambda n: slabs
F.BOOK["Market floor"] = lambda n: mat(n, "concrete_floor_worn_001", 2.8, (0.052, 0.051, 0.048), (0.04, 0.5), normal=1.0, coat=0.75, mirror=0.55, dirt=0.4, stain=0.65, stain_scale=0.45)
PIC = mat("Quay pictures", image=ROOT / "art/city_market.png", rough=0.62, coat=0.15, cutout=True, dirt=0.25, stain=0.2, stain_scale=1.5)
sea_materials(); use_("steel", "art")
IRON = "Hull green"                                       # the hall's castings: harbour green over rust
X0, X1, YN, YS, YC = 76.0, 136.0, -30.2, -38.8, -34.5
W0, W1, QS = 66.0, 168.0, -42.0                            # the quay's west and east ends and its edge over the water
land = lambda x: -27.75 if x <= 150 else -27.75 + (x - 150) * 3.75 / 40


def picture(s, name, w, h=None, x=0.0, y=0.0, z=0.0):
    """One of the block's own pictures, upright, facing -Y, its foot at z."""
    u0, v0, u1, v1 = art.uv("market", name)
    h = h or w * (v1 - v0) / (u1 - u0)
    s.add("Quay pictures", [(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], ((0, 1, 2, 3),), uv=[[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]])
    return h


# ---------------------------------------------------------------- the quay
yard(setts)
deck([(W0, QS), (W1, QS), (W1, land(W1) + 0.3), (150, -27.5), (W0, -27.5)])
s = Kit(1)
flat = lambda m, p, z=G: s.add(m, [(x, y, z) for x, y in p], [tuple(range(4))] if len(p) == 4 else [(0, i, i + 1, -1) for i in range(1, len(p) - 1)])
hx0, hx1, hs, hn = X0 - 0.6, X1 + 0.6, YS - 0.5, YN + 0.5     # the hall's floor
for a, c in ((W0, hx0), (hx1, 150.0)):
    for y0, y1 in ((QS + 0.4, -34.5), (-34.5, -27.75)):
        n = math.ceil((c - a) / 12)
        for i in range(n):
            flat("Street setts", [(a + (c - a) * i / n, y0), (a + (c - a) * (i + 1) / n, y0), (a + (c - a) * (i + 1) / n, y1), (a + (c - a) * i / n, y1)])
flat("Street setts", [(150, QS + 0.4), (W1 - 0.4, QS + 0.4), (W1 - 0.4, land(W1)), (150, -27.75)])
for i in range(5):
    a, c = hx0 + (hx1 - hx0) * i / 5, hx0 + (hx1 - hx0) * (i + 1) / 5
    flat("Street setts", [(a, QS + 0.4), (c, QS + 0.4), (c, hs), (a, hs)]); flat("Street setts", [(a, hn), (c, hn), (c, -27.75), (a, -27.75)])
    flat("Market floor", [(a, hs + 0.22), (c, hs + 0.22), (c, YC - 0.17), (a, YC - 0.17)]); flat("Market floor", [(a, YC + 0.17), (c, YC + 0.17), (c, hn - 0.22), (a, hn - 0.22)])
for y in (hs, hn - 0.22):                                  # a granite edge round the hall
    x = hx0
    while x < hx1 - 0.05:
        n = min(R.uniform(1.0, 1.5), hx1 - x); s.box("Granite", x + 0.004, x + n - 0.004, y, y + 0.22, G - 0.1, G + R.uniform(0.004, 0.012), "b"); x += n
# the gully down the middle, under gratings
s.box("Paint dark", hx0, hx1, YC - 0.17, YC + 0.17, G - 0.12, G - 0.10, "blrfk")
for e in (-1, 1):
    s.box("Granite", hx0, hx1, *sorted((YC + e * 0.17, YC + e * 0.125)), G - 0.12, G + 0.002, "b")
with s.near(40):
    x = hx0 + 0.02
    while x < hx1:
        s.box("Ironwork", x, x + 0.022, YC - 0.125, YC + 0.125, G - 0.03, G - 0.002, "bfk"); x += 0.075
NETTING.append(("Quay pictures", art.uv("market", "net")))
path = [(62.0, -27.75), (W0, -27.75), (W0, QS), (W1, QS), (W1, land(W1)), (172.0, land(172.0))]
edge = sea_wall(s, path)
# timber piles and rubbing pieces down the face where the boats lie
for x in [70 + i * 4.3 for i in range(23)]:
    if x > 166:
        break
    s.box("Tarred boards", x - 0.15, x + 0.15, QS - 0.30 - 0.12, QS - 0.02, -3.2, -0.12 + R.uniform(-0.05, 0.02), "k")
    with s.near(35):
        for z in (-0.4, -1.1):
            s.lathe("Ironwork", x, QS - 0.43, [(0.03, z), (0.03, z + 0.04)], 6)
for x in (72, 76.6, 81, 93.8, 100.6, 114.5, 117.2, 130.6, 134.8, 142, 151.3, 157.6):
    tyre(s, x + R.uniform(-0.3, 0.3), QS - 0.21, -0.62 + R.uniform(-0.12, 0.05), R.choice((0.36, 0.36, 0.44)), 0.62)
for x in (79.0, 98.4, 137.4, 154.0):
    with s.turn(x, QS, G):
        ladder(s)
with s.turn(W0, -35.5, G, -90):
    ladder(s)
s.flush("Quay")
bolls = [(x, QS + 0.95) for x in (69.4, 80.4, 95.6, 101.4, 115.6, 118.6, 131.4, 141.0, 150.2, 164.6)]
for i, (x, y) in enumerate(bolls):
    stamp("Quay bollard" + ("" if i in (0, 7, 9) else " roped"), lambda k, w=i not in (0, 7, 9): bollard(k, w), x, y, G, R.uniform(0, 60))
S.railing([(62.0, -27.62, G), (65.8, -27.62, G)], "quay")
S.railing([(W1 + 0.15, land(W1) + 0.14, G), (172.0, land(172) + 0.14, G)], "quay")

# ---------------------------------------------------------------- the hall
EAVE, PITCH, LANT = 4.55, 0.52, 1.3
half = (YN - YS) / 2
up = lambda h: EAVE + (half - h) * PITCH                   # roof height at h metres from the ridge line
over = half + 0.85
cols = [X0 + 5 * i for i in range(13)]
CG, CW, CR = 106.0, 4.75, 2.32                             # the gabled middle on the street side


def column(k):
    k.box("Granite", -0.24, 0.24, -0.24, 0.24, 0, 0.16, "b")
    k.lathe(IRON, 0, 0, [(0.17, 0.16), (0.17, 0.30), (0.135, 0.38), (0.135, 0.82), (0.155, 0.86), (0.155, 0.92), (0.115, 0.97), (0.098, 3.28), (0.13, 3.34), (0.105, 3.42), (0.115, 3.60), (0.18, 3.76), (0.09, 3.80), (0.09, 4.34)], 10)
    k.box(IRON, -0.17, 0.17, -0.17, 0.17, 3.80, 3.88)
    for yaw in (0, 180, 90):                               # cast brackets, a curved rib with rings in it
        with k.turn(0, 0, 0, yaw):
            k.tube(IRON, [(1.13 - 1.02 * math.cos(q), 0, 3.50 + 0.80 * math.sin(q)) for q in np.linspace(0, math.pi / 2, 6)], 0.032, 4)
            with k.near(55):
                k.ring3(IRON, (0.36, 0, 4.09), 0.155, 0.018, "y", 12, 4); k.ring3(IRON, (0.68, 0, 4.19), 0.075, 0.014, "y", 9, 4)
    with k.near(35):
        for j in range(4):
            k.lathe("Ironwork", 0.19 * (-1) ** (j // 2), 0.19 * (-1) ** j, [(0.02, 0.16), (0.02, 0.185), (0.001, 0.19)], 6)


for x in cols:
    for y, yaw in ((YN, 180), (YS, 0)):
        with at(0, 0, 0):
            pass
        stamp("Market column", column, x, y, G, yaw)
s = Kit(2)
for y, e in ((YN, 1), (YS, -1)):                           # eaves beam: a plate girder with a cornice of its own
    s.box(IRON, X0 - 0.12, X1 + 0.12, y - 0.07, y + 0.07, 4.32, 4.60)
    s.box(IRON, X0 - 0.14, X1 + 0.14, y - 0.13, y + 0.13, 4.30, 4.34); s.box(IRON, X0 - 0.14, X1 + 0.14, y - 0.13, y + 0.13, 4.56, 4.60)
    with s.near(45):
        for i in range(int((X1 - X0) / 1.25) + 1):
            s.box(IRON, X0 + i * 1.25 - 0.02, X0 + i * 1.25 + 0.02, y - 0.115, y + 0.115, 4.34, 4.56, "tb")
P = lambda x, h, z: (x, YC + h, z)
for i, x in enumerate(cols):                                # trusses
    t = 0.05
    for e in (-1, 1):
        s.prism(IRON, [(YC + e * (half + 0.75), up(half + 0.75) - 0.20), (YC + e * (half + 0.75), up(half + 0.75) - 0.06), (YC + e * LANT, up(LANT) - 0.06), (YC, up(0) - 0.06), (YC, up(0) - 0.24), (YC + e * LANT, up(LANT) - 0.24)], x - t, x + t, axis="x", ends=2)
        s.box(IRON, x - t, x + t, *sorted((YC + e * (LANT - 0.05), YC + e * (LANT + 0.05))), up(LANT) - 0.06, 6.98)
        s.tube(IRON, [P(x, e * half * 0.52, 4.42), P(x, e * half * 0.52, up(half * 0.52) - 0.2)], 0.022, 5); s.tube(IRON, [P(x, e * half * 0.52, 4.44), P(x, e * 0.05, up(0) - 0.30)], 0.020, 5); s.tube(IRON, [P(x, e * (half - 0.1), 4.42), P(x, e * half * 0.52, up(half * 0.52) - 0.24)], 0.028, 5)
        s.prism(IRON, [(YC + e * 1.62, 6.90), (YC + e * 1.62, 7.02), (YC, 7.78), (YC, 7.64)], x - t, x + t, axis="x", ends=2)
    s.tube(IRON, [P(x, -half, 4.42), P(x, half, 4.42)], 0.028, 6); s.tube(IRON, [P(x, 0, 4.40), P(x, 0, up(0) - 0.2)], 0.022, 5)
    with s.near(60):
        s.lathe(IRON, x, YC, [(0.10, 4.36), (0.10, 4.48)], 8)
with s.near(80):                                            # purlins
    for e in (-1, 1):
        for h in (half * 0.86, half * 0.62, half * 0.42):
            s.box("Old timber", X0, X1, YC + e * h - 0.05, YC + e * h + 0.05, up(h) - 0.17, up(h) - 0.05, "t")
# the roof: sheets bay by bay, some newer, some of glass gone green
for i in range(12):
    a, c = cols[i] - (0.45 if i == 0 else 0), cols[i + 1] + (0.45 if i == 11 else 0)
    for e in (-1, 1):
        q = [P(a, e * over, up(over)), P(c, e * over, up(over)), P(c, e * LANT, up(LANT)), P(a, e * LANT, up(LANT))]
        if e > 0:
            q = [q[1], q[0], q[3], q[2]]
        F._slope(s, "Corrugated", *q)
        F._slope(s, "Corrugated", *[(x, y, z - 0.035) for x, y, z in (q[1], q[0], q[3], q[2])])
        nrm = np.array((0, e * PITCH, 1)); nrm = nrm / np.linalg.norm(nrm)
        if (i * 5 + (e > 0)) % 4 == 1:                     # a patched sheet
            h0, x0 = R.uniform(2.4, 3.2), a + R.uniform(0.6, 3)
            r = [P(x0, e * (h0 + 1.5), up(h0 + 1.5)), P(x0 + 1.5, e * (h0 + 1.5), up(h0 + 1.5)), P(x0 + 1.5, e * h0, up(h0)), P(x0, e * h0, up(h0))]
            r = r if e < 0 else [r[1], r[0], r[3], r[2]]
            F._slope(s, "Zinc", *[tuple(np.array(p) + nrm * 0.022) for p in r])
        if i % 3 == 0:                                     # roof lights
            h0, x0 = 1.75, a + 1.6
            r = [P(x0, e * (h0 + 1.7), up(h0 + 1.7)), P(x0 + 1.9, e * (h0 + 1.7), up(h0 + 1.7)), P(x0 + 1.9, e * h0, up(h0)), P(x0, e * h0, up(h0))]
            r = r if e < 0 else [r[1], r[0], r[3], r[2]]
            s.quad("Street sheeting", *[tuple(np.array(p) + nrm * 0.03) for p in r])
            for p, q_ in zip(r, r[1:] + r[:1]):
                s.tube(IRON, [tuple(np.array(p) + nrm * 0.03), tuple(np.array(q_) + nrm * 0.03)], 0.035, 4)
        # lantern: louvres between posts, a roof of its own
        y = YC + e * LANT
        for j in range(4):
            z = up(LANT) + 0.10 + j * 0.20
            s.add(IRON, [(a, y + e * 0.10, z), (c, y + e * 0.10, z), (c, y - e * 0.05, z + 0.17), (a, y - e * 0.05, z + 0.17)], ((0, 1, 2, 3), (3, 2, 1, 0)))
        q = [P(a, e * 1.72, 6.95), P(c, e * 1.72, 6.95), P(c, 0, 7.84), P(a, 0, 7.84)]
        q = q if e < 0 else [q[1], q[0], q[3], q[2]]
        F._slope(s, "Corrugated", *q); F._slope(s, "Corrugated", *[(x, y_, z - 0.03) for x, y_, z in (q[1], q[0], q[3], q[2])])
s.tube("Zinc", [P(X0 - 0.45, 0, 7.86), P(X1 + 0.45, 0, 7.86)], 0.075, 8, caps=True)
for e in (-1, 1):                                           # flashing at the lantern's foot, gutters, valance
    s.box("Zinc", X0 - 0.45, X1 + 0.45, *sorted((YC + e * (LANT - 0.02), YC + e * (LANT + 0.22))), up(LANT + 0.2) + 0.01, up(LANT) + 0.08, "b")
    y = YC + e * over
    for a, c in (((X0 - 0.45, CG - CW - 0.2), (CG + CW + 0.2, X1 + 0.45)) if e > 0 else ((X0 - 0.45, X1 + 0.45),)):
        s.tube("Ironwork", [(a, y + e * 0.07, up(over) + 0.01), (c, y + e * 0.07, up(over) + 0.01)], 0.075, 7, caps=True)
        s.box("Paint cream", a, c, *sorted((y - e * 0.05, y - e * 0.02)), up(over) - 0.30, up(over) - 0.03, "t")
        with s.near(110):                                  # its teeth
            n = int((c - a) / 0.17); v, f = [], []
            for i in range(n):
                x = a + (c - a) * i / n; w = (c - a) / n * 0.94; z = up(over) - 0.30
                k = len(v); yy = y - e * 0.02
                v += [(x, yy, z), (x, yy, z - 0.10), (x + w / 2, yy, z - 0.19), (x + w, yy, z - 0.10), (x + w, yy, z)]
                f += [(k, k + 1, k + 2, k + 3), (k, k + 3, k + 4, -1)] if e < 0 else [(k + 3, k + 2, k + 1, k), (k + 4, k + 3, k, -1)]
                k = len(v); v += [(p, yy - e * 0.03, q) for p, _, q in v[k - 5:k]]
                f += [(k + 3, k + 2, k + 1, k), (k + 4, k + 3, k, -1)] if e < 0 else [(k, k + 1, k + 2, k + 3), (k, k + 3, k + 4, -1)]
            s.add("Paint cream", v, f)
for x in (cols[0], cols[4], cols[8], cols[12]):             # rainwater pipes down the columns
    for y, e in ((YN, 1), (YS, -1)):
        s.tube("Ironwork", [(x + 0.18, YC + e * (over + 0.07), up(over) - 0.06), (x + 0.18, YC + e * (over + 0.05), up(over) - 0.25), (x + 0.18, y + e * 0.10, 3.7), (x + 0.18, y + e * 0.10, 0.22), (x + 0.18, y + e * 0.24, 0.10)], 0.045, 7)
# the boarded ends
for x, e in ((X0, -1), (X1, 1)):
    with s.turn(x + e * 0.08, YC, 0, 90 * e):              # -Y looks out of the hall
        top = lambda q: up(abs(q)) - 0.05 if abs(q) > LANT else 6.95 if abs(q) > 0.05 else 7.7
        q = [(-half - 0.6, up(half + 0.6) - 0.05), (-half - 0.6, up(half + 0.6) - 0.35)] + [(-half + 2 * half * i / 24, 4.28 - 0.10 * (i % 2)) for i in range(25)] + [(half + 0.6, up(half + 0.6) - 0.35), (half + 0.6, up(half + 0.6) - 0.05), (LANT, up(LANT) - 0.05), (LANT, 6.98), (1.6, 6.98), (0, 7.74), (-1.6, 6.98), (-LANT, 6.98), (-LANT, up(LANT) - 0.05)]
        s.prism("Clapboard", q, -0.05, 0.03, ends=2)
        for g in (-1, 1):
            s.prism("Paint cream", [(g * (half + 0.95), up(half + 0.95) - 0.10), (g * (half + 0.95), up(half + 0.95) + 0.12), (g * LANT, up(LANT) + 0.12), (g * LANT, up(LANT) - 0.10)], -0.12, -0.05, ends=2)
            s.prism("Paint cream", [(g * 1.78, 6.80), (g * 1.78, 6.98), (0, 7.90), (0, 7.70)], -0.12, -0.05, ends=2)
        n = 24; c = [(0.52 * math.cos(q_), 6.05 + 0.52 * math.sin(q_)) for q_ in np.arange(n) * 2 * math.pi / n]
        s.ring("Paint cream", [(p * 1.22, 6.05 + (z - 6.05) * 1.22) for p, z in c], c, -0.11, -0.05, out=-0.05)
        s.flat("Paint dark", c, -0.055)
        for j in range(5):
            z = 5.68 + j * 0.17; w = math.sqrt(max(0.01, 0.50 ** 2 - (z + 0.05 - 6.05) ** 2))
            s.box(IRON, -w, w, -0.10, -0.06, z, z + 0.09)
# the gabled middle over the way in
gy = YC + over + 0.10
zr = up(half) + CR
for e in (-1, 1):
    a, c = (CG + e * (CW + 0.35), up(half) - 0.17), (CG, zr)
    q = [(a[0], gy + 0.30, a[1]), (c[0], gy + 0.30, c[1]), (c[0], YC + LANT, c[1]), (a[0], YC + half - 0.35, a[1])]
    s.quad("Corrugated", *(q if e < 0 else [q[1], q[0], q[3], q[2]]), turn=1)
    s.quad("Corrugated", *[(x, y, z - 0.04) for x, y, z in ([q[1], q[0], q[3], q[2]] if e < 0 else q)], turn=1)
s.tube("Zinc", [(CG, gy + 0.32, zr + 0.02), (CG, YC + LANT, zr + 0.02)], 0.07, 7, caps=True)
with s.turn(CG, gy, 0, 180):
    z0 = up(half) - 0.16
    F._boards(s, "Clapboard", -CW, CW, z0 + 0.93, zr - 0.10, step=0.17, gable=(0, z0 + 0.93, zr - 0.10 - z0 - 0.93)) if False else None
    k = CR / CW
    s.prism("Clapboard", [(-CW, z0), (CW, z0), (0, zr - 0.06)], -0.02, 0.06, ends=2)
    for g in (-1, 1):
        s.prism("Paint cream", [(g * (CW + 0.36), z0 - 0.16), (g * (CW + 0.36), z0 + 0.09), (0, zr + 0.09), (0, zr - 0.20)], -0.36, -0.28, ends=2)
        s.prism("Paint cream", [(g * (CW + 0.30), z0 - 0.02), (g * 0.02, zr - 0.06), (g * 0.02, zr - 0.10), (g * (CW + 0.30), z0 - 0.06)], -0.29, 0.0, ends=2)
    s.box("Shop paint green", -CW + 0.05, CW - 0.05, -0.16, -0.02, z0 - 0.42, z0 + 0.50)              # the name board
    for q in ((-CW + 0.02, CW - 0.02, z0 + 0.50, z0 + 0.58), (-CW + 0.02, CW - 0.02, z0 - 0.50, z0 - 0.42)):
        s.block("Paint cream", q[0], q[1], -0.21, -0.02, q[2], q[3], 0.02)
    n = 20; c = [(0.42 * math.cos(q_), z0 + 1.22 + 0.42 * math.sin(q_)) for q_ in np.arange(n) * 2 * math.pi / n]
    s.ring("Paint cream", [(p * 1.2, z0 + 1.22 + (z - z0 - 1.22) * 1.2) for p, z in c], c, -0.09, -0.02, out=-0.02); s.flat("Paint dark", c, -0.03)
    for j in range(4):
        z = z0 + 0.92 + j * 0.17; w = math.sqrt(max(0.01, 0.40 ** 2 - (z + 0.05 - z0 - 1.22) ** 2)); s.box(IRON, -w, w, -0.08, -0.035, z, z + 0.08)
    # a cod for a weathervane
    fz = zr + 0.95
    s.tube("Ironwork", [(0, -0.05, zr), (0, -0.05, zr + 1.0)], 0.022, 6); s.tube("Ironwork", [(-0.32, -0.05, zr + 0.55), (0.32, -0.05, zr + 0.55)], 0.012, 4)
    fish = [(-0.62, 0.02), (-0.42, 0.13), (-0.18, 0.20), (0.02, 0.29), (0.10, 0.18), (0.36, 0.08), (0.62, 0.24), (0.55, 0.02), (0.64, -0.18), (0.36, -0.03), (0.06, -0.13), (-0.10, -0.24), (-0.18, -0.13), (-0.44, -0.10)]
    s.prism("Ironwork", [(x * 0.8, fz + 0.12 + z * 0.8) for x, z in fish], -0.065, -0.035, ends=2)
if "Shop paint green" not in MATS:
    shops.M("green")
with at(0, 0, G):
    s.flush("Hall")
shops.M("green")
with at(CG, gy, G, 180):
    k = shops.Bag(random.Random(3))
    shops.type_(k, "FISH MARKET", "cream", 0, -0.168, z0 - 0.26, 0.60, fit=2 * CW - 0.9)
    k.done("Market name")
    for x in (-3.2, 0, 3.2):
        with at(x, -0.10, 0):
            shops.gooseneck(0, z0 + 0.98, lit=x != 0)
for x, e in ((X0, -1), (X1, 1)):
    with at(x + e * 0.13, YC, G, 90 * e):
        k = shops.Bag(random.Random(3)); k.box(0, 0.0, 4.62, 4.6, 0.05, 0.62, "green"); shops.type_(k, "FISH MARKET", "cream", 0, -0.032, 4.74, 0.38, fit=4.2); k.done("Market end")
with at(X0 - 0.13, YC, G, -90):
    shops.gooseneck(0, 5.72, lit=True)

# ---------------------------------------------------------------- cold tubes, most of them off
s = Kit(3)
LIT = {1, 4, 5, 8, 10}
for i in range(12):
    x = cols[i] + 2.5
    for q in (-0.6, 0.6):
        s.tube("Ironwork", [(x + q, YC + 0.9, 4.02), (x + q, YC + 0.9, up(0.9) - 0.1)], 0.006, 4)
    s.prism("Paint cream", [(YC + 0.76, 3.93), (YC + 0.84, 4.02), (YC + 0.96, 4.02), (YC + 1.04, 3.93)], x - 0.78, x + 0.78, axis="x", ends=2)
    for q in (0.85, 0.95):
        on = i in LIT and not (i == 8 and q > 0.9)
        s.tube("Street cold tube" if on else "Lamp opal dead", [(x - 0.74, YC + q, 3.925), (x + 0.74, YC + q, 3.925)], 0.018, 6, caps=True)
    if i in LIT:
        light("area", (x, YC + 0.9, G + 3.88), (0.72, 0.90, 1.0), 1150 if i != 8 else 600, "night", 1.45, (x, YC + 0.9, 0), size_y=0.16, name="Cold tube")
sound("quay tube", (cols[8] + 2.5, YC + 0.9, 4.0), "loop_dying_lamp", 0.5)

# ---------------------------------------------------------------- what the market leaves standing
stack = lambda *a, **k: fish_stack(s, *a, **k)
for x, y, n, c, yaw in ((78.2, -37.6, 8, "navy", 0), (79.1, -37.62, 7, "navy", 1), (80.0, -37.58, 8, "navy", 0), (78.2, -37.08, 6, "navy", 0), (79.12, -37.06, 8, "navy", -1), (78.4, -31.6, 5, "orange", 4), (79.3, -31.5, 6, "orange", 0),
                        (84.0, -37.7, 7, "teal", 0), (84.9, -37.7, 7, "teal", 0), (85.8, -37.72, 5, "teal", 2), (84.05, -37.2, 4, "teal", 0), (88.6, -31.5, 6, "grey", 0), (89.5, -31.5, 7, "grey", -2), (90.4, -31.45, 3, "grey", 3), (89.4, -32.0, 5, "grey", 0),
                        (94.2, -37.6, 5, "red", 0), (95.1, -37.55, 6, "red", 1), (96.0, -37.6, 6, "yellow", 0), (99.0, -31.5, 4, "navy", 88), (116.2, -31.35, 5, "white", 0), (117.1, -31.4, 6, "white", 1), (129.0, -37.7, 7, "orange", 0), (129.9, -37.7, 8, "orange", 0), (129.05, -37.2, 5, "orange", 2)):
    stack(x, y, n, c, yaw=yaw, seed=int(x * 3))
for x in (112.2, 116.8, 121.4):                             # auction slabs: tiled piers, a steel top with a lip, a few boxes left on
    for y in (-36.6, -33.0):
        w, d = 3.6, 1.1
        with s.turn(x, y, 0):
            for q in (-1.35, 1.35):
                s.box("Shop tile", q - 0.22, q + 0.22, -d / 2 + 0.12, d / 2 - 0.12, 0, 0.68, "b")
            s.box("Shop steel", -w / 2, w / 2, -d / 2, d / 2, 0.68, 0.73)
            for e in (-1, 1):
                s.box("Shop steel", -w / 2, w / 2, *sorted((e * d / 2, e * (d / 2 - 0.02))), 0.73, 0.79)
            with s.near(45):
                s.tube("Street steel", [(-w / 2 + 0.3, 0, 0.68), (-w / 2 + 0.3, 0, 0.10), (-w / 2 + 0.3, 0.3, 0.05)], 0.04, 7)
for i, (x, y) in enumerate(((112.9, -33.0), (113.8, -33.05), (111.2, -36.6), (117.6, -36.55), (122.3, -33.0))):
    fish_box(s, x, y, 0.735, R.uniform(-5, 5), ("white", "white", "teal", "white", "navy")[i], ice=i in (0, 1, 3))
use_("tile", "steel")


def scale(k):
    """The platform scale: a cast bed, a pillar, a dial as big as a plate."""
    k.box("Ironwork", -0.38, 0.38, -0.50, 0.42, 0.0, 0.09, "b"); k.box("Shop steel", -0.34, 0.34, -0.46, 0.22, 0.09, 0.115)
    k.lathe("chip:oxblood", 0, 0.34, [(0.11, 0.09), (0.085, 0.16), (0.065, 0.30), (0.06, 1.05), (0.09, 1.12), (0.09, 1.16)], 10)
    k.tube("chip:oxblood", [(0, 0.25, 1.42), (0, 0.42, 1.42)], 0.27, 26, caps=True); k.ring3("Shop brass", (0, 0.248, 1.42), 0.258, 0.016, "y", 26, 4)
    c = [(0.24 * math.cos(q), 1.42 + 0.24 * math.sin(q)) for q in np.arange(26) * 2 * math.pi / 26]
    u0, v0, u1, v1 = art.uv("market", "scale")
    p = lambda x, z: (u0 + (u1 - u0) * (0.5 + x / 0.5), v0 + (v1 - v0) * (0.5 + (z - 1.42) / 0.5))
    k.add("Quay pictures", [(x, 0.246, z) for x, z in c], [(0, i, i + 1, -1) for i in range(1, 25)], uv=[[p(*c[0]), p(*c[i]), p(*c[i + 1]), p(*c[0])] for i in range(1, 25)])
    k.box("Ironwork", -0.03, 0.03, 0.31, 0.37, 1.15, 1.18)


use_("brass")
for x, y, yaw in ((109.2, -36.9, 25), (124.2, -34.9, -80), (87.0, -37.4, 0)):
    stamp("Market scale", scale, x, y, G, yaw)


def tub(k, c="grey", ice=True):
    """An insulated ice tub on runners."""
    k.box("chip:" + c, -0.60, 0.60, -0.50, 0.50, 0.12, 0.80, "t")
    for q in (-0.42, 0, 0.42):
        k.box("chip:" + c, q - 0.08, q + 0.08, -0.5, 0.5, 0, 0.12, "t")
    o = [(-0.60, -0.50), (0.60, -0.50), (0.60, 0.50), (-0.60, 0.50)]; i = [(-0.53, -0.43), (0.53, -0.43), (0.53, 0.43), (-0.53, 0.43)]
    v = [(x, y, 0.80) for x, y in o] + [(x, y, 0.80) for x, y in i] + [(x, y, 0.55) for x, y in i]
    k.add("chip:" + c, v, [(a, (a + 1) % 4, (a + 1) % 4 + 4, a + 4) for a in range(4)] + [(a + 4, (a + 1) % 4 + 4, (a + 1) % 4 + 8, a + 8) for a in range(4)])
    k.heap("chip:white" if ice else "Paint dark", 0, 0, 0.60, 0.60, 0.50, 0.28 if ice else 0.02, 5, 12, 4, 0.35)


for i, (x, y, yaw) in enumerate(((126.6, -31.5, 2), (128.0, -31.45, -3), (97.4, -36.0, 5), (138.2, -39.7, 88))):
    stamp("Ice tub " + ("a" if i % 2 else "b"), lambda k, c=("orange" if i % 2 else "grey"): tub(k, c), x, y, G, yaw)


def barrow(k):
    """A sack truck, leaned back on its own feet."""
    for q in (-0.2, 0.2):
        k.tube("chip:navy", [(q, 0, 0.12), (q, 0.22, 1.15), (q, 0.36, 1.26)], 0.018, 5); k.tube("Street rubber", [(q * 1.35 - 0.025, 0.10, 0.12), (q * 1.35 + 0.025, 0.10, 0.12)], 0.12, 10, caps=True)
    for z in (0.35, 0.65, 0.95):
        k.tube("chip:navy", [(-0.2, 0.05 + z * 0.17, z), (0.2, 0.05 + z * 0.17, z)], 0.012, 4)
    k.box("chip:navy", -0.23, 0.23, -0.24, 0.0, 0.02, 0.035)


for x, y, yaw in ((92.0, -31.4, 15), (81.4, -37.5, -20), (125.4, -37.5, 5)):
    stamp("Sack truck", barrow, x, y, G, yaw)
# the clerk's hut, its lamp left on
with s.turn(132.6, -34.9, 0, 180):
    house(s, -1.55, 1.55, 2.5, 0, 2.45, 3, lit=True, roof="chip:grey", side_wins=3)
light("area", (131.0, -34.9, G + 1.6), kelvin(2700), 90, "night", 0.9, (127, -34.9, 0), size_y=1.8, name="Hut lamp")
with s.turn(X0 + 25 - 0.0, YN, 0, 180):
    picture(s, "auction", 0.9, y=-0.19, z=1.45); s.box("Old timber", -0.47, 0.47, -0.185, -0.16, 1.42, 2.10)
with s.turn(X0 + 35, YN, 0, 180):
    s.box("Old timber", -0.36, 0.36, -0.185, -0.16, 1.27, 2.27); picture(s, "tides", 0.66, y=-0.19, z=1.31)
with s.near(45):                                            # hoses: on their hooks, and one left where it fell
    for x, y, e in ((cols[3], YN, -1), (cols[8], YS, 1), (cols[10], YN, -1)):
        for i in range(5):
            s.ring3("chip:yellow", (x, y + e * (0.15 + 0.025 * i), 1.25 - 0.012 * i), 0.24, 0.014, "y", 14, 4)
        s.tube("Ironwork", [(x, y + e * 0.10, 1.42), (x, y + e * 0.34, 1.44), (x, y + e * 0.34, 1.52)], 0.012, 4)
    p = [(cols[3] - 0.2, YN - 0.3, 0.95), (cols[3] - 0.3, YN - 0.5, 0.25)]; x, y, a = cols[3] - 0.3, YN - 0.7, -1.6
    for i in range(46):
        a += 0.42 * math.sin(i * 0.33) + 0.10; x += 0.17 * math.cos(a); y += 0.17 * math.sin(a); y = max(min(y, YN - 0.5), YS + 1.2); p.append((x, y, 0.028))
    s.tube("chip:yellow", p, 0.015, 5)
    for x, y in ((86.4, -36.3), (119.0, -31.9), (103.4, -37.8)):                                      # shovels and brooms against columns and piles
        s.tube("Old timber", [(x, y, 0.05), (x + 0.12, y - 0.35, 1.45)], 0.015, 5); s.box("Old timber", x - 0.17, x + 0.17, y - 0.03, y + 0.04, 0.0, 0.07)
with s.near(50):                                            # spilt ice, bits of straw
    for i in range(34):
        x, y = R.choice((R.uniform(125.5, 129), R.uniform(111, 115), R.uniform(96, 99))), R.uniform(-37.5, -31.8)
        s.box("chip:white", x, x + R.uniform(0.02, 0.05), y, y + R.uniform(0.02, 0.05), 0, R.uniform(0.012, 0.035), "b")

# ---------------------------------------------------------------- the open end: a hand crane, crates, nets
with s.turn(70.6, -39.4, 0, 28):                            # its jib over the water
    s.lathe("Granite", 0, 0, [(0.95, 0), (0.95, 0.30), (0.85, 0.38), (0.001, 0.38)], 8)
    s.lathe(IRON, 0, 0, [(0.40, 0.38), (0.36, 0.46), (0.26, 0.55), (0.20, 1.6), (0.17, 3.9), (0.22, 3.95), (0.22, 4.1), (0.10, 4.2), (0.001, 4.24)], 12)
    tip = (0, -4.4, 5.3)
    for q in (-0.14, 0.14):
        s.tube(IRON, [(q, -0.25, 1.0), (q * 0.6, -2.4, 3.2), tip], 0.06, 7); s.tube("Ironwork", [(q, 0, 4.0), (q * 0.5, tip[1], tip[2])], 0.022, 5)
    for t in (0.2, 0.4, 0.6, 0.8):
        y, z = (-0.25 + (-2.15) * t * 2, 1.0 + 2.2 * t * 2) if t < 0.5 else (-2.4 - 2.0 * (t - 0.5) * 2, 3.2 + 2.1 * (t - 0.5) * 2)
        s.tube(IRON, [(-0.13, y, z), (0.13, y, z)], 0.025, 5)
    s.tube("Ironwork", [(-0.05, tip[1], tip[2]), (0.05, tip[1], tip[2])], 0.19, 12, caps=True)
    s.tube("Ironwork", [(0, tip[1] - 0.18, tip[2]), (0, tip[1] - 0.18, 2.6)], 0.014, 4); s.tube("Ironwork", [(0, tip[1] + 0.1, tip[2] + 0.17), (0, -0.42, 1.62)], 0.014, 4)
    s.ico("Ironwork", 0, tip[1] - 0.18, 2.5, 0.13, 1.3); s.tube("Ironwork", [(0, tip[1] - 0.18, 2.35), (0, tip[1] - 0.10, 2.22), (0, tip[1] - 0.18, 2.10), (0, tip[1] - 0.28, 2.18)], 0.024, 5)
    s.tube("Ironwork", [(-0.36, -0.36, 1.35), (0.36, -0.36, 1.35)], 0.14, 12, caps=True)
    for q, r in ((-0.33, 0.46), (0.33, 0.30)):
        s.ring3(IRON, (q, -0.36, 1.35), r, 0.035, "x", 18, 4)
        for i in range(3):
            a = i * math.pi / 3; s.tube(IRON, [(q, -0.36 - r * math.cos(a), 1.35 - r * math.sin(a)), (q, -0.36 + r * math.cos(a), 1.35 + r * math.sin(a))], 0.022, 4)
    s.tube("Ironwork", [(-0.42, -0.36, 1.35), (-0.52, -0.36, 1.35), (-0.52, -0.70, 1.55), (-0.72, -0.70, 1.55)], 0.018, 5)
for x, y, n, c in ((68.0, -33.2, 7, "teal"), (68.05, -33.75, 6, "teal"), (68.0, -34.3, 7, "navy"), (68.9, -33.4, 4, "red")):
    stack(x, y, n, c, yaw=90 if x < 68.5 else 80, seed=int(-y * 9))
s.heap("Net", 73.4, -36.4, 0, 1.25, 0.95, 0.72, 11, 16, 6, 0.28); coil(s, 72.2, -37.9, 0, 0.42, 6)
for x, y, c in ((72.6, -36.9, "orange"), (74.3, -35.9, "orange"), (73.6, -37.1, "yellow"), (74.4, -36.8, "orange")):
    buoy(s, x, y, 0.0 if x != 74.3 else 0.25, 0.19, c)
with at(0, 0, G):
    s.flush("Market tackle")
for i, (x, y, yaw) in enumerate(((102.4, -37.3, 8), (134.2, -31.6, 92), (163.4, -34.4, 14))):
    with at(x, y, G, yaw):
        with near(120):
            S.pallets(5 - i, i)
for x, y, yaw, n in ((93.4, -33.2, 12, 5), (143.2, -29.3, 180, 7), (69.0, -30.4, 200, 6)):
    with at(x, y, G, yaw):
        with near(120):
            S.crates(n, int(x))

# ---------------------------------------------------------------- the ice house and the net loft
F.BOOK.setdefault("Paint ice", F.BOOK["Paint cream"])
with at(149.4, -30.4, G, 180):
    ice = F.building(9.4, 7.6, 2, "mill", seed=5, ground="garage", wall="Brick soot", lit=0.0, fire=0, hoist=True)
    print("ice house", {k: ice[k] for k in ("bays", "doors", "roof", "top")})
with at(145.2, -30.4, G, 180):
    shops.neon_sign("ICE", 0.85, 5.0, "blue", dead=())
with at(0, 0, G):
    s = Kit(5)
    with s.turn(142.6, -38.0, 0):                          # the chute the ice comes down, on a trestle at the quay's edge
        for q in (-0.36, 0.36):
            s.prism("Zinc", [(0.05, 4.9), (0.05, 5.35), (-4.25, 2.55), (-4.25, 2.1)], q - 0.02, q + 0.02, axis="x", ends=2)
            s.tube("Old timber", [(q, -3.45, 0), (q, -3.45, 2.6)], 0.07, 6); s.tube("Old timber", [(q, -3.45, 1.5), (q, -2.5, 3.2)], 0.035, 5)
        s.prism("Zinc", [(0.05, 4.90), (0.05, 4.94), (-4.25, 2.14), (-4.25, 2.1)], -0.36, 0.36, axis="x", ends=2)
        for y, z in ((-0.9, 4.30), (-1.9, 3.65), (-2.9, 3.0)):
            s.box("Zinc", -0.40, 0.40, y - 0.03, y + 0.03, z - 0.09, z - 0.03)
        s.tube("Old timber", [(-0.36, -3.45, 1.3), (0.36, -3.45, 1.3)], 0.04, 5); s.box("Paint dark", -0.45, 0.45, -0.03, 0.01, 4.85, 5.9)
    # the net store's yard: nets hung to dry, pots, a skiff bottom up
    def drying(x0, x1, y, h, seed):
        n = 14; r = random.Random(seed); v, uvs, f = [], [], []
        u0, v0, u1, v1 = art.uv("market", "net")
        for q in (x0, (x0 + x1) / 2, x1):
            s.tube("Old timber", [(q, y, 0), (q, y, h + 0.12)], 0.055, 7, caps=True)
        s.tube("Old timber", [(x0 - 0.25, y, h), (x1 + 0.25, y, h)], 0.045, 6, caps=True)
        for i in range(n + 1):
            t = i / n; x = x0 + 0.1 + (x1 - x0 - 0.2) * t
            for j in range(5):
                k_ = j / 4; low = h * 0.30 + 0.25 * math.sin(t * 7 + seed)
                v.append((x + 0.05 * math.sin(k_ * 3 + i), y - 0.055 - 0.16 * k_ * math.sin(i * 1.3 + seed) * (0.4 + k_), h - (h - low) * k_ + 0.02 * (j == 0)))
                uvs.append((u0 + (u1 - u0) * t, v1 - (v1 - v0) * k_))
        for i in range(n):
            for j in range(4):
                a = i * 5 + j; f.append((a + 1, a + 6, a + 5, a))
        s.add("Quay pictures", v, f, uv=[[uvs[q] for q in g] for g in f])
    drying(162.2, 166.6, -31.2, 2.7, 1); drying(162.2, 166.6, -32.7, 2.5, 4)
    for i in range(15):
        pot(s, 162.6 + (i % 5) * 0.62 + R.uniform(-0.05, 0.05), -39.5 + (i // 5 % 2) * 0.86 - (0.43 if i >= 10 else 0) + 0.43, 0.385 * (i >= 10), 90 + R.uniform(-5, 5))
    for i in range(6):
        buoy(s, 166.2 + R.uniform(-0.5, 0.5), -39.8 + i * 0.36, 0, 0.17, R.choice(("orange", "pink", "yellow", "white")))
    s.heap("Net", 164.9, -36.6, 0, 1.3, 0.9, 0.6, 21, 15, 5, 0.3)
    s.flush("Net yard")
had = {o.name for o in bpy.data.objects}
with at(161.2, -29.6, G, 180):
    loft = F.building(8.4, 8.2, 3, "harbour", seed=9, wall="Tarred boards", lit=0.34, ground="doors")
    for o in bpy.data.objects:                              # boards all the way round, not only to the street
        if o.name not in had and o.type == "MESH":
            for i, m in enumerate(o.data.materials):
                if m.name.startswith("Brick"):
                    o.data.materials[i] = F.M("Tarred boards")
    print("loft", {k: loft[k] for k in ("bays", "doors", "roof", "top")})
with at(158.6, -29.6, G, 180):
    shops.blade_sign("NETS/MENDED", z=3.0, paint="oxblood", style="cream", lit=False)
with at(161.22, -33.6, G, 90):
    shops.gooseneck(0, 4.3)                                 # one lamp for the net yard, one for the ice men
light("spot", (161.7, -33.6, G + 4.15), kelvin(2700), 1500, "night", 0.06, (163.6, -34.4, 0), 150, 0.8, name="Yard lamp")
with at(145.6, -38.02, G, 0):
    shops.gooseneck(0, 4.1)
light("spot", (145.6, -38.5, G + 3.95), kelvin(2700), 1400, "night", 0.06, (146.0, -40.2, 0), 150, 0.8, name="Yard lamp")
s = Kit(6)
with at(0, 0, G):
    dy = -38.9                                              # a skiff bottom up on two trestles
    for x in (153.4, 155.4):
        s.box("Old timber", x - 0.05, x + 0.05, dy - 0.6, dy + 0.6, 0.55, 0.65); s.tube("Old timber", [(x, dy - 0.5, 0), (x, dy - 0.42, 0.56)], 0.04, 5); s.tube("Old timber", [(x, dy + 0.5, 0), (x, dy + 0.42, 0.56)], 0.04, 5)
    s.flush("Trestles")
had = {o.name for o in bpy.data.objects}
k = Kit(7); dinghy(k, 3.6, 1.4, "chip:navy")
for o in k.flush("Skiff"):
    o.matrix_world = Matrix.Translation((154.4, dy, G + 1.26)) @ Matrix.Rotation(math.pi, 4, "X")
k = Kit(8); dinghy(k, 3.4, 1.35, "chip:oxblood")
for o in k.flush("Tender"):
    o.matrix_world = Matrix.Translation((146.4, -43.6, -1.86)) @ Matrix.Rotation(math.radians(173), 4, "Z") @ Matrix.Rotation(math.radians(2.5), 4, "X")

# ---------------------------------------------------------------- the boats
place_boat(88.0, -45.15, 180, Hull(16.4, 5.0, 1.75, 3.15), "GOOD INTENT", "HB 214", skin="Hull steel", kind="side", watts=2600, seed=2)
place_boat(108.4, -44.85, 0, Hull(13.4, 4.5, 1.60, 2.75, stern=0.90, rake=1.3), "WREN", "HB 77", skin="Hull green", kind="stern", lit_house=True, seed=3)
place_boat(125.4, -44.55, 180, Hull(10.6, 3.8, 1.25, 2.20, stern=0.80, rake=0.9, bulwark=0.62), "TERN", "HB 341", skin="Paint colour", boot="Paint dark", kind="small", seed=4)
s = Kit(9)
B = lambda i: (bolls[i][0], bolls[i][1] - 0.1, G + 0.26)
for a, i, sag in (((81.0, -43.6, 0.85), 1, 0.25), ((95.2, -43.3, 0.15), 2, 0.2), ((95.9, -43.7, 0.12), 3, 0.35), ((102.3, -43.0, 0.05), 3, 0.2), ((113.6, -43.6, 0.65), 4, 0.3), ((114.4, -44.3, 0.8), 5, 0.4), ((120.9, -44.1, 0.25), 5, 0.35), ((130.2, -43.2, -0.3), 6, 0.2), ((144.7, -43.5, -1.3), 7, 0.3)):
    with s.near(120):
        s.rope(a, B(i), sag, 0.024, 10)
s.flush("Mooring ropes")
sound("quay water", (100, -42.5, -1.2), "loop_harbour", 0.9); sound("quay halyard", (84.5, -45, 5.5), "loop_halyard", 0.7); sound("ice house plant", (144.5, -33, 2.5), "loop_fridge", 0.8)

# ---------------------------------------------------------------- the pavement along Harbour Street
with at(126.2, -26.75, G, 180 + 1.0):
    S.bus_shelter(("poster.tonic", "poster.ferry"))
with at(131.2, -24.05, G, 180):
    S.bus_stop()
for x, c in ((74.5, "green"), (109.8, "green"), (134.4, "black"), (160.6, "green")):
    with at(x, -24.35 if x < 150 else -22.35, G, 180):
        with near(120):
            S.bin_cast(c)
with at(97.2, -24.15, G, 180):
    with near(120):
        S.hydrant("yellow")
with at(121.0, -28.6, G, 180):
    S.newspaper_boxes(3, 5)
for x, c, q in ((81.4, "green", 1), (85.6, "red", 2), (91.2, "blue", 3)):
    if c in S.PAINTS:
        with at(x, -28.62, G, 180 + R.uniform(-3, 3)):
            with near(120):
                S.stall(c, q)
for x in (99.9, 102.6, 109.4, 112.1):                       # stone posts keep the lorries out of the hall
    with at(x, -28.25, G, R.uniform(0, 90)):
        S.bollard("stone")
with at(114.6, -28.8, G, 180):
    S.cabinet(1.25, "green")
for x, y, yaw in ((118.4, -24.6, 0), (137.2, -26.6, 180), (152.6, -25.7, 184)):
    if yaw:
        with at(x, y, G, yaw):
            with near(120):
                S.bench(1.8)
with at(140.2, -28.3, G, 180):
    k = Kit(12); k.box("Street steel", -0.03, 0.03, 0.02, 0.08, 0, 2.25); k.box("Street steel", -0.52, 0.52, 0.0, 0.02, 1.45, 2.1); picture(k, "quay", 1.0, y=-0.004, z=1.48); k.flush("Quay notice")
with at(104.4, -40.9, G, 0):
    k = Kit(13); lifebuoy(k); k.flush("Lifebuoy")
with at(148.6, -30.35, G, 180):
    k = Kit(14); picture(k, "ice", 1.1, y=-0.05, z=1.5); k.box("Street steel", -0.55, 0.55, -0.045, -0.005, 1.5, 2.2); k.flush("Ice notice")
S.puddle_leaves([(R.uniform(64, 170), R.uniform(-27.4, -24.2)) for _ in range(0)], 3)
for kind, x, y in (("crate", 82.8, -36.0), ("crate", 100.2, -35.6), ("barrel", 74.6, -31.2), ("barrel", 75.2, -30.9), ("crate", 115.2, -29.0), ("cone", 98.6, -28.4), ("cone", 104.6, -28.4), ("bin", 138.0, -29.0), ("barrel", 151.0, -39.8), ("crate", 140.4, -36.2)):
    loose(kind, x, y, G, R.uniform(0, 360))
spot("fish quay", (73.0, -30.0, G), (100, -36, 2.5))

shot("road", (62, -17.5, 1.3), (104, -31, 3.4), 24)
shot("front", (106, -15.5, 1.5), (106, -34, 3.6), 24)
shot("pave", (79, -25.2, 1.76), (106, -31.5, 3.0), 24)
shot("in", (77.5, -34.2, 1.76), (112, -35.2, 1.9), 22)
shot("mid", (107.5, -36.0, 1.76), (126, -34.0, 1.8), 24)
shot("quay", (71.5, -40.6, 1.76), (96, -43.2, 1.6), 24)
shot("boats", (99.0, -40.4, 1.76), (87.0, -45.4, 1.7), 24)
shot("boats2", (99.0, -40.6, 1.76), (114.0, -45.0, 1.2), 24)
shot("east", (170, -21.5, 1.76), (146, -33, 4), 24)
shot("yard", (167.0, -40.6, 1.76), (150, -38.2, 1.9), 24)
shot("nets", (167.2, -28.2, 1.76), (162.6, -36, 1.3), 24)
shot("yard2", (139.2, -41.2, 1.76), (166, -36.5, 2.2), 24)
shot("over", (66, 20, 42), (116, -36, 0), 28)
shot("top", (117, -34, 95), (117, -33.9, 0), 32)
shot("sea", (112, -78, 5), (108, -36, 2.5), 24)
sea_for_looking(-60, -260, 420, 200)
exec(os.environ.get("EXTRA", ""))
remap(also={"Slate": "Street steel"})
finish()
count()
