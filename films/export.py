"""Turn the Blender sets into files the game can light and draw itself.

blender -b --factory-startup -P films/export.py -- marlow tide pineglass

Each film becomes assets/worlds/FILM.world: one deflated block holding a JSON
header and a pool of buffers. Portrait and landscape are both built, and
anything they share is stored once. Animation is sampled at 24 fps and the game
interpolates it to the display rate.
"""
import hashlib
import json
import math
import os
import struct
import sys
import zlib
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import bake  # noqa: E402
import cuts  # noqa: E402
import kit  # noqa: E402

OUT = here.parent / "assets/worlds"
UP = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))  # Blender Z-up to Y-up
ONLY = [x for x in os.environ.get("ONLY", "").split(",") if x]  # try one set without the rest
SHARE = 5  # this many copies of a mesh become instances


class Pool:
    def __init__(self):
        self.data = bytearray()
        self.seen = {}

    def put(self, array):
        raw = array.tobytes()
        key = hashlib.sha1(raw).digest()
        if key not in self.seen:
            while len(self.data) % 4:
                self.data.append(0)
            self.seen[key] = len(self.data)
            self.data += raw
        return self.seen[key]


def tidy(x, places=5):
    if isinstance(x, (float, np.floating)):
        x = round(float(x), places)
        return int(x) if x == int(x) else x
    if isinstance(x, (list, tuple, np.ndarray)) or hasattr(x, "to_tuple"):
        return [tidy(v, places) for v in x]
    if isinstance(x, dict):
        return {k: tidy(v, places) for k, v in x.items()}
    return x


class Writer:
    def __init__(self):
        self.pool = Pool()
        self.meshes, self.mesh_ids = [], {}
        self.tracks, self.track_ids = [], {}
        self.materials, self.material_ids = [], {}
        self.images = []

    def track(self, rows):
        """rows: frames x channels. Constant channels cost nothing."""
        a = np.asarray(rows, dtype=np.float64)
        if a.ndim == 1:
            a = a[:, None]
        lo, hi = a.min(axis=0), a.max(axis=0)
        live = [i for i in range(a.shape[1]) if hi[i] - lo[i] > 1e-5 * max(1, abs(hi[i]))]
        if live:
            span = (hi - lo)[live]
            q = np.round((a[:, live] - lo[live]) / span * 65535).astype(np.uint16)
            # Differences between frames compress far better than positions.
            d = np.diff(q.astype(np.int32), axis=0, prepend=0).astype(np.int32) & 0xFFFF
            at = self.pool.put(d.T.astype(np.uint16))
            entry = dict(n=len(a), at=at, live=live, base=tidy(lo, 6), span=tidy(span, 7))
        else:
            entry = dict(n=len(a), base=tidy(lo, 6))
        key = json.dumps(entry)
        if key not in self.track_ids:
            self.track_ids[key] = len(self.tracks)
            self.tracks.append(entry)
        return self.track_ids[key]

    def mesh(self, p, n, uv, light=None):
        """Weld, quantise and store. p, n, uv have one row per triangle corner.

        light: optional corner colours, one rgb per lamp group, 0 to 1."""
        lo, hi = p.min(axis=0), p.max(axis=0)
        span = np.maximum(hi - lo, 1e-6)
        qp = np.round((p - lo) / span * 65535).astype(np.uint16)
        qn = np.round(np.clip(n, -1, 1) * 127).astype(np.int8)
        cols = [qp.astype(np.int32), qn.astype(np.int32)]
        extra = {}
        if uv is not None:
            ulo, uhi = uv.min(axis=0), uv.max(axis=0)
            uspan = np.maximum(uhi - ulo, 1e-6)
            qu = np.round((uv - ulo) / uspan * 65535).astype(np.uint16)
            cols.append(qu.astype(np.int32))
            extra = dict(uv0=tidy(ulo, 6), uv1=tidy(uspan, 6))
        rows = np.ascontiguousarray(np.concatenate(cols, axis=1))
        if light is not None:
            # Corners that share a vertex share the average of their light.
            _, back = np.unique(rows, axis=0, return_inverse=True)
            back = back.ravel()
            many = np.bincount(back)
            light = np.stack([np.bincount(back, light[:, c]) / many for c in range(light.shape[1])], axis=1)[back]
        _, first, index = np.unique(rows.view([("", rows.dtype)] * rows.shape[1]).ravel(), return_index=True, return_inverse=True)
        # Number vertices in the order the triangles meet them.
        order = np.argsort(first)
        rank = np.empty_like(order)
        rank[order] = np.arange(len(order))
        first, index = first[order], rank[index]
        count = len(first)
        delta = lambda q: (np.diff(q.astype(np.int32), axis=0, prepend=0) & 0xFFFF).astype(np.uint16)
        entry = dict(count=count, tris=len(index) // 3, p0=tidy(lo, 6), p1=tidy(span, 6), **extra)
        entry["p"] = self.pool.put(delta(qp[first]).T)
        entry["n"] = self.pool.put(qn[first].T)
        if uv is not None:
            entry["uv"] = self.pool.put(delta(qu[first]).T)
        if light is not None:
            q = np.round(np.sqrt(np.clip(light[first], 0, 1)) * 255).astype(np.int32)
            entry["glow"] = self.pool.put((np.diff(q, axis=0, prepend=0) & 0xFF).astype(np.uint8).T)
            entry["groups"] = light.shape[1] // 3
        idx = np.diff(index.astype(np.int64), prepend=0)
        entry["i"] = self.pool.put(idx.astype(np.int32))
        key = json.dumps(entry)
        if key not in self.mesh_ids:
            self.mesh_ids[key] = len(self.meshes)
            self.meshes.append(entry)
        return self.mesh_ids[key]

    def image(self, node):
        name = Path(bpy.path.abspath(node.image.filepath)).stem
        if name not in self.images:
            self.images.append(name)
        return name


def curves_of(tree):
    """Paths in a node tree that are animated."""
    data = tree.animation_data
    if not data or not data.action:
        return []
    found = set()
    for layer in data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                found |= {c.data_path for c in bag.fcurves}
    return sorted(found)


def surface(w, m, samples):
    """Describe a material the way the game's shaders expect it."""
    t = m.node_tree
    d = {}
    b = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None)
    e = next((n for n in t.nodes if n.type == "EMISSION"), None)
    if m.get("fx"):
        d["fx"] = m["fx"]
    if b:
        v = lambda k: b.inputs[k].default_value
        d["color"] = tidy(list(v("Base Color"))[:3])
        d["rough"], d["metal"] = tidy(v("Roughness")), tidy(v("Metallic"))
        for key, socket in (("coat", "Coat Weight"), ("sheen", "Sheen Weight"), ("glass", "Transmission Weight")):
            if v(socket) > 0:
                d[key] = tidy(v(socket))
        if v("Alpha") < 1:
            d["alpha"] = tidy(v("Alpha"))
        if v("Emission Strength") > 0 or m.name in samples:
            d["glow"] = tidy(list(v("Emission Color"))[:3])
            d["power"] = tidy(v("Emission Strength"))
        s = list(m.get("surface", [0, 1, 0]))
        if s[0]:
            d["grain"] = tidy([s[0], s[1]])
        if s[2]:
            d["mottled"] = tidy([s[2], s[1] / 5])
        for link in t.links:
            if link.from_node.type != "TEX_IMAGE":
                continue
            name = w.image(link.from_node)
            if link.to_node == b:
                d[{"Base Color": "map", "Emission Color": "light", "Alpha": "cut"}[link.to_socket.name]] = name
            elif link.to_socket.name in ("Factor", "Fac", "Factor_Float") or link.to_node.type == "MIX":
                d["dial"] = name
    elif e:
        d["glow"] = tidy(list(e.inputs[0].default_value)[:3])
        d["power"] = tidy(e.inputs[1].default_value)
        d["unlit"] = True
    for key in ("speed", "power", "falloff"):
        if key in m:
            d["amount" if key == "power" else key] = tidy(m[key])
    for channel, rows in samples.get(m.name, {}).items():
        d.setdefault("tracks", {})[channel] = w.track(rows)
    key = json.dumps(d, sort_keys=True)
    if key not in w.material_ids:
        w.material_ids[key] = len(w.materials)
        w.materials.append(d)
    return w.material_ids[key]


def corners(me, slot):
    """Triangle corners for one material slot."""
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    if not n:
        return None
    loops = np.empty(n * 3, np.int32)
    me.loop_triangles.foreach_get("loops", loops)
    mats = np.empty(n, np.int32)
    me.loop_triangles.foreach_get("material_index", mats)
    if len(me.materials) > 1:
        loops = loops.reshape(-1, 3)[mats == slot].ravel()
        if not len(loops):
            return None
    verts = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", verts)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    normals = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", normals)
    uv = None
    if me.uv_layers:
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers.active.uv.foreach_get("vector", uv)
        uv = uv.reshape(-1, 2)[loops].astype(np.float64)
    return co.reshape(-1, 3)[verts[loops]].astype(np.float64), normals.reshape(-1, 3)[loops].astype(np.float64), uv


def place(part, m):
    p, n, uv = part
    a = np.array(m)
    q = p @ a[:3, :3].T + a[:3, 3]
    k = n @ np.linalg.inv(a[:3, :3])
    k /= np.maximum(np.linalg.norm(k, axis=1, keepdims=True), 1e-9)
    if np.linalg.det(a[:3, :3]) < 0:
        q, k = q.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3), k.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3)
        uv = uv.reshape(-1, 3, 2)[:, ::-1].reshape(-1, 2) if uv is not None else None
    return q, k, uv


def pose(m, last):
    loc, rot, size = m.decompose()
    if last is not None and last.dot(rot) < 0:
        rot.negate()
    return [*loc, rot.x, rot.y, rot.z, rot.w, *size], rot


def export_shot(w, shot, share=None):
    scene = shot.scene
    bpy.context.window.scene = scene
    for o in scene.objects:
        # Beads of water only need to look round. The shader bends the light.
        for mod in o.modifiers:
            if mod.type == "SUBSURF" and o.name.split(".")[0] in ("Drops", "Drizzle"):
                mod.levels = mod.render_levels = 1
    solid = [o for o in scene.objects if o.type in ("MESH", "CURVE", "FONT") and not o.name.startswith("Fog")]
    lights = [o for o in scene.objects if o.type == "LIGHT"]
    used = {s.material.name: s.material for o in solid for s in o.material_slots if s.material}
    sockets = []
    for name, m in used.items():
        for path in curves_of(m.node_tree):
            node = path.split('"')[1]
            channel = "burn" if node == "burn" else "power" if node in ("power", "Emission", "Principled BSDF") else None
            if channel:
                sockets.append((name, channel, m.node_tree, path))
    frames = range(1, shot.frames + 2)
    poses, last = defaultdict(list), {}
    shown = defaultdict(list)
    samples = defaultdict(lambda: defaultdict(list))
    energy, camera, sky = defaultdict(list), [], []
    cam = scene.camera
    bg = shot.sky.nodes["Background"]
    for f in frames:
        scene.frame_set(f)
        for o in (*solid, *lights, cam):
            row, last[o.name] = pose(UP @ o.matrix_world, last.get(o.name))
            poses[o.name].append(row)
        for o in solid:
            shown[o.name].append(0 if o.hide_render else 1)
        for name, channel, tree, path in sockets:
            samples[name][channel].append(tree.path_resolve(path))
        for o in lights:
            energy[o.name].append(o.data.energy)
        camera.append([*poses[cam.name][-1][:7], cam.data.lens, cam.data.dof.focus_distance if cam.data.dof.use_dof else 0])
        sky.append([*list(bg.inputs[0].default_value)[:3], bg.inputs[1].default_value])

    scene.frame_set(1)
    graph = bpy.context.evaluated_depsgraph_get()
    still, instances, single = defaultdict(list), defaultdict(list), []
    copies = defaultdict(list)
    for o in solid:
        if not any(shown[o.name]):
            continue
        rows = np.array(poses[o.name])
        moves = bool((np.ptp(rows, axis=0) > 1e-5).any())
        blink = w.track(shown[o.name]) if not all(shown[o.name]) else None
        flags = (0 if o.visible_shadow else 1) | (0 if o.visible_camera else 2)
        ev = o.evaluated_get(graph)
        me = ev.to_mesh()
        if not me:
            continue
        for slot, s in enumerate(o.material_slots or []):
            part = corners(me, slot)
            if part is None or not s.material:
                continue
            mat = surface(w, s.material, samples)
            shape = hashlib.sha1(np.round(part[0], 4).tobytes() + part[1].astype(np.float16).tobytes()).hexdigest()
            copies[(shape, mat, blink, flags)].append((o, part, rows, moves))
        ev.to_mesh_clear()
    draws, owners, fixed = [], {}, set()
    for (shape, mat, blink, flags), group in copies.items():
        base = dict(m=mat)
        if blink is not None:
            base["show"] = blink
        if flags:
            base["flags"] = flags
        if len(group) >= SHARE and len(group[0][1][0]) > 60:
            entry = dict(base, g=w.mesh(*group[0][1]))
            entry["poses"] = [w.track(rows if moves else rows[:1]) for _, _, rows, moves in group]
            draws.append(entry)
            continue
        for o, part, rows, moves in group:
            if moves:
                draws.append(dict(base, g=w.mesh(*part), poses=[w.track(rows)]))
            else:
                world = UP @ o.matrix_world
                still[(mat, blink, flags, part[2] is not None)].append(place(part, world))
                owners[mat] = next(s.material for s in o.material_slots if s.material and surface(w, s.material, samples) == mat)
                fixed.add(o)
    pieces = []
    eye = np.array(camera[0][:3])
    for (mat, blink, flags, has_uv), parts in still.items():
        p = np.concatenate([x[0] for x in parts])
        n = np.concatenate([x[1] for x in parts])
        uv = np.concatenate([x[2] for x in parts]) if has_uv else None
        d = w.materials[mat]
        lit = share and blink is None and not flags and not d.get("unlit") and d.get("fx") in (None, "road", "caustics") and d.get("alpha", 1) == 1 and not d.get("glass")
        pieces.append((mat, blink, flags, p, n, uv, lit))
    light, groups = {}, []
    if share:
        # Loosen the grid until the whole set fits what a phone can carry.
        while True:
            cutup = [bake.split(p, n, uv, eye, share) if lit else (p, n, uv) for _, _, _, p, n, uv, lit in pieces]
            if sum(len(x[0]) for x in cutup) < bake.BUDGET * 3 or share > 0.5:
                break
            share *= 1.25
        pieces = [(*x[:3], *bake.solid(*c), x[6]) for x, c in zip(pieces, cutup)]
        moving = {o for o in solid if o in fixed or np.ptp(np.array(poses[o.name]), axis=0).max() > 1e-5 or not all(shown[o.name])}
        # Glowing things that move still light the room from where they start.
        moving -= {o for o in solid if o not in fixed and any("power" in samples.get(s.material.name, {}) for s in o.material_slots if s.material)}
        recorded = bake.bake(shot, [(owners[x[0]], x[3], x[4]) for x in pieces], moving, lights, energy, samples, used, sky)
        for g, layers in recorded:
            values = np.concatenate([x for x, piece in zip(layers, pieces) if piece[6]])
            top = max(float(np.percentile(values, 99.9)) * 1.15, 1e-4)
            for i, x in enumerate(layers):
                light.setdefault(i, []).append(x / top)
            groups.append(dict(scale=tidy(top), dim=w.track([1.0] if g["steady"] else list(g["shape"]))))
    for i, (mat, blink, flags, p, n, uv, lit) in enumerate(pieces):
        entry = dict(m=mat, g=w.mesh(p, n, uv, np.concatenate(light[i], axis=1) if lit and i in light else None))
        if blink is not None:
            entry["show"] = blink
        if flags:
            entry["flags"] = flags
        draws.append(entry)
    lamps = []
    for o in lights:
        d = o.data
        entry = dict(kind=d.type.lower(), name=o.name.split(".")[0], color=tidy(list(d.color)), pose=w.track(np.array(poses[o.name])[:, :7]), energy=w.track(energy[o.name]))
        if d.type == "AREA":
            entry["size"] = tidy([d.size, d.size_y if d.shape == "RECTANGLE" else d.size])
        elif d.type == "SUN":
            entry["size"] = tidy(d.angle)
        else:
            entry["size"] = tidy(d.shadow_soft_size)
        if d.type == "SPOT":
            entry["cone"], entry["blend"] = tidy(d.spot_size), tidy(d.spot_blend)
        if not o.visible_glossy:
            entry["dull"] = 1
        lamps.append(entry)
    out = dict(
        frames=shot.frames,
        exposure=tidy(scene.view_settings.exposure),
        fstop=tidy(cam.data.dof.aperture_fstop) if cam.data.dof.use_dof else 0,
        camera=w.track(camera),
        sky=w.track(sky),
        draws=draws,
        lights=lamps,
    )
    if groups:
        out["groups"] = groups
    if getattr(shot, "evening", False):
        out["evening"] = True
    air = getattr(shot, "air", None)
    if air:
        x, y, z = air["at"]
        sx, sy, sz = air["size"]
        out["air"] = tidy(dict(density=air["density"], color=air["color"], at=[x, z, -y], size=[sx, sz, sy], anisotropy=air["anisotropy"], patchy=air["patchy"]))
    return out


def export(film):
    import importlib

    w = Writer()
    shapes = {}
    for shape in ("tall", "wide"):
        kit.portrait = shape == "tall"
        module = importlib.import_module(film)
        shots = {}
        for build in module.SHOTS:
            name = build.__name__
            if ONLY and name not in ONLY:
                continue
            shots[name] = export_shot(w, build(), bake.BAKED.get(film, {}).get(name))
            d = shots[name]["draws"]
            tris = sum(w.meshes[x["g"]]["tris"] * len(x.get("poses", [0])) for x in d)
            print(f"WORLD {film} {shape} {name:10} {len(d):4} draws {tris:7} tris {len(shots[name]['lights'])} lights", flush=True)
        shapes[shape] = shots
        bpy.ops.wm.read_factory_settings(use_empty=False)
    rows, total = cuts.timeline(film)
    head = dict(film=film, fps=kit.FPS, frames=total, cuts=[dict(shot=n, at=a, count=c, overlap=o) for n, a, c, o in rows],
                images=w.images, materials=w.materials, meshes=w.meshes, tracks=w.tracks, shapes=shapes)
    text = json.dumps(head, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    raw = struct.pack("<4sI", b"SLIW", len(text)) + text + bytes(w.pool.data)
    if ONLY:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    packed = zlib.compress(raw, 9)
    (OUT / f"{film}.world").write_bytes(packed)
    print(f"WORLD {film} {len(raw) / 1e6:.1f} MB raw, {len(packed) / 1e6:.2f} MB packed, {len(w.materials)} materials, {len(w.meshes)} meshes, images {w.images}", flush=True)


for film in sys.argv[sys.argv.index("--") + 1 :] or list(cuts.CUTS):
    export(film)
