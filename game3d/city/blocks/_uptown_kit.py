"""What the three uptown blocks (hospital, park, hotel) share. Not a block.

Everything is modelled in the city's own metres: s = soup("name") is a facade.Soup standing at pavement height, so
`with s.turn(x, y, z, yaw)` puts you anywhere, x to the right, -Y toward whoever looks. s.bend = radius after a turn bends the wall into a drum."""
import math
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from city import *  # noqa: E402,F401,F403
import city  # noqa: E402
import facade as F  # noqa: E402
import shops  # noqa: E402
import street as S  # noqa: E402

ART_ = ROOT / "art"
FUTURA = "/System/Library/Fonts/Supplemental/Futura.ttc"


def open_block(name):
    """block(), and with AROUND the neighbours' materials are put out of the way: they carry the same names as ours, and the kits would pick theirs."""
    b = block(name)
    for o in C.scene.objects:
        if o.name.startswith("Backdrop") and o.type == "MESH":
            for m in o.data.materials:
                if m and not m.name.startswith("Next door"):
                    m.name = "Next door " + m.name
    return b


def parked(name, x, y, z, yaw, paint=None, reach=95):
    """A parked car that costs nothing from far off: a dark core stands in for it there."""
    with near(reach):
        thing(name, x, y, z, yaw, paint)
    with at(x, y, z, yaw):
        box(0, 0.05, 0.45, 1.3, 3.4, 0.35, S.M("rubber"), 0, "Car core"); box(0, 0.3, 0.80, 1.05, 1.5, 0.35, S.M("rubber"), 0, "Car core")


def small_window(s, x, z, w, h, frame, lit, y=0.18, room="home", rng=random, dress=None, rows=2, room_w=3.6, pick=None, cloth=None):
    """A window high up, in as few faces as will do: frame, meeting rail, one sheet of glass, the room, and curtains or a blind."""
    o = F._outline(x - w / 2, x + w / 2, z, z + h)
    i = F._inset(o, 0.06)
    s.add(frame, [(a, y, b) for a, b in o] + [(a, y, b) for a, b in i], [(k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4) for k in range(4)])
    for k in range(1, rows):
        c = z + h * k / rows
        s.quad(frame, (x - w / 2 + 0.05, y - 0.006, c - 0.025), (x + w / 2 - 0.05, y - 0.006, c - 0.025), (x + w / 2 - 0.05, y - 0.006, c + 0.025), (x - w / 2 + 0.05, y - 0.006, c + 0.025))
    q = rng.uniform(-0.006, 0.006)
    s.quad("Window glass", (x - w / 2 + 0.03, y + 0.03 + q, z + 0.03), (x + w / 2 - 0.03, y + 0.03 - q, z + 0.03), (x + w / 2 - 0.03, y + 0.03 + q, z + h - 0.03), (x - w / 2 + 0.03, y + 0.03 - q, z + h - 0.03))
    s.pane(x, y + 0.22, z - 0.05, w + 0.2, h + 0.1, room, lit or 0.0, pick, 0.85, room_w)
    m = cloth or ("Curtain lit" if lit else "Paint cream")
    d = dress or rng.choices(("curtains", "closed", "blind", "bare"), (4, 2, 3, 2))[0]
    if d in ("curtains", "closed"):
        k = 0.5 if d == "closed" else rng.uniform(0.18, 0.32)
        for g in (-1, 1):
            a, c = sorted((x + g * w / 2, x + g * w * (0.5 - k * rng.uniform(0.85, 1.02))))
            t = (a + c) / 2
            s.add(m, [(a, y + 0.10, z), (t, y + 0.06, z), (c, y + 0.10, z), (a, y + 0.10, z + h), (t, y + 0.07, z + h), (c, y + 0.10, z + h)], [(0, 1, 4, 3), (1, 2, 5, 4)])
    elif d == "blind":
        k = rng.choice((0.25, 0.4, 0.5, 0.7)) * h
        s.quad(m, (x - w / 2, y + 0.08, z + h - k), (x + w / 2, y + 0.08, z + h - k + rng.choice((0, 0, 0.03))), (x + w / 2, y + 0.08, z + h), (x - w / 2, y + 0.08, z + h))


def soup(seed, z=G):
    s = F.Soup(seed)
    s.m = np.array(Matrix.Translation((0, 0, z)))
    return s


def own(name, *a, **k):
    """A material of this block that a Soup can be given by name."""
    mat(name, *a, **k)
    return name


# ---------------------------------------------------------------- plans
def V2(p):
    return Vector((p[0], p[1]))


def rounded_plan(corners, step=0.55):
    """corners: [(x, y, radius)], anticlockwise (walked left to right as the street sees it). Returns (path, faces): the outline, and one dict for
    each straight and each round piece: x, y, yaw (where it starts), length, radius (None when straight)."""
    n, path, faces, cut = len(corners), [], [], []
    for i in range(n):
        p, a, b = V2(corners[i]), V2(corners[i - 1]), V2(corners[(i + 1) % n])
        u, v = (p - a).normalized(), (b - p).normalized()
        turn = math.atan2(u.x * v.y - u.y * v.x, u.dot(v))
        r = corners[i][2]
        t = r * math.tan(turn / 2) if r else 0.0
        cut.append((p - u * t, p + v * t, r, turn, math.atan2(u.y, u.x)))
    for i in range(n):
        p0, p1, r, turn, a0 = cut[i]
        if r:
            faces.append(dict(x=p0.x, y=p0.y, yaw=math.degrees(a0), length=r * turn, radius=r, corner=i))
            k = max(3, int(r * turn / step))
            for j in range(k):
                q = j / k * turn
                x, y = math.sin(q) * r, r - math.cos(q) * r
                path.append((p0.x + x * math.cos(a0) - y * math.sin(a0), p0.y + x * math.sin(a0) + y * math.cos(a0)))
        path.append((p1.x, p1.y))
        q = cut[(i + 1) % n][0]
        d = q - p1
        faces.append(dict(x=p1.x, y=p1.y, yaw=math.degrees(math.atan2(d.y, d.x)), length=d.length, radius=None, corner=None))
        if not cut[(i + 1) % n][2]:
            continue
    return path, faces


def inset_plan(corners, d):
    """The same corners moved in by d; the radii shrink with it."""
    n, out = len(corners), []
    for i in range(n):
        p, a, b = V2(corners[i]), V2(corners[i - 1]), V2(corners[(i + 1) % n])
        u, v = (p - a).normalized(), (b - p).normalized()
        nu, nv = Vector((-u.y, u.x)), Vector((-v.y, v.x))
        m = (nu + nv).normalized()
        q = p + m * d / m.dot(nu)
        out.append((q.x, q.y, max(0.0, corners[i][2] - d)))
    return out


def bush(x, y, z, h, seed=0, yaw=0.0):
    """S.shrub without its scene update, which takes a second each time once the neighbours are standing there."""
    key = f"shrub {seed % 5}"
    if "Street " + key not in S._book:
        for o in S.shrub(1.0, seed):
            bpy.data.objects.remove(o)
    for o in S.cast(key, None):
        o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(h, 4)


def lay(s, m, poly, z, holes=()):
    """A flat sheet of ground: poly and holes are [(x, y)] outlines."""
    from mathutils.geometry import delaunay_2d_cdt
    rings = [[V2(p) for p in poly]] + [[V2(p) for p in h] for h in holes]
    pts, faces = [], []
    for r in rings:
        faces.append(list(range(len(pts), len(pts) + len(r)))); pts += r
    v, _, f, _, _, orig = delaunay_2d_cdt(pts, [], faces, 1, 1e-4)
    keep = []
    for t, o in zip(f, orig):
        if 0 not in o or any(k > 0 for k in o):
            continue
        a, b, c = (v[i] for i in t[:3])
        if (b - a).cross(c - a) < 0:
            t = t[::-1]
        keep.append((*t, -1))
    s.add(m, [(q.x, q.y, z) for q in v], keep)


def arc(cx, cy, r, a0, a1, n=10):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def flat_roof(s, path, z, m="Tar roof"):
    s.add(m, [(x, y, z) for x, y in path], [(a, b, c, -1) for a, b, c in F._tess(path)])


def ring_path(x, y, r, n=24, a0=0.0):
    return [(x + r * math.cos(a0 + 2 * math.pi * i / n), y + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


# ---------------------------------------------------------------- small shapes
def ball_(s, m, x, y, z, r, rings=6, sides=10, tall=1.0):
    p = [(r * math.sin(math.pi * i / rings), z - r * tall * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    s.lathe(m, x, y, p, sides)


def bulbs(s, m, pts, r=0.045):
    """Bare lamps: eight-sided drops."""
    for x, y, z in pts:
        s.add(m, [(x, y, z - r * 1.5), (x + r, y, z - r * 0.4), (x, y + r, z - r * 0.4), (x - r, y, z - r * 0.4), (x, y - r, z - r * 0.4), (x, y, z + r * 1.1)],
              [(0, 2, 1, -1), (0, 3, 2, -1), (0, 4, 3, -1), (0, 1, 4, -1), (5, 1, 2, -1), (5, 2, 3, -1), (5, 3, 4, -1), (5, 4, 1, -1)])


def letters_(text, x, y, z, h, face, side="steel", deep=0.06, yaw=0.0, neon=None, fit=None, r=None, dead=(), fine=80):
    """Standing letters with real sides, centred on x, at the block's own metres; neon: also a tube in that colour over them."""
    with shops.bags("Letters", fine=fine) as (b, f):
        with b.at(x, y, z, yaw):
            if face:
                shops.channel(b, text, 0, 0, 0, h, face, side, deep, fit)
            if neon:
                shops.neon(b, None, text, 0, -0.05, h * 0.04, h * 0.92, neon, dead=dead, r=r, back=0.06, fit=fit)


def tris():
    r = {}
    for o in C.scene.objects:
        if o.type == "MESH" and not o.name.startswith("Backdrop"):
            k = int(o.get("reach", 0))
            r[k] = r.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    return r


MERGE = {"Amber lens": "Red lens", "Brake lens": "Red lens", "Headlamp": "Red lens", "Lamp glass": "Red lens", "Black trim": "Tyre", "Cabin": "Tyre", "Street rubber": "Tyre",
         "Chrome": "Steel", "Street steel": "Steel", "Shop steel": "Steel", "Zinc": "Steel", "Corrugated": "Steel", "Neon dead": "Steel", "Drain iron": "Street cast",
         "Street paint": "Paint dark", "Street iron": "Paint dark", "Street sheet": "Paint dark", "Shop paint black": "Paint dark", "Ironwork": "Paint dark", "Black": "Paint dark",
         "Street earth": "Street bark dark", "Street bark": "Street bark dark", "Street timber": "Old timber", "Street stone": "Granite kerb", "Granite": "Granite kerb", "Street glass": "Window glass", "Stucco red": "Brick red", "Street concrete": "Concrete", "Lantern mantle": "Street sodium"}


def fold(more=None):
    """Names that look alike at night become one, so a block stays under forty."""
    book = {**MERGE, **(more or {})}
    for o in C.scene.objects:
        if o.type != "MESH" or o.name.startswith("Backdrop"):
            continue
        for i, m in enumerate(o.data.materials):
            to = m and book.get(m.name)
            if to:
                if bpy.data.materials.get(to) is None or to not in MATS:
                    F.M(to) if to in F.BOOK else None
                if bpy.data.materials.get(to) is not None and to in MATS:
                    o.data.materials[i] = bpy.data.materials[to]


def thin_trees(reach=70):
    """A tree's branches go with distance; trunk, limbs and leaves stay. Every other spray of a pine goes too."""
    done_ = {}
    for o in list(C.scene.objects):
        if o.type != "MESH" or not o.name.startswith("Street tree") or o.name.startswith("Street tree grate") or "reach" in o:
            continue
        d = o.data
        if d.name not in done_:
            import bmesh
            pine, parts = "pine" in o.name, []
            for keep in (True, False):
                bm = bmesh.new(); bm.from_mesh(d); seen, kill, n = set(), [], 0
                for v in bm.verts:
                    if v in seen:
                        continue
                    pile, isle = [v], {v}
                    while pile:
                        for e in pile.pop().link_edges:
                            for w in e.verts:
                                if w not in isle:
                                    isle.add(w); pile.append(w)
                    seen |= isle; n += 1
                    small = (len(isle) == 4 and n % 5 < 2) if pine else (4 < len(isle) <= 20)
                    if small == keep:
                        kill += isle
                bmesh.ops.delete(bm, geom=kill, context="VERTS")
                m = d.copy(); bm.to_mesh(m); bm.free(); parts.append(m)
            done_[d.name] = parts
        a, b_ = done_[d.name]
        o.data = a
        if len(b_.polygons):
            q = o.copy(); q.data = b_; q["reach"] = reach; C.scene.collection.objects.link(q)


def fade(**k):
    """Small iron on the ground that nobody sees from far: fade(drain=60)."""
    for o in C.scene.objects:
        for n, r in k.items():
            if o.name.startswith("Street " + n) and "reach" not in o:
                o["reach"] = r


def pictures():
    """A car's picture comes along with a path that has lost its way."""
    for i in bpy.data.images:
        f = Path(bpy.path.abspath(i.filepath)) if i.filepath else None
        if f and not f.exists() and (ART_ / f.name).exists():
            i.filepath = str(ART_ / f.name)


def done(more=None):
    """finish(), and what the block costs."""
    pictures()
    fold(more)
    finish()
    r = tris()
    used = sorted({m.name for o in C.scene.objects if o.type == "MESH" and not o.name.startswith("Backdrop") for m in o.data.materials})
    print("BUDGET shell", r.get(0, 0), "all", sum(r.values()), "by reach", dict(sorted(r.items())), "materials", len(used), used, flush=True)
    who = {}
    for o in C.scene.objects:
        if o.type == "MESH" and not o.name.startswith("Backdrop") and "reach" not in o:
            k = o.name.split(".")[0]
            who[k] = who.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print("SHELL", sorted(who.items(), key=lambda q: -q[1])[:24], flush=True)
    who = {}
    for o in C.scene.objects:
        if o.type == "MESH" and not o.name.startswith("Backdrop") and "reach" in o:
            k = (o.name.split(".")[0], int(o["reach"]))
            who[k] = who.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print("NEAR", sorted(who.items(), key=lambda q: -q[1])[:24], flush=True)
