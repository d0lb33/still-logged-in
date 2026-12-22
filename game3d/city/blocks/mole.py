"""The promenade on the coast road, and the Mole: a stone breakwater out to the lighthouse.
The sea wall follows the shore just outside the plan's land; the Mole leaves it near (257, 17) and ends in a round head at (327, 5).
The lighthouse stands at (327.5, 3.5); its lamp is at z 18.3 above the sea datum. The water is at z -1.7."""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import *  # noqa
import facade as F, shops, street as S
from _mole_kit import *  # noqa
from _mole_kit import Kit, Line
import _mole_art as art

b = block("mole")
R = random.Random(77)
setts, slabs = bpy.data.materials["Street setts"], bpy.data.materials["Paving"]
F.BOOK["Street setts"] = lambda n: setts
F.BOOK["Paving"] = lambda n: slabs
mat("Mole pictures", image=ROOT / "art/city_mole.png", rough=0.35, coat=0.35, dirt=0.25, stain=0.2, stain_scale=1.5)
sea_materials()
glow("Lighthouse lamp", (1.0, 0.86, 0.62), 70, "night")
yard(setts)


def picture(s, name, w, x=0.0, y=0.0, z=0.0):
    """One of the block's own pictures, upright, facing -Y, its foot at z."""
    u0, v0, u1, v1 = art.uv("mole", name); h = w * (v1 - v0) / (u1 - u0)
    s.add("Mole pictures", [(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], ((0, 1, 2, 3),), uv=[[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]])
    return h


# ---------------------------------------------------------------- the lines everything follows
LAND_ = [(172.0, -25.7), (190, -24), (226, -10), (258, 18), (278, 56), (285, 100), (283.9, 112)]


def swell(p, n=7):
    """A smooth curve through the shore's corners: the sea wall never has one."""
    p = [np.array(q, float) for q in p]; q = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
    for a, b_, c, d in zip(q, q[1:], q[2:], q[3:]):
        for t in np.arange(n) / n:
            out.append(0.5 * (2 * b_ + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (3 * b_ - a - 3 * c + d) * t ** 3))
    return [tuple(v) for v in out + [p[-1]]]


SHORE = Line(swell(LAND_))
HALF, HEAD, HR = 2.9, (327.0, 5.0), 12.0
MID = Line(fillet([(253.0, 17.8), (290.0, 6.6), (HEAD[0] - math.sqrt(HR ** 2 - HALF ** 2), 5.0)], 14, 7))


def meets(line_out):
    """Where an edge of the mole leaves the shore: distance along the middle line and along the shore."""
    best = None
    for t in np.arange(0, 14, 0.05):
        x, y, _ = MID.at(t, line_out); q = SHORE.near(x, y); a, b_, _ = SHORE.at(q); d = math.hypot(a - x, b_ - y)
        if best is None or d < best[0]:
            best = (d, t, q)
    return best[1:]


(ms, ts), (mn, tn) = meets(HALF), meets(-HALF)
south, north = MID.cut(ms, MID.length, 40, HALF), MID.cut(mn, MID.length, 40, -HALF)
a0 = math.asin(HALF / HR)
arc = [(HEAD[0] + HR * math.cos(q), HEAD[1] + HR * math.sin(q)) for q in np.linspace(math.pi + a0, 3 * math.pi - a0, 34)]
one, two = SHORE.cut(0, ts, 60), SHORE.cut(tn, SHORE.length, 60)
print("mole leaves the shore at", [round(v, 2) for v in SHORE.at(ts)], [round(v, 2) for v in SHORE.at(tn)], "shore", round(SHORE.length, 1), "mole", round(MID.length, 1), "gap", round(tn - ts, 2))
W1, W2, SOUTH, NORTH, ARC = Line(one), Line(two), Line(south), Line(north[::-1]), Line(arc)
path = one[:-1] + south[:-1] + arc + north[::-1][1:] + two[1:]

s = Kit(1)
sea_wall(s, path, foot=-3.3, batter=0.42, cope=0)


def chord(l, k=0):
    """Floor between the shore's old straight edge and the swelling wall, in the setts of the yard, and somewhere to stand on it."""
    for a, c in zip(LAND_, LAND_[1:]):
        t0, t1 = max(SHORE.near(*a), 0), SHORE.near(*c); p = SHORE.cut(t0, t1, 6)
        a_, d = np.array(a, float), np.array(c, float) - np.array(a, float); L2 = d @ d
        q = [tuple(a_ + d * float(np.clip((np.array(v) - a_) @ d / L2, 0, 1))) for v in p]
        for i in range(len(p) - 1):
            s.add("Street setts", [(*q[i], G), (*p[i], G), (*p[i + 1], G), (*q[i + 1], G)], ((0, 1, 2, 3),))
        n = np.array((d[1], -d[0])) / math.sqrt(L2)
        deck([tuple(np.array(v) - n * 1.2) for v in q] + p[::-1])


chord(SHORE)
sp, np_ = MID.cut(max(ms, mn), MID.length, 5, HALF - 0.02), MID.cut(max(ms, mn), MID.length, 5, -HALF + 0.02)
for i in range(len(sp) - 1):                               # the mole's slabs, and the round head's
    s.add("Paving", [(*sp[i], G), (*sp[i + 1], G), (*np_[i + 1], G), (*np_[i], G)], ((0, 1, 2, 3),))
x0, y0, _ = MID.at(min(ms, mn), HALF if ms < mn else -HALF)
s.add("Paving", [(*sp[0], G), (*np_[0], G), (x0, y0, G)], ((0, 1, 2, -1),) if ms > mn else ((0, 1, 2, -1),))
for a, c in zip(arc, arc[1:] + arc[:1]):
    s.add("Paving", [(*a, G), (*c, G), (*HEAD, G)], ((0, 1, 2, -1),))
deck([MID.at(0, HALF)[:2]] + MID.cut(0.1, MID.length, 5, HALF) + MID.cut(0, MID.length, 5, -HALF)[::-1])
deck(arc)
# the ground just behind the gap, between shore and pavement, belongs to the yard already


def parapet(l, t0, t1, h=0.98, thick=0.44, stone=1.3):
    s.sweep("Sea wall", l.cut(t0, t1, 60), [(0.0, G - 0.02), (0.0, G + h - 0.16), (-thick, G + h - 0.16), (-thick, G - 0.02)])
    coping(s, l, G + h, thick + 0.05, 0.17, stone, 0.05, t0=t0, t1=t1)


def pier(l, t, h=1.32, w=0.72, thick=0.44, y=None):
    """A pier in the wall for a lamp or a gate."""
    x, y_, yaw = l.at(t, -thick / 2)
    with s.turn(x, y_, 0, yaw):
        a = w / 2; s.box("Sea wall", -a, a, -a + 0.02, a - 0.02, G - 0.1, G + h - 0.16, "tb"); s.block("Granite", -a - 0.05, a + 0.05, -a - 0.03, a + 0.03, G + h - 0.16, G + h - 0.02, 0.03); s.box("Granite", -a + 0.06, a - 0.06, -a + 0.08, a - 0.08, G + h - 0.02, G + h + 0.03, "b")
    return x, y_, yaw


# ---------------------------------------------------------------- the promenade
STEPS1, STEPS2 = 30.0, 100.0                                # two ways down to the water, with their gates
wide = 1.35
STEP_A = [(W1, STEPS1), (W2, 60.0)]
for l, t in STEP_A:
    parapet(l, 0.0, t - wide / 2); parapet(l, t + wide / 2, l.length - (0.30 if l is W1 else 0))


pier(W2, 0.12, 1.22, 0.84)                                  # the wall ends in a pier; on the south side one big corner pier takes both walls
pier(SOUTH, 0.10, 1.50, 1.04, 0.52)


def water_steps(k, n=11, w=1.35, rise=0.185, run=0.30):
    """A landing outside the wall and a flight along its face, down to the weed. The wall is at y 0; the flight runs toward +x."""
    k.box("Sea wall", -w / 2 - 0.1, w / 2 + 0.05, -w - 0.12, 0.05, -3.3, G - 0.12, "bk"); k.box("Granite", -w / 2 - 0.13, w / 2 + 0.06, -w - 0.15, 0.03, G - 0.12, G + 0.004, "bk")
    for i in range(n):
        z = G - (i + 1) * rise; x = w / 2 + 0.05 + i * run; m = "Granite" if z > -0.95 else "Sea weed"
        k.box(m, x, x + run + 0.02, -w - 0.13, 0.05, z - rise, z, "bk"); k.box("Sea wall" if z > -0.95 else "Sea weed", x, x + run, -w - 0.10, 0.05, -3.3, z - rise, "tbk")
    with k.near(70):
        p = [(-w / 2, -w - 0.02, G + 0.95), (w / 2 + 0.05, -w - 0.02, G + 0.95), (w / 2 + 0.05 + n * run, -w - 0.02, G + 0.95 - n * rise)]
        k.tube("Street steel", p, 0.024, 6)
        for i in range(8):
            f = i / 7; x = -w / 2 + f * (w + 0.05 + n * run); z = G + 0.95 - max(0, x - w / 2 - 0.05) / run * rise; k.tube("Street steel", [(x, -w - 0.02, z), (x, -w - 0.02, z - 0.98)], 0.017, 5)
        k.tube("Street steel", [(-w / 2, -w - 0.02, G + 0.95), (-w / 2, 0.0, G + 0.95)], 0.024, 6)


for l, t in STEP_A:
    x, y, yaw = l.at(t)
    with s.turn(x, y, 0, yaw):
        water_steps(s)
        for q in (-1, 1):                                  # gate posts and an iron gate, shut
            s.box("Granite", q * (wide / 2 + 0.16) - 0.19, q * (wide / 2 + 0.16) + 0.19, -0.06, 0.48, G - 0.02, G + 1.24)
            s.prism("Granite", [(q * (wide / 2 + 0.16) - 0.22, G + 1.24), (q * (wide / 2 + 0.16) + 0.22, G + 1.24), (q * (wide / 2 + 0.16), G + 1.42)], -0.09, 0.51)
        with s.near(75):
            for q in np.linspace(-wide / 2 + 0.05, wide / 2 - 0.05, 9):
                s.tube("Ironwork", [(q, 0.2, G + 0.08), (q, 0.2, G + 1.08 + 0.10 * math.cos(q * 2.4))], 0.010, 4)
            for z in (0.16, 0.62, 1.0):
                s.box("Ironwork", -wide / 2, wide / 2, 0.185, 0.215, G + z, G + z + 0.04)
        with s.turn(0.0, 0.225, 0, 180):
            s.box("Ironwork", -0.46, 0.46, -0.012, 0.0, G + 0.42, G + 0.79); picture(s, "steps" if l is W1 else "swim", 0.90 if l is W1 else 0.5, y=-0.016, z=G + 0.45)

LAMPS = []
for l, k0 in ((W1, 6.0), (W2, 8.5)):
    n = round((l.length - k0 - 5) / 14.2); t = k0
    row = []
    for i in range(n + 1):
        t = k0 + (l.length - k0 - 5.5) * i / n
        if any(l is a and abs(t - q) < 1.6 for a, q in STEP_A):
            t += 2.4
        row.append((l, t))
    LAMPS.append(row)
GLOBES = {}
for g, row in enumerate(LAMPS):
    last = None
    for i, (l, t) in enumerate(row):
        x, y, yaw = pier(l, t); dead = (g, i) == (1, 3)
        stamp("Globe lamp dead" if dead else "Globe lamp", lambda k, d=dead: globe_lamp(k, 2.75, 2, not d), x, y, G + 1.35, yaw)
        if not dead:
            a = math.radians(yaw); light("point", (x - 0.36 * math.sin(a), y + 0.36 * math.cos(a), G + 1.35 + 2.42), kelvin(2700), 1250, "night", 0.16, name="Promenade lamp")
        top = (x, y, G + 1.35 + 2.60)
        if last is not None and i % 5 != 4:
            festoon(s, last, top, 11, 0.62)
        last = top
s.flush("Sea front")


def shelter(k, L=4.6, D=2.1):
    """A seaside shelter: iron posts, a glazed screen down the middle, a bench on either side, a hipped roof with a frill."""
    a, d = L / 2, D / 2
    k.box("Granite", -a - 0.25, a + 0.25, -d - 0.25, d + 0.25, -0.02, 0.05, "b")
    for x in (-a, 0, a):
        for y in (-d, d):
            k.lathe("Hull green", x, y, [(0.085, 0.05), (0.085, 0.16), (0.05, 0.24), (0.042, 2.18), (0.065, 2.24), (0.05, 2.30), (0.09, 2.40), (0.04, 2.42), (0.04, 2.52)], 8)
            with k.near(50):
                for q in ((1, 0), (-1, 0), (0, -1 if y > 0 else 1)):
                    if abs(x + q[0] * 0.3) < a:
                        k.tube("Hull green", [(x + q[0] * 0.05, y + q[1] * 0.05, 2.02), (x + q[0] * 0.13, y + q[1] * 0.13, 2.32), (x + q[0] * 0.42, y + q[1] * 0.42, 2.48)], 0.016, 4)
                        k.ring3("Hull green", (x + q[0] * 0.16, y + q[1] * 0.16, 2.41), 0.055, 0.010, "x" if q[1] else "y", 8, 4)
    for y in (-d, d):
        k.box("Paint cream", -a - 0.04, a + 0.04, y - 0.05, y + 0.05, 2.48, 2.62)
    for x in (-a, a):
        k.box("Paint cream", x - 0.05, x + 0.05, -d, d, 2.48, 2.62, "fk")
    e, zr, rr = 0.34, 3.42, a - d * 0.9                     # the roof
    q = [(-a - e, -d - e, 2.60), (a + e, -d - e, 2.60), (a + e, d + e, 2.60), (-a - e, d + e, 2.60)]; r0, r1 = (-rr, 0, zr), (rr, 0, zr)
    F._slope(k, "Slate", q[0], q[1], r1, r0); F._slope(k, "Slate", q[2], q[3], r0, r1)
    for tri in ((q[1], q[2], r1), (q[3], q[0], r0)):
        F._slope(k, "Slate", tri[0], tri[1], tri[2], tri[2])
    k.quad("Paint cream", q[3], q[2], q[1], q[0])
    k.tube("Street steel", [(-rr - 0.05, 0, zr + 0.02), (rr + 0.05, 0, zr + 0.02)], 0.05, 6, caps=True)
    for c, r in ((q[0], r0), (q[1], r1), (q[2], r1), (q[3], r0)):
        k.tube("Street steel", [(c[0], c[1], c[2] + 0.02), (r[0], r[1], r[2] + 0.02)], 0.035, 5)
    for x in (-rr, rr):
        k.lathe("Ironwork", x, 0, [(0.05, zr), (0.03, zr + 0.12), (0.07, zr + 0.22), (0.02, zr + 0.32), (0.001, zr + 0.55)], 7)
    with k.near(80):                                       # the frill
        for y, x0_, x1_, ax in ((-d - e, -a - e, a + e, 0), (d + e, -a - e, a + e, 0), (-a - e, -d - e, d + e, 1), (a + e, -d - e, d + e, 1)):
            n = int((x1_ - x0_) / 0.15); w = (x1_ - x0_) / n; v, f = [], []
            for i in range(n):
                c = x0_ + i * w; i0 = len(v)
                p = [(c, 2.60), (c, 2.50), (c + w / 2, 2.42), (c + w, 2.50), (c + w, 2.60)]
                v += [(u, y, z) if ax == 0 else (y, u, z) for u, z in p]; f += [(i0, i0 + 1, i0 + 2, i0 + 3), (i0, i0 + 3, i0 + 4, -1), (i0 + 3, i0 + 2, i0 + 1, i0), (i0 + 4, i0 + 3, i0, -1)]
            k.add("Paint cream", v, f)
    k.box("Paint cream", -a, a, -0.045, 0.045, 0.05, 0.96); k.box("Paint cream", -a, a, -0.05, 0.05, 2.36, 2.50)       # the screen
    for x in np.linspace(-a, a, 6):
        k.box("Paint cream", x - 0.035, x + 0.035, -0.045, 0.045, 0.96, 2.36, "tb")
    k.box("Paint cream", -a, a, -0.03, 0.03, 1.80, 1.85)
    k.quad("Window glass", (-a, 0, 0.96), (a, 0, 0.96), (a, 0, 2.36), (-a, 0, 2.36))
    for e_ in (-1, 1):                                     # benches
        for j in range(4):
            y = e_ * (0.14 + j * 0.115); k.box("Old timber", -a + 0.12, a - 0.12, y - 0.048, y + 0.048, 0.44, 0.475)
        for j in range(2):
            k.box("Old timber", -a + 0.12, a - 0.12, e_ * 0.075 - 0.015, e_ * 0.075 + 0.015, 0.60 + j * 0.16, 0.71 + j * 0.16)
        for x in (-a + 0.3, -a * 0.33, a * 0.33, a - 0.3):
            k.prism("Ironwork", [(e_ * 0.06, 0.05), (e_ * 0.12, 0.05), (e_ * 0.16, 0.38), (e_ * 0.44, 0.38), (e_ * 0.50, 0.05), (e_ * 0.55, 0.05), (e_ * 0.55, 0.44), (e_ * 0.06, 0.44)], x - 0.02, x + 0.02, axis="x", ends=2)
    k.lathe("Promenade globe", -a / 2, -0.55, [(0.03, 2.30), (0.09, 2.36), (0.10, 2.43), (0.06, 2.49)], 8); k.lathe("Lamp opal dead", a / 2, 0.55, [(0.03, 2.30), (0.09, 2.36), (0.10, 2.43), (0.06, 2.49)], 8)


SHELTERS = []
for px, py in ((243.5, 5.2), (270.5, 38.5), (284.0, 79.0)):
    t = SHORE.near(px, py); x, y, yaw = SHORE.at(t, -3.15); SHELTERS.append(t)
    stamp("Sea shelter", shelter, x, y, G, yaw)
    a = math.radians(yaw); q = (-1.15, -0.55); light("point", (x + q[0] * math.cos(a) - q[1] * math.sin(a), y + q[0] * math.sin(a) + q[1] * math.cos(a), G + 2.2), kelvin(2600), 240, "night", 0.1, name="Shelter lamp")


def tea_hut(k):
    """Shut for the winter. Its board has not been."""
    w, d, h = 1.7, 1.05, 2.25
    k.box("Granite", -w - 0.08, w + 0.08, -d - 0.08, d + 0.08, -0.02, 0.10, "b")
    F._boards(k, "Paint cream", -w, w, 0.10, h) if False else None
    k.box("Hull green", -w, w, -d, d, 0.10, h, "tb")
    for i in range(18):                                    # matchboarding
        x = -w + (i + 0.5) * 2 * w / 18
        for y in (-d - 0.004, d + 0.004):
            with k.near(45):
                k.box("Paint dark", x - 0.005, x + 0.005, y - 0.002, y + 0.002, 0.14, h)
    with k.near(45):
        for i in range(1, 11):
            y = -d + i * 2 * d / 11
            for x in (-w - 0.004, w + 0.004):
                k.box("Paint dark", x - 0.002, x + 0.002, y - 0.005, y + 0.005, 0.14, h)
    for e in (-1, 1):                                      # a boarded window in one end, last summer's chart in the other
        with k.turn(e * w, 0, 0, 90 * e):
            if e > 0:
                k.box("Paint cream", -0.46, 0.46, -0.05, 0.0, 1.02, 1.90)
                for i in range(4):
                    k.box("Old timber", -0.40 - 0.03 * (i % 2), 0.42 + 0.02 * (i % 3), -0.075, -0.05, 1.07 + i * 0.20, 1.24 + i * 0.20)
            else:
                k.box("Old timber", -0.80, 0.80, -0.045, 0.0, 1.10, 1.66); picture(k, "chart", 1.5, y=-0.049, z=1.14)
    for x in (-w, w):
        for y in (-d, d):
            k.box("Paint cream", x - 0.06, x + 0.06, y - 0.06, y + 0.06, 0.08, h)
    k.block("Paint cream", -1.32, 1.32, -d - 0.05, -d, 0.98, 2.06, 0.02); k.box("Old timber", -1.40, 1.40, -d - 0.30, -d, 0.92, 0.97)
    for i in range(11):
        z = 1.05 + i * 0.088; k.box("Street steel", -1.22, 1.22, -d - 0.075, -d - 0.045, z, z + 0.078)
    k.box("Ironwork", -0.08, 0.08, -d - 0.10, -d - 0.07, 1.03, 1.09)
    for e in (-1, 1):
        q = [(-w - 0.25, e * (d + 0.32), h - 0.06), (w + 0.25, e * (d + 0.32), h - 0.06), (w + 0.25, 0, h + 0.72), (-w - 0.25, 0, h + 0.72)]
        q = q if e < 0 else [q[1], q[0], q[3], q[2]]; F._slope(k, "Slate", *q); k.quad("Paint cream", *[(x, y, z - 0.03) for x, y, z in (q[1], q[0], q[3], q[2])])
    for x in (-w, w):
        k.prism("Paint cream", [(-d, h), (d, h), (0, h + 0.60)], x - 0.03, x + 0.03, axis="x", ends=2)
        k.prism("Paint cream", [(-d - 0.34, h - 0.10), (-d - 0.34, h + 0.0), (0, h + 0.77), (d + 0.34, h), (d + 0.34, h - 0.10), (0, h + 0.65)], x * 1.15 - 0.02, x * 1.15 + 0.02, axis="x", ends=2)
    k.box("Old timber", -1.68, 1.68, -d - 0.40, -d - 0.36, h - 0.02, h + 0.66)
    picture(k, "teas", 3.3, y=-d - 0.405, z=h)


x, y, yaw = SHORE.at(SHORE.near(281.8, 62.0), -3.0)
stamp("Tea hut", tea_hut, x, y, G, yaw + 180); HUT = SHORE.near(281.8, 62.0)


def telescope(k):
    k.lathe("Ironwork", 0, 0, [(0.22, 0), (0.22, 0.04), (0.10, 0.10), (0.06, 0.2), (0.055, 1.12), (0.09, 1.16), (0.09, 1.22), (0.03, 1.25)], 12)
    k.box("chip:navy", -0.10, 0.10, -0.13, 0.17, 1.24, 1.50); k.prism("chip:navy", [(-0.13, 1.50), (0.17, 1.50), (0.12, 1.58), (-0.08, 1.58)], -0.10, 0.10, axis="x", ends=2)
    k.tube("chip:navy", [(0, 0.24, 1.40), (0, -0.42, 1.43)], 0.068, 10, caps=True); k.tube("Ironwork", [(0, -0.42, 1.43), (0, -0.48, 1.433)], 0.082, 10, caps=True); k.tube("Ironwork", [(0, 0.24, 1.40), (0, 0.31, 1.397)], 0.045, 8, caps=True)
    k.box("Street steel", 0.10, 0.125, -0.04, 0.08, 1.30, 1.44); k.box("Granite", -0.28, 0.28, 0.12, 0.55, -0.01, 0.17, "b")
    with k.turn(0, 0.09, 0, 180):
        picture(k, "scope", 0.27, y=0.0, z=0.88); k.box("Ironwork", -0.14, 0.14, 0.003, 0.02, 0.875, 1.065)


def clear(t, m=3.6):
    return all(abs(t - q) > m for q in SHELTERS) and abs(t - HUT) > m and all(abs(t - (q if l is W1 else tn + q)) > 1.9 for l, q in STEP_A) and not (ts - 0.8 < t < tn + 0.8)


for i, t in enumerate(np.arange(11, SHORE.length - 5, 7.4)):
    if clear(t, 3.8):
        x, y, yaw = SHORE.at(t, -2.35 if t > 25 else -1.6)
        if t > 14:
            with at(x, y, G, yaw + R.uniform(-1.5, 1.5)):
                with near(120):
                    S.bench(1.8, seed=i % 3)
for t in (52.0, SHORE.near(286.0, 92.0), tn + 12.0):
    x, y, yaw = SHORE.at(t, -1.05); stamp("Telescope", telescope, x, y, G, yaw)
for i, t in enumerate((24.0, 66.0, tn + 4.5, SHORE.near(282.5, 70.0), SHORE.near(286, 104))):
    x, y, yaw = SHORE.at(t, -0.75); stamp("Lifebuoy", lifebuoy, x, y, G, yaw + 180)
for i, t in enumerate((20.0, 41.5, 59.0, tn + 7.8, SHORE.near(275, 47), SHORE.near(284.2, 74.2), SHORE.near(286, 98))):
    x, y, yaw = SHORE.at(t, -1.0)
    with at(x, y, G, yaw + 180):
        with near(120):
            S.bin_cast("green" if i % 3 else "black")
with at(265.3, 43.6, G, -116.1):
    S.bus_shelter(("poster.ferry", "poster.tonic"))
with at(262.6, 39.4, G, -116.1):
    S.bus_stop()

# ---------------------------------------------------------------- the mole: walls, rail, lamps
s = Kit(2)
g0, g1 = 1.4, 2.12                                          # the gate piers stand on the edges just off the shore
parapet(SOUTH, 0.35, SOUTH.length, 1.12, 0.55, 1.5)
END = 0.60 * ARC.length
parapet(ARC, 0.0, END, 1.12, 0.55, 1.5)
coping(s, ARC, G + 0.15, 0.48, 0.30, 1.4, t0=END, t1=ARC.length)
ST = NORTH.length * 0.36                                    # steps to the boat
for t0, t1 in ((0, ST - 0.75), (ST + 0.75, NORTH.length)):
    coping(s, NORTH, G + 0.15, 0.48, 0.30, 1.4, t0=t0, t1=t1)
rail = lambda l, t0, t1: S.railing([(x_, y_, G + 0.15) for x_, y_ in l.cut(t0, t1, 60, -0.22)], "quay")
with near(140):
    rail(ARC, END + 0.4, ARC.length - 0.05); rail(NORTH, 0.05, ST - 0.80); rail(NORTH, ST + 0.80, NORTH.length - 1.0)
x, y, yaw = NORTH.at(ST)
with s.turn(x, y, 0, yaw):
    water_steps(s)
    with s.near(60):                                       # a chain across, and nothing more
        s.rope((-0.75, 0.22, G + 0.92), (0.75, 0.22, G + 0.92), 0.13, 0.013, 9, "Ironwork", 4)
for i, t in enumerate((7.5, 20.0, 33.0, 46.0, SOUTH.length - 2.0)):
    if t < SOUTH.length:
        x, y, yaw = pier(SOUTH, t, 1.46, 0.80, 0.55); dead = i == 2
        stamp("Mole lamp dead" if dead else "Mole lamp", lambda k, d=dead: globe_lamp(k, 2.55, 1, not d), x, y, G + 1.49, yaw)
        if not dead:
            a = math.radians(yaw); light("point", (x - 0.30 * math.sin(a), y + 0.30 * math.cos(a), G + 1.49 + 2.50), kelvin(2700), 1100, "night", 0.15, name="Mole lamp")
for t in (3.0, 8.5):
    pass
for q in (-1, 1):                                           # the way on: two granite piers, the gates hooked back
    t = min(ms, mn) + 3.0 if q > 0 else min(ms, mn) + 3.0
    x, y, yaw = MID.at(max(ms, mn) + 0.9, q * (HALF - 0.42))
    with s.turn(x, y, 0, yaw):
        s.box("Granite", -0.46, 0.46, -0.46, 0.46, G - 0.05, G + 0.30, "b"); s.box("Sea wall", -0.38, 0.38, -0.38, 0.38, G + 0.30, G + 2.25, "tb")
        s.block("Granite", -0.47, 0.47, -0.45, 0.45, G + 2.25, G + 2.42, 0.03); s.lathe("Granite", 0, 0, [(0.40, G + 2.42), (0.30, G + 2.55), (0.12, G + 2.62), (0.10, G + 2.68), (0.17, G + 2.72), (0.235, G + 2.80), (0.26, G + 2.91), (0.235, G + 3.02), (0.17, G + 3.10), (0.09, G + 3.145), (0.001, G + 3.16)], 18)
        with s.near(95):                                   # a gate leaf along the mole, open
            y_ = q * 0.10
            for z in (0.14, 1.05, 1.62):
                s.box("Ironwork", 0.42, 2.22, y_ - 0.016, y_ + 0.016, G + z, G + z + 0.045)
            for i in range(14):
                u = 0.46 + i * 0.133; hh = 1.72 + 0.34 * ((i / 13) ** 2); s.tube("Ironwork", [(u, y_, G + 0.08), (u, y_, G + hh)], 0.011, 4); s.lathe("Ironwork", u, y_, [(0.011, G + hh), (0.026, G + hh + 0.05), (0.001, G + hh + 0.14)], 4)
        with s.turn(-0.385, 0, 0, -90):
            if q > 0:
                picture(s, "plaque", 0.62, y=-0.012, z=G + 1.38); s.box("Street steel", -0.33, 0.33, -0.008, 0.012, G + 1.36, G + 1.86)
            else:
                picture(s, "danger", 0.74, y=-0.014, z=G + 1.36); s.box("Street steel", -0.375, 0.375, -0.010, 0.012, G + 1.355, G + 1.92)
s.flush("Mole")
for t in (12.0, 26.0, 40.0, 53.0):
    x, y, yaw = NORTH.at(NORTH.length - t, -0.95); stamp("Quay bollard" if t != 26 else "Quay bollard roped", lambda k, w=t == 26: bollard(k, w), x, y, G, R.uniform(0, 60))
for t in (14.0, 39.0):
    x, y, yaw = SOUTH.at(t, -0.98)
    with at(x, y, G, yaw + 180):
        with near(120):
            S.bench(1.8, seed=1)
x, y, yaw = SOUTH.at(27.0, -0.80); stamp("Lifebuoy", lifebuoy, x, y, G, yaw + 180)

# ---------------------------------------------------------------- what breaks the sea: cast blocks and quarried stone
def pile(l, t0, t1, step, r0, r1, o0, o1, z0, z1, cubes=0.0, seed=1):
    r = random.Random(seed); t = t0
    while t < t1:
        o = r.uniform(o0, o1); x, y, _ = l.at(t, o); q = (o - o0) / max(0.01, o1 - o0); z = z1 + (z0 - z1) * q + r.uniform(-0.15, 0.15)
        if x < 343 and not any(math.hypot(x - a, y - b_) < c for a, b_, c in KEEP):
            if r.random() < cubes:
                armour(x, y, z + 0.1, r.uniform(1.25, 1.55), r)
            else:
                boulder(r.randrange(7), x, y, z, r.uniform(r0, r1), r)
        t += step * r.uniform(0.7, 1.3)


KEEP = []
for l, t in STEP_A + [(NORTH, ST)]:
    for d in (0.0, 1.6, 3.2, 4.8):
        x, y, _ = l.at(t + d, 1.0); KEEP.append((x, y, 2.3))
x, y, _ = NORTH.at(ST + 2.2, 2.9); KEEP.append((x, y, 3.0))
pile(SOUTH, 1.5, SOUTH.length, 0.95, 0.75, 1.25, 1.3, 4.2, -1.75, -0.85, 0.42, 3); pile(SOUTH, 2.5, SOUTH.length, 1.5, 0.45, 0.8, 0.8, 3.0, -1.3, -0.35, 0.0, 4)
pile(ARC, 0.0, ARC.length * 0.70, 0.95, 0.75, 1.2, 1.2, 3.5, -1.75, -0.85, 0.42, 5); pile(ARC, 0.0, ARC.length * 0.70, 1.6, 0.45, 0.8, 0.8, 2.6, -1.3, -0.4, 0.0, 6)
pile(ARC, ARC.length * 0.70, ARC.length, 1.7, 0.4, 0.8, 0.6, 1.6, -1.85, -1.45, 0.0, 7)
for a, c, q in ((9, 27, 1), (40, 56, 2), (64, ts - 1, 3)):
    pile(W1, a, c, 1.35, 0.45, 1.05, 0.7, 2.6, -1.9, -1.35, 0.0, 10 + q)
for a, c, q in ((1, 16, 1), (30, 52, 2), (72, W2.length - 1, 3)):
    pile(W2, a, c, 1.35, 0.45, 1.05, 0.7, 2.6, -1.9, -1.35, 0.0, 20 + q)

# ---------------------------------------------------------------- the lighthouse
LX, LY = HEAD[0] + 0.5, HEAD[1] - 1.5
LAMP = 18.3
rad = lambda z: 1.72 + 1.08 * max(0, 1 - (z - 0.55) / 14.0) ** 1.6
s = Kit(3)
with s.turn(LX, LY, G, 0):
    for r, z0, z1 in ((3.75, 0.0, 0.20), (3.42, 0.20, 0.40)):                                        # two steps of stone round its foot, eight-sided
        s.lathe("Granite", 0, 0, [(r, z0 - 0.05), (r, z1 - 0.03), (r - 0.03, z1), (0.5, z1)], 16)
    s.lathe("Granite", 0, 0, [(3.02, 0.40), (3.02, 0.78), (2.90, 0.90), (rad(0.9), 0.95)], 32)
    band = lambda m, a, c, n: s.lathe(m, 0, 0, [(rad(z), z) for z in np.linspace(a, c, n)], 32)
    band("Lighthouse white", 0.9, 5.9, 5); band("Lighthouse red", 5.98, 10.0, 4); band("Lighthouse white", 10.08, 14.3, 4)
    for z in (5.94, 10.04):
        s.lathe("Lighthouse white", 0, 0, [(rad(z), z - 0.06), (rad(z) + 0.05, z - 0.04), (rad(z) + 0.05, z + 0.04), (rad(z), z + 0.06)], 32)
    rt = rad(14.3)
    s.lathe("Lighthouse white", 0, 0, [(rt, 14.28), (rt + 0.07, 14.32), (rt + 0.07, 14.42), (rt, 14.46), (rt + 0.02, 14.6), (rt + 0.14, 14.86), (rt + 0.42, 15.12), (rt + 0.92, 15.30), (rt + 0.92, 15.36)], 32)
    for i in range(16):                                    # brackets under the gallery
        a = i * math.pi / 8
        with s.turn(0, 0, 0, math.degrees(a)):
            s.prism("Lighthouse white", [(-rt + 0.02, 14.50), (-rt - 0.10, 14.52), (-rt - 0.80, 15.18), (-rt - 0.80, 15.34), (-rt + 0.02, 15.34)], -0.07, 0.07, axis="x", ends=2)
    gr = rt + 1.0
    s.lathe("Granite", 0, 0, [(gr, 15.36), (gr + 0.04, 15.40), (gr + 0.04, 15.50), (gr - 0.02, 15.54), (0.6, 15.54)], 32)
    for z, r in ((16.62, 0.024), (16.28, 0.013), (15.94, 0.013)):
        s.ring3("Ironwork", (0, 0, z), gr - 0.10, r, "z", 32, 5)
    for i in range(20):
        a = i * math.pi / 10; x, y = (gr - 0.10) * math.cos(a), (gr - 0.10) * math.sin(a)
        s.tube("Ironwork", [(x, y, 15.5), (x, y, 16.62)], 0.018, 5)
        with s.near(60):
            s.ico("Ironwork", x, y, 16.68, 0.04, 1.0, 4, 6)
    # the lantern: an iron drum, panes in bars, a copper hat
    n = 12
    s.lathe("Lighthouse red", 0, 0, [(1.42, 15.54), (1.42, 15.62), (1.36, 15.66), (1.36, 16.98), (1.46, 17.02), (1.46, 17.12), (1.30, 17.14)], 24)
    with s.near(120):
        for i in range(12):
            a = (i + 0.5) * math.pi / 6; s.ico("Ironwork", 1.37 * math.cos(a), 1.37 * math.sin(a), 16.35, 0.06, 1.0, 4, 6)
    P = [(1.34 * math.cos(q), 1.34 * math.sin(q)) for q in np.arange(n) * 2 * math.pi / n]
    for i, (p, q) in enumerate(zip(P, P[1:] + P[:1])):
        s.quad("Window glass", (*p, 17.12), (*q, 17.12), (*q, 19.32), (*p, 19.32))
        s.tube("Ironwork", [(*p, 17.10), (*p, 19.34)], 0.028, 5)
        s.tube("Ironwork", [(*p, 17.85), (*q, 17.85)], 0.016, 4); s.tube("Ironwork", [(*p, 18.60), (*q, 18.60)], 0.016, 4)
    s.lathe("Hull green", 0, 0, [(1.40, 19.26), (1.58, 19.30), (1.60, 19.40), (1.44, 19.46), (1.30, 19.86), (0.98, 20.24), (0.55, 20.50), (0.30, 20.60), (0.24, 20.70), (0.34, 20.82), (0.36, 20.98), (0.26, 21.12), (0.08, 21.20), (0.03, 21.26), (0.025, 22.7), (0.001, 22.72)], 24)
    s.lathe("Paint cream", 0, 0, [(1.36, 19.30), (0.9, 19.75), (0.001, 19.95)][::-1], 16)
    s.tube("Ironwork", [(-0.42, 0, 21.95), (0.42, 0, 21.95)], 0.014, 4); s.prism("Ironwork", [(0.28, 21.85), (0.56, 21.95), (0.28, 22.05)], -0.01, 0.01, ends=2); s.prism("Ironwork", [(-0.62, 21.82), (-0.30, 21.90), (-0.30, 22.0), (-0.62, 22.08)], -0.01, 0.01, ends=2)
    # the light: a burner inside rings of cut glass on a turntable
    zl = LAMP - G
    s.lathe("Ironwork", 0, 0, [(0.60, 17.12), (0.60, 17.24), (0.30, 17.30), (0.22, 17.42), (0.52, 17.46), (0.52, 17.52)], 16)
    s.lathe("Lighthouse lamp", 0, 0, [(0.001, zl - 0.34), (0.15, zl - 0.30), (0.19, zl), (0.15, zl + 0.30), (0.001, zl + 0.34)], 12)
    prof = []
    for i in range(9):
        z = zl - 0.62 + i * 0.138; r = 0.50 + 0.07 * math.cos((z - zl) * 2.2); prof += [(r - 0.045, z), (r + 0.02, z + 0.05), (r - 0.02, z + 0.125)]
    s.lathe("Window glass", 0, 0, prof, 16)
    for i in range(4):
        a = i * math.pi / 2 + 0.4; s.tube("Street steel", [(0.56 * math.cos(a), 0.56 * math.sin(a), zl - 0.70), (0.56 * math.cos(a), 0.56 * math.sin(a), zl + 0.68)], 0.018, 5)
    for z in (zl - 0.70, zl + 0.68):
        s.ring3("Street steel", (0, 0, z), 0.56, 0.022, "z", 16, 5)
    # windows up the stair, each a turn further round
    for a, z in ((205, 3.9), (285, 6.7), (150, 8.6), (225, 11.6)):
        q = math.radians(a); r = rad(z + 0.45) - 0.02
        with s.turn(r * math.cos(q), r * math.sin(q), 0, a + 90):
            o = F._outline(-0.22, 0.22, z, z + 0.86); out = F._outline(-0.36, 0.36, z - 0.12, z + 1.02)
            s.ring("Lighthouse white", out, o, -0.13, 0.12, out=0.12); s.pane(0, -0.02, z, 0.44, 0.86, "stair", 1.0 if a in (205, 225) else 0.0, room_w=1.6)
            s.quad("Window glass", (-0.22, -0.05, z), (0.22, -0.05, z), (0.22, -0.05, z + 0.86), (-0.22, -0.05, z + 0.86)); s.box("Paint dark", -0.015, 0.015, -0.07, -0.03, z, z + 0.86); s.box("Paint dark", -0.22, 0.22, -0.07, -0.03, z + 0.42, z + 0.45)
            s.block("Granite", -0.42, 0.42, -0.20, 0.10, z - 0.20, z - 0.11, 0.02)
    # the door, west, with its hood and steps
    with s.turn(-rad(1.6), 0, 0, -90):
        s.box("Lighthouse white", -0.92, -0.58, -0.40, 0.4, 0.40, 2.86); s.box("Lighthouse white", 0.58, 0.92, -0.40, 0.4, 0.40, 2.86); s.box("Lighthouse white", -0.58, 0.58, -0.40, 0.4, 2.62, 2.86)
        s.prism("Granite", [(-1.06, 2.84), (1.06, 2.84), (1.06, 2.94), (0, 3.36), (-1.06, 2.94)], -0.55, 0.3, ends=2)
        s.box("Paint colour", -0.58, 0.58, -0.08, 0.0, 0.46, 2.62)
        for x in (-0.29, 0.29):
            for z0, z1 in ((0.62, 1.42), (1.56, 2.46)):
                s.block("Paint colour", x - 0.21, x + 0.21, -0.11, -0.08, z0, z1, 0.02)
        s.ico("Street steel", 0.44, -0.13, 1.48, 0.035); s.box("Granite", -0.70, 0.70, -0.62, 0.0, 0.38, 0.47)
        s.box("Granite", -0.95, 0.95, -1.75, -0.95, 0.0, 0.10, "b")
        with s.near(40):
            shops_y = -0.42; s.box("Street steel", -0.20, 0.20, shops_y, shops_y + 0.02, 2.66, 2.80)
        s.lathe("Ironwork", 0, -0.66, [(0.05, 2.80), (0.13, 2.72), (0.14, 2.69)], 8); s.lathe("Promenade globe", 0, -0.66, [(0.001, 2.58), (0.06, 2.61), (0.08, 2.67), (0.06, 2.72)], 8)
    # two floods at the edge of the head keep the tower white all night
for q, yw in ((205, 0), (150, 0)):
    a = math.radians(q); x, y = LX + 6.4 * math.cos(a), LY + 6.4 * math.sin(a)
    if math.hypot(x - HEAD[0], y - HEAD[1]) > HR - 1.0:
        x, y = LX + 5.2 * math.cos(a), LY + 5.2 * math.sin(a)
    with s.turn(x, y, G, math.degrees(math.atan2(LY - y, LX - x)) + 90):
        s.box("Granite", -0.28, 0.28, -0.22, 0.22, -0.02, 0.16, "b"); s.box("Ironwork", -0.20, 0.20, -0.08, 0.14, 0.24, 0.50); s.tube("Ironwork", [(-0.24, 0.02, 0.16), (-0.24, 0.02, 0.38)], 0.018, 5); s.tube("Ironwork", [(0.24, 0.02, 0.16), (0.24, 0.02, 0.38)], 0.018, 5)
        s.quad("Street cold tube" if False else "Promenade globe", (-0.17, -0.083, 0.27), (0.17, -0.083, 0.27), (0.17, -0.083, 0.47), (-0.17, -0.083, 0.47))
    d = np.array((LX - x, LY - y)); d = d / np.linalg.norm(d)
    light("spot", (x + d[0] * 0.25, y + d[1] * 0.25, G + 0.55), kelvin(3300), 2600, "night", 0.12, (LX, LY, 10.5), 62, 0.7, name="Tower flood")
light("point", (LX - rad(1.6) - 0.62, LY, G + 2.45), kelvin(2700), 160, "night", 0.06, name="Door lamp")
light("point", (LX, LY, LAMP), (1.0, 0.86, 0.62), 5200, "night", 0.25, name="Lighthouse")


# ---------------------------------------------------------------- the keeper's cottage and his things
def cottage(k):
    w, d, h, r = 5.0, 3.7, 2.55, 1.55                      # front along x at y 0, ridge along x
    holes = [(0.55, 1.45, 0.92, 2.02), (2.05, 2.93, 0.10, 2.12), (3.50, 4.40, 0.92, 2.02)]
    k.wall("Lighthouse white", 0, w, 0, h, holes)
    k.box("Lighthouse white", 0, w, 0.32, d, 0, h, "tbf")
    for x in (0.0, w - 0.4):                               # the corners between the front and the rest
        k.box("Lighthouse white", x, x + 0.4, 0.002, 0.33, 0, h, "tbfk")
    k.box("Granite", -0.05, 1.98, -0.05, 0.10, -0.02, 0.24, "b")
    k.box("Granite", 3.0, w + 0.05, -0.05, 0.10, -0.02, 0.24, "b"); k.box("Granite", 1.90, 3.08, -0.42, 0.10, -0.02, 0.10, "b")
    for a, c, z0, z1 in holes:
        o = F._outline(a, c, z0, z1); door = z0 < 0.5
        k.reveal("Lighthouse white", o, 0, 0.16)
        if door:
            k.quad("Paint colour", (a, 0.14, z0), (c, 0.14, z0), (c, 0.14, z1), (a, 0.14, z1)); k.box("Paint dark", a, a + 0.05, 0.08, 0.14, z0, z1); k.box("Paint dark", c - 0.05, c, 0.08, 0.14, z0, z1)
            for i in range(5):
                x = a + 0.12 + i * 0.16; k.box("Paint dark", x - 0.004, x + 0.004, 0.134, 0.139, z0 + 0.04, z1 - 0.04)
            for z in (0.45, 1.75):
                k.box("Ironwork", a + 0.05, a + 0.62, 0.125, 0.14, z, z + 0.05)
            k.ico("Street steel", c - 0.12, 0.10, 1.12, 0.03)
        else:
            lit = a < 1
            k.pane((a + c) / 2, 0.17, z0, c - a, z1 - z0, "home", 1.0 if lit else 0.0, room_w=2.0); k.quad("Window glass", (a, 0.12, z0), (c, 0.12, z0), (c, 0.12, z1), (a, 0.12, z1))
            for x in (a, (a + c) / 2, c):
                k.box("Paint cream", x - 0.03, x + 0.03, 0.07, 0.13, z0, z1)
            for z in (z0, (z0 + z1) / 2, z1 - 0.05):
                k.box("Paint cream", a, c, 0.075, 0.125, z, z + 0.05)
            k.block("Granite", a - 0.08, c + 0.08, -0.08, 0.12, z0 - 0.10, z0, 0.02)
            for x in (a - 0.24, c + 0.24):
                k.block("Hull green", x - 0.20, x + 0.20, -0.04, 0.0, z0, z1, 0.01)
                with k.near(45):
                    for i in range(8):
                        k.box("Paint dark", x - 0.15, x + 0.15, -0.045, -0.038, z0 + 0.10 + i * 0.12, z0 + 0.12 + i * 0.12)
    F.gable_roof(k, w, d, h, r, axis="x", m="Slate", trim="Paint cream", over=0.24)
    for x in (0.0, w):
        k.prism("Lighthouse white", [(0, h), (d, h), (d / 2, h + r)], x - 0.02 if x else 0.0, x if x else 0.02, axis="x", ends=2)
    F.chimney(k, w - 0.45, d / 2, h + r - 0.55, 1.35, 0.7, 0.5, 2, "Lighthouse white")


with s.turn(HEAD[0] - 4.0, HEAD[1] + 6.35, G, 0):
    cottage(s)
CX, CY = HEAD[0] - 4.0, HEAD[1] + 6.35
light("area", (CX + 1.0, CY - 0.06, G + 1.5), kelvin(2500), 60, "night", 0.8, (CX + 1.0, CY - 3, 0), size_y=1.0, name="Cottage window")
with s.turn(CX - 0.75, CY + 0.9, G, 0):                     # rain butt, coal bunker, wood
    s.lathe("Old timber", 0, 0, [(0.26, 0.0), (0.33, 0.38), (0.33, 0.55), (0.27, 0.95), (0.24, 0.95), (0.24, 0.88), (0.001, 0.88)], 12)
    for z, r in ((0.12, 0.290), (0.80, 0.302)):
        s.lathe("Ironwork", 0, 0, [(r, z), (r + 0.006, z), (r + 0.006, z + 0.05), (r, z + 0.05)], 12)
with s.turn(CX + 5.45, CY + 0.5, G, 0):
    s.box("Granite", 0, 0.95, 0, 1.4, 0, 0.75, "tb"); s.prism("Old timber", [(-0.06, 0.70), (1.46, 0.92), (1.46, 0.96), (-0.06, 0.74)], -0.05, 1.0, axis="x", ends=2)
with s.turn(HEAD[0] + 6.4, HEAD[1] + 6.2, G, 35):           # the fog bell in its frame
    for x in (-0.62, 0.62):
        s.tube("Old timber", [(x * 1.25, 0.45, 0), (x, 0, 2.45)], 0.075, 6); s.tube("Old timber", [(x * 1.25, -0.45, 0), (x, 0, 2.45)], 0.075, 6); s.box("Granite", x * 1.25 - 0.18, x * 1.25 + 0.18, -0.66, 0.66, -0.02, 0.06, "b")
    s.box("Old timber", -0.92, 0.92, -0.09, 0.09, 2.38, 2.56)
    s.lathe("Verdigris", 0, 0, [(0.48, 1.42), (0.49, 1.46), (0.38, 1.62), (0.31, 1.90), (0.27, 2.12), (0.17, 2.24), (0.05, 2.28), (0.05, 2.40)], 18); s.lathe("Ironwork", 0, 0, [(0.44, 1.44), (0.30, 1.9), (0.001, 2.1)][::-1], 14)
    s.tube("Ironwork", [(0, 0, 2.1), (0.05, 0, 1.40)], 0.025, 5); s.ico("Ironwork", 0.055, 0, 1.36, 0.085); s.tube("Rope", [(0.055, 0, 1.28), (0.02, -0.05, 0.7)], 0.012, 4)
    picture(s, "fog", 0.62, y=-0.105, z=2.36 - 0.30) if False else None
    s.box("Street steel", -0.33, 0.33, -0.115, -0.09, 2.36, 2.62) if False else None
s.flush("Lighthouse")
with at(HEAD[0] - 7.6, HEAD[1] + 6.6, G, 0):
    S.flagpole(8.0)
with at(HEAD[0] - 6.4, HEAD[1] - 7.7, G, 215 - 180):
    with near(120):
        S.bench(1.8, seed=2)
with at(HEAD[0] + 9.6, HEAD[1] + 0.6, G, 90):
    with near(120):
        S.bench(1.8, seed=0)
x, y = HEAD[0] + 10.6 * math.cos(-1.05), HEAD[1] + 10.6 * math.sin(-1.05)
stamp("Telescope", telescope, x, y, G, 30)
x, y, yaw = ARC.at(ARC.length * 0.86, -0.85); stamp("Lifebuoy", lifebuoy, x, y, G, yaw + 180)
s = Kit(5)
with at(0, 0, G):
    for i, (dx, dy) in enumerate(((8.3, 3.2), (8.9, 2.6), (8.4, 2.4), (8.6, 3.0))):                    # pots landed on the head
        pot(s, HEAD[0] + dx, HEAD[1] + dy + 0.4, 0.39 if i == 3 else 0, 40 + i * 4)
    coil(s, HEAD[0] - 8.8, HEAD[1] - 5.2, 0, 0.36, 5)
    s.flush("Head tackle")
# a rowing boat at the steps
x, y, yaw = NORTH.at(ST + 2.3, 2.35)
k = Kit(8); dinghy(k, 3.5, 1.38, "chip:bottle")
for o in k.flush("Mole tender"):
    o.matrix_world = Matrix.Translation((x, y, SEA - 0.16)) @ Matrix.Rotation(math.radians(yaw + 4), 4, "Z") @ Matrix.Rotation(math.radians(-2), 4, "X")
s = Kit(9); a = NORTH.at(ST - 0.9, -0.22); s.rope((x + 1.6, y - 0.1, SEA + 0.45), (a[0], a[1], G + 0.35), 0.25, 0.013, 8); s.flush("Painter")

sound("mole water south", (300, -1.5, -1.0), "loop_harbour", 1.0); sound("mole water shore", (268, 30, -1.0), "loop_harbour", 0.8); sound("promenade water", (212, -17, -1.0), "loop_harbour", 0.7)
sound("lighthouse works", (LX, LY, LAMP), "loop_lighthouse", 0.8); sound("mole halyard", (HEAD[0] - 7.6, HEAD[1] + 6.6, 6), "loop_halyard", 0.6); sound("mole bell", (HEAD[0] + 6.4, HEAD[1] + 6.2, 2), "loop_bell", 0.35)
spot("mole", (262.0, 15.0, G), (300, 6, 6)); spot("lighthouse", (313.0, 5.4, G), (LX, LY, 9))
print("LAMP at", LX, LY, LAMP)

shot("root", (247.5, 21.8, 1.76), (290, 7.5, 6.0), 24)
shot("road", (236, 13.5, 1.3), (262, 20, 2.5), 24)
shot("walk", (283, 9.0, 1.76), (320, 5.0, 6.5), 24)
shot("house", (313.5, 6.2, 1.76), (327.5, 5.0, 8.5), 18)
shot("hut", (330.0, 8.6, 1.76), (322, 11.5, 2.2), 20)
shot("prom", (205.6, -16.3, 1.76), (243, 4.5, 2.6), 24)
shot("prom2", (273.5, 46.5, 1.76), (284, 84, 2.4), 24)
shot("prom3", (282.6, 96.0, 1.76), (281, 60, 2.2), 24)
shot("back", (322, 1.4, 1.76), (270, 22, 3), 24)
shot("shelter", (239.0, 5.0, 1.76), (244.6, 4.0, 1.6), 22)
shot("tea", (273.6, 65.4, 1.76), (279.6, 62.8, 1.7), 24)
shot("steps", (300.0, 8.2, 1.76), (277, 13.0, -0.8), 24)
shot("gate", (251.4, 18.6, 1.76), (258.5, 15.0, 1.7), 24)
shot("corner", (252.0, 15.6, 1.76), (256.2, 13.0, 1.0), 26)
shot("rocks", (318, 1.0, 1.9), (300, -4.6, -1.2), 24)
shot("lamp", (327.5, 14.0, 16), (327.5, 3.5, 17.6), 28)
shot("sea", (318, -30, 2.0), (312, 6, 5), 24)
shot("over", (225, -60, 62), (290, 22, 0), 28)
shot("top", (255, 40, 175), (255, 40.1, 0), 34)
shot("far", (221, -6.6, 1.76), (327, 5, 9), 35)
sea_for_looking(-60, -260, 620, 300)
exec(os.environ.get("EXTRA", ""))
remap(also={"Street sheeting": "Street steel"})
import _lamps; _lamps.night()
finish()
count()
