"""Shared Blender toolkit for the Still Logged In opening films.

Every shot is its own Blender scene, so a film can be opened, edited and
re-rendered one shot at a time. Motion is baked from plain functions of time.
"""
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise

FPS = 24
ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "node_modules/@expo-google-fonts/instrument-serif"
SERIF = FONTS / "400Regular/InstrumentSerif_400Regular.ttf"
ITALIC = FONTS / "400Regular_Italic/InstrumentSerif_400Regular_Italic.ttf"
SANS = Path("/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf")
portrait = True  # set by render.py before a film is built


def pick(tall, wide):
    """Choose a framing value for the orientation being rendered."""
    return tall if portrait else wide


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def out(x, p=3):
    return 1 - (1 - clamp(x)) ** p


def ramp(t, a, b):
    return clamp((t - a) / (b - a))


def mix(a, b, x):
    if isinstance(a, (tuple, list, Vector)):
        return tuple(p + (q - p) * x for p, q in zip(a, b))
    return a + (b - a) * x


def wobble(t, seed=0.0, speed=1.0):
    return noise.noise(Vector((t * speed, seed * 7.31, 2.7)))


# ---------------------------------------------------------------- scene
class Shot:
    def __init__(self, name, seconds, world=(0, 0, 0), strength=1.0, exposure=0.0, samples=64, offset=0.0):
        self.offset = offset  # start partway through a longer performance
        self.scene = bpy.data.scenes.new(name)
        self.frames = round(seconds * FPS)
        self.seconds = seconds
        bpy.context.window.scene = self.scene
        s = self.scene
        s.frame_start, s.frame_end = 1, self.frames
        r = s.render
        r.engine = "CYCLES"
        r.fps = FPS
        r.resolution_x, r.resolution_y = pick((1080, 1920), (1920, 1080))
        r.use_motion_blur = True
        r.motion_blur_shutter = 0.5
        r.image_settings.file_format = "PNG"
        r.film_transparent = False
        r.use_persistent_data = True
        c = s.cycles
        c.device = "GPU"
        c.samples = samples
        c.use_adaptive_sampling = True
        c.adaptive_threshold = 0.03
        c.use_denoising = True
        c.denoiser = "OPENIMAGEDENOISE"
        c.denoising_use_gpu = True
        c.max_bounces = 7
        c.diffuse_bounces = 3
        c.glossy_bounces = 4
        c.transmission_bounces = 6
        c.transparent_max_bounces = 16
        c.volume_bounces = 0
        c.sample_clamp_indirect = 4.0
        c.caustics_reflective = c.caustics_refractive = False
        s.view_settings.view_transform = "AgX"
        s.view_settings.look = "AgX - Medium High Contrast"
        s.view_settings.exposure = exposure
        w = bpy.data.worlds.new(name)
        w.use_nodes = True
        s.world = w
        self.sky = w.node_tree
        bg = self.sky.nodes["Background"]
        bg.inputs[0].default_value = (*world, 1)
        bg.inputs[1].default_value = strength

    def add(self, data, name="object", parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1):
        o = bpy.data.objects.new(name, data)
        self.scene.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = rot
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        if parent:
            o.parent = parent
        return o

    def empty(self, name="rig", **kw):
        return self.add(None, name, **kw)

    # Bake fn(seconds) onto a property, one key for every frame.
    def bake(self, target, path, fn, index=-1, step=1, pad=1):
        prefs = bpy.context.preferences.edit
        prefs.keyframe_new_interpolation_type = "LINEAR"
        frames = list(range(1 - pad, self.frames + 1 + pad, step))
        for f in frames:
            v = fn((f - 1) / FPS + self.offset)
            if index >= 0:
                getattr(target, path)[index] = v
            else:
                setattr(target, path, v)
            target.keyframe_insert(path, index=index, frame=f)

    def camera(self, pos, aim, lens=35, fstop=2.8, focus=None, roll=None, shake=0.0, clip=400):
        cam = bpy.data.cameras.new("Camera")
        o = self.add(cam, "Camera")
        self.scene.camera = o
        cam.sensor_width = 36
        cam.sensor_fit = "VERTICAL" if portrait else "HORIZONTAL"
        cam.sensor_height = 36
        cam.clip_end = clip
        cam.clip_start = 0.002
        call = lambda v: v if callable(v) else (lambda t: v)
        pos, aim, lens, focus_fn = call(pos), call(aim), call(lens), call(focus)
        roll = call(roll or 0.0)
        cam.dof.use_dof = fstop is not None
        if fstop:
            cam.dof.aperture_fstop = fstop
            cam.dof.aperture_blades = 7
        prefs = bpy.context.preferences.edit
        prefs.keyframe_new_interpolation_type = "LINEAR"
        o.rotation_mode = "QUATERNION"
        last = None
        for f in range(0, self.frames + 2):
            t = (f - 1) / FPS + self.offset
            p, a = Vector(pos(t)), Vector(aim(t))
            if shake:
                p += Vector([shake * wobble(t, i + 1, 0.9) for i in range(3)])
            q = (a - p).to_track_quat("-Z", "Y") @ Euler((0, 0, roll(t))).to_quaternion()
            if last and last.dot(q) < 0:
                q.negate()
            last = q
            o.location, o.rotation_quaternion = p, q
            cam.lens = lens(t)
            goal = focus_fn(t)
            cam.dof.focus_distance = max(0.01, (Vector(goal if goal is not None else a) - p).length)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_quaternion", frame=f)
            cam.keyframe_insert("lens", frame=f)
            cam.dof.keyframe_insert("focus_distance", frame=f)
        return o

    def light(self, kind, loc, power, color=(1, 1, 1), size=0.2, aim=None, spot=45, blend=0.5, name=None):
        d = bpy.data.lights.new(name or kind.title(), kind)
        d.energy = power
        d.color = color
        if kind == "AREA":
            if isinstance(size, tuple):
                d.shape = "RECTANGLE"
                d.size, d.size_y = size
            else:
                d.size = size
        elif kind == "SUN":
            d.angle = size
        else:
            d.shadow_soft_size = size
        if kind == "SPOT":
            d.spot_size = math.radians(spot)
            d.spot_blend = blend
        o = self.add(d, name or kind.title(), loc=loc)
        if aim is not None:
            o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return o

    def fog(self, density, color=(1, 1, 1), size=(60, 60, 30), loc=(0, 0, 0), anisotropy=0.3, patchy=None):
        self.air = dict(density=density, color=color, size=size, at=loc, anisotropy=anisotropy, patchy=patchy or 0)
        m = bpy.data.materials.new("fog")
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        end = t.nodes.new("ShaderNodeOutputMaterial")
        v = t.nodes.new("ShaderNodeVolumePrincipled")
        v.inputs["Color"].default_value = (*color, 1)
        v.inputs["Density"].default_value = density
        v.inputs["Anisotropy"].default_value = anisotropy
        t.links.new(v.outputs[0], end.inputs["Volume"])
        if patchy:
            n = t.nodes.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value = patchy
            n.inputs["Detail"].default_value = 3
            pos = t.nodes.new("ShaderNodeNewGeometry")
            add = t.nodes.new("ShaderNodeVectorMath")
            t.links.new(pos.outputs["Position"], add.inputs[0])
            t.links.new(add.outputs[0], n.inputs["Vector"])
            r = t.nodes.new("ShaderNodeMapRange")
            r.inputs["From Min"].default_value = 0.4
            r.inputs["From Max"].default_value = 0.72
            r.inputs["To Max"].default_value = density
            r.inputs["To Min"].default_value = density * 0.12
            t.links.new(n.outputs[0], r.inputs["Value"])
            t.links.new(r.outputs[0], v.inputs["Density"])
            self.bake(add.inputs[1], "default_value", lambda s: (0.35 * s, 0.1 * s, -0.05 * s), step=6)
        self.scene.cycles.volume_step_rate = 4 if patchy else 1
        self.scene.cycles.volume_max_steps = 96
        o = box(self, size, loc=loc, mat=m)
        o.name = "Fog"
        return o


# ---------------------------------------------------------------- materials
def material(
    name,
    color=(0.5, 0.5, 0.5),
    rough=0.5,
    metal=0.0,
    glow=None,
    power=0.0,
    glass=0.0,
    coat=0.0,
    sheen=0.0,
    grain=0.0,
    grain_scale=40.0,
    mottled=0.0,
    subsurface=0.0,
    alpha=1.0,
    ior=1.45,
):
    m = bpy.data.materials.new(name)
    m["surface"] = [grain, grain_scale, mottled]  # read by export.py
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["IOR"].default_value = ior
    b.inputs["Transmission Weight"].default_value = glass
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.08
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Subsurface Weight"].default_value = subsurface
    b.inputs["Alpha"].default_value = alpha
    if glow:
        b.inputs["Emission Color"].default_value = (*glow, 1)
        b.inputs["Emission Strength"].default_value = power
    if grain or mottled:
        co = t.nodes.new("ShaderNodeTexCoord")
        n = t.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = grain_scale
        n.inputs["Detail"].default_value = 7
        t.links.new(co.outputs["Object"], n.inputs["Vector"])
        if grain:
            bump = t.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = min(1, grain)
            bump.inputs["Distance"].default_value = 0.004
            t.links.new(n.outputs[0], bump.inputs["Height"])
            t.links.new(bump.outputs[0], b.inputs["Normal"])
        if mottled:
            broad = t.nodes.new("ShaderNodeTexNoise")
            broad.inputs["Scale"].default_value = grain_scale / 5
            broad.inputs["Detail"].default_value = 5
            t.links.new(co.outputs["Object"], broad.inputs["Vector"])
            r = t.nodes.new("ShaderNodeMapRange")
            r.inputs["To Min"].default_value = max(0.02, rough - mottled)
            r.inputs["To Max"].default_value = min(1, rough + mottled)
            r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = 0.35, 0.65
            t.links.new(broad.outputs[0], r.inputs["Value"])
            t.links.new(r.outputs[0], b.inputs["Roughness"])
            shade = t.nodes.new("ShaderNodeMix")
            shade.data_type = "RGBA"
            shade.inputs[6].default_value = (*[c * 0.8 for c in color], 1)
            shade.inputs[7].default_value = (*[min(1, c * 1.12) for c in color], 1)
            t.links.new(broad.outputs[0], shade.inputs[0])
            t.links.new(shade.outputs[2], b.inputs["Base Color"])
    return m


def glow(name, color, power):
    """A pure emitter. Animate power with emission(mat)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    end = t.nodes.new("ShaderNodeOutputMaterial")
    e = t.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*color, 1)
    e.inputs[1].default_value = power
    t.links.new(e.outputs[0], end.inputs[0])
    return m


def emission(m):
    for n in m.node_tree.nodes:
        if n.type == "EMISSION":
            return n.inputs[1]
        if n.type == "BSDF_PRINCIPLED":
            return n.inputs["Emission Strength"]


def picture(name, file, rough=0.45, power=0.0, coat=0.0):
    """Printed picture on a UV-mapped card. Power makes it a backlit image."""
    m = material(name, rough=rough, coat=coat)
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    i = t.nodes.new("ShaderNodeTexImage")
    i.image = bpy.data.images.load(str(ROOT / file), check_existing=True)
    i.extension = "EXTEND"
    t.links.new(i.outputs[0], b.inputs["Base Color"])
    if power:
        t.links.new(i.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = power
    return m


def beam(name, color, power, falloff=1.0):
    """A soft shaft of light on a cone or card. V runs from source to end."""
    m = bpy.data.materials.new(name)
    m["fx"], m["falloff"] = "beam", falloff
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    end = t.nodes.new("ShaderNodeOutputMaterial")
    e = t.nodes.new("ShaderNodeEmission")
    clear = t.nodes.new("ShaderNodeBsdfTransparent")
    add = t.nodes.new("ShaderNodeAddShader")
    e.inputs[0].default_value = (*color, 1)
    uv = t.nodes.new("ShaderNodeTexCoord")
    sep = t.nodes.new("ShaderNodeSeparateXYZ")
    t.links.new(uv.outputs["UV"], sep.inputs[0])
    face = t.nodes.new("ShaderNodeLayerWeight")
    face.inputs[0].default_value = 0.32
    inv = t.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1
    t.links.new(face.outputs["Facing"], inv.inputs[1])
    edge = t.nodes.new("ShaderNodeMath")
    edge.operation = "POWER"
    edge.inputs[1].default_value = 2.4
    t.links.new(inv.outputs[0], edge.inputs[0])
    fall = t.nodes.new("ShaderNodeMath")
    fall.operation = "SUBTRACT"
    fall.inputs[0].default_value = 1
    t.links.new(sep.outputs[1], fall.inputs[1])
    curve = t.nodes.new("ShaderNodeMath")
    curve.operation = "POWER"
    curve.inputs[1].default_value = falloff
    t.links.new(fall.outputs[0], curve.inputs[0])
    a = t.nodes.new("ShaderNodeMath")
    a.operation = "MULTIPLY"
    t.links.new(edge.outputs[0], a.inputs[0])
    t.links.new(curve.outputs[0], a.inputs[1])
    k = t.nodes.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    k.name = "power"
    k.inputs[1].default_value = power
    t.links.new(a.outputs[0], k.inputs[0])
    t.links.new(k.outputs[0], e.inputs[1])
    t.links.new(e.outputs[0], add.inputs[0])
    t.links.new(clear.outputs[0], add.inputs[1])
    t.links.new(add.outputs[0], end.inputs[0])
    return m


# ---------------------------------------------------------------- geometry
def mesh(shot, verts, faces, mat=None, name="mesh", uv=None, smooth_shade=False, **kw):
    d = bpy.data.meshes.new(name)
    d.from_pydata([tuple(v) for v in verts], [], faces)
    if uv:
        layer = d.uv_layers.new()
        for poly in d.polygons:
            for li in poly.loop_indices:
                layer.data[li].uv = uv[d.loops[li].vertex_index]
    if smooth_shade:
        d.polygons.foreach_set("use_smooth", [True] * len(d.polygons))
    d.update()
    if mat:
        d.materials.append(mat)
    return shot.add(d, name, **kw)


def from_bm(shot, bm, mat, name, smooth_shade=False, **kw):
    d = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(d)
    bm.free()
    if smooth_shade:
        d.polygons.foreach_set("use_smooth", [True] * len(d.polygons))
        d.set_sharp_from_angle(angle=math.radians(38))
    if mat:
        d.materials.append(mat)
    return shot.add(d, name, **kw)


def box(shot, size, mat=None, bevel=0.0, segments=3, name="box", **kw):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(
            bm, geom=bm.edges[:], offset=bevel, segments=segments, profile=0.5, affect="EDGES", clamp_overlap=True
        )
    return from_bm(shot, bm, mat, name, bool(bevel), **kw)


def cylinder(shot, radius, depth, mat=None, top=None, sides=64, bevel=0.0, name="cylinder", caps=True, **kw):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=caps, segments=sides, radius1=radius, radius2=radius if top is None else top, depth=depth
    )
    if bevel:
        rims = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(bm, geom=rims, offset=bevel, segments=3, profile=0.5, affect="EDGES")
    return from_bm(shot, bm, mat, name, True, **kw)


def sphere(shot, radius, mat=None, detail=3, name="sphere", **kw):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=radius)
    return from_bm(shot, bm, mat, name, True, **kw)


def torus(shot, major, minor, mat=None, sides=72, ring=14, name="torus", **kw):
    v, f = [], []
    for i in range(sides):
        a = 2 * math.pi * i / sides
        for j in range(ring):
            b = 2 * math.pi * j / ring
            r = major + minor * math.cos(b)
            v.append((r * math.cos(a), r * math.sin(a), minor * math.sin(b)))
            f.append(
                (
                    i * ring + j,
                    ((i + 1) % sides) * ring + j,
                    ((i + 1) % sides) * ring + (j + 1) % ring,
                    i * ring + (j + 1) % ring,
                )
            )
    return mesh(shot, v, f, mat, name, smooth_shade=True, **kw)


def lathe(shot, profile, mat=None, sides=64, name="lathe", **kw):
    """Spin a list of (radius, z) points around Z."""
    v, f = [], []
    n = len(profile)
    for i in range(sides):
        a = 2 * math.pi * i / sides
        v += [(r * math.cos(a), r * math.sin(a), z) for r, z in profile]
    for i in range(sides):
        for j in range(n - 1):
            a, b = i * n + j, ((i + 1) % sides) * n + j
            f.append((a, b, b + 1, a + 1))
    o = mesh(shot, v, f, mat, name, smooth_shade=True, **kw)
    o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def card(shot, w, h, mat=None, name="card", flip=False, cuts=1, **kw):
    """A flat, UV-mapped card in the XZ plane, facing -Y."""
    v, uv, f = [], [], []
    for j in range(cuts + 1):
        for i in range(cuts + 1):
            x, y = i / cuts, j / cuts
            v.append(((x - 0.5) * w, 0, (y - 0.5) * h))
            uv.append((1 - x if flip else x, y))
    for j in range(cuts):
        for i in range(cuts):
            a = j * (cuts + 1) + i
            f.append((a, a + 1, a + cuts + 2, a + cuts + 1))
    return mesh(shot, v, f, mat, name, uv=uv, **kw)


def cone_beam(shot, start, end, r0, r1, mat, name="beam", sides=64):
    a, b = Vector(start), Vector(end)
    axis = (b - a).to_track_quat("Z", "Y")
    length = (b - a).length
    v, uv, f = [], [], []
    for i in range(sides + 1):
        t = 2 * math.pi * i / sides
        for j, (r, z) in enumerate(((r0, 0), (r1, length))):
            v.append(a + axis @ Vector((r * math.cos(t), r * math.sin(t), z)))
            uv.append((i / sides, j))
    for i in range(sides):
        f.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    o = mesh(shot, v, f, mat, name, uv=uv, smooth_shade=True)
    o.visible_shadow = False
    return o


def tube(shot, points, radius, mat=None, name="tube", closed=False, smooth_path=True, **kw):
    d = bpy.data.curves.new(name, "CURVE")
    d.dimensions = "3D"
    d.bevel_depth = radius
    d.bevel_resolution = 4
    d.resolution_u = 8
    if smooth_path:
        s = d.splines.new("NURBS")
        s.points.add(len(points) - 1)
        for p, q in zip(s.points, points):
            p.co = (*q, 1)
        s.use_endpoint_u = not closed
        s.order_u = 4
    else:
        s = d.splines.new("POLY")
        s.points.add(len(points) - 1)
        for p, q in zip(s.points, points):
            p.co = (*q, 1)
    s.use_cyclic_u = closed
    if mat:
        d.materials.append(mat)
    return shot.add(d, name, **kw)


def text(shot, body, size, mat=None, font=SERIF, extrude=0.0, bevel=0.0, align="CENTER", spacing=1.0, name=None, **kw):
    d = bpy.data.curves.new(name or body[:16], "FONT")
    d.body = body
    d.font = bpy.data.fonts.load(str(font), check_existing=True)
    d.size = size
    d.extrude = extrude
    d.bevel_depth = bevel
    d.bevel_resolution = 2
    d.align_x = align
    d.align_y = "CENTER"
    d.space_character = spacing
    d.resolution_u = 6
    if mat:
        d.materials.append(mat)
    kw.setdefault("rot", (math.pi / 2, 0, 0))
    return shot.add(d, name or body[:16], **kw)


def neon(shot, body, size, mat, tube_radius=0.02, font=SANS, **kw):
    """Letter outlines traced in glass tubing."""
    o = text(shot, body, size, mat, font=font, **kw)
    o.data.fill_mode = "NONE"
    o.data.bevel_depth = tube_radius
    o.data.bevel_resolution = 3
    return o


def cloud(shot, points, make, mat, name="instances"):
    """Merge many tiny meshes into one. make(point, i) returns verts, faces."""
    v, f = [], []
    for i, p in enumerate(points):
        vv, ff = make(p, i)
        n = len(v)
        v += vv
        f += [tuple(k + n for k in face) for face in ff]
    return mesh(shot, v, f, mat, name)


def octa(p, r):
    x, y, z = p
    v = [(x + r, y, z), (x - r, y, z), (x, y + r, z), (x, y - r, z), (x, y, z + r), (x, y, z - r)]
    f = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    return v, f


def dust(shot, center, size, count, radius, mat, drift=(0.02, 0.01, 0.03), seed=3, layers=4):
    rng = random.Random(seed)
    for k in range(layers):
        pts = [tuple(c + (rng.random() - 0.5) * s for c, s in zip(center, size)) for _ in range(count // layers)]
        o = cloud(shot, pts, lambda p, i: octa(p, radius * (0.4 + rng.random() ** 3 * 1.7)), mat, "Dust")
        shot.bake(
            o,
            "location",
            lambda t, k=k: tuple(d * t * (0.6 + 0.4 * k) + 0.05 * s * wobble(t, k + i * 3, 0.3)
                                 for i, (d, s) in enumerate(zip(drift, size))),
            step=2,
        )


def rain(shot, area, height, count, speed, mat, length=0.35, width=0.0022, wind=0.12, seed=9, top=None):
    """One falling column of streaks. It is tall enough to never run out."""
    rng = random.Random(seed)
    travel = speed * (shot.seconds + 0.2)
    (x0, x1), (y0, y1) = area

    def streak(p, i):
        x, y, z = p
        l = length * (0.6 + rng.random() * 0.8)
        dx = wind * l
        w = width * (0.6 + rng.random())
        return (
            [(x - w, y, z), (x + w, y, z), (x + w + dx, y, z + l), (x - w + dx, y, z + l),
             (x, y - w, z), (x, y + w, z), (x + dx, y + w, z + l), (x + dx, y - w, z + l)],
            [(0, 1, 2, 3), (4, 5, 6, 7)],
        )

    pts = [(rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(0, height + travel)) for _ in range(count)]
    o = cloud(shot, pts, streak, mat, "Rain")
    shot.bake(o, "location", lambda t: (-wind * speed * t, 0, -speed * t))
    return o


def subdivide(o, levels):
    m = o.modifiers.new("Smooth", "SUBSURF")
    m.levels = m.render_levels = levels
    return o


def smooth_curve(points, n):
    """Catmull-Rom through points, sampled n times."""
    pts = [Vector(p) for p in points]
    out_pts = []
    for i in range(n):
        u = i / (n - 1) * (len(pts) - 1)
        k = min(int(u), len(pts) - 2)
        x = u - k
        p0, p1, p2, p3 = pts[max(k - 1, 0)], pts[k], pts[k + 1], pts[min(k + 2, len(pts) - 1)]
        out_pts.append(
            0.5 * (2 * p1 + (p2 - p0) * x + (2 * p0 - 5 * p1 + 4 * p2 - p3) * x * x + (3 * p1 - p0 - 3 * p2 + p3) * x**3)
        )
    return out_pts
