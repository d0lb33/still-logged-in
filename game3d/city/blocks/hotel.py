"""The Meridian Hotel: eleven floors of limestone on a wedge between Station Road, Park Row and Exchange Road, its round prow to the junction.

  AROUND=1 SAVE=0 SHOT=prow,station RES=1600 SAMPLES=48 Blender -b --factory-startup -P city/blocks/hotel.py
From the bottom: a base of tall arches (the lobby stands behind the prow, modelled), seven floors between fluted piers, a cornice, an attic
set back behind a terrace, and over the prow a glazed lounge, a lantern and the globe. The upright sign hangs down the prow with a face to
Station Road and a face to Park Row; the one on the roof is read from the hill."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _uptown_kit import *  # noqa: E402,F401,F403

b = open_block("hotel")
rng = random.Random("meridian")
yard(bpy.data.materials["Paving"])

STONE = own("Hotel ashlar", "marble_01", 2.9, (0.300, 0.258, 0.190), (0.35, 0.95), normal=1.6, dirt=0.55, wear=0.08, stain=0.5, stain_scale=0.35, low=0.3)
F._weather(bpy.data.materials[STONE], 0.5, 0.38)
FLOOR = own("Hotel marble floor", "floor_tiles_06", 2.4, (0.20, 0.185, 0.165), (0.03, 0.3), coat=0.5, mirror=0.0, dirt=0.3, stain=0.2)
MARBLE = own("Hotel dark marble", "marble_01", 3.7, (0.022, 0.040, 0.030), (0.03, 0.2), coat=0.7, normal=0.3, dirt=0.2, stain=0.25, stain_scale=1.0)
PANEL = own("Hotel panelling", "dark_paneled_wood", 2.4, (0.095, 0.042, 0.020), (0.15, 0.5), coat=0.4, dirt=0.4, stain=0.25)
BRASS = own("Hotel brass", None, 1.0, (0.50, 0.36, 0.17), 0.30, metal=0.9, dirt=0.25, stain=0.05, stain_scale=2)
ENAMEL = own("Hotel enamel", None, 1.0, (0.012, 0.022, 0.040), 0.28, coat=0.6, dirt=0.35, wear=0.1, stain=0.4, stain_scale=0.9)
PLUSH = own("Hotel plush", "velour_velvet", 0.9, (0.090, 0.007, 0.009), (0.55, 0.95), sheen=0.04, dirt=0.4, stain=0.25)
BULB = "Hotel bulb"; glow(BULB, kelvin(2500), 30, "night")
OPAL = "Hotel opal"; glow(OPAL, (1.0, 0.43, 0.13), 0.75, "night")
GLOBE = OPAL
GLASS, TRIM, BRONZE, IRON = "Window glass", "Dressed stone", "Verdigris", "Ironwork"
WARM = kelvin(2750)

A, Cc, B = (90.581, 160.1), (130.8, 160.1), (130.8, 205.087)
CORNERS = [(*A, 4.5), (*Cc, 2.2), (*B, 2.2)]
PATH, FACES = rounded_plan(CORNERS)
prow, south, sec, east, apex, west = FACES
HALF = math.radians(48.2) / 2
BIS = Vector((math.cos(HALF), math.sin(HALF)))              # from the point of the wedge, straight in
P0 = V2(A) + BIS * (4.5 / math.sin(HALF))                    # the middle of the prow's drum
OUT = math.degrees(math.atan2(-BIS.y, -BIS.x)) % 360         # the way the prow looks: 204 degrees
Z1, Z2, Z3, Z4 = 8.0, 31.1, 38.4, 40.3                       # top of the base, of the shaft, of the attic, of the lounge
WALL = 0.42

s = soup("hotel")


def around(r, deg, z=None):
    """A point round the prow's middle: deg away from straight ahead, plus toward Park Row."""
    a = math.radians(OUT + deg)
    p = (P0.x + r * math.cos(a), P0.y + r * math.sin(a))
    return p if z is None else (*p, z)


# ---------------------------------------------------------------- the base: tall arches
def tall_window(x, z, w, h, rise, y=0.30, room=None, lit=1.0, curtain=None, foot=0.0):
    """Bronze lights in an arch: two uprights, two transoms, spokes in the head. room: (kind, pick) behind it, None: a real one."""
    o = F._outline(x - w / 2, x + w / 2, z, z + h, rise)
    i = F._inset(o, 0.07)
    s.ring("Paint dark", o, i, y - 0.03, y + 0.05)
    sp = z + h - rise
    for q in (-1, 1):
        s.box("Paint dark", x + q * w * 0.24 - 0.025, x + q * w * 0.24 + 0.025, y - 0.03, y + 0.04, z + 0.05, sp, "ktb")
    for c, t in ((sp - 0.05, 0.10), (z + (sp - z) * 0.56, 0.09)):
        s.box("Paint dark", x - w / 2 + 0.05, x + w / 2 - 0.05, y - 0.045, y + 0.04, c, c + t, "klr")
    if foot:
        s.box("Paint dark", x - w / 2 + 0.05, x + w / 2 - 0.05, y - 0.02, y + 0.03, z, z + foot, "klr")
    s.flat(GLASS, F._inset(o, 0.03), y)
    with s.near(80):
        for k in range(1, 5):
            a = math.pi * k / 5
            F._bar(s, "Paint dark", (x + math.cos(a) * 0.30, sp + 0.05 + math.sin(a) * 0.30), (x + math.cos(a) * (w / 2 - 0.05), sp + 0.05 + math.sin(a) * (rise - 0.06)), y - 0.02, 0.028)
        s.arch("Paint dark", [(x + 0.30 * math.cos(t), sp + 0.05 + 0.30 * math.sin(t)) for t in np.linspace(0, math.pi, 7)], 0.03, y - 0.03, y)
        for q in (z + (sp - z) * 0.28, z + (sp - z) * 0.80):
            F._bar(s, "Paint dark", (x - w / 2 + 0.06, q), (x + w / 2 - 0.06, q), y - 0.02, 0.024)
    if room:
        s.pane(x, y + 0.42, z - 0.05, w + 0.7, h + 0.1, room[0], lit, room[1], 0.15, 7.6)
        if curtain:
            m = "Curtain lit" if lit > 0.4 else "Hotel plush"
            for q in (-1, 1):
                a, c = sorted((x + q * (w / 2 + 0.02), x + q * w * (0.5 if curtain == "drawn" else 0.33) * (0.02 if curtain == "drawn" else 1.0)))
                F._cloth(s, m, a, c, z, z + h - rise * (0.4 if curtain == "drawn" else 0.75), y + 0.12, 0.17)
            s.box("Hotel plush", x - w / 2, x + w / 2, y + 0.07, y + 0.10, z + h - rise * 1.02, z + h, "klr")


def arch_trim(x, z, w, h, rise, sill=True):
    """Dressed stones round an arch, a carved key, and a sill."""
    o = F._over(x - w / 2, x + w / 2, z + h, rise, 10)
    pts = [(x + w / 2, z)] + o + [(x - w / 2, z)]
    s.arch(TRIM, pts, 0.20, -0.05, 0.0)
    s.prism(TRIM, [(x - 0.14, z + h - 0.03), (x + 0.14, z + h - 0.03), (x + 0.22, z + h + 0.46), (x - 0.22, z + h + 0.46)], -0.15, 0.0)
    with s.near(80):
        s.prism(TRIM, [(x - 0.09, z + h + 0.03), (x + 0.09, z + h + 0.03), (x + 0.15, z + h + 0.38), (x - 0.15, z + h + 0.38)], -0.19, -0.15)
    if sill:
        F._sill(s, x, z, w, TRIM, 0.09, 0.14, ends=0.22)


def door_leaf(x0, x1, z1, y, hand=1):
    """A brass-railed glass door."""
    o = F._outline(x0, x1, 0.03, z1)
    s.ring(BRASS, o, [(x0 + 0.09, 0.30), (x1 - 0.09, 0.30), (x1 - 0.09, z1 - 0.09), (x0 + 0.09, z1 - 0.09)], y - 0.022, y + 0.022, out=y + 0.022)
    s.quad(GLASS, (x0 + 0.05, y, 0.2), (x1 - 0.05, y, 0.2), (x1 - 0.05, y, z1 - 0.05), (x0 + 0.05, y, z1 - 0.05))
    with s.near(45):
        h = x1 - 0.16 if hand > 0 else x0 + 0.16
        s.tube(BRASS, [(h, y - 0.02, 0.95), (h, y - 0.085, 0.97), (h, y - 0.085, 1.42), (h, y - 0.02, 1.44)], 0.014, 6)


def base(f, n, kinds):
    """The ground floor and the mezzanine of one face, n bays; kinds says what each bay is."""
    L = f["length"]; bw = L / n
    with s.turn(f["x"], f["y"], 0, f["yaw"]):
        s.bend = f["radius"]
        cut = 0.5 if f["radius"] else 0.0
        holes, inner, todo = [], [], []
        for i, k in enumerate(kinds):
            x = (i + 0.5) * bw
            w = min(2.15, bw - 0.85)
            if k in ("lobby", "room", "dark"):
                o = (w, 0.95, 5.85, w / 2)
            elif k in ("entry", "revolve"):
                o = (2.62, 0.0, 6.85, 1.31)
            elif k == "bar":
                o = (w, 0.0, 6.80, w / 2)
            elif k == "dock":
                o = (min(3.0, bw - 0.3), 0.0, 3.5, 0.0)
            elif k == "staff":
                o = (1.05, 0.0, 2.45, 0.0)
            elif k == "high":
                o = (w * 0.8, 3.9, 2.2, 0.0)
            else:
                continue
            holes.append((x - o[0] / 2, x + o[0] / 2, o[1], o[1] + o[2], o[3])); todo.append((k, x, *o))
        s.wall(STONE, 0, L, 0, Z1, holes, cut=cut)
        room = [t[1] for t in todo if t[0] in ("lobby", "entry", "revolve")]
        if room:                                              # the lobby sees the back of this wall
            a, c = (0.0, L) if f is prow else (min(room) - bw / 2, max(room) + bw / 2)
            s.wall("Stucco cream", a, c, 0, 7.35, [h for h in holes if a < (h[0] + h[1]) / 2 < c], y=WALL, cut=cut)
            s.wall(PANEL, a, c, 0, 0.95, [(h[0], h[1], 0, 1, 0) for h in holes if a < (h[0] + h[1]) / 2 < c and h[2] < 0.1], y=WALL + 0.02, cut=cut)
        for k, x, w, z, h, rise in todo:
            deep = WALL if k in ("lobby", "entry", "revolve") else 0.36
            o = F._outline(x - w / 2, x + w / 2, z, z + h, rise)
            s.reveal(STONE, o, 0, deep, bottom=z > 0)
            if k == "lobby":
                tall_window(x, z, w, h, rise)
                arch_trim(x, z, w, h, rise)
                for q in (-1, 1):                              # drapes held back, inside
                    F._cloth(s, PLUSH, *sorted((x + q * (w / 2 + 0.25), x + q * w * 0.36)), z + 0.02 - 0.9, z + h - 0.3, WALL + 0.12, 0.17)
            elif k in ("room", "dark"):
                lit = 0.0 if k == "dark" else rng.choice((1.0, 1.25, 1.25, 1.5))
                tall_window(x, z, w, h, rise, 0.26, ("home", rng.choice((9, 24, 27, 31, 15))), lit, rng.choice(("held", "held", "held", "drawn")) if k == "room" else "drawn" if rng.random() < 0.6 else "held")
                arch_trim(x, z, w, h, rise)
            elif k in ("entry", "revolve"):
                arch_trim(x, z, w, h, rise, False)
                with s.turn(x, 0, 0, 0):
                    entrance(w, h, rise, k == "revolve")
            elif k == "bar":
                arch_trim(x, z, w, h, rise, False)
                tall_window(x, 3.05, w, h - 3.05, rise, 0.26, ("shop", 15), 1.25, "held")
                s.box("Paint dark", x - w / 2, x + w / 2, 0.16, 0.36, 2.62, 3.05, "klr")
                F.door(s, x, w, 2.62, 0, "double", "Paint colour", "Paint dark", 0.24, 1.0, False, 0.12)
            elif k == "dock":
                F.door(s, x, w, h, 0, "roller", depth=0.28)
                s.box(IRON, x - w / 2 - 0.18, x + w / 2 + 0.18, -0.05, 0, h, h + 0.26, "k")
                for q in (-1, 1):
                    s.lathe("Paint cream", x + q * (w / 2 + 0.16), -0.2, [(0.08, 0), (0.08, 0.95), (0.05, 1.0), (0, 1.01)], 8)
            elif k == "staff":
                F.door(s, x, w, h, 0, "steel", "Paint dark", "Paint dark", 0.2, None, None, 0.12)
                F.porch(s, x, 2.85, 0, 0.3, 60)
            elif k == "high":
                F.window(s, x, z, w, h, "steel", 0, "Paint dark", None, "office", 0.3)
                F._sill(s, x, z, w, TRIM)
        # plinth, and a channel cut between the courses where the bays meet
        gaps = [(h[0] - 0.02, h[1] + 0.02) for h in holes if h[2] < 0.1]
        x = 0.0
        for a, c in sorted(gaps) + [(L, L)]:
            if a - x > 0.05:
                m = max(1, int((a - x) / 0.6)) if f["radius"] else 1
                s.sweep("Granite", [(x + (a - x) * q / m, 0) for q in range(m + 1)], [(0.09, 0), (0.09, 0.62), (0.05, 0.70), (0.0, 0.72)], caps=not f["radius"])
            x = c
        with s.near(90):                                      # flat pilaster strips between the arches, in blocks
            for i in range(n + 1):
                x = i * bw
                if f["radius"] and i in (0, n):
                    continue
                a, c = max(0.0, x - 0.30), min(L, x + 0.30)
                if any(h[0] - 0.24 < c and h[1] + 0.24 > a for h in holes):
                    continue
                z = 0.74; q = 0
                while z < 7.2:
                    s.block(STONE, a, c, -0.045, 0, z, min(z + 0.60, 7.4), 0.015, "k")
                    z += 0.64; q += 1
        s.bend = None


def entrance(w, h, rise, revolve):
    """What fills one of the three arches under the canopy: doors below, a bronze beam where the canopy hangs, glass above."""
    y = 0.22
    tall_window(0, 5.05, w, h - 5.05, rise, y)
    s.box("Paint dark", -w / 2, w / 2, y - 0.10, y + 0.12, 4.30, 5.06, "klr")
    s.box("Paint dark", -w / 2, w / 2, y - 0.05, y + 0.07, 2.62, 2.80, "klr")
    s.quad(GLASS, (-w / 2, y, 2.8), (w / 2, y, 2.8), (w / 2, y, 4.3), (-w / 2, y, 4.3))
    for q in (-1, 0, 1):
        s.box("Paint dark", q * w * 0.25 - 0.02, q * w * 0.25 + 0.02, y - 0.03, y + 0.03, 2.8, 4.3, "ktb")
    for q in (-1, 1):
        s.box("Paint dark", *sorted((q * w / 2, q * (w / 2 - 0.07))), y - 0.05, y + 0.07, 0, 2.62, "ktb")
    if not revolve:
        door_leaf(-w / 2 + 0.08, -0.01, 2.6, y, 1); door_leaf(0.01, w / 2 - 0.08, 2.6, y, -1)
        s.box(BRASS, -w / 2, w / 2, y - 0.12, y + 0.12, 0, 0.02, "kb")
        return
    R, cy = 1.12, 0.42
    for q in (-1, 1):                                          # the drum: two curved glass walls, open front and back
        arc_ = [(R * math.sin(math.radians(a)) * q, cy - R * math.cos(math.radians(a))) for a in np.linspace(48, 132, 7)]
        for (x0, y0), (x1, y1) in zip(arc_, arc_[1:]):
            s.quad(GLASS, (x0, y0, 0.12), (x1, y1, 0.12), (x1, y1, 2.45), (x0, y0, 2.45))
        for z in (0.0, 2.38):
            s.tube(BRASS, [(x, yy, z + 0.06) for x, yy in arc_], 0.05, 4)
        for x, yy in (arc_[0], arc_[-1]):
            s.lathe(BRASS, x, yy, [(0.04, 0), (0.04, 2.5)], 8)
        s.quad(GLASS, *[(a, y, z) for a, z in ((q * (w / 2 - 0.05), 0.1), (q * 0.98, 0.1), (q * 0.98, 2.6), (q * (w / 2 - 0.05), 2.6))])
    top = ring_path(0, cy, R + 0.08, 20)
    s.prism(BRASS, top, 2.46, 2.64, "z", ends=2)
    s.prism("Granite", ring_path(0, cy, R + 0.10, 20), 0.0, 0.015, "z")
    s.lathe(BRASS, 0, cy, [(0.05, 0.0), (0.05, 2.46)], 8)
    for k in range(4):                                         # four wings, standing where the last guest left them
        a = math.radians(28 + 90 * k)
        u = Vector((math.cos(a), math.sin(a)))
        p = lambda r, z: (u.x * r, cy + u.y * r, z)
        s.quad(GLASS, p(0.05, 0.2), p(R - 0.08, 0.2), p(R - 0.08, 2.4), p(0.05, 2.4))
        for z0, z1 in ((0.05, 0.30), (2.30, 2.42)):
            s.quad(BRASS, p(0.05, z0), p(R - 0.06, z0), p(R - 0.06, z1), p(0.05, z1))
        s.tube(BRASS, [p(R - 0.07, 0.05), p(R - 0.07, 2.42)], 0.022, 4)
        with s.near(45):
            s.tube(BRASS, [p(0.12, 1.05), p(R - 0.12, 1.05)], 0.018, 5)


NS, NE, NW = 9, 12, 14
base(prow, 3, ("entry", "revolve", "entry"))
base(south, NS, ("lobby",) * 4 + ("room", "room", "dark", "room", "dark"))
base(sec, 1, ("none",))
base(east, NE, ("dark", "room", "dark", "high", "staff", "dock", "dock", "high", "none", "staff", "high", "none"))
base(apex, 2, ("high", "none"))
base(west, NW, ("none", "dark", "room", "dark", "room", "dark", "bar", "room", "room", "dark") + ("lobby",) * 4)


# ---------------------------------------------------------------- the shaft: seven floors between fluted piers
def shaft(f, n, share):
    L = f["length"]; bw = L / n; r = f["radius"]
    with s.turn(f["x"], f["y"], 0, f["yaw"]):
        s.bend = r
        ww = min(1.06, (bw - 0.62 - 0.18 - 0.10) / 2)
        holes, wins = [], []
        for k in range(7):
            for i in range(n):
                for q in (-1, 1):
                    x = (i + 0.5) * bw + q * (ww / 2 + 0.09)
                    z = Z1 + 0.35 + 3.3 * k + 0.55
                    holes.append((x - ww / 2, x + ww / 2, z, z + 2.12, 0)); wins.append((i, k, x, z))
        s.wall(STONE, 0, L, Z1, Z2, holes, cut=0.55 if r else 0)
        room = {}
        for i, k, x, z in wins:
            on = room.setdefault((i, k), (rng.random() < share, rng.choice(("curtains", "curtains", "closed", "closed", "blind", "both", "bare"))))
            s.reveal(STONE, F._outline(x - ww / 2, x + ww / 2, z, z + 2.12), 0, 0.22)
            lv = rng.choice((0.75, 1.0, 1.0, 1.25)) if on[0] else 0.0
            if k == 0 and not r:
                F.window(s, x, z, ww, 2.12, "sash", 0, "Paint dark", lv or False, "home", 0.20, "1/1", on[1] if rng.random() < 0.8 else None, plain=True)
            else:
                small_window(s, x, z, ww, 2.12, "Paint dark", lv, 0.20, rng=rng, dress={"both": "blind"}.get(on[1], on[1]) if rng.random() < 0.8 else None)
            if k in (0, 6):
                with s.near(100):
                    F._sill(s, x, z, ww, TRIM, 0.07, 0.10, ends=0.05)
        for i in range(n):                                     # bronze between one floor and the next, and a slim mullion
            x = (i + 0.5) * bw
            a, c = x - ww - 0.09, x + ww + 0.09
            for k in range(1, 7):
                z0, z1 = Z1 + 0.35 + 3.3 * k + 0.55 - 1.18, Z1 + 0.35 + 3.3 * k + 0.55
                if r:
                    s.wall(BRONZE, a, c, z0, z1 - 0.02, y=-0.02, cut=0.35)
                else:
                    s.quad(BRONZE, (a, -0.03, z0), (c, -0.03, z0), (c, -0.03, z1 - 0.02), (a, -0.03, z1 - 0.02))
                s.box(BRONZE, a - 0.03, c + 0.03, -0.08, 0, z1 - 0.07, z1, "klr") if not r else s.wall(BRONZE, a, c, z1 - 0.07, z1, y=-0.05, cut=0.35)
                with s.near(75 if k < 3 else 45):
                    for g in range(4):                         # a fan of ribs in each, the line that runs round the world
                        cx = a + (c - a) * (g + 0.5) / 4
                        w = (c - a) / 4 - 0.07
                        o = [(cx - w / 2, z0 + 0.10), (cx + w / 2, z0 + 0.10), (cx + w / 2, z1 - 0.18), (cx - w / 2, z1 - 0.18)]
                        s.ring(BRONZE, o, F._inset(o, 0.04), -0.055, -0.03, out=-0.03)
                        s.prism(BRONZE, [(cx, z0 + 0.20), (cx + w * 0.26, z0 + 0.51), (cx, z0 + 0.82), (cx - w * 0.26, z0 + 0.51)], -0.055, -0.03)
            s.box(STONE, x - 0.075, x + 0.075, -0.05, 0, Z1 + 0.35, Z2 - 0.6, "ktb")
        for i in range(n + 1):
            x = i * bw
            a, c = max(0.0, x - 0.31), min(L, x + 0.31)
            s.box(STONE, a, c, -0.20, 0, Z1 + 0.35, Z2 - 0.55, "kt")
            for q in (x - 0.17, x, x + 0.17):
                if a < q - 0.04 and q + 0.04 < c:
                  with s.near(120):
                    s.box(TRIM, q - 0.045, q + 0.045, -0.26, -0.20, Z1 + 1.0, Z2 - 1.7, "k")
            s.box(TRIM, a, c, -0.29, 0, Z2 - 1.62, Z2 - 1.45, "k")   # a cap, and a rosette over it
            if c - a > 0.5:
                with s.near(75):
                    s.prism(TRIM, [(x + 0.17 * math.cos(t), Z2 - 1.10 + 0.17 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]], -0.26, -0.20)
        if f is not prow:
            F.downpipe(s, bw * (n // 2) + 0.42, 0.75, Z2 - 0.6, 0.0) if not r else None
        s.bend = None


shaft(prow, 3, 0.45); shaft(south, NS, 0.27); shaft(sec, 1, 0.2); shaft(east, NE, 0.20); shaft(apex, 2, 0.2); shaft(west, NW, 0.27)
s.sweep(TRIM, PATH, [(0, Z1 - 0.32), (0.07, Z1 - 0.30), (0.07, Z1 - 0.12), (0.20, Z1 - 0.02), (0.46, Z1 + 0.04), (0.50, Z1 + 0.10), (0.50, Z1 + 0.22), (0.44, Z1 + 0.30), (0.0, Z1 + 0.40)], closed=True)
s.sweep(TRIM, PATH, [(0, Z2 - 0.62), (0.10, Z2 - 0.58), (0.10, Z2 - 0.40), (0.04, Z2 - 0.36), (0.04, Z2 - 0.02), (0.14, Z2 + 0.03), (0.22, Z2 + 0.14), (0.62, Z2 + 0.22), (0.66, Z2 + 0.28), (0.66, Z2 + 0.42), (0.78, Z2 + 0.54), (0.80, Z2 + 0.62), (0.0, Z2 + 0.74)], closed=True)
with s.near(90):                                               # a key pattern under the cornice, blocks that carry it
    for x, y, yaw in F._walk(PATH + PATH[:1], 0.62, 0.3):
        with s.turn(x, y, 0, yaw):
            s.block(TRIM, -0.13, 0.13, -0.50, -0.05, Z2 + 0.02, Z2 + 0.22, 0.02, "")
F.parapet(s, PATH + PATH[:1], Z2 + 0.70, Z2 + 1.55, STONE, TRIM, 0.32, roof=Z2 + 0.45)
flat_roof(s, PATH, Z2 + 0.45)
for f, n in ((south, NS), (east, NE), (west, NW)):             # the parapet steps up over every pier
    with s.turn(f["x"], f["y"], 0, f["yaw"]):
        for i in range(1, n):
            x = f["length"] * i / n
            h = 0.95 if i % 2 else 0.45
            s.box(STONE, x - 0.34, x + 0.34, -0.07, 0.36, Z2 + 0.75, Z2 + 1.50 + h, "b")
            s.box(TRIM, x - 0.40, x + 0.40, -0.12, 0.41, Z2 + 1.50 + h, Z2 + 1.60 + h, "")

# ---------------------------------------------------------------- the attic, set back behind its terrace
ATTIC = [(x, y, 1.2 if i else 0.0) for i, (x, y, _) in enumerate(inset_plan(CORNERS, 2.7))]
APATH, AF = rounded_plan(ATTIC, 0.8)
ZA = Z2 + 0.45
for f in AF:
    L, r = f["length"], f["radius"]
    if L < 0.3:
        continue
    n = max(1, round(L / 3.05)); bw = L / n
    with s.turn(f["x"], f["y"], 0, f["yaw"]):
        s.bend = r
        holes = []
        if not r:
            for i in range(n):
                x = (i + 0.5) * bw
                for z, h in ((ZA + 0.75, 2.0), (ZA + 4.0, 1.75)):
                    holes.append((x - 0.75, x + 0.75, z, z + h, 0))
        s.wall(STONE, 0, L, ZA, Z3, holes, cut=0.6 if r else 0)
        for a, c, z, z1, _ in holes:
            s.reveal(STONE, F._outline(a, c, z, z1), 0, 0.18)
            small_window(s, (a + c) / 2, z, 1.5, z1 - z, "Paint dark", 1.0 if rng.random() < 0.22 else 0.0, 0.16, rng=rng)
            s.box(TRIM, a - 0.08, c + 0.08, -0.06, 0.05, z - 0.1, z, "k")
        if not r:
            for i in range(n + 1):
                x = i * bw
                s.box(STONE, max(0, x - 0.24), min(L, x + 0.24), -0.13, 0, ZA, Z3 - 0.4, "kb")
                s.box(TRIM, max(0, x - 0.10), min(L, x + 0.10), -0.18, -0.13, ZA + 0.4, Z3 - 0.1, "k")
        s.bend = None
s.sweep(TRIM, APATH, [(0, Z3 - 0.5), (0.05, Z3 - 0.5), (0.05, Z3 - 0.3), (0.16, Z3 - 0.22), (0.24, Z3 - 0.10), (0.24, Z3 + 0.04), (0.0, Z3 + 0.10)], closed=True)
F.parapet(s, APATH + APATH[:1], Z3 + 0.08, Z3 + 0.75, STONE, TRIM, 0.28, roof=Z3)
flat_roof(s, APATH, Z3)

# ---------------------------------------------------------------- over the prow: the glazed lounge, the lantern, the globe
RT = 4.35
with s.turn(*around(RT, 180 + 90 + 0.0)[:2], 0, OUT + 180 + 90 + 90):
    s.bend = RT
    L, n = 2 * math.pi * RT, 10
    bw = L / n
    # windows look out all round except where the attic stands behind
    holes = [((i + 0.5) * bw - 0.95, (i + 0.5) * bw + 0.95, ZA + 0.9, Z4 - 1.5, 0) for i in range(n)]
    s.wall(STONE, 0, L, ZA, Z4, holes, cut=0.45)
    for a, c, z, z1, _ in holes:
        x = (a + c) / 2
        s.reveal(STONE, F._outline(a, c, z, z1), 0, 0.25)
        with s.turn(x, 0, 0, 0):
            for q in (-0.48, 0.0, 0.48):
                s.box("Paint dark", q - 0.03, q + 0.03, 0.12, 0.20, z, z1, "ktb")
            for q in (z, z + 2.0, z + 4.0, z1 - 0.06):
                s.box("Paint dark", -0.98, 0.98, 0.11, 0.20, q, q + 0.07, "klr")
            s.quad(GLASS, (-0.97, 0.17, z), (0.97, 0.17, z), (0.97, 0.17, z1), (-0.97, 0.17, z1))
            s.pane(0, 0.34, z - 0.05, 2.2, z1 - z + 0.1, "home", 1.5, rng.choice((9, 24, 31, 27)), 0.2, 8.6)
    for i in range(n):
        s.box(STONE, i * bw - 0.26, i * bw + 0.26, -0.20, 0, ZA, Z4 - 0.5, "kb")
        s.box(TRIM, i * bw - 0.09, i * bw + 0.09, -0.27, -0.20, ZA + 0.6, Z4 + 0.55, "k")
    s.bend = None
ring = ring_path(P0.x, P0.y, RT, 36)
s.sweep(TRIM, ring, [(0, Z4 - 0.75), (0.08, Z4 - 0.72), (0.08, Z4 - 0.45), (0.22, Z4 - 0.35), (0.32, Z4 - 0.2), (0.32, Z4), (0.05, Z4 + 0.08), (0.05, Z4 + 0.42), (0.0, Z4 + 0.46), (-0.9, Z4 + 0.50)], closed=True)
z = Z4 + 0.40
s.lathe(STONE, P0.x, P0.y, [(RT - 0.6, z), (RT - 0.6, z + 0.55), (RT - 0.72, z + 0.62), (3.05, z + 0.66), (3.05, z + 1.0)], 36)
s.lathe(OPAL, P0.x, P0.y, [(2.72, z + 0.95), (2.72, z + 3.5)], 24)                       # the lantern: opal glass between fins
for i in range(12):
    a = 2 * math.pi * i / 12
    with s.turn(P0.x + 2.72 * math.cos(a), P0.y + 2.72 * math.sin(a), 0, math.degrees(a) + 90):
        s.prism(TRIM, [(0.1, z + 0.66), (-0.42, z + 0.66), (-0.42, z + 2.6), (-0.30, z + 3.3), (-0.10, z + 3.8), (0.1, z + 3.8)], -0.13, 0.13, "x", ends=2)
        with s.near(120):
            for q in (0.36, 0.71, 1.06):
                s.box(BRONZE, q - 0.02, q + 0.02, -0.03, 0.02, z + 0.95, z + 3.5, "ktb")
            for q in (z + 1.6, z + 2.3, z + 3.0):
                s.box(BRONZE, 0.13, 1.30, -0.035, 0.02, q, q + 0.05, "klr")
s.lathe(TRIM, P0.x, P0.y, [(2.72, z + 3.45), (3.0, z + 3.5), (3.0, z + 3.75), (2.3, z + 3.85), (2.3, z + 4.2), (1.6, z + 4.3), (1.6, z + 4.65), (0.7, z + 4.75), (0.55, z + 5.1), (0.8, z + 5.25), (0.0, z + 5.3)], 24)
GZ, GR = z + 7.05, 1.85                                        # the globe
ball_(s, GLOBE, P0.x, P0.y, GZ, GR, 12, 24)
for k in range(8):
    a = math.pi * k / 8
    s.tube(BRASS, [(P0.x + (GR + 0.02) * math.cos(a) * math.sin(t), P0.y + (GR + 0.02) * math.sin(a) * math.sin(t), GZ + (GR + 0.02) * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]], 0.05, 3, closed=True)
for q in (-0.62, -0.32, 0.0, 0.32, 0.62):
    h = GR * q; rr = math.sqrt(GR ** 2 - h ** 2) + 0.02
    s.tube(BRASS, [(x, y, GZ + h) for x, y in ring_path(P0.x, P0.y, rr, 24)], 0.05 if q else 0.075, 3, closed=True)
tilt = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, 37)[:-1]]
s.tube(BRASS, [(P0.x + 2.35 * c * math.cos(0.45), P0.y + 2.35 * q, GZ + 2.35 * c * math.sin(0.45)) for c, q in tilt], 0.09, 6, closed=True)
s.lathe(BRASS, P0.x, P0.y, [(0.09, GZ + GR), (0.09, GZ + GR + 0.4), (0.18, GZ + GR + 0.5), (0.05, GZ + GR + 0.7), (0.015, GZ + GR + 2.6)], 8)
light("point", (P0.x, P0.y, G + GZ + GR + 1.0), (1.0, 0.75, 0.48), 900, "night", 1.4, name="Globe light")
for d in (0, 90, 180, 270):
    p = around(3.6, d)
    light("point", (*p, G + z + 2.1), (1.0, 0.66, 0.34), 260, "night", 0.5, name="Lantern stage light")


# ---------------------------------------------------------------- the canopy
R0, R1, SPAN = 4.5, 8.05, 58
arc_ = [around(R1, d) for d in np.linspace(-SPAN, SPAN, 25)]
edge = [around(R0 + 0.04, -SPAN)] + arc_ + [around(R0 + 0.04, SPAN)]
s.sweep(ENAMEL, edge, [(-0.10, 4.28), (0.0, 4.28), (0.0, 4.98), (-0.10, 4.98)])
for z0 in (4.22, 4.94):
    s.sweep(BRASS, edge, [(-0.13, z0), (0.05, z0), (0.08, z0 + 0.04), (0.05, z0 + 0.09), (-0.13, z0 + 0.09), (-0.13, z0)])
for d in np.linspace(-SPAN, SPAN, 17):                         # ribs, with glass between
    a, c = around(R0, d), around(R1 - 0.1, d)
    s.tube("Paint dark", [(*a, 4.80), (*c, 4.70)], 0.05, 4)
grid_ = np.linspace(-SPAN, SPAN, 17)
for d0, d1 in zip(grid_, grid_[1:]):
    a, c, e, g = around(R0, d0), around(R1 - 0.1, d0), around(R1 - 0.1, d1), around(R0, d1)
    s.quad(GLASS, (*a, 4.86), (*c, 4.76), (*e, 4.76), (*g, 4.86))
for rr in (5.7, 6.9):
    s.tube("Paint dark", [(*around(rr, d), 4.78 - (rr - 4.5) * 0.028) for d in grid_], 0.03, 4)
bulbs(s, BULB, [(*around(rr, d), 4.62) for d in (grid_[:-1] + grid_[1:]) / 2 for rr in (5.1, 5.75, 6.4, 7.05, 7.65)], 0.055)
with s.near(60):
    for d in (grid_[:-1] + grid_[1:]) / 2:
        s.tube("Paint dark", [(*around(4.9, d), 4.72), (*around(7.8, d), 4.70)], 0.012, 3)
bulbs(s, BULB, [(*around(R1 + 0.02, d), 4.16) for d in np.linspace(-SPAN, SPAN, 66)], 0.045)
for d in (-44, -15, 15, 44):                                   # rods that hold it up
    s.tube("Paint dark", [(*around(R1 - 0.3, d), 4.95), (*around(R0 + 0.05, d), 7.45)], 0.022, 5)
    s.lathe(BRASS, *around(R0 + 0.06, d), [(0.0, 7.30), (0.13, 7.36), (0.13, 7.50), (0.0, 7.56)], 8)
with shops.bags("Canopy letters", fine=70) as (bag, fine_):
    text = "THE MERIDIAN"; h = 0.44; wide = [0.25 if c == " " else shops.STROKES[c][0] + 0.22 for c in text]
    run = -sum(wide) * h / 2
    for c, w in zip(text, wide):
        d = math.degrees((run + (w - 0.22) * h / 2) / (R1 + 0.02)); run += w * h
        if c != " ":
            with bag.at(*around(R1 + 0.045, d), G + 4.40, OUT + d + 90):
                shops.channel(bag, c, 0, 0, 0, h, "chip:gold", "steel", 0.045)
                shops.neon(bag, None, c, 0, -0.035, 0.02, h * 0.92, "white", r=0.011, back=0.03)
for d in (-40, -13, 13, 40):
    light("point", (*around(6.5, d), G + 4.45), WARM, 330, "night", 0.35, name="Canopy light")
light("area", (*around(6.6, 0), G + 4.5), WARM, 260, "night", 2.6, aim=(*around(7.0, 0), 0), name="Canopy light")


# ---------------------------------------------------------------- the lobby
C.view_layer.update()
back = 21.0                                                    # how far in from the point of the wedge its back wall stands
hw = back * math.tan(HALF) - WALL / math.cos(HALF)
side = Vector((-BIS.y, BIS.x))
W = lambda along, across: tuple(V2(A) + BIS * along + side * across)
foot = [W(back, -hw), W(back, hw)] + [around(4.5 - WALL, d) for d in np.linspace(-65.9, 65.9, 14)]
s.reach = 110
s.prism(FLOOR, foot, 0.0, 0.012, "z", sides=False, off=(0.3, 0.7, 0))
s.add("Stucco cream", [(x, y, 7.3) for x, y in foot], [(a, c, b_, -1) for a, b_, c in F._tess(foot)])
YAW = math.degrees(math.atan2(-side.y, -side.x))               # the back wall, seen from the doors: x to the right
with s.turn(*W(back, 0), 0, YAW):                              # x to the right as you come in, -Y back at the doors
    s.wall("Stucco cream", -hw, hw, 0, 7.3, [(-1.7, 1.7, 0, 4.6, 1.7)])
    s.reveal(MARBLE, F._outline(-1.7, 1.7, 0, 4.6, 1.7), 0, 0.5, bottom=False)
    s.arch(MARBLE, [(1.7, 0)] + F._over(-1.7, 1.7, 4.6, 1.7, 10) + [(-1.7, 0)], 0.26, -0.07, 0.0)
    for a, c in ((-hw, -1.98), (1.98, hw)):
        s.box(PANEL, a, c, -0.05, 0, 0, 2.5, "klr")
        s.box(MARBLE, a, c, -0.09, 0, 0, 0.22, "klr")
        s.box(BRASS, a, c, -0.09, 0, 2.5, 2.58, "klr")
    # the stairs that go up behind the arch, a red runner held by rods
    for k in range(9):
        s.box(MARBLE, -1.7, 1.7, 0.35 + k * 0.30, 0.65 + k * 0.30, k * 0.165, (k + 1) * 0.165, "kblr")
        s.box(PLUSH, -0.95, 0.95, 0.335 + k * 0.30, 0.65 + k * 0.30, k * 0.165, (k + 1) * 0.165 + 0.012, "kblr")
        with s.near(40):
            s.tube(BRASS, [(-1.0, 0.33 + k * 0.30, k * 0.165 + 0.03), (1.0, 0.33 + k * 0.30, k * 0.165 + 0.03)], 0.012, 4)
    s.box("Stucco cream", -1.7, 1.7, 3.2, 3.3, 1.45, 5.0, "ktlr")
    s.pane(0, 3.18, 1.48, 3.4, 3.6, "stair", 0.75, 3, 0.02, 5.2)
    for q in (-1, 1):                                          # lift doors either side, each with its dial
        x = q * 5.4
        s.box(BRASS, x - 0.72, x + 0.72, -0.10, -0.05, 0, 2.28, "kb")
        for g in (-1, 1):
            s.box("Paint dark", *sorted((x + g * 0.02, x + g * 0.62)), -0.125, -0.10, 0.03, 2.15, "kb")
            with s.near(45):
                for t in range(3):
                    s.box(BRASS, x + g * (0.14 + t * 0.17) - 0.012, x + g * (0.14 + t * 0.17) + 0.012, -0.14, -0.125, 0.15, 2.05, "k")
        s.prism(BRASS, [(x + 0.55 * math.cos(t), 2.62 + 0.55 * math.sin(t)) for t in np.linspace(0, math.pi, 11)], -0.12, -0.0)
        s.prism("Paint cream", [(x + 0.44 * math.cos(t), 2.66 + 0.44 * math.sin(t)) for t in np.linspace(0, math.pi, 11)], -0.14, -0.12)
        s.prism("Paint dark", [(x - 0.02, 2.68), (x + 0.02, 2.68), (x + q * 0.25, 2.98)], -0.15, -0.14)
        with s.turn(x, -0.12, 0, 0):
            s.lathe(OPAL, 1.15, 0, [(0.0, 2.5), (0.10, 2.55), (0.13, 2.75), (0.09, 2.9), (0.0, 2.92)], 8)
            s.lathe(OPAL, -1.15, 0, [(0.0, 2.5), (0.10, 2.55), (0.13, 2.75), (0.09, 2.9), (0.0, 2.92)], 8)
# the desk, to the left as you come in, keys behind it
with s.turn(*W(back - 2.6, 5.3), 0, YAW + 38):
    s.prism(PANEL, [(-1.9, -0.35), (1.9, -0.35), (1.9, 0.25), (-1.9, 0.25)], 0.0, 1.05, "z")
    s.box(MARBLE, -2.0, 2.0, -0.46, 0.34, 1.05, 1.11, "")
    s.box(BRASS, -1.92, 1.92, -0.40, -0.35, 0.05, 0.14, "k")
    with s.near(60):
        for k in range(5):
            o = F._outline(-1.82 + k * 0.73, -1.18 + k * 0.73, 0.22, 0.95)
            s.ring(BRASS, o, F._inset(o, 0.018), -0.362, -0.35)
        ball_(s, BRASS, 0.5, -0.2, 1.15, 0.055, 4, 8)          # the bell
        s.box("Paint cream", -0.55, -0.02, -0.28, 0.10, 1.112, 1.145, "b")                 # the register, open
        s.lathe(BRASS, 1.45, 0.05, [(0.10, 1.11), (0.10, 1.13), (0.015, 1.15), (0.015, 1.42)], 8)
        s.box("Paint dark", -1.5, -1.0, -0.12, 0.16, 1.11, 1.24, "b")
    s.lathe(OPAL, 1.45, 0.05, [(0.16, 1.40), (0.10, 1.58), (0.0, 1.59)], 10)
    s.box(PANEL, -1.7, 1.7, 1.55, 1.85, 0.0, 2.7, "kb")
    with s.near(60):
        for k in range(8):
            for j in range(4):                                 # pigeonholes, most with a key hung on them
                a, z0 = -1.55 + k * 0.39, 1.2 + j * 0.34
                o = F._outline(a, a + 0.36, z0, z0 + 0.31)
                s.ring("Old timber", o, F._inset(o, 0.02), 1.50, 1.55)
                s.flat("Paint dark", F._inset(o, 0.02), 1.545)
                if rng.random() < 0.7:
                    s.box(BRASS, a + 0.15, a + 0.21, 1.505, 1.52, z0 + 0.06, z0 + 0.22, "k")
                if rng.random() < 0.3:
                    s.box("Paint cream", a + 0.06, a + 0.12, 1.50, 1.54, z0 + 0.02, z0 + 0.22, "k")
    light("point", tuple(Matrix.Translation((*W(back - 2.6, 5.3), G)) @ Matrix.Rotation(math.radians(YAW + 38), 4, "Z") @ Vector((0, 0.9, 2.4))), WARM, 60, "night", 0.2, name="Desk light")
for along, across in ((12.0, -2.5), (12.0, 2.5), (17.3, -4.4), (17.3, 4.4)):   # four columns
    x, y = W(along, across)
    s.lathe("Granite", x, y, [(0.46, 0), (0.46, 0.25), (0.38, 0.32)], 12)
    s.lathe(MARBLE, x, y, [(0.33, 0.30), (0.34, 1.2), (0.29, 6.3)], 14)
    s.lathe(BRASS, x, y, [(0.30, 6.28), (0.35, 6.36), (0.32, 6.45), (0.46, 6.85), (0.50, 6.95)], 14)
    s.box("Stucco cream", x - 0.6, x + 0.6, y - 0.6, y + 0.6, 6.95, 7.3, "t")
CH = W(14.6, 0)                                                # the chandelier
s.tube(BRASS, [(*CH, 7.3), (*CH, 5.9)], 0.03, 5)
for rr, zz, n in ((1.45, 4.75, 20), (1.0, 5.25, 14), (0.5, 5.7, 8)):
    s.tube(BRASS, [(x, y, zz) for x, y in ring_path(*CH, rr, 20)], 0.04, 4, closed=True)
    for x, y in ring_path(*CH, rr, 4, 0.4):
        s.tube(BRASS, [(x, y, zz), (*CH, 6.2)], 0.012, 3)
    s.lathe(OPAL, *CH, [(rr - 0.06, zz - 0.30), (rr, zz - 0.02)], 20)
    bulbs(s, BULB, [(x, y, zz + 0.12) for x, y in ring_path(*CH, rr, n)], 0.05)
    with s.near(60):
        for x, y in ring_path(*CH, rr + 0.03, n * 2):
            s.add(GLASS, [(x, y, zz - 0.42), (x + 0.02, y, zz - 0.34), (x - 0.01, y + 0.018, zz - 0.34), (x - 0.01, y - 0.018, zz - 0.34), (x, y, zz - 0.05)], [(0, 2, 1, -1), (0, 3, 2, -1), (0, 1, 3, -1), (4, 1, 2, -1), (4, 2, 3, -1), (4, 3, 1, -1)])
light("point", (*CH, G + 4.3), WARM, 700, "night", 0.7, name="Chandelier")
light("point", (*W(9.3, 0), G + 5.2), WARM, 160, "night", 0.4, name="Lobby light")
light("point", (*W(18.4, 0), G + 5.8), WARM, 200, "night", 0.4, name="Lobby light")
s.prism(PLUSH, [W(7.6, -1.3), W(7.6, 1.3), W(back - 0.1, 1.3), W(back - 0.1, -1.3)][::-1], 0.012, 0.024, "z")


def palm(x, y, z, h=2.3, seed=0, m="Hotel palm"):
    """A parlour palm in a brass tub: arching fronds, each a rib with leaflets either side."""
    r = random.Random(seed)
    s.lathe(BRASS, x, y, [(0.20, z), (0.27, z + 0.38), (0.29, z + 0.42), (0.26, z + 0.42), (0.24, z + 0.36), (0.0, z + 0.36)], 10)
    for k in range(11):
        a = k * 2.4 + r.uniform(-0.3, 0.3); reach, top = r.uniform(0.55, 1.05), h * r.uniform(0.62, 1.0)
        u = Vector((math.cos(a), math.sin(a), 0)); w = Vector((-u.y, u.x, 0)); o = Vector((x, y, z + 0.36))
        p = [o + u * reach * t ** 1.7 + Vector((0, 0, (top - 0.36) * (1.25 * t - 0.45 * t ** 3.2))) for t in np.linspace(0, 1, 9)]
        s.tube(m, p[::2], 0.009, 3)
        for j in range(3, 9):
            d = (p[j] - p[j - 1]).normalized(); l = 0.34 * math.sin(math.pi * (j - 1.6) / 7.6) + 0.07
            for g in (-1, 1):
                e = p[j] + (w * g * 0.85 + d * 0.65 - Vector((0, 0, 0.30))) * l
                s.add(m, [tuple(p[j] - d * 0.028), tuple(p[j].lerp(e, 0.45) + d * 0.03), tuple(e), tuple(p[j].lerp(e, 0.4) - d * 0.03)], [(0, 1, 2, 3)])


LEAF = own("Hotel palm", None, 1.0, (0.030, 0.062, 0.020), 0.38, coat=0.25, dirt=0.4, stain=0.4, stain_scale=3)
for i, (al, ac) in enumerate(((9.6, -1.9), (9.6, 1.9), (15.6, -5.7), (15.6, 5.7), (20.3, -2.4), (20.3, 2.4))):
    palm(*W(al, ac), 0.012, 2.4, i, LEAF)


def sofa(al, ac, yaw, w=2.0):
    with s.turn(*W(al, ac), 0.012, yaw):
        s.block(PLUSH, -w / 2, w / 2, -0.42, 0.40, 0.14, 0.44, 0.05, "")
        s.prism(PLUSH, [(0.18, 0.40), (0.40, 0.40), (0.50, 0.95), (0.40, 1.0), (0.30, 0.92)], -w / 2, w / 2, "x", ends=2)
        for q in (-1, 1):
            s.prism(PLUSH, [(-0.42, 0.14), (0.42, 0.14), (0.42, 0.66), (-0.36, 0.62), (-0.42, 0.56)], *sorted((q * w / 2, q * (w / 2 + 0.14))), "x", ends=2)
        for q in (-1, 1):
            for g in (-0.36, 0.34):
                s.box(BRASS, q * w / 2 - 0.03, q * w / 2 + 0.03, g - 0.03, g + 0.03, 0, 0.14, "t")


sofa(14.2, -4.6, YAW - 62); sofa(14.2, 4.6, YAW + 62); sofa(16.6, -2.7, YAW + 20, 1.0); sofa(16.6, 2.4, YAW - 20, 1.0)
for al, ac in ((13.4, -3.5), (13.4, 3.5)):
    s.lathe(MARBLE, *W(al, ac), [(0.20, 0.012), (0.05, 0.06), (0.05, 0.50), (0.38, 0.53), (0.38, 0.57), (0, 0.57)], 12)
    s.lathe(BRASS, *W(al, ac), [(0.09, 0.57), (0.02, 0.60), (0.02, 0.88)], 8)
    s.lathe(OPAL, *W(al, ac), [(0.20, 0.86), (0.12, 1.12), (0.0, 1.13)], 10)

s.reach = 0


# ---------------------------------------------------------------- the upright sign: two faces, one to each road
NEON = "white"
SW, SZ0, SZ1 = 1.78, 9.3, 31.6                                 # half its width, its foot, its top
base_ = Vector(around(5.42, 0)); tip = Vector(around(5.42 + SW, 0)); lat = Vector((-math.sin(math.radians(OUT)), math.cos(math.radians(OUT))))
tri = [tuple(base_ - lat * SW), tuple(tip), tuple(base_ + lat * SW)]          # lat: toward higher angles, which is toward Park Row
s.prism(ENAMEL, tri, SZ0, SZ1, "z", ends=2)
for z0 in (SZ0 - 0.05, SZ1 - 0.02):
    q = [tuple(base_ - lat * (SW + 0.10) - lat * 0), tuple(tip + (tip - base_).normalized() * 0.12), tuple(base_ + lat * (SW + 0.10))]
    s.prism(BRASS, q, z0, z0 + 0.12, "z", ends=2)
for k, h in enumerate((0.5, 0.5, 0.6)):                        # it steps in at the top, like everything here
    f_ = 0.72 - k * 0.22
    c = (base_ * 2 + tip) / 3
    s.prism(ENAMEL, [tuple(c + (Vector(p) - c) * f_) for p in tri], SZ1 + 0.1 + k * 0.5, SZ1 + 0.1 + k * 0.5 + h, "z")
for z0 in np.linspace(SZ0 + 1.2, Z2 - 1.8, 5):                 # brackets back to the drum
    for q in (-1, 1):
        s.tube("Paint dark", [(*(base_ + lat * q * 1.1), z0), (*(V2(around(4.35, 0)) + lat * q * 1.1), z0)], 0.07, 4)
with shops.bags("Upright sign", fine=120) as (bag, fine_):
    for g in (-1, 1):
        mid_ = base_ + (tip - base_) / 2 + lat * g * SW / 2
        nrm = OUT + g * 45
        n_ = Vector((math.cos(math.radians(nrm)), math.sin(math.radians(nrm))))
        with bag.at(mid_.x, mid_.y, G, nrm + 90), fine_.at(mid_.x, mid_.y, G, nrm + 90):
            for i, c in enumerate("MERIDIAN"):
                zz = SZ1 - 2.10 - (i + 1) * 2.36 + 0.24
                shops.channel(bag, c, 0, -0.10, zz, 1.96, "chip:ivory", "steel", 0.10, fit=2.06)
                f_ = 2.04 if c == "M" else None
                shops.neon(bag, None, c, 0, -0.17, zz + 0.08, 1.80, NEON, r=0.040, back=0.07, fit=f_)
            shops.neon(bag, None, "HOTEL", 0, -0.10, SZ1 - 1.62, 1.0, "teal", r=0.040, back=0.08, fit=2.0)
            for x in (-SW * 0.707 + 0.12, SW * 0.707 - 0.12):
                bag.tube([(x, -0.07, SZ0 + 0.25), (x, -0.07, SZ1 - 0.2)], 0.026, "neon.teal", 4)
            for zz in (SZ0 + 0.25, SZ1 - 2.05, SZ1 - 0.2):
                bag.tube([(-SW * 0.707 + 0.12, -0.07, zz), (SW * 0.707 - 0.12, -0.07, zz)], 0.026, "neon.teal", 4)
        for zz in np.linspace(SZ0 + 2.5, SZ1 - 2.5, 6):
            p = mid_ + n_ * 1.3
            shops.ball(p.x, p.y, G + zz, "white", 150, 0.8, "Upright sign light")
        p = mid_ + n_ * 1.2
        shops.ball(p.x, p.y, G + SZ1 - 1.2, "teal", 70, 0.6, "Upright sign light")

# the one on the roof, read from the hill and from Station Road
nw = [f for f in AF if not f["radius"]][-1]
u = Vector((math.cos(math.radians(nw["yaw"])), math.sin(math.radians(nw["yaw"]))))
c = V2((nw["x"], nw["y"])) + u * (nw["length"] * 0.46) + Vector((-u.y, u.x)) * 1.1
with at(c.x, c.y, G + Z3, nw["yaw"]):
    shops.roof_sign("HOTEL MERIDIAN", 2.5, "red", 1.5, dead=(4,))

# ---------------------------------------------------------------- light on the stone: lamps on the ledges, throwing up
def uplight(f, x, z, out=0.40, watts=1500, top=22):
    a = math.radians(f["yaw"])
    if f["radius"]:
        return
    p = V2((f["x"], f["y"])) + Vector((math.cos(a), math.sin(a))) * x + Vector((math.sin(a), -math.cos(a))) * out
    with s.turn(p.x, p.y, z, f["yaw"]):
        s.box("Paint dark", -0.13, 0.13, -0.05, 0.08, 0.0, 0.16, "")
        s.tube("Paint dark", [(0, 0, 0.02), (0, out - 0.45, -0.02)], 0.025, 4)
        s.quad(OPAL, (-0.11, -0.03, 0.162), (0.11, -0.03, 0.162), (0.11, 0.06, 0.162), (-0.11, 0.06, 0.162))
    w = Vector((math.sin(a), -math.cos(a)))
    light("spot", (p.x, p.y, G + z + 0.25), kelvin(2900), watts, "night", 0.10, aim=(p.x - w.x * (out + 0.5), p.y - w.y * (out + 0.5), G + z + 17), angle=70, blend=0.9, name="Uplight")


for f, n, step in ((south, NS, 1), (west, NW, 1), (east, NE, 3)):
    for i in range(0 if f is not east else 1, n + 1, step):
        if f is south and i == 0 or f is west and i == n:
            continue
        uplight(f, min(max(f["length"] * i / n, 0.4), f["length"] - 0.4), Z1 + 0.32, 1.15, 9000 if f is not east else 4000)
for f in AF:                                                   # and the attic, from the terrace
    if not f["radius"] and f["length"] > 10:
        n = round(f["length"] / 3.05)
        for i in range(2, n, 3 if f is not AF[3] else 6):
            uplight(f, f["length"] * i / n, ZA + 0.05, 1.5, 1500, 8)
for d in (-60, -36, 36, 60):                                   # the drum, either side of the sign
    p, q = around(5.6, d), around(4.0, d)
    s.lathe("Paint dark", *p, [(0.0, Z1 + 0.30), (0.12, Z1 + 0.32), (0.12, Z1 + 0.5), (0, Z1 + 0.5)], 8)
    s.tube("Paint dark", [(*p, Z1 + 0.34), (*around(4.9, d), Z1 + 0.28)], 0.03, 4)
    light("spot", (*p, G + Z1 + 0.6), kelvin(2900), 8000, "night", 0.1, aim=(*q, G + Z1 + 17), angle=70, blend=0.9, name="Uplight")
with s.turn(apex["x"], apex["y"], 0, apex["yaw"]):              # the blunt end, by the north crossing
    s.bend = apex["radius"]
    for x in (apex["length"] * 0.26, apex["length"] * 0.74):
        s.box("Paint dark", x - 0.13, x + 0.13, -0.42, -0.28, Z1 + 0.30, Z1 + 0.46, "")
    s.bend = None
c_ = V2((apex["x"], apex["y"]))
for g in (-1, 1):
    q = V2(B) + Vector((0.3 if g > 0 else -2.4, 0.9 if g > 0 else 1.0)); q2 = V2(B) + Vector((-1.6, -2.6))
    light("spot", (q.x, q.y, G + Z1 + 0.6), kelvin(2900), 5000, "night", 0.1, aim=(q2.x, q2.y, G + Z1 + 19), angle=70, blend=0.9, name="Uplight")
for d in range(-150, 181, 60):                                 # the lounge, from the terrace
    p, q = around(5.35, d + 15), around(4.0, d + 15)
    if inside(p, APATH):
        continue
    light("spot", (*p, G + ZA + 0.4), kelvin(2700), 1500, "night", 0.1, aim=(*q, G + ZA + 9), angle=80, blend=0.9, name="Uplight")

# ---------------------------------------------------------------- what else stands on the roofs
with s.turn(124.5, 172.0, Z3, 90):
    F.penthouse(s, 0, 0, 0, 3.4, 5.0, 3.0, STONE, kind="lift")
F.roof_tank(s, 123.5, 180.5, Z3, 1.7, 3.0, 2.6)
F.aircon(s, 118.0, Z3, 168.5, "roof", 1.3, 0.9); F.aircon(s, 120.6, Z3, 168.7, "roof", 1.3, 0.9)
F.vents(s, 126.0, 187.5, Z3, 4, 1.4); F.vents(s, 113.0, 170.0, Z3, 3, 1.4)
F.skylight(s, 113.5, 173.8, Z3, 3.4, 2.0, True)
F.aerial(s, 126.6, 191.0, Z3, 5.5)
for x, y in ((111.0, 161.6), (119.5, 161.6), (129.3, 170.0), (129.3, 186.0)):              # box trees along the terrace
    s.box("Paint dark", x - 0.35, x + 0.35, y - 0.35, y + 0.35, ZA, ZA + 0.55, "b")

for d in (-28, 28):                                            # flags over the canopy, too wet to fly
    a, c = V2(around(4.6, d)), V2(around(6.9, d))
    s.tube(BRASS, [(*a, 7.9), (*c, 10.4)], 0.045, 6, caps=True)
    ball_(s, BRASS, c.x, c.y, 10.46, 0.10, 5, 8)
    e = (c - a) / 2.3
    v, n = [], 7
    for i in range(n):
        for j in range(4):
            t = 0.35 + 0.6 * i / (n - 1)
            p = a + (c - a) * t
            zz = 7.9 + 2.5 * t - j * 0.62 * (1 - 0.25 * math.sin(i * 1.3)) - (0.0 if j == 0 else 0.05)
            sw = 0.09 * math.sin(i * 2.1 + j * 0.7) * (j > 0)
            v.append((p.x + e.y * sw - e.x * 0.12 * j, p.y - e.x * sw - e.y * 0.12 * j, zz))
    s.add(ENAMEL if d < 0 else PLUSH, v, [(i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1) for i in range(n - 1) for j in range(3)])

# ---------------------------------------------------------------- the forecourt and the pavement
s.prism(PLUSH, [around(5.0, -11), around(9.6, -5.5), around(9.6, 5.5), around(5.0, 11)], 0.0, 0.014, "z")
for d, rr in ((-13, 6.0), (13, 6.0), (-8.4, 9.3), (8.4, 9.3)):   # brass posts and a rope each side of the carpet
    s.lathe(BRASS, *around(rr, d), [(0.17, 0), (0.17, 0.02), (0.03, 0.05), (0.03, 0.92), (0.055, 0.96), (0, 1.02)], 10)
for g in (-1, 1):
    a, c = Vector(around(6.0, 13 * g)), Vector(around(9.3, 8.4 * g))
    s.tube(PLUSH, [(*a.lerp(c, t), 0.86 - 0.95 * t * (1 - t)) for t in np.linspace(0, 1, 8)], 0.022, 5)


def tub_tree(x, y, z=0.0, seed=0):
    """A clipped bay in a square tub."""
    s.block("Paint dark", x - 0.32, x + 0.32, y - 0.32, y + 0.32, z, z + 0.58, 0.02, "b"); s.box("Paint dark", x - 0.32, x + 0.32, y - 0.1, y + 0.32, z, z + 0.58, "b")
    s.box(BRASS, x - 0.335, x + 0.335, y - 0.335, y + 0.335, z + 0.44, z + 0.49, "tb")
    s.tube("Old timber", [(x, y, z + 0.5), (x + 0.02, y, z + 1.4)], 0.035, 6)
    with at(x, y, G + z + 1.0):
        S.shrub(1.15, seed)


for i, d in enumerate((-50, -30, 30, 50)):
    tub_tree(*around(6.1, d), 0.0, i)
with s.turn(*around(6.2, 21), 0, OUT + 40):                    # the porter's trolley, left out
    for q in (-0.42, 0.42):
        for g in (-0.26, 0.26):
            s.lathe("Paint dark", q, g, [(0.05, 0.0), (0.05, 0.10), (0, 0.10)], 6)
    s.box(BRASS, -0.52, 0.52, -0.34, 0.34, 0.14, 0.19, "")
    s.box(PLUSH, -0.49, 0.49, -0.31, 0.31, 0.19, 0.205, "b")
    for g in (-0.31, 0.31):
        s.tube(BRASS, [(-0.49, g, 0.19), (-0.49, g, 1.45)] + [(0.49 * math.cos(t) * -1, g * (1 - 0.35 * math.sin(t)), 1.45 + 0.42 * math.sin(t)) for t in np.linspace(0.3, math.pi - 0.3, 7)] + [(0.49, g, 1.45), (0.49, g, 0.19)], 0.02, 6)
    s.block("Hotel plush", -0.40, 0.30, -0.25, 0.22, 0.21, 0.42, 0.02, ""); s.block("Paint colour", -0.34, 0.22, -0.18, 0.16, 0.42, 0.60, 0.02, "")
    with s.near(35):
        for x in (-0.25, 0.12):
            s.box(BRASS, x, x + 0.04, -0.262, -0.25, 0.30, 0.36, "k")
with s.turn(*around(5.6, -24), 0, OUT + 90 - 24):              # the doorman's desk, a lamp and an umbrella stand
    s.prism(ENAMEL, [(-0.22, 0.06), (0.22, 0.06), (0.22, 1.02), (-0.22, 1.12)], -0.30, 0.30, "x", ends=2)
    s.box("Paint dark", -0.33, 0.33, -0.25, 0.25, 0, 0.07, "b")
    s.prism(BRASS, [(-0.27, 1.14), (0.27, 1.02), (0.27, 1.05), (-0.27, 1.17)], -0.34, 0.34, "x", ends=2)
    s.box(BRASS, -0.17, 0.17, -0.232, -0.22, 0.45, 0.72, "k")
    s.lathe(BRASS, 0.62, 0.0, [(0.13, 0), (0.15, 0.55), (0.13, 0.55), (0.12, 0.1)], 10)
    for k, (q, t) in enumerate(((0.05, 0.1), (-0.05, -0.08), (0.0, 0.12))):
        s.tube("Paint dark" if k else "Paint colour", [(0.62 + q, t * 0.4, 0.1), (0.62 + q * 1.6, t, 0.95)], 0.022, 5, caps=True)
s.flush("Hotel")


def by(f, x, out, z=G, turn=0):
    """Out on the pavement in front of a face: x along it, out from the wall."""
    a = math.radians(f["yaw"])
    p = V2((f["x"], f["y"])) + Vector((math.cos(a), math.sin(a))) * x + Vector((math.sin(a), -math.cos(a))) * out
    return at(p.x, p.y, z, f["yaw"] + turn)


with near(70):
    with by(south, 24.2, 2.9): S.hydrant("red")
    with by(south, 15.6, 2.95): S.parking_meter()
    with by(south, 21.0, 2.95): S.parking_meter()
    with by(south, 10.2, 2.9): S.bin_cast("black")
    with by(west, 12.5, 2.9): S.mailbox("blue")
    with by(west, 24.0, 2.95): S.bin_cast("black")
    with by(west, 34.0, 2.95): S.parking_meter(True)
    for x in (9.0, 28.6):
        with by(west, x, 2.75):
            S.tree_grate(1.2); S.tree("lime", 7.6, int(x), 0.5, wall=2.55)
    with by(east, 15.8, 1.0): S.dumpster("green")
    with by(east, 12.9, 0.75): S.sacks(4, 3)
    with by(east, 28.5, 0.7): S.crates(4, 5)
    with by(east, 23.0, 0.65): S.pallets(4, 2)
bw = west["length"] / NW
with by(west, 6.5 * bw + 1.75, 0.0): shops.blade_sign("LONG BAR", 3.1, 1.15, 0.62, 1.1, "board", True, "black", "gilt")
with by(west, 6.5 * bw, 0.0): shops.neon_sign("glass", 0.62, 4.35, board=False, y=0.20)
def lantern(f, x, watts=150):
    """A bronze bracket and a square opal lantern on the pier between two arches."""
    a = math.radians(f["yaw"])
    p = V2((f["x"], f["y"])) + Vector((math.cos(a), math.sin(a))) * x
    n = Vector((math.sin(a), -math.cos(a)))
    with s.turn(p.x, p.y, 0, f["yaw"]):
        s.box("Paint dark", -0.13, 0.13, -0.09, -0.04, 2.75, 3.75, "k")
        s.box("Paint dark", -0.03, 0.03, -0.42, -0.09, 3.60, 3.66, "k")
        s.box("Paint dark", -0.03, 0.03, -0.30, -0.09, 2.86, 2.91, "k")
        for q, z0, z1 in ((0.15, 2.82, 2.89), (0.17, 3.50, 3.56), (0.10, 3.56, 3.64)):
            s.box("Paint dark", -q, q, -0.33 - q, -0.33 + q, z0, z1, "")
        s.box(OPAL, -0.115, 0.115, -0.445, -0.215, 2.89, 3.50, "tb")
        with s.near(45):
            for u in (-0.125, 0.125):
                for v in (-0.455, -0.205):
                    s.box("Paint dark", u - 0.014, u + 0.014, v - 0.014, v + 0.014, 2.89, 3.50, "tb")
            s.lathe("Paint dark", 0, -0.33, [(0, 2.70), (0.035, 2.73), (0.02, 2.77), (0.09, 2.82)], 6)
    q = p + n * 0.72
    light("point", (q.x, q.y, G + 3.2), kelvin(2600), watts, "night", 0.18, name="Wall lantern")


for i in (1, 3, 5, 7):
    lantern(south, south["length"] * i / NS)
for i in (2, 5, 9, 11, 13):
    lantern(west, west["length"] * i / NW)
for i in (1, 3):
    lantern(east, east["length"] * i / NE, 110)
s.flush("Hotel")

# a taxi waiting where the porters can see it, a guest's car behind
u = Vector((math.cos(math.radians(west["yaw"])), math.sin(math.radians(west["yaw"])))); o_ = Vector((math.sin(math.radians(west["yaw"])), -math.cos(math.radians(west["yaw"]))))
def kerb(d, out):
    """d metres up Station Road from the point of the wedge, out from the building line."""
    p = V2(A) - u * d + o_ * out
    return p.x, p.y
parked("taxi", *kerb(17.0, 3.6 + 1.08), 0.0, west["yaw"] + 90 + 180 + 1.2)
parked("coupe", *kerb(24.0, 3.6 + 1.02), 0.0, west["yaw"] + 90 + 180 - 0.8)
sound("hotel sign", (*around(6.5, 0), 12), "loop_neon", 0.5)
sound("hotel gutter", (131.5, 170, 1), "loop_downpipe", 0.5)

# ---------------------------------------------------------------- looking
shot("prow", (78.5, 152.5, 1.4), (*around(4.5, 0), 11.5), 20, res=(4, 5))
shot("door", (*around(17.5, -16), 1.75), (*around(3, 0), 3.6), 26)
shot("near", (*around(10.5, 12), 1.75), (*around(0, 0), 2.6), 22)
shot("lobby", (*around(3.4, 0), 1.75), (*W(back, 0.5), 2.6), 20)
shot("station", (30, 109, 1.4), (*around(4.5, 0), 17), 35, res=(3, 4))
shot("farsouth", (-72.5, 2.0, 1.5), (*around(4.5, 0), 14), 85)
shot("park", (120, 151.5, 1.4), (100, 160, 9), 20)
shot("exchange", (141.5, 153, 1.4), (131, 172, 9), 20)
shot("exchange2", (138.5, 199, 1.4), (131, 180, 6), 20)
shot("north", (137, 226, 1.4), (124, 197, 14), 22, res=(4, 5))
shot("northwest", (99.5, 190.5, 1.4), (108, 176, 9), 18)
shot("pave", (103.5, 157.4, 1.76), (112, 160.5, 4.2), 20)
shot("hill", (60, 330, 40), (110, 178, 26), 50)
shot("above", (66, 130, 62), (112, 178, 18), 30)
shot("above2", (160, 215, 66), (117, 176, 22), 30)
shot("crown", (74, 138, 30), (*around(0, 0), 41), 50, res=(4, 5))
import _lamps; _lamps.night()
done({"Hotel panelling": "Hotel panelling", "Old timber": "Hotel panelling", "Street timber": "Hotel panelling", "Paint colour": "Hotel enamel", "Neon amber": "Neon red", "Shop art lit": "Shop art", "Paint cream": "Stucco cream"})
