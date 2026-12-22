"""The evidence board's real materials: felt, pins, papers, tape and the three cash office keys.
Blender -b -P board.py -- OUT_DIR [what ...] [--draft]     what: felt pins papers tape keys"""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index("--") + 1 :]
DRAFT = "--draft" in args
args = [a for a in args if not a.startswith("--")]
OUT = Path(args[0])
WHAT = args[1:] or ["felt", "pins", "papers", "tape", "keys"]
D, C = bpy.data, bpy.context


def fresh(w, h, samples, clear=False, exposure=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    s.cycles.device = "GPU"
    s.cycles.samples = samples // 4 if DRAFT else samples
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 50 if DRAFT else 100
    s.render.film_transparent = clear
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA" if clear else "RGB"
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = exposure
    world = bpy.data.worlds.new("w")
    s.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.045, 0.06, 1)
    if clear:  # Metal needs a room to reflect: a dark one, with a lamp and a pale wall somewhere behind you.
        t = world.node_tree
        co, no, ra = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeValToRGB")
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 3.2, 2.0, 1.0
        ra.color_ramp.elements[0].position, ra.color_ramp.elements[0].color = 0.42, (0.006, 0.005, 0.008, 1)
        ra.color_ramp.elements[1].position, ra.color_ramp.elements[1].color = 0.70, (0.95, 0.70, 0.46, 1)
        t.links.new(co.outputs["Generated"], no.inputs["Vector"])
        t.links.new(no.outputs[0], ra.inputs[0])
        t.links.new(ra.outputs[0], t.nodes["Background"].inputs[0])
    return s


def camera(size, look=(0, 0, 0), frm=(0, 0, 5)):
    cam = bpy.data.cameras.new("c")
    cam.type = "ORTHO"
    cam.ortho_scale = size
    ob = bpy.data.objects.new("c", cam)
    bpy.context.collection.objects.link(ob)
    ob.location = Vector(look) + Vector(frm)
    bpy.context.scene.camera = ob


def area(at, to, size, power, color):
    l = bpy.data.lights.new("a", "AREA")
    l.size, l.energy, l.color = size, power, color
    ob = bpy.data.objects.new("a", l)
    bpy.context.collection.objects.link(ob)
    ob.location = at
    ob.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


WARM, COLD = (1.0, 0.66, 0.36), (0.45, 0.62, 1.0)


class Mat:
    """A few words for wiring nodes."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.p = self.t.nodes["Principled BSDF"]

    def n(self, kind, ins=None, **props):
        node = self.t.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(node, k, v)
        for k, v in (ins or {}).items():
            self.put(node.inputs[k], v)
        return node

    def put(self, sock, v):
        if hasattr(v, "is_output"):
            self.t.links.new(v, sock)
        elif isinstance(v, tuple) and len(v) == 3 and len(getattr(sock, "default_value", ())) == 4:
            sock.default_value = (*v, 1)
        else:
            sock.default_value = v

    def at(self, scale=(1, 1, 1), rot=0.0):
        c = self.n("TexCoord").outputs["Object"]
        return self.n("Mapping", {"Vector": c, "Scale": scale, "Rotation": (0, 0, rot)}).outputs[0]

    def noise(self, scale, detail=6.0, rough=0.6, vec=None, warp=0.0):
        return self.n("TexNoise", {"Vector": vec or self.at(), "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": warp}).outputs[0]

    def fit(self, v, a, b, c=0.0, d=1.0):
        return self.n("MapRange", {"Value": v, "From Min": a, "From Max": b, "To Min": c, "To Max": d}).outputs[0]

    def math(self, op, a, b=0.0):
        return self.n("Math", {0: a, 1: b}, operation=op).outputs[0]

    def mix(self, f, a, b):
        node = self.n("Mix", data_type="RGBA")
        self.put(node.inputs[0], f)
        self.put(node.inputs[6], a)
        self.put(node.inputs[7], b)
        return node.outputs[2]

    def bump(self, h, dist, strength=1.0):
        return self.n("Bump", {"Height": h, "Distance": dist, "Strength": strength}).outputs[0]

    def set(self, **kw):
        for k, v in kw.items():
            self.put(self.p.inputs[k.replace("_", " ")], v)
        return self.m


def plane(w, h, mat, z=0.0, cuts=0):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=max(2, cuts), y_subdivisions=max(2, cuts), size=1, location=(0, 0, z))
    ob = bpy.context.object
    ob.scale = (w, h, 1)
    bpy.ops.object.transform_apply(scale=True)
    ob.data.materials.append(mat)
    return ob


def shoot(name):
    bpy.context.scene.render.filepath = str(OUT / (name + ".png"))
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- felt
def felt():
    """Old plum baize over a pinboard, one desk lamp high on the left, years of holes and faded squares."""
    fresh(2000, 2000, 192)
    m = Mat("felt")
    fine = m.noise(190, 9, 0.78, warp=1.2)
    a = m.noise(1.0, 9, 0.75, m.at((520, 46, 1), 0.5), 0.5)
    b = m.noise(1.0, 9, 0.75, m.at((46, 520, 1), 0.9), 0.5)
    fibre = m.math("MAXIMUM", a, b)
    nap = m.noise(3.1, 5, 0.6, warp=0.4)
    c = m.mix(m.fit(fibre, 0.42, 0.74), (0.030, 0.0165, 0.034), (0.135, 0.078, 0.135))
    c = m.mix(m.fit(nap, 0.38, 0.7, 0, 0.5), c, (0.046, 0.029, 0.054))
    # Pale squares where something hung for years.
    pale = None
    for x, y, w, h, r in [(-0.27, 0.23, 0.21, 0.15, 0.03), (0.22, -0.12, 0.13, 0.18, -0.04), (-0.13, -0.33, 0.17, 0.12, 0.02), (0.31, 0.34, 0.12, 0.09, 0.05)]:
        co = m.n("TexCoord").outputs["Object"]
        v = m.n("Mapping", {"Vector": co, "Location": (-x, -y, 0), "Rotation": (0, 0, r)}, vector_type="POINT").outputs[0]
        k = m.n("SeparateXYZ", {"Vector": v}).outputs
        ex = m.fit(m.math("ABSOLUTE", k[0]), w / 2 - 0.006, w / 2 + 0.004, 1, 0)
        ey = m.fit(m.math("ABSOLUTE", k[1]), h / 2 - 0.006, h / 2 + 0.004, 1, 0)
        e = m.math("MULTIPLY", ex, ey)
        pale = e if pale is None else m.math("MAXIMUM", pale, e)
    c = m.mix(m.math("MULTIPLY", pale, 0.09), c, (0.17, 0.11, 0.155))
    lint = m.fit(m.noise(75, 3, 0.5, warp=3.5), 0.745, 0.79, 0, 0.35)
    c = m.mix(lint, c, (0.32, 0.27, 0.27))
    h = m.math("ADD", m.math("MULTIPLY", fibre, 0.7), m.math("MULTIPLY", fine, 0.5))
    h = m.math("ADD", h, m.math("MULTIPLY", nap, 1.3))
    m.set(Base_Color=c, Roughness=0.95, Sheen_Weight=0.55, Sheen_Roughness=0.4, Sheen_Tint=(0.75, 0.52, 0.62), Normal=m.bump(h, 0.0022, 0.9))
    m.p.inputs["Specular IOR Level"].default_value = 0.12
    plane(1.3, 1.3, m.m)
    hole = Mat("hole").set(Base_Color=(0.002, 0.001, 0.002), Roughness=1.0)
    ring = Mat("ring").set(Base_Color=(0.05, 0.03, 0.045), Roughness=1.0)
    rng = random.Random(4)
    for _ in range(64):
        x, y, r = rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(0.0010, 0.0017)
        bpy.ops.mesh.primitive_torus_add(location=(x, y, 0), major_radius=r * 1.5, minor_radius=r * 0.55, major_segments=14, minor_segments=6)
        bpy.context.object.data.materials.append(ring)
        bpy.ops.mesh.primitive_circle_add(location=(x, y, 0.0004), radius=r, fill_type="NGON", vertices=14)
        bpy.context.object.data.materials.append(hole)
    camera(1.0)
    area((-0.42, 0.85, 0.62), (-0.06, 0.05, 0), 0.4, 15, (1.0, 0.80, 0.6))
    area((0.9, -0.7, 0.8), (0.3, -0.2, 0), 0.8, 5.0, (0.55, 0.62, 1.0))
    shoot("felt")


# ---------------------------------------------------------------- shared for small things
def catcher(size=20):
    ob = plane(size, size, Mat("floor").set(Base_Color=(0.05, 0.03, 0.05), Roughness=1.0))
    ob.is_shadow_catcher = True


def brass(old=0.5):
    m = Mat("brass")
    grime = m.noise(2.6, 8, 0.65, warp=0.5)
    scr = m.noise(1.0, 6, 0.7, m.at((60, 5, 5), 0.4))
    ao = m.n("AmbientOcclusion", {"Distance": 0.12}, samples=8).outputs["AO"]
    c = m.mix(m.fit(grime, 0.4, 0.68, 0, old), (0.70, 0.43, 0.15), (0.33, 0.185, 0.065))
    c = m.mix(m.fit(ao, 0.85, 0.35, 0, 0.85), c, (0.035, 0.02, 0.012))
    rough = m.math("ADD", m.fit(grime, 0.35, 0.7, 0.13, 0.36), m.fit(scr, 0.55, 0.8, 0, 0.14))
    return m.set(Base_Color=c, Metallic=1.0, Roughness=rough, Normal=m.bump(m.math("ADD", scr, m.math("MULTIPLY", m.noise(0.9, 2, 0.4), 16.0)), 0.010, 0.45))


def studio(scale=1.0):
    area((-3.0 * scale, 4.2 * scale, 4.6 * scale), (0, 0, 0), 1.6 * scale, 330 * scale * scale, (1.0, 0.78, 0.55))
    area((4.0 * scale, -2.4 * scale, 3.5 * scale), (0, 0, 0), 3.2 * scale, 45 * scale * scale, COLD)
    area((0.4 * scale, 1.0 * scale, 6.0 * scale), (0, 0, 0), 0.8 * scale, 40 * scale * scale, (1, 0.9, 0.8))


# ---------------------------------------------------------------- pins
def pins():
    """A turned brass drawing pin, and two dipped in enamel, pushed in at a slant."""
    looks = {"brass": None, "oxblood": (0.20, 0.012, 0.016), "cream": (0.62, 0.50, 0.34)}
    for name, enamel in looks.items():
        fresh(360, 360, 256, clear=True)
        prof = [(0.0, 0.0), (0.05, 0.0), (0.05, 0.42), (0.38, 0.44), (0.41, 0.49), (0.39, 0.55), (0.29, 0.61), (0.17, 0.72),
                (0.16, 0.92), (0.23, 1.06), (0.40, 1.15), (0.445, 1.21), (0.44, 1.28), (0.38, 1.335), (0.20, 1.37), (0.0, 1.38)]
        me = bpy.data.meshes.new("pin")
        me.from_pydata([(r, 0, z) for r, z in prof], [(i, i + 1) for i in range(len(prof) - 1)], [])
        ob = bpy.data.objects.new("pin", me)
        bpy.context.collection.objects.link(ob)
        s = ob.modifiers.new("s", "SCREW")
        s.steps = s.render_steps = 96
        s.use_merge_vertices = True
        b = ob.modifiers.new("b", "SUBSURF")
        b.levels = b.render_levels = 2
        if enamel:
            m = Mat("enamel")
            chip = m.fit(m.noise(3.2, 9, 0.7), 0.66, 0.68)
            c = m.mix(chip, enamel, (0.10, 0.06, 0.03))
            me.materials.append(m.set(Base_Color=c, Roughness=0.3, Coat_Weight=0.9, Coat_Roughness=0.09, Metallic=m.math("MULTIPLY", chip, 0.8)))
        else:
            me.materials.append(brass(0.35))
        ob.rotation_euler = (math.radians(24), math.radians(-15), 0)
        ob.location = (0.10, 0.20, -0.40)
        me.shade_smooth()
        catcher()
        camera(2.6, (0.12, -0.12, 0))
        studio()
        shoot("pin-" + name)


# ---------------------------------------------------------------- papers
def papers():
    """Sheets lit from the side so the folds and the tooth show. They carry the records on the board."""
    sheets = {
        # name: base, stain, folds (x or y, place, depth), cockle
        "letter": ((0.66, 0.585, 0.47), (0.40, 0.27, 0.15), [("y", 0.17, 1), ("y", -0.16, -1)], 0.5),
        "card": ((0.63, 0.53, 0.385), (0.36, 0.21, 0.10), [], 0.28),
        "ledger": ((0.52, 0.41, 0.265), (0.25, 0.13, 0.055), [("x", 0.02, 1)], 0.9),
    }
    for name, (base, stain, folds, cockle) in sheets.items():
        fresh(1200, 1500, 128)
        m = Mat(name)
        tooth = m.noise(210, 8, 0.75, warp=0.6)
        fibre = m.noise(1.0, 6, 0.7, m.at((300, 38, 1), 0.7), 0.9)
        wave = m.noise(1.5, 3, 0.5, warp=0.3)
        cloud = m.noise(2.3, 6, 0.62, warp=0.4)
        k = m.n("SeparateXYZ", {"Vector": m.n("TexCoord").outputs["Object"]}).outputs
        c = m.mix(m.fit(cloud, 0.42, 0.8, 0, 0.42), base, stain)
        c = m.mix(m.fit(fibre, 0.62, 0.8, 0, 0.22), c, tuple(v * 0.45 for v in base))
        ex = m.math("MAXIMUM", m.math("DIVIDE", m.math("ABSOLUTE", k[0]), 0.4), m.math("DIVIDE", m.math("ABSOLUTE", k[1]), 0.5))
        edge = m.fit(m.math("ADD", ex, m.fit(cloud, 0.3, 0.7, -0.08, 0.08)), 0.86, 1.03, 0, 0.5)
        c = m.mix(edge, c, stain)
        h = m.math("ADD", m.math("MULTIPLY", tooth, 0.012), m.math("MULTIPLY", wave, cockle))
        for axis, at, way in folds:
            d = m.math("ABSOLUTE", m.math("SUBTRACT", m.math("ADD", k[0 if axis == "x" else 1], m.fit(wave, 0.3, 0.7, -0.004, 0.004)), at))
            crease = m.fit(d, 0.0, 0.0035, 1, 0)
            c = m.mix(m.math("MULTIPLY", crease, 0.28), c, tuple(min(1, v * 1.25) for v in base) if way > 0 else stain)
            slope = m.fit(d, 0.0, 0.16, 1, 0)
            h = m.math("ADD", h, m.math("MULTIPLY", m.math("POWER", slope, 2.0), 0.30 * way))
        plane(0.84, 1.04, m.set(Base_Color=c, Roughness=0.9, Normal=m.bump(h, 0.02, 0.75), Subsurface_Weight=0.0))
        m.p.inputs["Specular IOR Level"].default_value = 0.25
        camera(1.0)
        area((-0.75, 1.1, 0.55), (0, 0, 0), 0.5, 13, (1, 0.86, 0.70))
        area((0.5, 0.2, 2.4), (0, 0, 0), 1.8, 15, (1, 0.92, 0.84))
        shoot("paper-" + name)


# ---------------------------------------------------------------- tape
def tape():
    """A strip of masking tape, torn by hand at both ends."""
    fresh(900, 260, 256, clear=True)
    rng = random.Random(9)
    n = 40
    left = [(-2.05 + rng.uniform(-0.016, 0.016) + 0.05 * math.sin(i * 0.31), -0.42 + 0.84 * i / n) for i in range(n + 1)]
    right = [(2.03 + rng.uniform(-0.018, 0.018) + 0.045 * math.sin(i * 0.23 + 1), 0.42 - 0.84 * i / n) for i in range(n + 1)]
    pts = left + right
    me = bpy.data.meshes.new("t")
    me.from_pydata([(x, y, 0.012) for x, y in pts], [], [list(range(len(pts)))])
    ob = bpy.data.objects.new("t", me)
    bpy.context.collection.objects.link(ob)
    m = Mat("tape")
    crepe = m.noise(1.0, 5, 0.6, m.at((26, 2.2, 1)), 0.4)
    c = m.mix(m.fit(m.noise(1.4, 5), 0.4, 0.7), (0.64, 0.47, 0.27), (0.52, 0.36, 0.19))
    me.materials.append(m.set(Base_Color=c, Roughness=0.62, Normal=m.bump(crepe, 0.05, 0.6)))
    s = ob.modifiers.new("s", "SOLIDIFY")
    s.thickness = 0.012
    catcher()
    camera(4.6)
    studio()
    shoot("tape")


# ---------------------------------------------------------------- keys
def outline(name, loops, depth, bevel, mat, z=0.0):
    """A flat brass part cut from plate: 2D loops, thickness, softened edges."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode = "2D", "BOTH"
    cu.extrude, cu.bevel_depth, cu.bevel_resolution = depth, bevel, 3
    cu.offset = -bevel
    for loop in loops:
        sp = cu.splines.new("POLY")
        sp.points.add(len(loop) - 1)
        for p, (x, y) in zip(sp.points, loop):
            p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    cu.materials.append(mat)
    ob.location.z = z
    return ob


def circle(x, y, r, n=64, a0=0.0):
    return [(x + r * math.cos(a0 + 2 * math.pi * i / n), y + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def charm(kind):
    if kind == "star":
        return [[(r * math.cos(math.pi / 2 + i * math.pi / 5), r * math.sin(math.pi / 2 + i * math.pi / 5)) for i in range(10) for r in [0.78 if i % 2 == 0 else 0.35]]], []
    if kind == "moon":
        outer = [(0.74 * math.cos(a), 0.74 * math.sin(a)) for a in [math.radians(52 + i * 256 / 60) for i in range(61)]]
        p, q = Vector(outer[-1]), Vector(outer[0])
        cx, r = 0.40, (Vector((0.40, 0)) - q).length
        a0, a1 = math.atan2(p.y, p.x - cx), math.atan2(q.y, q.x - cx)
        a0 += 2 * math.pi if a0 < 0 else 0
        inner = [(cx + r * math.cos(a0 + (a1 - a0) * i / 40), r * math.sin(a0 + (a1 - a0) * i / 40)) for i in range(1, 40)]
        return [outer + inner], []
    rays = []
    for i in range(12):
        a = i * math.tau / 12 + math.pi / 2
        for da, r in [(-0.155, 0.47), (0.0, 0.80 if i % 2 == 0 else 0.68), (0.155, 0.47)]:
            rays.append((r * math.cos(a + da), r * math.sin(a + da)))
    return [rays], [circle(0, 0, 0.38)]


def keys():
    """Three office keys, each cut from brass with its own charm on a split ring."""
    cuts = {"star": [0.07, 0.15, 0.04, 0.12, 0.08], "moon": [0.14, 0.05, 0.11, 0.08, 0.16], "sun": [0.04, 0.10, 0.16, 0.06, 0.13]}
    for seed, (kind, bite) in enumerate(cuts.items()):
        fresh(640, 760, 320, clear=True)
        metal, tag = brass(0.75), brass(0.45)
        # Bow, collar and a blade with five cuts, all one piece of plate.
        top = [(0.62 * math.cos(a) * 1.12, 0.62 * math.sin(a)) for a in [math.radians(-62 + i * 304 / 70) for i in range(71)]]
        body = top + [(-0.27, -0.66), (-0.27, -0.80)]
        body += [(-0.20, -0.84), (-0.20, -2.30), (-0.05, -2.48), (0.07, -2.42)]
        y = -2.34
        for b in reversed(bite):
            body += [(0.20, y + 0.03), (0.20 - b, y + 0.12), (0.20 - b, y + 0.17), (0.20, y + 0.255)]
            y += 0.27
        body += [(0.20, -0.84), (0.27, -0.80), (0.27, -0.66)]
        # The curve runs counter-clockwise round the bow and must go down the left side first.
        key = outline("key", [body, circle(0, 0.33, 0.15)], 0.042, 0.022, metal, 0.10)
        groove = outline("groove", [[(-0.10, -0.95), (-0.045, -0.95), (-0.045, -2.30), (-0.10, -2.26)]], 0.004, 0.001, Mat("dark").set(Base_Color=(0.03, 0.017, 0.008), Roughness=0.7, Metallic=0.6), 0.168)
        rim = outline("rim", [[(x * 0.80, y * 0.80) for x, y in circle(0, 0, 0.66, 80)], [(x * 0.76, y * 0.76) for x, y in circle(0, 0, 0.66, 80)]], 0.008, 0.004, metal, 0.166)
        number = bpy.data.curves.new("n", "FONT")
        number.body = "MARLOW"
        number.size, number.extrude, number.align_x = 0.155, 0.004, "CENTER"
        number.font = bpy.data.fonts.load("/System/Library/Fonts/Supplemental/Futura.ttc")
        no = bpy.data.objects.new("n", number)
        bpy.context.collection.objects.link(no)
        no.location = (0, -0.22, 0.165)
        number.materials.append(bpy.data.materials["dark"])
        pivot = bpy.data.objects.new("k", None)
        bpy.context.collection.objects.link(pivot)
        for o in (key, groove, rim, no):
            o.parent = pivot
        turn = math.radians([-13, -9, -16][seed])
        hole = Vector((-0.17, 0.99, 0))
        pivot.rotation_euler.z = turn
        pivot.location = hole - Matrix.Rotation(turn, 3, "Z") @ Vector((0, 0.33, 0))
        # Split ring: two turns of steel wire, one resting on the other.
        steel = Mat("steel").set(Base_Color=(0.42, 0.40, 0.38), Metallic=1.0, Roughness=0.28)
        ring = bpy.data.curves.new("r", "CURVE")
        ring.dimensions, ring.bevel_depth, ring.bevel_resolution = "3D", 0.030, 6
        sp = ring.splines.new("NURBS")
        turns = 150
        sp.points.add(turns)
        for i, p in enumerate(sp.points):
            a = i / turns * math.tau * 1.85
            p.co = (0.44 * math.cos(a), 0.44 * math.sin(a), 0.16 + 0.066 * i / turns + 0.11 * math.sin(a * 2 + 0.4), 1)
        sp.use_endpoint_u = True
        ro = bpy.data.objects.new("r", ring)
        bpy.context.collection.objects.link(ro)
        ro.location = (0.12, 1.31, 0.06)
        ring.materials.append(steel)
        solid, extra = charm(kind)
        hang = bpy.data.objects.new("h", None)
        bpy.context.collection.objects.link(hang)
        parts = [outline("charm", solid, 0.034, 0.024, tag, 0.09)]
        if extra:
            parts.append(outline("face", extra, 0.02, 0.03, tag, 0.16))
        ey = 0.80 if kind != "moon" else 0.79
        ex = 0.0 if kind != "moon" else 0.02
        eye = outline("eye", [circle(ex, ey, 0.15), circle(ex, ey, 0.082)], 0.024, 0.014, tag, 0.09)
        parts.append(eye)
        for o in parts:
            o.parent = hang
        swing = math.radians([47, 40, 52][seed])
        hang.scale = (0.66, 0.66, 0.8)
        hang.rotation_euler = (0, math.radians(5), swing)
        hang.location = Vector((0.45, 1.02, 0.13)) - Matrix.Rotation(swing, 3, "Z") @ Vector((ex * 0.66, ey * 0.66, 0))
        catcher()
        camera(4.0, (0.10, 0.02, 0))
        studio(1.5)
        shoot("key-" + kind)


OUT.mkdir(parents=True, exist_ok=True)
for w in WHAT:
    globals()[w]()
