"""Helpers shared by bellrow and arcade: buildings with their shops in one call, yard wings, lantern strings, budgets.
Not a block. Nothing here changes the shared kits."""
import math
import random
from collections import Counter

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import facade as F
import kit as K
import shops as SH
import street as S
from city import G, WHITE, at
from kit import MATS, light


def own_names():
    """Only for looking with AROUND=1. The neighbours bring materials and pictures with the kits' own names, and a kit that looks one up by name
    is then handed the neighbour's: every lit room turned to a grey pane. Call it straight after block()."""
    mine = {m for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("Backdrop") for m in o.data.materials if m}
    for o in bpy.context.scene.objects:
        if o.name.startswith("Backdrop") and o.type == "MESH":
            for m in o.data.materials:
                if m and m not in mine and not m.name.startswith("Around"):
                    m.name = "Around " + m.name
                    for n in (m.node_tree.nodes if m.node_tree else ()):
                        if n.type == "TEX_IMAGE" and n.image and not n.image.name.startswith("Around"):
                            n.image.name = "Around " + n.image.name


# ---------------------------------------------------------------- buildings and their shops
def fill(e, shops_):
    """Shops for one street front of a building. shops_: one (kind, options) or None (shuttered) for each bay, left to right."""
    with at(e.get("x", 0), e.get("y", 0), 0, e.get("yaw", 0)):
        for (a, b), q in zip(e["bays"], shops_):
            had = set(bpy.data.objects)
            with at((a + b) / 2, 0, 0):
                if q is None:
                    SH.shopfront(b - a, "empty shop", state="shuttered", seed=int(a * 7) % 5)
                elif callable(q):
                    q(b - a)
                else:
                    kind, kw = q
                    SH.shopfront(b - a, kind, **kw)
                turned_away([o for o in bpy.data.objects if o not in had])


def tris(objs):
    return sum(len(p.vertices) - 2 for o in objs if o.type == "MESH" for p in o.data.polygons)


def lose(o, cut):
    """Take these faces out of a mesh. The shading of what stays is written down first and put back after: its corners lean on their neighbours."""
    if len(cut):
        d = o.data
        n = np.empty(len(d.loops) * 3, np.float32)
        d.corner_normals.foreach_get("vector", n)
        a = d.attributes.new("was", "FLOAT_VECTOR", "CORNER"); a.data.foreach_set("vector", n)
        m = bmesh.new(); m.from_mesh(d); m.faces.ensure_lookup_table()
        bmesh.ops.delete(m, geom=[m.faces[i] for i in cut], context="FACES")
        m.to_mesh(d); m.free()
        if len(d.loops):
            n = np.empty(len(d.loops) * 3, np.float32)
            d.attributes["was"].data.foreach_get("vector", n)
            d.attributes.remove(d.attributes["was"])
            d.normals_split_custom_set(n.reshape(-1, 3))


def centres(d):
    c = np.empty(len(d.polygons) * 3, np.float32)
    d.polygons.foreach_get("center", c)
    return c.reshape(-1, 3)


def lean(new, back, low=3.9):
    """The kit gives every wall its glazing bars, curtains and brackets. On the backs of a block nobody comes near enough to see them, so what
    is drawn only from near by goes there, and all of what a wing hides behind its own roof. back(c): which faces are the back.
    Call it while the building still stands at the origin."""
    for o in new:
        if o.type == "MESH" and o.name.startswith("Facade"):
            c = centres(o.data)
            k = back(c)
            lose(o, np.flatnonzero(k if "reach" in o else k & (c[:, 2] < low)))


def turned_away(new, test=lambda c, n: n[:, 1] > 0.35):
    """Faces that look into the wall behind them can be seen by nobody: not by the camera, and hardly by the light. test(centres, normals)."""
    for o in new:
        if o.type == "MESH" and o.data.users == 1 and not o.modifiers:
            d = o.data
            n = np.empty(len(d.polygons) * 3, np.float32)
            d.polygons.foreach_get("normal", n)
            R = np.array(o.matrix_basis.to_3x3().normalized(), np.float32)
            c = centres(d) @ np.array(o.matrix_basis.to_3x3(), np.float32).T + np.array(o.matrix_basis.translation, np.float32)
            lose(o, np.flatnonzero(test(c, n.reshape(-1, 3) @ R.T)))


def lofty(z=8.2, reach=30.0):
    """Latches, putty lines and glazing beads high above the street, which the kit shows only from within 28 m: gone above the second floor."""
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o.data.users == 1 and 0 < o.get("reach", 0) <= reach and o.name.startswith("Facade"):
            M = np.array(o.matrix_world, np.float32)
            lose(o, np.flatnonzero(centres(o.data) @ M[2, :3] + M[2, 3] > z))


def thin_out(names, ratio=0.6):
    """Take a share of the triangles out of small things that the street kit makes finer than a phone can show."""
    done = {}
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(names) and not o.name.startswith("Backdrop")]:
        if o.data.name not in done:
            q = o.copy(); q.data = o.data.copy(); q.modifiers.clear()
            bpy.context.scene.collection.objects.link(q)
            m = q.modifiers.new("thin", "DECIMATE"); m.ratio = ratio; m.use_collapse_triangulate = False
            bpy.context.view_layer.update()
            d = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            bpy.data.objects.remove(q)
            done[o.data.name] = d
        o.data = done[o.data.name]


def whole(names):
    """The baker looks back from each face at the few nearest places to stand, and drops what none of them sees. A wall over a low roof, or a room
    behind glass, is seen well enough from further off, and came back with holes. What belongs to a named part it always keeps."""
    K.node("whole", [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(names)])


WALLS = tuple("Facade " + m for m in ("Brick", "Stucco", "Limestone", "Brownstone", "Clapboard", "Dressed stone", "Concrete", "Tar roof"))


def crevices(reach=0.22, rays=22):
    """Take out faces shut in between two things: the bottom of a crate on the ground, the back of a sill against its wall. A face goes when
    every ray that leaves it is stopped within a hand's breadth. Glass stops nothing."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.modifiers and not o.name.startswith("Backdrop")]
    V, P, base = [], [], 0
    for o in obs:
        if any(m and "lass" in m.name for m in o.data.materials) or not len(o.data.polygons):
            continue
        d = o.data
        v = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", v)
        M = np.array(o.matrix_world, np.float32)
        V.append(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        P += [[base + i for i in p.vertices] for p in d.polygons]
        base += len(d.vertices)
    tree = BVHTree.FromPolygons([tuple(v) for v in np.concatenate(V)], P)
    g = [(math.sqrt(1 - z * z) * math.cos(i * 2.39996), math.sqrt(1 - z * z) * math.sin(i * 2.39996), z) for i, z in ((i, 0.97 - 0.90 * i / rays) for i in range(rays))]
    gone, seen = 0, set()
    whole = tree
    for o in obs:
        if o.data.name in seen or o.name.startswith("Ground"):
            continue
        seen.add(o.data.name)
        tree = whole
        if o.data.users > 1:                                            # shared by many: only what the thing itself hides, and the bottom of what lies flat
            if any(m and "lass" in m.name for m in o.data.materials) or not len(o.data.polygons):
                continue
            tree = BVHTree.FromPolygons([tuple(o.matrix_world @ v.co) for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
            if o.name.startswith(("Street drain", "Street cover", "Street plate")):
                n = np.array([p.normal.z for p in o.data.polygons]); lose(o, np.flatnonzero(n < -0.3))
        M = o.matrix_world; N = M.to_3x3().inverted().transposed(); cut = []
        for p in o.data.polygons:
            n = (N @ p.normal).normalized()
            t = n.orthogonal().normalized(); u = n.cross(t)
            pts = [p.center] + ([(p.center + o.data.vertices[i].co * 2) / 3 for i in p.vertices] if p.area > 0.004 else [])
            for c in pts:
                c = M @ c + n * 0.0015
                if any(tree.ray_cast(c, t * a + u * b + n * h, reach)[0] is None for a, b, h in g):
                    break
            else:
                cut.append(p.index); gone += len(p.vertices) - 2
        lose(o, cut)
    print("CREVICES", gone, "triangles taken out", flush=True)


def held(points):
    """What a wire is tied to: prints the first thing behind each eye plate and how far off the building line it is."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for x, y, z, way in points:
        for dy, dz in ((0.12, 0.0), (-0.12, 0.0), (0.0, 0.15), (0.0, -0.15)):
            hit, p, n, i, o, _ = bpy.context.scene.ray_cast(dg, Vector((x - way * 0.6, y + dy, z + dz)), Vector((way, 0, 0)), distance=3.0)
            print("HELD", (x, y, z), (dy, dz), o.name if hit else None, o.data.materials[o.data.polygons[i].material_index].name if hit and o.type == "MESH" else "", round(p.x - x, 3) if hit else "", flush=True)


def told(label, had):
    new = [o for o in bpy.data.objects if o not in had]
    a, b = tris([o for o in new if "reach" not in o]), tris([o for o in new if "reach" in o])
    print(f"PART {label:42} shell {a:6} fine {b:6}", flush=True)


def house(front, s, w, d, floors, style, seed, shops_=(), backs=False, low=3.9, **kw):
    """A building of the kit at s along a front, with its shops in it. backs: somebody can walk up to its back or its side."""
    had = set(bpy.data.objects)
    with front.at(s):
        b = F.building(w, d, floors, style, seed, **kw)
        if not backs:
            lean([o for o in bpy.data.objects if o not in had], lambda c: c[:, 1] > 0.9, low)
        turned_away([o for o in bpy.data.objects if o not in had], lambda c, n: (n[:, 1] > 0.35) & (c[:, 1] < 0.7) & (c[:, 2] < floors * F.STOREY + 0.5))
        told(f"{front.road} {s} {style}", had)
        had = set(bpy.data.objects)
        if len(shops_) != len(b["bays"]):
            print("BAYS", front.road, s, style, [round(q[1] - q[0], 2) for q in b["bays"]], "but", len(shops_), "shops", flush=True)
        fill(dict(bays=b["bays"]), shops_)
        told("   its shops", had)
    return b


def corner(front, s, a, b, floors, style, seed, main=(), side=(), angle=90, **kw):
    """A corner building: a metres along this front, b round the corner."""
    had = set(bpy.data.objects)
    with front.at(s):
        r = F.corner_building(a, b, angle, floors, style, seed, **kw)
        t = math.radians(180 - angle)
        ux, uy = math.cos(t), math.sin(t)                               # along the second front; behind it is to its left
        new = [o for o in bpy.data.objects if o not in had]
        second = lambda c: -(c[:, 0] - a) * uy + c[:, 1] * ux            # how far behind the second front
        along = lambda c: (c[:, 0] - a) * ux + c[:, 1] * uy
        lean(new, lambda c: (c[:, 1] > 0.9) & (second(c) > 0.9) & (c[:, 1] + second(c) > 4.0))
        turned_away(new, lambda c, n: (c[:, 2] < floors * F.STOREY + 0.5) & (((n[:, 1] > 0.35) & (c[:, 1] < 0.7) & (c[:, 0] < a - 2.6)) | ((n[:, 1] * ux - n[:, 0] * uy > 0.35) & (second(c) < 0.7) & (along(c) > 2.6))))
        told(f"{front.road} {s} {style} corner", had)
        had = set(bpy.data.objects)
        for e in r["sides"]:
            q = main if e["role"] == "main" else side if e["role"] == "side" else ()
            if len(q) != len(e["bays"]):
                print("BAYS", front.road, s, e["role"], [round(k[1] - k[0], 2) for k in e["bays"]], "but", len(q), "shops", flush=True)
            fill(e, q)
        told("   its shops", had)
    return r


# ---------------------------------------------------------------- behind: single-storey wings that fill the middle of a block
def wing(x0, x1, y0, y1, h, seed=0, m="Brick common", show="nsew", lights=2, openings=None, trim="Concrete"):
    """A flat-roofed store. show: the sides that can be seen. openings: {side: [(from, to, z0, z1, what)]} measured left to right as you
    face that side; what is "door:KIND", "win", "lit" or "gap". Returns the height of its roof."""
    s = F.Soup(f"wing{seed}")
    W, D = x1 - x0, y1 - y0
    openings = openings or {}
    for side, ox, oy, yaw, L in (("s", x0, y0, 0, W), ("e", x1, y0, 90, D), ("n", x1, y1, 180, W), ("w", x0, y1, 270, D)):
        with s.turn(ox, oy, G, yaw):
            if side in show:
                holes = openings.get(side, [])
                s.wall(m, 0, L, 0, h, [(a, b, c, d, 0) for a, b, c, d, _ in holes])
                feet = [(a, b) for a, b, c, d, _ in holes if c < 0.05]
                for a, b, c, d, what in holes:
                    s.reveal(m, [(a, c), (b, c), (b, d), (a, d)], 0, 0.22, bottom=c > 0.05)
                    if what.startswith("door:"):
                        big = "loading" in what or "roller" in what
                        F.door(s, (a + b) / 2, b - a, d - c, c, what[5:], "Verdigris" if "loading" in what else "Paint dark", "Paint dark", 0.22, None, False if big else None, 0.0)
                    elif what in ("win", "lit"):
                        F.window(s, (a + b) / 2, c, b - a, d - c, "steel", 0, "Paint dark", what == "lit", "office", 0.18, dress="bare")
                        s.block(trim, a - 0.08, b + 0.08, -0.07, 0.02, c - 0.09, c, 0.012)
                    if what != "gap" and c < 0.05:
                        s.block(trim, a - 0.15, b + 0.15, -0.03, 0.02, d, d + 0.22, 0.012)
                x = 0.0
                for a, b in sorted(feet) + [(L, L)]:                # the plinth, broken at the doors
                    if a - x > 0.05:
                        s.box(m, x, a, -0.045, 0.0, 0, 0.34, "kb")
                    x = b
                s.box(trim, -0.04, L + 0.04, -0.05, 0.28, h - 0.09, h, "b")
            else:
                s.box(trim, 0, L, 0.0, 0.28, h - 0.42, h, "bf")
    r = h - 0.4
    s.quad("Tar roof", (x0, y0, G + r), (x1, y0, G + r), (x1, y1, G + r), (x0, y1, G + r))
    for ox, oy, yaw, L in ((x1, y0 + 0.28, 180, W), (x1 - 0.28, y1, 270, D), (x0, y1 - 0.28, 0, W), (x0 + 0.28, y0, 90, D)):
        with s.turn(ox, oy, G, yaw):
            s.quad(m, (0, 0, r), (L, 0, r), (L, 0, h - 0.09), (0, 0, h - 0.09))
    s.flush("Wing")
    rng = random.Random(seed)
    for i in range(lights):
        with at(x0 + W * (i + 0.5) / max(1, lights) + rng.uniform(-0.6, 0.6), y0 + D * rng.uniform(0.35, 0.65), G + r):
            F.skylight(0, 0, 0, min(2.2, W * 0.4), 1.4, lit=rng.random() < 0.4)
    with at(x0 + W * 0.2, y0 + D * 0.82, G + r):
        F.vents(0, 0, 0, 2, 1.1)
    return G + r


# ---------------------------------------------------------------- light on wires
def eye_plate(p, yaw):
    """The iron plate a wire is tied to. yaw: the way the wall faces, as everywhere (0 is -Y)."""
    with at(p[0], p[1], p[2], yaw):
        s = F.Soup(1)
        s.block("Ironwork", -0.07, 0.07, -0.02, 0.01, -0.10, 0.10, 0.006)
        s.tube("Ironwork", [(0, -0.01, 0), (0, -0.09, 0.0), (0, -0.12, -0.03), (0, -0.09, -0.06), (0, -0.05, -0.05)], 0.011, 5)
        s.flush("Eye plate")


def lantern_mesh():
    """One paper lantern, 0.35 across, hanging by its top at the origin. Two meshes: what glows, and its two rims."""
    if "Paper lantern" in bpy.data.meshes:
        return bpy.data.meshes["Paper lantern"], bpy.data.meshes["Lantern rims"]
    out = []
    for name in ("Paper lantern", "Lantern rims"):
        b = SH.Bag(random.Random(2))
        if name == "Paper lantern":
            k = SH.WHERE["lantern"][1]
            prof = [(0.07, -0.44), (0.145, -0.38), (0.175, -0.27), (0.145, -0.16), (0.07, -0.10)]
            m = 10
            v = [(a * math.cos(c), a * math.sin(c), h) for a, h in prof for c in np.linspace(0, 2 * math.pi, m, endpoint=False)]
            f = [(j * m + c, j * m + (c + 1) % m, (j + 1) * m + (c + 1) % m, (j + 1) * m + c) for j in range(4) for c in range(m)]
            b.add("lit", v, f, [(k[0] + (k[2] - k[0]) * (0.1 + 0.8 * (c % m) / m), k[1] + (k[3] - k[1]) * (0.02 + 0.96 * (c // m) / 4)) for g in f for c in g], smooth=80)
        else:
            b.lathe([(0, 0.0), (0.072, 0.0), (0.072, 0.02)], 0, 0, -0.455, "black", 8)
            b.lathe([(0.072, 0), (0.072, 0.02), (0, 0.02)], 0, 0, -0.105, "black", 8)
            b.rod((0, 0, -0.09), (0, 0, 0.0), 0.006, "black", 3)
        o = b.done(name)[0]
        o.data.name = name
        out.append(o.data)
        bpy.data.objects.remove(o)
    return out


def string(a, b, n=7, sag=0.045, watts=95, plates=(270, 90), seed=0):
    """Lanterns on a wire from a to b, in the block's own metres. plates: which way the wall at each end faces; None for a post."""
    a, b = Vector(a), Vector(b)
    S.cables([a, b], sag, 0.010)
    L = (b - a).length
    glow_, rims = lantern_mesh()
    r = random.Random(seed)
    for i in range(n):
        t = (i + 0.5) / n
        p = a.lerp(b, t) - Vector((0, 0, 4 * sag * L * t * (1 - t)))
        lean, k = (r.uniform(-0.07, 0.07), r.uniform(-0.07, 0.07), r.uniform(0, 6.28)), r.uniform(0.94, 1.08)
        for d, name in ((glow_, "Paper lantern"), (rims, "Lantern rims")):
            o = K.lib.put(d, name, p, lean, k)
            o["own"] = True
    m = max(1, round(L / 5))
    for i in range(m):
        t = (i + 0.5) / m
        p = a.lerp(b, t) - Vector((0, 0, 4 * sag * L * t * (1 - t) + 0.55))
        light("point", p, (1.0, 0.24, 0.07), watts * n / m, "night", 0.30, name="Lantern string")
    for p, w in zip((a, b), plates):
        if w is not None:
            eye_plate(p, w)


def tube_light(x, y, z, yaw, w=1.2, watts=70, lit=True):
    """A cold tube in a wire cage over a yard door. The wall is at x, y and faces yaw."""
    with at(x, y, z, yaw):
        with SH.bags("Yard tube", fine=40) as (b, fine):
            b.box(0, -0.07, 0.0, w + 0.12, 0.10, 0.05, "steel", 0.006)
            b.box(0, -0.13, -0.035, w, 0.034, 0.034, "tube" if lit else "dead")
            for k in np.linspace(-w / 2, w / 2, 7):
                fine.tube([(k, -0.09, 0.0), (k, -0.18, -0.01), (k, -0.18, -0.06), (k, -0.09, -0.075)], 0.004, "steel", 3)
            b.box(0, -0.01, -0.01, 0.10, 0.03, 0.12, "steel")
        if lit:
            light("area", (0, -0.24, -0.08), WHITE, watts, "night", w, aim=(0, -1.6, -3.2), size_y=0.08, name="Yard tube")


# ---------------------------------------------------------------- keeping to the budget
def reach_of(names, metres):
    """Give a reach to things that have none, by the start of their names."""
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(names) and "reach" not in o:
            o["reach"] = float(metres)


def flat_iron(metres=60.0):
    """Drains, covers and plates lie flat on the road: from further off nobody can tell whether they are there."""
    reach_of(("Street drain", "Street cover", "Street plate"), metres)


def far_off(metres=85.0):
    """Sash frames, railings and roof pipes are thinner than a dot of the picture from the end of the street: the panes, walls and signs carry it from there."""
    reach_of(("Street signal", "Shopfront art", "Shopfront neon", "Street name"), 125.0)     # seen down a whole street, but not across the harbour
    reach_of(("Facade Paint", "Facade Ironwork", "Facade Zinc", "Facade Old timber", "Shopfront dead", "Shopfront steel", "Shopfront black", "Shopfront brass", "Hotel sign black", "Hotel sign steel", "Diner dead", "Lantern rims", "Eye plate"), metres)


def swap(pairs):
    """One material in place of another that it can hardly be told from."""
    for a, b in pairs.items():
        old, new = bpy.data.materials.get(a), bpy.data.materials.get(b)
        if not old or not new or a not in MATS:
            continue
        for d in bpy.data.meshes:
            for i, m in enumerate(d.materials):
                if m is old:
                    d.materials[i] = new


def chips(pairs):
    """Plain colours of the kits, taken from the shop sheet's colour chips instead: one material for all of them."""
    SH.M("art")
    art = bpy.data.materials["Shop art"]
    for a, chip in pairs.items():
        old = bpy.data.materials.get(a)
        if not old or a not in MATS:
            continue
        u0, v0, u1, v1 = SH.BOOK["paint"]["chip." + chip][:4]
        mid = np.array([(u0 + u1) / 2, (v0 + v1) / 2], np.float32)
        for d in bpy.data.meshes:
            idx = [i for i, m in enumerate(d.materials) if m is old]
            if not idx:
                continue
            lay = d.uv_layers.get("Tile") or d.uv_layers.new(name="Tile")
            uv = np.empty(len(d.loops) * 2, np.float32); lay.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
            mi = np.empty(len(d.polygons), np.int32); d.polygons.foreach_get("material_index", mi)
            n = np.empty(len(d.polygons), np.int32); d.polygons.foreach_get("loop_total", n)
            uv[np.isin(np.repeat(mi, n), idx)] = mid
            lay.data.foreach_set("uv", uv.ravel())
            for i in idx:
                d.materials[i] = art
            for o in bpy.data.objects:
                if o.data == d:
                    o["own"] = True


def forty():
    """The kits bring sixty materials between them. These twenty can hardly be told from the ones they are changed for."""
    swap({"Drain iron": "Ironwork", "Street steel": "Zinc", "Street rubber": "Paint dark", "Lantern glass": "Window glass", "Shop glass": "Window glass", "Street glass": "Window glass", "Street concrete": "Dressed stone",
          "Concrete": "Dressed stone", "Corrugated": "Zinc", "Shop tile": "Dressed stone", "Granite": "Dressed stone", "Slate": "Tar roof", "Brick common": "Brick soot", "Stucco cream": "Limestone", "Neon blue": "Neon teal", "Neon green": "Neon teal", "Street cold tube": "Shop cold tube", "Street timber": "Old timber", "Street bronze": "Zinc"})
    chips({"Shop paint black": "black", "Shop paint cream": "cream", "Shop paint green": "bottle", "Shop paint navy": "navy", "Shop paint oxblood": "oxblood", "Shop brass": "gold", "Shop timber": "walnut", "Neon dead": "grey", "Paint colour": "oxblood", "Verdigris": "bottle"})


def tidy():
    """Forget materials that nothing in the block wears."""
    used = {m.name for o in bpy.context.scene.objects if o.type in ("MESH", "CURVE", "FONT") and not o.name.startswith("Backdrop") for m in o.data.materials if m}
    for k in [k for k in MATS if k not in used]:
        del MATS[k]
    return used


CARS = {"Amber lens", "Black trim", "Body paint", "Brake lens", "Cabin", "Car glass", "Chrome", "Headlamp", "Lamp glass", "Red lens", "Steel", "Traffic sheet", "Traffic sheet lit", "Tyre"}


def report():
    """Triangles with and without reach, what makes them, and the materials."""
    bpy.context.view_layer.update()
    by, who, dg, size = Counter(), Counter(), bpy.context.evaluated_depsgraph_get(), {}
    for o in bpy.context.scene.objects:
        if o.type not in ("MESH", "CURVE", "FONT") or o.name.startswith("Backdrop"):
            continue
        key = o.data.name if not o.modifiers else o.name
        if key not in size:
            e = o.evaluated_get(dg)
            m = e.to_mesh()
            size[key] = sum(len(p.vertices) - 2 for p in m.polygons)
            e.to_mesh_clear()
        by[float(o.get("reach", 0))] += size[key]
        who[(" ".join(o.name.split(".")[0].split(" ")[:2]), "reach" in o)] += size[key]
    shell, total = by[0.0], sum(by.values())
    used = tidy()
    cars = {m for m in used if m in CARS or m.startswith("Body paint")}
    print("BUDGET shell", shell, "of 90000; all", total, "of 260000; materials", len(used - cars), "+", len(cars), "on parked cars", flush=True)
    print("BUDGET shell parts", [(k[0], v) for k, v in who.most_common() if not k[1]][:22], flush=True)
    print("BUDGET fine parts", [(k[0], v) for k, v in who.most_common() if k[1]][:16], flush=True)
    print("BUDGET materials", sorted(used - cars), flush=True)
