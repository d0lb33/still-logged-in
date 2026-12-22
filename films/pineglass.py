"""Story 03 · Please Hold. Mast, car radio, tape machine, booth, title."""
import json
import math
import random

from cuts import start
from kit import *

RED = (1.0, 0.035, 0.02)
TEAL = (0.2, 0.62, 0.66)
DIAL = (1.0, 0.56, 0.2)
COLD = (0.32, 0.5, 0.6)

# The meters follow the level of the finished soundtrack when it is available.
LEVELS = ROOT / "films/levels.json"


def meter(name, at, fallback):
    if LEVELS.exists():
        rows = json.loads(LEVELS.read_text()).get(name)
        if rows:
            return lambda t: rows[max(0, min(len(rows) - 1, round((at + t) * FPS)))]
    return fallback


def spruce(s, spots, mat, seed=1):
    rng = random.Random(seed)
    v, f = [], []
    for x, y, z, h in spots:
        tiers = 26
        for k in range(tiers):
            u = k / tiers
            r = h * 0.17 * (1 - u) ** 0.85 * (0.85 + 0.3 * rng.random())
            zz = z + h * (0.08 + 0.92 * u)
            blades = 11
            for i in range(blades):
                a = 2 * math.pi * (i + rng.random() * 0.8) / blades
                l = r * (0.65 + 0.55 * rng.random())
                w = 0.2 * r + 0.02 * h * 0.2
                c, q = math.cos(a), math.sin(a)
                n = len(v)
                v += [(x, y, zz + 0.045 * h), (x + c * l * 0.6 - q * w, y + q * l * 0.6 + c * w, zz - 0.01 * h),
                      (x + c * l, y + q * l, zz - 0.045 * h), (x + c * l * 0.6 + q * w, y + q * l * 0.6 - c * w, zz - 0.01 * h)]
                f.append((n, n + 1, n + 2, n + 3))
        n = len(v)
        w = h * 0.012
        v += [(x - w, y, z), (x + w, y, z), (x, y, z + h), (x, y - w, z), (x, y + w, z)]
        f += [(n, n + 1, n + 2), (n + 3, n + 4, n + 2)]
    return mesh(s, v, f, mat, "Spruce")


def beacon(t):
    """Two seconds between pulses. The last one never comes back down."""
    if t > 4.15:
        return 1 + 1.4 * smooth(ramp(t, 4.15, 5.7))
    k = t % 2.0
    return smooth(ramp(k, 0.15, 0.45)) * (1 - smooth(ramp(k, 0.75, 1.5)))


def mast():
    s = Shot("1 Mast", 5.9, world=(0.016, 0.03, 0.036), strength=0.75, exposure=0.5, samples=84)
    steel = material("Galvanised steel", (0.05, 0.055, 0.06), 0.5, 0.6)
    needle = material("Spruce", (0.006, 0.013, 0.011), 0.8)
    h = 62
    base = (0, 60, 2)
    v = []
    legs = [(1, 0), (-0.5, 0.866), (-0.5, -0.866)]
    r = 1.05
    for x, y in legs:
        tube(s, [(base[0] + r * x, base[1] + r * y, 0), (base[0] + r * x, base[1] + r * y, h)], 0.085, steel, "Leg", smooth_path=False)
    pts = []
    for k in range(int(h / 1.6)):
        z = 1.6 * k
        for i in range(3):
            a, b = legs[i], legs[(i + 1) % 3]
            tube(s, [(base[0] + r * a[0], base[1] + r * a[1], z), (base[0] + r * b[0], base[1] + r * b[1], z + 1.6)], 0.035, steel, "Brace", smooth_path=False)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.5
        for z in (30, 58):
            tube(s, [(base[0], base[1], z), (base[0] + 38 * math.cos(a), base[1] + 38 * math.sin(a), 0)], 0.022, steel, "Guy wire", smooth_path=False)
    lamp = glow("Beacon", RED, 0)
    s.bake(emission(lamp), "default_value", lambda t: 90 * beacon(t))
    top = (base[0], base[1], h + 0.6)
    sphere(s, 0.52, lamp, 3, loc=top)
    pulse = s.light("POINT", (top[0], top[1] - 0.3, top[2] + 0.4), 0, RED, 0.6)
    s.bake(pulse.data, "energy", lambda t: 88000 * beacon(t))
    halo = s.light("POINT", (base[0], base[1] - 2, 31), 0, RED, 0.3)
    s.bake(halo.data, "energy", lambda t: 5200 * beacon(t))
    sphere(s, 0.24, lamp, 3, loc=(base[0], base[1] - 1.2, 31))
    # A one-room hut at the foot of the mast. Someone left a light on.
    hut = material("Hut", (0.03, 0.035, 0.036), 0.8)
    box(s, (7, 5, 3.4), hut, 0.05, loc=(6.5, 57, 5.6))
    pane = glow("Hut window", (1, 0.3, 0.12), 3)
    s.bake(emission(pane), "default_value", lambda t: 2.6 + (0.6 * wobble(t, 3, 6)))
    box(s, (1.5, 0.06, 0.9), pane, loc=(5.5, 54.45, 6.1))
    rng = random.Random(1117)
    trees = []
    for k in range(260):
        y = rng.uniform(14, 108)
        x = rng.uniform(-0.62, 0.62) * (y + 12)
        if abs(x) < 2.2 + 0.03 * y and y < 58 or (abs(x - 5) < 6 and 48 < y < 58):
            continue
        trees.append((x, y, -1.5 + 0.045 * y, rng.uniform(8, 17)))
    trees += [(-5.2, 9, -1, 13), (5.0, 8, -1.5, 12), (-8.5, 13, -1, 17), (8.8, 14, -1, 18), (-3.4, 15, -1.2, 9), (3.6, 17, -1.2, 9.5)]
    spruce(s, trees, needle, 4)
    ground = material("Hill", (0.008, 0.013, 0.012), 0.95)
    mesh(s, [(-160, -10, -2), (160, -10, -2), (160, 170, 6), (-160, 170, 6)], [(0, 1, 2, 3)], ground, "Hill")
    s.fog(0.0125, (0.7, 0.85, 0.9), (240, 190, 110), (0, 80, 50), 0.45, patchy=0.045)
    s.light("AREA", (-70, 130, 95), 42000, COLD, 60, aim=(0, 40, 10), name="Hidden moon")
    s.camera(lambda t: mix((0.8, -4.5, 2.5), (0, 3.5, pick(12.5, 11.5)), 0.4 * ramp(t, 0, 5.9) + 0.6 * smooth(ramp(t, -0.3, 6.1))),
             lambda t: mix((0, 60, pick(26, 20)), (0, 60, pick(48, 38)), smooth(ramp(t, 0, 5.4))),
             lens=pick(26, 25), fstop=None, shake=0.05, clip=600)
    return s


def car_radio():
    s = Shot("2 On the dial", 5.4, world=(0.005, 0.009, 0.012), exposure=0.35, samples=72)
    skin = material("Vinyl dash", (0.035, 0.035, 0.04), 0.42, grain=0.55, grain_scale=52)
    chrome = material("Chrome", (0.75, 0.75, 0.78), 0.1, 1, mottled=0.05, grain_scale=22)
    black = material("Gloss black", (0.006, 0.006, 0.007), 0.12, coat=1)
    box(s, (22, 3, 7), skin, 0.4, 5, loc=(0, 1.62, -1.6))
    box(s, (22, 6, 0.7), skin, 0.33, 5, loc=(0, 2.7, 2.15), rot=(0.1, 0, 0))
    # Radio face: a lit scale behind smoked glass, with a mechanical clock beside it.
    box(s, (8.6, 0.5, 2.5), chrome, 0.14, 4, loc=(0, 0.1, 0))
    box(s, (8.3, 0.52, 2.2), black, 0.1, 4, loc=(0, 0.05, 0))
    face = picture("Scale", "films/textures/dial.png", rough=0.4)
    n = face.node_tree
    img = next(x for x in n.nodes if x.type == "TEX_IMAGE")
    b = n.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.02, 0.012, 0.008, 1)
    for l in [l for l in n.links if l.to_socket.name == "Base Color"]:
        n.links.remove(l)
    tint = n.nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.inputs[6].default_value = (0.09, 0.028, 0.006, 1)
    tint.inputs[7].default_value = (1.0, 0.5, 0.14, 1)
    n.links.new(img.outputs[0], tint.inputs[0])
    n.links.new(tint.outputs[2], b.inputs["Emission Color"])
    swell = lambda t: 1 + 0.1 * wobble(t, 2, 6) + 1.3 * smooth(ramp(t, 3.15, 3.6)) * (1 - 0.55 * smooth(ramp(t, 3.6, 4.6))) - 0.75 * (1 if 3.0 < t < 3.13 else 0)
    s.bake(emission(face), "default_value", lambda t: 1.5 * swell(t))
    card(s, 5.0, 1.083, face, "Scale", loc=(-1.25, -0.235, 0.16))
    s_light = s.light("AREA", (-1.2, -0.5, 0.2), 0, DIAL, (4.8, 0.8), aim=(-1.2, -5, -0.6))
    s.bake(s_light.data, "energy", lambda t: 9 * swell(t))
    pointer = glow("Pointer", RED, 6)
    rod = box(s, (0.028, 0.03, 1.0), pointer, loc=(0, -0.28, 0.14))

    def tune(t):
        far = -3.3 + 0.0
        sweep = mix(1.0, -1.35, smooth(ramp(t, 0.2, 1.5)))
        sweep = mix(sweep, 0.36, smooth(ramp(t, 1.55, 2.6)))
        shiver = 0.05 * math.sin(t * 43) * smooth(ramp(t, 3.0, 3.2)) * (1 - 0.7 * smooth(ramp(t, 3.9, 4.8)))
        return sweep - 0.9 + shiver

    s.bake(rod, "location", lambda t: tune(t), 0)
    # Flip clock. 1:16 falls to 1:17 at the moment the voice changes.
    turn = 3.02
    plate = material("Flip card", (0.06, 0.055, 0.05), 0.5)
    cream = glow("Clock numerals", (1, 0.72, 0.42), 0.95)
    s.bake(emission(cream), "default_value", lambda t: 0.95 * swell(t))
    box(s, (2.05, 0.12, 1.2), black, 0.06, loc=(2.85, -0.2, 0.12))
    for dx in (-0.46, 0.46):
        box(s, (0.86, 0.05, 1.0), plate, 0.03, loc=(2.85 + dx, -0.27, 0.12))
    text(s, "1", 0.98, cream, font=SANS, loc=(2.41, -0.305, 0.12))
    for z in (0.28, -0.02):
        sphere(s, 0.035, cream, 2, loc=(2.85, -0.3, z), scale=(1, 0.3, 1))
    before = text(s, "16", 0.9, cream, font=SANS, loc=(3.31, -0.305, 0.12), spacing=0.95)
    after = text(s, "17", 0.9, cream, font=SANS, loc=(3.31, -0.305, 0.12), spacing=0.95)
    s.bake(before, "hide_render", lambda t: t >= turn)
    s.bake(after, "hide_render", lambda t: t < turn + 0.1)
    leaf = s.empty("Falling leaf", loc=(3.31, -0.3, 0.12))
    flap = box(s, (0.84, 0.02, 0.48), plate, 0.02, parent=leaf)
    flap.data.transform(Matrix.Translation((0, 0, 0.25)))
    s.bake(leaf, "rotation_euler", lambda t: 3.05 * ramp(t, turn, turn + 0.13) ** 1.6, 0)
    s.bake(flap, "hide_render", lambda t: not (turn - 0.03 <= t < turn + 0.14))
    box(s, (1.9, 0.02, 0.018), black, loc=(2.85, -0.325, 0.12))
    for x in (-3.6, 3.6):
        k = s.empty("Knob", loc=(x, -0.35, -1.95))
        cylinder(s, 0.56, 0.5, black, bevel=0.07, parent=k, rot=(math.pi / 2, 0, 0))
        cylinder(s, 0.4, 0.62, chrome, bevel=0.05, parent=k, rot=(math.pi / 2, 0, 0))
        box(s, (0.05, 0.02, 0.24), glow("Knob mark", DIAL, 2), parent=k, loc=(0, -0.32, 0.22))
        if x > 0:
            s.bake(k, "rotation_euler", lambda t: tune(t) * 2.8, 1)
    for i in range(5):
        x = -2.05 + i * 1.02
        box(s, (0.88, 0.5, 0.42), black if i != 2 else chrome, 0.07, loc=(x, -0.2 if i != 2 else -0.05, -1.62))
    # Windscreen: fog in the headlights, posts sliding past, drizzle on glass.
    bank = glow("Fog bank", (0.12, 0.2, 0.22), 0.55)
    ramp_card = beam("Headlight haze", (0.5, 0.72, 0.75), 0.5, 1.2)
    card(s, 80, 26, glow("Night", (0.012, 0.022, 0.026), 1), "Night", loc=(0, 42, 10))
    for x in (-9, 7):
        cone_beam(s, (x * 0.3, 8, 1), (x, 41, 7), 0.6, 9, ramp_card)
    for i in range(16):
        side = -1 if i % 2 else 1
        m = glow("Reflector", (1, 0.32, 0.07) if i % 3 else (0.85, 0.95, 1), 26)
        o = sphere(s, 0.13, m, 2)

        def pass_by(t, i=i, side=side):
            k = ((t * 0.42 + i / 8) % 1) ** 2.4
            return (side * mix(1.6, 23, k), mix(40, 9, k), mix(5.6, 3.2, k))

        s.bake(o, "location", pass_by)
    drop = material("Drop", (1, 1, 1), 0, glass=1, ior=1.33)
    rng = random.Random(3)
    cloud_pts = [(rng.uniform(-13, 13), 6.8 + 0.0, rng.uniform(2.4, 13)) for _ in range(460)]
    subdivide(cloud(s, cloud_pts, lambda p, i: octa(p, 0.03 + 0.1 * rng.random() ** 3), drop, "Drizzle"), 2)
    s.light("AREA", (-7, -6, 6), 520, COLD, 3, aim=(0, 0, 0))
    spill = s.light("AREA", (2.2, -1.9, 1.9), 0, DIAL, 0.9, aim=(2.9, -0.2, -0.2))
    spill.visible_glossy = False
    s.bake(spill.data, "energy", lambda t: 26 * swell(t))
    under = s.light("AREA", (6, -6, -4), 14, (1, 0.3, 0.2), 3, aim=(0, 0, 0))
    under.visible_glossy = False
    s.bake(under.data, "energy", lambda t: 60 + 260 * math.exp(-(((t - 3.3) / 0.35) ** 2)))
    s.camera(lambda t: mix(pick((-1.9, -7.8, 1.7), (-3.2, -7.4, 1.7)), pick((2.75, -6.3, 0.75), (2.3, -6.6, 0.75)), smooth(ramp(t, 0.1, 3.0))) if t < 3 else
             mix(pick((2.75, -6.3, 0.75), (2.3, -6.6, 0.75)), pick((2.8, -5.5, 0.5), (2.4, -5.7, 0.5)), smooth(ramp(t, 3.0, 5.4))),
             lambda t: mix(pick((-1.3, 0, 0.9), (-0.6, 0, 0.7)), pick((2.82, 0, 0.22), (2.15, 0, 0.2)), smooth(ramp(t, 0.4, 3.0))),
             lens=pick(48, 44), fstop=0.42, focus=lambda t: mix((-1.2, -0.25, 0.1), (2.6, -0.3, 0.1), smooth(ramp(t, 1.2, 2.8))), shake=0.05)
    return s


def tape():
    s = Shot("3 The voice changes", 5.6, world=(0.006, 0.01, 0.012), exposure=0.35, samples=72)
    steel = material("Brushed deck", (0.3, 0.31, 0.32), 0.32, 1, grain=0.14, grain_scale=70)
    alloy = material("Reel alloy", (0.62, 0.62, 0.64), 0.2, 1, grain=0.06, grain_scale=60)
    oxide = material("Oxide tape", (0.028, 0.012, 0.007), 0.2, coat=0.8)
    black = material("Black panel", (0.012, 0.012, 0.014), 0.4, 0.3, grain=0.3, grain_scale=40)
    # The deck lies flat. Meters stand up at the back edge.
    box(s, (12, 8, 0.8), steel, 0.12, loc=(0, 0.4, -0.45))
    box(s, (12.6, 8.6, 0.8), black, 0.15, loc=(0, 0.4, -0.75))
    speed = lambda t: 1.0 if t < 2.6 else 1.0 - 0.95 * math.exp(-((t - 2.72) / 0.1) ** 2)
    total = [0.0]
    for f in range(0, s.frames + 4):
        total.append(total[-1] + speed(f / FPS) / FPS)
    spun = lambda t: total[max(0, min(len(total) - 1, int(t * FPS) + 1))]
    for x, wound, rate in ((-3.05, 1.95, 1.5), (3.05, 1.15, 2.5)):
        rig = s.empty("Reel", loc=(x, 0.7, 0.16))
        lathe(s, [(0.45, -0.12), (wound, -0.12), (wound, 0.12), (0.45, 0.12)], oxide, 96, parent=rig)
        for z in (-0.15, 0.15):
            d = bpy.data.curves.new("Flange", "CURVE")
            d.dimensions, d.fill_mode, d.extrude, d.bevel_depth = "2D", "BOTH", 0.012, 0.01

            def ring(pts):
                p = d.splines.new("POLY")
                p.points.add(len(pts) - 1)
                for a, q in zip(p.points, pts):
                    a.co = (*q, 0, 1)
                p.use_cyclic_u = True

            circle = lambda r, m=96: [(r * math.cos(2 * math.pi * i / m), r * math.sin(2 * math.pi * i / m)) for i in range(m)]
            ring(circle(2.55))
            ring(circle(0.2, 32))
            for k in range(3):
                a0 = 2 * math.pi * k / 3 + 0.3
                span = 1.5
                arc = [(2.2 * math.cos(a0 + span * i / 20), 2.2 * math.sin(a0 + span * i / 20)) for i in range(21)]
                arc += [(0.8 * math.cos(a0 + span * i / 20), 0.8 * math.sin(a0 + span * i / 20)) for i in range(20, -1, -1)]
                ring(arc)
            d.materials.append(alloy)
            s.add(d, "Flange", parent=rig, loc=(0, 0, z))
        cylinder(s, 0.42, 0.55, black, bevel=0.05, parent=rig, loc=(0, 0, 0.1))
        for k in range(3):
            box(s, (0.1, 0.34, 0.12), alloy, 0.02, parent=rig, loc=(0.18 * math.cos(2.09 * k), 0.18 * math.sin(2.09 * k), 0.38), rot=(0, 0, 2.09 * k + 1.57))
        s.bake(rig, "rotation_euler", lambda t, r=rate: -r * spun(t), 2)
    # Tape path through a head block.
    path = [(-4.55, -0.55, 0.16), (-3.4, -2.35, 0.16), (-2.2, -2.62, 0.16), (-0.9, -2.35, 0.16), (0.9, -2.35, 0.16), (2.2, -2.62, 0.16), (3.4, -1.9, 0.16), (3.95, -0.05, 0.16)]
    pts = smooth_curve(path, 90)
    v = [q for p in pts for q in ((p.x, p.y, 0.06), (p.x, p.y, 0.27))]
    mesh(s, v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(89)], oxide, "Tape", smooth_shade=True)
    for x, y in ((-3.3, -2.12), (-2.2, -2.42), (2.2, -2.42), (3.25, -1.78)):
        cylinder(s, 0.18, 0.5, alloy, bevel=0.03, loc=(x, y, 0.15))
    box(s, (2.5, 0.75, 0.55), black, 0.09, loc=(0, -1.95, 0.2))
    for x in (-0.7, 0, 0.7):
        box(s, (0.34, 0.2, 0.36), alloy, 0.05, loc=(x, -2.3, 0.18))
    for i in range(5):
        box(s, (0.62, 0.5, 0.24), black if i != 3 else material("Record key", (0.35, 0.012, 0.01), 0.3, coat=0.7), 0.06, loc=(-1.7 + i * 0.85, -3.15, 0.05))
    # Two VU meters driven by the soundtrack.
    calm = lambda t: 0.42 + 0.13 * math.sin(3.1 * t) + 0.08 * wobble(t, 4, 5)
    boy = lambda t: calm(t) if t < 2.62 else 0.0 if t < 2.82 else min(1.0, 0.62 + 0.2 * math.sin(4 * t) + 0.1 * wobble(t, 8, 6))
    level = meter("pineglass", start("pineglass", "tape"), boy)
    trail = [0.0]
    for f in range(s.frames + 3):
        target = clamp(level(f / FPS))
        trail.append(trail[-1] + (target - trail[-1]) * (0.5 if target > trail[-1] else 0.24))
    needle_at = lambda t, lag=0: trail[max(0, min(len(trail) - 1, int(round(t * FPS)) + 1 - lag))]
    lit = lambda t: 1.15 + 0.12 * wobble(t, 5, 8) - (1.0 if 2.62 < t < 2.8 else 0)
    box(s, (8.4, 0.9, 3.1), black, 0.14, loc=(0, 4.75, 1.45))
    for k, x in enumerate((-2.0, 2.0)):
        m = picture(f"VU {k}", "films/textures/vu.png", rough=0.5, power=1)
        s.bake(emission(m), "default_value", lambda t: 0.62 * lit(t))
        box(s, (3.5, 0.12, 2.45), alloy, 0.08, loc=(x, 4.28, 1.5))
        card(s, 3.2, 2.133, m, "Meter face", loc=(x, 4.2, 1.5))
        arm = s.empty("Needle", loc=(x, 4.14, 0.3))
        stick = box(s, (0.022, 0.012, 1.72), material("Needle black", (0.01, 0.01, 0.01), 0.4), parent=arm)
        stick.data.transform(Matrix.Translation((0, 0, 0.98)))
        s.bake(arm, "rotation_euler", lambda t, k=k: math.radians(-46 + 90 * needle_at(t, k)), 1)
        box(s, (3.3, 0.02, 0.3), black, loc=(x, 4.12, 0.48))
        L = s.light("AREA", (x, 3.9, 2.4), 0, (1, 0.75, 0.4), (2.6, 0.3), aim=(x, 2.4, 0))
        s.bake(L.data, "energy", lambda t: 10 * lit(t))
    # On-air lamp behind. It comes on when the second voice begins.
    on = lambda t: 0 if t < 2.86 else (1 if t > 3.05 or int(t * 24) % 2 else 0.2)
    high = pick(6.1, 5.3)
    sign = glow("On air", (1, 0.035, 0.02), 0)
    s.bake(emission(sign), "default_value", lambda t: 0.02 + 1.25 * on(t))
    box(s, (4.6, 0.3, 1.25), black, 0.1, loc=(pick(2.0, 1.4), 9.2, high))
    box(s, (4.2, 0.1, 0.92), sign, 0.05, loc=(pick(2.0, 1.4), 9.02, high))
    text(s, "ON  AIR", 0.82, glow("Sign letters", (0, 0, 0), 0), font=SANS, loc=(pick(2.0, 1.4), 8.95, high))
    wash = s.light("AREA", (pick(2.0, 1.4), 8.6, high - 0.1), 0, RED, (4.2, 1), aim=(0, 0, 0.5))
    s.bake(wash.data, "energy", lambda t: 900 * on(t))
    foam = material("Foam wall", (0.02, 0.026, 0.028), 0.95)
    for i in range(18):
        for j in range(8):
            cylinder(s, 0.72, 0.7, foam, top=0.02, sides=4, loc=(-8.7 + i * 1.02, 10.6, 0.5 + j * 1.02), rot=(math.pi / 2, 0, math.pi / 4 if False else 0))
    box(s, (30, 0.3, 14), foam, loc=(0, 11, 4))
    s.light("AREA", (-6, -4, 7), 230, COLD, 2.5, aim=(0, 0, 0))
    dust(s, (0, 2, 3), (9, 8, 5), 180, 0.007, material("Mote", (0.7, 0.8, 0.85), 1, glow=(0.6, 0.8, 0.9), power=0.3))
    s.camera(lambda t: mix(pick((-2.4, -5.4, 4.1), (-5.6, -5.0, 3.3)), pick((1.5, -3.4, 2.7), (0.4, -4.3, 2.3)), smooth(ramp(t, -0.2, 3.0))) if t < 3 else
             mix(pick((1.5, -3.4, 2.7), (0.4, -4.3, 2.3)), pick((1.8, -2.4, 2.6), (0.5, -3.3, 2.2)), smooth(ramp(t, 3.0, 6.4))),
             lambda t: mix(pick((-2.2, 0.5, 0.4), (-1.4, 0.6, 0.6)), pick((2.0, 6, 2.6), (0.5, 6, 2.75)), smooth(ramp(t, 0.6, 2.9))),
             lens=pick(33, 32), fstop=0.8, focus=lambda t: mix((-2.8, 0, 0.3), (0.6, 4.1, 1.6), smooth(ramp(t, 0.9, 2.6))), shake=0.025)
    return s


def handset(s, mat, holes, parent):
    """Classic receiver, hanging with the earpiece down."""
    spine = smooth_curve([(0, 0.0, 0.95), (0, 0.17, 0.62), (0, 0.24, 0.0), (0, 0.17, -0.62), (0, 0.0, -0.95)], 30)
    d = bpy.data.curves.new("Handle", "CURVE")
    d.dimensions, d.bevel_depth, d.bevel_resolution, d.resolution_u = "3D", 0.135, 8, 4
    p = d.splines.new("NURBS")
    p.points.add(len(spine) - 1)
    for i, (a, q) in enumerate(zip(p.points, spine)):
        a.co = (*q, 1)
        u = abs(i / (len(spine) - 1) - 0.5) * 2
        a.radius = 1 + 0.35 * u**4
    p.use_endpoint_u = True
    d.materials.append(mat)
    s.add(d, "Handle", parent=parent)
    for z, turn in ((0.98, 0.18), (-0.98, -0.18)):
        cup = s.empty("Cup", parent=parent, loc=(0, -0.08, z), rot=(math.pi / 2 + turn, 0, 0))
        lathe(s, [(0, -0.2), (0.2, -0.19), (0.31, -0.08), (0.335, 0.08), (0.325, 0.16), (0.29, 0.185), (0.23, 0.17), (0, 0.155)], mat, parent=cup)
        for ring_r, n in ((0.0, 1), (0.075, 6), (0.15, 12)):
            for i in range(n):
                a = 2 * math.pi * i / n
                cylinder(s, 0.018, 0.02, holes, sides=16, parent=cup, loc=(ring_r * math.cos(a), ring_r * math.sin(a), 0.163))


def booth():
    s = Shot("4 The booth", 6.2, world=(0.004, 0.007, 0.009), exposure=0.45, samples=84)
    bakelite = material("Bakelite", (0.006, 0.006, 0.007), 0.13, coat=1, grain=0.03)
    hole = material("Hole", (0, 0, 0), 1)
    ivory = material("Ivory plastic", (0.5, 0.43, 0.33), 0.2, coat=0.8, grain=0.03)
    wood = material("Booth panel", (0.075, 0.034, 0.02), 0.42, grain=0.35, grain_scale=9, mottled=0.12, coat=0.2)
    felt = material("Acoustic felt", (0.022, 0.032, 0.034), 0.95, grain=0.8, grain_scale=16)
    steel = material("Steel", (0.4, 0.42, 0.44), 0.25, 1, mottled=0.1)
    # Decimetres. Desk edge at z 0, receiver swinging below it.
    box(s, (18, 5, 0.42), wood, 0.08, loc=(0, 3.1, 0))
    box(s, (18, 0.3, 7), wood, loc=(0, 4.6, -3.6))
    box(s, (18, 0.4, 14), felt, loc=(0, 6.4, 5))
    for i in range(10):
        box(s, (0.1, 0.12, 13), wood, 0.03, loc=(-8.1 + i * 1.8, 6.14, 6.5))
    for sx in (-1, 1):
        box(s, (0.4, 12, 16), felt, loc=(sx * 7.5, 1, 3))
    box(s, (18, 14, 0.3), material("Lino", (0.035, 0.04, 0.042), 0.22, coat=0.4, mottled=0.1, grain_scale=9), loc=(0, 0, -7.2))
    # Desk phone, its cradle empty.
    phone = s.empty("Desk phone", loc=(-0.1, 2.3, 0.2), rot=(0, 0, -0.12))
    lathe_body = mesh(s, [(-1.05, -0.95, 0), (1.05, -0.95, 0), (1.05, 0.95, 0), (-1.05, 0.95, 0), (-0.6, -0.1, 0.92), (0.6, -0.1, 0.92), (0.6, 0.62, 0.95), (-0.6, 0.62, 0.95)],
                      [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], ivory, "Body", parent=phone)
    bevel = lathe_body.modifiers.new("Round", "BEVEL")
    bevel.width, bevel.segments = 0.16, 6
    lathe_body.data.polygons.foreach_set("use_smooth", [True] * 6)
    for sx in (-1, 1):
        box(s, (0.16, 0.5, 0.34), bakelite, 0.06, parent=phone, loc=(sx * 0.62, 0.28, 1.06))
    dial_rig = s.empty("Dial", parent=phone, loc=(0, -0.62, 0.52), rot=(0.82, 0, 0))
    cylinder(s, 0.55, 0.07, steel, bevel=0.02, parent=dial_rig)
    for i in range(10):
        a = math.radians(-50 + i * 29)
        cylinder(s, 0.083, 0.03, hole, sides=24, parent=dial_rig, loc=(0.41 * math.cos(a), 0.41 * math.sin(a), 0.036))
    cylinder(s, 0.2, 0.09, bakelite, bevel=0.02, parent=dial_rig, loc=(0, 0, 0.02))
    # The receiver swings on its cord. Each pass is smaller, then it simply stops.
    stop = 4.3
    angle = lambda t: (0.42 * math.exp(-0.16 * t) * math.cos(2.05 * t + 0.4)) if t < stop else 0.42 * math.exp(-0.16 * stop) * math.cos(2.05 * stop + 0.4) * math.exp(-(t - stop) * 9)
    pivot = s.empty("Cord pivot", loc=(0.5, 0.42, 0.18))
    s.bake(pivot, "rotation_euler", angle, 1)
    drop_len = 2.6
    hang = s.empty("Receiver", parent=pivot, loc=(0, -0.14, -drop_len - 1.05))
    s.bake(hang, "rotation_euler", lambda t: 0.5 * math.sin(0.5 * t + 0.5) * (1 if t < stop else math.exp(-(t - stop) * 4)) * 1.0, 2)
    handset(s, ivory, hole, hang)
    coil = [(0.075 * math.cos(i * 0.62), 0.075 * math.sin(i * 0.62), -i / 420 * drop_len - 0.02) for i in range(421)]
    tube(s, coil, 0.021, ivory, "Cord", parent=pivot, smooth_path=False)
    tube(s, smooth_curve([(0.5, 0.42, 0.18), (0.55, 0.75, 0.34), (0.9, 1.5, 0.3), (0.75, 2.2, 0.35), (0.4, 2.6, 0.4)], 30), 0.05, ivory, "Cord on desk", smooth_path=False)
    # Nina's phone, still unlocked, under the lamp.
    box(s, (0.76, 1.58, 0.085), bakelite, 0.06, 4, loc=(2.35, 2.0, 0.26), rot=(0, 0, 0.35))
    screen = glow("Phone light", (0.55, 0.82, 0.9), 0.7)
    slab = box(s, (0.68, 1.45, 0.01), screen, 0.0, loc=(2.35, 2.0, 0.308), rot=(0, 0, 0.35))
    s.light("AREA", (2.35, 2.0, 0.5), 3, (0.55, 0.85, 0.95), 0.8, aim=(2.35, 2.0, 5))
    # Red lamp overhead. It comes on because someone, somewhere, picked up.
    pulse = lambda t: smooth(ramp(t, 0.25, 0.4)) * (0.88 + 0.12 * math.sin(2 * math.pi * 1.0 * t)) * (1 - 0.93 * smooth(ramp(t, 5.3, 5.9)))
    lamp = glow("Red lamp", RED, 0)
    s.bake(emission(lamp), "default_value", lambda t: 9 * pulse(t))
    sphere(s, 0.34, lamp, 4, loc=(0.7, 5.6, pick(5.0, 3.7)), scale=(1, 0.7, 1))
    for i in range(6):
        a = 2 * math.pi * i / 6
        torus(s, 0.42, 0.018, steel, sides=40, ring=8, loc=(0.7, 5.6, pick(5.0, 3.7)), rot=(math.pi / 2, 0, a) if i < 3 else (0, 0, a))
    hot = s.light("POINT", (0.7, 4.95, pick(5.0, 3.7)), 0, RED, 0.3)
    s.bake(hot.data, "energy", lambda t: 420 * pulse(t))
    rim = s.light("AREA", (4.6, 2.4, 4.2), 0, RED, 1.2, aim=(0.5, 0, -3.4))
    s.bake(rim.data, "energy", lambda t: 2100 * pulse(t))
    key_light = s.light("AREA", (-4.6, -3.6, -0.6), 520, TEAL, 1.6, aim=(0.4, 0.2, -3.2))
    key_light.visible_glossy = key_light.visible_camera = False
    s.fog(0.012, (0.8, 0.9, 1), (15, 13, 16), (0, 0, 0.8), 0.2)
    dust(s, (0, -1.5, -2), (7, 5, 7), 160, 0.006, material("Mote", (1, 0.6, 0.5), 1, glow=RED, power=0.5))
    tip = (0.5, 0.2, -4.45)

    def eye(t):
        a = mix(pick((-0.9, -8.0, -0.9), (-2.4, -9.4, -0.9)), pick((0.0, -4.4, -2.6), (-0.5, -6.4, -2.6)), 0.4 * ramp(t, 0, stop) + 0.6 * smooth(ramp(t, 0, stop)))
        return mix(a, (0.46, -0.66, -4.52), smooth(ramp(t, stop + 0.15, 6.3)) ** 1.35)

    s.camera(eye, lambda t: mix(mix(pick((0.35, 2, -0.6), (0.4, 2, -1.5)), pick((0.45, 0.4, -2.7), (0.5, 0.4, -3.0)), smooth(ramp(t, 0.2, stop))), tip, smooth(ramp(t, stop - 0.2, stop + 1.1))),
             lens=pick(33, 32), fstop=0.7, focus=lambda t: (0.5, 0.0, -3.6) if t < stop else mix((0.5, 0, -3.6), (0.5, 0.0, -4.45), smooth(ramp(t, stop, stop + 0.8))), shake=0.02)
    return s


def title():
    s = Shot("5 Please hold", 4.6, world=(0.0, 0.0, 0.0), exposure=0.4, samples=96)
    face = material("Letter enamel", (0.86, 0.84, 0.78), 0.45, coat=0.2)
    side = material("Letter sides", (0.03, 0.05, 0.05), 0.35, 0.6)
    k = pick(1.0, 1.34)
    lines = (("Please", SERIF, pick(0.92, 0.0), pick(0, -1.62)), ("Hold", ITALIC, pick(-0.92, 0.0), pick(-0.12, 1.98)))
    for body, face_font, z, x in lines:
        o = text(s, body, 2.15 * k, face, font=face_font, extrude=0.17, bevel=0.012, loc=(x * k, 0, z * k), spacing=0.98)
        o.data.materials.append(side)
    # One lamp blinks where a full stop would be.
    blink = lambda t: smooth(ramp(t, 0.35, 0.45)) * (1 if (t - 0.35) % 1.0 < 0.55 else 0.04) * (1 - smooth(ramp(t, 4.05, 4.3)))
    lamp = glow("Hold lamp", RED, 0)
    s.bake(emission(lamp), "default_value", lambda t: 4 * blink(t))
    at = pick((1.78, -0.12, -1.42), (4.92, -0.12, -0.66))
    sphere(s, 0.15 * k, lamp, 4, loc=at)
    torus(s, 0.19 * k, 0.03, material("Bezel", (0.5, 0.5, 0.52), 0.15, 1), loc=at, rot=(math.pi / 2, 0, 0))
    red = s.light("POINT", (at[0] + 0.15, at[1] - 0.9, at[2]), 0, RED, 0.2)
    s.bake(red.data, "energy", lambda t: 170 * blink(t))
    behind = s.light("SPOT", (0, 9, 1.5), 0, (0.34, 0.85, 0.85), 0.35, aim=(0, 0, 0), spot=62, blend=0.8)
    s.bake(behind.data, "energy", lambda t: 3800 * smooth(ramp(t, 0.1, 1.3)) * (1 - smooth(ramp(t, 3.9, 4.45))))
    s.bake(behind, "location", lambda t: (mix(-3.4, 3.2, ramp(t, 0, 4.6)), 9, 1.5), step=1)
    front = s.light("AREA", (-3, -8, 5), 0, (0.62, 0.88, 0.9), 2.4, aim=(0, 0, 0))
    s.bake(front.data, "energy", lambda t: 2100 * smooth(ramp(t, 0.3, 1.2)) * (1 - smooth(ramp(t, 3.95, 4.45))))
    s.fog(0.016, (0.55, 0.9, 0.95), (40, 13, 26), (0, 6.8, 0), 0.5)
    s.camera(lambda t: (mix(-0.7, 0.35, t / 4.6), mix(-11.2, -10.2, t / 4.6), -0.5), lambda t: (0.05, 0, pick(-0.05, -0.2)), lens=pick(50, 35), fstop=1.4, focus=(0, -0.2, 0), shake=0.02)
    return s


SHOTS = [mast, car_radio, tape, booth, title]
