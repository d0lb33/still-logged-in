"""The old gasworks: two gasholders, a retort house along Park Street, the pipes between them, the head of the canal, and waste ground climbing north into the dark.

Holder A (-290, 187), half risen, stands at the end of Cannery Road. Holder B (-236.5, 208) is down: only its iron frame is left standing up. Retort house x -264..-230, y 160.7..177. Gate on Park Street x -281..-272.
The goods line of depot.py goes on along x -352..-343.5 and out of the map. All ground beyond is dark land with nothing to reach."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender")); sys.path.insert(0, str(Path(__file__).resolve().parent))
from _west_kit import *  # noqa: E402,F401,F403
import _west_kit as W  # noqa: E402
import facade as F  # noqa: E402
import street as S  # noqa: E402

b = block("gasworks")
west_mats()
mat("Holder plate", "rusty_metal_sheet", 2.3, (0.082, 0.096, 0.088), (0.25, 0.75), metal=0.15, normal=0.9, coat=0.25, dirt=0.7, wear=0.25, stain=0.75, stain_scale=0.5)
mat("Waste grass", "leafy_grass", 2.4, (0.026, 0.032, 0.013), (0.82, 1.0), normal=1.6, dirt=0.35, stain=0.6, stain_scale=0.12)      # rough: a glossy one mirrors a different box in every square
mat("Holder tank", "green_metal_rust", 2.1, (0.036, 0.058, 0.044), (0.25, 0.8), metal=0.15, normal=1.0, coat=0.25, dirt=0.7, wear=0.25, stain=0.7, stain_scale=0.4)
for q in ("Holder plate", "Holder tank"):
    F._weather(bpy.data.materials[q], 0.7, 0.35)
rng = random.Random(4417)
AX, AY, BX, BY = -290.0, 187.5, -236.5, 208.0
H = lambda x, y: height(x, y) + G

LOT = [(-352, 152.99), (-298.477, 152.99), (-295.71, 156.957), (-292.613, 158.612), (-290, 159), (-290, 160.1), (-224.5, 160.1), (-224.5, 178.5), (-199.5, 178.5), (-199.5, 160.1), (-185.2, 160.1), (-185.2, 236), (-181.965, 236), (-182.28, 236.942), (-183.2, 243.0), (-323.2, 243.0), (-352, 220)]


def under(x, y):
    if y > 228 and x < -204 or x < -324 and y > 206:
        return "Waste grass"
    if -284 < x < -268 or (178 < y < 190 and x > -274) or (x > -204 and y < 243) or (-268 < x < -252 and y > 190):
        return "Wet tar"
    return "Ballast"


land(LOT, under)
s = West("verge"); q = s.rng                                                                          # grass does not stop on a line
for x, y in [(x + q.uniform(-2, 2), 228 + q.uniform(-1.5, .5)) for x in range(-322, -204, 5)] + [(-204 + q.uniform(-1, 1), y) for y in range(230, 243, 4)] + [(-324 + q.uniform(-1, 1), y) for y in range(208, 228, 5)] + [(q.uniform(-200, -188), 243 + q.uniform(-.6, .3)) for _ in range(5)] + [(-338 + q.uniform(-3, 3), q.uniform(160, 206)) for _ in range(9)]:
    n = 11; w = q.uniform(2.4, 4.6); s.add("Waste grass", [(x, y, H(x, y) + .02)] + [(x + w * k * math.cos(a), y + w * .7 * k * math.sin(a), H(x + w * k * math.cos(a), y + w * .7 * k * math.sin(a)) + .012) for a, k in ((i * 2 * math.pi / n, q.uniform(.55, 1.1)) for i in range(n))], [(0, 1 + i, 1 + (i + 1) % n, -1) for i in range(n)])
s.flush("Verge")


# ---------------------------------------------------------------- the gasholders
def lattice(s, h, w0=.95, w1=.55, d0=.62, d1=.40):
    """A lattice standard, its broad side to -Y. Foot at 0."""
    n = round(h / 1.25); P = lambda k, a, c: ((w0 + (w1 - w0) * k) / 2 * a, (d0 + (d1 - d0) * k) / 2 * c, h * k)
    for a in (-1, 1):
        for c in (-1, 1):
            p, q = P(0, a, c), P(1, a, c); s.tube("~green", [p, q], .065, 4)
    with s.near(150):
        for i in range(n):
            k0, k1 = i / n, (i + 1) / n; t = 1 if i % 2 else -1
            for c in (-1, 1):
                s.tube("~green", [P(k0, t, c), P(k1, -t, c)], .032, 3); s.tube("~green", [P(k0, c, t), P(k1, c, -t)], .030, 3)
    for k in (0, .25, .5, .75, 1):
        x, y, z = P(k, 1, 1); s.box("~green", -x - .07, x + .07, -y - .07, y + .07, z - .10, z + .06, "")


def castiron(s, h):
    """Two cast columns one on the other, plinth to ball."""
    a = h * .52
    s.box("Dressed stone", -.62, .62, -.62, .62, -.2, .55, "b"); s.box("~green", -.46, .46, -.46, .46, .55, .72, "b")
    s.lathe("~green", 0, 0, [(.44, .72), (.44, .9), (.33, 1.02), (.30, 1.3), (.235, a - .7), (.30, a - .66), (.27, a - .55), (.40, a - .28), (.40, a - .2)], 12); s.box("~green", -.44, .44, -.44, .44, a - .2, a + .06, "")
    s.lathe("~green", 0, 0, [(.33, a + .06), (.33, a + .2), (.23, a + .32), (.17, h - .6), (.23, h - .56), (.21, h - .46), (.31, h - .22), (.31, h - .15)], 12); s.box("~green", -.33, .33, -.33, .33, h - .15, h + .05, "")
    s.lathe("~green", 0, 0, [(.12, h + .05), (.07, h + .2), (.16, h + .34), (.19, h + .47), (.14, h + .6), (0, h + .68)], 8)


def girder(s, L, h=.95):
    """A lattice girder between two standards, from -L/2 to L/2, its middle at z 0."""
    for z in (-h / 2, h / 2):
        s.box("~green", -L / 2, L / 2, -.11, .11, z - .05, z + .05, "lr")
    n = 6
    for i in range(n):
        a, e = -L / 2 + L * i / n, -L / 2 + L * (i + 1) / n; t = 1 if i % 2 else -1
        s.tube("~green", [(a, 0, -h / 2 * t), (e, 0, h / 2 * t)], .036, 4)
        with s.near(120):
            s.tube("~green", [(a, .03, h / 2 * t), (e, .03, -h / 2 * t)], .030, 3)


def holder(name, cx, cy, R, N, Hf, lifts, colour, kind, levels, seed, seen):
    """R: of the tank. N standards Hf high. lifts: heights the lifts stand out of the one below. seen: bearing the rivets are put on, in radians."""
    g = H(cx, cy) - .02; T = 3.9; n = 64
    s = West(name); r = s.rng
    with s.turn(cx, cy, g):
        lathe = lambda m, prof, k=n: s.lathe(m, 0, 0, prof, k)
        lathe("Dressed stone", [(R + 1.35, -.2), (R + 1.35, .30), (R + 1.28, .36), (R, .36)])
        ring(s, "Holder tank", R, .30, T, n, 3)                                                           # the tank
        lathe("Holder tank", [(R + .02, T - .14), (R + .12, T - .14), (R + .12, T), (R - .10, T), (R - .10, T - .5)])
        lathe("~black", [(R + .12, T - .02), (R + .95, T - .02), (R + .95, T + .03), (R + .12, T + .03)])   # gallery round it
        with s.near(110):
            a = [((R + .92) * math.cos(t), (R + .92) * math.sin(t)) for t in np.arange(48) * 2 * math.pi / 48]
            for z, q in ((T + 1.02, .024), (T + .55, .016)):
                s.tube("~steel", [(x, y, z) for x, y in a], q, 4, closed=True)
            for x, y in a:
                s.tube("~steel", [(x, y, T), (x, y, T + 1.02)], .02, 4)
        z, q = T - .1, R - .42
        s.add("Coal", [(0, 0, T - .22)] + [((R - .08) * math.cos(t), (R - .08) * math.sin(t), T - .22) for t in np.arange(32) * 2 * math.pi / 32], [(0, 1 + i, 1 + (i + 1) % 32, -1) for i in range(32)])     # water, black
        cups = []
        for i, u in enumerate(lifts):                                                                # what has risen
            rows = max(1, round(u / 1.22)); ring(s, colour, q, z - (.3 if u > 2 else .06), z + u, n, 1)      # one tall course: a short one behind the rim below is dropped by the bake
            with s.near(100):
                for j in range(1, rows):
                    band(s, colour, q - .002, z - .3 + (u + .3) * j / rows, .08, .032, n)
                for t in (np.arange(N * 2) + .5) * math.pi / N:                                      # stays up the sides
                    c, e = math.cos(t), math.sin(t); s.tube(colour, [((q + .05) * c, (q + .05) * e, z - .2), ((q + .05) * c, (q + .05) * e, z + u - .1)], .05, 4)
            with s.near(32):                                                                         # rivets, on the side people see
                for j in range(1, rows):
                    zz = z - .3 + (u + .3) * j / rows; v, f = [], []
                    for t in np.arange(seen - 1.1, seen + 1.1, .16 / q):
                        for w in (-.022, .022):
                            c, e = math.cos(t), math.sin(t); k = len(v); p = np.array((c, e, 0)); d = np.array((-e, c, 0)); o = p * (q + .031) + (0, 0, zz + w)
                            v += [o - d * .013, o + (0, 0, -.013), o + d * .013, o + (0, 0, .013), o + p * .011]; f += [(k + l, k + (l + 1) % 4, k + 4, -1) for l in range(4)]
                    s.add(colour, v, f)
            z += u; cups.append((z, q))
            lathe(colour, [(q + .02, z - .42), (q + .22, z - .42), (q + .24, z - .36), (q + .24, z), (q - .1, z + .04)])
            q -= .55
        q += .55; rise = R * .085                                                                    # the crown
        prof = [(q * math.sin(t) / math.sin(.42), rise * (math.cos(t) - math.cos(.42)) / (1 - math.cos(.42))) for t in np.linspace(.42, 0.02, 6)]
        for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
            k = 32; a = np.arange(k) * 2 * math.pi / k
            s.add(colour, [(r0 * math.cos(t), r0 * math.sin(t), z + h0 + .03) for t in a] + [(r1 * math.cos(t), r1 * math.sin(t), z + h1 + .03) for t in a], [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)])
        lathe("~black", [(.7, z + rise - .02), (.7, z + rise + .2), (0, z + rise + .24)], 12); s.tube("~steel", [(.0, .0, z + rise + .2), (0, 0, z + rise + 1.5)], .03, 4)
        with s.near(120):
            a = [((q - .25) * math.cos(t), (q - .25) * math.sin(t)) for t in np.arange(32) * 2 * math.pi / 32]
            s.tube("~steel", [(x, y, z + .98) for x, y in a], .022, 4, closed=True)
            for x, y in a:
                s.tube("~steel", [(x, y, z), (x, y, z + .98)], .018, 3)
        zz = T + .03                                                                                 # one flight up from the ground, then the ladder up a standard
        t = seen - .55; c, e = math.cos(t), math.sin(t)
        with s.turn((R + 1.5) * c, (R + 1.5) * e, 0, math.degrees(t) + 90):
            for q0 in (-.42, .42):
                s.tube("~steel", [(-5.0, -q0 - .1, .1), (0, -q0 - .1, zz)], .06, 4); 
            s.tube("~steel", [(-5.0, -.52, 1.0), (0, -.52, zz + 1.0)], .024, 5); s.box("~steel", -.1, .9, -.6, 1.0, zz - .05, zz, "")
            with s.near(60):
                for i in range(17):
                    k = (i + .5) / 17; s.box("~steel", -5 + 5 * k - .13, -5 + 5 * k + .13, -.50, .32, zz * k - .02, zz * k + .02, "")
                for i in range(6):
                    k = i / 5; s.tube("~steel", [(-5 + 5 * k, -.52, zz * k), (-5 + 5 * k, -.52, zz * k + 1.0)], .018, 4)
    s.flush(name)
    Rf = R + 1.2 if kind == "lattice" else R + .72; chord = 2 * Rf * math.sin(math.pi / N) - (.7 if kind == "lattice" else .5); mid = Rf * math.cos(math.pi / N)
    if kind != "lattice":
        Rf = R + 1.32; chord = 2 * Rf * math.sin(math.pi / N) - .45; mid = Rf * math.cos(math.pi / N)
    for i in range(N):
        t = 2 * math.pi * i / N + math.pi / N
        x, y = cx + Rf * math.cos(t), cy + Rf * math.sin(t)
        stamp(f"{name} standard", (lambda q: lattice(q, Hf)) if kind == "lattice" else (lambda q: castiron(q, Hf)), x, y, g + (.36 if kind == "lattice" else 0), math.degrees(t) + 90)
        t2 = 2 * math.pi * i / N
        for k, z in enumerate(levels):
            stamp(f"{name} girder", lambda q: girder(q, chord), cx + mid * math.cos(t2), cy + mid * math.sin(t2), g + z, math.degrees(t2) + 90)
        if kind == "lattice":
            def ties(q):
                with q.near(120):
                    for a, e in zip([T] + list(levels), levels):
                        for d in (-1, 1):
                            q.tube("~steel", [(-chord / 2 * d, 0, a + .5), (chord / 2 * d, 0, e - .5)], .016, 3)
            stamp(f"{name} ties", ties, cx + mid * math.cos(t2), cy + mid * math.sin(t2), g, math.degrees(t2) + 90)

        def carriage(q, cups=cups):                                                                  # a roller at every cup, running on the standard
            with q.near(120):
                for zc, rc in cups:
                    d = Rf - rc - .35
                    q.prism("~black", [(-.02, zc + .02), (-.02, zc + .5), (-d, zc + .32), (-d, zc + .2)], -.09, .09, "x", ends=2); q.tube("~steel", [(-.08, -d, zc + .26), (.08, -d, zc + .26)], .15, 8, caps=True)
        stamp(f"{name} carriage", carriage, cx + (Rf - .35 - (Rf - cups[0][1] - .35)) * math.cos(t), cy + (Rf - .35 - (Rf - cups[0][1] - .35)) * math.sin(t), g, math.degrees(t) + 90)
    return g


gA = holder("Holder A", AX, AY, 13.4, 16, 25.0, (6.1, 5.4), "Holder plate", "lattice", (13.0, 24.4), 3, -math.pi / 2)
gB = holder("Holder B", BX, BY, 12.6, 14, 18.5, (1.1,), "Holder tank", "cast", (9.5, 18.0), 4, -math.pi / 2 + .5)
s = West("gauge")                                                                                    # how full it is, and its lamp
with s.turn(AX, AY, gA):
    with s.turn(0, 0, 0, 5.8):                                                                       # both follow the curve of the tank
        y = -13.4 - .06; s.pic("gauge", 0, y - .02, .9, .62, 2.6); s.box("~black", -.36, .36, y - .015, y + .08, .85, 3.55, "k"); bulkhead(s, 0, y - .02, 3.62, "tube", .3, .1)
    with s.turn(0, 0, 0, -11.2):
        y = -13.4 - .07; s.pic("danger", 0, y, 1.7, 1.1); s.box("~steel", -.55, .55, y + .004, y + .08, 1.7, 1.7 + 1.1 / UV["danger"][5], "f")
for x, y, z in ((AX, AY - 14.6, gA + 25.2), (AX - 14.6, AY, gA + 25.2), (AX + 14.6, AY, gA + 25.2), (BX, BY - 13.9, gB + 19.2)):
    s.lathe("*red", x, y, [(0, z), (.16, z + .04), (.16, z + .34), (0, z + .42)], 8)
s.flush("Gauge")


# ---------------------------------------------------------------- the retort house
def retort():
    X, Y, L, D, E, RISE = -264.0, 160.75, 34.0, 16.3, 11.6, 4.6
    s = West("retort"); r = s.rng; m, t = "Brick soot", "Dressed stone"
    n, p = 8, L / 8
    glow_ = {1: "amber", 4: "amber", 5: "sodium"}

    def wall(x, y, yaw, w, holes, piers, panes, gable=False):
        with s.turn(x, y, G, yaw):
            s.wall(m, 0, w, 0, E, holes, 0, off=(0, 0, 0))
            if gable:
                s.flat(m, [(0, E), (w, E), (w / 2, E + RISE)], 0, off=(0, 0, 0)); 
                for g in (-1, 1):
                    s.prism(t, [(w / 2 + g * (w / 2 + .25), E - .15), (w / 2 + g * (w / 2 + .25), E + .2), (w / 2, E + RISE + .35), (w / 2, E + RISE - .02)], -.12, .3, "y", ends=2)
                o = [(w / 2 + 1.5 * math.cos(a), E + 1.0 + 1.5 * math.sin(a)) for a in np.arange(20) * math.pi / 10]; i = [(w / 2 + 1.2 * math.cos(a), E + 1.0 + 1.2 * math.sin(a)) for a in np.arange(20) * math.pi / 10]
                s.ring(t, o, i, -.10, .02, out=-.10); s.flat("~black", i, -.03); 
                for k in range(7):
                    q = -1.0 + k / 3; e = math.sqrt(max(.01, 1.2 ** 2 - q * q)); s.box("~brown", w / 2 - e, w / 2 + e, -.075, -.03, E + 1.0 + q - .06, E + 1.0 + q + .06, "k")
            for k, (a, e, z0, z1, ri) in enumerate(holes):
                o = F._outline(a, e, z0, z1, ri); s.reveal(m, o, 0, .34, bottom=z0 > 0); F._voussoirs(s, (a + e) / 2, z1, e - a, ri, "Brick red", .36, .02)
                what = panes[k] if k < len(panes) else None
                if z0 > 0:
                    s.box(t, a - .12, e + .12, -.10, .05, z0 - .16, z0, "k")
                    if what == "brick":
                        s.flat("Brick red", o, .2, off=(0, 0, 0)); continue
                    s.flat("*" + what if what else "=face", o, .33); s.flat("Window glass", o, .27)
                    s.ring("~black", o, F._inset(o, .07), .22, .28)
                    nx, nz = 4, max(3, round((z1 - z0) / .75))
                    for i in range(1, nx):
                        q = a + (e - a) * i / nx; s.box("~black", q - .022, q + .022, .235, .275, z0, F._under(o, q), "ktb")
                    for i in range(1, nz):
                        q = z0 + (z1 - z0) * i / nz
                        if q < z1 - ri * .85:
                            s.box("~black", a, e, .24, .27, q - .018, q + .018, "klr")
                    if not what:                                                                     # panes gone, tin over them
                        with s.near(70):
                            for _ in range(r.randrange(1, 4)):
                                i, j = r.randrange(nx), r.randrange(nz - 1); q, zz = a + (e - a) * i / nx, z0 + (z1 - z0) * j / nz; s.quad("~" + r.choice(("brown", "steel", "grey")), (q + .03, .232, zz + .02), (q + (e - a) / nx - .03, .232, zz + .02), (q + (e - a) / nx - .03, .232, zz + (z1 - z0) / nz - .02), (q + .03, .232, zz + (z1 - z0) / nz - .02))
            for a, e in piers:
                s.box(m, a, e, -.24, 0, 0, E - .75, "kb", off=(0, 0, 0)); s.box(t, a - .06, e + .06, -.32, 0, 0, .7, "kb"); s.prism(t, [(-.28, E - .75), (0, E - .75), (0, E - .35)], a, e, "x", ends=2)
            s.sweep(t, [(0, 0), (w, 0)], [(0, 4.9), (.10, 4.94), (.14, 5.02), (.14, 5.14), (0, 5.2)], caps=False)
            for k in range(3):
                s.box(m, 0, w, -.07 * (k + 1), 0, E - .36 + k * .12, E - .24 + k * .12, "k", off=(0, 0, 0))
    hs, ps = [], [(max(0, i * p - .36), min(L, i * p + .36)) for i in range(n + 1)]
    pn = []
    for i in range(n):
        c = (i + .5) * p; hs += [(c - 1.15, c + 1.15, 1.7, 4.4, .8), (c - 1.2, c + 1.2, 5.9, 10.4, 1.2)]; pn += ["brick" if i in (0, 2, 3, 6) else None, glow_.get(i)]
    wall(X, Y, 0, L, hs, ps, pn)                                                                    # Park Street
    hs = [(i * p + 1.0, i * p + 3.3, 5.9, 10.4, 1.2) for i in range(n)] + [(L / 2 - 6.3, L / 2 - 3.1, 0, 4.0, .5), (L / 2 + 5, L / 2 + 8, 0, 4.0, .5)]
    wall(X + L, Y + D, 180, L, hs, ps, [None, "amber", None, None, "sodium", "amber", None, None])
    big = (D / 2 - 2.6, D / 2 + 2.6, 0, 4.6, 1.0); q3 = [(0, .72), (D / 2 - 3.6, D / 2 - 2.9), (D / 2 + 2.9, D / 2 + 3.6), (D - .72, D)]
    wall(X, Y + D, -90, D, [big, (1.3, 3.6, 5.9, 10.4, 1.2), (D / 2 - 1.2, D / 2 + 1.2, 5.9, 10.4, 1.2), (D - 3.6, D - 1.3, 5.9, 10.4, 1.2)], q3, [None, None, "amber", None], True)
    wall(X + L, Y, 90, D, [(1.3, 3.6, 5.9, 10.4, 1.2), (D / 2 - 1.2, D / 2 + 1.2, 5.9, 10.4, 1.2), (D - 3.6, D - 1.3, 5.9, 10.4, 1.2), (1.3, 3.6, 1.7, 4.4, .8), (D - 3.6, D - 1.3, 1.7, 4.4, .8)], q3, [None, None, "sodium", "brick", None], True)
    # roof: slate, a long louvred lantern, tin patches
    with s.turn(X, Y, G):
        k = RISE / (D / 2); o = .45; e0 = E + .12 - o * k; T = E + .12 + RISE
        for y0, y1 in ((-o, D / 2), (D + o, D / 2)):
            q = [(-.1, y0, e0), (L + .1, y0, e0), (L + .1, y1, T), (-.1, y1, T)]; s.add("Slate", q if y0 < y1 else [q[1], q[0], q[3], q[2]], ((0, 1, 2, 3),), off=(0, 0, 0))
            s.box("Ironwork", -.1, L + .1, min(y0, y0 + math.copysign(.16, y0 - y1)), max(y0, y0 + math.copysign(.16, y0 - y1)), e0 - .1, e0 + .06, "")
        c = D / 2
        for g in (-1, 1):
            q = [(3, c + g * 2.0, T - 2.0 * k - .1), (L - 3, c + g * 2.0, T - 2.0 * k - .1), (L - 3, c + g * 2.0, T + 1.3), (3, c + g * 2.0, T + 1.3)]; s.grid("~brown", *(q if g < 0 else [q[1], q[0], q[3], q[2]]))
            for i in range(5):
                z = T - .75 + i * .4; q = [(3, c + g * 2.02, z + .14), (L - 3, c + g * 2.02, z + .14), (L - 3, c + g * 2.26, z), (3, c + g * 2.26, z)]; s.add("~black", q if g < 0 else [q[1], q[0], q[3], q[2]], ((0, 1, 2, 3),)); s.add("~black", (q if g > 0 else [q[1], q[0], q[3], q[2]]), ((0, 1, 2, 3),))
            q = [(2.6, c + g * 2.7, T + 1.0), (L - 2.6, c + g * 2.7, T + 1.0), (L - 2.6, c, T + 2.4), (2.6, c, T + 2.4)]; s.add("Corrugated", q if g < 0 else [q[1], q[0], q[3], q[2]], ((0, 1, 2, 3),), off=(0, 0, 0)); s.add("Corrugated", q if g > 0 else [q[1], q[0], q[3], q[2]], ((0, 1, 2, 3),), off=(0, 0, 0))
        for x in (3, L - 3):
            s.prism("~brown", [(c - 2.0, T - 1.6), (c + 2.0, T - 1.6), (c + 2.0, T + 1.3), (c, T + 2.35), (c - 2.0, T + 1.3)], x - .05, x + .05, "x", ends=2)
        for x in (.5, L / 2, L - .5):
            F.downpipe(s, x, .3, e0 - .1, -.24, "Ironwork", .07, True)
    # what is behind the great door: the front of the ovens, one of them still in. A room 7 m deep
    with s.turn(X, Y + D, G, -90):
        a, e, d = D / 2 - 4.2, D / 2 + 4.2, 6.6
        s.quad("Concrete", (a, .3, .02), (e, .3, .02), (e, d, .02), (a, d, .02)); s.flat("Brick red", [(a, 0), (e, 0), (e, 6), (a, 6)], d, off=(0, 0, 0)); s.quad(m, (a, d, 0), (a, .34, 0), (a, .34, 6), (a, d, 6)); s.quad(m, (e, .34, 0), (e, d, 0), (e, d, 6), (e, .34, 6)); s.quad("~black", (a, d, 6), (e, d, 6), (e, .34, 6), (a, .34, 6))
        for x0, x1, z0, z1 in ((a, D / 2 - 2.6, 0, 6), (D / 2 + 2.6, e, 0, 6), (D / 2 - 2.6, D / 2 + 2.6, 4.6, 6)):
            s.quad(m, (x1, .35, z0), (x0, .35, z0), (x0, .35, z1), (x1, .35, z1))
        for i, x in enumerate((-2.7, 0, 2.7)):                                                       # three settings, their iron doors
            x += D / 2; s.box("Ironwork", x - 1.05, x + 1.05, d - .14, d, .3, 4.4, "kb")
            for j, z in enumerate((.95, 2.15, 3.35)):
                for g in (-.5, .5):
                    hot = (i, j) in ((1, 0), (1, 1)) ; o = [(x + g + .34 * math.cos(q), z + .28 * math.sin(q)) for q in np.arange(12) * math.pi / 6]
                    s.ring("Ironwork", o, F._inset(o, .06), d - .30, d - .14, out=d - .30); s.flat("*red" if hot and g < 0 else "Ironwork", F._inset(o, .05), d - .22 if not hot or g > 0 else d - .16)
                    if hot and g < 0:
                        s.flat("*amber", [(q[0], q[1] - .05) for q in F._inset(o, .16)], d - .165)
                    s.tube("Ironwork", [(x + g + .1, d - .30, z + .3), (x + g + .1, d - .42, z + .55), (x + g + .1, d - .42, 4.7)], .07, 6)
            s.tube("Ironwork", [(x - 1.3, d - .45, 4.85), (x + 1.3, d - .45, 4.85)], .24, 8)
        heap(s, "Coal", (a + .3, D / 2 - 2.0), (3.6, 6.0), .02, 1.1, r, 9, 5)
        s.tube("Old timber", [(D / 2 + 2.9, 5.9, 0), (D / 2 + 3.2, 6.35, 1.5)], .02, 4); s.box("~steel", D / 2 + 2.72, D / 2 + 3.02, 5.75, 5.9, 0, .32, "")
        s.box("~black", D / 2 + 1.3, D / 2 + 2.5, 3.2, 4.3, .35, .95, "b"); s.box("~brown", D / 2 + 1.25, D / 2 + 2.55, 3.15, 4.35, .95, 1.0, ""); s.tube("~steel", [(D / 2 + 1.3, 3.3, .9), (D / 2 + .5, 3.0, 1.0)], .025, 4)
        for x in (1.55, 2.25):
            s.wheel(D / 2 + x, 3.12, .22, .22, .08, "Ironwork", 1, 10)
        for g in (-1, 1):                                                                            # the doors, folded back against the wall
            x0, x1 = (D / 2 - 2.6 - 2.55, D / 2 - 2.62) if g < 0 else (D / 2 + 2.62, D / 2 + 5.15)
            for i in range(9):
                q0, q1 = x0 + (x1 - x0) * i / 9, x0 + (x1 - x0) * (i + 1) / 9; s.box("~green", q0 + .008, q1 - .008, -.46, -.40, .08, 3.55 + .95 * math.sin(math.pi / 2 * ((i + .5) / 9 if g < 0 else 1 - (i + .5) / 9)), "")
            for z in (.6, 1.9, 3.1):
                s.box("Ironwork", x0, x1, -.49, -.46, z, z + .10, "k")
    s.flush("Retort house")
    light("point", (X + 5.3, Y + D / 2 + .5, G + 1.6), (1.0, .33, .06), 2200, "night", .5, name="Furnace"); light("area", (X + 1.0, Y + D / 2, G + 3.6), (1.0, .42, .12), 900, "night", 3.0, aim=(X - 8, Y + D / 2, 0), size_y=2.4, name="Furnace mouth")
    light("point", (X - .7, Y + 2.2, G + 5.0), SODIUM_, 500, "night", .1, name="Door lamp")
    s = West("retlamp")
    for k in (1, 4, 7):                                                                              # on Park Street
        with s.turn(X + k * L / 8, Y - .24, G):
            s.tube("Ironwork", [(0, .02, 5.6), (0, -.5, 5.75), (0, -.72, 5.6)], .025, 5); s.lathe("~green", 0, -.72, [(.24, 5.34), (.2, 5.44), (.06, 5.58), (0, 5.6)], 10); s.lathe("*sodium", 0, -.72, [(0, 5.28), (.12, 5.32), (.12, 5.38)], 8)
        light("spot", (X + k * L / 8, Y - .96, G + 5.27), SODIUM_, 1500, "night", .1, aim=(X + k * L / 8, Y - 1.3, 0), angle=150, blend=.7, name="Wall lamp")
    with s.turn(X, Y + 2.2, G, -90):
        bulkhead(s, 0, -.02, 4.9, "sodium", .34, .18)
    s.flush("Lamp on the wall")


retort()


def stack(x, y, h=39.0, r0=1.95, r1=1.15):
    """The chimney: square foot, eight sides above, iron hoops, a corbelled head."""
    s = West("stack")
    with s.turn(x, y, H(x, y), 0):
        s.box("Brick soot", -2.5, 2.5, -2.5, 2.5, 0, 6.2, "b", off=(0, 0, 0)); s.box("Dressed stone", -2.65, 2.65, -2.65, 2.65, 0, .8, "b"); s.sweep("Dressed stone", [(-2.5, -2.5), (2.5, -2.5), (2.5, 2.5), (-2.5, 2.5)], [(0, 6.0), (.12, 6.05), (.2, 6.2), (.2, 6.4), (-.4, 6.9)], closed=True)
        n = 12; k = 12; z = np.linspace(6.6, h - 2.2, k + 1); R = lambda q: r0 + (r1 - r0) * (q - 6.6) / (h - 8.8); a = (np.arange(n) + .5) * 2 * math.pi / n
        v = [(R(q) * math.cos(t), R(q) * math.sin(t), q) for q in z for t in a]; c = 2 * math.pi * r0 / 2.0
        s.add("Brick soot", v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(k) for i in range(n)], off=(0, 0, 0))
        s.lathe("Brick soot", 0, 0, [(r1, h - 2.2), (r1 + .12, h - 2.1), (r1 + .12, h - 1.8), (r1 + .26, h - 1.7), (r1 + .26, h - 1.2), (r1 + .4, h - 1.1), (r1 + .4, h - .5)], n); s.lathe("Dressed stone", 0, 0, [(r1 + .42, h - .5), (r1 + .48, h - .4), (r1 + .3, h), (r1 - .3, h), (r1 - .3, h - 2)], n)
        with s.near(170):
            for q in np.arange(9, h - 3, 3.1):
                s.lathe("Ironwork", 0, 0, [(R(q) + .0, q - .07), (R(q) + .05, q - .07), (R(q) + .05, q + .07), (R(q), q + .07)], n)
        s.pic("danger", 0, -2.52, 1.5, 1.0); s.box("Ironwork", 1.0, 1.9, -2.56, -2.5, .8, 2.2, "k")
        with s.near(110):
            for q in (-.2, .2):
                s.tube("~steel", [(q, -2.62, 2.6), (q, -2.62, 6.9), (q, -R(7.5) - .16, 7.6), (q, -R(h - 3) - .16, h - 3)], .02, 3)
            for i in range(int((h - 6) / .6)):
                q = 7.6 + i * .6
                if q < h - 3:
                    s.box("~steel", -.2, .2, -R(q) - .17, -R(q) - .145, q, q + .025, "")
    s.flush("Stack")


stack(-269.0, 183.5)


# ---------------------------------------------------------------- scrubbers, condenser, purifiers, pipes
def tower(s, h=12.5, r=1.45):
    s.lathe("Dressed stone", 0, 0, [(r + .4, -.3), (r + .4, .35), (r, .4)], 20); ring(s, "~brown", r, .4, h, 20, 9, .02)
    s.lathe("~brown", 0, 0, [(r + .1, h - .1), (r + .1, h + .05), (r, h + .1), (r * .6, h + .5), (.25, h + .75), (.25, h + 1.1), (0, h + 1.15)], 20)
    with s.near(90):
        for j in range(1, 9):
            band(s, "~brown", r + .02, .4 + (h - .4) * j / 9, .10, .03, 20)
        for z in (h * .5, h - .4):
            s.lathe("~black", 0, 0, [(r, z), (r + .8, z), (r + .8, z + .05), (r, z + .05)], 20); a = [((r + .77) * math.cos(t), (r + .77) * math.sin(t)) for t in np.arange(12) * math.pi / 6]
            s.tube("~yellow", [(x, y, z + 1.05) for x, y in a], .022, 4, closed=True)
            for x, y in a:
                s.tube("~yellow", [(x, y, z), (x, y, z + 1.05)], .018, 3)
    with s.near(60):
        for q in (-.22, .22):
            s.tube("~steel", [(q, -r - .16, .3), (q, -r - .16, h + .7)], .02, 4)
        for i in range(int(h / .33)):
            s.box("~steel", -.22, .22, -r - .17, -r - .15, .5 + i * .33, .52 + i * .33, "")


for i, (x, y) in enumerate(((-259.0, 190.5), (-254.2, 190.8), (-249.6, 190.3))):
    stamp("Scrubber", tower, x, y, H(x, y), (180, 150, 200)[i])


def plant():
    s = West("plant"); r = s.rng
    # condenser: a harp of tall pipes over an iron box
    with s.turn(-256.0, 183.6, G):
        s.box("Dressed stone", -4.3, 4.3, -.9, .9, -.1, .3, "b"); s.box("~black", -4.1, 4.1, -.7, .7, .3, 1.0, "b")
        for i in range(8):
            for y in (-.38, .38):
                x = -3.6 + i * 1.03; s.tube("~grey", [(x, y, 1.0), (x, y, 7.3)], .17, 8)
                with s.near(80):
                    for z in (1.04, 4.1, 7.0):
                        s.tube("~grey", [(x, y, z - .04), (x, y, z + .04)], .24, 8, caps=True)
        for i in range(7):
            x = -3.6 + i * 1.03
            if i % 2 == 0:
                for y in (-.38, .38):
                    s.tube("~grey", rounded([(x, y, 7.25), (x, y, 7.9), (x + 1.03, y, 7.9), (x + 1.03, y, 7.25)], .4, 3), .17, 8)
        s.box("~black", -4.2, 4.2, -.06, .06, 4.4, 4.56, "")
    # the mains: from the retort house over the yard to the towers, then to both holders
    P = 5.6
    pipe(s, [(-255.0, 176.6, P + G), (-255.0, 182.2, P + G), (-255, 182.2, 1.6), (-255, 182.9, 1.3)], .30)
    pipe(s, [(-259.0, 189.2, 3.0), (-259.0, 186.7, 3.0), (-259.0, 186.7, 6.3), (-269.5, 186.7, 6.3), (-272.0, 187.5, 6.3), (-274.6, 187.5, 6.3), (-274.6, 187.5, .9), (-276.2, 187.5, .9)], .38)
    pipe(s, [(-249.6, 191.9, 3.2), (-249.6, 196.6, 3.2), (-247.6, 198.6, 3.2), (-247.6, 198.6, .8), (-246.4, 199.6, .8)], .34)
    pipe(s, [(-254.2, 189.2, 9.4), (-254.2, 186.2, 9.4), (-259.0, 186.2, 9.4), (-259.0, 189.0, 9.4)], .24); pipe(s, [(-254.2, 189.2, 2.0), (-254.2, 187.9, 2.0), (-249.6, 187.9, 2.0), (-249.6, 188.9, 2.0)], .24)
    pipe(s, [(-243.0, 187.0, 5.9), (-228.5, 187.0, 5.9), (-219.5, 187.0, 5.9), (-219.5, 187.0, 1.0)], .30); pipe(s, [(-249.6, 188.9, 5.9), (-249.6, 187.0, 5.9), (-243.0, 187.0, 5.9)], .30)
    pipe(s, [(-243.0, 187.62, 5.8), (-221.0, 187.62, 5.8)], .12, "~yellow", 4.5, 7)
    for x, y, along in ((-264.2, 186.7, 0), (-269.4, 186.7, 0), (-243.5, 187.2, 0), (-237.5, 187.2, 0), (-231.5, 187.2, 0), (-225.5, 187.2, 0)):   # trestles
        z = 6.3 - .40 if y < 187 else 5.9 - .32
        for q in (-.75, .75):
            s.ibeam("~green", (x, y + q * 1.3, .05), (x, y + q * .7, z), .18, .16); s.box("Concrete", x - .3, x + .3, y + q * 1.3 - .3, y + q * 1.3 + .3, 0, .4, "b")
        s.ibeam("~green", (x, y - .85, z - .08), (x, y + .85, z - .08), .16, .14)
        with s.near(100):
            s.tube("~green", [(x, y - .95, .6), (x, y + .6, z - .4)], .03, 4); s.tube("~green", [(x, y + .95, .6), (x, y - .6, z - .4)], .03, 4)
    valve(s, -274.6, 186.7, 2.1); s.tube("~grey", [(-274.6, 187.2, 1.4), (-274.6, 186.6, 1.4)], .2, 8, caps=True); valve(s, -247.6, 197.7, 1.9, .3, "~yellow"); s.tube("~grey", [(-247.6, 198.3, 1.2), (-247.6, 197.5, 1.2)], .17, 8, caps=True); valve(s, -219.5, 186.0, 1.8, .34); s.tube("~grey", [(-219.5, 186.8, 1.1), (-219.5, 185.6, 1.1)], .19, 10, caps=True); s.tube("~grey", [(-219.5, 185.62, 1.1), (-219.5, 185.54, 1.1)], .29, 10, caps=True); s.box("Concrete", -219.85, -219.15, 186.65, 187.35, .05, .72, "b")
    # purifiers: four iron boxes with lids, the gantry that lifted them
    for i, (x, y) in enumerate(((-219.6, 190.95), (-211.6, 190.95), (-219.6, 198.6), (-211.6, 198.6))):
        with s.turn(x, y, H(x, y)):
            for a in (-3.0, 0, 3.0):
                s.box("Brick soot", a - .25, a + .25, -3.0, 3.0, -.1, .7, "b", off=(0, 0, 0))
            s.box("~olive", -3.3, 3.3, -3.3, 3.3, .7, .82, ""); 
            for (ax, ay, yaw) in ((-3.2, -3.2, 0), (3.2, -3.2, 90), (3.2, 3.2, 180), (-3.2, 3.2, -90)):
                with s.turn(ax, ay, 0, yaw):
                    s.grid("~olive", (0, 0, .82), (6.4, 0, .82), (6.4, 0, 2.3), (0, 0, 2.3))
                    with s.near(80):
                        for k in range(8):
                            s.box("~olive", k * 6.4 / 7 - .03, k * 6.4 / 7 + .03, -.08, 0, .82, 2.3, "k")
                    s.box("~black", -.1, 6.5, -.12, .1, 2.26, 2.40, "")
            z = 2.35 if i != 2 else 2.35
            if i != 2:                                                                              # one has lost its lid
                q = [(-3.1, -3.1, z), (3.1, -3.1, z), (3.1, 3.1, z), (-3.1, 3.1, z), (0, 0, z + .75)]
                for a, c in ((0, 1), (1, 2), (2, 3), (3, 0)):
                    s.add("~brown", [q[a], q[c], q[4]], ((0, 1, 2, -1),))
                s.tube("Ironwork", [(0, 0, z + .7), (0, 0, z + 1.1)], .05, 5)
            else:
                s.quad("Ballast", (-3.1, -3.1, 1.5), (3.1, -3.1, 1.5), (3.1, 3.1, 1.5), (-3.1, 3.1, 1.5))
    for x in (-224.6, -206.8):
        for y in (186.4, 194.0, 201.6):
            z = H(x, y); s.ibeam("~green", (x, y, z), (x, y, z + 6.2), .3, .26); s.box("Concrete", x - .35, x + .35, y - .35, y + .35, z - .1, z + .3, "b")
        s.ibeam("~green", (x, 184.6, G + 6.4), (x, 203.4, G + 6.4), .42, .24)
    for y in (195.2, 196.2):
        s.ibeam("~yellow", (-225.2, y, G + 6.95), (-206.2, y, G + 6.95), .5, .2)
    s.box("~yellow", -217.2, -215.4, 195.0, 196.4, G + 7.2, G + 7.8, ""); s.tube("~black", [(-216.3, 195.7, G + 7.2), (-216.3, 195.7, G + 3.6)], .02, 4); s.box("~yellow", -216.55, -216.05, 195.55, 195.85, G + 3.1, G + 3.6, "")
    # lamp brackets on the pipe bridge
    for x in (-264.2, -237.5):
        reeded(s, x, 186.0 if x < -260 else 186.55, 5.35, 1.3, "tube")
    # tar still: a boiler on brick legs
    with s.turn(-242.2, 181.8, G, 0):
        for x in (-2.0, 2.0):
            s.box("Brick soot", x - .35, x + .35, -1.0, 1.0, -.1, 1.1, "b", off=(0, 0, 0))
        n = 18; a = np.arange(n) * 2 * math.pi / n; pr = [(-3.4, .02), (-3.35, .7), (-3.1, 1.2), (-2.8, 1.35)] + [(q, 1.35) for q in np.linspace(-1.8, 1.8, 4)] + [(2.8, 1.35), (3.1, 1.2), (3.35, .7), (3.4, .02)]
        s.add("~black", [(q, w * math.cos(t), 2.3 + w * math.sin(t)) for q, w in pr for t in a], [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n)[::-1] for j in range(len(pr) - 1) for i in range(n)])
        s.lathe("~black", 1.0, 0, [(.5, 3.55), (.5, 4.0), (.4, 4.1), (0, 4.12)], 12); s.pic("n7", -.6, -1.372, 2.05, .6)
    s.flush("Plant")


plant()
light("area", (-264.2, 186.0, G + 5.1), COLD, 260, "night", 1.3, aim=(-264.2, 186.0, 0), size_y=.2, name="Pipe lamp"); light("area", (-237.5, 186.55, G + 5.1), COLD, 260, "night", 1.3, aim=(-237.5, 186.55, 0), size_y=.2, name="Pipe lamp")


def exhauster():
    """A small engine house, its tall windows lit: the only thing here that still runs."""
    X, Y, w, d, h = -262.4, 197.4, 9.0, 6.4, 5.2
    s = West("engine"); g = H(X + 4, Y + 3)
    with s.turn(X, Y, g):
        for (x, y, yaw, L), hs in (((0, 0, 0, w), [(1.1, 2.6, 1.1, 4.1, .75), (3.75, 5.25, 0, 3.6, .75), (6.4, 7.9, 1.1, 4.1, .75)]), ((w, 0, 90, d), [(1.0, 2.5, 1.1, 4.1, .75), (3.9, 5.4, 1.1, 4.1, .75)]), ((w, d, 180, w), []), ((0, d, -90, d), [(1.0, 2.5, 1.1, 4.1, .75), (3.9, 5.4, 1.1, 4.1, .75)])):
            with s.turn(x, y, 0, yaw):
                s.wall("Brick red", 0, L, 0, h, hs, off=(0, 0, 0)); s.box("Dressed stone", -.04, L + .04, -.06, 0, 0, .5, "k") if yaw else [s.box("Dressed stone", a, e, -.06, 0, 0, .5, "k") for a, e in ((-.04, 3.7), (5.3, L + .04))]
                for a, e, z0, z1, ri in hs:
                    o = F._outline(a, e, z0, z1, ri); s.reveal("Brick red", o, 0, .25, bottom=z0 > 0); F._voussoirs(s, (a + e) / 2, z1, e - a, ri, "Dressed stone", .3, .04)
                    if z0:
                        s.pane((a + e) / 2, .75, z0 - .5, 3.4, z1 - z0 + 1.0, "office", 1.5, None, .55, 5.0); s.flat("Window glass", o, .2); s.ring("~cream", o, F._inset(o, .06), .16, .22); s.box("Dressed stone", a - .1, e + .1, -.1, .05, z0 - .14, z0, "k")
                        for q in (a + .5, a + 1.0):
                            s.box("~cream", q - .02, q + .02, .17, .21, z0, F._under(o, q), "ktb")
                        for q in (.75, 1.5, 2.2):
                            s.box("~cream", a, e, .175, .205, z0 + q - .02, z0 + q + .02, "klr")
                    else:
                        s.flat("~burgundy", o, .22)
                        for q in (a + .02, a + .73, e - .14):
                            s.box("~burgundy", q, q + .12, .18, .22, 0, 2.8, "k")
                        for z in (.05, 1.3, 2.7):
                            s.box("~burgundy", a, e, .185, .22, z, z + .14, "k")
        s.sweep("Dressed stone", [(0, 0), (w, 0), (w, d), (0, d)], [(-.3, h), (.12, h), (.2, h + .12), (.2, h + .28), (-.3, h + .28)], closed=True)
        for x0, x1, y0, y1 in ((-.2, w + .2, -.2, d / 2), (w + .2, -.2, d + .2, d / 2)):
            s.add("Slate", [(x0, y0, h + .28), (x1, y0, h + .28), (x1 - math.copysign(2.4, x1 - x0), y1, h + 2.4), (x0 + math.copysign(2.4, x1 - x0), y1, h + 2.4)], ((0, 1, 2, 3),), off=(0, 0, 0))
        for x0, x1, y0, y1 in ((w + .2, w - 2.2, -.2, d + .2), (-.2, 2.2, d + .2, -.2)):
            s.add("Slate", [(x0, y0, h + .28), (x0, y1, h + .28), (x1, d / 2, h + 2.4)], ((0, 1, 2, -1),), off=(0, 0, 0))
        s.lathe("~teal", w / 2, d / 2, [(.5, h + 2.2), (.5, h + 2.9), (.7, h + 2.95), (.1, h + 3.5), (.05, h + 4.1), (0, h + 4.15)], 8); s.pic("noadmit", 5.75, -.01, 1.45, .5)
        bulkhead(s, 4.5, 0, 3.95, "sodium", .26, .14)
    s.flush("Engine house")
    light("area", (X + 1.85, Y - .35, g + 2.6), kelvin(2800), 120, "night", 1.3, aim=(X + 1.85, Y - 4, 0), size_y=2.6, name="Engine window"); light("area", (X + 7.15, Y - .35, g + 2.6), kelvin(2800), 120, "night", 1.3, aim=(X + 7.15, Y - 4, 0), size_y=2.6, name="Engine window"); light("area", (X + w + .35, Y + 3.2, g + 2.6), kelvin(2800), 120, "night", 3.6, aim=(X + w + 4, Y + 3.2, 0), size_y=2.4, name="Engine window"); light("area", (X - .35, Y + 3.2, g + 2.6), kelvin(2800), 120, "night", 3.6, aim=(X - 4, Y + 3.2, 0), size_y=2.4, name="Engine window")
    light("point", (X + 4.5, Y - .5, g + 4.0), SODIUM_, 300, "night", .1, name="Engine lamp")


exhauster()


def coke():
    """The heap, and the bucket elevator that built it, its boom still up."""
    s = West("coke"); r = s.rng; cx, cy = -274.0, 221.0; g = H(cx, cy); n, k = 22, 7
    v = [(cx, cy, g + 6.2)]
    for j in range(1, k + 1):
        for i in range(n):
            t = 2 * math.pi * i / n; q = j / k; w = 1 + .22 * math.sin(t * 2 + 1) + .1 * math.sin(t * 5); x, y = cx + 9.5 * q * w * math.cos(t), cy + 7.4 * q * w * math.sin(t)
            v.append((x, y, H(x, y) - .1 + 6.3 * (1 - q) ** 1.06 * r.uniform(.9, 1.08) + (.0 if j == k else r.uniform(0, .25))))
    s.add("Coal", v, [(0, 1 + i, 1 + (i + 1) % n, -1) for i in range(n)] + [(1 + (j - 1) * n + i, 1 + j * n + i, 1 + j * n + (i + 1) % n, 1 + (j - 1) * n + (i + 1) % n) for j in range(1, k) for i in range(n)])
    a, e = Vector((-262.6, 210.4, g + 1.2)), Vector((-273.0, 220.2, g + 9.4)); d = (e - a).normalized(); o = Vector((-d.y, d.x, 0)).normalized() * .62
    for q in (o, -o):
        for z in (0, .9):
            s.tube("~yellow", [tuple(a + q + Vector((0, 0, z))), tuple(e + q + Vector((0, 0, z)))], .06, 4)
        for i in range(12):
            p0, p1 = a.lerp(e, i / 12), a.lerp(e, (i + 1) / 12); s.tube("~yellow", [tuple(p0 + q), tuple(p1 + q + Vector((0, 0, .9)))], .03, 3); s.tube("~yellow", [tuple(p1 + q), tuple(p1 + q + Vector((0, 0, .9)))], .03, 3)
    p = [tuple(a + o * .8 + Vector((0, 0, .5))), tuple(a - o * .8 + Vector((0, 0, .5))), tuple(e - o * .8 + Vector((0, 0, .5))), tuple(e + o * .8 + Vector((0, 0, .5)))]; s.quad("Street rubber", *p[::-1]); s.quad("Street rubber", *[(x, y, z - .05) for x, y, z in p])
    c = a.lerp(e, .62)
    for q in (o * 1.7, -o * 1.7):
        s.ibeam("~yellow", (c.x + q.x, c.y + q.y, H(c.x, c.y)), (c.x + q.x * .55, c.y + q.y * .55, c.z), .18, .14)
    s.box("~yellow", a.x - 1.0, a.x + 1.0, a.y - 1.0, a.y + 1.0, g + .5, g + 1.9, "b")
    for x in (-.8, .8):
        for y in (-.8, .8):
            s.tube("Street rubber", [(a.x + x - .12, a.y + y, g + .38), (a.x + x + .12, a.y + y, g + .38)], .38, 12, caps=True)
    s.flush("Coke")


coke()


# ---------------------------------------------------------------- the wall on Park Street and its gate
def street_wall():
    s = West("pwall")

    def run(a, e, h, sign=None):
        a, e = Vector(a), Vector(e); L = (e - a).length
        with s.turn(a.x, a.y, G, math.degrees(math.atan2(e.y - a.y, e.x - a.x))):
            F.wall_strip(s, L, h, "Brick soot", y=0, glass_=True)
            if sign:
                s.box("~black", sign[1] - sign[2] / 2 - .06, sign[1] + sign[2] / 2 + .06, -.10, 0, sign[3] - .06, sign[3] + sign[2] / UV[sign[0]][5] + .06, "k"); s.pic(sign[0], sign[1], -.105, sign[3], sign[2])
    run((-298.55, 153.15), (-295.55, 157.25), 3.5); run((-295.55, 157.25), (-292.5, 158.95), 3.5); run((-292.5, 158.95), (-289.9, 160.5), 3.5); run((-289.9, 160.5), (-281.7, 160.5), 3.5); run((-271.3, 160.5), (-264.0, 160.5), 3.5)
    run((-230.0, 160.5), (-224.75, 160.5), 3.5)
    for x in (-281.4, -271.6):                                                                      # gate piers
        s.box("Brick soot", x - .55, x + .55, 160.35, 161.45, G - .1, 4.6, "b", off=(0, 0, 0)); s.box("Dressed stone", x - .68, x + .68, 160.22, 161.58, 4.6, 4.86, ""); s.box("Dressed stone", x - .62, x + .62, 160.28, 161.52, G, .9, "b"); s.lathe("Dressed stone", x, 160.9, [(.5, 4.86), (.42, 5.0), (.2, 5.08), (.2, 5.2), (.36, 5.36), (.42, 5.6), (.3, 5.86), (0, 5.96)], 12)
    # an iron overthrow with the company's name, a lamp in the middle
    s.tube("~green", [(-281.4 + 9.8 * k / 14, 160.9, 5.5 + 1.5 * math.sin(math.pi * k / 14)) for k in range(15)], .05, 5); s.tube("~green", [(-281.4 + 9.8 * k / 14, 160.9, 4.9 + 1.2 * math.sin(math.pi * k / 14)) for k in range(15)], .05, 5)
    s.pic("gasco", -276.5, 160.84, 5.95, 5.6, .72); s.box("~black", -279.35, -273.65, 160.85, 160.93, 5.9, 6.72, ""); s.lathe("*warm", -276.5, 160.6, [(0, 5.5), (.13, 5.55), (.16, 5.85), (0, 5.9)], 8); s.tube("~green", [(-276.5, 160.9, 6.0), (-276.5, 160.6, 5.95)], .02, 4)
    for hinge, sg, op in ((-280.85, 1, 74), (-272.15, -1, 8)):                                      # one leaf open, one nearly shut
        with s.turn(hinge, 161.0, G, op if sg > 0 else 180 - op):
            w = 4.25
            for z in (.12, 1.2, 2.9):
                s.box("~green", 0, w, -.035, .035, z, z + .09, "")
            for x in (0, w - .09):
                s.box("~green", x, x + .09, -.045, .045, .06, 3.15, "")
            s.grid("~green", (.09, -.005, .2), (w - .09, -.005, .2), (w - .09, -.005, 1.2), (.09, -.005, 1.2)); s.grid("~green", (w - .09, .005, .2), (.09, .005, .2), (.09, .005, 1.2), (w - .09, .005, 1.2))
            for i in range(1, 22):
                x = w * i / 22; s.box("~green", x - .012, x + .012, -.012, .012, 1.29, 3.35 + .28 * math.sin(math.pi * x / w), "b")
            s.tube("~green", [(.05, 0, 2.9), (w - .05, 0, 1.25)], .03, 4)
    s.pic("noadmit", -283.6, 160.38, 1.6, .7)
    s.flush("Street wall")
    light("point", (-276.5, 160.2, 5.7), kelvin(2700), 700, "night", .1, name="Gate lantern")


street_wall()


# ---------------------------------------------------------------- the head of the canal
def basin():
    """Stone walls in the water, a worn lock gate that has not swung since the boats stopped, its paddle still leaking."""
    s = West("basin"); r = s.rng; Y = 176.0; g = G
    def quay(a, e, yaw, L):
        with s.turn(a, e, 0, yaw):
            s.wall("Dressed stone", 0, L, -3.0, g - .30, [], 0, off=(0, 0, 0)); s.box("Granite kerb", 0, L, -.10, .55, g - .30, g + .02, "b", off=(0, 0, 0))
            with s.near(60):
                k = 1.2
                while k < L - .5:
                    s.box("Brick soot", k - .006, k + .006, -.104, .55, g - .28, g + .023, "kb"); k += r.uniform(1.1, 1.6)
    quay(-222.0, Y, 0, 20.0)                                                                         # the head, facing down the canal
    quay(-222.0, 159.75, 90, Y - 159.75); quay(-202.0, Y, -90, Y - 159.75)
    # the gate leaves, folded nearly to: planks, irons, and long balance beams on the quay
    for g0, sg in ((-217.4, 1), (-206.6, -1)):
        with s.turn(g0, Y - .55, 0, -9 * sg):
            x0, x1 = (0, 5.3) if sg > 0 else (-5.3, 0)
            for i in range(14):
                q = x0 + (x1 - x0) * i / 14; s.box("Old timber", q + .008, q + (x1 - x0) / 14 - .008, -.09, .06, -3.0, .55 + r.uniform(-.02, .02), "b", turn=1)
            for z in (-1.35, -.45, .30):
                s.box("Old timber", x0, x1, -.26, -.09, z, z + .26, "", turn=0)
            for z in (-.4, .35):
                s.box("Ironwork", x0 - .05, x1 + .05, -.275, -.26, z + .04, z + .14, "k")
            c = (x0 + x1) / 2; s.box("Ironwork", c - .05, c + .05, -.34, -.27, -1.5, 1.35, ""); s.box("Ironwork", c - .22, c + .22, -.42, -.14, .8, 1.2, ""); s.tube("Ironwork", [(c, -.42, 1.0), (c, -.56, 1.0), (c + .3, -.56, 1.0)], .025, 5)
    for x, sg in ((-217.9, -1), (-206.1, 1)):                                                        # a stone recess either side, iron strap
        s.box("Dressed stone", x - .55, x + .55, Y - .75, Y + .1, -3, g + .02, "b", off=(0, 0, 0)); s.box("Granite kerb", x - .6, x + .6, Y - .82, Y + .1, g + .02, g + .26, "", off=(0, 0, 0)); s.box("Ironwork", x - .3, x + .3, Y - .5, Y - .4, g + .26, g + .3, "b")
    for x in (-215.0, -209.0):
        s.lathe("Ironwork", x, Y + .35, [(.17, g), (.15, g + .12), (.11, g + .3), (.12, g + .42), (.17, g + .5), (.15, g + .58), (0, g + .62)], 12)
    # ladder and rings
    with s.turn(-222.0, 167.0, 0, 90):
        for q in (-.2, .2):
            s.tube("~steel", [(q, -.14, -2.4), (q, -.14, g + .1), (q, .2, g + .35)], .022, 5)
        for i in range(8):
            s.box("~steel", -.2, .2, -.155, -.125, -2.2 + i * .3, -2.17 + i * .3, "")
        for x in (3.0, -4.0):
            s.tube("Ironwork", [(x + .14 * math.cos(t), -.13, -.55 + .14 * math.sin(t)) for t in np.arange(10) * math.pi / 5], .018, 4, closed=True)
    s.flush("Basin")
    # rails: along the head and up both sides, leaving the footway of the bridge open
    for pts in ([(-222.45, 160.0), (-222.45, 176.35), (-218.6, 176.45)], [(-205.4, 176.45), (-201.55, 176.35), (-201.55, 160.0)], [(-218.6, 176.45), (-205.4, 176.45)]):
        S.railing([(x, y, G) for x, y in pts], "quay")


basin()


def crane(x, y):
    """The hand crane that lifted coal out of the boats."""
    s = West("crane")
    with s.turn(x, y, G, 180 - 25):
        s.lathe("Dressed stone", 0, 0, [(1.15, -.1), (1.15, .35), (1.05, .42), (0, .42)], 16); s.lathe("Ironwork", 0, 0, [(.62, .42), (.62, .6), (.3, .7), (.24, 3.3), (0, 3.32)], 14)
        for q in (-.3, .3):
            s.ibeam("~red", (q, .5, 1.1), (q * .5, 5.4, 5.6), .22, .08); s.tube("~steel", [(q * .6, -.6, 3.4), (q * .5, 5.4, 5.6)], .028, 5); s.box("~red", q - .06, q + .06, -.9, .5, .85, 3.5, ""); s.disc("Ironwork", q * 1.3, -.95, 1.5, .4, .05) if q > 0 else None
        for k in (.25, .5, .75, 1.0):
            a = Vector((0, .5, 1.1)).lerp(Vector((0, 5.4, 5.6)), k); w = .3 * (1 - k * .5); s.tube("~red", [(-w, a.y, a.z), (w, a.y, a.z)], .04, 4)
        s.tube("Ironwork", [(-.42, -.3, 1.5), (.42, -.3, 1.5)], .26, 10, caps=True); s.tube("Ironwork", [(.45, -.3, 1.5), (.7, -.3, 1.5), (.7, -.3, 1.9), (.95, -.3, 1.9)], .025, 5)
        s.tube("Ironwork", [(-.1, 5.4, 5.6), (.1, 5.4, 5.6)], .22, 10, caps=True); s.tube("~black", [(0, 5.6, 5.55), (0, 5.62, 2.7)], .022, 4); s.tube("Ironwork", [(0, 5.62, 2.7), (0, 5.62, 2.5), (.1, 5.62, 2.36), (.05, 5.62, 2.25), (-.06, 5.62, 2.3)], .03, 5)
    s.flush("Crane")


crane(-199.0 + .9, 176.6)


# ---------------------------------------------------------------- along Ferry Road
def office():
    """The company's front: two floors of soot and stone, a clock that is right, one window still lit."""
    with at(-186.0, 181.0, G, 90):
        q = F.building(17.0, 11.0, 2, "mill", seed=31, ground="blank", bays=5, left=True, right=True, back=True, lit=.4)
        s = West("officesign"); s.box("~black", 3.4, 13.6, -.22, -.12, 4.25, 5.32, "k"); s.pic("gasco", 8.5, -.225, 4.3, 10.0, .96); 
        for x in (4.6, 8.5, 12.4):                                                                  # lamps on brackets over the name
            s.tube("Ironwork", [(x, -.12, 5.6), (x, -.7, 5.95), (x, -1.05, 5.8)], .022, 5); s.lathe("~green", x, -1.05, [(.22, 5.55), (.18, 5.65), (.05, 5.78), (0, 5.8)], 10); s.lathe("*warm", x, -1.05, [(0, 5.5), (.1, 5.53), (.1, 5.59)], 8)
            light("spot", (x, -1.02, 5.46), kelvin(2700), 1100, "night", .08, aim=(x, -.35, 3.0), angle=140, blend=.8, name="Office lamp")
        s.flush("Office sign")
    return q


office()
s = West("fwall")
for y0, y1, h in ((160.4, 181.0, 3.3), (198.1, 236.0, 3.3)):
    with s.turn(-185.55, y0, G, 90):
        F.wall_strip(s, y1 - y0, h, "Brick soot", y=0, glass_=True)
with s.turn(-198.9, 160.45, G, 0):
    F.wall_strip(s, 13.4, 3.3, "Brick soot", y=0, glass_=True)
s.flush("Ferry wall")
with at(-199.4, 160.6, G, 90):
    S.railing([(0, 0, 0), (15.0, 0, 0)], "area")


# ---------------------------------------------------------------- the waste ground, up into the dark
fence([(-183.6, 236.6), (-184.6, 243.5), (-179.3, 264.5), (-175.9, 279.6), (-171.2, 294.3)], h=2.2, barbs=False, plinth=False, seed=8, sway=.09, holes=(3, 9))
r = rng
for i in range(26):
    x, y = r.uniform(-318, -181), r.uniform(246, 297)
    if x < -352 + (y - 220) * 1.25 + 6 or -262 < x < -250:
        continue
    with at(x, y, H(x, y) - .05, r.uniform(0, 360)):
        k = i % 5
        if k in (0, 2):
            S.tree("bare", seed=i % 4)
        elif k == 1:
            S.shrub(seed=i % 3)
        elif k == 3:
            S.shrub(1.5, seed=i % 5)
        else:
            S.shrub(seed=i % 3)


def rubble():
    s = West("rubble"); r = s.rng
    # the foot of a building that went: low broken walls
    for x0, y0, yaw, L in ((-232, 251, 4, 14), (-232, 251, 94, 9), (-218.1, 252, 94, 7), (-275, 262, -12, 11)):
        with s.turn(x0, y0, 0, yaw):
            n = int(L / .8)
            for i in range(n):
                a = math.radians(yaw); x, y = x0 + math.cos(a) * (i + .5) * .8, y0 + math.sin(a) * (i + .5) * .8; z = H(x, y); h = .5 + .9 * abs(math.sin(i * .7 + x0)) * r.uniform(.5, 1.1)
                s.box("Brick soot", i * .8, (i + 1) * .8, -.18, .18, z - .3, z + h, "b", off=(0, 0, 0))
    for cx, cy, w in ((-224, 256, 3.2), (-271, 256, 2.6), (-205, 249, 2.4), (-196, 268, 3.0), (-246, 282, 3.0)):   # tipped brick and earth
        n = 14; v = [(cx, cy, H(cx, cy) + w * .34)]
        for j in (1, 2, 3):
            for i in range(n):
                t = 2 * math.pi * i / n; q = j / 3 * w * r.uniform(.85, 1.15); x, y = cx + q * math.cos(t), cy + q * .8 * math.sin(t); v.append((x, y, H(x, y) - (.1 if j == 3 else 0) + w * .34 * (1 - j / 3) * r.uniform(.8, 1.15)))
        s.add("Ballast", v, [(0, 1 + i, 1 + (i + 1) % n, -1) for i in range(n)] + [(1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n) for j in (0, 1) for i in range(n)])
        with s.near(50):
            for _ in range(26):
                t, q = r.uniform(0, 6.28), w * r.uniform(.2, 1.35); x, y = cx + q * math.cos(t), cy + q * .8 * math.sin(t); z = H(x, y) + max(0, w * .34 * (1 - q / w)) + .02
                with s.turn(x, y, z, r.uniform(0, 180)):
                    s.box(r.choice(("Brick red", "Brick soot", "Concrete")), -.11, .11, -.055, .055, -.02, .06, "b")
    for i, (x, y) in enumerate(((-212.0, 244.4), (-211.4, 244.9), (-211.7, 244.6), (-241.0, 246.0), (-240.2, 246.3))):   # mains nobody laid
        z = H(x, y) + (.32 if i != 2 else .86); a = math.radians(8 + i * 2)
        s.tube("Ironwork", [(x - 2.6 * math.cos(a), y - 2.6 * math.sin(a), z), (x + 2.6 * math.cos(a), y + 2.6 * math.sin(a), z)], .30, 10); s.tube("Ironwork", [(x + 2.4 * math.cos(a), y + 2.4 * math.sin(a), z), (x + 2.6 * math.cos(a), y + 2.6 * math.sin(a), z)], .37, 10, caps=True)
    s.flush("Rubble")


rubble()
weeds([(r.uniform(-316, -186), r.uniform(243.6, 298)) for _ in range(150)] + [(r.uniform(-340, -306), r.uniform(156, 238)) for _ in range(60)] + [(r.uniform(-262, -224), r.uniform(224, 243)) for _ in range(40)] + [(-281 + r.uniform(-7, 0), 161.2 + r.uniform(0, .8)) for _ in range(8)] + [(r.uniform(-222, -203), r.uniform(177.2, 178.3)) for _ in range(12)], 5, (.4, 1.0))

# ---------------------------------------------------------------- the line, going on
with at(-343.5, 153.0, G, 90):
    viaduct(9, fills=["brick", "sheet", "vault", "brick", "doors", "brick", "brick", "vault", "brick"], seed=6, lamps=(2, 5))
    for k, x, c in (("box", -6.0, "burgundy"), ("open", 7.0, "olive"), ("box", 20.0, "brown"), ("shunter", 33.4, "yellow")):
        wagon(k, x, 2.3, c)
with at(-343.5, 243.0, G, 90):
    viaduct(12, fills=["blind"] * 12, seed=7, plain=True, end=(False, True))

# dark land outside the map, a ridge, somebody's lamps
mat("Far dark", None, 1.0, (0.010, 0.011, 0.013), 0.9, dirt=0, stain=0)
land([(-620, 153), (-352, 153), (-352, 220), (-252, 300), (-220, 400), (-120, 440), (-120, 520), (-620, 520)], lambda x, y: "Far dark", 40.0, name="Land beyond")
s = West("ridge"); v = []
for i in range(25):
    x = -640 + i * 21.0; y = 330 + 150 * (i / 24) ** .8 + 16 * math.sin(i * .9); h = 17 + 8 * math.sin(i * .55) + 5 * math.sin(i * 1.7 + 1); v += [(x, y, -1), (x, y + 12, h), (x, y + 60, h * .8)]
s.add("Far dark", v, [(i * 3 + k, i * 3 + 3 + k, i * 3 + 4 + k, i * 3 + 1 + k) for i in range(24) for k in (0, 1)]); s.flush("Far ridge")
beyond([("gable", -424, -384, 196, 232, 8, 4), ("box", -470, -430, 170, 215, 0, 15), ("stack", -396, 186, 30, 1.8), ("gable", -380, -356, 262, 290, 6, 3), ("box", -418, -388, 268, 300, 0, 10), ("stack", -420, 290, 24, 1.5), ("box", -330, -300, 312, 336, 0, 9), ("gable", -296, -268, 330, 350, 7, 4)],
       [(-383, 214, 6, .5, "sodium"), (-355, 276, 4, .4, "warm"), (-396, 186, 30, .4, "red"), (-299, 324, 5.5, .4, "sodium"), (-287, 340, 5, .4, "warm")])

# ---------------------------------------------------------------- light
floodmast(-282.6, 164.6, yaw=205, heads=2, power=13000, aim=(AX, AY - 10, 9), color=SODIUM_, h=6.5)
floodmast(-304.8, 168.0, yaw=150, heads=2, power=11000, aim=(AX - 6, AY - 8, 8), color=SODIUM_, h=6.5)
floodmast(-245.2, 193.4, yaw=140, heads=2, power=9000, aim=(BX - 2, BY - 4, 6), color=COLD, h=7.5)
floodmast(-198.7, 163.6, yaw=214, heads=2, power=9000, color=SODIUM_, h=6.5, aim=(-212, 175, 0))
floodmast(-266.6, 193.8, yaw=-60, heads=2, power=9500, h=13.5)
with at(-201.6, 181.0, G, 90):
    S.utility_pole(True)
with at(-268.4, 179.6, G, 20):
    S.pallets(5, 3)
with at(-205.0, 180.4, G, 0):
    S.crates(4, 5)
for k, x, y in (("barrel", -266.4, 199.4), ("barrel", -266.0, 200.2), ("barrel", -266.9, 200.1), ("cone", -270.2, 163.4), ("crate", -252.2, 199.0), ("sign", -279.6, 163.8), ("bin", -204.4, 183.4)):
    loose(k, x, y)
thing("pickup", -273.6, 199.5, G, 12, (.050, .075, .055))
sound("gas_engine", (-258, 200, 2), "loop_generator", .7); sound("gas_basin", (-212, 175, -1), "loop_gutter", .8); sound("gas_pipe", (-255, 186, 5), "loop_pipe", .6); sound("gas_furnace", (-260, 169, 1.5), "loop_pipe", .7)
spot("gasgate", (-277, 166, G), (AX, AY, 9)); spot("basin", (-212, 177.4, G), (-212, 150, 0)); spot("waste", (-226, 262, H(-226, 262)), (BX, BY, 8))

shot("vista", (-288.5, 88, 1.3), (-290, 190, 11), 28)
shot("park", (-262, 153.5, 1.76), (-289, 181, 9), 20)
shot("gate", (-276.5, 157.0, 1.76), (-272, 185, 8), 22)
shot("inside", (-270.5, 173, 1.76), (-262.5, 170, 2.6), 22)
shot("yard", (-270.5, 196, 1.76), (-240, 190, 6), 22)
shot("yard2", (-268.5, 199, 1.76), (-292, 186, 8), 20)
shot("basin", (-212, 158.0, 1.76), (-214, 190, 4), 22)
shot("basin2", (-201.0, 177.6, 1.76), (-216, 166, -.5), 24)
shot("ferry", (-176, 172, 1.3), (-190, 195, 3.5), 24)
shot("hill", (-174.5, 262, H(-174.5, 262) + 1.2), (-236, 208, 9), 22)
shot("waste", (-226, 266, H(-226, 266) + 1.6), (-262, 205, 8), 22)
shot("north", (-250, 240, 1.8), (-340, 262, 6), 22)
shot("retort", (-246, 151.0, 1.3), (-255, 168, 7), 20)
shot("holder", (-281.0, 168.5, 1.76), (-292, 180, 8), 18)
shot("holderb", (-243, 191.6, 1.76), (-236, 203, 6), 20)
shot("purify", (-214, 180.2, 1.76), (-222, 198, 4), 20)
shot("hilltop", (-168.0, 291, H(-168, 291) + 1.3), (-250, 215, 6), 24)
shot("g8", (-250, 240, 1.9), (-340, 262, 6), 24)
shot("z4", (-262, 226, 3), (-275, 236, 0), 18)
shot("above", (-205, 110, 62), (-262, 205, 0), 22)
shot("top", (-265, 222, 170), (-265, 226, 0), 24)
settle({**W.CARS, **W.KITS, "Paint cream": "Dressed stone", "Brick common": "Brick red", "Stucco red": "Brick red", "Amber lens": "Red lens", "Wet grass": "Waste grass", "Steel": "Street steel", "Chrome": "Street steel"}, {**W.THIN, "Street rail": 90, "Street tree": 170, "Street signal": 0, "Street cover": 40})
tally()
import _lamps; _lamps.night()
finish()
