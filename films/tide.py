"""Story 02 · Wish You Were Here. Postmark, string of cards, motel, key, title."""
import math
import random

from kit import *

SUN = (1.0, 0.5, 0.2)
PEACH = (1.0, 0.68, 0.45)
CORAL = (0.86, 0.13, 0.08)
DUSK = (0.42, 0.5, 0.9)


def evening(s, sun=(0.1, 1, 0.02), power=1.0):
    """Sunset gradient. Warm at the horizon, rose, then violet overhead."""
    s.evening = True
    t = s.sky
    bg = t.nodes["Background"]
    co = t.nodes.new("ShaderNodeTexCoord")
    sep = t.nodes.new("ShaderNodeSeparateXYZ")
    t.links.new(co.outputs["Generated"], sep.inputs[0])
    r = t.nodes.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.16, 0.05, 0.07, 1)
    e[1].position, e[1].color = 1.0, (0.05, 0.06, 0.2, 1)
    for pos, col in ((0.49, (0.5, 0.17, 0.12)), (0.505, (1.0, 0.42, 0.12)), (0.56, (1.0, 0.3, 0.17)), (0.66, (0.5, 0.17, 0.24)), (0.8, (0.14, 0.1, 0.26))):
        e.new(pos).color = (*col, 1)
    m = t.nodes.new("ShaderNodeMapRange")
    m.inputs["From Min"].default_value = -1
    t.links.new(sep.outputs[2], m.inputs["Value"])
    # Long bands of cloud pick up the colour of the light under them.
    mp = t.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.2, 2.2, 13)
    t.links.new(co.outputs["Generated"], mp.inputs[0])
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1.6
    n.inputs["Detail"].default_value = 7
    t.links.new(mp.outputs[0], n.inputs[0])
    k = t.nodes.new("ShaderNodeMath")
    k.operation = "MULTIPLY_ADD"
    k.inputs[1].default_value = -0.16
    t.links.new(n.outputs[0], k.inputs[0])
    t.links.new(m.outputs[0], k.inputs[2])
    k2 = t.nodes.new("ShaderNodeMath")
    k2.inputs[1].default_value = 0.08
    t.links.new(k.outputs[0], k2.inputs[0])
    t.links.new(k2.outputs[0], r.inputs[0])
    t.links.new(r.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = power


def palm(s, loc, height, mat, bark, sway=0.0, seed=1, lean=0.6):
    rng = random.Random(seed)
    top = Vector((lean, 0, height))
    path = smooth_curve([(0, 0, 0), (lean * 0.15, 0, height * 0.35), (lean * 0.5, 0, height * 0.72), top], 24)
    rig = s.empty("Palm", loc=loc)
    tube(s, path, 0.13, bark, "Trunk", parent=rig)
    crown = s.empty("Crown", parent=rig, loc=top)
    v, f = [], []
    for k in range(17):
        a = 2 * math.pi * k / 17 + rng.random() * 0.3
        reach = 2.1 + rng.random() * 0.7
        lift = 0.55 + rng.random() * 0.9
        spine = [Vector((math.cos(a) * reach * u, math.sin(a) * reach * u, lift * u * 1.5 - (1.9 + lift) * u * u)) for u in [i / 17 for i in range(18)]]
        side = Vector((-math.sin(a), math.cos(a), 0))
        for i in range(1, 18):
            p, u = spine[i], i / 17
            size = 0.62 * math.sin(math.pi * min(1, u * 0.86 + 0.1)) + 0.05
            ahead = (spine[i] - spine[i - 1]).normalized()
            for sgn in (-1, 1):
                tip = p + side * sgn * size + ahead * size * 0.5 + Vector((0, 0, -0.42 * size))
                n = len(v)
                v += [p - ahead * 0.035, p + ahead * 0.035, tip]
                f.append((n, n + 1, n + 2))
        for i in range(17):
            n = len(v)
            v += [spine[i] - side * 0.02, spine[i] + side * 0.02, spine[i + 1] + side * 0.015, spine[i + 1] - side * 0.015]
            f.append((n, n + 1, n + 2, n + 3))
    mesh(s, v, f, mat, "Fronds", parent=crown)
    if sway:
        s.bake(crown, "rotation_euler", lambda t: (sway * wobble(t, seed, 0.7), sway * wobble(t, seed + 5, 0.6), sway * wobble(t, seed + 9, 0.5)))
    return rig


def lay(shot, w, h, mat, name="Card", bend=0.0, **kw):
    """A card lying face up in XY, with thickness and a little curl."""
    n = 14
    v, uv, f = [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = i / n - 0.5, j / n - 0.5
            v.append((x * w, y * h, bend * (4 * x * x) + 0.4 * bend * 4 * y * y * x))
            uv.append((i / n, j / n))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            f.append((a, a + 1, a + n + 2, a + n + 1))
    o = mesh(shot, v, f, mat, name, uv=uv, smooth_shade=True, **kw)
    m = o.modifiers.new("Stock", "SOLIDIFY")
    m.thickness = 0.012
    return o


def postmark():
    s = Shot("1 Postmark", 5.0, world=(0.32, 0.16, 0.12), strength=0.35, exposure=0.1, samples=64)
    wood = plank()
    box(s, (40, 40, 0.4), wood, loc=(0, 0, -0.2))
    back = picture("Reverse", "films/textures/back.png", rough=0.62)
    first = lay(s, 3.0, 2.0, back, "Friday card", 0.015, loc=(0, 0, 0.02), rot=(0, 0, 0.07))
    s.bake(first, "location", lambda t: (mix(-5.4, 0, out(ramp(t, 0.05, 0.62), 4)), mix(-1.4, 0, out(ramp(t, 0.05, 0.62), 4)), 0.03 + 0.5 * (1 - out(ramp(t, 0.05, 0.6), 3))))
    s.bake(first, "rotation_euler", lambda t: mix(0.9, 0.07, out(ramp(t, 0.05, 0.75), 4)), 2)
    # Ink exists only after the stamp has landed.
    hit = 1.35
    mark = picture("Ink", "films/textures/postmark.png", rough=0.7)
    n = mark.node_tree
    img = next(x for x in n.nodes if x.type == "TEX_IMAGE")
    n.links.new(img.outputs[1], n.nodes["Principled BSDF"].inputs["Alpha"])
    ink = lay(s, 1.02, 1.02, mark, "Postmark", parent=first, loc=(0.52, 0.42, 0.012), rot=(0, 0, 0.16))
    ink.modifiers.clear()
    ink.visible_shadow = False
    s.bake(ink, "hide_render", lambda t: t < hit)
    rubber = material("Rubber", (0.42, 0.03, 0.05), 0.55)
    turned = material("Turned wood", (0.27, 0.085, 0.03), 0.23, coat=0.9, grain=0.1, grain_scale=9, mottled=0.1)
    brass = material("Brass", (0.8, 0.5, 0.18), 0.2, 1, mottled=0.08)
    rig = s.empty("Stamp", rot=(0, 0, 0.16))
    cylinder(s, 0.52, 0.12, rubber, bevel=0.01, parent=rig, loc=(0, 0, 0.06))
    cylinder(s, 0.56, 0.2, brass, bevel=0.03, parent=rig, loc=(0, 0, 0.22))
    lathe(s, [(0.5, 0.32), (0.52, 0.42), (0.36, 0.55), (0.2, 0.72), (0.17, 1.0), (0.25, 1.24), (0.34, 1.42), (0.35, 1.62), (0.24, 1.82), (0, 1.88)], turned, parent=rig)

    def press(t):
        if t < hit:
            return mix(5.5, 0, ramp(t, 0.92, hit) ** 2.6)
        if t < hit + 0.14:
            return 0
        return 6 * smooth(ramp(t, hit + 0.14, hit + 0.85))

    s.bake(rig, "location", lambda t: (0.49 + 1.6 * smooth(ramp(t, hit + 0.3, hit + 1)), 0.46 + 0.5 * smooth(ramp(t, hit + 0.3, hit + 1)), 0.045 + press(t)))
    s.bake(rig, "rotation_euler", lambda t: -0.5 * smooth(ramp(t, hit + 0.25, hit + 0.9)), 1)
    # A year of Fridays arrives faster and faster on top.
    rng = random.Random(52)
    when = 2.45
    for k in range(26):
        gap = max(0.055, 0.36 * 0.82**k)
        face = back if k % 4 == 2 else picture(f"Front {k}", f"films/textures/card{k % 6}.png", rough=0.35, coat=0.3)
        o = lay(s, 3.0, 2.0, face, f"Friday {k + 2}", 0.02 + 0.03 * rng.random())
        a, bx, by = rng.uniform(-0.42, 0.42), rng.uniform(-0.65, 0.65), rng.uniform(-0.75, 0.75)
        side = rng.uniform(0, 2 * math.pi)
        z = 0.06 + 0.022 * k

        def fall(t, when=when, bx=bx, by=by, z=z, side=side):
            u = ramp(t, when - 0.34, when)
            far = (1 - out(u, 2.4)) * 4.6
            return (bx + far * math.cos(side), by + far * math.sin(side), z + 3.0 * (1 - u) ** 1.5 if u > 0 else 60)

        s.bake(o, "location", fall)
        s.bake(o, "rotation_euler", lambda t, a=a, when=when, side=side: tuple(
            [0.7 * (1 - ramp(t, when - 0.34, when)) * math.sin(side), -0.7 * (1 - ramp(t, when - 0.34, when)) * math.cos(side), a + 1.6 * (1 - out(ramp(t, when - 0.34, when + 0.1)))]))
        when += gap
    s.light("SUN", (0, 0, 5), 4.2, (1, 0.74, 0.5), 0.022, aim=(4.6, 2.6, 2.4))
    s.light("AREA", (-3, 5, 5), 100, DUSK, 5, aim=(0, 0, 0))
    leaf = material("Leaf shadow", (0.05, 0.1, 0.03), 0.6)
    shade = palm(s, (-8.6, -4.0, -0.4), 4.2, leaf, leaf, 0.05, 4, 0.5)
    shade.visible_camera = False
    dust(s, (0, -1, 2), (6, 6, 3), 150, 0.006, material("Mote", (1, 0.8, 0.5), 1, glow=PEACH, power=1.2))
    jolt = lambda t: 0.055 * math.exp(-9 * max(0, t - hit)) * math.sin(60 * (t - hit)) if t > hit else 0
    s.camera(lambda t: mix(pick((0.1, -4.6, 6.6), (-0.6, -4.2, 3.9)), pick((0.1, -2.2, 9.0), (0, -2.6, 5.8)), smooth(ramp(t, 1.5, 5.0))) ,
             lambda t: (mix(pick(0.12, 0.3), 0, smooth(ramp(t, 1.6, 3.4))), 0.2 + jolt(t), 0.1), lens=pick(44, 38), fstop=0.4,
             focus=lambda t: (0.3, 0.2, 0.05), shake=0.02)
    return s


def plank():
    m = material("Sunned table", (0.42, 0.2, 0.1), 0.42, coat=0.2, grain=0.15)
    m["fx"] = "plank"
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    co = t.nodes.new("ShaderNodeTexCoord")
    mp = t.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.5, 7, 1)
    t.links.new(co.outputs["Object"], mp.inputs[0])
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1.7
    n.inputs["Detail"].default_value = 9
    n.inputs["Distortion"].default_value = 0.6
    t.links.new(mp.outputs[0], n.inputs[0])
    r = t.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = 0.32, (0.13, 0.045, 0.02, 1)
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = 0.7, (0.5, 0.23, 0.1, 1)
    t.links.new(n.outputs[0], r.inputs[0])
    t.links.new(r.outputs[0], b.inputs["Base Color"])
    return m


def ocean(s, y0=14, z=-3.2):
    m = material("Evening sea", (0.02, 0.05, 0.075), 0.12, grain=0)
    m["fx"] = "sea"
    t = m.node_tree
    co = t.nodes.new("ShaderNodeTexCoord")
    mp = t.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.25, 1.1, 1)
    t.links.new(co.outputs["Object"], mp.inputs[0])
    s.bake(mp.inputs[1], "default_value", lambda k: (0.05 * k, -0.35 * k, 0.12 * k))
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1.1
    n.inputs["Detail"].default_value = 8
    t.links.new(mp.outputs[0], n.inputs[0])
    bump = t.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.75
    bump.inputs["Distance"].default_value = 0.5
    t.links.new(n.outputs[0], bump.inputs["Height"])
    t.links.new(bump.outputs[0], t.nodes["Principled BSDF"].inputs["Normal"])
    mesh(s, [(-300, y0, z), (300, y0, z), (300, 700, z), (-300, 700, z)], [(0, 1, 2, 3)], m, "Sea")


def low_sun(s, x, y, z, r, power=30):
    disc = sphere(s, r, glow("Sun", (1, 0.32, 0.07), power), 4, loc=(x, y, z))
    disc.visible_shadow = False
    return disc


def string():
    s = Shot("2 Fifty-two cards", 5.2, exposure=0.1, samples=72)
    evening(s, power=0.85)
    ocean(s, -12, -3.4)
    low_sun(s, 215, 420, 14, 21, 9)
    s.light("SUN", (0, 0, 9), 2.6, (1, 0.5, 0.22), 0.03, aim=(-1.2, -9, 7.6))
    s.light("AREA", (-2, -7, 3), 330, (1, 0.76, 0.62), 6, aim=(3, 0, 0))
    cord = material("Twine", (0.35, 0.24, 0.14), 0.9)
    clip = material("Clip", (0.62, 0.36, 0.17), 0.55, grain=0.15)
    wire = material("Wire", (0.02, 0.05, 0.03), 0.4)
    bulb = glow("Fairy light", (1, 0.5, 0.16), 9)
    s.bake(emission(bulb), "default_value", lambda t: 9 + 2 * wobble(t, 3, 4))
    for row, (y, z, start) in enumerate(((0, 0, 0), (2.3, 0.75, 3), (4.8, 1.3, 1))):
        sag = lambda x, z=z: z + 1.45 + 0.05 * (((x + 40) % 7) - 3.5) ** 2 * 0.55
        tube(s, [(x * 0.35 - 8, y, sag(x * 0.35 - 8)) for x in range(90)], 0.012, cord, "Twine", smooth_path=False)
        tube(s, [(x * 0.2 - 8, y + 0.04, sag(x * 0.2 - 8) + 0.05 + 0.06 * math.sin(x * 1.9)) for x in range(150)], 0.008, wire, "Light wire", smooth_path=False)
        for i in range(17):
            x = -7.2 + i * 1.28
            k = (i * 5 + start) % 6
            hang = s.empty("Hanging card", loc=(x, y, sag(x)))
            # Pictures face out. Nobody reads the backs before the party.
            card(s, 1.05, 0.7, picture(f"Hung {row}.{i}", f"films/textures/card{k}.png", rough=0.4, coat=0.2), parent=hang, loc=(0, -0.012, -0.42))
            card(s, 1.05, 0.7, picture(f"Blank {row}.{i}", "films/textures/back.png", rough=0.6), parent=hang, loc=(0, 0.004, -0.42), rot=(0, 0, math.pi))
            box(s, (0.05, 0.05, 0.19), clip, 0.012, parent=hang, loc=(-0.26, -0.01, -0.04))
            box(s, (0.05, 0.05, 0.19), clip, 0.012, parent=hang, loc=(0.26, -0.01, -0.04))
            gust = lambda t, x=x, row=row: 0.13 * math.sin(2.1 * t - 0.75 * x + row) + 0.09 * math.sin(3.7 * t - 1.3 * x) + 0.1 * wobble(t, x, 1.1)
            s.bake(hang, "rotation_euler", lambda t, g=gust: (1.5 * g(t) + 0.08, 0.12 * g(t), 0.35 * g(t + 0.4)))
            for j in range(2):
                xx = x + 0.32 + 0.64 * j
                sphere(s, 0.034, bulb, 2, loc=(xx, y + 0.03, sag(xx) + 0.02), scale=(1, 1, 1.4))
    s.camera(lambda t: mix(pick((-2.6, -2.9, 0.75), (-3.4, -3.1, 0.75)), pick((3.2, -2.35, 1.05), (3.3, -2.6, 1.0)), 0.75 * ramp(t, 0, 5.2) + 0.25 * smooth(ramp(t, 0, 5.2))),
             lambda t: mix(pick((-0.9, 0.4, 1.0), (0.2, 1.2, 0.95)), pick((4.8, 0.5, 1.12), (6.4, 1.2, 1.2)), 0.75 * ramp(t, 0, 5.2) + 0.25 * smooth(ramp(t, 0, 5.2))),
             lens=pick(50, 36), fstop=0.55, focus=lambda t: mix((-0.9, 0, 1), (4.6, 0, 1), ramp(t, 0, 5.2)), shake=0.03)
    return s


def pool_water(s):
    m = material("Pool water", (0.75, 0.97, 1), 0.0, glass=1, ior=1.33)
    m["fx"] = "water"
    t = m.node_tree
    co = t.nodes.new("ShaderNodeTexCoord")
    add = t.nodes.new("ShaderNodeVectorMath")
    t.links.new(co.outputs["Object"], add.inputs[0])
    s.bake(add.inputs[1], "default_value", lambda k: (0.1 * k, 0.17 * k, 0.33 * k))
    a = t.nodes.new("ShaderNodeTexNoise")
    a.inputs["Scale"].default_value = 1.15
    a.inputs["Detail"].default_value = 3
    a.inputs["Distortion"].default_value = 0.9
    t.links.new(add.outputs[0], a.inputs[0])
    bump = t.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.2
    t.links.new(a.outputs[0], bump.inputs["Height"])
    t.links.new(bump.outputs[0], t.nodes["Principled BSDF"].inputs["Normal"])
    return m


def caustic_tiles(s, power=2.0):
    """Tiled pool floor with a moving net of light."""
    m = material("Pool tile", (0.02, 0.33, 0.36), 0.3)
    m["fx"], m["power"] = "caustics", power
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    co = t.nodes.new("ShaderNodeTexCoord")
    brick = t.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0
    brick.inputs["Color1"].default_value = (0.03, 0.4, 0.42, 1)
    brick.inputs["Color2"].default_value = (0.02, 0.31, 0.36, 1)
    brick.inputs["Mortar"].default_value = (0.35, 0.65, 0.62, 1)
    brick.inputs["Scale"].default_value = 3
    brick.inputs["Mortar Size"].default_value = 0.012
    brick.inputs["Brick Width"].default_value = brick.inputs["Row Height"].default_value = 0.5
    t.links.new(co.outputs["Object"], brick.inputs[0])
    t.links.new(brick.outputs[0], b.inputs["Base Color"])
    warp = t.nodes.new("ShaderNodeTexNoise")
    warp.inputs["Scale"].default_value = 1.4
    move = t.nodes.new("ShaderNodeVectorMath")
    t.links.new(co.outputs["Object"], move.inputs[0])
    s.bake(move.inputs[1], "default_value", lambda k: (0.16 * k, 0.1 * k, 0.42 * k))
    t.links.new(move.outputs[0], warp.inputs[0])
    plus = t.nodes.new("ShaderNodeVectorMath")
    plus.operation = "MULTIPLY_ADD"
    plus.inputs[1].default_value = (0.9, 0.9, 0.9)
    t.links.new(warp.outputs[1], plus.inputs[0])
    t.links.new(move.outputs[0], plus.inputs[2])
    v = t.nodes.new("ShaderNodeTexVoronoi")
    v.feature = "DISTANCE_TO_EDGE"
    v.inputs["Scale"].default_value = 1.7
    t.links.new(plus.outputs[0], v.inputs[0])
    near = t.nodes.new("ShaderNodeMapRange")
    near.inputs["From Max"].default_value = 0.2
    near.inputs["To Min"].default_value, near.inputs["To Max"].default_value = 1, 0.16
    t.links.new(v.outputs[0], near.inputs["Value"])
    p = t.nodes.new("ShaderNodeMath")
    p.operation = "POWER"
    p.inputs[1].default_value = 2.2
    t.links.new(near.outputs[0], p.inputs[0])
    k = t.nodes.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    k.inputs[1].default_value = power
    t.links.new(p.outputs[0], k.inputs[0])
    b.inputs["Emission Color"].default_value = (0.3, 1, 0.88, 1)
    t.links.new(k.outputs[0], b.inputs["Emission Strength"])
    return m


def paloma():
    s = Shot("3 Paloma", 5.8, exposure=0.15, samples=84)
    evening(s, power=0.62)
    pink = material("Pink stucco", (0.7, 0.33, 0.28), 0.8, grain=0.5, grain_scale=22, mottled=0.05)
    white = material("White rail", (0.8, 0.7, 0.62), 0.4, grain=0.08)
    slab = material("Deck", (0.55, 0.32, 0.24), 0.55, grain=0.3, grain_scale=16, mottled=0.14)
    tile = material("Edge tile", (0.03, 0.27, 0.3), 0.16, coat=0.8)
    door = material("Coral door", (0.72, 0.09, 0.06), 0.35, coat=0.4)
    glass_pane = material("Window", (0.03, 0.03, 0.05), 0.04, coat=1)
    warm = glow("Room light", (1, 0.5, 0.18), 2.0)
    steel = material("Chrome", (0.85, 0.82, 0.8), 0.08, 1)
    # Pool and deck. The camera travels at the height of the water.
    box(s, (14, 11, 0.2), caustic_tiles(s, 1.5), loc=(0, -2.5, -1.7))
    box(s, (14, 0.2, 1.65), caustic_tiles(s, 0.9), loc=(0, 3.1, -0.93))
    mesh(s, [(-7, -8, -0.12), (7, -8, -0.12), (7, 3, -0.12), (-7, 3, -0.12)], [(0, 1, 2, 3)], pool_water(s), "Water").visible_shadow = False
    box(s, (40, 9, 0.3), slab, 0.05, loc=(0, 7.55, -0.05))
    box(s, (14.4, 0.42, 0.34), tile, 0.04, loc=(0, 3.22, -0.05))
    for x in (-7.6, 7.6):
        box(s, (1.2, 14, 0.3), slab, 0.05, loc=(x, -2, -0.05))
    lamp = s.light("AREA", (0, 2.7, -0.85), 190, (0.25, 1, 0.92), (6, 0.4), aim=(0, -6, -1.1), name="Pool lamp")
    lamp.visible_camera = lamp.visible_transmission = lamp.visible_glossy = False
    for x in (-3.35, -2.75):
        tube(s, smooth_curve([(x, 2.2, -1.0), (x, 2.3, 0.35), (x, 2.75, 0.92), (x, 3.4, 0.8), (x, 3.7, 0.1)], 24), 0.035, steel, "Ladder", smooth_path=False)
    # Two-storey motel, with a walkway and seven doors nobody has numbered.
    box(s, (22, 5, 6.4), pink, 0.06, loc=(2.2, 13.4, 3.1))
    box(s, (23, 2.0, 0.2), white, 0.04, loc=(2.2, 10.4, 3.15))
    box(s, (23.6, 3.2, 0.24), white, 0.05, loc=(2.2, 10.7, 6.45))
    for i in range(9):
        x = -7.4 + i * 2.75
        cylinder(s, 0.055, 6.4, white, loc=(x, 9.5, 3.1))
    for f, z in enumerate((0.1, 3.25)):
        for i in range(6):
            x = -7 + i * 3.5
            box(s, (0.96, 0.1, 2.15), door, 0.02, loc=(x, 10.86, z + 1.08))
            sphere(s, 0.045, steel, 2, loc=(x + 0.36, 10.78, z + 1.0))
            on = (i + f) % 3 != 1
            box(s, (1.5, 0.08, 1.25), warm if on else glass_pane, loc=(x + 1.65, 10.87, z + 1.4))
            for k in range(8):
                if on:
                    box(s, (0.09, 0.03, 1.22), material("Curtain slat", (0.8, 0.5, 0.35), 0.9), loc=(x + 1.0 + k * 0.19, 10.8, z + 1.4))
            box(s, (1.62, 0.12, 0.08), white, loc=(x + 1.65, 10.84, z + 0.75))
            L = s.light("POINT", (x + 0.72, 10.5, z + 2.15), 10, (1, 0.66, 0.36), 0.07)
            sphere(s, 0.085, glow("Porch", (1, 0.5, 0.16), 7), 2, loc=(x + 0.72, 10.75, z + 2.2))
    for i in range(110):
        box(s, (0.03, 0.03, 0.95), white, loc=(-9.2 + i * 0.21, 9.45, 3.75))
    box(s, (23, 0.07, 0.07), white, 0.02, loc=(2.2, 9.45, 4.24))
    # The sign warms up letter by letter.
    pole = material("Sign pole", (0.75, 0.62, 0.52), 0.35)
    sx, sy = pick((0.35, 7.4), (-4.6, 7.4))
    for dx in (-1.0, 1.0):
        cylinder(s, 0.07, 7.6, pole, loc=(sx + dx, sy + 0.3, 3.8))
    shape = box(s, (3.7, 0.22, 1.7), material("Sign face", (0.055, 0.2, 0.22), 0.3, coat=0.6), 0.2, loc=(sx, sy + 0.16, 6.2))
    for i, ch in enumerate("PALOMA"):
        m = glow("Neon " + str(i), (1, 0.07, 0.05), 0)
        on = 0.7 + i * 0.17
        s.bake(emission(m), "default_value", lambda t, on=on: 0 if t < on else 5.2 * (1 if t > on + 0.22 or int((t - on) * 24) % 2 else 0.15))
        neon(s, ch, 0.95, m, 0.028, font=ITALIC, loc=(sx - 1.32 + i * 0.53, sy, 6.42))
    aqua = glow("Aqua neon", (0.05, 0.9, 0.75), 0)
    s.bake(emission(aqua), "default_value", lambda t: 0 if t < 2.0 else 3.4 * (1 if t > 2.25 or int(t * 24) % 2 else 0.1))
    neon(s, "MOTOR INN", 0.36, aqua, 0.014, loc=(sx, sy, 5.72), spacing=1.25)
    rim = [(sx + 1.95 * math.cos(a), sy - 0.02, 6.2 + 1.0 * math.sin(a)) for a in [i / 40 * 2 * math.pi for i in range(40)]]
    tube(s, rim, 0.025, aqua, "Sign halo", closed=True)
    # Loungers, umbrella and palms.
    strap = material("Vinyl strap", (0.82, 0.62, 0.48), 0.4)
    for x in pick((2.1, 3.6), (1.9, 3.5, 6.4)):
        for i in range(13):
            z, yy = (0.42, 4.6 + i * 0.13) if i < 8 else (0.42 + (i - 7) * 0.12, 5.55 + (i - 7) * 0.07)
            box(s, (0.68, 0.085, 0.02), strap, 0.006, loc=(x, yy, z))
        for dx in (-0.35, 0.35):
            tube(s, [(x + dx, 4.5, 0.42), (x + dx, 5.6, 0.42), (x + dx, 6.05, 1.1)], 0.02, steel, "Frame", smooth_path=False)
            tube(s, [(x + dx, 4.7, 0.42), (x + dx, 4.7, 0.1), (x + dx, 5.5, 0.1), (x + dx, 5.5, 0.42)], 0.02, steel, "Legs", smooth_path=False)
    ux = pick(2.85, 4.9)
    cylinder(s, 0.03, 2.9, white, loc=(ux, 5.5, 1.5))
    canopy_a, canopy_b = material("Coral canvas", (0.75, 0.07, 0.05), 0.8), material("Cream canvas", (0.85, 0.68, 0.5), 0.8)
    for k in range(16):
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        v = [(0, 0, 0.6)] + [(1.65 * r * math.cos(a), 1.65 * r * math.sin(a), 0.6 - 0.55 * r**1.6) for r in (0.5, 1) for a in (a0, a1)]
        v += [(1.65 * math.cos(a), 1.65 * math.sin(a), -0.1) for a in (a0, a1)]
        mesh(s, v, [(0, 1, 2), (1, 3, 4, 2), (3, 5, 6, 4)], canopy_a if k % 2 else canopy_b, "Canvas", loc=(ux, 5.5, 2.45))
    frond, bark = material("Frond", (0.02, 0.05, 0.02), 0.5), material("Bark", (0.1, 0.055, 0.035), 0.9, grain=0.5)
    palm(s, (pick(-6.2, -8.8), 6.4, 0), 7.6, frond, bark, 0.09, 1, 0.9)
    palm(s, (pick(5.0, 9.6), 8.0, 0), 6.7, frond, bark, 0.09, 2, -0.7)
    palm(s, (-9.5, 9.0, 0), 9.0, frond, bark, 0.09, 3, 0.6)
    bulb = glow("Party bulb", (1, 0.55, 0.18), 6)
    for a, b in (((-6.0, 5.8, 5.2), (6.5, 7.5, 4.6)), ((-7.5, 4.0, 4.4), (8.5, 5.2, 5.0))):
        pts = [tuple(p + (q - p) * i / 26 for p, q in zip(a, b)) for i in range(27)]
        pts = [(x, y, z - 1.1 * math.sin(math.pi * i / 26)) for i, (x, y, z) in enumerate(pts)]
        tube(s, pts, 0.01, bark, "Party wire", smooth_path=False)
        cloud(s, pts, lambda p, i: octa((p[0], p[1], p[2] - 0.07), 0.06), bulb, "Party bulbs")
    s.light("SUN", (0, 0, 9), 1.9, (1, 0.46, 0.22), 0.05, aim=(7, 5, 6.6))
    s.camera(lambda t: mix(pick((0.9, -7.2, 0.1), (-1.5, -7.3, 0.12)), pick((0.3, -3.4, 0.3), (0.4, -4.0, 0.34)), 0.6 * ramp(t, 0, 5.8) + 0.4 * smooth(ramp(t, 0, 5.8))),
             lambda t: mix(pick((0.4, 8, 1.7), (0.2, 8, 2.0)), pick((0.4, 8, 3.7), (0.0, 8, 2.9)), smooth(ramp(t, 0.2, 5.0))),
             lens=pick(27, 24), fstop=1.8, focus=(0.3, 7.4, 4), shake=0.03)
    return s


def tag_shape(s, mat, **kw):
    """Long faceted hotel tag. Its number stays out of sight."""
    outline = [(0, 0.98), (0.17, 0.95), (0.47, 0.42), (0.47, 0.18), (0.16, -0.88), (0, -0.95), (-0.16, -0.88), (-0.47, 0.18), (-0.47, 0.42), (-0.17, 0.95)]
    d = bpy.data.curves.new("Tag", "CURVE")
    d.dimensions, d.fill_mode, d.extrude, d.bevel_depth, d.bevel_resolution = "2D", "BOTH", 0.028, 0.022, 3
    p = d.splines.new("POLY")
    p.points.add(len(outline) - 1)
    for a, b in zip(p.points, outline):
        a.co = (*b, 0, 1)
    p.use_cyclic_u = True
    q = d.splines.new("POLY")
    q.points.add(23)
    for i, a in enumerate(q.points):
        t = 2 * math.pi * i / 24
        a.co = (0.085 * math.cos(t), 0.78 + 0.085 * math.sin(t), 0, 1)
    q.use_cyclic_u = True
    d.materials.append(mat)
    return s.add(d, "Coral tag", **kw)


def brass_key(s, mat, **kw):
    rig = s.empty("Key", **kw)
    d = bpy.data.curves.new("Key bow", "CURVE")
    d.dimensions, d.fill_mode, d.extrude, d.bevel_depth, d.bevel_resolution = "2D", "BOTH", 0.016, 0.014, 3
    def loop(pts):
        p = d.splines.new("POLY")
        p.points.add(len(pts) - 1)
        for a, b in zip(p.points, pts):
            a.co = (*b, 0, 1)
        p.use_cyclic_u = True
    bow = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        r = 0.27 * (1 + 0.11 * math.cos(3 * a + math.pi / 2))
        bow.append((r * math.cos(a), r * math.sin(a)))
    loop(bow)
    loop([(0.065 * math.cos(2 * math.pi * i / 24), 0.14 + 0.065 * math.sin(2 * math.pi * i / 24)) for i in range(24)])
    loop([(-0.065, -0.2), (0.065, -0.2), (0.075, -0.5), (0.13, -0.55), (0.07, -0.62), (0.07, -0.68), (0.14, -0.74), (0.07, -0.8), (0.07, -0.86), (0.11, -0.92), (0.05, -0.99), (0, -1.06), (-0.065, -1.0)])
    d.materials.append(mat)
    s.add(d, "Key blade", parent=rig)
    return rig


def key():
    s = Shot("4 The coral key", 5.4, exposure=0.1, samples=72)
    evening(s, power=0.5)
    coral = material("Coral plastic", (0.82, 0.13, 0.08), 0.16, coat=0.7, subsurface=0.2, grain=0.05, mottled=0.06)
    brass = material("Old brass", (0.78, 0.45, 0.14), 0.24, 1, grain=0.14, grain_scale=18, mottled=0.1)
    steel = material("Ring", (0.7, 0.66, 0.6), 0.18, 1)
    land = 2.72
    # Falling, turning, one bounce, then rest on the tiles.
    rig = s.empty("Key ring")
    body = s.empty("Pivot", parent=rig)
    t1 = s.empty("Tag pivot", parent=body)
    tag_shape(s, coral, parent=t1, loc=(0, -0.78, 0))
    k1 = s.empty("Key pivot", parent=body)
    brass_key(s, brass, parent=k1, loc=(0, -0.14, 0.09))
    torus(s, 0.2, 0.017, steel, parent=body, loc=(0, 0.13, 0.03), rot=(0.5, 0, 0))
    height = lambda t: 5.2 - 0.95 * t - 0.36 * t * t if t < land else 0

    def z(t):
        if t < land:
            return 0.05 + 6.4 * (1 - (max(0, t) / land) ** 1.7)
        u = t - land
        a = 0.55 * 4 * (u / 0.36) * (1 - u / 0.36) if u < 0.36 else 0
        b = 0.12 * 4 * ((u - 0.36) / 0.18) * (1 - (u - 0.36) / 0.18) if 0.36 < u < 0.54 else 0
        return 0.05 + a + b

    settle = lambda t: smooth(ramp(t, land - 0.5, land)) * 0.8 + 0.2 * smooth(ramp(t, land, land + 0.5))
    tip = lambda t: mix(1.57 + 0.35 * math.sin(1.4 * t), 0, settle(t)) + (0.3 * math.exp(-5 * (t - land)) * math.sin(14 * (t - land)) if t > land else 0)
    # The far end of the tag touches first, so the ring rides above it.
    lift = lambda t: 1.75 * max(0, math.sin(tip(t))) * smooth(ramp(t, land - 0.5, land))
    s.bake(rig, "location", lambda t: (0.25 * smooth(ramp(t, land, land + 0.55)), 0, z(t) + lift(t)))
    s.bake(rig, "rotation_euler", lambda t: (tip(t), mix(0.5 * math.sin(1.1 * t), 0, settle(t)), 0.35 + 2.35 * min(t, land) + 0.5 * out(ramp(t, land, land + 0.7)) - 2.35 * land))
    s.bake(t1, "rotation_euler", lambda t: -0.12 - 0.3 * math.sin(2 * t) * (1 - settle(t)) - 0.38 * settle(t), 2)
    s.bake(k1, "rotation_euler", lambda t: 0.15 + 0.35 * math.sin(2.4 * t + 1) * (1 - settle(t)) + 0.55 * settle(t), 2)
    # Terracotta walk outside a closed door. Light from the room narrows to nothing.
    tiles = material("Walkway tile", (0.62, 0.33, 0.22), 0.4, grain=0.35, grain_scale=9, mottled=0.13)
    n = tiles.node_tree
    for i in range(-7, 8):
        for j in range(-5, 9):
            box(s, (1.94, 1.94, 0.2), tiles, 0.035, loc=(i * 2 + 0.6, j * 2 - 0.2, -0.13 + 0.008 * wobble(i, j)))
    box(s, (40, 40, 0.1), material("Grout", (0.2, 0.12, 0.09), 0.9), loc=(0, 0, -0.13))
    wall = material("Pink wall", (0.46, 0.2, 0.17), 0.8, grain=0.5, grain_scale=9)
    wy = 5.2
    box(s, (12, 0.5, 14), wall, loc=(-8.2, wy, 7))
    box(s, (20, 0.5, 14), wall, loc=(11.8, wy, 7))
    box(s, (4, 0.5, 6), wall, loc=(-0.2, wy, 12.4))
    cream = material("Room wall", (0.75, 0.55, 0.38), 0.85, grain=0.2)
    box(s, (12, 0.3, 14), cream, loc=(0, wy + 8, 6))
    box(s, (0.3, 8, 14), cream, loc=(3.4, wy + 4.2, 6))
    box(s, (12, 8, 0.2), material("Room carpet", (0.3, 0.12, 0.09), 0.95), loc=(0, wy + 4.2, -0.05))
    panel = material("Coral door", (0.72, 0.08, 0.05), 0.35, coat=0.5)
    hinge = s.empty("Door hinge", loc=(-2.2, wy, 0))
    box(s, (4.0, 0.2, 9.4), panel, 0.04, parent=hinge, loc=(2.0, 0, 4.7))
    sphere(s, 0.17, brass, 3, parent=hinge, loc=(3.65, -0.28, 4.2))
    shut = lambda t: smooth(ramp(t, land + 0.35, land + 1.75))
    s.bake(hinge, "rotation_euler", lambda t: mix(1.25, 0.0, shut(t)), 2)
    room = s.light("AREA", (-0.2, wy + 5.5, 4.4), 900, (1, 0.66, 0.38), (3.4, 6), aim=(0.2, 0, 0.6), name="Room")
    room.visible_camera = False
    inner = s.light("POINT", (0.6, wy + 4, 7), 300, (1, 0.62, 0.32), 0.4)
    s.bake(room.data, "energy", lambda t: 900 * (1 - 0.98 * smooth(ramp(t, land + 1.25, land + 1.8))))
    sunlight = s.light("SUN", (0, 0, 9), 3.6, (1, 0.5, 0.24), 0.02, aim=(5, 5.5, 5.9))
    s.bake(sunlight.data, "energy", lambda t: mix(2.6, 0.5, smooth(ramp(t, land, land + 1.7))))
    s.light("AREA", (-3, -5, 6), 240, DUSK, 4, aim=(0, 0, 0))
    leaf = material("Leaf", (0.03, 0.08, 0.02), 0.6)
    palm(s, (-7.5, -5.5, -1), 6.0, leaf, leaf, 0.07, 8, 0.5).visible_camera = False
    dust(s, (0, 0, 3), (6, 5, 6), 160, 0.008, material("Mote", (1, 0.8, 0.5), 1, glow=PEACH, power=1.1))

    def eye(t):
        fall = (pick(0.5, 0.7), pick(-5.6, -4.6), z(min(t, land)) + 0.35)
        rest = pick((0.5, -3.2, 4.1), (0.9, -3.5, 2.9))
        return mix(fall, rest, smooth(ramp(t, land - 0.75, land + 0.7)))

    s.camera(eye, lambda t: mix((0.0, 0, z(t) + 0.0), pick((0.5, 0.35, 0), (0.55, 0.3, 0)), smooth(ramp(t, land - 0.5, land + 0.5))),
             lens=pick(50, 42), fstop=0.35, focus=lambda t: (0.15, 0, z(t)), shake=0.03)
    return s


def title():
    s = Shot("5 Wish you were here", 6.0, exposure=0.1, samples=84)
    s.sky.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.13, 1)
    s.sky.nodes["Background"].inputs[1].default_value = 0.7
    box(s, (22, 22, 0.2), caustic_tiles(s, 1.15), loc=(0, 0, -2.6))
    n = 90
    v = [(i / n * 16 - 8, j / n * 16 - 8, 0) for j in range(n + 1) for i in range(n + 1)]
    f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    water = mesh(s, v, f, pool_water(s), "Water", smooth_shade=True, loc=(0, 0, -0.03))
    water.visible_shadow = False
    glow_light = s.light("AREA", (0, 5, -2.1), 420, (0.22, 1, 0.9), 4, aim=(0, 0, -0.2))
    glow_light.visible_camera = glow_light.visible_transmission = glow_light.visible_glossy = False
    s.light("AREA", (-4, 5.5, 6.5), 620, (1, 0.6, 0.34), 1.6, aim=(0, 0, 0))
    s.light("AREA", (5, -4, 7), 170, (0.75, 0.72, 1), 3, aim=(0, 0, 0))
    # The card lands on the water, turns once and lets go of its ink.
    face = picture("Title picture", "films/textures/titlecard.png", rough=0.22, coat=0.5)
    rig = s.empty("Card")
    w, h = pick((3.3, 2.2), (3.9, 2.6))
    lay(s, w, h, face, "Title card", 0.05, parent=rig)
    lettering = material("Cream letters", (1.0, 0.84, 0.58), 0.35, coat=0.4, glow=(1, 0.8, 0.5), power=0.18)
    edge = material("Letter sides", (0.62, 0.05, 0.05), 0.4, coat=0.4)
    for body, face_font, y, size in (("Wish You", SERIF, 0.36, 0.98), ("Were Here", ITALIC, -0.46, 1.02)):
        k = w / 3.9
        deep = text(s, body, size * k, edge, font=face_font, extrude=0.05, bevel=0.006, parent=rig, loc=(0.02, y * k - 0.02, 0.075), rot=(0, 0, 0))
        front = text(s, body, size * k, lettering, font=face_font, extrude=0.012, bevel=0.003, parent=rig, loc=(0, y * k, 0.142), rot=(0, 0, 0))
        front.name, deep.name = body + " face", body + " sides"
    touch = 0.75
    s.bake(rig, "location", lambda t: (0.12 * wobble(t, 2, 0.4), 0.1 * wobble(t, 5, 0.4), 0.05 + 3.4 * (1 - ramp(t, 0, touch) ** 1.7) + 0.03 * math.sin(2.2 * t) * ramp(t, touch, 1.4) - 1.25 * smooth(ramp(t, 4.35, 6.1))))
    s.bake(rig, "rotation_euler", lambda t: (mix(0.5, 0, ramp(t, 0, touch)) + 0.03 * math.sin(1.9 * t) - 0.12 * smooth(ramp(t, 4.4, 6)), mix(-0.4, 0, ramp(t, 0, touch)) + 0.03 * math.sin(1.6 * t + 1), mix(-0.55, 0.05, out(ramp(t, 0, 2.4), 3)) + 0.05 * smooth(ramp(t, 3.6, 6))))
    for i in range(4):
        ring = torus(s, 1, 0.012, pool_water(s) if i == 9 else material("Ripple", (0.7, 1, 0.97), 0.02, glass=0.9, ior=1.33), sides=96, ring=8, name="Ripple", loc=(0, 0, 0))
        start = touch + i * 0.28

        def spread(t, start=start):
            k = ramp(t, start, start + 3.0)
            return (0.001,) * 3 if k <= 0 or k >= 1 else (1.2 + 5.2 * out(k, 2), 1.0 + 4.9 * out(k, 2), 5.5 * (1 - k))

        s.bake(ring, "scale", spread)
    s.camera(lambda t: mix(pick((0.35, -3.6, 8.2), (0.4, -3.4, 6.2)), pick((0, -1.1, 7.6), (0, -1.6, 5.9)), smooth(ramp(t, 0, 4.6))),
             lambda t: (0, 0.02, 0), lens=pick(43, 38), fstop=1.2, focus=(0, 0, 0.05), shake=0.02)
    return s


SHOTS = [postmark, string, paloma, key, title]
