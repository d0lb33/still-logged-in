"""The harbour side of the street, opposite the Marlow: the quay, Maya's front door beside the bakery, the water, and what closes the road at both ends.
x -45..45, kerb y -23.5, railing y -27.05, quay wall y -27.75, water z -1.6. The road itself (y -23.5 to -4.9) belongs to the street.

  STREET=1 SHOT=home,road ...    also puts the approved street in the picture, only for looking; it is never saved with the room."""
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
import kit as K  # noqa: E402
from kit import *  # noqa: E402,F403

zone("quay", layers=("night", "sign"), exposure=0.3, kelvin_=4100, air=(0.006, 0.012, 0.022), haze=0.003)
rng = random.Random(1108)
G, KERB, RAIL, EDGE, SEA = 0.16, -23.5, -27.05, -27.75, -1.6
FRONT, HX0, HX1, BACK = -27.0, -13.0, -7.0, -36.5       # Maya's building
FUT = "/System/Library/Fonts/Supplemental/Futura.ttc"
WARM, HOT = kelvin(2350), kelvin(2700)

# ================================================================ surfaces
setts = mat("Wet setts", "own_alley_setts", 5.0, None, (0.0, 1.0), mirror=1.0, coat=0.35, dirt=0.35, stain=0.15, stain_scale=0.35)
stone = mat("Wet granite", "concrete_wall_007", 2.3, (0.085, 0.080, 0.072), (0.08, 0.55), normal=2.6, coat=0.35, mirror=0.7, dirt=0.6, wear=0.15, stain=0.55, stain_scale=1.4)
dressed = mat("Sooted stone", "concrete_wall_004", 2.0, (0.21, 0.185, 0.145), (0.3, 0.8), normal=1.0, coat=0.15, dirt=0.65, wear=0.1, stain=0.55, stain_scale=1.5)
brick = mat("House brick", "worn_brick_wall", 2.1, (0.135, 0.066, 0.045), (0.25, 0.9), normal=1.3, coat=0.2, dirt=0.55, stain=0.5, stain_scale=0.5)
brick2 = mat("Row brick", "factory_brick", 1.9, (0.088, 0.055, 0.042), (0.25, 0.9), normal=1.3, coat=0.2, dirt=0.4, stain=0.6, stain_scale=0.4)
render_ = mat("Row render", "worn_plaster_wall", 3.1, (0.125, 0.108, 0.086), (0.3, 0.9), normal=1.2, coat=0.15, dirt=0.4, stain=0.6, stain_scale=0.4)
clap = mat("Clapboard", "../art/quay_paint", 0.5, (0.105, 0.118, 0.115), (0.3, 0.75), normal=1.0, coat=0.15, dirt=0.5, wear=0.3, stain=0.55, stain_scale=0.7)
iron = mat("Harbour iron", "green_metal_rust", 0.9, (0.020, 0.021, 0.023), (0.16, 0.6), metal=0.35, normal=0.8, coat=0.45, dirt=0.4, wear=0.9, stain=0.4, stain_scale=3)
rust = mat("Rusted iron", "rusty_metal_04", 1.1, (0.105, 0.046, 0.024), (0.3, 0.9), metal=0.3, normal=0.8, coat=0.2, dirt=0.5, wear=0.3)
shop = mat("Shopfront paint", "../art/quay_paint", 0.5, (0.014, 0.036, 0.029), (0.14, 0.42), normal=0.7, coat=0.5, dirt=0.5, wear=0.9, low=0.45, stain=0.25, stain_scale=2)
door_p = mat("Maya's door paint", "../art/quay_paint", 0.5, (0.46, 0.235, 0.022), (0.14, 0.42), normal=0.8, coat=0.5, dirt=0.6, wear=0.3, low=0.4, stain=0.2, stain_scale=2.2)
white = mat("Window paint", "../art/quay_paint", 0.5, (0.40, 0.38, 0.32), (0.25, 0.6), normal=0.9, coat=0.25, dirt=0.65, wear=0.2, stain=0.35, stain_scale=1.8)
brass = mat("Door brass", None, 1, (0.80, 0.50, 0.19), 0.24, metal=0.75, coat=0.3, dirt=0.5, wear=0.3, stain=0.35, stain_scale=9)
lead = mat("Lead", None, 1, (0.060, 0.064, 0.070), 0.42, metal=0.4, coat=0.3, dirt=0.4, stain=0.5, stain_scale=2)
timber = mat("Sea timber", "wood_floor_worn", 1.6, (0.055, 0.046, 0.036), (0.2, 0.75), normal=1.1, coat=0.3, dirt=0.55, wear=0.3, stain=0.5, stain_scale=1.6)
slat = mat("Bench slats", "wood_table_worn", 1.3, (0.115, 0.058, 0.026), (0.12, 0.5), normal=0.7, coat=0.55, dirt=0.4, wear=0.5, stain=0.3, stain_scale=3, grain=True)
gap = mat("Dark", None, 1, (0.004, 0.004, 0.005), 0.8, dirt=0, stain=0)
sea = mat("Harbour water", "../art/quay_water", 14.0, (0.0025, 0.0055, 0.0065), (0.03, 0.13), normal=1.0, dirt=0, stain=0)
far = mat("Far shore", None, 1, (0.010, 0.012, 0.014), 0.9, dirt=0, stain=0.3, stain_scale=0.2)
signs = mat("Painted boards", image=ART / "quay_signs.png", rough=0.42, coat=0.3, dirt=0.35, stain=0.15)
board = mat("Town noticeboard", image=ART / "quay_board.png", rough=0.7, dirt=0.0, stain=0.0)
hull = mat("Hull paint", "../art/quay_paint", 0.5, (0.012, 0.050, 0.042), (0.10, 0.40), normal=0.6, coat=0.6, dirt=0.35, stain=0.45, stain_scale=1.2)
cabin = white
rubber = mat("Tyre", None, 1, (0.014, 0.014, 0.015), 0.5, coat=0.3, dirt=0.4, stain=0.3, stain_scale=6)
rope = mat("Rope", "hessian_230", 0.12, (0.20, 0.15, 0.085), (0.6, 1.0), normal=1.0, dirt=0.5, stain=0.4, stain_scale=5)
trap = mat("Trap wire", None, 1, (0.10, 0.085, 0.018), 0.45, coat=0.4, dirt=0.3, stain=0.3, stain_scale=5)
buoy_o = mat("Buoy orange", None, 1, (0.55, 0.10, 0.018), 0.5, coat=0.3, dirt=0.4, stain=0.35, stain_scale=9)
leaf_m = mat("Wet leaf", None, 1, (0.095, 0.044, 0.012), 0.22, coat=0.8, dirt=0.2, stain=0.6, stain_scale=11)
paper = mat("Paper", None, 1, (0.60, 0.55, 0.45), 0.6, dirt=0.3, stain=0.25, stain_scale=12)
cloth = mat("Curtain", None, 1, (0.33, 0.17, 0.075), 0.95, sheen=0.3, dirt=0.4, stain=0.25, stain_scale=2)
bread = mat("Crust", "leather_red_02", 0.4, (0.24, 0.115, 0.040), (0.5, 0.9), normal=0.7, dirt=0.4, stain=0.4, stain_scale=14)
pane = glass("Old window", (0.70, 0.74, 0.72), dirt=0.14, rough=0.03, rain=True)
clear = glass("Lantern glass", (0.93, 0.90, 0.84), dirt=0.55, rough=0.05)
flame = glow("Lantern flame", WARM, 260, "night")
hall = glow("Hall bulb", kelvin(2450), 26, "night")
lit_w = glow("Lamplit blind", kelvin(2300), 0.85, "night")
lit_c = glow("Late window", kelvin(2900), 0.32, "night")
far_w = glow("Far window", kelvin(2450), 9.0, "night")
beacon = glow("Harbour light", (1.0, 0.90, 0.70), 160, "night")
red_l, green_l = glow("Port light", (1.0, 0.045, 0.02), 55, "night"), glow("Starboard light", (0.04, 1.0, 0.35), 40, "night")


# ================================================================ tools
def cube(x0, x1, y0, y1, z0, z1):
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    return v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]


def rod(pts, r, n=6, loop=False, taper=None):
    """A round bar through points."""
    pts = [Vector(p) for p in pts]
    k, v, f = len(pts), [], []
    a = pts[1] - pts[0]
    s = a.cross(Vector((0.31, 0.17, 0.93)))
    s = (s if s.length > 1e-4 else a.cross(Vector((1, 0, 0)))).normalized()
    for i, p in enumerate(pts):
        a = ((pts[(i + 1) % k] - pts[i - 1]) if loop else (pts[min(k - 1, i + 1)] - pts[max(0, i - 1)])).normalized()
        s = (s - a * s.dot(a)).normalized()
        t = a.cross(s)
        q = r * (taper[i] if taper else 1)
        v += [tuple(p + (s * math.cos(b) + t * math.sin(b)) * q) for b in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    for i in range(1, k + (1 if loop else 0)):
        a_, b_ = (i - 1) * n, (i % k) * n
        f += [(a_ + j, a_ + (j + 1) % n, b_ + (j + 1) % n, b_ + j) for j in range(n)]
    if not loop:
        f += [tuple(range(n))[::-1], tuple(range((k - 1) * n, k * n))]
    return v, f


def bar(p, q, w, d=None, up=(0, 0, 1)):
    """A square bar between two points."""
    d = d or w
    p, q, u = Vector(p), Vector(q), Vector(up)
    a = (q - p).normalized()
    if abs(a.dot(u)) > 0.98:
        u = Vector((1, 0, 0))
    s = a.cross(u).normalized()
    t = s.cross(a)
    v = [tuple(c + s * (i * w / 2) + t * (j * d / 2)) for c in (p, q) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def turned(profile, loc, n=16, tilt=None):
    """A lathe for soup: profile of (radius, z)."""
    m = Matrix.Translation(loc) @ (tilt or Matrix.Identity(4))
    v = [tuple(m @ Vector((r * math.cos(a), r * math.sin(a), z))) for r, z in profile for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    return v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(profile) - 1) for i in range(n)]


def sag(a, b, drop, n=14):
    """A rope or chain hanging between two points."""
    a, b = Vector(a), Vector(b)
    return [tuple(a.lerp(b, t) - Vector((0, 0, drop * (1 - (2 * t - 1) ** 2)))) for t in np.linspace(0, 1, n)]


_stock = {}


def add(group, m, *pieces):
    """Collect small parts; each group becomes one object a material."""
    _stock.setdefault((group, m.name), []).extend(pieces)


def flush(group, nodes=None, smooth=38, move=None):
    out = []
    for (g, m), pieces in list(_stock.items()):
        if g != group:
            continue
        v, f = [], []
        for vv, ff in pieces:
            n = len(v)
            v += [tuple(p) for p in vv]
            f += [tuple(i + n for i in q) for q in ff]
        if move:
            v = [tuple(move @ Vector(p)) for p in v]
        out.append(mesh(v, f, bpy.data.materials[m], g + " " + m, smooth=smooth))
        del _stock[g, m]
    if nodes:
        node(nodes, out)
    return out


def decal(corners, rect, m=None, name="Sign", size=(2048, 1536)):
    """Part of a picture on four corners, given from bottom left going round. rect: left, top, right, bottom in pixels."""
    o = mesh(corners, [(0, 1, 2, 3)], m or signs, name)
    t = o.data.uv_layers.new(name="Tile")
    l, tp, r, b = rect[0] / size[0], 1 - rect[1] / size[1], rect[2] / size[0], 1 - rect[3] / size[1]
    for i, q in enumerate(((l, b), (r, b), (r, tp), (l, tp))):
        t.data[i].uv = q
    o["own"] = True
    return o


class Wall:
    """An upright face to build on. s runs along it, left to right as you look at it; o is out toward you."""
    def __init__(self, x, y, face, group):
        self.o, self.g = Vector((x, y, 0)), group
        self.n = Vector({"+y": (0, 1, 0), "-y": (0, -1, 0), "+x": (1, 0, 0), "-x": (-1, 0, 0)}[face])
        self.u = Vector((-self.n.y, self.n.x, 0))

    def p(self, s, o, z):
        return tuple(self.o + self.u * s + self.n * o + Vector((0, 0, z)))

    def block(self, m, s0, s1, o0, o1, z0, z1):
        v, f = cube(s0, s1, -o1, -o0, z0, z1)
        add(self.g, m, ([self.p(a, -b, c) for a, b, c in v], f))

    def sheet(self, m, s0, s1, o, z0, z1):
        add(self.g, m, ([self.p(s0, o, z0), self.p(s1, o, z0), self.p(s1, o, z1), self.p(s0, o, z1)], [(0, 1, 2, 3)]))

    def face(self, m, s0, s1, z0, z1, holes=(), deep=0.16, side=None):
        """The wall itself with holes (s0, s1, z0, z1), each lined to `deep`."""
        S = sorted({s0, s1, *[min(max(v, s0), s1) for h in holes for v in h[:2]]})
        Z = sorted({z0, z1, *[min(max(v, z0), z1) for h in holes for v in h[2:4]]})
        idx, v, f = {}, [], []

        def pt(s, z):
            if (s, z) not in idx:
                idx[s, z] = len(v)
                v.append(self.p(s, 0, z))
            return idx[s, z]
        for a, b in zip(S, S[1:]):
            for c, d in zip(Z, Z[1:]):
                if not any(h[0] < (a + b) / 2 < h[1] and h[2] < (c + d) / 2 < h[3] for h in holes):
                    f.append((pt(a, c), pt(b, c), pt(b, d), pt(a, d)))
        add(self.g, m, (v, f))
        for a, b, c, d in [h[:4] for h in holes]:
            q = [(a, c), (b, c), (b, d), (a, d)]
            vv = [self.p(s, o, z) for s, z in q for o in (0, -deep)]
            add(self.g, side or m, (vv, [(2 * i, 2 * i + 1, 2 * ((i + 1) % 4) + 1, 2 * ((i + 1) % 4)) for i in range(4)]))

    def sash(self, s0, s1, z0, z1, lit=None, deep=0.16, bars=1, frame=None, plain=False, head=True):
        """A sash window in a hole: box frame, two sashes, glazing bars, glass, sill, lintel, and a room or a blind behind."""
        m = frame or white
        w, h, mid = s1 - s0, z1 - z0, (z0 + z1) / 2
        o = -deep + 0.03
        for a, b in ((s0, s0 + 0.055), (s1 - 0.055, s1)):
            self.block(m, a, b, o - 0.05, o + 0.02, z0, z1)
        for a, b, k in ((z0, z0 + 0.085, 0.0), (mid - 0.022, mid + 0.022, 0.012), (z1 - 0.06, z1, 0.02)):
            self.block(m, s0 + 0.05, s1 - 0.05, o - 0.05 + k, o + k, a, b)
        for k in range(bars):
            c = s0 + w * (k + 1) / (bars + 1)
            self.block(m, c - 0.011, c + 0.011, o - 0.04, o - 0.008, z0 + 0.08, z1 - 0.05)
        if not plain:
            for c in (z0 + 0.085 + (mid - z0) * 0.46, mid + (z1 - mid) * 0.48):
                self.block(m, s0 + 0.05, s1 - 0.05, o - 0.04, o - 0.010, c - 0.010, c + 0.010)
        self.sheet(pane, s0 + 0.05, s1 - 0.05, o - 0.028, z0 + 0.06, z1 - 0.04)
        self.block(dressed, s0 - 0.09, s1 + 0.09, -deep + 0.02, 0.075, z0 - 0.095, z0)
        if head:
            self.block(dressed, s0 - 0.12, s1 + 0.12, -0.02, 0.025, z1, z1 + 0.20)
        if lit:                       # lamplight on a blind, between curtains that were never quite drawn
            low = z0 + h * rng.choice((0.0, 0.0, 0.12, 0.3))
            self.sheet(lit, s0, s1, -deep - 0.16, low, z1)
            gapw = w * rng.uniform(0.10, 0.36)
            c = (s0 + s1) / 2 + w * rng.uniform(-0.08, 0.08)
            for q, e in ((s0 - 0.02, c - gapw), (s1 + 0.02, c + gapw)):
                n, v = 12, []
                for j in range(5):
                    k = 1 - (0.10 if q < c else 0.03) * math.sin(math.pi * j / 4) - 0.05 * j / 4
                    v += [self.p(q + (e - q) * i / n * k, -deep - 0.11 - 0.020 * math.sin(i * 1.9 + j * 0.2), z1 - (z1 - z0) * j / 4) for i in range(n + 1)]
                add(self.g, cloth, (v, [(j * 13 + i, j * 13 + i + 1, j * 13 + i + 14, j * 13 + i + 13) for j in range(4) for i in range(n)]))
            if rng.random() < 0.6:
                x = s0 + w * rng.uniform(0.3, 0.7)
                add(self.g, gap, turned([(0.05, 0), (0.07, 0.13), (0.0001, 0.13)], self.p(x, -deep - 0.08, z0), 10), *[rod([self.p(x, -deep - 0.08, z0 + 0.12), self.p(x + 0.13 * math.cos(q), -deep - 0.08, z0 + 0.27 + 0.05 * math.sin(3 * q))], 0.012, 4) for q in np.linspace(0, 6.28, 7)])
        self.sheet(gap, s0 - 0.05, s1 + 0.05, -deep - 0.45, z0 - 0.05, z1 + 0.05)

    def crown(self, m, s0, s1, z, out=0.32):
        """Cornice in four steps with a gutter line."""
        for k, (a, b, o) in enumerate(((0, 0.07, 0.10), (0.07, 0.13, 0.17), (0.13, 0.24, 0.72), (0.24, 0.31, 1.0))):
            self.block(m, s0, s1, -0.02, out * o, z + a, z + b)
        n = int((s1 - s0) / 0.42)
        for i in range(n):
            c = s0 + (i + 0.5) * (s1 - s0) / n
            self.block(m, c - 0.05, c + 0.05, 0.0, out * 0.62, z + 0.0, z + 0.13)


# ================================================================ the ground: kerb, setts, flags along the houses, coping along the water
def slabs(name, x0, x1, y0, y1, long, m, top=G, deep=0.24, jitter=0.004, joint=0.008):
    x = x0
    while x < x1 - 0.05:
        w = min(long * rng.uniform(0.75, 1.25), x1 - x)
        if x1 - x - w < 0.3:
            w = x1 - x
        o = box(x + w / 2, (y0 + y1) / 2, top - deep, w - joint, y1 - y0 - joint, deep + rng.uniform(-jitter, jitter), m, 0.012, name, 2,
                rot=(rng.uniform(-0.0012, 0.0012), rng.uniform(-0.0015, 0.0015), 0))
        x += w


slabs("Kerb", -16, 16, KERB, KERB + (-0.30), 1.15, stone, G + 0.001)
for s in (-1, 1):
    box(s * 30.5, KERB - 0.15, G - 0.24, 29.0, 0.30, 0.24, stone, 0.012, "Far kerb")
mesh([(x, y, G - 0.002 - (0.010 if y < -26.2 or y > -23.9 else 0)) for y in (-27.75, -26.42, -25.0, -23.79) for x in (-45, -20, 20, 45)],
     [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(3) for i in range(3)], setts, "Setts")
slabs("Flags", -16, HX1, -27.0, -26.42, 0.95, stone, G + 0.002)
box(-30.5, -26.71, G - 0.2, 29.0, 0.58, 0.2, stone, 0.01, "Far flags")
slabs("Coping", HX1, 14.4, EDGE, -26.93, 1.35, stone, G + 0.006, 0.34)
box(33.8, (EDGE - 26.93) / 2, G - 0.34, 22.4, 0.82, 0.34, stone, 0.012, "Far coping")
box(18.5, -27.05, G - 0.24, 8.2, 0.24, 0.236, stone, 0.01, "Slip sill")
mesh([(HX1, EDGE + 0.02, 0.1), (HX1, EDGE + 0.02, -2.2), (45, EDGE + 0.02, -2.2), (45, EDGE + 0.02, 0.1)], [(0, 1, 2, 3)], stone, "Quay wall")
# Iron let into the stones: two gullies, a stopcock lid, a rail nobody lifted.
for x, y in ((-3.2, -23.98), (7.6, -23.98), (-10.6, -23.98)):
    add("Gully", iron, cube(x - 0.29, x + 0.29, y - 0.17, y - 0.145, 0.10, G + 0.003), cube(x - 0.29, x + 0.29, y + 0.145, y + 0.17, 0.10, G + 0.003),
        cube(x - 0.29, x - 0.265, y - 0.15, y + 0.15, 0.10, G + 0.003), cube(x + 0.265, x + 0.29, y - 0.15, y + 0.15, 0.10, G + 0.003),
        *[cube(x - 0.235 + k * 0.047 - 0.012, x - 0.235 + k * 0.047 + 0.012, y - 0.15, y + 0.15, 0.12, G + 0.001) for k in range(11)])
    add("Gully", gap, ([(x - 0.27, y - 0.15, G + 0.0004), (x + 0.27, y - 0.15, G + 0.0004), (x + 0.27, y + 0.15, G + 0.0004), (x - 0.27, y + 0.15, G + 0.0004)], [(0, 1, 2, 3)]))
flush("Gully")
box(-6.1, -25.4, G - 0.05, 0.24, 0.17, 0.054, iron, 0.004, "Stopcock lid")

# ================================================================ lanterns, the same as the ones across the road
parts_ = kit("street_lamp_01")
for o in parts_.values():
    for i, m in enumerate(o.data.materials):
        if "bulb" in m.name:
            o.data.materials[i] = flame
        elif "glass" in m.name:
            o.data.materials[i] = clear
LAMPS = ((-9.40, -24.02, 0.12, 0.42), (5.0, -24.02, -0.1, 0.42), (-20.6, -24.0, 0.3, 0.10), (19.6, -24.0, 0.8, 0.10), (-33.5, -24.0, 0.1, 0.07), (33.0, -24.0, 0.1, 0.07))
for x, y, t, keep in LAMPS:
    for c in place("street_lamp_01", (x, y, G), t, 1.12, wet=0.6).children:
        c.modifiers.new("Lighter", "DECIMATE").ratio = keep
    light("point", (x, y, G + 3.45), 2350, 420, "night", 0.06, name="Lantern")

# ================================================================ harbour railing
def railing(x0, x1, y, n, fine=True):
    step = (x1 - x0) / n
    post = [(0.0001, 1.235), (0.022, 1.228), (0.040, 1.205), (0.046, 1.178), (0.040, 1.150), (0.022, 1.130), (0.030, 1.118), (0.040, 1.108), (0.040, 1.060), (0.030, 1.050),
            (0.026, 1.030), (0.028, 0.66), (0.040, 0.645), (0.040, 0.605), (0.028, 0.590), (0.033, 0.20), (0.050, 0.17), (0.056, 0.13), (0.056, 0.05), (0.080, 0.035), (0.084, 0.0)][::-1]
    if not fine:
        post = [(0.05, 0.0), (0.03, 0.2), (0.027, 1.1), (0.045, 1.16), (0.03, 1.22), (0.0001, 1.235)]
    for i in range(n + 1):
        x = x0 + i * step
        add("Railing", iron, turned(post, (x, y, G), 18 if fine else 8))
        if fine:
            for a in range(4):
                add("Railing", iron, turned([(0.0085, 0.036), (0.0085, 0.045), (0.0001, 0.047)], (x + 0.066 * math.cos(a * 1.571 + 0.785), y + 0.066 * math.sin(a * 1.571 + 0.785), G), 6))
    bend = [0.006 * math.sin(k * 2.7) for k in range(n + 1)]
    for z, r in ((1.085, 0.026), (0.625, 0.017), (0.17, 0.017)):
        add("Railing", iron, rod([(x0 + i * step, y + (bend[i] if i % 3 == 1 else 0), G + z) for i in range(n + 1)], r, 10 if fine else 5))
    if fine:                          # rings between the rails, like links of a cable; two have been knocked out
        gone = {17, 31}
        c = 0
        for i in range(n):
            for k in range(4):
                c += 1
                if c in gone:
                    continue
                cx, rr = x0 + i * step + step * (k + 0.5) / 4, 0.207
                add("Railing", iron, rod([(cx + rr * math.cos(a), y, G + 0.853 + rr * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 22, endpoint=False)], 0.0095, 5, True))
            for k in range(1, 4):
                cx = x0 + i * step + step * k / 4
                add("Railing", iron, rod([(cx, y, G + 0.185), (cx, y, G + 0.612)], 0.008, 5))


railing(-6.90, 14.10, RAIL, 10)
railing(23.0, 45, RAIL, 9, False)
flush("Railing")
use("rail", (-1.2, RAIL, G + 1.0), (3.4, 0.3, 0.7), "The harbour", 1.8)

# ================================================================ iron bollards at the kerb with chain, mooring bollards at the water
def bollard(x, y):
    p = [(0.0001, 0.93), (0.035, 0.925), (0.062, 0.90), (0.070, 0.865), (0.060, 0.835), (0.048, 0.82), (0.062, 0.805), (0.066, 0.785), (0.058, 0.77), (0.056, 0.70), (0.068, 0.24), (0.088, 0.22), (0.095, 0.19), (0.095, 0.05), (0.115, 0.04), (0.118, 0.0)]
    lathe(p[::-1], iron, "Bollard", 28, 35, loc=(x, y, G))
    add("Bollard ribs", iron, *[bar((x + 0.060 * math.cos(a), y + 0.060 * math.sin(a), G + 0.68), (x + 0.071 * math.cos(a), y + 0.071 * math.sin(a), G + 0.26), 0.012, 0.012) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)])


def chain(a, b, drop, r=0.0055, link=0.052):
    pts = [Vector(p) for p in sag(a, b, drop, 60)]
    run, k, last = 0.0, 0, pts[0]
    out = []
    for p, q in zip(pts, pts[1:]):
        run += (q - p).length
        if run >= link * 0.74:
            run, d = 0.0, (q - p).normalized()
            side = (d.cross(Vector((0, 0, 1))).normalized() if k % 2 else d.cross(d.cross(Vector((0, 0, 1)))).normalized())
            out.append(rod([p + d * (link / 2 - 0.012) * math.cos(t) * 1.0 + side * 0.014 * math.sin(t) for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)], r, 4, True))
            k += 1
    return out


B = [(-5.35, -23.99), (-1.55, -23.99), (1.75, -23.99), (8.7, -23.99), (12.0, -23.99)]
for p in B:
    bollard(*p)
for a, b in ((B[0], B[1]), (B[2], None), (B[3], B[4])):
    if b:
        add("Chain", iron, *chain((a[0] + 0.065, a[1], G + 0.79), (b[0] - 0.065, b[1], G + 0.79), 0.30))
flush("Chain")
flush("Bollard ribs")
MOOR = ((-4.4, -27.42), (2.35, -27.42), (12.9, -27.42))
for x, y in MOOR:
    lathe([(0.23, 0.0), (0.23, 0.03), (0.165, 0.05), (0.135, 0.12), (0.125, 0.26), (0.15, 0.33), (0.205, 0.365), (0.215, 0.395), (0.19, 0.425), (0.0001, 0.445)], iron, "Mooring bollard", 32, 35, loc=(x, y, G))

# ================================================================ a bench that faces the picture house
def bench(x, y, face, group="Bench"):
    s = 1 if face == "+y" else -1
    P = lambda a, b, c: (x + a, y + s * b, G + c)
    for q in (-0.78, 0.0, 0.78):
        add(group, iron, rod([P(q, 0.235, 0.0), P(q, 0.225, 0.10), P(q, 0.17, 0.22), P(q, 0.19, 0.33), P(q, 0.235, 0.415)], 0.017, 8),
            rod([P(q, -0.30, 0.0), P(q, -0.265, 0.12), P(q, -0.19, 0.25), P(q, -0.175, 0.40), P(q, -0.225, 0.62), P(q, -0.295, 0.86), P(q, -0.33, 0.905), P(q, -0.30, 0.93), P(q, -0.275, 0.905)], 0.017, 8),
            bar(P(q, -0.18, 0.40), P(q, 0.24, 0.415), 0.030, 0.022),
            rod([P(q, 0.17, 0.22), P(q, 0.05, 0.27), P(q, -0.06, 0.22), P(q, -0.19, 0.25)], 0.011, 6),
            turned([(0.036, 0.0), (0.036, 0.012), (0.018, 0.02)], P(q, 0.235, 0), 10), turned([(0.036, 0.0), (0.036, 0.012), (0.018, 0.02)], P(q, -0.30, 0), 10))
        if q:
            add(group, iron, rod([P(q, -0.225, 0.62), P(q, -0.10, 0.655), P(q, 0.10, 0.64), P(q, 0.245, 0.615), P(q, 0.275, 0.575), P(q, 0.245, 0.545), P(q, 0.215, 0.565)], 0.0155, 8), rod([P(q, 0.235, 0.41), P(q, 0.21, 0.50), P(q, 0.225, 0.615)], 0.012, 6))
    for k in range(5):
        box(x, y + s * (0.215 - k * 0.092), G + 0.425 - 0.004 * k, 1.78, 0.078, 0.030, slat, 0.008, "Bench slat", 3, rot=(rng.uniform(-0.01, 0.01), 0, 0))
    for k in range(4):
        z, b = 0.54 + k * 0.095, -0.185 - k * 0.028
        box(x, y + s * b, G + z, 1.78, 0.026, 0.074, slat, 0.008, "Bench slat", 3, rot=(s * 0.28, 0, 0))


bench(-3.45, -26.42, "+y")
flush("Bench")

# ================================================================ litter bin
def bin_(x, y):
    for r, z, h in ((0.27, 0.05, 0.03), (0.285, 0.42, 0.022), (0.285, 0.78, 0.04)):
        add("Bin", iron, turned([(r - 0.012, z), (r + 0.006, z), (r + 0.006, z + h), (r - 0.012, z + h), (r - 0.012, z)], (x, y, G), 30))
    for a in np.linspace(0, 2 * math.pi, 26, endpoint=False):
        c, s = math.cos(a), math.sin(a)
        add("Bin", iron, bar((x + 0.272 * c, y + 0.272 * s, G + 0.06), (x + 0.288 * c, y + 0.288 * s, G + 0.80), 0.040, 0.008, (c, s, 0)))
    add("Bin", rust, turned([(0.0001, 0.07), (0.245, 0.07), (0.255, 0.76), (0.248, 0.76), (0.238, 0.09), (0.0001, 0.08)], (x, y, G), 24))
    for a in (0.4, 2.5, 4.6):
        add("Bin", iron, bar((x + 0.27 * math.cos(a), y + 0.27 * math.sin(a), G + 0.80), (x + 0.25 * math.cos(a), y + 0.25 * math.sin(a), G + 1.04), 0.022, 0.010, (math.cos(a), math.sin(a), 0)))
    add("Bin", iron, turned([(0.30, 1.03), (0.305, 1.045), (0.24, 1.10), (0.13, 1.145), (0.03, 1.16), (0.022, 1.18), (0.028, 1.20), (0.0001, 1.215)], (x, y, G), 30), turned([(0.30, 1.03), (0.0001, 1.10)], (x, y, G), 30))
    for k in range(7):                # what the last house threw away
        a, r, t = rng.uniform(0, 6.3), rng.uniform(0.03, 0.15), rng.uniform(0.5, 1.4)
        tilt = Matrix.Rotation(t, 4, "X") @ Matrix.Rotation(a, 4, "Z")
        add("Bin", paper if k % 3 else buoy_o, turned([(0.026, 0.0), (0.037, 0.09), (0.040, 0.092), (0.036, 0.09), (0.025, 0.003)], (x + r * math.cos(a), y + r * math.sin(a), G + 0.70 + 0.012 * k), 12, tilt))


bin_(6.05, -24.15)
flush("Bin")

# ================================================================ lifebuoy on its post
def lifebuoy(x, y):
    box(x, y, G, 0.11, 0.11, 1.95, white, 0.012, "Buoy post")
    box(x, y + 0.075, G + 0.98, 0.70, 0.022, 0.80, white, 0.008, "Buoy board")
    box(x, y + 0.03, G + 1.83, 0.82, 0.26, 0.028, lead, 0.008, "Buoy roof", rot=(-0.22, 0, 0))
    c, R, r = Vector((x, y + 0.155, G + 1.40)), 0.27, 0.062
    N, M = 48, 14
    v = [tuple(c + Vector(((R + r * math.cos(b)) * math.cos(a), r * 0.78 * math.sin(b), (R + r * math.cos(b)) * math.sin(a)))) for a in np.linspace(0, 2 * math.pi, N, endpoint=False) for b in np.linspace(0, 2 * math.pi, M, endpoint=False)]
    f = [(i * M + j, i * M + (j + 1) % M, ((i + 1) % N) * M + (j + 1) % M, ((i + 1) % N) * M + j) for i in range(N) for j in range(M)]
    o = mesh(v, f, signs, "Lifebuoy", smooth=180)
    t = o.data.uv_layers.new(name="Tile")
    for q, (i, j) in enumerate([(i, j) for i in range(N) for j in range(M)]):
        for k, (a, b) in enumerate(((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
            t.data[q * 4 + k].uv = (a / N, 1 - (920 + 4 + 120 * b / M) / 1536)
    o["own"] = True
    grab = []
    for a in np.linspace(0, 2 * math.pi, 49):
        k = 0.5 + 0.5 * math.cos(4 * a - math.pi + 0.0)
        rr = R + r + 0.004 + 0.030 * (1 - abs(math.cos(2 * a + 0.785)) ** 0.5)
        grab.append(c + Vector((rr * math.cos(a), 0.012, rr * math.sin(a) - 0.012 * (1 - k))))
    add("Lifebuoy", rope, rod(grab[:-1], 0.0065, 6, True))
    for k in range(9):                # throwing line, coiled over a peg
        rr = 0.12 + 0.006 * math.sin(k * 2.1)
        add("Lifebuoy", rope, rod([(x + 0.012 * math.sin(k) + rr * 0.75 * math.cos(a), y + 0.10 + 0.007 * k, G + 0.80 + rr * 1.35 * math.sin(a) - 0.01 * (k % 3)) for a in np.linspace(0, 2 * math.pi, 22, endpoint=False)], 0.006, 5, True))
    add("Lifebuoy", iron, rod([(x, y + 0.05, G + 0.955), (x, y + 0.19, G + 0.965), (x, y + 0.20, G + 0.99)], 0.008, 6), rod([(x, y + 0.08, G + 1.655), (x, y + 0.235, G + 1.66), (x, y + 0.245, G + 1.70)], 0.009, 6))
    decal([(x + 0.17, y + 0.0885, G + 1.355), (x - 0.17, y + 0.0885, G + 1.355), (x - 0.17, y + 0.0885, G + 1.448), (x + 0.17, y + 0.0885, G + 1.448)], (1500, 460, 2048, 610), name="Buoy words")


lifebuoy(3.35, -26.80)
flush("Lifebuoy")

# ================================================================ the town noticeboard
NX, NY = 0.35, -26.52
for s in (-1, 1):
    box(NX + s * 0.86, NY, G, 0.10, 0.10, 2.28, shop, 0.012, "Board post")
    box(NX + s * 0.86, NY, G, 0.16, 0.16, 0.10, iron, 0.012, "Board shoe")
    lathe([(0.05, 0.0), (0.05, 0.02), (0.022, 0.035), (0.038, 0.065), (0.03, 0.095), (0.0001, 0.105)], shop, "Board finial", 20, loc=(NX + s * 0.86, NY, G + 2.28))
box(NX, NY - 0.01, G + 0.88, 1.64, 0.05, 1.22, shop, 0.006, "Board back")
for s in (-1, 1):
    box(NX + s * 0.775, NY + 0.045, G + 0.88, 0.085, 0.07, 1.22, shop, 0.010, "Board frame")
    box(NX, NY + 0.045, G + (0.88 if s < 0 else 2.015), 1.47, 0.07, 0.085, shop, 0.010, "Board frame")
panel(NX, NY + 0.0165, G + 0.963, 1.462, 1.054, board, "+y", "Notices")
box(NX, NY + 0.062, G + 0.96, 1.46, 0.004, 1.06, glass("Board glass", (0.96, 0.97, 0.96), dirt=0.10, rough=0.02), 0, "Board glass")
for z in (1.18, 1.76):
    box(NX - 0.80, NY + 0.083, G + z, 0.03, 0.012, 0.09, brass, 0.002, "Board hinge")
lathe([(0.0001, 0.012), (0.012, 0.011), (0.014, 0.0)], brass, "Board lock", 18, loc=(NX + 0.775, NY + 0.08, G + 1.48), rot=(-math.pi / 2, 0, 0))
for s in (-1, 1):                     # a little roof, so the rain does not read it first
    box(NX, NY + s * 0.105, G + 2.215, 1.98, 0.25, 0.022, lead, 0.005, "Board roof", rot=(s * -0.42, 0, 0))
box(NX, NY, G + 2.262, 2.0, 0.045, 0.028, lead, 0.01, "Board ridge")
add("Board", hall, rod([(NX - 0.55, NY + 0.165, G + 2.135), (NX + 0.55, NY + 0.165, G + 2.135)], 0.010, 8))
add("Board", iron, *[rod([(NX + q, NY + 0.165, G + 2.135), (NX + q, NY + 0.165, G + 2.175)], 0.014, 6) for q in (-0.56, 0.56)])
flush("Board")
light("area", (NX, NY + 0.175, G + 2.12), 2700, 20, "night", 1.1, aim=(NX, NY - 0.02, G + 1.25), size_y=0.03).visible_camera = False
use("notice", (NX, NY + 0.08, G + 1.48), (1.6, 0.22, 1.2), "Noticeboard", 1.9)

# ================================================================ lobster traps, floats and a coil of line, waiting for the morning
def pot(M_, seed=0):
    """A wire trap: 0.92 x 0.54 x 0.34."""
    r = random.Random(seed)
    L, D, H = 0.46, 0.27, 0.34
    T = lambda x, y, z: tuple(M_ @ Vector((x, y, z)))
    out = []
    for z in (0, H):
        out += [bar(T(-L, s * D, z), T(L, s * D, z), 0.013) for s in (-1, 1)] + [bar(T(s * L, -D, z), T(s * L, D, z), 0.013) for s in (-1, 1)]
    out += [bar(T(s * L, q * D, 0), T(s * L, q * D, H), 0.013) for s in (-1, 1) for q in (-1, 1)]
    for k in range(1, 12):
        x = -L + 2 * L * k / 12
        out += [bar(T(x, s * D, 0), T(x, s * D, H), 0.0045) for s in (-1, 1)] + [bar(T(x, -D, H), T(x, D, H), 0.0045)]
    for k in range(1, 5):
        z = H * k / 5
        out += [bar(T(-L, s * D, z), T(L, s * D, z), 0.0045) for s in (-1, 1)] + [bar(T(s * L, -D, z), T(s * L, D, z), 0.0045) for s in (-1, 1)]
    for k in range(1, 7):
        y = -D + 2 * D * k / 7
        out += [bar(T(-L, y, H), T(L, y, H), 0.0045)] + [bar(T(s * L, y, 0), T(s * L, y, H), 0.0045) for s in (-1, 1)]
    return out


def floats(x, y, z, tilt, stripe=False):
    m = Matrix.Rotation(tilt, 4, "Y")
    p = [(0.0001, 0.0), (0.05, 0.012), (0.075, 0.05), (0.078, 0.13), (0.06, 0.20), (0.032, 0.25), (0.028, 0.27), (0.0001, 0.272)]
    add("Traps", cabin if stripe else buoy_o, turned(p, (x, y, z), 16, m))
    add("Traps", buoy_o if stripe else cabin, turned([(0.0785, 0.07), (0.0805, 0.09), (0.0795, 0.12), (0.077, 0.13)], (x, y, z), 16, m), rod([m @ Vector((0, 0, a)) + Vector((x, y, z)) for a in (0.26, 0.42)], 0.011, 6))


def traps(x, y, z, rows, seed):
    r = random.Random(seed)
    for k in range(rows):
        for j in range(2 if k < rows - 1 else 1):
            m = Matrix.Translation((x + r.uniform(-0.03, 0.03) + (0.18 if k == rows - 1 else 0), y + (j - 0.5) * 0.60 * (1 if k < rows - 1 else 0.2), z + k * 0.352)) @ Matrix.Rotation(r.uniform(-0.05, 0.05), 4, "Z")
            add("Traps", trap, *pot(m))
            add("Traps", timber, *[cube(x - 0.44, x + 0.44, y + (j - 0.5) * 0.60 - 0.25 + q * 0.23, y + (j - 0.5) * 0.60 - 0.21 + q * 0.23, z + k * 0.352 + 0.004, z + k * 0.352 + 0.028) for q in range(3)] if k < rows - 1 else [])


def coil(x, y, z, r0, turns, thick=0.012):
    pts = []
    for i in range(int(turns * 22)):
        a = i / 22 * 2 * math.pi
        k = i / 22
        pts.append((x + (r0 - 0.012 * (k % 4)) * math.cos(a), y + (r0 - 0.012 * (k % 4)) * math.sin(a), z + thick + (k // 4) * thick * 1.8 + 0.004 * math.sin(a * 2.3)))
    return rod(pts, thick, 6)


traps(12.55, -26.30, G, 3, 4)
floats(12.0, -25.92, G + 0.02, 1.45)
floats(12.25, -25.80, G + 0.02, -1.3, True)
floats(12.62, -26.35, G + 1.06, 1.5)
add("Traps", rope, coil(11.55, -26.42, G, 0.24, 11))
flush("Traps", smooth=50)

# ================================================================ Maya's building
def bx(m, x0, x1, y0, y1, z0, z1, bevel=0.006, name="Joinery", **k):
    return box((x0 + x1) / 2, (y0 + y1) / 2, z0, abs(x1 - x0), abs(y1 - y0), z1 - z0, m, bevel, name, **k)


TOP = 10.0
H_ = Wall(HX1, FRONT, "+y", "House")                 # s runs west from the corner by the water
DOOR, SHOP = (0.47, 1.43), (1.98, 5.74)
UP = [(1.02, 2.08), (3.92, 4.98)]
HOLES = [(*DOOR, G, 3.02), (*SHOP, G, 3.02)] + [(a, b, 4.20, 5.98) for a, b in UP] + [(a, b, 7.22, 8.74) for a, b in UP]
H_.face(brick, 0, 6.0, G - 0.4, TOP, HOLES, 0.20)
for (a, b), lit in zip(UP, (None, None)):
    H_.sash(a, b, 4.20, 5.98, lit, 0.20, 1)
H_.sash(*UP[1], 7.22, 8.74, None, 0.20, 1)
H_.block(dressed, 0, 6.0, -0.02, 0.06, 3.86, 4.00)
H_.block(dressed, 0, 6.0, -0.02, 0.045, 6.84, 6.95)
H_.crown(dressed, 0, 6.0, 9.34, 0.34)
H_.block(brick, 0, 6.0, -0.32, 0.0, TOP - 0.4, TOP + 0.35)
H_.block(dressed, -0.05, 6.05, -0.38, 0.07, TOP + 0.35, TOP + 0.44)
for z in np.arange(0.62, 9.0, 0.62):                 # quoins at the harbour corner
    k = 0.34 if round(z / 0.62) % 2 else 0.22
    H_.block(dressed, -0.022, k, -0.56 + k, 0.022, z - 0.30 + G, z + G - 0.012)
# the side toward the water
S_ = Wall(HX1, BACK, "+x", "House")
SH = [(6.2, 7.0, 4.35, 5.85), (2.4, 3.3, 4.35, 5.85), (6.2, 7.0, 7.25, 8.65), (2.4, 3.3, 7.25, 8.65), (4.6, 5.2, 1.5, 2.35)]
S_.face(brick, 0, 9.5, -2.2, TOP + 0.35, SH, 0.18)
for k, (a, b, c, d) in enumerate(SH):
    S_.sash(a, b, c, d, lit_w if k == 0 else None, 0.18, 1, plain=k == 4)
S_.block(dressed, 0, 9.5, -0.3, 0.07, TOP + 0.35, TOP + 0.44)
S_.block(dressed, 0, 9.06, -0.02, 0.045, 3.86, 4.00)
add("House", iron, rod([(HX1 + 0.09, FRONT - 0.62, TOP - 0.1), (HX1 + 0.09, FRONT - 0.62, 0.62), (HX1 + 0.12, FRONT - 0.62, 0.50), (HX1 + 0.24, FRONT - 0.62, 0.42)], 0.048, 10), *[turned([(0.062, 0), (0.062, 0.05)], (HX1 + 0.09, FRONT - 0.62, z), 12) for z in np.arange(1.0, 9.8, 1.75)])
add("House", rust, rod([(HX1 + 0.035, FRONT - 1.4, 0.5), (HX1 + 0.035, FRONT - 1.4, 3.6), (HX1 + 0.035, FRONT - 2.3, 3.62), (HX1 + 0.035, FRONT - 2.3, 4.6)], 0.016, 6))
add("House", rubber, rod([(HX1 + 0.02, FRONT - 0.95, 2.0), (HX1 + 0.02, FRONT - 0.95, 6.9), (HX1 + 0.02, FRONT - 0.05, 7.05), (HX1 + 0.01, FRONT + 0.05, 7.08), (-8.1, FRONT + 0.02, 7.06)], 0.008, 5))
# roof and stacks, for the skyline
add("House", lead, ([(HX1, FRONT, TOP - 0.1), (HX0, FRONT, TOP - 0.1), (HX0, BACK, TOP - 0.1), (HX1, BACK, TOP - 0.1)], [(0, 1, 2, 3)]))
for x, y in ((-12.6, -28.3), (-7.55, -31.0)):
    add("House", brick, cube(x - 0.36, x + 0.36, y - 0.55, y + 0.55, TOP - 0.2, TOP + 1.75))
    add("House", dressed, cube(x - 0.42, x + 0.42, y - 0.61, y + 0.61, TOP + 1.75, TOP + 1.87))
    for q in (-0.3, 0.0, 0.3):
        add("House", rust, turned([(0.11, 0.0), (0.10, 0.34), (0.12, 0.36), (0.09, 0.37)], (x, y + q, TOP + 1.87), 12))
flush("House")

# ---------------------------------------------------------------- Maya's front door
DX, DY = HX1 - 0.95, FRONT - 0.20                     # the face of the leaf
STEP = G + 0.17
bx(stone, DX - 0.66, DX + 0.66, FRONT - 0.22, FRONT + 0.44, G - 0.02, STEP, 0.022, "Front step", segments=4)
bx(stone, DX - 0.50, DX + 0.50, DY - 0.08, FRONT - 0.005, STEP - 0.05, STEP + 0.035, 0.012, "Threshold")
LZ, LH = STEP + 0.04, 2.02
LW = 0.86
leaf_ = [bx(door_p, DX - LW / 2, DX - LW / 2 + 0.115, DY - 0.046, DY, LZ, LZ + LH, 0.003, "Stile"), bx(door_p, DX + LW / 2 - 0.115, DX + LW / 2, DY - 0.046, DY, LZ, LZ + LH, 0.003, "Stile"),
         bx(door_p, DX - 0.05, DX + 0.05, DY - 0.046, DY - 0.0005, LZ + 0.2, LZ + LH - 0.1, 0.003, "Muntin")]
for z0, z1 in ((0.0, 0.23), (0.80, 1.00), (LH - 0.115, LH)):
    leaf_.append(bx(door_p, DX - LW / 2 + 0.11, DX + LW / 2 - 0.11, DY - 0.046, DY - 0.0003, LZ + z0, LZ + z1, 0.003, "Rail"))
bx(door_p, DX - LW / 2 + 0.1, DX + LW / 2 - 0.1, DY - 0.036, DY - 0.022, LZ + 0.1, LZ + LH - 0.05, 0, "Panel ground")
for s in (-1, 1):
    cx = DX + s * 0.1825
    for z0, z1 in ((0.23, 0.80), (1.00, LH - 0.115)):
        w = 0.265
        bx(door_p, cx - w / 2 + 0.045, cx + w / 2 - 0.045, DY - 0.03, DY - 0.008, LZ + z0 + 0.045, LZ + z1 - 0.045, 0.011, "Raised panel")
        for a, b, c, d in ((-w / 2, -w / 2 + 0.020, z0, z1), (w / 2 - 0.020, w / 2, z0, z1), (-w / 2, w / 2, z0, z0 + 0.020), (-w / 2, w / 2, z1 - 0.020, z1)):
            bx(door_p, cx + a, cx + b, DY - 0.03, DY - 0.004, LZ + c, LZ + d, 0.007, "Moulding")
for s in (-1, 1):                                     # frame, stops, pilasters
    bx(white, DX + s * (LW / 2 + 0.004), DX + s * 0.482, DY - 0.06, FRONT - 0.01, STEP, 3.0, 0.005, "Door frame")
    cx = DX + s * 0.585
    bx(white, cx - 0.085, cx + 0.085, FRONT - 0.03, FRONT + 0.060, G + 0.02, 3.02, 0.008, "Pilaster")
    bx(white, cx - 0.10, cx + 0.10, FRONT - 0.03, FRONT + 0.080, G + 0.01, G + 0.34, 0.010, "Pilaster base")
    for q in (-0.042, 0.0, 0.042):
        bx(white, cx + q - 0.012, cx + q + 0.012, FRONT + 0.05, FRONT + 0.069, G + 0.44, 2.70, 0.006, "Reed")
    bx(white, cx - 0.095, cx + 0.095, FRONT - 0.03, FRONT + 0.080, 2.80, 2.86, 0.010, "Capital")
    for k in range(4):
        bx(white, cx - 0.06, cx + 0.06, FRONT, FRONT + 0.10 + 0.045 * k, 3.02 + 0.045 * k, 3.02 + 0.045 * (k + 1), 0.012, "Bracket")
HEAD = LZ + LH
bx(white, DX - 0.48, DX + 0.48, DY - 0.06, DY + 0.035, HEAD + 0.004, HEAD + 0.085, 0.008, "Transom")
bx(white, DX - 0.48, DX + 0.48, DY - 0.06, FRONT - 0.01, 2.965, 3.02, 0.005, "Door head")
bx(white, DX - 0.68, DX + 0.68, FRONT - 0.02, FRONT + 0.045, 3.02, 3.21, 0.006, "Frieze")
for k, (o, z0, z1) in enumerate(((0.22, 3.20, 3.235), (0.27, 3.235, 3.275), (0.31, 3.275, 3.32))):
    bx(white, DX - 0.70 - 0.03 * k, DX + 0.70 + 0.03 * k, FRONT - 0.02, FRONT + o, z0, z1, 0.009, "Hood")
bx(lead, DX - 0.775, DX + 0.775, FRONT - 0.02, FRONT + 0.325, 3.32, 3.332, 0.004, "Hood lead")
F0, F1 = HEAD + 0.085, 2.965                          # fanlight: a real lit hall behind it
bx(pane, DX - 0.44, DX + 0.44, DY - 0.018, DY - 0.014, F0, F1, 0, "Fanlight")
for a in (-0.92, -0.46, 0.0, 0.46, 0.92):
    k = min((F1 - F0) / max(math.cos(a), 1e-3), 0.44 / max(abs(math.sin(a)), 1e-3))
    add("Door", white, bar((DX + 0.075 * math.sin(a), DY - 0.008, F0 + 0.075 * math.cos(a)), (DX + k * math.sin(a), DY - 0.008, F0 + k * math.cos(a)), 0.013, 0.020, (0, 1, 0)))
add("Door", white, rod([(DX + 0.085 * math.sin(a), DY - 0.008, F0 + 0.085 * math.cos(a)) for a in np.linspace(-1.571, 1.571, 12)], 0.009, 6),
    rod([(DX + 0.24 * math.sin(a), DY - 0.008, F0 + 0.24 * math.cos(a)) for a in np.linspace(-1.571, 1.571, 18)], 0.006, 6))
hx0, hx1, hy = DX - 0.62, DX + 0.62, FRONT - 3.4
add("Hall", cloth, ([(hx0, hy, 0.2), (hx1, hy, 0.2), (hx1, hy, 3.12), (hx0, hy, 3.12)], [(0, 1, 2, 3)]), ([(hx0, DY - 0.07, 0.2), (hx0, hy, 0.2), (hx0, hy, 3.12), (hx0, DY - 0.07, 3.12)], [(0, 1, 2, 3)]), ([(hx1, hy, 0.2), (hx1, DY - 0.07, 0.2), (hx1, DY - 0.07, 3.12), (hx1, hy, 3.12)], [(0, 1, 2, 3)]))
add("Hall", white, ([(hx0, hy, 3.12), (hx1, hy, 3.12), (hx1, DY - 0.07, 3.12), (hx0, DY - 0.07, 3.12)], [(0, 1, 2, 3)]))
add("Hall", iron, rod([(DX, FRONT - 1.5, 3.12), (DX, FRONT - 1.5, 2.86)], 0.006, 5))
flush("Hall", "indoors")
node("indoors", [lathe([(0.0001, -0.055), (0.03, -0.045), (0.042, -0.015), (0.034, 0.02), (0.016, 0.045), (0.014, 0.06)], hall, "Hall bulb", 16, loc=(DX, FRONT - 1.5, 2.80)),
                 lathe([(0.17, -0.02), (0.165, -0.015), (0.06, 0.075), (0.02, 0.085)], white, "Hall shade", 24, loc=(DX, FRONT - 1.5, 2.83))])
light("point", (DX, FRONT - 1.35, 2.70), 2450, 16, "night", 0.05)
light("area", (DX, FRONT - 0.13, 2.76), 2450, 1.5, "night", 0.8, aim=(DX, FRONT + 1.6, G), size_y=0.3).visible_camera = False
# brass: letter plate, knob, two locks, number, bell
bx(brass, DX - 0.135, DX + 0.135, DY - 0.002, DY + 0.006, LZ + 0.865, LZ + 0.935, 0.002, "Letter plate")
bx(brass, DX - 0.115, DX + 0.115, DY + 0.004, DY + 0.011, LZ + 0.878, LZ + 0.922, 0.003, "Letter flap")
KX = DX + LW / 2 - 0.060
lathe([(0.0001, 0.062), (0.020, 0.060), (0.029, 0.050), (0.030, 0.040), (0.020, 0.027), (0.0105, 0.018), (0.0105, 0.006), (0.026, 0.004), (0.028, 0.0)], brass, "Knob", 32, loc=(KX, DY, LZ + 0.90), rot=(-math.pi / 2, 0, 0))
lathe([(0.0001, 0.010), (0.013, 0.0095), (0.0165, 0.006), (0.018, 0.0)], brass, "Night latch", 28, loc=(KX, DY, LZ + 1.36), rot=(-math.pi / 2, 0, 0))
box(KX, DY + 0.010, LZ + 1.352, 0.0022, 0.0012, 0.013, gap, 0, "Keyway")
lathe([(0.0001, 0.004), (0.010, 0.0035), (0.0125, 0.0)], brass, "Escutcheon", 24, loc=(KX, DY, LZ + 0.76), rot=(-math.pi / 2, 0, 0))
box(KX, DY + 0.0035, LZ + 0.752, 0.004, 0.0012, 0.015, gap, 0, "Keyhole")
letters("31", 0.115, brass, FUT, 0, 0.004, 0.0012, spacing=1.08, name="Number", loc=(DX, DY + 0.005, LZ + 1.60), rot=(math.pi / 2, 0, math.pi))
BX_, BZ = DX + 0.585, 1.46
bx(brass, BX_ - 0.030, BX_ + 0.030, FRONT + 0.069, FRONT + 0.075, BZ - 0.055, BZ + 0.055, 0.004, "Bell plate")
lathe([(0.0195, 0.0), (0.020, 0.005), (0.0150, 0.007), (0.0135, 0.004)], brass, "Bell ring", 28, loc=(BX_, FRONT + 0.075, BZ - 0.012), rot=(-math.pi / 2, 0, 0))
lathe([(0.0115, 0.002), (0.0112, 0.008), (0.008, 0.0105), (0.0001, 0.011)], cabin, "Bell push", 24, loc=(BX_, FRONT + 0.075, BZ - 0.012), rot=(-math.pi / 2, 0, 0))
bx(brass, BX_ - 0.047, BX_ + 0.047, FRONT + 0.069, FRONT + 0.074, BZ + 0.068, BZ + 0.108, 0.002, "Card holder")
decal([(BX_ + 0.043, FRONT + 0.0748, BZ + 0.072), (BX_ - 0.043, FRONT + 0.0748, BZ + 0.072), (BX_ - 0.043, FRONT + 0.0748, BZ + 0.104), (BX_ + 0.043, FRONT + 0.0748, BZ + 0.104)], (420, 630, 820, 780), name="Bell card")
add("Door", iron, rod([(DX - 0.80, FRONT + 0.16, G), (DX - 0.80, FRONT + 0.16, G + 0.17), (DX - 0.80, FRONT + 0.20, G + 0.20)], 0.009, 6), rod([(DX - 1.02, FRONT + 0.16, G), (DX - 1.02, FRONT + 0.16, G + 0.17), (DX - 1.02, FRONT + 0.20, G + 0.20)], 0.009, 6), bar((DX - 0.80, FRONT + 0.16, G + 0.12), (DX - 1.02, FRONT + 0.16, G + 0.12), 0.005, 0.035))
flush("Door")
use("home", (DX, DY + 0.05, G + 1.25), (1.0, 0.35, 2.1), "Maya’s door", 1.8)

# ---------------------------------------------------------------- the lit window two floors up: Maya's kitchen, a light left on
def upstairs():
    a, b = HX1 - UP[0][1], HX1 - UP[0][0]
    y0, z0, z1 = FRONT - 0.20, 7.22, 8.74
    U = Wall(HX1, FRONT, "+y", "Upstairs")
    U.sash(*UP[0], z0, z1, None, 0.20, 1)
    _stock.pop(("Upstairs", gap.name), None)
    x0, x1, yb, zf, zc = a - 0.75, b + 0.65, FRONT - 3.0, 6.95, 9.25
    o = [decal([(x1, yb, zf), (x0, yb, zf), (x0, yb, zc), (x1, yb, zc)], (0, 1070, 1700, 1510), name="Kitchen paper"),
         decal([(x0, yb, zf), (x0, y0 - 0.02, zf), (x0, y0 - 0.02, zc), (x0, yb, zc)], (0, 1070, 1700, 1510), name="Kitchen paper"),
         decal([(x1, y0 - 0.02, zf), (x1, yb, zf), (x1, yb, zc), (x1, y0 - 0.02, zc)], (0, 1070, 1700, 1510), name="Kitchen paper")]
    add("Upstairs", cabin, ([(x0, yb, zc), (x1, yb, zc), (x1, y0 - 0.02, zc), (x0, y0 - 0.02, zc)], [(0, 1, 2, 3)]))
    add("Upstairs", slat, cube(x0, x1, yb, y0, zf - 0.05, zf))
    for s0, s1 in ((x0, a), (b, x1)):
        add("Upstairs", cabin, ([(s0, y0 - 0.02, zf), (s1, y0 - 0.02, zf), (s1, y0 - 0.02, zc), (s0, y0 - 0.02, zc)], [(0, 1, 2, 3)]))
    add("Upstairs", cabin, ([(a, y0 - 0.02, z1), (b, y0 - 0.02, z1), (b, y0 - 0.02, zc), (a, y0 - 0.02, zc)], [(0, 1, 2, 3)]), ([(a, y0 - 0.02, zf), (b, y0 - 0.02, zf), (b, y0 - 0.02, z0), (a, y0 - 0.02, z0)], [(0, 1, 2, 3)]))
    # shelf of jars on the back wall, a cupboard, the lamp, half curtains, a plant, and the cat, who has seen you
    add("Upstairs", timber, cube(a - 0.3, b + 0.3, yb, yb + 0.24, 8.30, 8.33), cube(x0, x0 + 0.42, yb, yb + 1.1, 7.7, 8.9))
    for k in range(8):
        add("Upstairs", (white, bread, shop, door_p)[k % 4], turned([(0.045, 0), (0.05, 0.02), (0.05, 0.12), (0.035, 0.14), (0.042, 0.15), (0.0001, 0.165)], (a - 0.2 + k * 0.19, yb + 0.12, 8.33), 12))
    lx, ly = (a + b) / 2 + 0.12, FRONT - 1.35
    add("Upstairs", iron, rod([(lx, ly, zc), (lx, ly, 8.72)], 0.006, 5))
    o.append(lathe([(0.17, 0.0), (0.168, 0.006), (0.10, 0.10), (0.035, 0.14), (0.02, 0.17)], shop, "Kitchen shade", 28, loc=(lx, ly, 8.55)))
    o.append(lathe([(0.0001, -0.05), (0.032, -0.035), (0.040, 0.0), (0.028, 0.035), (0.014, 0.05)], hall, "Kitchen bulb", 14, loc=(lx, ly, 8.585)))
    for s in (-1, 1):
        c, n = (a if s < 0 else b), 14
        v = []
        for j in range(7):
            for i in range(n + 1):
                t = i / n
                z = z1 - 0.02 - j / 6 * (z1 - z0 - 0.06)
                w = 0.30 - 0.12 * math.sin(math.pi * min(1, j / 6 * 1.25))
                v.append((c - s * w * t, y0 - 0.10 - 0.022 * math.sin(t * 19 + j * 0.3), z))
        add("Upstairs", cloth, (v, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(6) for i in range(n)]))
    add("Upstairs", iron, rod([(a, y0 - 0.10, z1 - 0.03), (b, y0 - 0.10, z1 - 0.03)], 0.008, 6))
    cx, cy, cz = b - 0.36, y0 - 0.115, z0 + 0.085
    add("Upstairs", timber, cube(a, b, y0 - 0.24, y0 - 0.03, z0 + 0.055, z0 + 0.085))
    cat = [turned([(0.0001, 0.0), (0.085, 0.01), (0.105, 0.06), (0.10, 0.13), (0.075, 0.21), (0.055, 0.265), (0.048, 0.29)], (cx, cy, cz), 14, Matrix.Diagonal((1, 0.75, 1, 1))),
           ball((cx + 0.012, cy + 0.028, cz + 0.325), 0.058, 8, 12, 0.88), rod([(cx - 0.07, cy, cz + 0.02), (cx - 0.13, cy + 0.02, cz + 0.02), (cx - 0.16, cy + 0.05, cz + 0.015), (cx - 0.13, cy + 0.075, cz + 0.015), (cx - 0.05, cy + 0.08, cz + 0.015)], 0.014, 6)]
    for s in (-1, 1):
        e = (cx + 0.012 + s * 0.034, cy + 0.024, cz + 0.36)
        cat.append(([(e[0] - 0.02, e[1] - 0.012, e[2]), (e[0] + 0.02, e[1] - 0.012, e[2]), (e[0], e[1] + 0.014, e[2]), (e[0] + s * 0.010, e[1], e[2] + 0.052)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)]))
        cat.append(rod([(cx + s * 0.028, cy + 0.05, cz + 0.17), (cx + s * 0.028, cy + 0.075, cz + 0.012)], 0.016, 6))
    add("Upstairs", gap, *cat)
    add("Upstairs", rust, turned([(0.045, 0.0), (0.065, 0.10), (0.072, 0.10), (0.072, 0.12), (0.05, 0.115)], (a + 0.40, y0 - 0.12, z0 + 0.085), 14))
    add("Upstairs", shop, *[rod([(a + 0.40, y0 - 0.12, z0 + 0.18), (a + 0.40 + 0.07 * math.cos(q), y0 - 0.12 + 0.04 * math.sin(q), z0 + 0.30 + 0.03 * (k % 3)), (a + 0.40 + 0.15 * math.cos(q), y0 - 0.12 + 0.05 * math.sin(q), z0 + 0.28 + 0.05 * (k % 3))], 0.010, 5, taper=(0.6, 1.4, 0.3)) for k, q in enumerate(np.linspace(0, 6.0, 9))])
    node("indoors", o + flush("Upstairs", "indoors"))
    light("point", (lx, ly, 8.50), 2450, 430, "night", 0.05)
    light("area", ((a + b) / 2, FRONT - 0.24, 8.0), 2450, 26.0, "night", 0.95, aim=((a + b) / 2, FRONT + 6, 3.0), size_y=1.3).visible_camera = False


upstairs()

# ---------------------------------------------------------------- the bakery, shut
SX0, SX1 = HX1 - SHOP[1], HX1 - SHOP[0]               # -12.74 .. -8.98
W1, SD, W2 = (SX0 + 0.10, SX0 + 1.36), (SX0 + 1.48, SX0 + 2.34), (SX0 + 2.46, SX1 - 0.10)
Y = FRONT - 0.10
for a, b in (W1, W2):
    bx(shop, a - 0.06, b + 0.06, Y - 0.10, Y + 0.02, G, 0.74, 0.004, "Stall riser")
    n = 2
    for k in range(n):
        p0, p1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        bx(shop, p0 + 0.05, p1 - 0.05, Y + 0.01, Y + 0.034, G + 0.16, 0.66, 0.010, "Riser panel")
    bx(shop, a - 0.08, b + 0.08, Y - 0.12, Y + 0.075, 0.74, 0.80, 0.014, "Shop sill", segments=3)
    bx(pane, a, b, Y - 0.028, Y - 0.022, 0.80, 2.42, 0, "Shop glass")
    bx(pane, a, b, Y - 0.028, Y - 0.022, 2.50, 2.94, 0, "Top light")
    for k in range(1, 4):
        c = a + (b - a) * k / 4
        bx(shop, c - 0.012, c + 0.012, Y - 0.045, Y - 0.002, 2.50, 2.94, 0.004, "Top light bar")
    for c in (a, b):
        lathe([(0.026, 0.0), (0.022, 0.03), (0.018, 0.05), (0.018, 1.56), (0.026, 1.58), (0.03, 1.61)], shop, "Colonnette", 14, loc=(c + (0.012 if c == a else -0.012), Y + 0.004, 0.80))
bx(shop, SX0 + 0.01, SX1 - 0.01, Y - 0.09, Y + 0.03, 2.42, 2.50, 0.010, "Shop transom")
bx(shop, SX0 + 0.01, SX1 - 0.01, Y - 0.09, Y + 0.03, 2.94, 3.03, 0.006, "Shop head")
for x in (SX0 + 0.045, SX1 - 0.045, SD[0] - 0.06, SD[1] + 0.06):
    bx(shop, x - 0.045, x + 0.045, Y - 0.09, Y + 0.03, G, 2.98, 0.008, "Shop post")
bx(pane, SD[0] + 0.02, SD[1] - 0.02, Y - 0.028, Y - 0.022, 2.50, 2.94, 0, "Top light")
# its door
dx, dy = sum(SD) / 2, Y - 0.05
bx(stone, SD[0] - 0.02, SD[1] + 0.02, Y - 0.12, FRONT + 0.05, G - 0.02, G + 0.035, 0.012, "Shop step")
for s in (-1, 1):
    bx(shop, dx + s * 0.43, dx + s * 0.33, dy - 0.04, dy, G + 0.04, 2.41, 0.004, "Shop door")
for z0, z1 in ((0.20, 0.42), (0.92, 1.03), (2.29, 2.41)):
    bx(shop, dx - 0.34, dx + 0.34, dy - 0.04, dy - 0.0005, z0, z1, 0.004, "Shop door")
bx(shop, dx - 0.34, dx + 0.34, dy - 0.03, dy - 0.02, 0.40, 0.95, 0, "Shop door panel")
bx(shop, dx - 0.27, dx + 0.27, dy - 0.025, dy - 0.006, 0.48, 0.86, 0.010, "Shop door panel")
bx(pane, dx - 0.34, dx + 0.34, dy - 0.024, dy - 0.018, 1.02, 2.30, 0, "Shop door glass")
decal([(dx + 0.15, dy - 0.012, 1.50), (dx - 0.15, dy - 0.012, 1.50), (dx - 0.15, dy - 0.012, 1.70), (dx + 0.15, dy - 0.012, 1.70)], (0, 630, 400, 900), name="Closed card")
add("Shop", rope, bar((dx - 0.12, dy - 0.014, 1.70), (dx, dy - 0.014, 1.80), 0.003), bar((dx + 0.12, dy - 0.014, 1.70), (dx, dy - 0.014, 1.80), 0.003))
add("Shop", brass, rod([(dx - 0.38, dy, 1.10), (dx - 0.38, dy + 0.05, 1.12), (dx - 0.38, dy + 0.055, 1.18), (dx - 0.38, dy + 0.055, 1.32), (dx - 0.38, dy + 0.05, 1.38), (dx - 0.38, dy, 1.40)], 0.010, 8))
add("Shop", iron, cube(dx - 0.30, dx + 0.30, dy, dy + 0.003, 0.22, 0.38))
# fascia, cornice, consoles, the blind rolled up in its box
bx(shop, SX0 - 0.10, SX1 + 0.10, FRONT - 0.04, FRONT + 0.05, 3.03, 3.50, 0.006, "Fascia")
decal([(SX1 + 0.03, FRONT + 0.0515, 3.06), (SX0 - 0.03, FRONT + 0.0515, 3.06), (SX0 - 0.03, FRONT + 0.0515, 3.475), (SX1 + 0.03, FRONT + 0.0515, 3.475)], (0, 0, 2048, 220), name="Bakery sign")
for k, (o, z0, z1) in enumerate(((0.10, 3.49, 3.54), (0.17, 3.54, 3.585), (0.23, 3.585, 3.64))):
    bx(shop, SX0 - 0.17 - 0.02 * k, SX1 + 0.17 + 0.02 * k, FRONT - 0.02, FRONT + o, z0, z1, 0.010, "Shop cornice")
bx(lead, SX0 - 0.22, SX1 + 0.22, FRONT - 0.02, FRONT + 0.245, 3.64, 3.652, 0.004, "Shop lead")
for x in (SX0 - 0.11, SX1 + 0.11):
    bx(shop, x - 0.075, x + 0.075, FRONT - 0.02, FRONT + 0.075, G, 2.96, 0.008, "Shop pilaster")
    bx(shop, x - 0.090, x + 0.090, FRONT - 0.02, FRONT + 0.100, G, 0.52, 0.010, "Shop pilaster base")
    for k, (o, z0, z1) in enumerate(((0.11, 2.96, 3.05), (0.14, 3.05, 3.17), (0.175, 3.17, 3.30), (0.20, 3.30, 3.49))):
        bx(shop, x - 0.082, x + 0.082, FRONT - 0.02, FRONT + o, z0, z1, 0.018, "Console", segments=3)
add("Shop", cloth, rod([(SX0 + 0.05, FRONT + 0.085, 2.985), (SX1 - 0.05, FRONT + 0.085, 2.985)], 0.045, 14))
add("Shop", iron, rod([(SX0 + 0.02, FRONT + 0.085, 2.985), (SX1 - 0.02, FRONT + 0.085, 2.985)], 0.012, 6), *[rod([(x, FRONT + 0.03, 2.30), (x, FRONT + 0.06, 2.95)], 0.010, 6) for x in (SX0 + 0.045, SX1 - 0.045)])
# inside: racks with a few loaves nobody came for, a counter, one small light over the oven door
ix0, ix1, iy = SX0 - 0.05, SX1 + 0.05, FRONT - 3.3
add("Shop", cabin, ([(ix0, iy, G), (ix1, iy, G), (ix1, iy, 3.1), (ix0, iy, 3.1)], [(3, 2, 1, 0)]), ([(ix0, Y - 0.12, G), (ix0, iy, G), (ix0, iy, 3.1), (ix0, Y - 0.12, 3.1)], [(0, 1, 2, 3)]), ([(ix1, iy, G), (ix1, Y - 0.12, G), (ix1, Y - 0.12, 3.1), (ix1, iy, 3.1)], [(0, 1, 2, 3)]), ([(ix0, iy, 3.1), (ix1, iy, 3.1), (ix1, Y - 0.1, 3.1), (ix0, Y - 0.1, 3.1)], [(0, 1, 2, 3)]))
add("Shop", timber, ([(ix0, iy, G + 0.03), (ix1, iy, G + 0.03), (ix1, Y - 0.1, G + 0.03), (ix0, Y - 0.1, G + 0.03)], [(0, 1, 2, 3)]))
add("Shop", slat, cube(ix0 + 0.3, ix1 - 1.1, iy + 1.15, iy + 1.62, G + 0.03, 1.10), cube(ix0 + 0.25, ix1 - 1.05, iy + 1.10, iy + 1.70, 1.10, 1.14))
for z in (0.95, 1.30, 1.65, 2.0, 2.35):
    add("Shop", timber, cube(ix0 + 0.15, ix1 - 0.15, iy + 0.03, iy + 0.42, z, z + 0.025))
for x in np.linspace(ix0 + 0.15, ix1 - 0.15, 5):
    add("Shop", timber, cube(x - 0.02, x + 0.02, iy + 0.01, iy + 0.42, G, 2.45))
for z, xs in ((1.325, (-11.9, -11.6, -9.6)), (1.675, (-12.2, -10.4)), (0.975, (-10.9, -10.55)), (1.14, (-11.2,))):
    for x in xs:
        v, f = ball((x, iy + (0.24 if z != 1.14 else 1.4), z + 0.06), 0.075, 7, 12, 0.85)
        add("Shop", bread, ([(x + (p[0] - x) * 1.75, p[1], p[2]) for p in v], f))
for a, b in (W1, W2):                                 # the window beds, with empty stands and doilies
    add("Shop", white, cube(a, b, Y - 0.72, Y - 0.11, 0.76, 0.80))
    for k in range(3):
        x, y, h = a + (b - a) * (k + 0.5) / 3, Y - 0.36 + 0.1 * (k % 2), 0.12 + 0.07 * (k % 2)
        add("Shop", cabin, turned([(0.07, 0.0), (0.02, 0.02), (0.014, h - 0.02), (0.05, h - 0.008), (0.15, h), (0.155, h + 0.012), (0.148, h + 0.006), (0.0001, h + 0.004)], (x, y, 0.80), 22))
decal([(W1[1] - 0.12, Y - 0.10, 0.84), (W1[0] + 0.42, Y - 0.10, 0.84), (W1[0] + 0.42, Y - 0.17, 1.10), (W1[1] - 0.12, Y - 0.17, 1.10)], (840, 630, 1540, 900), name="Fresh daily")
flush("Shop")
box(ix1 - 0.6, iy + 0.05, 1.62, 0.05, 0.02, 0.05, red_l, 0.004, "Oven light")
light("point", (ix1 - 0.75, iy + 0.55, 2.2), 2300, 9, "night", 0.10)
light("point", (ix0 + 1.2, iy + 1.9, 2.6), (0.45, 0.65, 1.0), 10, "night", 0.25)


# ================================================================ the rest of the row, and what stands across both ends of the street
def terrace(w, s0, s1, top, m, floors, cols, seed, ground=True, group=None):
    """One plain building on a Wall. floors: list of (sill, head). Cheap, but every opening is a real hole."""
    r = random.Random(seed)
    L = s1 - s0
    holes, win = [], []
    for fi, (z0, z1) in enumerate(floors):
        for c in range(cols):
            m_ = s0 + L * (c + 0.5) / cols
            ww = 0.52 if fi else 0.52
            holes.append((m_ - ww, m_ + ww, z0, z1))
            win.append((holes[-1], r.random()))
    if ground:
        gate = (s0 + L * 0.12, s0 + L * 0.55, G - 0.02, 3.0)
        dr = (s0 + L * 0.70, s0 + L * 0.70 + 0.95, G - 0.02, 2.75)
        holes += [gate, dr]
    w.face(m, s0, s1, G - 0.4, top, holes, 0.18)
    for h, k in win:
        w.sash(*h, lit_w if k < 0.09 else lit_c if k < 0.15 else None, 0.18, 1, plain=True)
    if ground:
        a, b, _, t = gate
        n = int((b - a) / 0.16)
        for i in range(n):
            q0, q1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            w.block(shop if seed % 2 else clap, q0 + 0.004, q1 - 0.004, -0.20, -0.14 + r.uniform(-0.004, 0.004), G, t - 0.02)
        w.block(dressed, a - 0.15, b + 0.15, -0.02, 0.05, t, t + 0.28)
        a, b, _, t = dr
        w.block(clap if seed % 2 else hull, a, b, -0.20, -0.14, G, 2.2)
        w.sheet(pane, a, b, -0.15, 2.28, t)
        w.block(white, a, b, -0.20, -0.10, 2.2, 2.28)
        w.sheet(gap, a, b, -0.6, 2.2, t)
        w.block(dressed, a - 0.12, b + 0.12, -0.02, 0.05, t, t + 0.22)
        w.block(stone, a - 0.1, b + 0.1, 0, 0.32, G - 0.02, G + 0.14)
        w.block(dressed, s0, s1, -0.02, 0.05, 3.55, 3.70)
    w.crown(dressed, s0, s1, top - 0.62, 0.30)
    w.block(m, s0, s1, -0.3, 0.0, top - 0.32, top + 0.25)
    w.block(dressed, s0 - 0.02, s1 + 0.02, -0.36, 0.06, top + 0.25, top + 0.33)
    for q in (s0 + 0.5, s1 - 0.6):
        if r.random() < 0.8:
            w.block(m, q - 0.32, q + 0.32, -3.2, -2.2, top, top + 1.5 + r.random())
            w.block(dressed, q - 0.38, q + 0.38, -3.26, -2.14, top + 1.6, top + 1.72)


R_ = Wall(HX0, FRONT, "+y", "Row")
at = 0.0
for i, (wide, top, m, fl, cols) in enumerate(((6.3, 9.1, render_, [(4.2, 5.9), (6.9, 8.2)], 2), (6.7, 11.6, brick2, [(4.2, 5.9), (6.9, 8.4), (9.3, 10.6)], 3), (6.0, 8.6, brick, [(4.1, 5.7), (6.5, 7.8)], 2), (6.6, 10.6, render_, [(4.2, 5.9), (6.9, 8.3), (8.9, 9.8)], 3), (6.4, 9.3, brick2, [(4.2, 5.9), (6.9, 8.4)], 2))):
    terrace(R_, at + 0.02, at + wide - 0.02, top, m, fl, cols, i + 3)
    R_.block(m, at + 0.02, at + wide - 0.02, -6, -0.35, top - 0.4, top - 0.3)
    for q in (at + 0.03, at + wide - 0.03):            # party walls seen over lower neighbours
        R_.sheet(m, q - 0.01, q + 0.01, 0, G, top)
    v = [R_.p(at + 0.02, 0, G), R_.p(at + 0.02, -8, G), R_.p(at + 0.02, -8, top + 0.25), R_.p(at + 0.02, 0, top + 0.25), R_.p(at + wide - 0.02, 0, G), R_.p(at + wide - 0.02, -8, G), R_.p(at + wide - 0.02, -8, top + 0.25), R_.p(at + wide - 0.02, 0, top + 0.25)]
    add("Row", m, (v, [(0, 1, 2, 3), (7, 6, 5, 4)]))
    if i in (0, 2):
        R_.block(iron, at + wide - 0.12, at + wide - 0.03, 0.02, 0.11, 0.3, top - 0.6)
    at += wide
flush("Row")

# West: the ice house, straight across the end of the road.
W_ = Wall(-45.0, -36.0, "+x", "Ice house")
cols = [3.0 + 4.3 * k for k in range(13)]
IH = [(c - 0.75, c + 0.75, z, z + 2.0) for c in cols for z in (4.6, 8.1)] + [(c - 1.3, c + 1.3, G - 0.02, 3.3) for c in cols[1::3]] + [(c - 0.75, c + 0.75, 1.3, 3.1) for i, c in enumerate(cols) if i % 3 != 1]
W_.face(brick2, 0, 58, G - 0.4, 12.6, IH, 0.28)
for a, b, z0, z1 in IH:
    if z1 - z0 > 2.5:
        for k in range(8):
            W_.block(shop, a + 2.6 * k / 8 + 0.005, a + 2.6 * (k + 1) / 8 - 0.005, -0.30, -0.22, G, z1)
        W_.block(dressed, a - 0.2, b + 0.2, -0.02, 0.06, z1, z1 + 0.35)
        continue
    lit = lit_c if (round(a), round(z0)) in ((24, 8), (15, 5), (32, 5), (45, 8)) else None
    W_.sash(a, b, z0, z1, lit, 0.28, 3, iron, plain=True)
for k in range(14):                                   # brick piers
    c = 0.85 + 4.3 * k
    W_.block(brick2, c - 0.28, c + 0.28, -0.02, 0.12, G, 11.3)
W_.crown(dressed, 0, 58, 11.4, 0.45)
W_.block(brick2, 0, 58, -0.4, 0.0, 12.3, 13.1)
W_.block(dressed, 0, 58, -0.46, 0.07, 13.1, 13.22)
W_.block(stone, 0, 58, 0, 1.6, -0.1, G)
for c, z in ((cols[1], 3.95), (cols[4], 3.95), (cols[7], 3.95), (cols[10], 3.95)):
    add("Ice house", iron, rod([W_.p(c, 0, z + 0.4), W_.p(c, 0.35, z + 0.5), W_.p(c, 0.62, z + 0.38), W_.p(c, 0.64, z + 0.25)], 0.018, 6), turned([(0.18, 0.0), (0.16, 0.05), (0.05, 0.14), (0.02, 0.16)], W_.p(c, 0.64, z + 0.1), 14))
    add("Ice house", hall, turned([(0.0001, 0.03), (0.05, 0.06), (0.05, 0.1), (0.0001, 0.13)], W_.p(c, 0.64, z - 0.02), 10))
    light("point", W_.p(c, 0.70, z - 0.05), 2300, 300, "night", 0.06)
W_.block(shop, 15.4, 24.6, 0.05, 0.15, 10.28, 11.37)
flush("Ice house")
light("area", W_.p(20.0, 1.0, 12.4), 2500, 90, "night", 8.0, aim=W_.p(20.0, 0, 10.6), size_y=0.1).visible_camera = False
decal([W_.p(15.5, 0.152, 10.35), W_.p(24.5, 0.152, 10.35), W_.p(24.5, 0.152, 11.30), W_.p(15.5, 0.152, 11.30)], (984, 240, 2048, 440), name="Ice house sign")

# East: brick tenements across the end, darker still, a few people up.
E_ = Wall(45.0, 20.0, "-x", "East end")
at = 0.0
for i, (wide, top, m, fl, cols) in enumerate(((11, 12.0, brick2, [(4.3, 6.0), (7.3, 8.9), (9.9, 11.1)], 4), (12, 10.2, render_, [(4.3, 6.0), (7.3, 8.9)], 4), (12, 13.0, brick2, [(4.3, 6.0), (7.3, 8.9), (10.2, 11.6)], 4), (12, 10.8, brick, [(4.3, 6.0), (7.3, 8.9)], 4), (10, 12.4, brick2, [(4.3, 6.0), (7.3, 8.9), (9.9, 11.3)], 3))):
    terrace(E_, at + 0.02, at + wide - 0.02, top, m, fl, cols, i + 21)
    v = [E_.p(s, o, z) for s in (at + 0.02, at + wide - 0.02) for o, z in ((0, G), (-8, G), (-8, top + 0.25), (0, top + 0.25))]
    add("East end", m, (v, [(0, 1, 2, 3), (7, 6, 5, 4)]))
    at += wide
E_.block(stone, 0, 57, 0, 1.6, -0.1, G)
flush("East end")

# The far end of the side street, and the long blind flank of the Marlow, which the street never had. One sheet, outside the auditorium at x 9.0.
N_ = Wall(3.0, 25.0, "-y", "Side end")
terrace(N_, 0, 12.0, 11.6, brick2, [(4.3, 6.0), (7.3, 8.9)], 4, 41)
terrace(N_, 12.04, 24.0, 13.0, render_, [(4.3, 6.0), (7.3, 8.9), (10.3, 11.6)], 4, 44)
for x_, y0_, y1_, h_, dr_ in ((8.5, 1.5, 12.95, 8.3, None), (9.15, 12.95, 25.0, 9.6, (4.0, 5.3, 0.14, 2.5))):
    M_ = Wall(x_, y0_, "+x", "Side end")
    L_ = y1_ - y0_
    M_.face(brick2, 0, L_, 0, h_, [dr_] if dr_ else [], 0.25)
    if dr_:
        M_.block(shop, dr_[0], dr_[1], -0.25, -0.18, G, 2.5)
    n_ = round(L_ / 3.3)
    for k in range(n_ + 1):
        q = 0.3 + (L_ - 0.6) * k / n_
        M_.block(brick2, q - 0.3, q + 0.3, -0.02, 0.11, G, h_ - 0.6)
    M_.block(dressed, 0, L_, -0.3, 0.14, h_, h_ + 0.15)
    M_.block(dressed, 0, L_, -0.02, 0.05, 2.9, 3.05)
    add("Side end", iron, rod([M_.p(L_ * 0.55, 0.09, h_ - 0.1), M_.p(L_ * 0.55, 0.09, 0.3)], 0.055, 8))
    e_ = Wall(x_ - 1.1, y0_, "-y", "Side end")           # the end of the wall, turned back behind the front
    e_.face(brick2, 0, 1.1, 0, h_)
    e_.block(dressed, 0, 1.14, -0.3, 0.05, h_, h_ + 0.15)
light("point", (12.0, 23.9, 3.6), 2300, 110, "night", 0.05)
add("Side end", hall, turned([(0.0001, -0.05), (0.05, 0.0), (0.0001, 0.05)], (12.0, 24.0, 3.62), 8))
add("Side end", iron, turned([(0.18, 0.03), (0.05, 0.12), (0.0001, 0.13)], (12.0, 24.0, 3.62), 12), rod([(12.0, 24.0, 3.74), (12.0, 24.3, 3.95), (12.0, 25.0, 3.9)], 0.015, 5))
flush("Side end")

# ================================================================ the ferry office and slip
T_ = Wall(45.0, EDGE + 0.15, "+y", "Ferry")
FX = 23.6
def boards(path, z0, z1, m, name):
    n = int((z1 - z0) / 0.155)
    prof = []
    for k in range(n):
        z = z0 + (z1 - z0) * k / n
        prof += [(0.028, z), (0.010, z + (z1 - z0) / n)]
    return sweep(path, prof, m, name, 20)


boards([(45.0, EDGE + 0.15), (FX, EDGE + 0.15), (FX, -40.0)][::-1], G, 4.7, clap, "Ferry office")
for x in (FX + 0.02,):
    bx(white, x - 0.09, x + 0.09, EDGE + 0.05, EDGE + 0.24, G, 4.7, 0.01, "Corner board")
for s0, s1 in ((2, 4.6), (6.4, 9.0), (10.8, 13.4)):
    for k in range(12):
        T_.block(shop, s0 + (s1 - s0) * k / 12 + 0.006, s0 + (s1 - s0) * (k + 1) / 12 - 0.006, 0.02, 0.07, G, 2.9)
    T_.block(white, s0 - 0.12, s1 + 0.12, 0.0, 0.10, 2.9, 3.05)
for s0, s1 in ((15.0, 16.0), (17.6, 18.6), (19.4, 20.4)):
    T_.block(gap, s0, s1, 0.0, 0.03, 1.2, 2.7)
    T_.sheet(pane, s0, s1, 0.045, 1.2, 2.7)
    for a, b, c, d in ((s0 - 0.1, s0, 1.1, 2.8), (s1, s1 + 0.1, 1.1, 2.8), (s0, s1, 2.7, 2.8), (s0 - 0.12, s1 + 0.12, 1.08, 1.2), ((s0 + s1) / 2 - 0.02, (s0 + s1) / 2 + 0.02, 1.2, 2.7), (s0, s1, 1.93, 1.97)):
        T_.block(white, a, b, 0.02, 0.085, c, d)
P_ = Wall(FX, -40.0, "-x", "Ferry")                    # its harbour side
P_.u = Vector((0, 1, 0)) if False else P_.u
P_ = Wall(FX, EDGE + 0.15, "-x", "Ferry")
for s0, s1 in ((2.4, 3.4), (6.0, 7.0), (9.4, 10.4)):
    lit = s0 == 2.4
    P_.block(lit_c if lit else gap, s0, s1, 0.0, 0.03, 1.2, 2.7)
    for a, b, c, d in ((s0 - 0.1, s0, 1.1, 2.8), (s1, s1 + 0.1, 1.1, 2.8), (s0, s1, 2.7, 2.8), (s0 - 0.12, s1 + 0.12, 1.08, 1.2), ((s0 + s1) / 2 - 0.02, (s0 + s1) / 2 + 0.02, 1.2, 2.7), (s0, s1, 1.93, 1.97)):
        P_.block(white, a, b, 0.02, 0.085, c, d)
xm, e = 34.3, 0.55                                     # hipped roof
y0, y1 = EDGE + 0.15, -40.0
add("Ferry", lead, ([(FX - e, y0 + e, 4.62), (45.5, y0 + e, 4.62), (45.5, y1 - e, 4.62), (FX - e, y1 - e, 4.62), (FX + 5.5, (y0 + y1) / 2, 7.6), (45.5, (y0 + y1) / 2, 7.6)], [(1, 0, 4, 5), (0, 3, 4), (3, 2, 5, 4)]),
    cube(FX - e, 45.4, y0 + e - 0.02, y0 + e + 0.03, 4.52, 4.68), cube(FX - e - 0.03, FX - e + 0.02, y1 - e, y0 + e, 4.52, 4.68))
add("Ferry", timber, *[cube(x - 0.10, x + 0.10, y - 0.10, y + 0.10, -2.4, G) for x in (FX + 0.1, FX + 2.4) for y in np.arange(-39.8, -28.5, 2.2)])
# slip: a planked ramp between fender piles, a gantry with the board on it, a chain across for the night
SL0, SL1 = 15.0, 22.2
n = 34
for k in range(n):
    t0, t1 = k / n, (k + 1) / n
    ya, yb, za, zb = EDGE - 10.5 * t0, EDGE - 10.5 * t1, 0.12 - 2.1 * t0, 0.12 - 2.1 * t1
    add("Ferry", timber, bar((SL0, (ya + yb) / 2, (za + zb) / 2 - 0.05 + rng.uniform(-0.006, 0.006)), (SL1, (ya + yb) / 2, (za + zb) / 2 - 0.05 + rng.uniform(-0.006, 0.006)), 0.285, 0.09, (0, 0.196, 1)))
for x in (SL0 - 0.35, SL1 + 0.35):
    for k in range(6):
        y, h = EDGE - 0.5 - k * 2.3, 1.75 + rng.uniform(-0.25, 0.35) + (0.9 if k == 5 else 0)
        lean = rng.uniform(-0.03, 0.03)
        for q in ((0, 0),) if k < 5 else ((0, 0), (0.34, -0.12), (-0.12, -0.34)):
            add("Ferry", timber, rod([(x + q[0], y + q[1], -2.6), (x + q[0] + lean, y + q[1], G + h)], 0.17, 10))
            add("Ferry", rust, turned([(0.185, -0.05), (0.18, 0.02), (0.0001, 0.05)], (x + q[0] + lean, y + q[1], G + h), 10))
    add("Ferry", timber, bar((x + 0.2 * (1 if x < 18 else -1), EDGE - 0.4, G + 0.55), (x + 0.2 * (1 if x < 18 else -1), EDGE - 12.2, G + 0.55), 0.10, 0.24))
for x in (SL0 - 0.1, SL1 + 0.1):
    add("Ferry", iron, cube(x - 0.09, x + 0.09, -27.34, -27.16, G, 4.55), *[bar((x, -27.25, 3.7), (x + s * 0.8, -27.25, 4.45), 0.05) for s in ((1,) if x < 18 else (-1,))], cube(x - 0.17, x + 0.17, -27.42, -27.08, G, G + 0.03))
add("Ferry", iron, cube(SL0 - 0.3, SL1 + 0.3, -27.32, -27.18, 4.45, 4.70), *[bar((SL0 + (SL1 - SL0) * k / 9, -27.25, 4.70), (SL0 + (SL1 - SL0) * (k + 0.5) / 9, -27.25, 5.15), 0.035) for k in range(9)], *[bar((SL0 + (SL1 - SL0) * (k + 1) / 9, -27.25, 4.70), (SL0 + (SL1 - SL0) * (k + 0.5) / 9, -27.25, 5.15), 0.035) for k in range(9)], cube(SL0, SL1, -27.28, -27.22, 5.13, 5.19))
sx = (SL0 + SL1) / 2
add("Ferry", iron, *chain((SL0, -27.25, G + 0.95), (sx, -27.25, G + 0.95), 0.16, 0.009, 0.09), *chain((sx, -27.25, G + 0.95), (SL1, -27.25, G + 0.95), 0.16, 0.009, 0.09), cube(sx - 0.03, sx + 0.03, -27.28, -27.22, G, G + 1.0))
add("Ferry", white, cube(sx - 0.92, sx + 0.92, -27.27, -27.17, 3.95, 4.40))
for x in (sx - 0.65, sx + 0.65):
    add("Ferry", iron, rod([(x, -27.2, 4.62), (x, -26.85, 4.72), (x, -26.75, 4.62)], 0.012, 5), turned([(0.09, 0.0), (0.07, 0.05), (0.02, 0.09)], (x, -26.75, 4.55), 12))
    add("Ferry", hall, turned([(0.0001, -0.03), (0.04, -0.005), (0.03, 0.03)], (x, -26.75, 4.55), 8))
light("point", (sx, -26.72, 4.50), 2350, 22, "night", 0.3)
flush("Ferry")
decal([(sx + 0.90, -27.168, 3.96), (sx - 0.90, -27.168, 3.96), (sx - 0.90, -27.168, 4.39), (sx + 0.90, -27.168, 4.39)], (0, 240, 944, 440), name="Ferry board")
light("point", (FX - 0.5, -31.0, 3.6), 2300, 40, "night", 0.05)

# Sheds on the water at both sides, so the harbour has shoulders.
def shed(x0, x1, y0, y1, eave, ridge, m, group="Sheds"):
    c = (x0 + x1) / 2
    v = [(x0, y0, -0.3), (x1, y0, -0.3), (x1, y1, -0.3), (x0, y1, -0.3), (x0, y0, eave), (x1, y0, eave), (x1, y1, eave), (x0, y1, eave), (c, y0, ridge), (c, y1, ridge)]
    add(group, m, (v, [(1, 0, 4, 8, 5), (2, 1, 5, 6), (3, 2, 6, 9, 7), (0, 3, 7, 4)]))
    add(group, lead, ([(x0 - 0.3, y0 + 0.3, eave - 0.1), (c, y0 + 0.3, ridge + 0.08), (c, y1 - 0.3, ridge + 0.08), (x0 - 0.3, y1 - 0.3, eave - 0.1), (x1 + 0.3, y0 + 0.3, eave - 0.1), (x1 + 0.3, y1 - 0.3, eave - 0.1)], [(0, 1, 2, 3), (1, 4, 5, 2)]))
    for y in np.arange(y1 + 0.3, y0, 2.4):
        for x in (x0 + 0.2, x1 - 0.2):
            add(group, timber, rod([(x, y, -2.4), (x, y, -0.2)], 0.15, 7))


shed(-24, -8.6, -36.6, -60, 5.2, 8.8, clap)
shed(26.5, 36, -40.2, -62, 4.4, 7.4, clap)
for x, y, s in ((-8.55, -44, 1), (-8.55, -52, 1), (26.45, -46, -1), (26.45, -54, -1)):
    add("Sheds", gap, cube(x - 0.02, x + 0.03 * s, y - 1.1, y + 1.1, 0.3, 3.0))
    add("Sheds", white, *[cube(x, x + 0.06 * s, y + a, y + b, c, d) for a, b, c, d in ((-1.22, -1.1, 0.3, 3.1), (1.1, 1.22, 0.3, 3.1), (-1.22, 1.22, 3.0, 3.12))])
for x, y, w in ((-8.30, -48.0, 60), (26.2, -50.0, 45)):
    add("Sheds", hall, turned([(0.0001, -0.05), (0.05, 0.0), (0.0001, 0.05)], (x, y, 3.5), 8))
    add("Sheds", iron, turned([(0.18, 0.03), (0.05, 0.12), (0.0001, 0.13)], (x, y, 3.5), 12))
    light("point", (x + (0.25 if x < 0 else -0.25), y, 3.4), 2300, w, "night", 0.05)
flush("Sheds")

# ================================================================ harbour water
def left(y):
    return HX1 if y > BACK else -13 if y > -60 else -8.6 - 0.60 * (-60 - y)


def right(y):
    return FX + 5 if y > -40 else 31 if y > -62 else 26.6 + 0.95 * (-62 - y)


ys = [EDGE + 0.05, -30, -33, BACK, BACK - 0.01, -39.99, -40.01, -46, -53, -59.99, -61.99, -66, -72, -78, -83]
nx = 14
v = [(left(y) + (right(y) - left(y)) * i / nx, y, SEA) for y in ys for i in range(nx + 1)]
mesh(v, [((j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, j * (nx + 1) + i + 1, j * (nx + 1) + i) for j in range(len(ys) - 1) for i in range(nx)], sea, "Water")

# ================================================================ boats
def boat(M_, group, name=True, gear=True, sides=1):
    """A lobster boat, 10.4 m: high flared bow, low sheer aft, wheelhouse forward, open working deck. Local x forward, water at z 0."""
    T = lambda x, y, z: tuple(M_ @ Vector((x, y, z)))
    N, L = 22, 10.4
    X = lambda t: -L * 0.5 + L * t
    beam = lambda t: 1.62 * (1 - max(0.0, (t - 0.42) / 0.58) ** 2.3) * (0.90 + 0.10 * min(1, t / 0.3)) + 0.015
    sheer = lambda t: 0.82 + 0.10 * (1 - t) ** 2 + 1.02 * max(0.0, (t - 0.28) / 0.72) ** 1.8
    rows = ((-0.35, 0.60, 0.80), (0.0, 0.86, 0.93), (0.10, 0.90, 0.94), (0.55, 0.965, 0.98), (1.0, 1.0, 1.0))    # height share, width aft, ...
    P, Q = [], []
    for i in range(N + 1):
        t = i / N
        b, s = beam(t), sheer(t)
        flare = max(0.0, (t - 0.45) / 0.55)
        prof = []
        for hh, wa, wb in rows:
            z = hh if hh <= 0.1 else 0.1 + (s - 0.1) * (hh - 0.1) / 0.9
            w = b * (wa * (1 - flare * 0.62 * (1 - max(0, hh))) if hh < 1 else 1)
            prof.append((X(t) + (0.42 * flare ** 3 * max(0, hh)), w, z))
        P.append(prof)
    m = len(rows)
    for sgn in (-1, 1):
        v = [T(x, sgn * w, z) for pr in P for x, w, z in pr]
        for lo, hi, mm in ((0, 1, rust), (1, 2, cabin), (2, m - 1, hull)):
            f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(N) for j in range(lo, hi)]
            add(group, mm, (v, f if sgn < 0 else [q[::-1] for q in f]))
        rail = [T(X(i / N) + 0.42 * max(0.0, (i / N - 0.45) / 0.55) ** 3, sgn * (beam(i / N) - 0.02), sheer(i / N) + 0.02) for i in range(N + 1)]
        add(group, cabin, *[bar(a, b, 0.11, 0.05) for a, b in zip(rail, rail[1:])])
        guard = [T(X(i / N) + 0.30 * max(0.0, (i / N - 0.45) / 0.55) ** 3, sgn * (beam(i / N) + 0.015), sheer(i / N) - 0.13) for i in range(N)]
        add(group, rope, rod(guard, 0.028, 6))
        inner = [(X(i / N), sgn * (beam(i / N) - 0.09), sheer(i / N)) for i in range(N - 4)]
        v = [T(x, y, z) for x, y, z in inner] + [T(x, y, 0.30) for x, y, z in inner]
        k = len(inner)
        add(group, cabin, (v, [(i, i + 1, k + i + 1, k + i) if sgn < 0 else (i + 1, i, k + i, k + i + 1) for i in range(k - 1)]))
    b0 = beam(0) * 0.96
    add(group, hull, ([T(X(0), -b0 * 0.9, 0.0), T(X(0), b0 * 0.9, 0.0), T(X(0) - 0.06, b0 + 0.05, sheer(0)), T(X(0) - 0.06, -b0 - 0.05, sheer(0))], [(1, 0, 3, 2)]), )
    add(group, cabin, bar(T(X(0) - 0.03, -b0, sheer(0) + 0.02), T(X(0) - 0.03, b0, sheer(0) + 0.02), 0.13, 0.05))
    if name:
        q = -1
        for yy, order in (((b0 * 0.55), 1),):
            decal([T(X(0) - 0.055, 0.72, 0.42), T(X(0) - 0.055, -0.72, 0.42), T(X(0) - 0.075, -0.72, 0.66), T(X(0) - 0.075, 0.72, 0.66)], (0, 460, 900, 610), name=group + " name")
    # decks
    d = [(X(t), beam(t) - 0.05) for t in np.linspace(0, 0.60, 8)]
    add(group, timber, ([T(x, -w, 0.32) for x, w in d] + [T(x, w, 0.32) for x, w in d], [(i, i + 1, 8 + i + 1, 8 + i) for i in range(7)]))
    d = [(X(t) + 0.42 * max(0, (t - 0.45) / 0.55) ** 3, beam(t) - 0.03, sheer(t) - 0.03) for t in np.linspace(0.58, 0.995, 9)]
    add(group, cabin, ([T(x, -w, z) for x, w, z in d] + [T(x, 0, z + 0.05) for x, w, z in d] + [T(x, w, z) for x, w, z in d], [(9 * r + i, 9 * r + i + 1, 9 * r + 10 + i, 9 * r + 9 + i) for r in range(2) for i in range(8)]))
    # trunk cabin and wheelhouse
    x0, x1, w, z0, z1 = X(0.44), X(0.66), 1.12, 0.32, 2.62
    fz = 1.55
    v = [T(x0, -w, z0), T(x1, -w, z0), T(x1, w, z0), T(x0, w, z0), T(x0, -w, z1), T(x1 - 0.26, -w, z1), T(x1 - 0.26, w, z1), T(x0, w, z1), T(x1, -w, fz), T(x1, w, fz)]
    add(group, cabin, (v, [(0, 1, 8, 5, 4), (2, 3, 7, 6, 9), (1, 2, 9, 8)]), ([T(x1, -w, fz), T(x1, w, fz), T(x1 - 0.26, w, z1), T(x1 - 0.26, -w, z1)], [(0, 1, 2, 3)]))
    for s in (-1, 1):                                  # side windows
        for a, b in ((x0 + 0.22, x0 + 1.05), (x0 + 1.18, x1 - 0.34)):
            add(group, gap, bar(T(a, s * (w + 0.004), 2.0), T(b, s * (w + 0.004), 2.0), 0.02, 0.66))
            add(group, pane, ([T(a, s * (w + 0.017), 1.68), T(b, s * (w + 0.017), 1.68), T(b, s * (w + 0.017), 2.32), T(a, s * (w + 0.017), 2.32)], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)]))
            add(group, white, *[bar(T(p[0], s * (w + 0.02), p[1]), T(q[0], s * (w + 0.02), q[1]), 0.03, 0.045) for p, q in (((a, 1.66), (b, 1.66)), ((a, 2.34), (b, 2.34)), ((a, 1.64), (a, 2.36)), ((b, 1.64), (b, 2.36)))])
    for k in range(3):                                 # three panes raked forward
        a, b = -w + 0.10 + k * 0.70, -w + 0.10 + k * 0.70 + 0.62
        f = lambda y, z, o: T(x1 - 0.26 * (z - fz) / (z1 - fz) + o, y, z)
        add(group, gap, ([f(a, 1.72, 0.006), f(b, 1.72, 0.006), f(b, 2.42, 0.006), f(a, 2.42, 0.006)], [(0, 1, 2, 3)]))
        add(group, pane, ([f(a, 1.72, 0.018), f(b, 1.72, 0.018), f(b, 2.42, 0.018), f(a, 2.42, 0.018)], [(0, 1, 2, 3)]))
        add(group, white, *[bar(f(p[0], p[1], 0.02), f(q[0], q[1], 0.02), 0.035, 0.035) for p, q in (((a, 1.70), (b, 1.70)), ((a, 2.44), (b, 2.44)), ((a, 1.70), (a, 2.44)), ((b, 1.70), (b, 2.44)))])
    add(group, cabin, bar(T(x0 - 0.95, 0, z1 + 0.05), T(x1 + 0.12, 0, z1 + 0.05), 2.62, 0.09))
    add(group, hull, bar(T(x0 - 0.96, 0, z1 - 0.01), T(x1 + 0.13, 0, z1 - 0.01), 2.64, 0.04))
    add(group, iron, *[rod([T(x0 - 0.85, s * 1.16, 0.75), T(x0 - 0.85, s * 1.16, z1)], 0.025, 6) for s in (-1, 1)])
    c0, c1 = X(0.66), X(0.84)
    add(group, cabin, ([T(c0, -0.95, 1.0), T(c1, -0.62, 1.3), T(c1, 0.62, 1.3), T(c0, 0.95, 1.0), T(c0, -0.85, 1.72), T(c1 - 0.12, -0.52, 1.88), T(c1 - 0.12, 0.52, 1.88), T(c0, 0.85, 1.72)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (4, 5, 6, 7)]))
    add(group, iron, turned([(0.20, 0), (0.20, 0.06), (0.0001, 0.08)], T((c0 + c1) / 2, 0, 1.80), 14))
    # mast, boom, radar, aerials, lamps that are off, samson post, hauler
    mx = x0 + 0.5
    add(group, white, rod([T(mx, 0, z1), T(mx, 0, z1 + 2.7)], 0.045, 8, taper=(1.2, 0.8)), bar(T(mx, -0.55, z1 + 1.75), T(mx, 0.55, z1 + 1.75), 0.05), turned([(0.0001, 0.0), (0.24, 0.02), (0.29, 0.07), (0.29, 0.14), (0.22, 0.20), (0.0001, 0.23)], T(mx + 0.55, 0, z1 + 0.52), 18))
    add(group, iron, rod([T(mx + 0.55, 0, z1 + 0.05), T(mx + 0.55, 0, z1 + 0.55)], 0.05, 8), rod([T(mx, 0, z1 + 2.4), T(X(0.01), 0, 2.2)], 0.007, 4), rod([T(mx, 0, z1 + 2.5), T(X(0.99) + 0.4, 0, 1.95)], 0.007, 4), *[rod([T(mx, s * 0.5, z1 + 1.75), T(mx - 0.2, s * 1.25, z1 + 0.1)], 0.006, 4) for s in (-1, 1)],
        rod([T(mx - 0.1, 0, z1 + 0.6), T(X(0.12), 0, z1 + 1.25)], 0.035, 7), rod([T(X(0.12), 0, z1 + 1.25), T(mx, 0, z1 + 2.5)], 0.006, 4))
    add(group, white, *[rod([T(mx + 0.3, s * 1.05, z1 + 0.1), T(mx + 0.2, s * 1.1, z1 + 3.0)], 0.011, 5, taper=(1, 0.35)) for s in (-1, 1)])
    add(group, iron, rod([T(X(0.93), 0, sheer(0.93)), T(X(0.93), 0, sheer(0.93) + 0.42)], 0.06, 8), bar(T(X(0.93), -0.2, sheer(0.93) + 0.3), T(X(0.93), 0.2, sheer(0.93) + 0.3), 0.05), turned([(0.0001, -0.05), (0.20, -0.05), (0.13, 0.0), (0.20, 0.05), (0.0001, 0.05)], T(x0 + 0.35, -1.42, 1.35), 14, Matrix.Rotation(math.pi / 2, 4, "X")))
    if gear:
        for k, (x, y, z, a) in enumerate(((-4.3, -0.62, 0.33, 0.02), (-4.3, 0.10, 0.33, -0.04), (-4.28, 0.78, 0.33, 0.03), (-4.3, -0.3, 0.68, 0.05), (-4.32, 0.45, 0.68, -0.03), (-3.25, 0.62, 0.33, 0.4))):
            add(group, trap, *pot(M_ @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Z")))
        v, f = coil(-2.6, -0.5, 0.33, 0.28, 9, 0.014)
        add(group, rope, ([T(*p) for p in v], f))
        add(group, buoy_o, turned([(0.20, 0), (0.22, 0.3), (0.23, 0.34), (0.20, 0.33), (0.18, 0.02)], T(-2.0, 0.7, 0.33), 16))
        for x in (-3.6, -0.9, 1.4):                   # old tyres on the quay side
            R, r = 0.23, 0.075
            add(group, rubber, rod([T(x + R * math.cos(a), sides * (beam(0.5 + x / L) + 0.10), 0.55 + R * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], r, 8, True))
            add(group, rope, rod([T(x, sides * (beam(0.5 + x / L) + 0.05), 0.80), T(x, sides * (beam(0.5 + x / L) - 0.05), sheer(0.5 + x / L) + 0.03)], 0.009, 5))
    return T, X, beam, sheer


B1 = Matrix.Translation((8.4, -29.80, SEA)) @ Matrix.Rotation(math.radians(181.2), 4, "Z") @ Matrix.Rotation(math.radians(1.3), 4, "X")
T, X, beam, sheer = boat(B1, "Patience", sides=-1)
for a, b, d in ((T(X(0.93), 0, sheer(0.93) + 0.3), (MOOR[1][0], MOOR[1][1], G + 0.24), 0.28), (T(X(0.03), -1.2, sheer(0.03)), (MOOR[2][0], MOOR[2][1], G + 0.24), 0.30), (T(X(0.03), -1.2, sheer(0.03)), (MOOR[1][0] + 0.1, MOOR[1][1], G + 0.28), 0.55)):
    add("Patience", rope, rod(sag(a, b, d, 16), 0.016, 6))
for (x, y), k in zip(MOOR[1:], (3, 3)):
    for q in range(k):
        add("Patience", rope, rod([(x + (0.145 + 0.004 * q) * math.cos(a), y + (0.145 + 0.004 * q) * math.sin(a), G + 0.17 + 0.034 * q + 0.01 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], 0.016, 6, True))
flush("Patience")
B2 = Matrix.Translation((4.6, -52.0, SEA)) @ Matrix.Rotation(math.radians(148), 4, "Z") @ Matrix.Rotation(math.radians(-2), 4, "X")
T2, *_ = boat(B2, "Far boat", False, False)
flush("Far boat")
p = T2(-0.12, 0, 5.0)
lathe([(0.0001, -0.06), (0.05, 0.0), (0.0001, 0.06)], beacon, "Riding light", 10, loc=p)
light("point", (p[0], p[1], p[2] - 0.15), 3000, 14, "night", 0.05)

# ================================================================ across the water
def ridge(y, x0, x1, z, amp, seed, n=70):
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(5)]
    v = []
    for i in range(n + 1):
        u = i / n
        h = z + amp * (0.5 * math.sin(3.1 * u * 2 + ph[0]) + 0.28 * math.sin(7.3 * u * 2 + ph[1]) + 0.13 * math.sin(17 * u * 2 + ph[2]) + 0.06 * math.sin(41 * u * 2 + ph[3])) + r.uniform(-0.12, 0.12) * amp * 0.4
        v += [(x0 + (x1 - x0) * u, y, SEA - 0.2), (x0 + (x1 - x0) * u, y, max(SEA + 0.6, h))]
    return v, [(2 * i + 2, 2 * i, 2 * i + 1, 2 * i + 3) for i in range(n)]


add("Shore", far, ridge(-96, -62, 74, 6.2, 5.2, 5), ridge(-86.5, -46, 62, 1.6, 1.8, 8, 90))
r = random.Random(77)
x = -40.0
glows = []
while x < 56:                                          # small roofs along the far quay, drawn as if they were further off
    w, h, y = r.uniform(1.6, 3.6), r.uniform(1.3, 3.0), -84.0 - r.uniform(0, 1.6)
    if r.random() < 0.86:
        z = SEA + 0.75
        v = [(x, y, SEA), (x + w, y, SEA), (x + w, y, z + h), (x, y, z + h), (x + w / 2, y, z + h + w * 0.28)]
        add("Shore", far, (v, [(1, 0, 3, 4, 2)]))
        for _ in range(r.choice((0, 0, 1, 1, 2, 3))):
            a, b, s = x + r.uniform(0.2, max(0.25, w - 0.5)), z + r.uniform(0.2, max(0.3, h - 0.5)), r.uniform(0.13, 0.22)
            add("Shore", far_w if r.random() < 0.8 else lit_c, ([(a + s, y + 0.05, b), (a, y + 0.05, b), (a, y + 0.05, b + s * 1.35), (a + s, y + 0.05, b + s * 1.35)], [(0, 1, 2, 3)]))
    x += w + r.uniform(-0.2, 0.7)
for x, z, hot in ((-19, 1.9, 1), (-12.5, 0.7, 1), (-6.2, 0.5, 0), (3.5, 1.0, 1), (9.2, 0.6, 1), (15.8, 2.4, 0), (22.5, 0.7, 1), (31, 0.9, 1), (39, 1.5, 0)):    # quay lamps
    add("Shore", beacon if not hot else flame, ball((x, -83.6, z), 0.085 if hot else 0.07, 5, 8))
add("Shore", far, ([(20.0, -85.5, 0), (21.6, -85.5, 0), (21.6, -85.5, 4.2), (20.0, -85.5, 4.2), (20.8, -85.5, 8.4)], [(1, 0, 3, 4, 2)]))    # a steeple
# the breakwater and its light
bw = []
for k in range(70):
    t = k / 69
    c = (-21 + 17.5 * t + r.uniform(-0.4, 0.4), -74 + r.uniform(-0.9, 0.9), SEA + r.uniform(-0.1, 0.55))
    v, f = ball(c, r.uniform(0.5, 0.95), 4, 6, 0.75)
    bw.append(([(p[0] + r.uniform(-0.14, 0.14), p[1] + r.uniform(-0.14, 0.14), p[2] + r.uniform(-0.1, 0.1)) for p in v], f))
add("Shore", stone, *bw)
LX, LY = -4.0, -74.0
add("Shore", cabin, turned([(1.25, SEA - 0.2), (1.2, 0.0), (1.02, 0.1), (0.72, 5.4), (0.72, 5.5)], (LX, LY, 0), 20))
add("Shore", rust, turned([(0.905, 2.0), (0.83, 3.3)], (LX, LY, 0.0), 20), turned([(0.62, 6.5), (0.45, 6.8), (0.08, 7.05), (0.05, 7.4), (0.0001, 7.42)], (LX, LY, 0), 16))
add("Shore", iron, turned([(0.70, 5.5), (1.05, 5.52), (1.05, 5.62), (0.55, 5.62), (0.55, 5.75)], (LX, LY, 0), 20), *[rod([(LX + 1.0 * math.cos(a), LY + 1.0 * math.sin(a), 5.6), (LX + 1.0 * math.cos(a), LY + 1.0 * math.sin(a), 6.2)], 0.02, 4) for a in np.linspace(0, 6.28, 12, endpoint=False)], rod([(LX + math.cos(a), LY + math.sin(a), 6.2) for a in np.linspace(0, 6.28, 20, endpoint=False)], 0.02, 4, True), *[rod([(LX + 0.55 * math.cos(a), LY + 0.55 * math.sin(a), 5.7), (LX + 0.55 * math.cos(a), LY + 0.55 * math.sin(a), 6.55)], 0.025, 4) for a in np.linspace(0, 6.28, 8, endpoint=False)])
add("Shore", beacon, turned([(0.0001, 5.85), (0.2, 5.9), (0.24, 6.1), (0.2, 6.32), (0.0001, 6.38)], (LX, LY, 0), 14))
light("point", (LX, LY + 0.1, 6.1), 3600, 900, "night", 0.24)
for x, y, m, col in ((11.5, -67.0, red_l, (1.0, 0.05, 0.02)), (1.2, -70.0, green_l, (0.05, 1.0, 0.35))):    # channel buoys
    add("Shore", iron, turned([(0.55, SEA - 0.1), (0.55, SEA + 0.35), (0.22, SEA + 0.55), (0.12, SEA + 1.7), (0.0001, SEA + 1.75)], (x, y, 0), 10))
    add("Shore", m, ball((x, y, SEA + 1.86), 0.10, 5, 8))
    light("point", (x, y + 0.2, SEA + 1.86), col, 25, "night", 0.1)
flush("Shore")

# ================================================================ parked cars, leaves
for x, y, t in ((-19.4, -22.45, math.pi / 2 + 0.03), (-26.5, -22.5, -math.pi / 2), (17.6, -22.4, -math.pi / 2 + 0.02)):
    for c in place("covered_car", (x, y, 0.0), t, 1.0, wet=0.7).children:
        c.modifiers.new("Lighter", "DECIMATE").ratio = 0.40 if "wheel" in c.name else 0.75
bits = []
for k in range(230):
    y = rng.choice((KERB - rng.uniform(0.34, 0.7), rng.uniform(-26.9, -23.9), -26.95 + abs(rng.gauss(0, 0.12)), RAIL + rng.uniform(-0.3, 0.25)))
    x = rng.uniform(-13.5, 14)
    if x < HX1 and y < FRONT + 0.05:
        continue
    a, s, c = rng.uniform(0, 6.28), rng.uniform(0.020, 0.044), rng.uniform(-0.3, 0.5)
    q = [(0, -1.0, 0), (0.45, -0.3, 0.12 * c), (0.36, 0.5, 0.06), (0, 1.1, 0.2 * c), (-0.36, 0.5, 0.1), (-0.45, -0.3, 0.06), (0, 0, 0)]
    bits.append(([(x + s * (u * math.cos(a) - w * math.sin(a)), y + s * (u * math.sin(a) + w * math.cos(a)), G + 0.009 + s * max(z, 0)) for u, w, z in q], [(i, (i + 1) % 6, 6) for i in range(6)]))
soup(bits, leaf_m, "Leaves")
bits = []
for k in range(16):                                    # ticket stubs that got this far
    x, y, a = rng.uniform(-8.5, 9), rng.uniform(-26.6, -23.9), rng.uniform(0, 6.28)
    q = [(-0.024, -0.013), (0.024, -0.013), (0.024, 0.013), (-0.024, 0.013)]
    bits.append(([(x + u * math.cos(a) - w * math.sin(a), y + u * math.sin(a) + w * math.cos(a), G + 0.0085 + rng.uniform(0, 0.002)) for u, w in q], [(0, 1, 2, 3)]))
soup(bits, paper, "Stubs")

# ================================================================ light
# The same sky as the street: one cloud picture, cubed and turned blue. Nothing comes up from below, where the road will be.
sky((0.1, 0.17, 0.3), 0.05)
w_ = C.scene.world.node_tree
bg = w_.nodes["Background"]
co, turn_ = w_.nodes.new("ShaderNodeTexCoord"), w_.nodes.new("ShaderNodeMapping")
turn_.inputs["Rotation"].default_value = (0, 0, 1.1)
cloud, grey, power_ = w_.nodes.new("ShaderNodeTexEnvironment"), w_.nodes.new("ShaderNodeRGBToBW"), w_.nodes.new("ShaderNodeMath")
cloud.image = bpy.data.images.load(str(SCANS / "kloofendal_overcast_puresky/sky.hdr"))
power_.operation, power_.inputs[1].default_value = "POWER", 3.0
night_ = w_.nodes.new("ShaderNodeVectorMath")
night_.operation, night_.inputs[0].default_value = "SCALE", (0.36, 0.56, 0.74)
soft = w_.nodes.new("ShaderNodeMath")          # the moon behind the cloud, held back so it stays a night
soft.operation = "DIVIDE"
under = w_.nodes.new("ShaderNodeMath")
under.operation, under.inputs[1].default_value, under.inputs[2].default_value = "MULTIPLY_ADD", 0.065, 1.0
sep, up_, by = w_.nodes.new("ShaderNodeSeparateXYZ"), w_.nodes.new("ShaderNodeMapRange"), w_.nodes.new("ShaderNodeMath")
up_.inputs["From Min"].default_value, up_.inputs["From Max"].default_value, up_.inputs["To Min"].default_value = -0.10, 0.0, 0.25
by.operation = "MULTIPLY"
for a_, b_ in ((co.outputs["Generated"], turn_.inputs[0]), (turn_.outputs[0], cloud.inputs[0]), (cloud.outputs[0], grey.inputs[0]), (grey.outputs[0], power_.inputs[0]), (power_.outputs[0], under.inputs[0]), (power_.outputs[0], soft.inputs[0]), (under.outputs[0], soft.inputs[1]), (soft.outputs[0], by.inputs[0]),
               (co.outputs["Generated"], sep.inputs[0]), (sep.outputs[2], up_.inputs["Value"]), (up_.outputs[0], by.inputs[1]), (by.outputs[0], night_.inputs["Scale"]), (night_.outputs[0], bg.inputs[0])):
    w_.links.new(a_, b_)
for at_, aim, watts, col, size in (((9, -4, 17), (-5, -27, 2), 620, (0.42, 0.66, 1.0), 9), ((-2, -62, 20), (2, -27, 1), 900, (0.30, 0.55, 1.0), 9)):
    light("area", at_, col, watts, "night", size, aim=aim).visible_camera = False

# The Marlow across the road, as light. Each lamp has the size and place of the real thing, so wet stone can catch its shape.
RED = (1.0, 0.035, 0.018)
SIGN = [((0, -3.80, 3.58), (0, -30, 3.2), 9.4, 0.16, HOT, 120), ((0.2, -3.52, 4.62), (0, -30, 4.62), 7.3, 1.0, (1.0, 0.78, 0.50), 65), ((0, -3.62, 5.22), (0, -30, 5.2), 10.0, 0.20, RED, 90),
        ((0, -3.85, 3.92), (0, -30, 3.9), 10.0, 0.16, RED, 75), ((0, -3.50, 6.55), (0, -30, 6.5), 6.8, 0.85, RED, 70), ((0, -1.6, 10.2), (0, -30, 9.0), 0.9, 5.4, (1.0, 0.80, 0.52), 30), ((0, -0.6, 2.2), (0, -30, 1.2), 9.0, 2.6, kelvin(2400), 60)]
for at_, aim, wide, tall, col, watts in SIGN:
    light("area", at_, col, watts * 4.0, "sign", wide, aim=aim, size_y=tall, name="Marlow")

# ================================================================ what the player can do here
walk("quay", [(-13.0, -27.0, G), (13.0, -27.0, G), (13.0, KERB + 0.35, G), (-13.0, KERB + 0.35, G)], "wet_pavement", wet=True)
spot("home", (DX - 0.05, -26.05, G), (0.6, 0.0, 4.4))
spot("rail", (-1.35, -26.35, G), (-3.2, -74.0, 1.3))
sound("water", (-1.0, -28.6, SEA + 0.2), "harbour.lap", 0.5)
sound("halyard", (8.0, -29.8, 3.4), "harbour.halyard", 0.25)
sound("buoy", (1.2, -60.0, 0.0), "harbour.bell", 0.2)
probe((-6.5, -24.9, G + 1.5), (-45, FRONT, G), (-1.0, 1.0, 14))
probe((4.5, -24.9, G + 1.5), (-1.0, -27.2, G), (45, 1.0, 14))
probe((1.0, -30.6, 0.6), (-24, -84, SEA), (45, -27.6, 22))
mirror_floor(G)

E_H = (DX - 0.05, -26.05, G + 1.60)
shot("home", E_H, (0.6, 0.0, 4.0), 18)
shot("home_p", E_H, (1.0, 0.0, 4.2), 32, res=(9, 19.5))
shot("road", (2.0, -9.5, 1.6), (-4.4, -27, 2.7), 20)
shot("road_e", (-6.0, -12.0, 1.6), (6.5, -27, 1.9), 20)
shot("doors", (0.6, -1.5, G + 1.6), (-1.5, -27, 2.4), 24)
shot("west", (4.0, -15.0, 1.6), (-45, -13.0, 4.2), 22)
shot("east", (-4.0, -15.0, 1.6), (45, -13.0, 4.0), 22)
shot("rail", (-1.35, -26.35, G + 1.6), (-0.6, -74.0, 0.6), 22)
shot("rail_e", (-3.4, -25.9, G + 1.6), (10.0, -31.0, 0.6), 22)
shot("door", (DX + 0.5, -25.55, G + 1.55), (DX - 0.05, FRONT, G + 1.35), 26)
shot("bell", (BX_ - 0.12, FRONT + 0.55, 1.62), (BX_ - 0.10, FRONT, 1.45), 35)
shot("bakery", (-10.6, -23.6, G + 1.5), (-10.4, FRONT, 1.75), 22)
shot("notice", (NX + 0.05, NY + 1.15, G + 1.6), (NX, NY, G + 1.47), 24)
shot("window", (-5.5, -20.5, 1.6), (-8.55, FRONT, 8.0), 60)
shot("house", (-3.5, -13.0, 1.6), (-9.0, -27, 4.6), 22)
shot("side", (8.0, -14.0, 1.6), (13.5, 20, 4.0), 24)
shot("ground", (-4.9, -24.9, G + 1.6), (-6.6, -23.9, G + 0.2), 26)
shot("bench", (-2.0, -24.4, G + 1.4), (-3.5, -26.5, G + 0.5), 28)

shot("cat", (-4.0, -8.0, 1.6), (-8.55, FRONT, 7.95), 150)
shot("ice", (-12.0, -15.0, 1.6), (-45, -14.0, 7.0), 40)
shot("slip", (11.0, -25.0, G + 1.6), (19, -29.5, 2.0), 22)
shot("buoy", (3.0, -24.9, G + 1.6), (3.9, -27.0, G + 1.1), 28)
shot("boat", (6.0, -26.35, G + 1.6), (9.4, -30.0, -0.6), 20)
shot("traps", (10.4, -25.0, G + 1.6), (12.4, -26.6, G + 0.3), 26)
for n_, e_, a_ in (("g1", (-13, -5.2), (-45, 6)), ("g2", (-13, -5.2), (-45, -20)), ("g3", (13, -5.2), (45, 4)), ("g4", (13, -5.2), (45, -22)), ("g5", (13, -26.4), (30, -5)), ("g6", (-13, -24), (-40, -8)), ("g7", (12.5, -7), (14, 30)), ("g8", (-13, -26), (-24, 10))):
    shot(n_, (*e_, 1.7), (*a_, 4.0), 16)
names = os.environ.pop("SHOT", "")
finish()


# ================================================================ looking at it
def look():
    s = C.scene
    d = C.evaluated_depsgraph_get()
    print("ROOM triangles", sum(len(o.evaluated_get(d).data.loop_triangles) or sum(len(p.vertices) - 2 for p in o.evaluated_get(d).data.polygons) for o in s.objects if o.type == "MESH"), flush=True)
    if os.environ.get("STREET"):
        path = ROOT.parent / "benchmark" / "build" / "prepared.blend"
        with bpy.data.libraries.load(str(path), link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n not in ("Home",)]
        for o in dst.objects:
            if o.name.startswith("Road"):
                bpy.data.objects.remove(o)
                continue
            s.collection.objects.link(o)
            if o.name.split(".")[0] in ("Road",):
                o.hide_render = True
        tar = bpy.data.materials.get("Wet asphalt") or next((m for m in bpy.data.materials if m.name.lower().startswith(("road", "wet road", "asphalt", "tar"))), None)
        print("road wears", tar, flush=True)
        mesh([(-60, KERB, 0), (60, KERB, 0), (60, -4.9, 0), (-60, -4.9, 0)], [(0, 1, 2, 3)], tar, "Test road")
        for o in s.objects:
            if o.type == "LIGHT" and o.get("layer") == "sign":
                o.hide_render = True
    for name in [x for x in names.split(",") if x]:
        q = K._shots[name]
        w = int(os.environ.get("RES", 960))
        a, b = q["res"]
        s.render.resolution_x, s.render.resolution_y = (w, round(w * b / a)) if a >= b else (round(w * a / b), w)
        dim(q["layers"])
        lib.camera(q["eye"], q["aim"], q["lens"], q["fstop"], level=False)
        s.camera.data.clip_start = 0.02
        lib.develop(str(ROOT / "build" / "quay" / (name + os.environ.get("TAG", "") + ".png")), 0.06, 0.01, 0.2)


look()
