"""Shared pieces for the high-detail Blender scenes: shader graphs, swept shapes, rain, and the final develop."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

C = bpy.context


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.scene.world = bpy.data.worlds.new("World")
    C.scene.world.use_nodes = True


# ---------------------------------------------------------------- shader graphs
class Graph:
    """Thin wrapper so a material reads like arithmetic."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.t = self.mat.node_tree
        self.t.nodes.clear()
        self.out = self.t.nodes.new("ShaderNodeOutputMaterial")
        self.geo = self.t.nodes.new("ShaderNodeNewGeometry")
        self.pos = self.geo.outputs["Position"]

    def node(self, kind, inputs=None, **props):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            self.put(n.inputs[k], v)
        return n

    def put(self, socket, v):
        if v is None:
            return
        if hasattr(v, "is_output"):
            self.t.links.new(v, socket)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and socket.type == "RGBA":
            socket.default_value = (*v, 1)
        else:
            socket.default_value = v

    def m(self, op, a, b=None, c=None, clamp=False):
        n = self.node("Math", {0: a, 1: b, 2: c}, operation=op)
        n.use_clamp = clamp
        return n.outputs[0]

    def add(self, a, b): return self.m("ADD", a, b)
    def sub(self, a, b): return self.m("SUBTRACT", a, b)
    def mul(self, a, b): return self.m("MULTIPLY", a, b)
    def max(self, a, b): return self.m("MAXIMUM", a, b)
    def min(self, a, b): return self.m("MINIMUM", a, b)

    def fit(self, v, a, b, lo=0.0, hi=1.0, soft=True):
        n = self.node("MapRange", {"Value": v, "From Min": a, "From Max": b, "To Min": lo, "To Max": hi})
        n.interpolation_type = "SMOOTHSTEP" if soft else "LINEAR"
        return n.outputs[0]

    def stretch(self, s, v=None, shift=(0, 0, 0)):
        return self.node("Mapping", {"Vector": v or self.pos, "Scale": s, "Location": shift}).outputs[0]

    def noise(self, scale, detail=8.0, rough=0.55, v=None, warp=0.0):
        return self.node("TexNoise", {"Vector": v or self.pos, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": warp}).outputs[0]

    def cells(self, scale, v=None, feature="F1", out="Distance", jitter=1.0):
        return self.node("TexVoronoi", {"Vector": v or self.pos, "Scale": scale, "Randomness": jitter}, feature=feature).outputs[out]

    def mix(self, f, a, b, blend="MIX"):
        n = self.t.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = blend
        for i, v in ((0, f), (6, a), (7, b)):
            self.put(n.inputs[i], v)
        return n.outputs[2]

    def blend(self, f, a, b):
        return self.add(self.mul(a, self.sub(1.0, f)), self.mul(b, f))

    def split(self, v=None):
        o = self.node("SeparateXYZ", {0: v or self.pos}).outputs
        return o[0], o[1], o[2]

    def bump(self, h, distance, strength=1.0, normal=None):
        return self.node("Bump", {"Height": h, "Distance": distance, "Strength": strength, "Normal": normal}).outputs[0]

    def round(self, r):
        return self.node("Bevel", {"Radius": r}, samples=4).outputs[0]

    def cavity(self, distance=0.3):
        return self.node("AmbientOcclusion", {"Distance": distance}, samples=6).outputs["AO"]

    def edge(self, r=0.02):
        """1 along exposed edges: where the rounded normal leaves the true one."""
        d = self.node("VectorMath", {0: self.round(r), 1: self.geo.outputs["Normal"]}, operation="DOT_PRODUCT").outputs["Value"]
        return self.fit(d, 0.99, 0.86)

    def surface(self, **inputs):
        b = self.node("BsdfPrincipled")
        for k, v in inputs.items():
            self.put(b.inputs[k.replace("_", " ")], v)
        self.t.links.new(b.outputs[0], self.out.inputs[0])
        return self.mat

    def finish(self, shader):
        self.t.links.new(shader, self.out.inputs[0])
        return self.mat


def lamp(name, color, power):
    g = Graph(name)
    return g.finish(g.node("Emission", {0: color, 1: power}).outputs[0])


def kelvin(k):
    t = k / 100
    r = 1 if t <= 66 else min(1, 1.292936 * (t - 60) ** -0.1332)
    gr = min(1, max(0, 0.3900815 * math.log(t) - 0.6318414)) if t <= 66 else 1.1298908 * (t - 60) ** -0.0755
    b = 1 if t >= 66 else 0 if t <= 19 else 0.5432067 * math.log(t - 10) - 1.1962540
    return tuple(max(0, c) ** 2.2 for c in (r, gr, b))


# ---------------------------------------------------------------- shapes
def put(data, name="part", loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), parent=None):
    o = bpy.data.objects.new(name, data)
    o.location, o.rotation_euler = loc, rot
    o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    o.parent = parent
    C.scene.collection.objects.link(o)
    return o


def mesh(verts, faces, mat, name="mesh", smooth=None, **kw):
    d = bpy.data.meshes.new(name)
    d.from_pydata([tuple(v) for v in verts], [], faces)
    d.materials.append(mat)
    d.update()
    if smooth is not None:
        d.shade_smooth()
        if smooth < 180:
            d.set_sharp_from_angle(angle=math.radians(smooth))
    return put(d, name, **kw)


def box(x, y, z, w, d, h, mat, bevel=0.006, name="box", segments=2, **kw):
    """Centred in x and y, standing on z."""
    v = [(sx * w / 2, sy * d / 2, sz * h) for sz in (0, 1) for sy in (-1, 1) for sx in (-1, 1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    o = mesh(v, f, mat, name, loc=(x, y, z), **kw)
    if bevel:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width, b.segments = min(bevel, w / 2.1, d / 2.1, h / 2.1), segments
        o.data.shade_smooth()
        o.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return o


def rounded(half, back, front, r, steps=20):
    """Plan of a wall that comes out, turns two round corners and goes back: a list of (x, y)."""
    p = [(-half, back)]
    p += [(-half + r - r * math.cos(a), front + r - r * math.sin(a)) for a in np.linspace(0, math.pi / 2, steps)]
    p += [(half - r + r * math.sin(a), front + r - r * math.cos(a)) for a in np.linspace(0, math.pi / 2, steps)]
    return p + [(half, back)]


def arc(cx, cy, r, a0, a1, steps=40):
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(math.radians(a0), math.radians(a1), steps)]


def offsets(path):
    """Outward direction at each point, lengthened on corners."""
    out = []
    for i, p in enumerate(path):
        a = Vector(path[max(0, i - 1)])
        b = Vector(path[min(len(path) - 1, i + 1)])
        q = Vector(p)
        n = []
        for u, v in ((a, q), (q, b)):
            d = v - u
            if d.length > 1e-7:
                n.append(Vector((d.y, -d.x)).normalized())
        s = sum(n, Vector((0, 0)))
        s.normalize()
        out.append(s / max(0.35, s.dot(n[0])))
    return out


def sweep(path, profile, mat, name="band", smooth=35, cap=False, **kw):
    """Run a profile of (out, z) along a plan. The outside is to the right of travel... walls keep (dy, -dx)."""
    n = offsets(path)
    v = [(p[0] + d.x * o, p[1] + d.y * o, z) for p, d in zip(path, n) for o, z in profile]
    k = len(profile)
    f = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(len(path) - 1) for j in range(k - 1)]
    if cap:
        f.append([i * k + k - 1 for i in range(len(path))])
        f.append([i * k for i in range(len(path))][::-1])
    return mesh(v, f, mat, name, smooth=smooth, **kw)


def rib(out, z0, z1, steps=8):
    """Half-round moulding between two heights."""
    c, r = (z0 + z1) / 2, (z1 - z0) / 2
    return [(out + r * math.cos(a) * 0.8, c + r * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, steps)]


def ribs(out, z0, z1, count, gap=0.12):
    h = (z1 - z0) / count
    return [p for i in range(count) for p in rib(out, z0 + h * (i + gap / 2), z0 + h * (i + 1 - gap / 2))]


def tube(points, r, mat, name="tube", closed=False, res=6, **kw):
    d = bpy.data.curves.new(name, "CURVE")
    d.dimensions, d.bevel_depth, d.bevel_resolution, d.use_fill_caps = "3D", r, res, True
    s = d.splines.new("POLY")
    s.points.add(len(points) - 1)
    for p, q in zip(s.points, points):
        p.co = (*q, 1)
    s.use_cyclic_u = closed
    s.use_smooth = True
    d.materials.append(mat)
    return put(d, name, **kw)


def lathe(profile, mat, name="turned", sides=48, smooth=40, **kw):
    """profile is [(radius, z)]."""
    v = [(r * math.cos(a), r * math.sin(a), z) for r, z in profile for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
    f = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for j in range(len(profile) - 1) for i in range(sides)]
    return mesh(v, f, mat, name, smooth=smooth, **kw)


def letters(body, size, mat, font, offset=0.0, extrude=0.0, bevel=0.0, fill="BOTH", spacing=1.0, name="Letters", **kw):
    d = bpy.data.curves.new(name, "FONT")
    d.body, d.size, d.offset, d.extrude, d.bevel_depth = body, size, offset, extrude, bevel
    d.font = bpy.data.fonts.load(font, check_existing=True)
    d.align_x, d.align_y, d.space_character = "CENTER", "BOTTOM_BASELINE", spacing
    d.fill_mode, d.resolution_u, d.bevel_resolution = fill, 16, 6
    d.materials.append(mat)
    kw.setdefault("rot", (math.pi / 2, 0, 0))
    return put(d, name, **kw)


def scatter(data, spots, name="copies"):
    """Linked copies. spots: (location, rotation, scale)."""
    for loc, rot, scale in spots:
        put(data, name, loc, rot, scale)


def soup(pieces, mat, name, smooth=180):
    """Many small shapes in one mesh. pieces: (verts, faces)."""
    v, f = [], []
    for vv, ff in pieces:
        n = len(v)
        v += vv
        f += [tuple(i + n for i in q) for q in ff]
    return mesh(v, f, mat, name, smooth=smooth)


def ball(p, r, rings=5, sides=8, tall=1.0):
    v = [(p[0], p[1], p[2] - r * tall)]
    for j in range(1, rings):
        a = math.pi * j / rings
        v += [(p[0] + r * math.sin(a) * math.cos(b), p[1] + r * math.sin(a) * math.sin(b), p[2] - r * tall * math.cos(a)) for b in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
    v.append((p[0], p[1], p[2] + r * tall))
    f = [(0, 1 + (i + 1) % sides, 1 + i) for i in range(sides)]
    for j in range(rings - 2):
        for i in range(sides):
            a, b = 1 + j * sides + i, 1 + j * sides + (i + 1) % sides
            f.append((a, b, b + sides, a + sides))
    last = len(v) - 1
    f += [(last, last - sides + i, last - sides + (i + 1) % sides) for i in range(sides)]
    return v, f


def streak(p, long, r, lean=(0.05, 0.0)):
    """One drop, as long as it falls while the shutter is open."""
    v, f = [], []
    for k, (s, w) in enumerate(((0, 0.15), (0.2, 1), (0.8, 1), (1, 0.15))):
        c = (p[0] + lean[0] * long * s, p[1] + lean[1] * long * s, p[2] + long * s)
        v += [(c[0] + r * w * math.cos(a), c[1] + r * w * math.sin(a), c[2]) for a in (0, 2.094, 4.189)]
        if k:
            f += [(3 * k - 3 + i, 3 * k - 3 + (i + 1) % 3, 3 * k + (i + 1) % 3, 3 * k + i) for i in range(3)]
    return v, f


# ---------------------------------------------------------------- picture
def setup(width, height, samples, scale=100, exposure=0.0, look="AgX - Medium High Contrast"):
    s = C.scene
    s.render.engine = "CYCLES"
    prefs = C.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "METAL"
    c = s.cycles
    import os
    prefs.kernel_optimization_level = "OFF"
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = "CPU" if os.environ.get("CPU") else "GPU", samples, True, 0.012
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces, c.transparent_max_bounces = 12, 5, 6, 10, 1, 24
    c.sample_clamp_indirect, c.sample_clamp_direct, c.blur_glossy, c.use_light_tree = 6, 0, 0.3, True
    c.caustics_reflective = c.caustics_refractive = False
    c.volume_step_rate = 2
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = width, height, scale
    s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = "AgX", look, exposure
    s.render.use_persistent_data = True


def camera(eye, aim, lens, fstop=4.0, focus=None, level=True, sensor=36):
    """level keeps upright lines upright, the way a tilt-shift lens does."""
    d = bpy.data.cameras.new("Camera")
    o = put(d, "Camera", eye)
    eye, aim = Vector(eye), Vector(aim)
    r = C.scene.render
    d.sensor_fit, d.sensor_height, d.sensor_width = "VERTICAL" if r.resolution_y > r.resolution_x else "HORIZONTAL", sensor, sensor
    d.lens = lens
    way = aim - eye
    if level:
        flat = Vector((way.x, way.y, 0))
        d.shift_y = way.z / flat.length * lens / sensor
        way = flat
    o.rotation_euler = way.to_track_quat("-Z", "Y").to_euler()
    d.dof.use_dof, d.dof.aperture_fstop = True, fstop
    d.dof.focus_distance = (Vector(focus or aim) - eye).length
    C.scene.camera = o
    return o


def develop(path, bloom=0.05, grain=0.012, vignette=0.25, seed=4):
    import os
    # Leave parts out to find what is slow: SKIP=ao,bevel,Haze,Rain
    skip = [x for x in os.environ.get("SKIP", "").split(",") if x]
    for m in bpy.data.materials:
        for n in m.node_tree.nodes:
            if "ao" in skip and n.type == "AMBIENT_OCCLUSION" or "bevel" in skip and n.type == "BEVEL":
                for o in n.outputs:
                    for l in list(o.links):
                        m.node_tree.links.remove(l)
    for o in list(bpy.data.objects):
        if any(o.name.startswith(x) for x in skip if x[0].isupper()):
            bpy.data.objects.remove(o)
    print("ready", len(bpy.data.objects), "objects", flush=True)
    """Render, then add what a lens and a sensor add: halation, a little falloff, grain."""
    s = C.scene
    s.render.image_settings.file_format = "OPEN_EXR"
    s.render.image_settings.color_depth = "16"
    raw = path.rsplit(".", 1)[0] + ".exr"
    s.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    finish(raw, path, bloom, grain, vignette, seed)


def finish(raw, path, bloom=0.05, grain=0.012, vignette=0.25, seed=4):
    s = C.scene
    i = bpy.data.images.load(raw, check_existing=False)
    w, h = i.size
    a = np.empty(w * h * 4, np.float32)
    i.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[..., :3].copy()
    lit = np.minimum(a, 40.0)
    fx, fy = np.meshgrid(np.fft.rfftfreq(w), np.fft.fftfreq(h))
    d2 = (fx * fx + fy * fy).astype(np.float32)
    spread = sum(k * np.exp(-2 * (math.pi * r * h) ** 2 * d2) for r, k in ((0.0016, 0.42), (0.006, 0.28), (0.022, 0.18), (0.075, 0.12)))
    halo = np.stack([np.fft.irfft2(np.fft.rfft2(lit[..., c]) * spread, s=(h, w)) for c in range(3)], -1)
    a = a * (1 - bloom) + halo * bloom
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = ((x / w - 0.5) ** 2 + (y / h - 0.5) ** 2) * 2
    a *= (1 - vignette * r2)[..., None]
    rng = np.random.default_rng(seed)
    a *= 1 + rng.normal(0, grain, (h, w, 1)) * 1.6 + rng.normal(0, grain * 0.5, (h, w, 3))
    out = np.ones((h, w, 4), np.float32)
    out[..., :3] = np.maximum(a, 0)
    j = bpy.data.images.new("developed", w, h, float_buffer=True)
    j.pixels.foreach_set(out.ravel())
    s.render.image_settings.file_format = "PNG" if path.endswith("png") else "JPEG"
    s.render.image_settings.color_depth = "8"
    s.render.image_settings.quality = 96
    j.save_render(path, scene=s)
    bpy.data.images.remove(i)
    bpy.data.images.remove(j)
    print("developed", path, flush=True)


# ---------------------------------------------------------------- scans (Poly Haven, CC0; see fetch.py)
from pathlib import Path  # noqa: E402

SCANS = Path(__file__).resolve().parent / "scans"


def photo(g, name, part, vector):
    n = g.node("TexImage", {"Vector": vector})
    n.image = bpy.data.images.load(str(SCANS / name / (part + ".jpg")), check_existing=True)
    if part != "color":
        n.image.colorspace_settings.name = "Non-Color"
    n.interpolation = "Cubic" if part == "height" else "Linear"
    return n.outputs[0]


def ground(g, name, size, parts=("color", "rough", "height", "normal")):
    """A scan laid on the floor twice, turned and shifted, swapped by noise so the repeat never shows."""
    a = g.node("Mapping", {"Vector": g.pos, "Scale": (1 / size,) * 3}).outputs[0]
    b = g.node("Mapping", {"Vector": g.pos, "Scale": (0.91 / size,) * 3, "Rotation": (0, 0, 2.2), "Location": (0.37, 0.61, 0)}).outputs[0]
    pick = g.fit(g.noise(0.5, 6, 0.6, g.stretch((1, 1, 0))), 0.46, 0.54)
    out = {}
    for p in parts:
        if p == "normal":  # flat ground: tangent space is world space, bar the turn of the second copy
            turned = g.node("VectorRotate", {"Vector": g.node("VectorMath", {0: photo(g, name, p, b), 1: (2, 2, 2), 2: (-1, -1, -1)}, operation="MULTIPLY_ADD").outputs[0], "Angle": 2.2}, rotation_type="Z_AXIS", invert=True).outputs[0]
            straight = g.node("VectorMath", {0: photo(g, name, p, a), 1: (2, 2, 2), 2: (-1, -1, -1)}, operation="MULTIPLY_ADD").outputs[0]
            out[p] = g.mix(pick, straight, turned)
        else:
            out[p] = g.mix(pick, photo(g, name, p, a), photo(g, name, p, b))
    return out


def upright(g, name, size, parts=("color", "rough", "height"), span=None, shift=0.0):
    """A scan on walls that may curve: projected from the front and the side. span=(lo, hi) mirrors inside part of the photo."""
    x, y, z = g.split()
    nx = g.m("ABSOLUTE", g.split(g.geo.outputs["Normal"])[0])
    side = g.fit(nx, 0.6, 0.8)

    def across(v):
        u = g.add(g.mul(g.m("ABSOLUTE", v) if span else v, 1 / size), shift)
        return g.add(g.m("PINGPONG", u, span[1] - span[0]), span[0]) if span else u
    row = g.add(g.mul(z, 1 / size), g.mul(g.m("LESS_THAN", x, 0.0), 0.37))
    va = g.node("CombineXYZ", {0: across(x), 1: row}).outputs[0]
    vb = g.node("CombineXYZ", {0: across(y), 1: row}).outputs[0]
    return {p: g.mix(side, photo(g, name, p, va), photo(g, name, p, vb)) for p in parts}


_kits = {}


def kit(name, wet=0.6):
    """Bring in a scanned model once. Returns its parts by name, not yet in the scene."""
    if name not in _kits:
        before = set(bpy.data.objects)
        mats = set(bpy.data.materials)
        bpy.ops.import_scene.gltf(filepath=str(SCANS / name / (name + ".gltf")))
        parts = {}
        for o in set(bpy.data.objects) - before:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            if o.type == "MESH":
                parts[o.name] = o
        for m in set(bpy.data.materials) - mats:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    n.inputs["Coat Weight"].default_value, n.inputs["Coat Roughness"].default_value = wet, 0.08
        _kits[name] = parts
    return _kits[name]


def place(name, loc, turn=0.0, scale=1.0, only=None, skip=(), origin=(0, 0, 0), wet=0.6):
    e = put(None, name, loc, (0, 0, turn), scale)
    for k, o in kit(name, wet).items():
        if (only and not any(k.startswith(p) for p in only)) or any(p in k for p in skip):
            continue
        c = put(o.data, k)
        c.parent = e
        c.location = o.location - Vector(origin)
        c.rotation_mode, c.rotation_quaternion, c.scale = "QUATERNION", o.matrix_basis.to_quaternion(), o.scale
    return e


def relight(name, word, color, power):
    """Turn one of a model's materials into a light."""
    for o in kit(name).values():
        for i, m in enumerate(o.data.materials):
            if word in m.name:
                o.data.materials[i] = lamp(name + " lit", color, power)
