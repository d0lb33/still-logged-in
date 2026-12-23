"""The telephone in the kiosks, and the kiosk's door. The kiosk itself stays baked in its block (blender/street.py kiosk()); this hangs in it, in the same measure:
origin on the ground under its middle, the door toward -Y, the telephone on the back wall. Parts that move: door, handset, hook, flap, the keys k0..k11, and the cord in links c0..c25.
  SHOT=front RES=1400 SAMPLES=64 Blender -b --factory-startup -P things/payphone.py"""
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
for d in HERE.parents:
    if (d / "films/look/lib.py").exists():
        sys.path.insert(0, str(d / "films/look")); break
sys.path.insert(0, str(HERE.parents[1] / "blender"))
from thing import *  # noqa: E402,F401,F403
import lib  # noqa: E402
import street as S  # noqa: E402
from street import M, P, bx, pic, quad, rod  # noqa: E402
from craft import limb, outline, screws, screwed_plate, turned  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

thing("payphone")
V = Vector; X, Z, IN = V((1, 0, 0)), V((0, 0, 1)), V((0, -1, 0))                 # IN: toward whoever is calling
chrome = mat("Phone chrome", "own_enamel", 0.5, (0.50, 0.50, 0.49), (0.10, 0.75), metal=1.0, normal=0.8, dirt=0.45, wear=0.5, stain=0.25, stain_scale=5)
black = mat("Phone enamel", "own_enamel", 0.6, (0.016, 0.016, 0.018), (0.10, 0.70), normal=1.0, coat=0.5, dirt=0.4, wear=0.7, stain=0.3, stain_scale=4)
bakelite = mat("Phone bakelite", None, 1.0, (0.011, 0.010, 0.010), 0.30, coat=0.4, dirt=0.35, wear=0.4, stain=0.25, stain_scale=9)
dark = mat("Phone holes", None, 1.0, (0.003, 0.003, 0.003), 0.8)
steel = mat("Phone cord", "own_enamel", 0.3, (0.40, 0.40, 0.39), (0.25, 0.8), metal=1.0, dirt=0.7, stain=0.4, stain_scale=9)
G = random.Random(4)
Y, CX = 0.395, 0.05                                                                 # the face of the back wall; the telephone's middle


_n = [0]


def made(f):
    """What f() builds, with the street's paints resolved."""
    _n[0] += 1; return S.cast(f"phone {_n[0]}", f)


def slab(c, w, h, y0, y1, r, m, edge=0.004, name="Slab"):
    """A cast housing: round corners, from the wall at y0 out to y1, the front edge rolled over."""
    v, k = [], 5; rows = [(0, y0), (0, y1 + edge)] + [(edge * (1 - math.cos(a)), y1 + edge * (1 - math.sin(a))) for a in np.linspace(0.3, math.pi / 2, 4)]
    for d, y in rows:
        v += [(c[0] + a, y, c[1] + b) for a, b in outline(w - 2 * d, h - 2 * d, max(r - d, 0.001), k)]
    n = len(outline(w, h, r, k)); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n)] + [tuple(range((len(rows) - 1) * n, len(rows) * n))]
    return lib.mesh(v, f, m, name, smooth=35)


# ---------------------------------------------------------------- the housing: an upper box that opens with a key, and the coin vault under it
def housing():
    slab((CX, 1.350), 0.196, 0.330, Y, Y - 0.128, 0.014, black, name="Upper housing"); slab((CX, 1.100), 0.196, 0.158, Y, Y - 0.142, 0.012, black, 0.005, name="Vault")
    bx(CX, Y - 0.062, 1.1795, 0.186, 0.122, 0.006, dark, 0)                          # the seam between them
    face, y = Y - 0.128, Y - 0.142
    screwed_plate(V((CX, face, 1.352)), X, Z, 0.176, 0.306, chrome, dark, 0.008, "Face plate", 0.0024, 0.009, 3, 0.0036)
    for z in (1.40, 1.095):                                                          # a lock in the side of each: a round plug with a slot
        turned((CX + 0.098, Y - 0.06, z), (1, 0, 0), [(0.013, 0), (0.013, 0.003), (0.0105, 0.0045), (0, 0.0045)], chrome, 20); bx(CX + 0.1032, Y - 0.06, z - 0.005, 0.0010, 0.0022, 0.010, dark, 0)
    turned((CX - 0.052, y, 1.108), IN, [(0.020, 0), (0.020, 0.002), (0.0175, 0.0042), (0, 0.0042)], chrome, 28); bx(CX - 0.052, y - 0.0046, 1.100, 0.0028, 0.0010, 0.016, dark, 0)
    bx(CX + 0.050, y - 0.0005, 1.048, 0.062, 0.0030, 0.056, chrome, 0.0012); bx(CX + 0.050, y - 0.0024, 1.054, 0.050, 0.0016, 0.044, dark, 0)     # the coin return
    f2 = face - 0.0024
    bx(CX + 0.058, f2 - 0.003, 1.452, 0.030, 0.006, 0.036, chrome, 0.002); bx(CX + 0.058, f2 - 0.0064, 1.4565, 0.0026, 0.0010, 0.027, dark, 0)     # where coins go in
    turned((CX + 0.014, f2, 1.470), IN, [(0.0075, 0), (0.0075, 0.010), (0.006, 0.012), (0, 0.012)], chrome, 16); limb([(CX + 0.014, f2 - 0.008, 1.470), (CX + 0.026, f2 - 0.0105, 1.4675), (CX + 0.036, f2 - 0.0105, 1.4655)], [0.0042, 0.0036, 0.0030], chrome, 8, "Return lever")
    bx(CX + 0.032, f2 - 0.0008, 1.386, 0.088, 0.0016, 0.044, dark, 0.0004); pic(CX + 0.032, f2 - 0.0020, 1.389, 0.082, 0.038, "dialcard")          # the instructions
    bx(CX + 0.034, f2 - 0.0012, 1.246, 0.084, 0.0024, 0.118, chrome, 0.0010)          # the keypad's own plate
    for z in (1.255, 1.425):                                                         # the two cups of the cradle, at the left
        bx(CX - 0.057, f2 - 0.007, z - 0.013, 0.050, 0.014, 0.026, chrome, 0.004)
        for s in (-1, 1):
            limb([(CX - 0.057 + s * 0.024, f2 - 0.010, z), (CX - 0.057 + s * 0.026, f2 - 0.028, z), (CX - 0.057 + s * 0.022, f2 - 0.037, z + 0.004)], [0.0050, 0.0044, 0.0036], chrome, 8, "Cradle")
    turned((CX - 0.098, Y - 0.095, 1.125), (-1, 0, 0), [(0.0115, 0), (0.0115, 0.004), (0.0085, 0.0055), (0.0075, 0.016), (0.0055, 0.018)], chrome, 16)      # the cord's gland
    for _ in range(26):                                                              # scratches of a hundred waiting hands, nothing anybody can read
        x, z, a, l = CX + G.uniform(-0.08, 0.06), G.uniform(1.03, 1.17), G.uniform(-0.9, 0.9), G.uniform(0.004, 0.026); c, s = l * math.cos(a), l * math.sin(a)
        quad([(x, y - 0.0003, z), (x + c, y - 0.0003, z + s), (x + c, y - 0.0003, z + s + 0.0005), (x, y - 0.0003, z + 0.0005)], chrome)


def label(x, y, z, t):
    d = bpy.data.curves.new("Digit", "FONT"); d.body = t; d.size = 0.0105; d.align_x, d.align_y = "CENTER", "CENTER"; d.extrude = 0.0001; d.resolution_u = 2; d.materials.append(dark)
    o = bpy.data.objects.new("Digit", d); bpy.context.collection.objects.link(o); o.location = (x, y, z - (0.002 if t == "*" else 0)); o.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.view_layer.update(); m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); q = lib.put(m, "Digit"); q.matrix_world = o.matrix_world.copy(); bpy.data.objects.remove(o)


def keys():
    f = Y - 0.128 - 0.0048
    for i in range(12):
        x, z = CX + 0.034 + (i % 3 - 1) * 0.0235, 1.342 - i // 3 * 0.0250

        def one():
            slab((x, z), 0.0165, 0.0150, f + 0.004, f - 0.0042, 0.0030, chrome, 0.0012, "Key"); label(x, f - 0.0044, z, "123456789*0#"[i])
        part(f"k{i}", made(one), (x, f, z), (0, 1, 0))


# ---------------------------------------------------------------- the handset hangs upright in the cradle; the ear is at the top
HX, HY, H0, H1 = CX - 0.057, Y - 0.164, 1.244, 1.436


def handset():
    T = np.linspace(0, 1, 23)
    limb([(HX, HY - 0.004 - 0.030 * math.sin(math.pi * min(t, 1)) ** 0.8 if 0 < t < 1 else HY - 0.004, H0 + (H1 - H0) * t) for t in T], [0.0125 + 0.0025 * abs(2 * t - 1) ** 3 + 0.0012 * math.sin(math.pi * t) for t in T], bakelite, 20, "Handle", squash=0.86)
    for z, big in ((H1, 0.0275), (H0, 0.0290)):
        turned((HX, HY - 0.020, z), (0, 1, 0), [(0, -0.004), (big * 0.55, -0.003), (big * 0.88, 0.003), (big, 0.010), (big, 0.0175), (big * 0.985, 0.0182), (big * 0.985, 0.0190), (big, 0.0197), (big * 0.97, 0.0270), (big * 0.80, 0.0290), (big * 0.62, 0.0272), (0, 0.0266)], bakelite, 36, "Cap")
        for a, b in [(0, 0)] + [(0.0062 * math.cos(a), 0.0062 * math.sin(a)) for a in np.arange(6) * math.pi / 3] + [(0.0120 * math.cos(a), 0.0120 * math.sin(a)) for a in np.arange(12) * math.pi / 6]:
            turned((HX + a, HY + 0.0074, z + b), (0, 1, 0), [(0.0013, 0), (0, 0.0002)], dark, 8, "Hole")
    turned((HX, HY - 0.012, H0 - 0.027), (0, 0, -1), [(0.0080, -0.006), (0.0080, 0.004), (0.0062, 0.006), (0.0062, 0.014), (0.0045, 0.016)], chrome, 14, "Cord end")


def hook():
    limb([(HX, Y - 0.128, 1.405), (HX, Y - 0.146, 1.405), (HX, Y - 0.158, 1.410)], [0.006, 0.006, 0.0045], chrome, 10, "Hook")


def flap():
    bx(CX + 0.050, Y - 0.1450, 1.056, 0.049, 0.0016, 0.042, chrome, 0.0006); bx(CX + 0.050, Y - 0.1472, 1.060, 0.030, 0.0040, 0.004, chrome, 0.001)


# ---------------------------------------------------------------- the armoured cord: links along +Z, each about its own lower end. At rest it hangs in a loop; the game hangs it anew when the handset moves.
N, A_, B_ = 26, V((CX - 0.116, Y - 0.095, 1.125)), V((HX, HY - 0.012, H0 - 0.044))


def hung(a, b, length, n):
    """Points of a chain between two places, as long as it is: found by letting it settle."""
    p = np.linspace(a, b, n + 1) + np.outer(np.sin(np.linspace(0, math.pi, n + 1)), (-0.05, -0.02, -0.25)); q = p.copy(); l = length / n
    for _ in range(1500):
        v = (p - q) * 0.95; q = p.copy(); p = p + v; p[:, 2] -= 0.0004
        for _ in range(20):
            p[0], p[-1] = a, b
            for s in (0, 1):
                d = p[1 + s::2] - p[s:-1:2]; r = np.linalg.norm(d, axis=1, keepdims=True); d *= (r - l) / r * 0.5; p[s:-1:2] += d; p[1 + s::2] -= d
            for s, least in ((2, 1.93), (4, 3.55)):                                  # steel armour does not kink: no tighter than about 4 cm round
                for o in range(s):
                    i = np.arange(o, n + 1 - s, s); d = p[i + s] - p[i]; r = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); d *= np.minimum(0, (r - least * l) / r) * 0.35; p[i] += d; p[i + s] -= d
        on = p[:, 1] > Y - 0.262; p[on, 2] = np.maximum(p[on, 2], 0.9042); p[0], p[-1] = a, b                 # it lies on the shelf
    return p


def cord():
    L = 0.76 / N; pts = hung(A_, B_, 0.76, N)
    for i in range(N):
        a, b = V(pts[i]), V(pts[i + 1]); q = V((0, 0, 1)).rotation_difference(b - a)
        prof = [(0, 0)] + [(0.0034 if k % 2 else 0.0030, L * 1.05 * k / 20) for k in range(21)] + [(0, L * 1.05)]
        part(f"c{i}", made(lambda: turned(a, b - a, prof, steel, 9, "Link", smooth=70)), tuple(a), tuple((q @ V((0, 0, 1)))))
    meta["cord"] = dict(links=N, long=L, a=list(A_), b=list(B_))


# ---------------------------------------------------------------- the rest of the back wall
def wall():
    bx(0, Y - 0.13, 0.88, 0.62, 0.26, 0.020, M("zinc"), 0.004); bx(0, Y - 0.262, 0.872, 0.62, 0.006, 0.034, M("zinc"), 0.002)      # the shelf, its front edge turned down
    for x in (-0.24, 0.24):
        bx(x, Y - 0.10, 0.80, 0.022, 0.20, 0.080, M("zinc"), 0.003)
    screwed_plate(V((CX, Y, 1.265)), X, Z, 0.250, 0.560, black, dark, 0.012, "Back plate", 0.0040, 0.012, 8, 0.0044)
    pic(-0.235, Y - 0.004, 1.44, 0.20, 0.130, "dialcard"); pic(0.285, Y - 0.003, 1.28, 0.12, 0.17, "bill")
    rod([(-0.335, Y - 0.05, 0.965), (-0.135, Y - 0.05, 0.965)], 0.006, M("zinc"), 8)
    for k, (c, th, z) in enumerate((("yellow", 0.040, 0.9005), ("cream", 0.032, 0.9425))):            # directories, thumbed to death
        def book():
            for j in range(9):
                bx(-0.215 + G.uniform(-0.002, 0.002), Y - 0.135, z + th * j / 9, 0.200 - 0.004 * abs(j / 4 - 1), 0.160 + G.uniform(-0.002, 0.002), th / 9 * 0.86, P("cream"), 0.0004)
            bx(-0.215, Y - 0.135, z + th, 0.204, 0.166, 0.0012, P(c), 0.0004)
        c0 = V((-0.215, Y - 0.135, 0)); turn_ = Matrix.Translation(c0) @ Matrix.Rotation(0.03 - 0.10 * k, 4, "Z") @ Matrix.Translation(-c0)
        n0 = len(bpy.context.scene.collection.objects); book(); bpy.context.view_layer.update()
        for o in bpy.context.scene.collection.objects[n0:]:
            o.matrix_world = turn_ @ o.matrix_world
    turned((0.235, Y - 0.17, 0.900), (0, 0, 1), [(0.030, 0), (0.034, 0.012), (0.0325, 0.0125), (0.029, 0.003), (0, 0.003)], chrome, 24)            # an ashtray nobody empties
    for k in range(5):
        a = k * 1.3; limb([(0.235 + 0.012 * math.cos(a), Y - 0.17 + 0.012 * math.sin(a), 0.907), (0.235 + 0.024 * math.cos(a + 0.6), Y - 0.17 + 0.024 * math.sin(a + 0.6), 0.910 + 0.002 * k)], 0.0033, P("cream"), 7, "Butt")


# ---------------------------------------------------------------- the door: hung at the left, its glass in thin bars
def door_():
    c, w, y = P("red"), 0.772, -0.430
    for s in (-1, 1):
        bx(s * (w / 2 - 0.022), y, 0.080, 0.044, 0.030, 1.905, c, 0.004)
    bx(0, y, 0.080, w - 0.088, 0.024, 0.400, c, 0.004); bx(0, y, 1.935, w - 0.088, 0.030, 0.050, c, 0.004); bx(0, y - 0.0135, 0.100, w - 0.12, 0.003, 0.17, M("zinc"), 0.001)
    for z in (0.480, 0.965, 1.450):
        bx(0, y, z, w - 0.088, 0.024, 0.028, c, 0.003)
    bx(0, y, 0.480, 0.024, 0.020, 1.456, c, 0.003); quad([(-w / 2 + 0.04, y, 0.49), (w / 2 - 0.04, y, 0.49), (w / 2 - 0.04, y, 1.95), (-w / 2 + 0.04, y, 1.95)], M("glass"))
    x = w / 2 - 0.022
    for s in (-1, 1):
        yy = y + s * 0.015; limb([(x, yy, 1.03), (x, yy + s * 0.030, 1.045), (x, yy + s * 0.034, 1.14), (x, yy + s * 0.030, 1.235), (x, yy, 1.25)], 0.0085, chrome, 12, "Pull")
        for z in (1.03, 1.25):
            turned((x, yy, z), (0, s, 0), [(0.017, 0), (0.016, 0.003), (0, 0.003)], chrome, 16)
    for z in (0.35, 1.05, 1.78):
        rod([(-w / 2 - 0.004, y - 0.013, z), (-w / 2 - 0.004, y - 0.013, z + 0.095)], 0.0080, M("zinc"), 10)


made(housing); made(wall); keys(); cord()
part("door", made(door_), (-0.390, -0.443, 0), (0, 0, 1)); part("handset", made(handset), (HX, HY, (H0 + H1) / 2)); part("hook", made(hook), (HX, Y - 0.128, 1.405)); part("flap", made(flap), (CX + 0.050, Y - 0.145, 1.098))
shot("front", (0.10, -0.24, 1.42), (0.02, 0.36, 1.20), 24, res=(4, 5)); shot("close", (-0.10, 0.02, 1.40), (0.0, 0.30, 1.30), 32, res=(4, 3)); shot("door", (0.7, -2.4, 1.5), (0, 0, 1.1), 30, res=(4, 5))
finish(parked=0)
