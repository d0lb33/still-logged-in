"""Story 01 · The Last Showing. Projector, auditorium, marquee, kitchen."""
import math
import random

from kit import *

AMBER = (1.0, 0.52, 0.2)
CREAM = (1.0, 0.83, 0.58)
MOON = (0.32, 0.5, 0.85)


def spool(shot, radius, mat, film_mat, film_radius, name, **kw):
    """A pressed steel reel. Curve fills cut the windows out of the plate."""
    rig = shot.empty(name, **kw)
    for side in (-0.2, 0.2):
        d = bpy.data.curves.new("Plate", "CURVE")
        d.dimensions = "2D"
        d.fill_mode = "BOTH"
        d.extrude = 0.012
        d.bevel_depth = 0.012
        d.resolution_u = 16

        def ring(cx, cy, rx, ry, turn=0):
            s = d.splines.new("POLY")
            n = 64
            s.points.add(n - 1)
            for i, p in enumerate(s.points):
                a = 2 * math.pi * i / n
                x, y = rx * math.cos(a), ry * math.sin(a)
                p.co = (cx + x * math.cos(turn) - y * math.sin(turn), cy + x * math.sin(turn) + y * math.cos(turn), 0, 1)
            s.use_cyclic_u = True

        ring(0, 0, radius, radius)
        ring(0, 0, 0.1, 0.1)
        for i in range(5):
            a = 2 * math.pi * i / 5
            ring(0.6 * radius * math.cos(a), 0.6 * radius * math.sin(a), 0.19 * radius, 0.25 * radius, a)
        for i in range(5):
            a = 2 * math.pi * (i + 0.5) / 5
            ring(0.8 * radius * math.cos(a), 0.8 * radius * math.sin(a), 0.055 * radius, 0.055 * radius)
        d.materials.append(mat)
        shot.add(d, "Plate", parent=rig, loc=(0, side, 0), rot=(math.pi / 2, 0, 0))
        torus(shot, radius, 0.035, mat, parent=rig, loc=(0, side, 0), rot=(math.pi / 2, 0, 0))
    # The wound film catches a highlight on every layer.
    grooves = []
    n = 60
    for i in range(n + 1):
        r = 0.32 + (film_radius - 0.32) * i / n
        grooves += [(r, -0.17), (r + 0.003, -0.176)]
    rim = [(film_radius, -0.17), (film_radius, 0.17)]
    lathe(shot, grooves + rim + [(r, -z) for r, z in reversed(grooves)], film_mat, parent=rig, rot=(math.pi / 2, 0, 0))
    cylinder(shot, 0.32, 0.5, mat, bevel=0.03, parent=rig, rot=(math.pi / 2, 0, 0))
    return rig


def ribbon(shot, points, width, mat, n=260):
    pts = smooth_curve(points, n)
    v, uv, f = [], [], []
    run = 0
    for i, p in enumerate(pts):
        if i:
            run += (p - pts[i - 1]).length
        v += [(p.x, -width / 2, p.z), (p.x, width / 2, p.z)]
        uv += [(0, run / (width * 0.543)), (1, run / (width * 0.543))]
        if i:
            a = 2 * i
            f.append((a - 2, a - 1, a + 1, a))
    return mesh(shot, v, f, mat, "Film", uv=uv, smooth_shade=True)


def film_material(shot, speed):
    m = picture("Film stock", "films/textures/film.png", rough=0.16, coat=0.7)
    m["fx"], m["speed"] = "film", speed
    t = m.node_tree
    i = next(n for n in t.nodes if n.type == "TEX_IMAGE")
    i.extension = "REPEAT"
    b = t.nodes["Principled BSDF"]
    t.links.new(i.outputs[1], b.inputs["Alpha"])
    b.inputs["Transmission Weight"].default_value = 0.35
    uv = t.nodes.new("ShaderNodeTexCoord")
    add = t.nodes.new("ShaderNodeVectorMath")
    t.links.new(uv.outputs["UV"], add.inputs[0])
    t.links.new(add.outputs[0], i.inputs[0])
    shot.bake(add.inputs[1], "default_value", lambda s: (0, -speed * s, 0))
    return m


def projector():
    s = Shot("1 Projector", 5.5, world=(0.012, 0.016, 0.03), exposure=0.25, samples=72)
    enamel = material("Green enamel", (0.018, 0.028, 0.025), 0.32, 0.4, grain=0.45, grain_scale=34, mottled=0.12, coat=0.35)
    steel = material("Worn steel", (0.46, 0.41, 0.34), 0.3, 1, grain=0.1, grain_scale=70)
    dark = material("Blued steel", (0.07, 0.07, 0.08), 0.3, 1, mottled=0.12, grain_scale=30)
    brass = material("Brass", (0.75, 0.46, 0.17), 0.22, 1, mottled=0.1, grain_scale=22)
    acetate = material("Wound film", (0.02, 0.009, 0.006), 0.22, coat=0.6)
    rubber = material("Bakelite", (0.012, 0.01, 0.01), 0.3, coat=0.5)
    start = lambda t: smooth(ramp(t, 0.15, 1.7))
    spin = lambda t: (1.4 * max(0, t - 0.9) + 0.7 * min(t, 1.8) * start(t)) if t > 0.15 else 0
    feed = spool(s, 1.62, steel, acetate, 1.22, "Feed reel", loc=(-0.6, 0, 3.05))
    take = spool(s, 1.62, steel, acetate, 0.72, "Take-up reel", loc=(-0.35, 0, -3.0))
    s.bake(feed, "rotation_euler", lambda t: spin(t) * 1.6, 1)
    s.bake(take, "rotation_euler", lambda t: spin(t) * 2.3, 1)
    # Head, lamp house and pedestal.
    box(s, (2.0, 1.1, 2.5), enamel, 0.12, loc=(0, 0.95, 0))
    box(s, (2.7, 1.8, 2.1), enamel, 0.2, loc=(-2.4, 0.75, -0.05))
    box(s, (0.55, 0.5, 6.6), dark, 0.08, loc=(-0.5, 1.2, 0))
    box(s, (3.6, 1.6, 0.5), enamel, 0.1, loc=(-1, 0.8, -4.7))
    hot = glow("Lamp vents", (1, 0.36, 0.08), 0)
    s.bake(emission(hot), "default_value", lambda t: 26 * smooth(ramp(t, 1.3, 2.1)) * (1 + 0.12 * wobble(t, 4, 9)))
    for i in range(6):
        box(s, (0.13, 0.03, 1.15), hot, loc=(-3.2 + i * 0.29, -0.16, 0.05))
        box(s, (0.17, 0.1, 1.3), dark, 0.03, loc=(-3.055 + i * 0.29, -0.2, 0.05), rot=(0, 0, 0.5))
    cylinder(s, 0.32, 1.7, dark, bevel=0.05, loc=(-2.6, 0.75, 1.8))
    # The film path: sprockets, rollers and the gate.
    spots = [(-0.45, 1.05, 0.27), (0.42, 0.62, 0.2), (0.42, -0.62, 0.2), (-0.45, -1.1, 0.27)]
    for k, (x, z, r) in enumerate(spots):
        rig = s.empty("Sprocket", loc=(x, 0, z))
        cylinder(s, r, 0.5, steel, bevel=0.02, parent=rig, rot=(math.pi / 2, 0, 0))
        cylinder(s, r * 0.55, 0.64, brass, bevel=0.03, parent=rig, rot=(math.pi / 2, 0, 0))
        for i in range(12):
            a = 2 * math.pi * i / 12
            for y in (-0.21, 0.21):
                box(s, (0.05, 0.03, 0.05), steel, parent=rig, loc=(r * math.cos(a), y, r * math.sin(a)), rot=(0, -a, 0))
        cylinder(s, 0.035, 0.03, dark, parent=rig, loc=(r * 0.3, -0.335, 0), rot=(math.pi / 2, 0, 0))
        s.bake(rig, "rotation_euler", lambda t, d=1 if k % 3 else -1: d * spin(t) * 5, 1)
    strip = film_material(s, 9)
    path = [(-1.75, 0, 2.6), (-1.35, 0, 1.75), (-0.62, 0, 1.36), (-0.2, 0, 1.16), (0.2, 0, 1.2), (0.62, 0, 0.8),
            (0.66, 0, 0.55), (0.66, 0, 0.2), (0.66, 0, -0.2), (0.66, 0, -0.55), (0.62, 0, -0.82), (0.2, 0, -1.2),
            (-0.2, 0, -1.16), (-0.7, 0, -1.32), (-1.0, 0, -1.9), (-1.05, 0, -2.6)]
    ribbon(s, path, 0.44, strip)
    box(s, (0.09, 0.62, 0.95), brass, 0.03, loc=(0.78, 0.02, 0))
    for z in (0.42, -0.42):
        cylinder(s, 0.05, 0.08, steel, bevel=0.01, loc=(0.76, -0.33, z), rot=(math.pi / 2, 0, 0))
    # Knobs, a badge and an amp dial for texture in the macro frame.
    for x, z, r in ((-1.55, -0.72, 0.17), (-1.55, 0.72, 0.13), (-3.2, -0.85, 0.12), (0.2, 0, 0.16)):
        cylinder(s, r, 0.2, rubber, bevel=0.04, loc=(x, -0.2 if x < -1 else 0.32, z), rot=(math.pi / 2, 0, 0))
        cylinder(s, r * 0.5, 0.23, brass, bevel=0.02, loc=(x, -0.2 if x < -1 else 0.32, z), rot=(math.pi / 2, 0, 0))
    # Lens barrel. Its glass is the last thing in frame.
    cylinder(s, 0.44, 1.0, dark, bevel=0.05, loc=(1.35, 0, 0), rot=(0, math.pi / 2, 0))
    cylinder(s, 0.36, 0.9, brass, bevel=0.03, loc=(2.1, 0, 0), rot=(0, math.pi / 2, 0))
    for x in (1.7, 1.84, 2.48):
        torus(s, 0.385, 0.04, steel, loc=(x, 0, 0), rot=(0, math.pi / 2, 0))
    lens = glow("Lens", (1, 0.86, 0.62), 0)
    lit = lambda t: smooth(ramp(t, 1.85, 2.15)) * (0.86 + 0.14 * math.sin(t * 2 * math.pi * 12)) * (0.6 + 0.4 * smooth(ramp(t, 2.1, 2.9)))
    s.bake(emission(lens), "default_value", lambda t: 60 * lit(t))
    sphere(s, 0.3, lens, loc=(2.5, 0, 0), scale=(0.42, 1, 1))
    throw = beam("Beam", (1, 0.8, 0.52), 0, 1.15)
    s.bake(throw.node_tree.nodes["power"].inputs[1], "default_value", lambda t: 1.5 * lit(t))
    cone_beam(s, (2.4, 0, 0), (22, 0, 0.6), 0.28, 4.6, throw)
    cone_beam(s, (2.4, 0, 0), (22, 0, 0.6), 0.16, 2.6, throw)
    shine = s.light("SPOT", (2.5, 0, 0), 0, CREAM, 0.15, aim=(20, 0, 0.6), spot=30)
    s.bake(shine.data, "energy", lambda t: 5200 * lit(t))
    s.light("AREA", (0.4, -4.6, 6.8), 640, AMBER, 1.1, aim=(-0.4, 0, 0.8), name="Work lamp")
    s.light("AREA", (-7, 4.5, 4), 620, MOON, 3.5, aim=(-0.8, 0, 1), name="Window")
    s.light("AREA", (4.5, -7, -1.5), 170, (1, 0.6, 0.36), 2.5, aim=(0, 0, 0))
    dust(s, (3.5, -0.8, 0.5), (9, 3.5, 4.5), 640, 0.0085, material("Mote", (0.9, 0.75, 0.55), 1, glow=(1, 0.75, 0.45), power=0.5))
    wall = material("Plaster", (0.035, 0.028, 0.03), 0.8, grain=0.6, grain_scale=5)
    box(s, (40, 0.2, 24), wall, loc=(0, 5, 0))
    points = [(-3.0, -5.2, 4.9), (-1.4, -5.4, 3.2), (1.3, -5.0, 1.1), (4.6, -3.0, 0.25), (7.0, pick(-0.62, -0.85), 0.08)]
    goals = [(-0.7, 0, 3.2), (-0.4, 0, 1.7), (0.3, 0, 0.3), (1.9, 0, 0), (2.5, 0, 0)]
    route, look = smooth_curve(points, 200), smooth_curve(goals, 200)
    at = lambda t: int(199 * (0.55 * smooth(ramp(t, -0.6, 5.6)) + 0.45 * ramp(t, 0, 5.5)))
    s.camera(lambda t: route[at(t)], lambda t: look[at(t)], lens=pick(42, 32), fstop=0.2, shake=0.02)
    return s


SCREEN = (0, 21, 4.35)


def seat_data(s, velvet, iron, wood):
    """Build the source seat once. Every other seat shares its meshes."""
    back = box(s, (0.52, 0.11, 0.66), velvet, 0.05, loc=(0, 0, 0))
    subdivide(back, 1)
    shell = box(s, (0.55, 0.035, 0.7), wood, 0.015)
    pad = box(s, (0.5, 0.48, 0.12), velvet, 0.05, loc=(0, 0, 0))
    pad.data.transform(Matrix.Translation((0, -0.24, 0)))
    subdivide(pad, 1)
    arm = box(s, (0.07, 0.46, 0.05), wood, 0.02)
    side = box(s, (0.045, 0.4, 0.6), iron, 0.01)
    parts = dict(back=back, shell=shell, pad=pad, arm=arm, side=side)
    meshes = {k: o.data for k, o in parts.items()}
    for o in parts.values():
        bpy.data.objects.remove(o)
    return meshes


def house(name, begin, end):
    """One continuous performance, covered from three camera positions."""
    s = Shot(name, end - begin, world=(0.01, 0.006, 0.008), exposure=0.35, samples=72, offset=begin)
    velvet = material("Teal velvet", (0.014, 0.075, 0.08), 0.72, sheen=0.25, grain=0.3, grain_scale=80)
    iron = material("Cast iron", (0.03, 0.026, 0.024), 0.42, 0.8)
    wood = material("Walnut", (0.085, 0.03, 0.012), 0.33, coat=0.4, grain=0.1)
    gold = material("Gilt", (0.62, 0.34, 0.1), 0.33, 1, grain=0.3, grain_scale=22, mottled=0.14)
    red = material("Curtain", (0.36, 0.006, 0.01), 0.6, sheen=0.15)
    carpet = material("Carpet", (0.24, 0.006, 0.012), 0.95, sheen=0.1, grain=0.9, grain_scale=60)
    plaster = material("Oxblood wall", (0.085, 0.02, 0.018), 0.7, grain=0.3, grain_scale=9)
    floor = material("Dark boards", (0.02, 0.014, 0.012), 0.45, grain=0.2)
    # Screen, countdown and title.
    canvas = glow("Screen", (1, 0.8, 0.5), 0)
    fire = 8.7
    flick = lambda t: 0.92 + 0.08 * math.sin(t * 2 * math.pi * 12) + 0.05 * wobble(t, 6, 14)
    level = lambda t: 1.9 * smooth(ramp(t, 0.12, 0.32)) * flick(t)
    burn_screen(s, canvas, level, fire)
    x, y, z = SCREEN
    card(s, 9.4, 5.3, canvas, "Screen", loc=(x, y, z))
    ink = glow("Print black", (0, 0, 0), 0)

    def flash(o, a, b):
        s.bake(o, "hide_render", lambda t: not (a <= t < b))

    leader = []
    for r in (1.75, 2.0):
        leader.append(torus(s, r, 0.028, ink, loc=(x, y - 0.05, z), rot=(math.pi / 2, 0, 0)))
    leader.append(box(s, (9.4, 0.02, 0.03), ink, loc=(x, y - 0.05, z)))
    leader.append(box(s, (0.03, 0.02, 5.3), ink, loc=(x, y - 0.05, z)))
    for o in leader:
        flash(o, 0, 2.16)
    for i, n in enumerate("321"):
        flash(text(s, n, 3.7, ink, loc=(x, y - 0.06, z - 0.12)), 0.12 + i * 0.68, 0.12 + (i + 1) * 0.68)
    hand = box(s, (0.05, 0.02, 2.4), ink, name="Sweep")
    hand.data.transform(Matrix.Translation((0, 0, 1.2)))
    hand.location = (x, y - 0.055, z)
    s.bake(hand, "rotation_euler", lambda t: 2 * math.pi * (((t - 0.12) / 0.68) % 1), 1)
    flash(hand, 0, 2.16)
    title = [
        text(s, "The Last", 1.72, ink, loc=(x, y - 0.06, z + 0.82), spacing=0.97),
        text(s, "Showing", 1.95, ink, font=ITALIC, loc=(x, y - 0.06, z - 0.86), spacing=0.97),
    ]
    for o in title:
        flash(o, 5.5, fire + 0.62)
    # Proscenium, stage and curtains.
    for k, (w, d) in enumerate(((6.3, 0), (6.75, -0.45), (7.25, -0.9))):
        for sx in (-1, 1):
            box(s, (0.42, 0.42, 9.4), gold if k != 1 else plaster, 0.06, loc=(sx * w, y - 0.7 + d, 4.4))
        box(s, (2 * w + 0.4, 0.42, 0.42), gold if k != 1 else plaster, 0.06, loc=(0, y - 0.7 + d, 8.7 + k * 0.42))
    for i in range(9):
        a = math.radians(-60 + i * 15)
        fin = box(s, (0.12, 0.2, 1.5), gold, 0.03, loc=(1.1 * math.sin(a), y - 1.7, 8.95 + 1.1 * math.cos(a)), rot=(0, a, 0))
        fin.name = "Fan"
    for sx in (-1, 1):
        drape(s, sx * 5.55, y - 0.35, 1.7, 8.2, 0.7, red, sx)
    drape(s, 0, y - 0.5, 12.4, 1.35, 7.35, red, 1)
    box(s, (13, 2.6, 0.9), wood, 0.05, loc=(0, y - 0.9, 0.45))
    foot = glow("Footlights", AMBER, 5)
    # Side walls, sconces and ceiling ribs.
    for sx in (-1, 1):
        box(s, (0.3, 34, 11), plaster, loc=(sx * 8.6, 8, 5))
        for k in range(5):
            yy = 2.5 + k * 3.9
            box(s, (0.34, 0.8, 9.8), wood, 0.05, loc=(sx * 8.4, yy + 1.95, 4.9))
            lamp = lathe(s, [(0.05, -0.5), (0.2, -0.2), (0.3, 0.3)], glow("Sconce", AMBER, 7), loc=(sx * 8.25, yy, 3.7))
            for j in range(5):
                box(s, (0.05, 0.08, 1.4 - 0.2 * abs(j - 2)), gold, 0.015, loc=(sx * 8.18, yy - 0.3 + 0.15 * j, 3.3))
            L = s.light("POINT", (sx * 7.9, yy, 4.2), 62, AMBER, 0.12)
            s.bake(L.data, "energy", lambda t: 62 * (1 - 0.62 * smooth(ramp(t, 0.1, 1.2))) * (1 - smooth(ramp(t, fire + 0.4, fire + 0.9))))
    for k in range(8):
        box(s, (17, 0.35, 0.5), wood, 0.05, loc=(0, 1 + k * 2.7, 10.1))
    box(s, (18, 34, 0.3), plaster, loc=(0, 8, 10.6))
    box(s, (18, 34, 0.1), floor, loc=(0, 8, -0.05))
    box(s, (1.55, 26, 0.03), carpet, loc=(0, 6.5, 0.02))
    # The crowd has already risen. Its seats fold in a wave toward the screen.
    # B14 stays down for the usherette, who never got to sit in it.
    parts = seat_data(s, velvet, iron, wood)
    rows = 13
    for row in range(rows):
        yy = 2.2 + row * 1.16
        for side in (-1, 1):
            for col in range(9):
                xx = side * (1.12 + col * 0.6)
                keep = row == rows - 2 and side == 1 and col == 5
                rig = s.empty("B14" if keep else "Seat", loc=(xx, yy + 0.02 * col * col * 0.2, 0))
                s.add(parts["back"], parent=rig, loc=(0, 0, 0.84), rot=(0.16, 0, 0)).scale = (1, 1, 1)
                s.add(parts["shell"], parent=rig, loc=(0, -0.075, 0.82), rot=(0.16, 0, 0))
                s.add(parts["arm"], parent=rig, loc=(0.3, 0.2, 0.67))
                s.add(parts["side"], parent=rig, loc=(0.3, 0.16, 0.34))
                pad = s.add(parts["pad"], parent=rig, loc=(0, 0.08, 0.47), rot=(0, 0, math.pi))
                when = 2.55 + (rows - row) * 0.15 + 0.05 * abs(col - 3) + 0.05 * wobble(row * 3.1 + col, side)
                if not keep:

                    def fold(t, when=when):
                        k = t - when
                        if k <= 0:
                            return 0.0
                        return -1.28 * (1 - math.exp(-9 * k) * math.cos(17 * k))

                    s.bake(pad, "rotation_euler", fold, 0)
    s.light("SPOT", (4.6, 15.6, 9.5), 9000, CREAM, 0.1, aim=(1.12 + 5 * 0.6, 2.2 + 11 * 1.16 + 0.2, 0.5), spot=9, blend=0.9)
    # Beam and dust over the seats.
    throw = beam("Beam", (1, 0.84, 0.62), 0, 0.62)
    s.bake(throw.node_tree.nodes["power"].inputs[1], "default_value",
           lambda t: 0.05 * smooth(ramp(t, 0.05, 0.3)) * flick(t) * (1 - smooth(ramp(t, fire + 0.55, fire + 0.72))))
    cone_beam(s, (0, -6, 7.2), (0, y, z), 0.1, 4.1, throw)
    fill = s.light("AREA", (x, y - 0.4, z), 0, CREAM, (9, 5), aim=(0, 0, 1.5))
    s.bake(fill.data, "energy", lambda t: 330 * level(t) / 1.9 * (1 - smooth(ramp(t, fire + 0.35, fire + 0.75))))
    dust(s, (0, 6, 5), (6, 16, 4), 420, 0.0042, material("Mote", (1, 0.9, 0.7), 1, glow=CREAM, power=0.4), drift=(0.05, -0.03, 0.02))
    if begin == 0:
        s.camera(lambda t: mix((0.6, -4.6, 6.1), (0.1, -1.6, 4.9), t / 2.3), lambda t: (0, 21, pick(4.0, 3.7)),
                 lens=pick(34, 29), fstop=1.6, focus=(0, 16, 3), shake=0.03)
    elif begin < 4:
        # From the stage, looking back at the booth.
        booth = glow("Booth port", CREAM, 40)
        box(s, (0.5, 0.05, 0.34), booth, loc=(0, -6.4, 7.2))
        box(s, (18, 0.3, 11), plaster, loc=(0, -6.7, 5))
        key = s.light("AREA", (0, 19.6, 4.6), 0, CREAM, (8, 4), aim=(0, 8, 0.4))
        s.bake(key.data, "energy", lambda t: mix(230, 26, smooth(ramp(t, begin + 1.1, end - 0.5))) * flick(t))
        key.visible_camera = False
        s.camera(lambda t: mix(pick((2.3, 18.9, 1.75), (1.2, 19.0, 1.7)), pick((4.3, 18.5, 2.75), (3.6, 18.5, 2.7)), smooth(ramp(t, begin - 0.4, end))),
                 lambda t: mix(pick((1.9, 6, 2.2), (0.8, 6, 1.9)), (4.12, 14.7, 0.66), smooth(ramp(t, begin + 0.7, end - 0.5))),
                 lens=lambda t: mix(pick(30, 25), pick(44, 40), smooth(ramp(t, begin + 0.8, end))), fstop=1.5,
                 focus=lambda t: mix((1.9, 11, 0.7), (4.12, 14.7, 0.6), smooth(ramp(t, begin + 0.7, end - 0.8))), shake=0.02)
    else:
        s.camera(lambda t: mix((0, 5.0, 2.3), (0, 9.2, 2.35), ramp(t, begin, end)), lambda t: (0, 21, pick(4.75, 4.1)),
                 lens=pick(40, 32), fstop=1.8, focus=(0, 21, 4), shake=0.03)
    return s


def countdown():
    return house("2 Countdown", 0, 2.3)


def seats():
    return house("3 Empty seats", 2.3, 5.7)


def title():
    return house("4 Title", 5.45, 9.65)


def drape(s, x, y, w, h, z0, mat, flow):
    """Hanging velvet. Folds tighten near the hem and breathe a little."""
    nx, nz = int(max(60, w * 40)), 24
    v, f = [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            u, k = i / nx, j / nz
            xx = x + (u - 0.5) * w * (0.92 + 0.08 * k)
            d = 0.13 * math.sin(u * w * 13.5 + 0.7 * math.sin(k * 3 + u * 9)) * (1.25 - 0.4 * k)
            v.append((xx, y + d, z0 + k * h))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            f.append((a, a + 1, a + nx + 2, a + nx + 1))
    return mesh(s, v, f, mat, "Curtain", smooth_shade=True)


def burn_screen(s, m, level, start):
    """The print stops in the gate. A bright bubble eats through the frame."""
    m["fx"] = "burn"
    t = m.node_tree
    e = next(n for n in t.nodes if n.type == "EMISSION")
    uv = t.nodes.new("ShaderNodeTexCoord")
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 3.6
    n.inputs["Detail"].default_value = 8
    t.links.new(uv.outputs["UV"], n.inputs["Vector"])
    d = t.nodes.new("ShaderNodeVectorMath")
    d.operation = "DISTANCE"
    d.inputs[1].default_value = (0.56, 0.42, 0)
    t.links.new(uv.outputs["UV"], d.inputs[0])
    mixer = t.nodes.new("ShaderNodeMath")
    mixer.operation = "MULTIPLY_ADD"
    mixer.inputs[1].default_value = 0.55
    t.links.new(n.outputs[0], mixer.inputs[0])
    t.links.new(d.outputs["Value"], mixer.inputs[2])
    front = t.nodes.new("ShaderNodeMath")
    front.operation = "SUBTRACT"
    front.name = "burn"
    t.links.new(mixer.outputs[0], front.inputs[0])
    s.bake(front.inputs[1], "default_value", lambda k: 0.12 + 1.25 * ramp(k, start, start + 0.62) ** 1.5)
    r = t.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = 0.42
    r.color_ramp.elements[0].color = (0.004, 0.002, 0.001, 1)
    r.color_ramp.elements[1].position = 0.60
    r.color_ramp.elements[1].color = (1, 0.9, 0.72, 1)
    for pos, col in ((0.47, (1.6, 0.9, 0.25, 1)), (0.5, (0.5, 0.09, 0.01, 1)), (0.54, (0.12, 0.03, 0.01, 1))):
        r.color_ramp.elements.new(pos).color = col
    shift = t.nodes.new("ShaderNodeMath")
    shift.inputs[1].default_value = 0.5
    t.links.new(front.outputs[0], shift.inputs[0])
    t.links.new(shift.outputs[0], r.inputs[0])
    t.links.new(r.outputs[0], e.inputs[0])
    s.bake(e.inputs[1], "default_value", lambda k: level(k) * (1 - smooth(ramp(k, start + 0.55, start + 0.8))))


def marquee():
    s = Shot("5 Marquee", 5.6, world=(0.006, 0.016, 0.04), strength=0.6, exposure=0.2, samples=72)
    concrete = material("Wet concrete", (0.11, 0.075, 0.055), 0.38, grain=0.5, grain_scale=12, mottled=0.2)
    trim = material("Bronze trim", (0.32, 0.16, 0.07), 0.3, 1, mottled=0.15, grain_scale=18)
    door = material("Lacquer red", (0.28, 0.008, 0.008), 0.18, coat=1)
    warm = picture("Lobby", "assets/house.png", power=0.01)
    street = wet_street()
    # Banks go dark one at a time. The name is the last thing left alight.
    bulbs_out = lambda k: 2.35 + k * 0.1
    panel_out, name_out = 3.45, 4.35
    dying = lambda t, off: 0 if t > off + 0.3 else 1 if t < off else (0.7 if int((t - off) * 24) % 3 == 0 else 0.08)
    red = glow("Red neon", (1, 0.006, 0.004), 0)
    s.bake(emission(red), "default_value", lambda t: 4.6 * dying(t, name_out) * (1 + 0.06 * wobble(t, 2, 12)))
    line = glow("Red border", (1, 0.008, 0.004), 0)
    s.bake(emission(line), "default_value", lambda t: 3.2 * dying(t, panel_out + 0.35))
    panel = glow("Letter board", (1, 0.82, 0.52), 0)
    s.bake(emission(panel), "default_value", lambda t: 0.85 * dying(t, panel_out))
    s.bake(emission(warm), "default_value", lambda t: 2.6 * (1 - smooth(ramp(t, 2.0, 2.6))))
    ink = material("Letters", (0.01, 0.008, 0.008), 0.5)
    # Facade and stepped tower.
    box(s, (13, 3, 6.2), concrete, 0.08, loc=(0, 2.4, 3.1))
    for w, h in ((8.4, 8.0), (5.6, 9.2), (3.0, 11.2)):
        box(s, (w, 2.6 + h * 0.03, h), concrete, 0.12, loc=(0, 2.3, h / 2))
    for i in range(7):
        k = abs(i - 3)
        box(s, (0.2, 0.6, 5.2 - k * 0.75), trim, 0.05, loc=((i - 3) * 0.4, 0.85, 9.8 - k * 0.55))
    for sx in (-1, 1):
        for j in range(4):
            box(s, (0.28, 0.4, 6.4 - j * 0.3), trim, 0.05, loc=(sx * (4.3 + j * 0.55), 0.8, 3.3))
        tube(s, [(sx * 1.55, 0.6, 7.2), (sx * 1.55, 0.6, 11.0)], 0.035, line, smooth_path=False)
        tube(s, [(sx * 2.85, 0.6, 6.4), (sx * 2.85, 0.6, 9.0)], 0.035, line, smooth_path=False)
    # Canopy.
    z = 4.35
    box(s, (9.0, 3.6, 1.45), trim, 0.18, loc=(0, -0.9, z))
    box(s, (8.3, 0.06, 1.0), panel, loc=(0, -2.72, z - 0.02))
    text(s, "FINAL  SHOW", 0.86, ink, font=SANS, extrude=0.012, loc=(0, -2.78, z - 0.02), spacing=1.12)
    for dz in (0.62, -0.62):
        tube(s, [(-4.45, -1.2, z + dz), (-4.45, -2.8, z + dz), (4.45, -2.8, z + dz), (4.45, -1.2, z + dz)], 0.032, line, smooth_path=False)
    for w, zz in ((8.0, 5.25), (7.2, 5.5)):
        box(s, (w, 2.2, 0.26), trim, 0.08, loc=(0, -1.2, zz))
    neon(s, "THE MARLOW", 1.28, red, 0.034, loc=(0, -2.35, 6.32), spacing=1.1)
    back = neon(s, "THE MARLOW", 1.28, material("Sign can", (0.1, 0.012, 0.01), 0.3, 0.5), 0.05, loc=(0, -2.24, 6.32), spacing=1.1)
    back.data.fill_mode = "BOTH"
    back.data.extrude = 0.05
    tube(s, [(-3.9, -2.3, 5.68), (3.9, -2.3, 5.68)], 0.028, line, smooth_path=False)
    # Soffit bulbs in five chasing banks.
    for row in range(5):
        m = glow("Bulbs " + str(row), (1, 0.55, 0.18), 0)
        chase = lambda t, row=row: (9 if (int(t * 7) + row) % 3 else 3.5) * dying(t, bulbs_out(row))
        s.bake(emission(m), "default_value", chase)
        rng = random.Random(row)
        pts = [(-4.1 + i * 0.41, -2.5 + row * 0.62, z - 0.78) for i in range(21)]
        cloud(s, pts, lambda p, i: octa(p, 0.062), m, "Bulbs")
        L = s.light("AREA", (0, -2.5 + row * 0.62, z - 0.9), 0, (1, 0.56, 0.22), (8, 0.4), aim=(0, -2.5 + row * 0.62, 0))
        s.bake(L.data, "energy", lambda t, row=row: 20 * dying(t, bulbs_out(row)))
    # Doors.
    for i in range(6):
        x = -2.75 + i * 1.1
        box(s, (1.02, 0.12, 2.7), door, 0.03, loc=(x, 0.72, 1.42))
        card(s, 0.62, 1.7, warm, "Lobby", loc=(x, 0.63, 1.72))
        for zz in (1.3, 1.95):
            box(s, (0.66, 0.05, 0.05), trim, loc=(x, 0.6, zz))
        cylinder(s, 0.025, 0.7, trim, loc=(x + (0.36 if i % 2 == 0 else -0.36), 0.58, 1.35))
    for sx in (-1, 1):
        box(s, (0.9, 0.08, 1.7), trim, 0.03, loc=(sx * 4.05, 0.62, 1.8))
        box(s, (0.74, 0.03, 1.5), picture("Poster", "films/textures/titlecard.png" if sx > 0 else "films/textures/film.png", power=0), loc=(sx * 4.05, 0.56, 1.8))
    # Neighbours, curb and the wet road.
    block = material("Brick in the dark", (0.03, 0.024, 0.024), 0.55, grain=0.7, grain_scale=9)
    box(s, (12, 6, 9), block, loc=(-13.2, 3, 4.5))
    box(s, (12, 6, 7.4), block, loc=(13.4, 3.4, 3.7))
    pane = glow("Upstairs window", (1, 0.55, 0.22), 1.3)
    for x, zz in ((-9.4, 5.6), (10.6, 4.2)):
        box(s, (0.8, 0.05, 1.1), pane, loc=(x, 0.0 if x < 0 else 0.38, zz))
    box(s, (60, 5, 0.16), concrete, 0.04, loc=(0, 0.0, 0.0))
    sheet = mesh(s, [(-40, -40, 0), (40, -40, 0), (40, 0, 0), (-40, 0, 0)], [(0, 1, 2, 3)], street, "Road")
    # Rain near the lens, over the road and behind the sign.
    wet = material("Rain", (0.75, 0.85, 1), 0.15, glow=(0.5, 0.68, 1), power=0.05, alpha=0.42)
    rain(s, ((-7, 7), (-7, 0)), 13, 5200, 10, wet, 0.42, 0.0034, seed=2)
    rain(s, ((-2.6, 2.6), (-11.5, -8)), 7, 420, 11, wet, 0.4, 0.0017, seed=5)
    splashes(s, wet)
    s.fog(0.012, (0.75, 0.82, 1), (50, 34, 22), (0, -4, 10), 0.35)
    storm = s.light("AREA", (-14, -10, 15), 420, MOON, 9, aim=(0, 0, 3), name="Sky")
    flash = lambda t: max(math.exp(-((t - a) / w) ** 2) * k for a, w, k in ((4.93, 0.035, 1), (5.06, 0.05, 0.55), (5.2, 0.12, 0.3)))
    s.bake(storm.data, "energy", lambda t: 420 + 15000 * flash(t))
    s.bake(s.sky.nodes["Background"].inputs[1], "default_value", lambda t: 0.6 + 9 * flash(t))
    s.light("AREA", (12, 14, 12), 800, (0.25, 0.42, 0.8), 6, aim=(0, 0, 8), name="Sea light")
    s.camera(lambda t: mix(pick((0.7, -12.2, 0.32), (-3.4, -11.6, 0.42)), pick((0.1, -13.6, 1.5), (-1.7, -13.4, 1.0)), smooth(ramp(t, -0.5, 5.4))),
             lambda t: mix(pick((0, 0, 3.0), (-0.6, 0, 3.1)), pick((0, 0, 4.7), (0, 0, 3.7)), smooth(ramp(t, 0, 4.4))),
             lens=pick(33, 27), fstop=1.1, focus=(0, -2.7, 5), shake=0.025)
    return s


def wet_street():
    m = material("Wet road", (0.012, 0.013, 0.016), 0.2)
    m["fx"] = "road"
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    co = t.nodes.new("ShaderNodeTexCoord")
    puddle = t.nodes.new("ShaderNodeTexNoise")
    puddle.inputs["Scale"].default_value = 0.42
    puddle.inputs["Detail"].default_value = 4
    t.links.new(co.outputs["Object"], puddle.inputs["Vector"])
    r = t.nodes.new("ShaderNodeMapRange")
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = 0.44, 0.56
    r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = 0.035, 0.3
    t.links.new(puddle.outputs[0], r.inputs["Value"])
    t.links.new(r.outputs[0], b.inputs["Roughness"])
    fine = t.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 34
    fine.inputs["Detail"].default_value = 6
    t.links.new(co.outputs["Object"], fine.inputs["Vector"])
    bump = t.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.02
    strength = t.nodes.new("ShaderNodeMapRange")
    strength.inputs["From Min"].default_value, strength.inputs["From Max"].default_value = 0.44, 0.56
    strength.inputs["To Min"].default_value, strength.inputs["To Max"].default_value = 0.05, 0.5
    t.links.new(puddle.outputs[0], strength.inputs["Value"])
    t.links.new(strength.outputs[0], bump.inputs["Strength"])
    t.links.new(fine.outputs[0], bump.inputs["Height"])
    t.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def splashes(s, mat, count=130, area=((-5, 5), (-11, -2)), z=0.012, size=0.085):
    rng = random.Random(12)
    for i in range(count):
        o = torus(s, 1, 0.07, mat, sides=20, ring=4, name="Splash", loc=(rng.uniform(*area[0]), rng.uniform(*area[1]), z))
        phase, life = rng.random() * 0.6, 0.24 + rng.random() * 0.2
        big = size * (0.5 + rng.random())

        def grow(t, phase=phase, life=life, big=big):
            k = ((t + phase) % 0.62) / life
            return (0.0001,) * 3 if k > 1 else (big * out(k), big * out(k), big * (1 - k) * 0.7)

        s.bake(o, "scale", grow)


def kitchen():
    s = Shot("6 Kitchen", 7.2, world=(0.006, 0.01, 0.022), exposure=0.45, samples=80)
    stone = material("Counter", (0.17, 0.1, 0.06), 0.27, coat=0.25, grain=0.25, grain_scale=14, mottled=0.13)
    enamel = material("Blue bowl", (0.03, 0.075, 0.12), 0.2, coat=0.8, mottled=0.08, grain_scale=20)
    tin = material("Tin", (0.55, 0.53, 0.5), 0.22, 1, grain=0.1, mottled=0.1)
    paper_label = material("Label", (0.05, 0.14, 0.17), 0.5, grain=0.1)
    tape = material("Masking tape", (0.72, 0.58, 0.36), 0.8, grain=0.4, grain_scale=60)
    glassy = material("Phone body", (0.008, 0.008, 0.01), 0.07, 0.4, coat=1)
    frame = material("Window frame", (0.05, 0.04, 0.036), 0.5, grain=0.2)
    brass = material("Brass", (0.72, 0.45, 0.17), 0.24, 1, mottled=0.1)
    fur = material("Fur", (0.0035, 0.0032, 0.004), 0.75, sheen=0.35)
    buzz = [(1.25, 1.75), (2.15, 2.65), (3.05, 3.55), (4.6, 5.1), (5.5, 6.0)]
    shake = lambda t: max((math.sin(math.pi * ramp(t, a, b)) ** 0.4 for a, b in buzz if a < t < b), default=0)
    # Units are decimetres.
    box(s, (60, 13, 1), stone, 0.12, loc=(0, 2.5, -0.5))
    box(s, (60, 0.6, 8), frame, loc=(0, 9.3, -0.5))
    # The phone leans on the cat food tin, the way Maya left it.
    rig = s.empty("Phone", loc=(0, 0, 0.0))
    lean = s.empty("Lean", parent=rig, rot=(-0.34, 0, 0.0))
    box(s, (0.76, 0.085, 1.58), glassy, 0.075, 5, parent=lean, loc=(0, 0, 0.79))
    lit = picture("Lock screen", "films/textures/lock.png", rough=0.08, power=1)
    lit.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0, 0, 0, 1)
    link = next(l for l in lit.node_tree.links if l.to_socket.name == "Base Color")
    lit.node_tree.links.remove(link)
    wake = lambda t: smooth(ramp(t, 1.22, 1.42)) * (0.86 + 0.14 * shake(t))
    s.bake(emission(lit), "default_value", lambda t: 2.5 * wake(t))
    card(s, 0.68, 1.44, lit, "Lock screen", parent=lean, loc=(0, -0.045, 0.79))
    s.bake(rig, "location", lambda t: (0.012 * shake(t) * math.sin(t * 2 * math.pi * 11.3) + 0.03 * sum(ramp(t, a, b) for a, b in buzz) * 0.4, 0, 0.004 * shake(t)))
    s.bake(rig, "rotation_euler", lambda t: 0.09 + 0.013 * shake(t) * math.sin(t * 2 * math.pi * 10.1), 2)
    spill = s.light("AREA", (0.0, -0.18, 0.86), 0, (0.72, 0.62, 1), (0.7, 1.4), aim=(0, -4, 0.1))
    s.bake(spill.data, "energy", lambda t: 13 * wake(t))
    can = s.empty("Cat food", loc=(0.42, 0.98, 0))
    lathe(s, [(0, 0.02), (0.55, 0.02), (0.58, 0.06), (0.55, 0.1), (0.55, 0.86), (0.58, 0.9), (0.57, 0.95), (0.52, 0.95), (0.51, 0.9), (0, 0.9)], tin, parent=can)
    cylinder(s, 0.556, 0.64, paper_label, parent=can, loc=(0, 0, 0.48), caps=False)
    strip = cylinder(s, 0.562, 0.19, tape, parent=can, loc=(0, 0, 0.6), caps=False)
    s.bake(can, "rotation_euler", lambda t: 0.018 * shake(t) * math.sin(t * 2 * math.pi * 9.2), 1)
    lathe(s, [(0, 0.1), (0.7, 0.1), (0.86, 0.5), (0.95, 0.5), (0.9, 0.42), (0.78, 0.0), (0, 0.0)], enamel, loc=(-1.75, 0.9, 0))
    water = material("Water", (0.9, 0.95, 1), 0.02, glass=1, ior=1.33)
    dish = lathe(s, [(0, 0.36), (0.8, 0.36)], water, loc=(-1.75, 0.9, 0))
    # Keys, a wooden spoon jar and a cold desk lamp.
    for i, a in enumerate((0.3, 0.75, 1.15)):
        k = s.empty("Key", loc=(-0.95 + 0.05 * i, -0.5 - 0.05 * i, 0.03 + 0.02 * i), rot=(0, 0, a))
        torus(s, 0.1, 0.022, brass, parent=k, sides=28, ring=8)
        box(s, (0.36, 0.045, 0.025), brass, 0.008, parent=k, loc=(0.27, 0, 0))
        for j in range(3):
            box(s, (0.03, 0.05 + 0.015 * j, 0.022), brass, parent=k, loc=(0.32 + 0.05 * j, 0.035, 0))
    torus(s, 0.14, 0.012, tin, loc=(-1.02, -0.56, 0.05), rot=(0.2, 0.1, 0))
    lathe(s, [(0, 0), (0.42, 0), (0.46, 0.1), (0.46, 1.1), (0.42, 1.1), (0.42, 0.1), (0, 0.1)], enamel, loc=(3.2, 2.6, 0))
    for i in range(4):
        cylinder(s, 0.045, 1.9, material("Spoon", (0.3, 0.16, 0.07), 0.6), loc=(3.1 + i * 0.09, 2.6, 1.2), rot=(0.1 * (i - 1), 0.12 * (i - 1.5), 0))
    # Window, running drops and out-of-focus street lights.
    for x in (-7, -0.6, 5.8):
        box(s, (0.32, 0.4, 11), frame, 0.04, loc=(x, 8.9, 6.6))
    for z in (1.5, 7.2):
        box(s, (26, 0.4, 0.34), frame, 0.04, loc=(0, 8.9, z))
    box(s, (40, 0.4, 7), frame, loc=(0, 8.95, -2))
    pane = material("Glass", (1, 1, 1), 0.0, glass=1, ior=1.02)
    drop = material("Drop", (1, 1, 1), 0.0, glass=1, ior=1.33)
    rng = random.Random(8)
    pts = [(rng.uniform(-9, 9), 8.7, rng.uniform(1.5, 12)) for _ in range(520)]

    def bead(p, i):
        r = 0.03 + 0.09 * rng.random() ** 3
        return octa(p, r)

    beads = cloud(s, pts, bead, drop, "Drops")
    subdivide(beads, 2)
    for i in range(16):
        r = 0.07 + 0.05 * rng.random()
        o = sphere(s, r, drop, 2, loc=(0, 0, 0), scale=(1, 0.5, 1.7))
        x0, z0, sp, ph = rng.uniform(-6, 7), rng.uniform(6, 14), rng.uniform(0.6, 1.8), rng.random() * 9
        s.bake(o, "location", lambda t, x0=x0, z0=z0, sp=sp, ph=ph: (x0 + 0.12 * wobble(t, ph, 1.4), 8.66, z0 - sp * t - 0.6 * wobble(t, ph + 4, 1.1)))
    for i in range(34):
        col = rng.choice([(1, 0.5, 0.14), (1, 0.42, 0.1), (1, 0.66, 0.3), (0.35, 0.6, 1), (1, 0.08, 0.05)])
        sphere(s, 0.5 + rng.random() * 0.5, glow("Street", col, rng.uniform(4, 13)), 2,
               loc=(rng.uniform(-42, 42), 90 + rng.random() * 40, rng.uniform(1, 26) if i % 4 else rng.uniform(-3, 4)))
    # Olive. Mostly a shape, until the phone lights her eyes.
    cat = s.empty("Olive", loc=pick((1.32, 3.3, 0), (2.15, 2.9, 0)), scale=pick(0.92, 1.0))
    olive(s, cat, fur, lambda t: smooth(ramp(t, 2.32, 2.62)) * (1 - math.exp(-((t - 4.05) / 0.07) ** 2)))
    s.light("AREA", (-9, 7.8, 9), 620, MOON, 4, aim=(0, 0.5, 0), name="Moon")
    s.light("AREA", (6, 8.4, 7), 330, (1, 0.5, 0.2), 1.6, aim=(1, 2, 0.8), name="Street light")
    s.light("AREA", (4.5, -6, 5), 9, (0.5, 0.6, 1), 4, aim=(0, 0, 0.5))
    face = (0.0 + 0.04, 0.2, 0.78)
    a, b = pick((-0.75, -5.6, 1.5), (-1.7, -6.4, 1.5)), pick((0.0, -2.7, 1.45), (-0.15, -4.0, 1.5))

    def where(t):
        p = mix(a, b, smooth(ramp(t, 0.3, 5.2)))
        k = ramp(t, 5.55, 7.15) ** 3
        return mix(p, (0.115, -0.62, 1.02), k)

    s.camera(where, lambda t: mix(pick((0.35, 0.6, 1.25), (0.55, 0.6, 1.25)), (0.045, 0.26, 0.79), smooth(ramp(t, 4.7, 6.8))),
             lens=pick(52, 44), fstop=0.36, focus=lambda t: mix(mix((0, 0.1, 0.8), (1.3, 2.9, 1.9), smooth(ramp(t, 2.3, 2.7)) * (1 - smooth(ramp(t, 3.7, 4.4)))), (0.02, 0.2, 0.8), 0), shake=0.012)
    return s


def olive(s, rig, fur, open_eyes):
    lathe(s, [(0, 0), (0.72, 0), (0.86, 0.3), (0.82, 0.8), (0.6, 1.35), (0.42, 1.62), (0, 1.75)], fur, parent=rig, scale=(1, 1.1, 1))
    head = s.empty("Head", parent=rig, loc=(0, -0.18, 1.98), rot=(0.12, 0, -0.18))
    sphere(s, 0.46, fur, 4, parent=head, scale=(1.05, 0.95, 0.9))
    sphere(s, 0.2, fur, 3, parent=head, loc=(0, -0.37, -0.14), scale=(1.15, 0.8, 0.75))
    for sx in (-1, 1):
        ear = cylinder(s, 0.2, 0.42, fur, top=0.015, sides=24, parent=head, loc=(sx * 0.3, 0.02, 0.45), rot=(0.12, sx * 0.3, 0))
        ear.scale = (1, 0.5, 1)
        for paw in (0,):
            sphere(s, 0.17, fur, 3, parent=rig, loc=(sx * 0.24, -0.86, 0.1), scale=(1, 1.4, 0.7))
        cylinder(s, 0.15, 1.1, fur, parent=rig, loc=(sx * 0.24, -0.66, 0.6), rot=(-0.16, 0, 0))
        iris = material("Iris", (0.75, 0.46, 0.03), 0.1, coat=1, glow=(1, 0.55, 0.04), power=0)
        s.bake(emission(iris), "default_value", lambda t: 0.5 * smooth(ramp(t, 2.3, 2.7)))
        eye = s.empty("Eye", parent=head, loc=(sx * 0.185, -0.385, 0.04), rot=(0, sx * -0.18, sx * 0.3))
        sphere(s, 0.098, iris, 4, parent=eye, scale=(1.1, 0.5, 1))
        pupil = sphere(s, 0.05, material("Pupil", (0, 0, 0), 0.02, coat=1), 3, parent=eye, loc=(0, -0.034, 0))
        s.bake(pupil, "scale", lambda t: (mix(0.95, 0.42, smooth(ramp(t, 2.6, 3.4))), 0.55, 1.35))
        s.bake(eye, "scale", lambda t: (1, 1, max(0.001, open_eyes(t))))


SHOTS = [projector, countdown, seats, title, marquee, kitchen]
