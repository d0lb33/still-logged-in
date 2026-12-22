"""Bake the prepared scene's ray-traced light into sheets, one per light layer, and write geometry for the phone.
Blender -b build/prepared.blend -P bake.py -- [size] [samples] [what,what...]   what: front facade lobby street far ground sky lut mesh"""
import json
import math
import struct
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1 :]
SIZE, SAMPLES = int(args[0]), int(args[1])
HERE = Path(__file__).resolve().parents[1]
RAW = HERE / "build" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
CHUNKS = ("front", "facade", "lobby", "street", "far")
WHAT = args[2].split(",") if len(args) > 2 else [*CHUNKS, "ground", "sky", "lut", "mesh"]
C, S = bpy.context, bpy.context.scene
prefs = C.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "METAL"
prefs.kernel_optimization_level = "OFF"
c = S.cycles
c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = "GPU", SAMPLES, True, 0.01
c.sample_clamp_indirect, c.use_light_tree = 6, True
# The view the glossy light is baked from: the still's camera.
cam = bpy.data.cameras.new("Home")
eye = bpy.data.objects.new("Home", cam)
S.collection.objects.link(eye)
eye.location = (-6.0, -17.6, 1.5)
eye.rotation_euler = (Vector((1.5, 0, 4.0)) - eye.location).to_track_quat("-Z", "Y").to_euler()
S.camera = eye
S.render.bake.view_from = "ACTIVE_CAMERA"

# ---------------------------------------------------------------- light layers
LAYERS = ("night", "neon", "house")
NIGHT_LAMPS = ("Room", "Far windows", "street_lamp")


def mat_layer(m):
    if m.name.startswith(NIGHT_LAMPS):
        return "night"
    return "neon" if "neon" in m.name.lower() else "house"


def light_layer(o):
    r, g, b = o.data.color
    if o.data.type == "POINT" or r < 0.5 or o.location.x < -10:
        return "night"
    return "neon" if g < 0.15 else "house"


emitters = []
for m in bpy.data.materials:
    if not m.node_tree:
        continue
    for n in m.node_tree.nodes:
        k = "Emission Strength" if n.type == "BSDF_PRINCIPLED" else "Strength" if n.type == "EMISSION" else None
        if k and (n.inputs[k].is_linked or n.inputs[k].default_value > 0):
            links = n.inputs[k].links
            emitters.append((m, n.inputs[k], links[0].from_socket if links else None, n.inputs[k].default_value))
lights = [o for o in bpy.data.objects if o.type == "LIGHT"]
background = S.world.node_tree.nodes["Background"].inputs[1]
SKY = background.default_value


def only(layer):
    for m, socket, source, value in emitters:
        for l in list(socket.links):
            m.node_tree.links.remove(l)
        on = mat_layer(m) == layer
        socket.default_value = value if on else 0.0
        if on and source:
            m.node_tree.links.new(source, socket)
    for o in lights:
        o.hide_render = light_layer(o) != layer
    background.default_value = SKY if layer == "night" else 0.0


def target(o, image):
    for m in o.data.materials:
        n = m.node_tree.nodes.get("BAKE") or m.node_tree.nodes.new("ShaderNodeTexImage")
        n.name, n.image = "BAKE", image
        m.node_tree.nodes.active = n
        for x in m.node_tree.nodes:
            x.select = x.name == "BAKE"


def save(image, path):
    image.filepath_raw = str(path)
    image.file_format = "OPEN_EXR"
    image.save()


def bake(o, size, kind, passes, path, samples, margin=5):
    t = time.time()
    im = bpy.data.images.new("sheet", size, size, float_buffer=True, alpha=True)
    im.colorspace_settings.name = "Non-Color"
    target(o, im)
    for s in C.selected_objects:
        s.select_set(False)
    o.select_set(True)
    C.view_layer.objects.active = o
    c.samples = samples
    kw = dict(pass_filter=passes) if passes else {}
    bpy.ops.object.bake(type=kind, use_clear=True, margin=margin, margin_type="EXTEND", **kw)
    save(im, path)
    bpy.data.images.remove(im)
    print("baked", path.name, round(time.time() - t, 1), "s", flush=True)


def denoise(noisy, albedo, normal, out, size):
    """Open Image Denoise, guided by the crisp colour and shape so texture survives."""
    tree = bpy.data.node_groups.new("Clean", "CompositorNodeTree")
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    dn, end = tree.nodes.new("CompositorNodeDenoise"), tree.nodes.new("NodeGroupOutput")
    loaded = []
    for name, p in (("Image", noisy), ("Albedo", albedo), ("Normal", normal)):
        if p:
            n = tree.nodes.new("CompositorNodeImage")
            n.image = bpy.data.images.load(str(p), check_existing=False)
            n.image.colorspace_settings.name = "Non-Color"
            loaded.append(n.image)
            tree.links.new(n.outputs["Image"], dn.inputs[name])
    tree.links.new(dn.outputs[0], end.inputs[0])
    old = S.render.engine, S.camera
    S.compositing_node_group = tree
    S.render.use_compositing = True
    S.render.resolution_x = S.render.resolution_y = size
    S.render.resolution_percentage = 100
    S.render.image_settings.file_format, S.render.image_settings.color_depth = "OPEN_EXR", "16"
    S.render.filepath = str(out)
    # Nothing to render: every object hidden, one sample, the compositor replaces the picture.
    shown = [o for o in S.objects if not o.hide_render]
    for o in shown:
        o.hide_render = True
    eye.hide_render = False
    S.render.engine = "BLENDER_WORKBENCH"
    bpy.ops.render.render(write_still=True)
    S.render.engine = old[0]
    for o in shown:
        o.hide_render = False
    S.compositing_node_group = None
    bpy.data.node_groups.remove(tree)
    for i in loaded:
        bpy.data.images.remove(i)


def layers_of(o, name, size, kind, passes, samples, guide=True):
    a = n = None
    if guide:
        a, n = RAW / f"{name}-albedo.exr", RAW / f"{name}-normal.exr"
        only("house")
        bake(o, size, "DIFFUSE", {"COLOR"}, a, 12)
        bake(o, size, "NORMAL", None, n, 12)
    for layer in LAYERS:
        only(layer)
        raw = RAW / f"{name}-{layer}-raw.exr"
        bake(o, size, kind, passes, raw, samples)
        denoise(raw, a, n, RAW / f"{name}-{layer}.exr", size)


# ---------------------------------------------------------------- the merged building and street
FULL = {"EMIT", "DIRECT", "INDIRECT", "COLOR", "DIFFUSE", "GLOSSY", "TRANSMISSION"}
for name in CHUNKS:
    if name in WHAT:
        o = bpy.data.objects["chunk " + name]
        layers_of(o, name, SIZE // 2 if name == "lobby" else SIZE, "COMBINED", FULL, SAMPLES)

# ---------------------------------------------------------------- the ground: light alone, plus where the water lies
X0, Y0, SPAN = -20.0, -24.0, 44.0
if "ground" in WHAT:
    grounds = [o for o in bpy.data.objects if o.name.split(".")[0] in ("Road", "Side street", "Pavement")]
    tar = next(m for m in bpy.data.materials if m.name == "Asphalt")
    v = [(X0, Y0, 0), (X0 + SPAN, Y0, 0), (X0 + SPAN, -4.9, 0), (X0, -4.9, 0), (X0, -4.9, 0.16), (9.3, -4.9, 0.16), (9.3, Y0 + SPAN, 0.16), (X0, Y0 + SPAN, 0.16),
         (9.3, -4.9, 0), (14, -4.9, 0), (14, Y0 + SPAN, 0), (9.3, Y0 + SPAN, 0), (14, -4.9, 0.16), (X0 + SPAN, -4.9, 0.16), (X0 + SPAN, Y0 + SPAN, 0.16), (14, Y0 + SPAN, 0.16)]
    d = bpy.data.meshes.new("Floor")
    d.from_pydata([(a, b, z + 0.003) for a, b, z in v], [], [(0, 1, 2, 3), (4, 5, 6, 7), (8, 9, 10, 11), (12, 13, 14, 15)])
    uv = d.uv_layers.new(name="Light")
    for l in d.loops:
        p = d.vertices[l.vertex_index].co
        uv.data[l.index].uv = ((p.x - X0) / SPAN, (p.y - Y0) / SPAN)
    floor = bpy.data.objects.new("Floor", d)
    S.collection.objects.link(floor)
    plain = bpy.data.materials.new("Plain")
    plain.use_nodes = True
    plain.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.05, 0.05, 0.05, 1)
    plain.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
    d.materials.append(plain)
    for o in grounds:
        o.hide_render = True
    layers_of(floor, "ground", 1024, "DIFFUSE", {"DIRECT", "INDIRECT"}, max(SAMPLES, 256), guide=False)
    # The lie of the water, from the same noise the still uses (its fine stone height is added on the phone).
    sys.path.insert(0, str(HERE.parent / "films" / "look"))
    from lib import Graph
    g = Graph("Water map")
    flat = g.stretch((1, 1, 0))
    low = g.add(g.mul(g.noise(0.42, 5, 0.5, flat, 0.6), 9.0), g.mul(g.noise(4, 7, 0.6, flat), 1.5))
    ty = g.split()[1]
    road = g.sub(low, g.mul(g.mul(g.fit(ty, -12.6, -14.4), g.fit(ty, -18.5, -16.8)), 1.85))
    film = g.fit(g.noise(1.7, 9, 0.68, flat, 0.5), 0.36, 0.64)
    dirt = g.fit(g.noise(0.9, 8, 0.65, flat), 0.5, 0.7)
    paint = g.node("CombineColor", {0: g.mul(road, 0.1), 1: film, 2: dirt}).outputs[0]
    g.finish(g.node("Emission", {0: paint, 1: 1.0}).outputs[0])
    d.materials[0] = g.mat
    bake(floor, 2048, "EMIT", None, RAW / "water.exr", 8, 0)
    d.materials[0] = plain
    bpy.data.objects.remove(floor)
    for o in grounds:
        o.hide_render = False

# ---------------------------------------------------------------- sky
if "sky" in WHAT:
    only("night")
    shown = [o for o in S.objects if o.type != "CAMERA" and not o.hide_render]
    for o in shown:
        o.hide_render = True
    pan = bpy.data.cameras.new("Pan")
    po = bpy.data.objects.new("Pan", pan)
    S.collection.objects.link(po)
    po.rotation_euler = (math.pi / 2, 0, 0)
    pan.type, pan.panorama_type = "PANO", "EQUIRECTANGULAR"
    S.camera = po
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 4096, 2048, 100
    S.render.image_settings.file_format, S.render.image_settings.color_depth = "OPEN_EXR", "16"
    S.render.filepath = str(RAW / "sky.exr")
    c.samples = 16
    bpy.ops.render.render(write_still=True)
    S.camera = eye
    for o in shown:
        o.hide_render = False

# ---------------------------------------------------------------- Blender's own film response as a table, white balance included
if "lut" in WHAT:
    N = 48
    lo, hi = -11.0, 6.0  # stops around 1.0
    v = 2.0 ** (lo + (hi - lo) * np.arange(N) / (N - 1))
    v[0] = 0
    px = np.ones((N, N * N, 4), np.float32)
    px[..., 0] = np.tile(v, N)[None, :]
    px[..., 1] = v[:, None]
    px[..., 2] = np.repeat(v, N)[None, :]
    im = bpy.data.images.new("lut", N * N, N, float_buffer=True)
    im.pixels.foreach_set(px.ravel())
    S.render.image_settings.file_format, S.render.image_settings.color_depth = "PNG", "16"
    im.save_render(str(RAW / "lut.png"), scene=S)
    print("lut", S.view_settings.look, S.view_settings.exposure, S.view_settings.white_balance_temperature, flush=True)

# ---------------------------------------------------------------- geometry
if "mesh" in WHAT:
    out = HERE / "build" / "scene.mesh"
    parts = []

    def write(name, o, uv_name):
        m = o.data
        m.calc_loop_triangles()
        n = len(m.loops)
        vi = np.empty(n, np.int32)
        m.loops.foreach_get("vertex_index", vi)
        co = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)[vi]
        no = np.empty(n * 3, np.float32)
        m.corner_normals.foreach_get("vector", no)
        no = no.reshape(-1, 3)
        uv = np.zeros((n, 2), np.float32)
        if uv_name:
            t = np.empty(n * 2, np.float32)
            m.uv_layers[uv_name].data.foreach_get("uv", t)
            uv = t.reshape(-1, 2)
        tri = np.empty(len(m.loop_triangles) * 3, np.int32)
        m.loop_triangles.foreach_get("loops", tri)
        rec = np.zeros(n, dtype=[("p", "<f4", 3), ("n", "i1", 4), ("uv", "<u2", 2)])
        rec["p"], rec["n"][:, :3] = co, np.clip(np.round(no * 127), -127, 127)
        rec["uv"] = np.clip(np.round(uv * 65535), 0, 65535)
        u, inv = np.unique(rec, return_inverse=True)
        idx = inv.reshape(-1)[tri].astype("<u4")
        # keep neighbours together so the chip's vertex cache works
        order = np.full(len(u), -1, np.int64)
        first = np.unique(idx, return_index=True)
        order[first[0][np.argsort(first[1])]] = np.arange(len(first[0]))
        back = np.argsort(order)
        parts.append((name, u[back].tobytes(), len(u), order[idx].astype("<u4").tobytes(), len(idx)))
        print(name, len(u), "vertices", len(idx) // 3, "triangles", flush=True)

    for k in CHUNKS:
        write(k, bpy.data.objects["chunk " + k], "Light")
    write("name", bpy.data.objects["tube 0"], None)
    write("trim", bpy.data.objects["tube 1"], None)
    head = json.dumps([dict(name=n, vertices=vc, indices=ic) for n, _, vc, _, ic in parts]).encode()
    head += b" " * (-len(head) % 4)
    with open(out, "wb") as f:
        f.write(struct.pack("<I", len(head)) + head)
        for _, vb, _, ib, _ in parts:
            f.write(vb + ib)
    print("mesh", out.stat().st_size // 1000, "kB", flush=True)
print("DONE", flush=True)
