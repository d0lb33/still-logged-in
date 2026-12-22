"""The kit for things that move about the city: cars, a bus, a bin that gets hit. A file in things/ imports this, models, and ends with finish().

  SHOT=front RES=1600 SAMPLES=64 Blender -b --factory-startup -P things/halden.py

The origin is on the ground under the middle; the thing faces -Y; x is its left-to-right as you look at its nose from the front... so the driver (left-hand drive) sits at +x.
Its light comes from wherever it is in the city, so only shade (how open each spot is to the sky) is baked. For looking, shots are lit by the approved night: a studio of lamps over wet tarmac."""
import json
import os
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit as K  # noqa: E402
from kit import *  # noqa: E402,F401,F403
from kit import C, MATS, ROOT, meta  # noqa: E402
import city  # noqa: E402

LAYERS = ("white", "lamps", "brake", "blink")      # glow() layers: lamps = head, tail, plate, dash; brake; blink = indicators


def thing(name):
    zone("things/" + name, layers=LAYERS, exposure=0.3, kelvin_=4100)
    meta["thing"] = name


def part(name, objects, pivot, axis=(1, 0, 0)):
    """A part that turns or swings about `axis` through `pivot`. A car needs: wheel.fl wheel.fr wheel.rl wheel.rr (axis x, at the hub); the player's car also
    steering (axis along its column), door.fl (axis z at the hinge), wiper.l wiper.r, needle.speed needle.rev (axes along their pins)."""
    node(name, objects, pivot)
    meta["nodes"][name]["axis"] = list(axis)


def studio():
    """A wet street corner at night to look at the thing in. Never saved with it."""
    made = {o.name for o in bpy.data.objects}
    city._sky()
    tar = city._wet("Wet tar", "tar", (0.026, 0.027, 0.029))
    box(0, 0, -0.1, 60, 60, 0.1, tar, 0, "Floor")
    wall = mat("Studio brick", "worn_brick_wall", 2.1, (0.12, 0.06, 0.045), (0.25, 0.9), coat=0.2)
    box(0, 14, 0, 60, 1, 9, wall, 0, "Wall"); box(-16, 0, 0, 1, 40, 9, wall, 0, "Wall")
    for x, y in ((-6, -7), (7, 5), (6, -16), (-8, 9)):
        city.lamp_light("tall", x, y, 0, 180 if y > 0 else 0)
        box(x, y, 7.5, 0.7, 0.3, 0.05, glow("Studio lamp", city.SODIUM, 60, "white"), 0.01, "Lamp")
    for i in range(6):
        box(-9 + i * 3.4, 13.45, 1.0, 2.2, 0.04, 2.3, glow("Studio shop", kelvin(3300), 3.0, "white"), 0, "Shop")
    for o in bpy.data.objects:
        if o.name not in made:
            o.name = "Backdrop " + o.name


def finish(parked=14000):
    """Saves the thing, then a light version of it standing still (interior and tiny parts dropped, about `parked` triangles) for parking in the streets."""
    if not meta["probes"]:
        probe((0, 0, 1), (-3, -3, 0), (3, 3, 3))
    names = {o.name for o in bpy.data.objects}
    shots, os.environ["SHOT"] = os.environ.get("SHOT", ""), ""
    K.finish()
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in C.scene.objects if o.type == "MESH")
    print("THING", meta["thing"], tris, "triangles", sorted(meta.get("nodes", {})), flush=True)
    if shots:
        studio()
        C.view_layer.update()
        for o in C.scene.objects:
            if o.name.startswith("Backdrop") and o.type == "MESH":
                K._tile(o, o.data)
        s = C.scene
        out = ROOT / "build/things" / meta["thing"]
        for name in shots.split(","):
            q = K._shots[name]
            w = int(os.environ.get("RES", 1280)); a, b = q["res"]
            s.render.resolution_x, s.render.resolution_y = (w, round(w * b / a)) if a >= b else (round(w * a / b), w)
            K.dim(q["layers"])
            lib.camera(q["eye"], q["aim"], q["lens"], q["fstop"], level=False)
            s.camera.data.clip_start = 0.02
            lib.develop(str(out / (name + ".png")), 0.06, 0.01, 0.2)
        bpy.ops.wm.open_mainfile(filepath=str(out / "scene.blend"))
    if parked and os.environ.get("SAVE", "1") == "1":
        _park(parked)


def _park(budget):
    s = C.scene
    book = json.loads(s["mats"])
    out = Path(bpy.data.filepath).parent
    keep = []
    for o in list(s.objects):
        if o.type != "MESH":
            continue
        size = max(o.dimensions)
        if o.get("inside") or size < 0.05:
            bpy.data.objects.remove(o); continue
        keep.append(o)
    total = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in keep)
    C.view_layer.update()
    for o in keep:
        o.data = o.data.copy()
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if total > budget and n > 60:
            m = o.modifiers.new("Less", "DECIMATE"); m.ratio = max(0.02, budget / total); m.use_collapse_triangulate = True
    deps = C.evaluated_depsgraph_get()
    for o in keep:
        if o.modifiers:
            d = bpy.data.meshes.new_from_object(o.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
            o.modifiers.clear(); o.data = d
        w = o.matrix_world.copy(); o.parent = None; o.matrix_world = w
        for k in ("node", "reach"):
            if k in o:
                del o[k]
    for o in list(s.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    n = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in s.objects)
    # a parked car has its lamps off
    for k, q in book.items():
        if q.get("kind") == "glow":
            q.update(kind="solid", files={}, tile=1.0, color=[0.10, 0.02, 0.01] if q["color"][0] > 2 * q["color"][2] else [0.35, 0.35, 0.34], rough=[0.15, 0.15], metal=0.0, normal=1.0, coat=0.5, sheen=0.0, mirror=0.0, turn=0, grain=False, own=False, vary=False, emit=None)
            m = bpy.data.materials.get(k)
            if m:
                t = m.node_tree; t.nodes.clear()
                b, e = t.nodes.new("ShaderNodeBsdfPrincipled"), t.nodes.new("ShaderNodeOutputMaterial")
                b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*q["color"], 1), 0.15
                t.links.new(b.outputs[0], e.inputs[0]); m["layer"] = ""
    (out / "parked.json").write_text(json.dumps(book))
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "parked.blend"), compress=True, copy=True)
    print("PARKED", n, "triangles", flush=True)
