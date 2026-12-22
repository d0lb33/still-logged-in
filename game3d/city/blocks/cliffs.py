"""The cliffs: the coast road under the hill. Crash barriers and warning signs, a lay-by that looks at the lighthouse,
and a headland of bare rock with the Chapel of the Lamp on top, one window lit for those still at sea.
  AROUND=1 SAVE=0 SHOT=coast,chapel RES=1600 SAMPLES=48 Blender -b --factory-startup -P city/blocks/cliffs.py"""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "blender"), str(Path(__file__).resolve().parent)]
from city import *  # noqa
import city as CT, facade as F, street as S, lib
import _hill_kit as H
from _hill_kit import Soup, climb, line, beside, band, rail, pier, lantern, works

b = block("cliffs"); lot = b["lot"][0]["poly"]; edge = [tuple(q) for q in lot]; R = random.Random(31)
g = lambda x, y, up=0.0: height(x, y) + G + up


def rim(x0, y0, x1, y1):
    """The lot's own edge between two places."""
    i, j = (min(range(len(edge)), key=lambda k: math.dist(edge[k], q)) for q in ((x0, y0), (x1, y1)))
    return edge[i:j + 1] if i < j else edge[j:i + 1][::-1]


# ---------------------------------------------------------------- the headland
CHAPEL = (243.0, 262.5); PAD = 6.3                                  # its floor above the sea road
head = [(219, 243), (226, 234.5), (238, 230.5), (252, 229.5), (266, 232), (268, 262), (262, 283), (252, 293.5), (238, 293), (226, 287), (218, 276), (221.5, 266), (221.5, 258), (216.5, 251)]


def lift(P):
    d = H.far_from(P, [head]) * np.where(H.within(P, head), 1, -1)
    n1 = np.array([H.noise(x, y, 7.5, 1) for x, y in P]); n2 = np.array([H.noise(x, y, 3.0, 2) for x, y in P]); n3 = np.array([H.noise(x, y, 1.5, 3) for x, y in P])
    k = np.clip((d + 1.0 * n1 + 0.7 * n2) / 3.6, 0, 1); k = k * k * (3 - 2 * k)
    top = 5.4 + 1.5 * n1 + 0.7 * n2 + 1.6 * np.clip((P[:, 1] - 268) / 16, 0, 1) - 1.3 * np.clip((246 - P[:, 1]) / 12, 0, 1)
    z = top * k + 0.75 * n3 * np.clip(k * 3, 0, 1); led = np.round(z / 1.25) * 1.25; z = z * 0.45 + led * 0.55     # it breaks in ledges
    z = np.where(d > -0.4, np.maximum(z, 0), 0)
    q = np.maximum(np.abs(P[:, 0] - 243.5) - 6.6, np.abs(P[:, 1] - 262.5) - 4.6); f = np.clip(1 - q / 2.2, 0, 1); z = z * (1 - f) + (PAD - 0.12) * f     # level ground for the chapel
    gx = np.clip((P[:, 0] - 218.2) / 18.2, 0, 1); f = np.clip(1 - (np.abs(P[:, 1] - 262.5) - 2.1) / 1.6, 0, 1) * (P[:, 0] < 236.6) * (P[:, 0] > 217)              # and a cut for the steps
    return np.where(f > 0, z * (1 - f) + np.minimum(z, gx * PAD - 0.75) * f, z)


def zat(x, y):
    return g(x, y) + float(lift(np.array([[x, y]], float))[0])


# ---------------------------------------------------------------- the lay-by and the ways on foot
inner = rim(251, 184, 224.5, 209.7)
lay = inner + beside(inner, 0)[::-1]
out = beside(inner, 7.5); out = out if H.within([out[len(out) // 2]], lot)[0] else beside(inner, -7.5)
lay = [inner[0]] + inner[1:] + [inner[-1]] + out[1:-1][::-1]
lay = [q for i, q in enumerate(lay) if i == 0 or math.dist(q, lay[i - 1]) > 0.05]
P_chapel = line([(174.8, 262.5), (186, 261.5), (198, 263.5), (208, 262.6), (217.6, 262.5)], 0.9, 2)


def soft(cen, near_, names):
    z = lift(cen); w = np.array([H.noise(x, y, 2.2, 4) for x, y in cen]); names[z > 0.12] = "Headland rock"
    d = H.far_from(cen, [head]) * np.where(H.within(cen, head), 1, -1)
    names[(d > 3.2) & (w > 0.02) & (cen[:, 0] < 258)] = "Rough grass"
    names[(cen[:, 0] > 236.5) & (cen[:, 0] < 250.5) & (np.abs(cen[:, 1] - 262.5) < 5.0)] = "Rough grass"
    sea = H.far_from(cen, [edge_sea]); names[(sea < 2.4 + 1.6 * w)] = "Headland rock"


sea = [q for q in rim(284, 112, 245, 300)]
if len(sea) > 12: sea = [q for q in edge if q in ((262.0, 260.0), (268.0, 178.0))] and [edge[-1]] + edge[:4]
sea = line(sorted({(round(x, 3), round(y, 3)) for x, y in sea}, key=lambda q: q[1]), 3.2)
edge_sea = sea + [(x + 0.01, y) for x, y in sea[::-1]]
H.terrain(lot, [], [("Paving", lay, 0.0), ("Path gravel", band(P_chapel, 1.9), -0.012)], soft=soft, lift=lift, step=4.2, fine=(head, 1.15))
s = Soup(2)                                                         # the land's edge, wet and broken
for a, c in zip(sea, sea[1:]):
    za, zc = zat(*a), zat(*c); n1, n2 = (0.9 + 0.8 * H.noise(*q, 5, 5) + 0.55 * max(zat(*q) - 1.0, 0) for q in (a, c))
    s.add("Headland rock", [(a[0] + n1, a[1], -1.0), (c[0] + n2, c[1], -1.0), (c[0], c[1], zc), (a[0], a[1], za)], ((0, 1, 2, 3),)); s.add("Headland rock", [(a[0] + n1 * 2.4, a[1], -3.4), (c[0] + n2 * 2.4, c[1], -3.4), (c[0] + n2, c[1], -1.0), (a[0] + n1, a[1], -1.0)], ((0, 1, 2, 3),))
s.flush("Sea edge")

# ---------------------------------------------------------------- the chapel
X, Y = CHAPEL; Z = g(X, Y) + PAD
s = Soup(6)
with s.turn(X - 4.9, Y, Z, -90):                                    # its door looks west, inland; local x runs south to north... the gable is the front
    W, L, E, RISE = 5.4, 9.6, 2.9, 3.7; w = W / 2
    door_ = (-0.62, 0.62, 0.0, 1.75, 0.72)
    s.wall("Whitewash", -w, w, -1.2, E, [door_])
    s.flat("Whitewash", [(-w, E), (w, E), (0, E + RISE)], 0.0); s.reveal("Dressed stone", F._outline(-0.62, 0.62, 0, 2.47, 0.72), 0, 0.42); s.flat("Paint dark", F._outline(-0.62, 0.62, 0, 2.47, 0.72), 0.34)
    for zz in (0.55, 1.75): s.box("Ironwork", -0.55, 0.40, 0.30, 0.345, zz, zz + 0.07, "k")
    s.lathe("Ironwork", 0.42, 0.29, [(0, 1.05), (0.05, 1.07), (0.05, 1.13), (0, 1.15)], 7); s.arch("Dressed stone", F._over(-0.62, 0.62, 2.47, 0.72), 0.20, -0.06, 0.02)
    ring_ = [(0.42 * math.cos(t), 4.1 + 0.42 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)]; s.flat("Paint dark", ring_, -0.012); s.ring("Dressed stone", [(1.38 * a, 4.1 + 1.38 * (c - 4.1)) for a, c in ring_], ring_, -0.05, 0.0, out=0.02)
    for yaw_, cx_, cy_ in ((90, w, 0), (270, -w, L)):                # north and south walls; the lit window is on the south
        with s.turn(cx_, cy_, 0, yaw_):
            hh = [(x_ - 0.27, x_ + 0.27, 0.95, 1.95, 0.46) for x_ in (2.0, 4.8, 7.6)]; s.wall("Whitewash", 0, L, -1.2, E, hh)
            for k, q in enumerate(hh):
                o_ = F._outline(q[0], q[1], q[2], q[3] + q[4], q[4]); lit = yaw_ == 90 and k == 1
                s.reveal("Dressed stone", o_, 0, 0.34); s.flat("Lit room" if lit else "Paint dark", o_, 0.32); s.arch("Dressed stone", F._over(q[0], q[1], q[3] + q[4], q[4]), 0.12, -0.05, 0.02); s.block("Dressed stone", q[0] - 0.12, q[1] + 0.12, -0.10, 0.02, q[2] - 0.12, q[2], 0.02)
                s.box("Ironwork", (q[0] + q[1]) / 2 - 0.013, (q[0] + q[1]) / 2 + 0.013, 0.24, 0.27, q[2], q[3] + 0.4, "ktb")
                for zz in np.arange(q[2] + 0.3, q[3] + 0.2, 0.3): s.box("Ironwork", q[0], q[1], 0.24, 0.26, zz, zz + 0.02, "k")
            for x_ in (0.35, 3.4, 6.2, L - 0.35):                    # buttresses
                s.box("Whitewash", x_ - 0.22, x_ + 0.22, -0.42, 0, -1.2, 1.7, "kbt"); s.prism("Dressed stone", [(-0.46, 1.68), (0.0, 1.68), (0.0, 2.35)], x_ - 0.25, x_ + 0.25, axis="x", ends=2)
    with s.turn(w, L, 0, 180): s.wall("Whitewash", 0, W, -1.2, E); s.flat("Whitewash", [(0, E), (W, E), (w, E + RISE)], 0.0)
    kk = RISE / w
    for sg in (-1, 1):
        xl = sg * (w + 0.26); zl = E - 0.26 * kk + 0.13; zt = E + RISE + 0.13; v = [(xl, 0.16, zl), (0, 0.16, zt), (0, L - 0.16, zt), (xl, L - 0.16, zl)]
        F._slope(s, "Slate", *([v[0], v[3], v[2], v[1]] if sg > 0 else [v[3], v[0], v[1], v[2]])); s.quad("Paint dark", *([v[1], v[2], v[3], v[0]] if sg > 0 else [v[2], v[1], v[0], v[3]]))
        for y0_ in (0.0, L):                                         # stone copings on the gables
            s.prism("Dressed stone", [(sg * (w + 0.10), E - 0.10 * kk + 0.02), (0, E + RISE + 0.02), (0, E + RISE + 0.34), (sg * (w + 0.16), E - 0.16 * kk + 0.34)], y0_ - 0.17, y0_ + 0.19, ends=2)
        s.block("Dressed stone", *sorted((sg * (w - 0.12), sg * (w + 0.30))), -0.20, 0.22, E - 0.45, E - 0.05, 0.04)
    s.box("Dressed stone", -0.12, 0.12, 0.1, L - 0.1, E + RISE + 0.10, E + RISE + 0.24, "")
    zt = E + RISE + 0.1                                             # the bell-cote, with a lamp where a bell should hang
    for sg in (-1, 1): s.block("Dressed stone", *sorted((sg * 0.34, sg * 0.62)), -0.20, 0.30, zt - 0.8, zt + 1.05, 0.03)
    s.prism("Dressed stone", [(-0.78, zt + 1.05), (0.78, zt + 1.05), (0, zt + 1.78)], -0.26, 0.36, ends=2); s.block("Dressed stone", -0.70, 0.70, -0.24, 0.34, zt + 0.95, zt + 1.08, 0.02)
    s.block("Dressed stone", -0.66, 0.66, -0.22, 0.32, zt + 0.02, zt + 0.16, 0.02)
    s.lathe("Warm bulb", 0, 0.05, [(0.0, zt + 0.32), (0.10, zt + 0.36), (0.12, zt + 0.52), (0.06, zt + 0.66), (0.0, zt + 0.68)], 8)
    s.lathe("Ironwork", 0, 0.05, [(0.0, zt + 0.72), (0.20, zt + 0.70), (0.10, zt + 0.82), (0.02, zt + 0.86), (0.02, zt + 1.0)], 8); s.lathe("Ironwork", 0, 0.05, [(0.0, zt + 0.16), (0.13, zt + 0.17), (0.13, zt + 0.30), (0.0, zt + 0.31)], 8)
    for t in range(6): s.tube("Ironwork", [(0.17 * math.cos(t * 1.047), 0.05 + 0.17 * math.sin(t * 1.047), zt + z_) for z_ in (0.2, 0.74)], 0.009, 3)
    s.box("Dressed stone", -0.05, 0.05, 0.0, 0.10, zt + 1.72, zt + 2.30, ""); s.box("Dressed stone", -0.21, 0.21, 0.0, 0.10, zt + 2.0, zt + 2.10, "")
    F.porch(s, 0.98, 2.35, 0.0, 0.24, 45, True)
    s.block("Dressed stone", -1.0, 1.0, -0.85, 0.35, -0.8, 0.0, 0.03)
works(s.flush("Chapel"))
light("point", (X - 4.9 - 0.4, Y, Z + 7.3), kelvin(2300), 120, "night", 0.08, name="Chapel lamp")

# ---------------------------------------------------------------- the steps up to it, and a churchyard wall
s = Soup(7); n = 38; x0, x1 = x_foot, x_top = 218.2, 236.4; zb = g(218.2, 262.5)
for i in range(n):
    xa = x0 + (x1 - x0) * i / n; z = zb + (Z - 0.0 - zb) * (i + 1) / n
    s.block("Dressed stone", xa, xa + (x1 - x0) / n + 0.16, 261.65, 263.35, z - 0.7, z + s.rng.uniform(-0.006, 0.006), 0.014, "br")
for yy in (261.35, 263.65):
    p = line([(x0 - 0.1, yy), (x1, yy)], 1.4); climb(s, p, 0.85, 0.36, "Rubble wall", z=lambda x, y: zb + (Z - zb) * np.clip((x - x0) / (x1 - x0), 0, 1), deep=1.6, over=0.05, ch=0.12)
    pier(s, x0 - 0.35, yy, zb, 0.60, 1.5)
with s.turn(x0 - 0.35, 262.5, zb, -90): F.gate(s, 1.7, 1.25, 0.0, 0.0, "iron", None, -82, False)      # standing open, down the path: behind it the steps begin at once
yw = [(237.0, 263.85), (237.0, 267.6), (250.6, 267.6), (250.6, 257.4), (237.0, 257.4), (237.0, 261.15)]
climb(s, line(yw, 1.7), lambda t: 0.80 + 0.05 * math.sin(t * 1.7), 0.40, "Rubble wall", z=lambda x, y: Z - 0.1, deep=1.2, over=0.04, ch=0.12)
for x, y, h_, t in ((239.6, 258.7, 0.8, 5), (241.2, 258.6, 0.7, -4), (246.5, 258.6, 0.85, 3), (248.4, 266.2, 0.75, -6), (248.9, 264.4, 0.6, 8)):      # a few old stones
    with s.turn(x, y, Z - 0.12, 90 + t): s.prism("Dam stone", F._outline(-0.26, 0.26, -0.2, h_, 0.12), -0.055, 0.055, ends=2)
H.sign(s, "chapel", 213.6, 260.6, -78, 0.8, 0.8, 1.5, posts=2)
works(s.flush("Chapel steps"))
lantern(214.8, 264.4, 90); lantern(178.2, 264.2, 90)

# ---------------------------------------------------------------- the lay-by
s = Soup(8)
w = out if out[0][1] < out[-1][1] else out[::-1]
climb(s, line(w, 1.9), 0.66, 0.44, "Dam stone", over=0.06, ch=0.13, deep=1.4)
for q in (w[0], w[len(w) // 2], w[-1]): pier(s, *q, g(*q), 0.62, 0.98)
a = math.degrees(math.atan2(w[-1][1] - w[0][1], w[-1][0] - w[0][0]))
mid = w[len(w) // 2]; pt = lambda t, d: (lambda i: tuple(np.array(w[i]) + np.array(lib.offsets(w)[i]) * d * (-1 if H.within([beside(w, -1)[i]], lay)[0] else 1)))(int(t * (len(w) - 1)))


def telescope(x, y, yaw):
    """The same coin telescope as on the lookout."""
    with s.turn(x, y, g(x, y), yaw):
        s.lathe("Iron", 0, 0, [(0.21, 0), (0.21, 0.04), (0.15, 0.07), (0.075, 0.13), (0.06, 0.3), (0.055, 0.92), (0.085, 0.96), (0.085, 1.0), (0.05, 1.03), (0.05, 1.08)], 12)
        for d in (-1, 1): s.box("Iron", d * 0.15 - 0.012, d * 0.15 + 0.012, -0.035, 0.035, 1.06, 1.36, "")
        s.box("Iron", -0.16, 0.16, -0.04, 0.04, 1.05, 1.08, ""); o_ = [(-0.125, 1.30), (-0.10, 1.24), (0.10, 1.24), (0.125, 1.30), (0.125, 1.42), (0.085, 1.49), (-0.085, 1.49), (-0.125, 1.42)]
        s.prism("Steel", o_, -0.30, 0.24, ends=2); s.picture("hours", (0.128, -0.06, 1.305), (0.128, 0.06, 1.305), (0.128, 0.06, 1.415), (0.128, -0.06, 1.415))
        for d in (-0.052, 0.052): s.tube("Paint dark", [(d, -0.29, 1.37), (d, -0.36, 1.37)], 0.045, 10, caps=True); s.tube("Paint dark", [(d * 0.62, 0.23, 1.37), (d * 0.62, 0.30, 1.37)], 0.026, 8, caps=True)


for t, yaw in ((0.30, 25), (0.68, 10)): telescope(*pt(t, 0.95), yaw)
q = pt(0.5, 1.25)
works(s.flush("Lay-by"))
with at(*q, g(*q), a): works(S.bench(1.8, True, None, 2))
q = pt(0.86, 1.1)
with at(*q, g(*q), a): works(S.bin_cast())
lantern(*pt(0.12, 1.2), a)
s = Soup(9)
H.sign(s, "coast", 231.6, 207.6, 138, 1.5, 0.75, 1.75, posts=2); H.sign(s, "edge", *pt(0.02, -1.6), 40, 0.6, 0.6, 1.5); H.sign(s, "rocks", 184.4, 280.0, 100, 0.6, 0.6, 1.8); H.sign(s, "bend", 262.8, 170.2, 25, 0.6, 0.6, 1.8); H.sign(s, "edge", 277.8, 134.0, 60, 0.6, 0.6, 1.5)
# ---------------------------------------------------------------- crash barriers
for a_ in ((278.7, 112, 251.5, 183.2), (223.0, 211.0, 160.5, 244.2), (167.5, 254.2, 172.6, 261.0), (174.4, 265.0, 183.2, 300)):
    p = rim(*a_); q = beside(p, 0.55); ins = H.within([q[len(q) // 2]], lot)[0]; q = q if ins else beside(p, -0.55)
    H.barrier(s, line(q, 2.6), -1 if ins else 1)
s.flush("Edges")

# ---------------------------------------------------------------- boulders down to the water
n = 0
for i in range(64):
    q = sea[R.randrange(len(sea))]; big = R.uniform(1.6, 4.8) * (0.7 if q[1] < 150 else 1.0)
    H.rock(i, q[0] + R.uniform(-1.0, 4.5) + big * 0.2, q[1] + R.uniform(-1.5, 1.5), R.uniform(-2.6, -1.3) - 0.1 * big + (0.5 if big > 3 else 0), big, math.pi / 2 + R.uniform(-0.6, 0.6), (R.uniform(0.0, 0.8), R.uniform(-0.3, 0.3)), 200, reach=None if big > 3 else 140, flat=R.uniform(0.8, 1.3)); n += 1
h2 = head + head[:1]
for i in range(30):                                                 # at the foot of the headland and on its back
    k = R.randrange(len(head)); t = R.random(); x, y = (h2[k][j] + (h2[k + 1][j] - h2[k][j]) * t for j in (0, 1)); big = R.uniform(1.2, 3.6); x += R.uniform(-1.5, 1.0); y += R.uniform(-1.5, 1.5)
    if abs(y - 262.5) < 3.2 and x < 240 or not H.within([(x, y)], lot)[0]: continue
    H.rock(i + 2, x, y, zat(x, y) - 0.35 * big, big, R.uniform(0, 6.3), (R.uniform(-0.25, 0.25), R.uniform(-0.25, 0.25)), 220, reach=None if big > 2 else 130, flat=R.uniform(0.8, 1.3)); n += 1
ring = line(head + head[:1], 1.0); i = 0
for row, step_, inset, zc in ((0, 4, 1.0, 0.9), (1, 5, 3.0, 3.2)):       # its face: slabs of scanned rock on edge, their broad sides outward
    k = row * 2
    while k < len(ring) - 1:
        x, y = ring[k]; a, c = ring[max(0, k - 2)], ring[min(len(ring) - 1, k + 2)]; d = Vector((c[0] - a[0], c[1] - a[1])).normalized(); o = Vector((d.y, -d.x)); k += step_ + R.randrange(-1, 2)
        if H.within([(x + o.x, y + o.y)], head)[0]: o = -o
        x, y = x - o.x * (inset + R.uniform(-0.5, 0.6)), y - o.y * (inset + R.uniform(-0.5, 0.6))
        big = (R.uniform(5.4, 7.6), R.uniform(4.2, 6.0))[row]
        if x < 240 and abs(y - 262.5) < 1.6 + big * 0.42 or max(abs(x - 243.5) - 7.6, abs(y - 262.5) - 5.6) < big * 0.35 and row: continue
        if row and y < 258 and 225 < x < 256: x, y, big = x, y - 0.8, big * 0.8
        i += 1; H.rock(i, x, y, zc - (1.2 if row and y < 258 and 225 < x < 256 else 0) + R.uniform(-0.5, 0.5), big, math.atan2(o.y, o.x) + math.pi / 2 + R.uniform(-0.35, 0.35), (math.radians(R.uniform(58, 84) if row == 0 else R.uniform(34, 62)), R.uniform(-0.5, 0.5)), 420, flat=R.uniform(1.0, 1.5)); n += 1
for i in range(16):                                                 # and the sides of the cut
    sd = R.choice((-1, 1)); x, y = R.uniform(220.5, 233), 262.5 + sd * R.uniform(3.4, 4.8); big = R.uniform(1.8, 3.4); H.rock(i, x, y, zat(x, y) - 0.5 * big, big, (0 if sd > 0 else math.pi) + R.uniform(-0.5, 0.5), (R.uniform(0.7, 1.2), R.uniform(-0.3, 0.3)), 240, flat=R.uniform(1.0, 1.5)); n += 1
# where a walker's feet are on all this: city/join.py and the bake add it to the city's heights
bx, by = CT.PLAN["bounds"][:2]; jj, ii = np.mgrid[0:CT.HILL.shape[0], 0:CT.HILL.shape[1]]; px, py = bx + (ii + 0.5) * 0.5, by + (jj + 0.5) * 0.5
k = (px > 210) & (px < 275) & (py > 224) & (py < 299); P_ = np.c_[px[k], py[k]]; up = np.maximum(lift(P_), 0)
way = (np.abs(P_[:, 1] - 262.5) < 1.3) & (P_[:, 0] > 217.4) & (P_[:, 0] < 237.2)
up = np.where(way, [zb + (Z - zb) * np.clip((x - x_foot) / (x_top - x_foot) + 0.013, 0, 1) - g(x, y) for x, y in P_], up)
np.savez_compressed(CT.ROOT / "build/city/cliffs/raise.npz", i=ii[k], j=jj[k], z=up.astype(np.float32), way=way)
light("spot", (211.5, 257.0, 0.6), kelvin(3300), 1500, "night", 0.15, aim=(236, 262.5, 8.0), angle=58, blend=1.0, name="Chapel flood")
s = Soup(12); s.box("Ironwork", 211.2, 211.5, 256.8, 257.2, 0.2, 0.55, ""); s.box("Warm bulb", 211.5, 211.51, 256.86, 257.14, 0.28, 0.48, "kfltb"); works(s.flush("Flood"))
print("rocks", n)


# ---------------------------------------------------------------- what the wind has left
def free(x, y, gap=1.0):
    return H.within([(x, y)], lot)[0] and not H.within([(x, y)], lay)[0] and H.far_from([(x, y)], [lay])[0] > gap and min(math.dist((x, y), q) for q in P_chapel) > 1.2 + gap and H.far_from([(x, y)], H.ROADS)[0] > 2.6 + gap and H.far_from([(x, y)], [edge_sea])[0] > 1.0 + gap


trees = []
for _ in range(900):
    x, y = R.uniform(186, 262), R.uniform(206, 298); d = float(lift(np.array([[x, y]]))[0])
    if len(trees) > 25 or not free(x, y, 1.6) or 0.12 < d < 3.0 or H.noise(x, y, 13, 2) < 0.02 or 235 < x < 252.5 and 254 < y < 270 or any(math.dist((x, y), t) < 4.2 for t in trees) or abs(y - 262.5) < 3 and x < 238 or 196 < x < 226 and 247 < y < 273: continue
    trees.append((x, y)); H.pine(x, y, R.uniform(4.2, 7.2) * (0.72 if d > 1 else 1), len(trees), 1.0, wind=math.pi * R.uniform(0.92, 1.12), z=zat(x, y) - 0.1)
n = 0
for _ in range(2600):
    x, y = R.uniform(166, 276), R.uniform(116, 299); q = H.noise(x, y, 11, 6)
    if n > 420 or not free(x, y, 0.2) or R.random() > (1.0 if y < 235 else 0.6): continue
    d = float(lift(np.array([[x, y]]))[0])
    if 0.1 < d and (R.random() < 0.6 or 236.5 < x < 251 and 257 < y < 268 or abs(y - 262.5) < 2 and x < 238): continue
    kind = "gorse" if q > 0.26 and d < 0.1 else "bracken" if q > 0.10 else "long"
    H.clump(x, y, kind, z=zat(x, y) - 0.04, reach=60 if kind == "long" else 95); n += 1

CT._probes()
H.swap(Zinc="Steel", Stucco_red="Dressed stone", Street_bark="Street bark dark", Old_timber="Street timber")
H.report()
e = lambda x, y, up=1.6: (x, y, height(x, y) + G + up)
shot("coast", (268.5, 145, 1.3), (244, 200, 4), 24); shot("coastup", (246, 181, 1.3), (232, 244, 4.5), 24); shot("chapel", e(204, 256), (240, 262, 6.5), 24); shot("layby", e(236, 203.5), (262, 150, 1.5), 24); shot("lighthouse", e(243, 197.5), (268, 40, 6), 24)
shot("road", (178, 254, 2.6), (232, 262, 6), 24); shot("hillroad", (178.5, 290, 5.4), (240, 262, 5), 24); shot("south", (222, 205, 1.3), (243, 258, 6), 28); shot("steps", e(215, 262.5), (243, 262.5, 9), 24); shot("back", (292, 215, 1.2), (246, 256, 5), 28)
shot("above", (225, 130, 70), (228, 225, 0), 24); shot("abovehead", (290, 215, 45), (238, 262, 3), 26); shot("top", (225, 206, 260), (225, 206.1, 0), 34)
import _lamps; _lamps.night()
finish()
