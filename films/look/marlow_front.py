"""The Marlow in the rain. Blender -b -P marlow_front.py -- OUT.png [percent] [samples]"""
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403
from lib import C, Graph, Vector  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1 :]
OUT, PERCENT, SAMPLES = args[0], int(args[1]) if len(args) > 1 else 25, int(args[2]) if len(args) > 2 else 96
FUTURA = "/System/Library/Fonts/Supplemental/Futura.ttc"
fresh()
setup(2160, 3840, SAMPLES, PERCENT, exposure=0.3)
C.scene.view_settings.use_white_balance = True  # balanced for the bulbs, the way a night photograph is
C.scene.view_settings.white_balance_temperature = 4100
rng = random.Random(11)
WARM, HOT = kelvin(2550), kelvin(2700)


# ================================================================ materials
def wall():
    """Scanned peeling render, painted cream, with sixty winters of streaks and rust drawn down over it."""
    g = Graph("Weathered render")
    x, y, z = g.split()
    seam = g.fit(g.m("PINGPONG", g.add(z, 0.13), 0.46), 0.004, 0.014, 1, 0)
    old = upright(g, "worn_plaster_wall", 3.1, span=(0.02, 0.62), shift=0.16)
    sound = upright(g, "concrete_wall_007", 2.6, shift=0.3)
    where = g.fit(g.noise(0.55, 6, 0.6), 0.4, 0.56)
    c = g.mix(where, sound["color"], old["color"])
    h = g.blend(where, g.mul(sound["height"], 0.6), old["height"])
    c = g.mix(1.0, c, (1.75, 1.32, 0.86), "MULTIPLY")
    run = g.noise(1.0, 9, 0.62, g.stretch((7, 7, 0.32)))
    thin = g.noise(1.0, 8, 0.6, g.stretch((26, 26, 0.7)))
    c = g.mix(g.fit(run, 0.46, 0.74, 0, 0.8), c, (0.07, 0.048, 0.035))
    c = g.mix(g.fit(thin, 0.58, 0.78, 0, 0.6), c, (0.15, 0.055, 0.022))
    c = g.mix(g.fit(g.cavity(0.5), 0.75, 0.2, 0, 0.8), c, (0.02, 0.014, 0.01))
    c = g.mix(seam, c, (0.02, 0.015, 0.012))
    wet = g.fit(g.noise(1.0, 6, 0.6, g.stretch((3.2, 3.2, 0.25))), 0.42, 0.62)
    n = g.bump(g.sub(h, g.mul(seam, 0.5)), 0.03, 0.8, g.round(0.012))
    return g.surface(Base_Color=c, Roughness=g.blend(wet, 0.72, 0.4), Normal=n, Coat_Weight=g.mul(wet, 0.55), Coat_Roughness=0.16)


def enamel(name, color, dark, rust=0.5, coat=0.9):
    """Baked enamel on steel: glossy, dirty in the corners, rusting where it has chipped."""
    g = Graph(name)
    run = g.noise(1.0, 9, 0.62, g.stretch((9, 9, 0.45)))
    pit = g.noise(5.5, 14, 0.7, warp=0.3)
    worn = g.max(g.fit(pit, 0.655, 0.668), g.mul(g.edge(0.012), g.fit(g.noise(14, 8), 0.45, 0.6)))
    worn = g.mul(worn, rust)
    c = g.mix(g.fit(run, 0.4, 0.75, 0, 0.9), color, dark)
    c = g.mix(g.fit(g.cavity(0.25), 0.8, 0.25, 0, 0.8), c, (0.008, 0.005, 0.004))
    scan = upright(g, "rusty_metal_04", 1.7)
    k = g.node("SeparateColor", {0: scan["color"]}).outputs
    gone = g.mul(g.fit(g.sub(k[0], g.mul(k[2], 1.25)), 0.0, 0.05), g.fit(g.add(g.noise(1.3, 8, 0.65, warp=0.6), g.mul(g.edge(0.02), 0.12)), 0.56, 0.62))
    worn = g.max(worn, g.mul(gone, rust))
    c = g.mix(worn, c, g.mix(1.0, scan["color"], (0.8, 0.7, 0.62), "MULTIPLY"))
    fine = g.noise(90, 6)
    h = g.sub(g.mul(g.noise(3.5, 3), 0.35), g.add(g.mul(worn, 0.3), g.mul(fine, 0.03)))
    beads = g.fit(g.cells(70, v=g.stretch((1, 1, 0.75))), 0.0, 0.34, 1, 0)
    beads = g.mul(beads, g.fit(g.noise(7, 4), 0.5, 0.62))
    r = g.add(g.blend(worn, 0.2, 0.75), g.mul(fine, 0.12))
    n = g.bump(g.add(h, g.mul(beads, 0.4)), 0.004, 0.7, g.round(0.006))
    return g.surface(Base_Color=c, Roughness=r, Normal=n, Coat_Weight=g.mul(g.sub(1, worn), coat), Coat_Roughness=0.05)


def metal(name, color, tarnish, rough=0.22, brushed=None, dirt=0.8):
    g = Graph(name)
    v = g.stretch(brushed) if brushed else g.pos
    lines = g.noise(1.0 if brushed else 45, 6, 0.6, v)
    age = g.noise(3.2, 12, 0.66, g.stretch((1, 1, 0.45)), 0.4)
    old = g.max(g.fit(age, 0.42, 0.7), g.fit(g.cavity(0.12), 0.75, 0.3))
    c = g.mix(g.mul(old, dirt), color, tarnish)
    r = g.add(g.add(rough, g.mul(old, 0.28)), g.mul(lines, 0.1))
    beads = g.mul(g.fit(g.cells(80, v=g.stretch((1, 1, 0.7))), 0.0, 0.32, 1, 0), g.fit(g.noise(6, 4), 0.5, 0.6))
    n = g.bump(g.add(g.add(g.mul(lines, 0.06), g.mul(g.noise(7, 3), 0.25)), g.mul(beads, 0.45)), 0.003, 0.6, g.round(0.004))
    return g.surface(Base_Color=c, Metallic=g.blend(old, 1.0, 0.75), Roughness=r, Normal=n)


def wood_red():
    g = Graph("Red lacquered oak")
    grain = g.noise(1.0, 9, 0.62, g.stretch((42, 42, 2.6)), 0.6)
    scuff = g.mul(g.max(g.edge(0.009), g.fit(g.split()[2], 0.75, 0.2, 0, 0.55)), g.fit(g.noise(18, 10, 0.7), 0.44, 0.6))
    c = g.mix(grain, (0.24, 0.008, 0.006), (0.075, 0.003, 0.003))
    c = g.mix(scuff, c, g.mix(grain, (0.14, 0.06, 0.03), (0.05, 0.02, 0.012)))
    c = g.mix(g.fit(g.cavity(0.1), 0.7, 0.2, 0, 0.75), c, (0.006, 0.002, 0.002))
    n = g.bump(g.add(g.mul(grain, 0.4), g.mul(g.noise(5, 3), 0.4)), 0.002, 0.6, g.round(0.005))
    return g.surface(Base_Color=c, Roughness=g.add(0.2, g.mul(scuff, 0.4)), Normal=n, Coat_Weight=g.mul(g.sub(1, scuff), 0.9), Coat_Roughness=0.07)


def window(name="Wet window", drops=0.6, tint=(0.96, 0.98, 0.97)):
    g = Graph(name)
    v = g.stretch((1, 1, 0.62))
    big, small = g.cells(26, v), g.cells(75, v)
    here = g.fit(g.noise(3, 4), 0.42, 0.56)
    h = g.add(g.mul(g.fit(big, 0.0, 0.33, 1, 0), g.fit(g.cells(26, v, out="Color"), 0.55, 0.6)), g.mul(g.fit(small, 0.0, 0.35, 0.5, 0), here))
    grime = g.fit(g.noise(2.2, 8), 0.45, 0.8, 0.0, 0.1)
    glass = g.node("BsdfPrincipled", {"Base Color": tint, "Roughness": g.add(0.0, grime), "Transmission Weight": 1.0, "IOR": 1.33, "Normal": g.bump(h, 0.0035, drops)}).outputs[0]
    return g.finish(glass)


LEVELS = {}


def neon_glass(name, color, power):
    """Lit gas in clear glass: hottest down the middle, with a real reflection on the tube."""
    g = Graph(name)
    face = g.node("LayerWeight", {"Blend": 0.5}).outputs["Facing"]
    core = g.fit(face, 0.95, 0.0, 0.35, 1.0)
    g.level = g.node("Value")
    g.level.outputs[0].default_value = 1.0
    LEVELS[name] = g.level
    e = g.node("Emission", {0: color, 1: g.mul(g.mul(core, power), g.level.outputs[0])}).outputs[0]
    s = g.node("BsdfGlossy", {0: (1, 1, 1), 1: 0.04}).outputs[0]
    f = g.node("Fresnel", {0: 1.45}).outputs[0]
    m = g.node("AddShader", {0: e, 1: g.node("MixShader", {0: f, 1: g.node("BsdfTransparent").outputs[0], 2: s}).outputs[0]})
    return g.finish(m.outputs[0])


def milk_board():
    """Opal letter board lit by old fluorescent tubes that no longer match."""
    g = Graph("Letter board")
    x, y, z = g.split()
    rows = g.m("ABSOLUTE", g.m("SINE", g.mul(g.sub(z, 4.1), math.pi / 0.36)))
    cell = g.node("TexWhiteNoise", {"W": g.m("FLOOR", g.mul(g.add(x, 20), 0.9))}, noise_dimensions="1D").outputs["Value"]
    dirt = g.noise(2.4, 10, 0.65)
    run = g.fit(g.noise(1.0, 8, 0.6, g.stretch((14, 14, 0.7))), 0.45, 0.75)
    edge = g.fit(g.min(g.sub(z, 4.08), g.sub(5.2, z)), 0.0, 0.16, 0.45, 1)
    lit = g.mul(g.mul(g.add(0.62, g.mul(rows, 0.38)), g.fit(cell, 0, 1, 0.34, 1.12, False)), edge)
    lit = g.mul(lit, g.sub(1.0, g.add(g.mul(g.fit(dirt, 0.45, 0.75), 0.35), g.mul(run, 0.4))))
    c = g.mix(run, (1.0, 0.45, 0.135), (1.0, 0.27, 0.05))
    return g.surface(Base_Color=(0.5, 0.42, 0.3), Roughness=0.22, Coat_Weight=0.6, Emission_Color=c, Emission_Strength=g.mul(lit, 1.75), Normal=g.bump(dirt, 0.003, 0.4))


def alabaster(name, power, tint=None, core=False):
    g = Graph(name)
    vein = g.noise(4.5, 10, 0.65, warp=1.6)
    x, y, z = g.split()
    c = g.mix(g.fit(vein, 0.35, 0.7), tint or (1.0, 0.5, 0.16), (1.0, 0.27, 0.045))
    k = g.mul(g.fit(vein, 0.3, 0.75, 1.1, 0.6), g.fit(g.cavity(0.12), 0.2, 0.9, 0.45, 1))
    if core:  # a round shade is brightest where you look through to the lamp
        k = g.mul(k, g.fit(g.node("LayerWeight", {"Blend": 0.5}).outputs["Facing"], 0.0, 0.85, 1.9, 0.3))
    else:  # panes: every lamp behind them a different age
        k = g.mul(k, g.fit(g.node("TexWhiteNoise", {"W": g.add(g.m("FLOOR", g.mul(g.sub(z, 6.75), 1 / 0.55)), g.mul(g.m("SIGN", x), 40))}, noise_dimensions="1D").outputs["Value"], 0, 1, 0.45, 1.25, False))
    return g.surface(Base_Color=(0.7, 0.55, 0.38), Roughness=0.25, Coat_Weight=0.7, Emission_Color=c, Emission_Strength=g.mul(k, power))


CLOCKS = []


def clock(g):
    if not hasattr(g, "time"):
        n = g.node("Value")
        CLOCKS.append(n)
        g.time = n.outputs[0]
    return g.time


def rings(g, scale, seed, amount):
    """Rain landing in standing water: one spreading ring in each cell."""
    v = g.stretch((1, 1, 0), shift=(seed, seed * 2.3, 0))
    d = g.cells(scale, v)
    k = g.node("SeparateColor", {0: g.cells(scale, v, out="Color")}).outputs
    r = g.mul(g.m("FRACT", g.add(k[0], g.mul(clock(g), g.add(1.1, k[1])))), 0.42)
    band = g.sub(d, r)
    env = g.m("EXPONENT", g.mul(g.mul(band, band), -900))
    return g.mul(g.mul(g.m("SINE", g.mul(band, 95)), env), g.mul(g.sub(0.45, r), amount))


def road(name="Asphalt", level=0.51, slabs=False):
    """Scanned asphalt or paving, soaked: water stands in the dips and only films the stones between."""
    g = Graph(name)
    flat = g.stretch((1, 1, 0))
    top = ground(g, "concrete_pavement", 2.7) if slabs else ground(g, "asphalt_02", 3.0)
    dips = g.noise(0.42, 5, 0.5, flat, 0.6)
    lumps = g.noise(4, 7, 0.6, flat)
    low = g.add(g.add(g.mul(dips, 9.0), g.mul(lumps, 1.5)), g.mul(top["height"], 1.6 if slabs else 4.2))
    if not slabs:  # the camber sheds into one long pool in front of the camera, where the sign lands
        ty = g.split()[1]
        low = g.sub(low, g.mul(g.mul(g.fit(ty, -12.6, -14.4), g.fit(ty, -18.5, -16.8)), 1.85))
    water = level * 9.0 + (1.5 if slabs else 2.8)
    pool = g.fit(g.sub(water, low), -0.1, 0.3)
    damp = g.fit(g.sub(water, low), -2.4, 0.2)
    tint = (0.5, 0.48, 0.46) if slabs else (0.075, 0.08, 0.09)
    dry = g.mix(1.0, top["color"], tint, "MULTIPLY")
    c = g.mix(g.blend(damp, 0.45, 0.8), dry, g.mix(1.0, dry, (0.22, 0.22, 0.25), "MULTIPLY"))
    if not slabs:
        c = g.mix(g.fit(g.noise(0.9, 8, 0.65, flat), 0.5, 0.7, 0, 0.6), c, (0.004, 0.004, 0.005))
    ripple = g.add(g.add(rings(g, 6.5, 1.0, 0.55), rings(g, 11, 7.0, 0.45)), rings(g, 19, 13.0, 0.35))
    drift = g.node("VectorMath", {0: flat, 1: g.node("CombineXYZ", {2: g.mul(clock(g), 0.35)}).outputs[0]}).outputs[0]
    swell = g.mul(g.noise(5.5, 3, 0.5, drift), 0.12)
    still = g.bump(g.add(g.mul(ripple, 0.5), swell), 0.0045, 1.0)
    up = (0.0, 0.0, 1.0)
    unit = lambda v: g.node("VectorMath", {0: v}, operation="NORMALIZE").outputs[0]
    stones = unit(g.node("VectorMath", {0: top["normal"], 1: (2.4, 2.4, 1.0)}, operation="MULTIPLY").outputs[0])
    skin = unit(g.node("VectorMath", {0: top["normal"], 1: (1.25, 1.25, 1.0)}, operation="MULTIPLY").outputs[0])
    n = unit(g.mix(pool, stones, still))
    film = unit(g.mix(pool, skin, still))
    filmy = g.fit(g.noise(1.7, 9, 0.68, flat, 0.5), 0.36, 0.64, 0.03, 0.2)
    b = g.node("BsdfPrincipled", {"Base Color": c, "Roughness": g.blend(damp, g.mul(top["rough"], 0.8), 0.42), "Normal": n, "Specular IOR Level": 0.06, "Coat Weight": g.blend(pool, filmy, 1.0), "Coat Roughness": g.blend(pool, 0.16, 0.012), "Coat IOR": 1.33, "Coat Normal": film})
    return g.finish(b.outputs[0])


def water_drop():
    g = Graph("Falling rain")
    lit = g.node("BsdfGlass", {0: (1, 1, 1), 1: 0.05, 2: 1.33}).outputs[0]
    soft = g.node("BsdfTranslucent", {0: (0.8, 0.88, 1)}).outputs[0]
    both = g.node("MixShader", {0: 0.55, 1: lit, 2: soft}).outputs[0]
    return g.finish(g.node("MixShader", {0: 0.5, 1: g.node("BsdfTransparent").outputs[0], 2: both}).outputs[0])


render_ = wall()
red = enamel("Oxblood enamel", (0.17, 0.006, 0.007), (0.03, 0.003, 0.004), 0.9)
band_red = enamel("Band enamel", (0.26, 0.009, 0.008), (0.05, 0.004, 0.004), 0.8)
steel = metal("Old chrome", (0.62, 0.58, 0.53), (0.13, 0.085, 0.055), 0.16)
bronze = metal("Bronze", (0.44, 0.25, 0.11), (0.06, 0.035, 0.02), 0.24, (60, 60, 2))
brass = metal("Brass", (0.78, 0.5, 0.17), (0.2, 0.1, 0.03), 0.14, dirt=0.6)
soffit = metal("Soffit brass", (0.72, 0.45, 0.17), (0.22, 0.11, 0.04), 0.2, (2, 60, 60), 0.6)
black = metal("Blackened iron", (0.05, 0.045, 0.045), (0.05, 0.022, 0.01), 0.4)
oak = wood_red()
glass = window()
neon_red = neon_glass("Red neon", (1.0, 0.012, 0.006), 9)
neon_trim = neon_glass("Trim neon", (1.0, 0.012, 0.006), 6)
opal = alabaster("Lit alabaster", 1.15)
shade = alabaster("Sconce alabaster", 1.5, core=True)
plastic = Graph("Sign letters")
plastic = plastic.surface(Base_Color=(0.006, 0.005, 0.005), Roughness=plastic.add(0.25, plastic.mul(plastic.noise(9, 8), 0.3)), Normal=plastic.round(0.004))
drop = water_drop()

# ================================================================ the building
G = 0.16  # height of the pavement
def drum(cx, half, front, top, r, base=G, bands=3, back=3.0, mat=render_):
    p = [(x + cx, y) for x, y in rounded(half, back, front, r, 26)]
    sweep(p, [(0, base), (0, top - 0.5), (0.03, top - 0.47), (0.03, top - 0.03), (0, top)], mat, "Drum", 30, cap=True)
    for k in range(bands):
        z = top - 0.44 + k * 0.14
        sweep(p, rib(0.03, z, z + 0.075), black if k % 2 else steel, "Drum band")
    sweep(p, [(0.02, top), (0.09, top + 0.02), (0.09, top + 0.09), (-0.05, top + 0.12)], black, "Coping")


for sx in (-1, 1):
    drum(sx * 2.0, 1.25, -0.5, 10.6, 0.7, 3.8)
    drum(sx * 3.9, 1.3, -0.25, 9.7, 0.95, 3.8)
    drum(sx * 5.75, 1.25, 0.15, 8.9, 1.0, G)
    drum(sx * 7.3, 1.0, 0.6, 7.9, 0.8)
box(0, 3.4, 3.95, 15.5, 4.0, 3.8, render_, 0.05, "Hall")
# The pylon: three steps of fluted render around two shafts of lit glass.
for w, y, top in ((2.3, 0.0, 11.3), (1.75, -0.35, 12.2), (1.25, -0.62, 13.1)):
    box(0, y, 5.0, w, 1.4, top - 5.0, render_, 0.05, "Pylon", 3)
for x in (-0.62, -0.5, -0.06, 0.06, 0.5, 0.62):
    box(x, -1.36, 6.6, 0.07, 0.16, 6.85 - abs(x) * 0.5, bronze, 0.02, "Fin")
for x in (-0.28, 0.28):
    for k in range(11):
        box(x, -1.33, 6.75 + k * 0.55, 0.35, 0.05, 0.51, opal, 0.012, "Tower glass")
        box(x, -1.36, 6.72 + k * 0.55 + 0.52, 0.38, 0.09, 0.035, bronze, 0.008, "Glazing bar")
box(0, -1.3, 13.0, 1.4, 0.4, 0.1, bronze, 0.02)
# Sunburst fans at the pylon's foot, each blade its own piece.
for sx in (-1, 1):
    for k in range(11):
        a = math.radians(4 + k * 8.2)
        long = 2.05 - 0.028 * k
        o = box(0, 0, 0.25, 0.23, 0.09 + 0.05 * (k % 2), long - 0.25, band_red if k % 2 else bronze, 0.02, "Fan")
        o.location, o.rotation_euler = (sx * 0.72, -1.2 - 0.004 * k, 7.75), (0, sx * a, 0)
    tube([(sx * (0.72 + 2.1 * math.sin(a)), -1.2, 7.75 + 2.1 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 40)], 0.035, bronze)

# ================================================================ the canopy
plan = rounded(5.0, 0.4, -3.7, 1.25, 30)
Z0, Z1 = 3.72, 5.62
low = [(-0.3, Z0 - 0.02), (0.0, Z0)] + ribs(0.0, Z0, Z0 + 0.3, 3) + [(-0.04, Z0 + 0.32), (-0.04, 5.2)] + ribs(0.0, 5.22, Z1 - 0.06, 4) + [(0.02, Z1 - 0.05), (0.02, Z1), (-0.3, Z1 + 0.02)]
sweep(plan, low, band_red, "Canopy")
mesh([(x, y, Z1 + 0.01) for x, y in plan], [list(range(len(plan)))], black, "Canopy roof")
for k in range(5):  # chrome bands round the corners, either side of the letter board
    z = 4.12 + k * 0.215
    for half in (plan[:32], plan[-32:]):
        sweep(half, rib(-0.035, z, z + 0.17), steel if k % 2 else bronze, "Corner reeds")
grow = lambda d: [(p[0] + n.x * d, p[1] + n.y * d) for p, n in zip(plan, offsets(plan))]
for z in (Z0 + 0.055, Z0 + 0.255, 5.27, 5.42, 5.555):
    ring_ = grow(0.075)
    pts = [(x, y, z) for x, y in ring_]
    tube(pts, 0.0135, neon_trim, "Canopy neon")
    for i in range(3, len(pts) - 2, 6):
        box(pts[i][0], pts[i][1] + 0.03, z - 0.02, 0.012, 0.05, 0.04, steel, 0, "Clip")
    for t in np.arange(-3.6, 3.7, 0.6):
        box(t, -3.745, z - 0.02, 0.012, 0.06, 0.04, steel, 0, "Clip")

# Letter board: opal panels in a steel frame, rails, and letters somebody put up by hand.
milk = milk_board()
for i in range(8):
    for j in range(3):
        box(-3.3 + i * 0.943, -3.72, 4.09 + j * 0.372, 0.93, 0.03, 0.364, milk, 0.004, "Opal")
for z in (4.06, 4.455, 4.827, 5.195):
    box(0, -3.752, z - 0.008, 7.62, 0.03, 0.016 if 4.1 < z < 5.1 else 0.045, steel, 0.003, "Rail")
for i in range(9):
    box(-3.772 + i * 0.943, -3.75, 4.07, 0.018, 0.02, 1.13, steel, 0.003, "Bar")
at_x = -1.98
wide = {"F": 0.4, "I": 0.2, "N": 0.52, "A": 0.52, "L": 0.38, "S": 0.42, "H": 0.52, "O": 0.56, "W": 0.7, " ": 0.42}
for ch in "FINAL SHOW":
    if ch != " ":
        letters(ch, 0.92, plastic, FUTURA, 0.012, 0.007, 0.002, loc=(at_x + wide[ch] / 2, -3.785, 4.33 + rng.uniform(-0.008, 0.008)), rot=(math.pi / 2, rng.uniform(-0.018, 0.018), 0))
    at_x += wide[ch] + 0.045

# The name. A stepped enamel header, channel letters, and two runs of tubing in each.
def header(inset=0.0, steps=14):
    a, b, z, r1, r2 = 4.35 - inset, 3.75 - inset, Z1 + (inset if inset else 0), 0.42 - inset * 0.4, 0.62 - inset
    s1, top = 6.12 - inset, 7.4 - inset
    right = [(a, z)] + [(a - r1 + r1 * math.cos(t), s1 - r1 + r1 * math.sin(t)) for t in np.linspace(0, math.pi / 2, steps)]
    right += [(b, s1)] + [(b - r2 + r2 * math.cos(t), top - r2 + r2 * math.sin(t)) for t in np.linspace(0, math.pi / 2, steps)]
    return right + [(-x, zz) for x, zz in right[::-1]]


outline = header()
n = len(outline)
v = [(x, -3.3, z) for x, z in outline] + [(x, -2.85, z) for x, z in outline]
mesh(v, [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], red, "Header")
tube([(x, -3.31, z) for x, z in outline], 0.03, steel, "Header trim", closed=True)
for inset in (0.1, 0.17):
    tube([(x, -3.36, z) for x, z in header(inset)][:], 0.013, neon_trim, "Header neon")
for x in np.arange(-3.4, 3.5, 0.62):  # sheet-metal joints and rivets
    box(x, -3.302, Z1 + 0.05, 0.02, 0.012, 1.6, red, 0.004, "Joint")
word = "THE MARLOW"
at = dict(loc=(0, -3.36, 6.1), spacing=1.13)
letters(word, 1.17, red, FUTURA, 0.052, 0.05, 0.0, "BACK", name="Letter trays", **{**at, "loc": (0, -3.345, 6.1)})
letters(word, 1.17, neon_red, FUTURA, 0.012, 0, 0.0145, "NONE", name="Name neon", **{**at, "loc": (0, -3.42, 6.1)})
rims = letters(word, 1.17, band_red, FUTURA, 0.056, 0, 0.006, "NONE", name="Letter rims", **{**at, "loc": (0, -3.4, 6.1)})

# Soffit: ribbed brass and four hundred sockets. A few bulbs have gone.
under = [(x * 0.94, -3.5 + (y + 3.7) * 0.9, Z0) for x, y in plan]
mesh(under, [list(range(len(under)))], soffit, "Soffit")
for k in range(27):
    box(-4.55 + k * 0.35, -1.6, Z0 - 0.035, 0.05, 3.5, 0.035, soffit, 0.012, "Soffit rib")
bulb_glass = Graph("Bulb glass")
bulb_glass = bulb_glass.finish(bulb_glass.node("AddShader", {0: bulb_glass.node("Emission", {0: WARM, 1: 5.5}).outputs[0], 1: bulb_glass.node("BsdfGlass", {0: (1, 0.93, 0.8), 1: 0.08, 2: 1.2}).outputs[0]}).outputs[0])
bulb = [(0.0001, -0.118), (0.016, -0.115), (0.029, -0.103), (0.036, -0.085), (0.035, -0.066), (0.026, -0.045), (0.016, -0.028), (0.015, -0.01)]
proto = lathe(bulb, bulb_glass, "Bulb", 16, 180).data
wire = lathe([(0.0001, -0.095), (0.0085, -0.09), (0.0085, -0.06), (0.0001, -0.055)], lamp("Filament", kelvin(2500), 60), "Filament", 8).data
socket = lathe([(0.03, 0), (0.03, -0.018), (0.019, -0.024), (0.018, -0.032)], brass, "Socket", 14).data
dead = lathe(bulb, window("Dead bulb", 0.1, (0.6, 0.5, 0.4)), "Dead bulb", 16, 180).data
for o in list(bpy.data.objects)[-4:]:
    bpy.data.objects.remove(o)
for i in range(26):
    for j in range(11):
        x, y = -4.375 + i * 0.35, -3.35 + j * 0.31
        if abs(x) > 4.2 and y < -2.9:
            continue
        tilt = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 0)
        put(socket, "Socket", (x, y, Z0))
        if rng.random() < 0.035:
            put(dead, "Bulb", (x, y, Z0 - 0.02), tilt)
        else:
            put(proto, "Bulb", (x, y, Z0 - 0.02), tilt)
            put(wire, "Filament", (x, y, Z0 - 0.02), tilt)

# ================================================================ entrance
for sx in (-1, 1):
    # Pilaster: fluted bronze below, render above, a lit alabaster sconce between chrome caps.
    p = [(x + sx * 4.05, y) for x, y in rounded(0.78, 0.9, -0.75, 0.55, 22)]
    sweep(p, [(0, G), (0, Z0)], render_, "Pilaster")
    sweep(p, [(0.1, G), (0.1, G + 0.1), (0.06, G + 0.14), (0.06, 1.05), (0.09, 1.08), (0.09, 1.16), (0, 1.2)], bronze, "Plinth")
    for i in range(6, len(p) - 6, 1):
        a = offsets(p)[i]
        tube([(p[i][0] + a.x * 0.065, p[i][1] + a.y * 0.065, z) for z in (G + 0.16, 1.03)], 0.017, bronze, "Flute", res=3)
    cx, cy = sx * 4.05, -0.82
    lathe([(0.0001, 1.5), (0.05, 1.5), (0.09, 1.56), (0.12, 1.6), (0.12, 1.68), (0.105, 1.7)], steel, "Sconce foot", loc=(cx, cy, 0))
    lathe([(0.095, 1.7), (0.1, 1.72), (0.1, 2.88), (0.095, 2.9)], shade, "Sconce glass", loc=(cx, cy, 0))
    lathe([(0.105, 2.9), (0.125, 2.92), (0.125, 3.0), (0.09, 3.04), (0.05, 3.12), (0.0001, 3.13)], steel, "Sconce cap", loc=(cx, cy, 0))
    for a in range(0, 360, 60):
        tube([(cx + 0.108 * math.cos(math.radians(a)), cy + 0.108 * math.sin(math.radians(a)), z) for z in (1.68, 2.92)], 0.007, steel, "Sconce bar", res=3)
D = 0.75  # door plane
box(0, D + 0.1, G + 2.95, 6.7, 0.3, 0.75, render_, 0.01, "Lintel")
box(0, D - 0.02, G + 2.32, 6.6, 0.16, 0.07, bronze, 0.012, "Transom rail")
box(0, D - 0.02, G + 2.88, 6.6, 0.16, 0.09, bronze, 0.012, "Head")
for i in range(4):
    x = -3.18 + i * 2.12
    box(x, D - 0.05, G, 0.17, 0.24, 2.95, bronze, 0.015, "Mullion")
    for d in (-0.05, 0, 0.05):
        box(x + d, D - 0.18, G + 0.1, 0.022, 0.03, 2.75, bronze, 0.006, "Reed")
for i in range(3):
    mid = -2.12 + i * 2.12
    box(mid, D, G + 2.4, 1.9, 0.012, 0.47, glass, 0, "Transom glass")
    for sx in (-1, 1):
        x, w = mid + sx * 0.485, 0.955
        box(x - w / 2 + 0.065, D, G + 0.02, 0.13, 0.06, 2.28, oak, 0.007, "Stile")
        box(x + w / 2 - 0.065, D, G + 0.02, 0.13, 0.06, 2.28, oak, 0.007, "Stile")
        box(x, D, G + 0.02, w - 0.26, 0.06, 0.4, oak, 0.007, "Bottom rail")
        box(x, D, G + 2.15, w - 0.26, 0.06, 0.15, oak, 0.007, "Top rail")
        box(x, D, G + 0.42, w - 0.25, 0.01, 1.74, glass, 0, "Door glass")
        for zz, hh in ((0.42, 0.02), (2.13, 0.02)):
            box(x, D - 0.022, G + zz, w - 0.26, 0.03, hh, brass, 0.004, "Bead")
        box(x, D - 0.036, G + 0.04, w - 0.08, 0.006, 0.24, brass, 0.002, "Kick plate")
        tube([(x - w / 2 + 0.1, D - 0.075, G + 1.05), (x + w / 2 - 0.1, D - 0.075, G + 1.05)], 0.012, brass, "Push bar")
        hx = mid + sx * 0.075
        tube([(hx, D - 0.03, G + 0.86), (hx, D - 0.1, G + 0.88), (hx, D - 0.115, G + 0.93), (hx, D - 0.115, G + 1.27), (hx, D - 0.1, G + 1.32), (hx, D - 0.03, G + 1.34)], 0.014, brass, "Handle")
        for zz in (0.86, 1.34):
            lathe([(0.0001, -0.008), (0.028, -0.006), (0.028, 0.004)], brass, "Rose", 20, loc=(hx, D - 0.032, G + zz), rot=(math.pi / 2, 0, 0))

# The lobby, for real: carpet, panelling, a ticket desk, two chandeliers and a curtain.
carpet = Graph("Carpet")
cx_, cy_, _ = carpet.split()
fan = carpet.fit(carpet.m("PINGPONG", carpet.mul(carpet.node("TexVoronoi", {"Vector": carpet.stretch((1.5, 1.5, 0)), "Scale": 1.0, "Randomness": 0.0}).outputs[0], 6), 0.5), 0.2, 0.3)
carpet = carpet.surface(Base_Color=carpet.mix(fan, (0.16, 0.008, 0.01), (0.2, 0.09, 0.02)), Roughness=0.95, Sheen_Weight=0.4, Normal=carpet.bump(carpet.noise(300, 3), 0.004))
panel = Graph("Walnut")
pg = panel.noise(1, 9, 0.6, panel.stretch((30, 30, 1.6)), 0.8)
panel = panel.surface(Base_Color=panel.mix(pg, (0.15, 0.06, 0.025), (0.045, 0.016, 0.008)), Roughness=0.3, Coat_Weight=0.5)
velvet = Graph("Velvet")
velvet = velvet.surface(Base_Color=(0.2, 0.006, 0.01), Roughness=0.9, Sheen_Weight=1.0, Sheen_Tint=(1, 0.3, 0.3))
box(0, 5.2, G - 0.03, 9, 9, 0.03, carpet, 0)
box(0, 9.6, G, 9, 0.1, 4, panel, 0)
for sx in (-1, 1):
    box(sx * 4.4, 5.2, G, 0.1, 9, 4, panel, 0)
box(0, 5.2, G + 3.6, 9, 9, 0.1, soffit, 0)
for i in range(9):
    box(-4 + i, 9.5, G, 0.12, 0.12, 3.6, bronze, 0.02)
box(-0.6, 7.6, G, 2.6, 0.7, 1.05, panel, 0.03)
box(-0.6, 7.55, G + 1.05, 2.8, 0.85, 0.05, brass, 0.015)
fold = [(3.05 + 0.055 * math.sin(k * 0.9) - k * 0.022, 1.75 + 0.05 * math.cos(k * 0.9)) for k in range(70)]
sweep(fold, [(0, G + 0.05), (0, G + 2.85)], velvet, "Curtain", 180)
crystal = alabaster("Chandelier glass", 3.4, (1.0, 0.6, 0.26), True)
for x, y in ((-2.0, 4.2), (0.5, 5.2), (2.2, 3.7), (-0.4, 8.6), (-3.2, 7.6)):
    for r, z, hh in ((0.34, 2.72, 0.13), (0.25, 2.6, 0.11), (0.14, 2.49, 0.1)):
        lathe([(r * 0.92, G + z), (r, G + z + 0.02), (r, G + z + hh), (r * 0.92, G + z + hh)], crystal, "Tier", 28, loc=(x, y, 0))
        lathe([(r + 0.012, G + z + hh - 0.012), (r + 0.012, G + z + hh + 0.012)], brass, "Hoop", 28, loc=(x, y, 0))
    tube([(x, y, G + 2.8), (x, y, G + 3.6)], 0.01, brass)
for x in (-3.0, -1.0, 1.0, 3.0):
    lathe([(0.07, G + 1.7), (0.09, G + 1.72), (0.09, G + 2.2), (0.07, G + 2.22)], crystal, "Wall light", 20, loc=(x, 9.35, 0))
# Framed posters either side, dimly lit.
for sx in (-1, 1):
    box(sx * 5.75, 0.02, 1.15, 1.2, 0.09, 1.75, bronze, 0.02, "Poster case")
    pg_ = Graph("Poster")
    px_, _, pz_ = pg_.split()
    im = pg_.node("TexImage", {"Vector": pg_.node("CombineXYZ", {0: pg_.mul(pg_.sub(px_, sx * 5.75 - 0.52), 1 / 1.04), 1: pg_.mul(pg_.sub(pz_, 1.23), 1 / 1.59)}).outputs[0]})
    im.image = bpy.data.images.load(str(Path(__file__).resolve().parent / "art" / ("poster_left.png" if sx < 0 else "poster_right.png")))
    box(sx * 5.75, -0.035, 1.23, 1.04, 0.012, 1.59, pg_.surface(Base_Color=im.outputs[0], Roughness=0.4, Coat_Weight=1.0, Coat_Roughness=0.02), 0, "Poster")
# Conduit, downpipes, junction boxes, bolts: what gets screwed to a building in sixty years.
for x, y in ((-6.62, -0.05), (6.7, 0.35), (-2.95, -0.62)):
    lo = G if abs(x) > 4 else 7.6
    tube([(x, y, z) for z in (lo, 8.6)], 0.05, black, "Downpipe")
    for z in np.arange(lo + 0.6, 8.5, 1.4):
        lathe([(0.062, 0), (0.062, 0.05)], black, "Collar", 16, loc=(x, y, z))
for sx in (-1, 1):
    tube([(sx * 4.7, -2.9, Z1), (sx * 4.7, -2.6, 6.1), (sx * 4.9, -0.2, 8.2)], 0.018, black, "Stay")
    tube([(sx * 1.6, -2.85, 7.1), (sx * 1.7, -0.7, 9.3)], 0.018, black, "Stay")
    box(sx * 3.1, -2.75, 7.42, 0.3, 0.25, 0.22, black, 0.015, "Transformer")
    tube([(sx * 3.1, -2.75, 7.6), (sx * 2.9, -2.2, 7.45), (sx * 2.6, -1.4, 7.5), (sx * 2.5, -0.6, 7.9)], 0.012, black, "Cable")

# ================================================================ street
tar, pave = road(), road("Pavement", 0.485, True)
mesh([(-60, -60, 0), (60, -60, 0), (60, -4.9, 0), (-60, -4.9, 0)], [(0, 1, 2, 3)], tar, "Road")
box(-25.7, 10.1, -0.2, 70, 30, G + 0.2, pave, 0.0, "Pavement")
box(44, 10.1, -0.2, 60, 30, G + 0.2, pave, 0.0, "Pavement")
mesh([(9.3, -4.9, 0), (14, -4.9, 0), (14, 25.1, 0), (9.3, 25.1, 0)], [(0, 1, 2, 3)], tar, "Side street")
for k in range(-14, 15):
    if 8.9 < k * 1.2 + 0.2 < 14.2:
        continue
    box(k * 1.2 + 0.2, -4.98, -0.2, 1.185, 0.17, G + 0.2 + rng.uniform(-0.004, 0.004), pave, 0.025, "Kerb", 4)
iron = black
grate = (1.8, -5.32)
box(*grate, -0.015, 0.62, 0.42, 0.02, iron, 0.004, "Drain frame")
for k in range(9):
    box(grate[0] - 0.24 + k * 0.06, grate[1], 0.0, 0.028, 0.36, 0.012, iron, 0.004, "Drain bar")
place("water_manhole_cover", (-1.9, -9.4, -0.062), 0.5, 1.1)
# Across the side street: a scanned terrace, three floors, a few people still up.
brick = Graph("Terrace brick")
bk = upright(brick, "factory_brick", 1.9)
bc = brick.mix(brick.fit(brick.noise(1.0, 8, 0.62, brick.stretch((4, 4, 0.3))), 0.42, 0.7, 0, 0.8), brick.mix(1.0, bk["color"], (0.62, 0.5, 0.45), "MULTIPLY"), (0.018, 0.013, 0.011))
brick = brick.surface(Base_Color=bc, Roughness=0.5, Coat_Weight=0.35, Coat_Roughness=0.2, Normal=brick.bump(bk["height"], 0.02, 1.0))
pane = Graph("Terrace glass")
pane = pane.finish(pane.node("MixShader", {0: pane.node("Fresnel", {0: 1.6}).outputs[0], 1: pane.node("BsdfTransparent", {0: (0.8, 0.8, 0.78)}).outputs[0], 2: pane.node("BsdfGlossy", {1: 0.03}).outputs[0]}).outputs[0])
K = "modular_urban_apartments_facade"
parts = kit(K)
for o in parts.values():
    for i, m in enumerate(o.data.materials):
        if "plaster" in m.name:
            o.data.materials[i] = brick
        elif "glass" in m.name:
            o.data.materials[i] = pane
def room(i, k, p):
    """Drawn curtains with a lamp somewhere behind them."""
    g = Graph("Room " + str(i))
    x, y, z = g.split()
    folds = g.fit(g.m("SINE", g.add(g.mul(y, 46), g.mul(g.noise(2.0, 3), 14))), -1, 1, 0.5, 1.0)
    pool_ = g.fit(g.noise(0.75, 2, 0.4, g.stretch((1, 1, 0.8), shift=(0, i * 3.1, 0))), 0.36, 0.62, 0.12, 1.0)
    return g.finish(g.node("Emission", {0: kelvin(k), 1: g.mul(g.mul(folds, pool_), p)}).outputs[0])


home = [room(i, k, p) for i, (k, p) in enumerate(((2100, 1.3), (2500, 0.9), (3600, 0.45)))]
unlit = Graph("Dark room")
unlit = unlit.surface(Base_Color=(0.004, 0.004, 0.005), Roughness=0.9)


def terrace(start, turn, bays, seed):
    pick = random.Random(seed)
    root = put(None, "Terrace", start, (0, 0, turn))
    def part(name, x, z):
        o = put(parts[name].data, name, (x, 0, z), parent=root)
        o.rotation_mode, o.rotation_quaternion = "QUATERNION", parts[name].matrix_basis.to_quaternion()
    for b in range(bays):
        x = 3.0 * (b + 1)
        part("wall_door_window_small_01" if b % 2 else "wall_door_centered_small_01", x, 0)
        part("door_window_small_01" if b % 2 else "door_centered_small_01", x, 0)
        kind = "double" if b % 2 else "large"
        for f in range(1, 4):
            part(f"wall_window_centered_{kind}_0{f}", x, 3.0 * f)
            part(f"window_centered_{kind}_0{f}", x, 3.0 * f)
        for f in range(4):
            on = (b, f) in ((0, 2), (1, 1), (2, 3), (3, 1), (2, 0))
            box(x - 1.5, 0.75, 3.0 * f + 0.05, 2.9, 0.02, 2.8, pick.choice(home) if on else unlit, 0, "Room", parent=root)
        part("crown_standard_standard_01", x, 12.0)
        for f in (3.0, 6.0, 9.0):
            part("cornice_standard_standard_01", x, f)
    box(1.5 * bays, 5.0, 0, 3.0 * bays, 7.8, 12.0, brick, 0, "Terrace body", parent=root)
    box(1.5 * bays, 0.9, 0, 3.0 * bays, 0.05, 12.0, unlit, 0, "Terrace back", parent=root)


terrace((15.6, 12.0, G), -math.pi / 2, 5, 3)      # faces the theatre across the side street
relight("street_lamp_01", "bulb", kelvin(2350), 260)
relight("street_lamp_01", "glass", (1, 1, 1), 0)
for o in kit("street_lamp_01").values():
    for i, m in enumerate(o.data.materials):
        if m.name.startswith("street_lamp_01 lit") and i == 1:
            o.data.materials[i] = window("Lantern glass", 0.5)
LAMPS = ((6.1, -4.45, 0.3), (14.7, 7.6, 1.2), (14.7, 20, 1.0), (8.8, 14.5, 0.2))
for x, y, t in LAMPS:
    place("street_lamp_01", (x, y, G), t, 1.12)
place("covered_car", (11.7, 4.6, 0.0), 0.03)
place("fire_hydrant", (4.75, -4.45, G), 2.6, 1.05, only=("fire_hydrant",), skip=("_aged",), origin=(-0.3, 0, 0))
place("metal_trash_can", (8.75, 1.2, G), 0.7, 1.0, only=("metal_trash_can_rust",), origin=(-0.5, 0, 0))
place("trashbag", (8.72, 0.45, G), 1.9, 1.25)
place("trashbag", (8.8, 2.0, G), 0.4, 1.05)
place("utility_box_01", (8.55, 3.0, G), math.pi / 2, 1.1)
place("standing_chalkboard_01", (3.75, -1.6, G), 0.35, 0.85)

# Railing, sea, headland, a few windows far off.
for k in range(12):
    x, y = 7.0 + k * 1.6, 24.5
    lathe([(0.0001, 1.32), (0.05, 1.3), (0.075, 1.24), (0.05, 1.17), (0.045, 0.3), (0.075, 0.24), (0.075, G)], black, "Post", 20, loc=(x, y, 0))
for z in (0.55, 0.85, 1.14):
    tube([(7.0, 24.5, z), (26, 24.5, z)], 0.02, black, "Rail")
sea = Graph("Sea")
sw = sea.add(sea.noise(0.35, 8, 0.6, sea.stretch((0.5, 1, 1))), sea.mul(sea.noise(2.2, 6), 0.3))
sea = sea.surface(Base_Color=sea.mix(sea.fit(sw, 0.72, 0.8), (0.002, 0.006, 0.008), (0.25, 0.3, 0.32)), Roughness=0.12, IOR=1.33, Normal=sea.bump(sw, 0.5, 1))
mesh([(8, 26, -0.6), (400, 26, -0.6), (400, 600, -0.6), (-200, 600, -0.6)], [(0, 1, 2, 3)], sea, "Sea")
rock = Graph("Headland")
rock = rock.surface(Base_Color=(0.012, 0.014, 0.014), Roughness=0.9)
hill, far = [], 60
for i in range(far):
    u = i / (far - 1)
    top = 15 * math.sin(math.pi * min(1, u * 1.15)) ** 0.7 * (1 + 0.22 * math.sin(9 * u) + 0.1 * math.sin(31 * u)) if u < 0.87 else 0.2
    hill += [(40 + u * 190, 190 - 30 * u, -1), (40 + u * 190, 190 - 30 * u, max(0.1, top))]
mesh(hill, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(far - 1)], rock, "Headland")
far_lamp = lamp("Far windows", kelvin(2600), 60)
soup([ball((60 + rng.random() * 120, 184 - rng.random() * 14, 0.6 + rng.random() ** 2 * 5), 0.16, 4, 6) for _ in range(42)], far_lamp, "Town")
# Wet litter: leaves and torn ticket stubs.
leaf = Graph("Leaf")
leaf = leaf.surface(Base_Color=leaf.mix(leaf.node("ObjectInfo").outputs["Random"], (0.16, 0.05, 0.012), (0.045, 0.03, 0.01)), Roughness=0.25, Coat_Weight=0.8)
lv = mesh([(0, -1, 0), (0.45, -0.3, 0.1), (0.36, 0.5, 0.05), (0, 1.1, 0.16), (-0.36, 0.5, 0.08), (-0.45, -0.3, 0.05), (0, 0, -0.02)], [(0, 1, 6), (1, 2, 6), (2, 3, 6), (3, 4, 6), (4, 5, 6), (5, 0, 6)], leaf, "Leaf")
paper = Graph("Ticket")
paper = paper.surface(Base_Color=(0.5, 0.33, 0.17), Roughness=0.4, Coat_Weight=0.7)
for _ in range(150):
    y = rng.choice((rng.gauss(-5.15, 0.09), rng.uniform(-12, -5.2), rng.uniform(-4.8, 0.3)))
    put(lv.data, "Leaf", (rng.uniform(-7, 7), y, 0.008 if y < -5.07 else G + 0.008), (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.uniform(0, 6.3)), rng.uniform(0.022, 0.05))
for _ in range(14):
    y = rng.uniform(-11, 0)
    box(rng.uniform(-4, 4), y, 0.004 if y < -5.1 else G + 0.004, 0.05, 0.028, 0.0008, paper, 0, "Stub", rot=(0, 0, rng.uniform(0, 6)))

# ================================================================ weather
EYE = (-6.4, -18.6, 1.3)
def in_view(x, y):
    d = y - EYE[1]
    return abs((x - EYE[0]) - d * 0.43) < 0.5 + d * 0.52


drops_ = []
while len(drops_) < 19000:
    y = EYE[1] + 0.9 + 20 * rng.random() ** 0.75
    x = rng.uniform(-12, 18)
    if in_view(x, y):
        drops_.append((x, y, rng.uniform(0, 17), rng.uniform(0.16, 0.34), rng.uniform(0.0007, 0.0013), rng.uniform(8, 9.5)))
edge = grow(0.05)
runs_ = [((rng.uniform(-3.7, 3.7), -3.76) if rng.random() < 0.7 else edge[rng.randrange(len(edge) - 1)], rng.random(), rng.uniform(0.7, 1.2)) for _ in range(330)]
RAIN = []


def weather(t):
    """Every drop where it would be at this moment."""
    for o in RAIN:
        d = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(d)
    RAIN.clear()
    near = []
    for x, y, z0, long, thick, speed in drops_:
        z = (z0 - speed * t) % 17
        if (y > -3.8 and abs(x) < 5.1 and z < 5.7) or (y > -1.4 and abs(x) < 8) or (14 < x and y > -5):
            continue
        near.append(streak((x + 0.09 * z - 0.7, y, z), long, thick, (0.09, 0.02)))
    RAIN.append(soup(near, drop, "Rain"))
    bits = []
    for i in range(2600):  # each landing throws a small crown, then another lands somewhere else
        own = random.Random(i)
        life, start = own.uniform(0.16, 0.26), own.random()
        turn, u = divmod(start + t / life, 1)
        own = random.Random(i * 7919 + int(turn))
        y = EYE[1] + 1.2 + 14 * own.random() ** 0.8
        x = own.uniform(-10, 11)
        if not in_view(x, y) or (y > -3.75 and abs(x) < 5):
            continue
        base = 0.0 if y < -5.07 or 9.3 < x < 14 else G
        for k in range(own.randint(5, 11)):
            a, d = own.uniform(0, 6.283), 0.012 + 0.05 * u * own.uniform(0.6, 1.2)
            bits.append(ball((x + d * math.cos(a), y + d * math.sin(a), base + 0.004 + 0.05 * math.sin(math.pi * u) * own.uniform(0.4, 1.1)), own.uniform(0.0008, 0.0024), 4, 6))
    for (x, y), start, rate in runs_:  # water running off the canopy
        fall = 3.3 * ((start + t * rate) % 1) ** 2.2
        bits.append(ball((x, y, Z0 - 0.03 - fall), 0.0045 if fall < 0.05 else 0.0032, 6, 8, 1.7 if fall < 0.05 else 3.5 + fall * 3))
    RAIN.append(soup(bits, drop, "Splashes"))
    for n in CLOCKS:
        n.outputs[0].default_value = t


weather(0.0)

haze = Graph("Haze")
vol = haze.node("VolumePrincipled", {"Color": (0.8, 0.87, 1), "Density": haze.fit(haze.noise(0.16, 4), 0.3, 0.75, 0.001, 0.005), "Anisotropy": 0.45}).outputs[0]
haze.t.links.new(vol, haze.out.inputs["Volume"])
box(0, 5, -0.5, 60, 46, 24, haze.mat, 0, "Haze")

sky = C.scene.world.node_tree
bg = sky.nodes["Background"]
co, turn_ = sky.nodes.new("ShaderNodeTexCoord"), sky.nodes.new("ShaderNodeMapping")
turn_.inputs["Rotation"].default_value = (0, 0, 1.1)
cloud, grey, power_ = sky.nodes.new("ShaderNodeTexEnvironment"), sky.nodes.new("ShaderNodeRGBToBW"), sky.nodes.new("ShaderNodeMath")
cloud.image = bpy.data.images.load(str(SCANS / "kloofendal_overcast_puresky/sky.hdr"))
power_.operation = "POWER"
power_.inputs[1].default_value = 3.0
night = sky.nodes.new("ShaderNodeVectorMath")
night.operation = "SCALE"
night.inputs[0].default_value = (0.36, 0.56, 0.74)
for a_, b_ in ((co.outputs["Generated"], turn_.inputs[0]), (turn_.outputs[0], cloud.inputs[0]), (cloud.outputs[0], grey.inputs[0]), (grey.outputs[0], power_.inputs[0]), (power_.outputs[0], night.inputs["Scale"]), (night.outputs[0], bg.inputs[0])):
    sky.links.new(a_, b_)
bg.inputs[1].default_value = float(__import__("os").environ.get("SKY", 0.05))


def light(loc, aim, power, color, size, wide=None):
    d = bpy.data.lights.new("Light", "AREA")
    d.energy, d.color, d.shape, d.size, d.size_y = power, color, "RECTANGLE", wide or size, size
    o = put(d, "Light", loc)
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler() if not wide else (0, 0, 0)
    o.visible_camera = o.visible_glossy = o.visible_volume_scatter = False


light((-16, -14, 14), (0, 0, 7), 620, (0.42, 0.66, 1.0), 9)   # moon through cloud
light((13, 9, 13), (3, 0, 8), 700, (0.3, 0.55, 1.0), 6)       # rim from the sea
for j in range(5):  # the bulbs' light, gathered into strips so it resolves cleanly
    light((0, -3.3 + j * 0.75, Z0 - 0.16), (0, -3.3 + j * 0.75, 0), 60, kelvin(2800), 0.4, 8.6)
for x, y in ((-2.0, 4.2), (1.2, 4.6), (0, 7.8)):
    light((x, y, G + 2.4), (x, y, 0), 110, kelvin(2300), 0.8)
for sx in (-1, 1):
    light((sx * 5.75, -0.55, 3.25), (sx * 5.75, 0, 1.9), 9, kelvin(2900), 0.3)
for sx in (-1, 1):  # floods tucked behind the sign, warm on the render and red from the tubing
    light((sx * 2.3, -2.5, 7.5), (sx * 1.6, -0.3, 10.5), 85, kelvin(2200), 0.5)
    light((sx * 4.9, -2.2, 5.8), (sx * 5.2, 0, 8.6), 55, (1, 0.12, 0.05), 0.6)
light((0, -2.2, 7.5), (0, -1, 12), 60, kelvin(2300), 0.4)
for x, y, t in LAMPS:  # what the lanterns throw
    d = bpy.data.lights.new("Lantern", "POINT")
    d.energy, d.color, d.shadow_soft_size = 420, kelvin(2350), 0.06
    put(d, "Lantern", (x, y, G + 3.45)).visible_camera = False
light((-11, -17, 4.6), (-3, -2, 3), 30, kelvin(2100), 0.8)      # a street lamp out of frame

if not __import__("os").environ.get("SCENE_ONLY"):
    view = camera(EYE, (1.75, 0, 4.9), 26, 5.6, focus=(-1.0, -3.6, 5))
    film = __import__("os").environ.get("FRAMES")  # "first:last" at 24 a second, of LONG seconds
    if not film:
        develop(OUT, bloom=0.07)
    else:
        LONG = 7.0
        first, last = (int(v) for v in film.split(":"))
        for f in range(first, last):
            to = Path(OUT) / f"{f:04d}.png"
            if to.exists():
                continue
            t = f / 24
            u = t / LONG
            u = u * u * (3 - 2 * u)
            weather(t)
            # A slow walk in, with the small sway of someone holding the camera.
            sway = Vector((0.012 * math.sin(t * 1.3) + 0.006 * math.sin(t * 3.1 + 1), 0, 0.010 * math.sin(t * 1.9 + 2)))
            eye = Vector((-6.9, -19.9, 1.32)).lerp(Vector((-5.7, -17.0, 1.28)), u) + sway
            aim = Vector((1.6, 0, 5.0)).lerp(Vector((1.35, 0, 4.85)), u)
            way = aim - eye
            flat_ = Vector((way.x, way.y, 0))
            view.location, view.rotation_euler = eye, flat_.to_track_quat("-Z", "Y").to_euler()
            view.data.shift_y = way.z / flat_.length * 26 / 36
            view.data.dof.focus_distance = (Vector((-1.0, -3.6, 5)) - eye).length
            # The name buzzes, drops out twice, and holds.
            dip = 0.12 if 2.55 < t < 2.63 or 2.72 < t < 2.86 else 0.55 if 2.63 <= t <= 2.72 else 1.0
            LEVELS["Red neon"].outputs[0].default_value = dip * (1 + 0.03 * math.sin(t * 61))
            C.scene.cycles.seed = f
            develop(str(to), bloom=0.07, seed=f)
            to.with_suffix(".exr").unlink()
