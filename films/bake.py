"""Work out how every lamp lights a set, once, with Cycles.

Each lamp (or run of lamps that dim together) gets its own colour on every
vertex: direct light, soft shadow and bounce. The game multiplies each by how
bright that lamp is right now and adds them up, so a marquee can go dark one
bank at a time and the pavement under it follows.
"""
import time

import bpy
import numpy as np
from mathutils import Vector

DOWN = np.array(((1, 0, 0), (0, 0, -1), (0, 1, 0)), dtype=np.float64)  # the game's Y-up back to Blender

BUDGET = 95000  # triangles in the fixed part of one set

# How finely to cut large faces, as a share of the distance to the camera. Sun
# and lamplight that needs crisp edges stays with real-time shadows instead.
BAKED = {
    "marlow": dict(projector=0.05, countdown=0.03, seats=0.035, title=0.03, marquee=0.022, kitchen=0.035),
    "tide": dict(paloma=0.022, title=0.05),
    "pineglass": dict(car_radio=0.04, tape=0.04, booth=0.035, title=0.04),
}


def split(p, n, uv, eye, share, least=0.03):
    """Cut long edges in half until every face is small enough on screen.

    The choice depends only on an edge's own ends, so neighbours always agree
    and no cracks open.
    """
    data = np.concatenate([p, n] + ([uv] if uv is not None else []), axis=1).reshape(-1, 3, 6 + (2 if uv is not None else 0))
    for _ in range(9):
        a, b = data[:, [0, 1, 2], :3], data[:, [1, 2, 0], :3]
        size = np.linalg.norm(a - b, axis=2)
        away = np.linalg.norm((a + b) / 2 - eye, axis=2)
        cut = size > np.maximum(least, away * share)
        if not cut.any() or len(data) > 260000:
            break
        # Always turn a face so its longest cut edge comes first.
        first = np.argmax(np.where(cut, size, -1), axis=1)
        turn = (first[:, None] + np.arange(3)) % 3
        rows = np.arange(len(data))[:, None]
        data, cut = data[rows, turn], cut[rows, turn]
        keep = data[~cut[:, 0]]
        d, c = data[cut[:, 0]], cut[cut[:, 0]]
        m01, m12, m20 = (d[:, 0] + d[:, 1]) / 2, (d[:, 1] + d[:, 2]) / 2, (d[:, 2] + d[:, 0]) / 2
        out = [keep]
        tri = lambda k, *v: out.append(np.stack([x[k] for x in v], axis=1))
        one, two = ~c[:, 1] & ~c[:, 2], c[:, 1] & ~c[:, 2]
        three, other = c[:, 1] & c[:, 2], ~c[:, 1] & c[:, 2]
        v0, v1, v2 = d[:, 0], d[:, 1], d[:, 2]
        tri(one, v0, m01, v2), tri(one, m01, v1, v2)
        tri(two, m01, v1, m12), tri(two, m01, m12, v2), tri(two, v0, m01, v2)
        tri(other, v0, m01, m20), tri(other, m01, v1, v2), tri(other, m01, v2, m20)
        tri(three, v0, m01, m20), tri(three, m01, v1, m12), tri(three, m20, m12, v2), tri(three, m01, m12, m20)
        data = np.concatenate(out)
    data = data.reshape(-1, data.shape[2])
    k = data[:, 3:6] / np.maximum(np.linalg.norm(data[:, 3:6], axis=1, keepdims=True), 1e-9)
    return data[:, :3], k, data[:, 6:] if uv is not None else None


def solid(p, n, uv):
    """Drop slivers with no area. Blender crashes on them and nobody can see them."""
    _, index = np.unique(np.round(p @ DOWN.T, 5), axis=0, return_inverse=True)
    t = index.ravel().reshape(-1, 3)
    a = p.reshape(-1, 3, 3)
    area = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1)
    keep = np.repeat((t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0]) & (area > 1e-9), 3)
    return p[keep], n[keep], uv[keep] if uv is not None else None


def stand_in(scene, material, p, n):
    """A Blender object made of the exact triangles the game will draw."""
    q = p @ DOWN.T
    _, first, index = np.unique(np.round(q, 5), axis=0, return_index=True, return_inverse=True)
    index = index.ravel().reshape(-1, 3)
    me = bpy.data.meshes.new("Bake")
    me.from_pydata(q[first].tolist(), [], index.tolist())
    me.materials.append(material)
    me.normals_split_custom_set((n @ DOWN.T).tolist())
    me.color_attributes.new("light", "FLOAT_COLOR", "CORNER")
    o = bpy.data.objects.new("Bake", me)
    scene.collection.objects.link(o)
    return o


def buried(scene, o):
    """Vertices that sit inside another object: a wall behind a door frame, say.

    No light reaches them, and the darkness would bleed across the visible wall.
    """
    me = o.data
    graph = bpy.context.evaluated_depsgraph_get()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    no = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("normal", no)
    co, no = co.reshape(-1, 3), no.reshape(-1, 3)
    out = np.zeros(len(co), bool)
    for i, (p, n) in enumerate(zip(co, no)):
        d = Vector(n)
        hit, _, face, _, _, _ = scene.ray_cast(graph, Vector(p) + d * 0.003, d, distance=1.2)
        out[i] = hit and face.dot(d) > 0.05
    return out


def heal(o, colour, bad):
    """Fill buried vertices from their neighbours in the open."""
    me = o.data
    verts = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", verts)
    edges = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", edges)
    a, b = edges.reshape(-1, 2).T
    n = len(me.vertices)
    many = np.maximum(np.bincount(verts, minlength=n), 1)
    value = np.stack([np.bincount(verts, colour[:, c], minlength=n) / many for c in range(3)], axis=1)
    known = ~bad
    for _ in range(24):
        if known.all():
            break
        near = np.bincount(a, known[b], minlength=n) + np.bincount(b, known[a], minlength=n)
        total = np.stack([np.bincount(a, value[b, c] * known[b], minlength=n) + np.bincount(b, value[a, c] * known[a], minlength=n) for c in range(3)], axis=1)
        fresh = ~known & (near > 0)
        value[fresh] = total[fresh] / near[fresh, None]
        known = known | fresh
    hidden = bad[verts]
    colour[hidden] = value[verts[hidden]]
    return colour


def groups_of(lights, energy, samples, used):
    """Lamps whose brightness rises and falls together share a recording."""
    found = []

    def join(curve, kind, thing):
        curve = np.asarray(curve, float)
        top = curve.max()
        if top <= 1e-6:
            return
        shape = curve / top
        steady = np.ptp(shape) < 1e-4
        for g in found:
            if g["steady"] == steady and (steady or np.abs(g["shape"] - shape).max() < 2e-3):
                g["things"].append((kind, thing, top))
                return
        found.append(dict(steady=steady, shape=shape, things=[(kind, thing, top)]))

    for o in lights:
        join(energy[o.name], "lamp", o)
    for name, m in used.items():
        curve = samples.get(name, {}).get("power")
        if curve is not None:
            join(curve, "glow", m)
            continue
        for node in m.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED" and node.inputs["Emission Strength"].default_value > 0:
                join([node.inputs["Emission Strength"].default_value] * len(next(iter(energy.values()), [0, 0])), "glow", m)
                break
            if node.type == "EMISSION" and m.get("fx") != "beam":
                join([node.inputs[1].default_value] * len(next(iter(energy.values()), [0, 0])), "glow", m)
                break
    return found


def dimmer(m):
    for node in m.node_tree.nodes:
        if node.name == "power" and node.type == "VALUE":
            return node.outputs[0]
    for node in m.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            return node.inputs["Emission Strength"]
        if node.type == "EMISSION":
            return node.inputs[1]


def merge(found, most=7):
    """A vertex can carry seven recordings. Join the lamps that dim most alike."""
    found = [(np.asarray(g["shape"], float), layers) for g, layers in found]
    power = lambda layers: sum(float(x.sum()) for x in layers if x is not None)
    while len(found) > most:
        weight = [power(x) for _, x in found]
        cost, i, j = min((np.abs(found[i][0] - found[j][0]).mean() * min(weight[i], weight[j]), i, j) for i in range(len(found)) for j in range(i))
        a, b = found[i], found[j]
        wa, wb = weight[i], weight[j]
        curve = (a[0] * wa + b[0] * wb) / max(wa + wb, 1e-9)
        joined = (curve, [None if x is None else x + y for x, y in zip(a[1], b[1])])
        print(f"  joined two groups, cost {cost / max(sum(weight), 1e-9):.5f}", flush=True)
        found = [x for k, x in enumerate(found) if k not in (i, j)] + [joined]
    return [(dict(shape=c, steady=np.ptp(c) < 1e-4), layers) for c, layers in found]


def bake(shot, stills, movers, lights, energy, samples, used, sky, size=384):
    """stills: list of (blender material, p, n). Returns groups and one array of rgb per still per group."""
    scene = shot.scene
    objects = [stand_in(scene, m, p, n) if m else None for m, p, n in stills]
    for o in scene.objects:
        if o.name.startswith("Fog") or o in movers:
            o.hide_render = True
    bpy.context.view_layer.update()
    inside = [buried(scene, o) if o else None for o in objects]
    bags = [m.node_tree for m in used.values()] + [o.data for o in lights] + [o for o in scene.objects] + [shot.sky]
    for x in bags:
        x.animation_data_clear()
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "METAL"
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = size
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 5
    scene.cycles.sample_clamp_indirect = 4
    scene.render.bake.target = "VERTEX_COLORS"
    scene.render.bake.margin = 0
    found = groups_of(lights, energy, samples, used)
    beams = [m for m in used.values() if m.get("fx") == "beam"]
    dims = {m.name: dimmer(m) for m in used.values()}
    everything = [(k, t) for g in found for k, t, _ in g["things"]]
    bg = shot.sky.nodes["Background"].inputs[1]
    sky_rows = np.asarray(sky)
    sky_top = sky_rows[:, 3].max()
    if sky_top > 0 and not any(g["steady"] for g in found):
        found.append(dict(steady=True, shape=np.ones(len(sky_rows)), things=[]))
    out = []
    bakeable = [o for o in objects if o]
    layer = bpy.context.view_layer
    for g in found:
        began = time.time()
        for kind, thing in everything:
            if kind == "lamp":
                thing.hide_render = True
            else:
                dims[thing.name].default_value = 0
        for m in beams:
            if dims[m.name]:
                dims[m.name].default_value = 0
        for kind, thing, top in g["things"]:
            if kind == "lamp":
                thing.hide_render = False
                thing.data.energy = top
            else:
                dims[thing.name].default_value = top
        bg.default_value = sky_top if g["steady"] else 0
        bpy.ops.object.select_all(action="DESELECT")
        for o in bakeable:
            o.select_set(True)
        layer.objects.active = bakeable[0]
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="VERTEX_COLORS")
        layers = []
        for o, bad in zip(objects, inside):
            if not o:
                layers.append(None)
                continue
            a = o.data.color_attributes["light"].data
            c = np.empty(len(a) * 4, np.float32)
            a.foreach_get("color", c)
            layers.append(heal(o, np.maximum(c.reshape(-1, 4)[:, :3], 0).astype(np.float64), bad))
        peak = max((float(np.percentile(x, 99.7)) for x in layers if x is not None and len(x)), default=0)
        if peak > 2e-4:
            out.append((g, layers))
        print(f"  baked {time.time() - began:.1f}s {sum(len(o.data.loops) for o in bakeable)} corners {[t.name for _, t, _ in g['things']][:6]} peak {peak:.4f}", flush=True)
    return merge(out)
