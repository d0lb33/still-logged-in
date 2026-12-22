"""Turn the Marlow exterior into phone geometry: merged, culled, unwrapped. Saves build/prepared.blend and build/live.json.
SCENE_ONLY=1 Blender -b --factory-startup -P prepare.py -- x"""
import json
import math
import os
import runpy
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parents[1]
LOOK = HERE.parent / "films" / "look"
os.environ["SCENE_ONLY"] = "1"
sys.path.insert(0, str(LOOK))
ns = runpy.run_path(str(LOOK / "marlow_front.py"))
G, D, C = ns["G"], ns["D"], bpy.context
print("built", len(bpy.data.objects), flush=True)

# More street, because the player can look round: terraces left and right along the road, and two lamps.
ns["terrace"]((-9.6 - 24, 0.7, G), 0, 8, 5)
ns["terrace"]((16.4, -3.05, G), 0, 6, 8)
for x, t in ((-10.6, 0.1), (17.6, 0.9)):
    ns["place"]("street_lamp_01", (x, -4.45, G), t, 1.12)
    d = bpy.data.lights.new("Lantern", "POINT")
    d.energy, d.color, d.shadow_soft_size = 420, ns["kelvin"](2350), 0.06
    ns["put"](d, "Lantern", (x, -4.45, G + 3.45))

inside = set(C.scene.objects)
for o in list(bpy.data.objects):  # the scanned models' master copies were never in the street
    if o not in inside:
        bpy.data.objects.remove(o)
for o in list(bpy.data.objects):
    if o.name.split(".")[0] in ("Rain", "Splashes", "Haze", "Sea", "Headland", "Town", "Post", "Rail_", "Filament") or "chain" in o.name:
        bpy.data.objects.remove(o)
C.view_layer.update()

DROP = ("Bulb", "Dead bulb", "Socket")
NEON = {"Name neon": 0, "Canopy neon": 1, "Header neon": 1}
GLASS = ("Door glass", "Transom glass")
GROUND = ("Road", "Side street", "Pavement")
FRONT = ("Canopy", "Corner reeds", "Opal", "Rail", "Bar", "Letters", "Header", "Letter trays", "Letter rims", "Soffit", "Clip", "Joint", "Transformer", "Cable")
STREET = ("Terrace", "Room", "Kerb", "Drain", "Leaf", "Stub")


def chunk(o):
    n = o.name.split(".")[0]
    p = o.matrix_world.translation
    if n in DROP or n in GLASS or n in GROUND or n in NEON:
        return None
    root = o
    while root.parent:
        root = root.parent
    if root.name.startswith("Terrace"):
        return "far" if root.location.y < 5 else "street"
    if root is not o or n.startswith(STREET):
        return "street"
    if n.startswith(FRONT) and p.y < -1 or n in ("Canopy", "Canopy roof", "Corner reeds", "Soffit", "Soffit rib") or n.startswith("Letter") or n.startswith("Header"):
        return "front"
    b = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if min(v.y for v in b) > 0.35 and max(v.z for v in b) < 4.25 and max(abs(v.x) for v in b) < 5.2:
        return "lobby"
    return "facade"


# ---------------------------------------------------------------- collect
groups, live = {}, {"bulbs": [], "neon": None, "lamps": []}
deps = C.evaluated_depsgraph_get()
for o in bpy.data.objects:  # lighter curves for the phone
    if o.type == "FONT":
        o.data.resolution_u = 5
        o.data.bevel_resolution = 1 if o.name.startswith("Name neon") else 2
    elif o.type == "CURVE":
        o.data.bevel_resolution = 1 if o.name.split(".")[0] in NEON else min(2, o.data.bevel_resolution)
    if o.type == "MESH" and len(o.data.polygons) > 9000 and ("lamp" in o.name or "hydrant" in o.name or "mirror" in o.name):
        m = o.modifiers.new("Lighter", "DECIMATE")
        m.ratio = 0.14
C.view_layer.update()
deps = C.evaluated_depsgraph_get()


def flat(o):
    m = bpy.data.meshes.new_from_object(o.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
    if not m or not m.polygons:
        return None
    m.transform(o.matrix_world)
    if o.matrix_world.determinant() < 0:
        m.flip_normals()
    if not m.uv_layers:
        m.uv_layers.new(name="UVMap")
    for l in m.uv_layers[1:]:
        m.uv_layers.remove(l)
    m.uv_layers[0].name = "UVMap"
    q = bpy.data.objects.new(o.name, m)
    return q


special, glass, panes = {0: [], 1: []}, [], []
for o in list(bpy.data.objects):
    n = o.name.split(".")[0]
    if o.type not in ("MESH", "CURVE", "FONT"):
        continue
    if n in ("Bulb",):
        dead = o.data.materials[0].name.startswith("Dead")
        live["bulbs"].append([*o.matrix_world.translation, *o.rotation_euler[:2], 0 if dead else 1])
        continue
    if n in NEON:
        special[NEON[n]].append(flat(o))
        continue
    if n in GLASS:
        b = [o.matrix_world @ Vector(c) for c in o.bound_box]
        glass.append([min(v.x for v in b), max(v.x for v in b), min(v.z for v in b), max(v.z for v in b), D - 0.01])
        continue
    k = chunk(o)
    if k:
        q = flat(o)
        if q:
            groups.setdefault(k, []).append(q)
for x, y, t in list(ns["LAMPS"]) + [(-10.6, -4.45, 0), (17.6, -4.45, 0)]:
    live["lamps"].append([x, y, G + 3.45])
live["glass"] = glass
baked = C.scene.collection


def join(name, objects):
    for o in C.selected_objects:
        o.select_set(False)
    for o in objects:
        baked.objects.link(o)
        o.select_set(True)
    C.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    o = C.view_layer.objects.active
    o.name = o.data.name = name
    return o


SMALL = {}
for k in ("far", "street"):  # window frames across the road never fill the screen
    for q in groups[k]:
        if ("window" in q.name or "door" in q.name or "crown" in q.name) and len(q.data.polygons) > 300:
            baked.objects.link(q)
            m = q.modifiers.new("Lighter", "DECIMATE")
            m.ratio = 0.3 if k == "far" else 0.5
            C.view_layer.update()
            keep = bpy.data.meshes.new_from_object(q.evaluated_get(C.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=C.evaluated_depsgraph_get())
            q.modifiers.clear()
            q.data = keep
            baked.objects.unlink(q)
chunks = {k: join("chunk " + k, v) for k, v in groups.items()}
tubes = {k: join(f"tube {k}", v) for k, v in special.items()}
for k, o in chunks.items():
    print(k, len(o.data.polygons), "faces", len(o.data.materials), "materials", flush=True)

# ---------------------------------------------------------------- drop what no one can ever see
EYES = [Vector((x, y, z)) for x in (-9, -4.5, 0, 4.5) for y in (-20, -14, -8) for z in (1.4, -1.5)]
PANES = ("Terrace glass", "Lantern glass")
verts, polys, base = [], [], 0
for o in chunks.values():
    m = o.data
    names = [x.name for x in m.materials]
    co = np.empty(len(m.vertices) * 3, np.float32)
    m.vertices.foreach_get("co", co)
    verts += [tuple(v) for v in co.reshape(-1, 3)]
    polys += [tuple(base + i for i in p.vertices) for p in m.polygons if not names[p.material_index].startswith(PANES)]
    base += len(m.vertices)
tree = BVHTree.FromPolygons(verts, polys)
del verts, polys


def seen(points, n):
    """1 if the front can be seen, -1 if only the back can, 0 if neither."""
    back = 0
    for e in EYES:
        for p in points:
            d = e - p
            side = 1 if n.dot(d) > 0 else -1
            if side < 0 and back:
                continue
            far = d.length
            d /= far
            if tree.ray_cast(p + d * 0.004 + n * (0.002 * side), d, far)[0] is None:
                if side > 0:
                    return 1
                back = -1
    return back


for k, o in chunks.items():
    bm = bmesh.new()
    bm.from_mesh(o.data)
    names = [x.name for x in o.data.materials]
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    step = {"front": 1.6, "facade": 2.3, "lobby": 3.0, "street": 3.0, "far": 4.0}[k]
    for axis in range(3):  # short pieces pack tightly, and their hidden parts can go
        co = [v.co[axis] for v in bm.verts]
        for t in np.arange(math.ceil(min(co) / step) * step + 0.013, max(co), step):
            way = Vector((0, 0, 0))
            way[axis] = 1
            cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=way * t, plane_no=way, dist=1e-5)
            bmesh.ops.split_edges(bm, edges=[e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
    gone, turned = [], []
    for f in bm.faces:
        c = f.calc_center_median()
        mat = names[f.material_index]
        pts = [c]
        if f.calc_area() > 0.002:
            pts += [c.lerp(v.co, 0.85) for v in f.verts][:6]
        if f.calc_area() > 0.5:
            pts += [c.lerp(v.co, 0.45) for v in f.verts][:6]
        side = seen(pts, f.normal)
        if not side:
            gone.append(f)
        elif side < 0:
            turned.append(f)
    before = len(bm.faces)
    bmesh.ops.reverse_faces(bm, faces=turned)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    # window glass is drawn live
    g = [f for f in bm.faces if names[f.material_index].startswith(PANES)]
    for f in g:
        if names[f.material_index].startswith("Terrace"):
            live.setdefault("panes", []).append([list(v.co) for v in f.verts])
    bmesh.ops.delete(bm, geom=g, context="FACES")
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    print(k, before, "->", len(o.data.polygons), "triangles", flush=True)

# ---------------------------------------------------------------- unwrap for light
for k, o in chunks.items():
    m = o.data
    m.uv_layers.new(name="Light")
    m.uv_layers.active = m.uv_layers["Light"]
    for s in C.selected_objects:
        s.select_set(False)
    o.select_set(True)
    C.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0007, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    m.uv_layers["UVMap"].active_render = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=0.0005, shape_method="CONVEX")
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(m.loops) * 2, np.float32)
    m.uv_layers["Light"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)
    used = np.abs(np.cross(uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0])).sum() / 2 if uv.shape[-1] == 3 else np.abs((uv[:, 1, 0] - uv[:, 0, 0]) * (uv[:, 2, 1] - uv[:, 0, 1]) - (uv[:, 1, 1] - uv[:, 0, 1]) * (uv[:, 2, 0] - uv[:, 0, 0])).sum() / 2
    area = sum(p.area for p in m.polygons)
    print(k, "area", round(area), "m2, uses", round(float(used) * 100), "% of the sheet,", round(math.sqrt(float(used) / area) * 4096), "texels a metre at 4096", flush=True)

# The originals stay to cast light and shadow; hide the ones the merged copies replace.
for o in list(bpy.data.objects):
    if o.type in ("MESH", "CURVE", "FONT") and not o.name.startswith(("chunk", "tube")):
        n = o.name.split(".")[0]
        if chunk(o):
            bpy.data.objects.remove(o)
(HERE / "build" / "live.json").write_text(json.dumps(live))
bpy.ops.file.make_paths_absolute()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "build" / "prepared.blend"), compress=False)
print("saved", flush=True)
