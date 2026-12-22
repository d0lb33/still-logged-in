"""What marlow, terrace and flatiron share: the theatre as the game really draws it, shops dealt into bays, floors, and a count of triangles."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from city import *  # noqa: E402,F401,F403
import city  # noqa: E402
import facade as F  # noqa: E402
import shops  # noqa: E402
import street as S  # noqa: E402

LOOK = bool(os.environ.get("AROUND"))
EDGE = -13.03                                              # where the game cuts the row west of the theatre, to open the alley


def _aside(objects):
    """What is only there to be looked at keeps its materials under other names, so that ours get the plain ones."""
    ms = {m for o in objects if getattr(o.data, "materials", None) for m in o.data.materials if m}
    for m in ms:
        if m.name not in MATS or m.name.split(".")[0] != m.name:
            m.name = "Backdrop " + m.name


def block(name, **kw):
    b = city.block(name, **kw)
    _aside([o for o in C.scene.objects if o.name.startswith("Backdrop") and o.type == "MESH" and not o.get("own_road")] if LOOK else [])
    return b


def theatre():
    """The approved theatre, cut the way tools/street_cut.py and street_city.py cut it for the game. Only for looking: nothing is brought in when the block is saved."""
    if not LOOK or os.environ.get("THEATRE") == "0":
        return
    import bmesh
    import marlow
    had = {o.name for o in bpy.data.objects}
    marlow.stand()
    _aside([o for o in bpy.data.objects if o.name not in had and o.type == "MESH"])
    for o in list(bpy.data.objects):
        if o.name in had:
            continue
        o["own"] = True
        if o.type != "MESH":
            continue
        n = o.name
        if "chunk far" in n:
            b = bmesh.new(); b.from_mesh(o.data)
            west = lambda f: all(v.co.x < -5 and v.co.y > -3 for v in f.verts)
            fs = [f for f in b.faces if west(f)]
            geom = list({v for f in fs for v in f.verts} | {e for f in fs for e in f.edges}) + fs
            bmesh.ops.bisect_plane(b, geom=geom, plane_co=(EDGE, 0, 0), plane_no=(1, 0, 0), clear_outer=False)
            bmesh.ops.delete(b, geom=[f for f in b.faces if west(f) and f.calc_center_median().x > EDGE + 0.001], context="FACES")
            b.to_mesh(o.data); b.free()
        elif "chunk street" in n or "chunk facade" in n:
            b = bmesh.new(); b.from_mesh(o.data)
            gone = []
            for f in b.faces:
                c = f.calc_center_median()
                if 9.4 < c.x < 14.0 and 1.2 < c.y < 8.2 and c.z < 1.95 or c.y > 23.3 and c.z < 2.4:
                    gone.append(f)
            bmesh.ops.delete(b, geom=gone, context="FACES")
            b.to_mesh(o.data); b.free()


def floor(poly, m, z=G, name="Floor", step=3.0):
    """A flat floor, outline in the block's metres, cut into squares: one long triangle across a yard gets one bad patch of light."""
    import bmesh
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) < 0:
        poly = poly[::-1]
    b = bmesh.new()
    b.faces.new([b.verts.new((x, y, z)) for x, y in poly])
    b.normal_update()
    bmesh.ops.triangulate(b, faces=b.faces[:])
    for i in (0, 1):
        lo, hi = min(p[i] for p in poly), max(p[i] for p in poly)
        c = math.floor(lo / step) * step + step
        while c < hi - 0.05:
            if c > lo + 0.05:
                n = Vector((1, 0, 0)) if i == 0 else Vector((0, 1, 0))
                bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=n * c, plane_no=n)
            c += step
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=[], edges=[k for k in b.edges if len(k.link_faces) == 2 and not any(abs(k.verts[0].co[i] - k.verts[1].co[i]) < 1e-4 and abs(k.verts[0].co[i] / step - round(k.verts[0].co[i] / step)) < 1e-4 for i in (0, 1))])
    d = bpy.data.meshes.new(name)
    b.to_mesh(d); b.free()
    d.materials.append(m)
    return city.K.put(d, name)


lib = city.K.lib
city.lib = lib


def by(front, s, out=0.0, turn=0.0):
    """with by(front, s, out): on the pavement, out metres in front of the building line. turn 180 faces the houses."""
    a = math.radians(front.yaw)
    x, y = front.point(s)
    return at(x + math.sin(a) * out, y - math.cos(a) * out, G, front.yaw + turn)


def yard_concrete():
    return mat("Yard concrete", "concrete_floor_worn_001", 2.6, (0.07, 0.066, 0.06), (0.15, 0.7), coat=0.3, stain=0.5, stain_scale=0.3)


def deal(b, plan, start=0):
    """Fill the shop bays of a building with shops: plan is a list of (kind, state, keywords) used in order round its fronts, inside the building's own frame.
    None leaves a bay for the caller. Returns what each bay got: (side, x0, x1)."""
    out, i = [], start
    for e in b["sides"]:
        for x0, x1 in e["bays"]:
            got = plan[i % len(plan)]
            i += 1
            out.append((e, x0, x1))
            if got is None:
                continue
            kind, state, kw = got
            with at(e["x"], e["y"], 0, e["yaw"]):
                with at((x0 + x1) / 2, 0, 0):
                    shops.shopfront(x1 - x0, kind, state=state, **{"seed": i * 7 + 1, "back": True, **kw})
    return out


def on(e, x, z=0.0, out=0.0):
    """with on(side, x): something fixed to that front of a building, x along it."""
    a = math.radians(e["yaw"])
    return at(e["x"] + math.cos(a) * x + math.sin(a) * out, e["y"] + math.sin(a) * x - math.cos(a) * out, z, e["yaw"])


def lamp_wall(x, z, watts=90, color=None, out=0.42, m="Ironwork"):
    """A tin shade on a bent pipe over a back door, facing -Y at the origin. The yard's own light."""
    s = F.Soup(f"wall lamp {x} {z}")
    s.tube(m, [(x, 0, z), (x, -out * 0.5, z + 0.12), (x, -out, z + 0.10), (x, -out, z)], 0.014, 5)
    s.lathe("Verdigris", x, -out, [(0.17, z - 0.10), (0.15, z - 0.06), (0.05, z), (0.0, z + 0.03)], 10)
    s.lathe("Verdigris", x, -out, [(0.0, z - 0.02), (0.05, z - 0.03), (0.165, z - 0.10)], 10)
    s.flush("Wall lamp")
    bulb = glow("Yard bulb", (1.0, 0.62, 0.30), 26, "night")
    o = lathe([(0, -0.055), (0.030, -0.045), (0.036, -0.015), (0.022, 0.02), (0, 0.03)], bulb, "Bulb", 8, loc=(x, -out, z - 0.075))
    light("spot", (x, -out, z - 0.13), color or kelvin(2600), watts, "night", 0.05, aim=(x, -out - 0.25, 0), angle=140, blend=0.9, name="Yard lamp")
    return o


def tube_light(x, z, L=1.2, watts=40, y=-0.09):
    """A cold tube in a wire guard over a yard door."""
    s = F.Soup(f"tube {x} {z}")
    s.box("Zinc", x - L / 2 - 0.05, x + L / 2 + 0.05, y - 0.02, 0, z + 0.03, z + 0.09, "k")
    with s.near(40):
        for i in range(7):
            c = x - L / 2 + L * i / 6
            s.tube("Ironwork", [(c, 0, z + 0.06), (c, y - 0.06, z + 0.03), (c, y - 0.05, z - 0.05), (c, 0, z - 0.07)], 0.004, 3)
    s.flush("Tube fitting")
    box(x, y, z - 0.012, L, 0.034, 0.034, glow("Shop cold tube", (0.80, 0.92, 1.0), 7, "night"), 0.0, name="Tube")
    light("area", (x, y - 0.05, z - 0.03), (0.72, 0.88, 1.0), watts, "night", L, aim=(x, y - 0.7, 0), size_y=0.06, name="Tube light")


def open_gate(s, *a, **k):
    """F.gate standing open. The kit hangs its chain and lock in mid-air between the leaves however far apart they are, so they are left off."""
    tube_, box_ = s.tube, s.box
    s.tube = lambda m, *q, **w: None if m == "Zinc" else tube_(m, *q, **w)
    s.box = lambda m, *q, **w: None if m == "Zinc" else box_(m, *q, **w)
    try:
        F.gate(s, *a, **k)
    finally:
        del s.tube, s.box


def plain_back(s, L, top, seed=0, wall="Brick common", floors=3, skip=(), doors=(), blind=(), lit=0.22, z0=0.0, pipes=True, first=1):
    """The back of a row, 0..L along the wall in the frame it is drawn in: sashes that do not quite line up, a few bricked in, pipes, doors with a step.
    skip: [(x0, x1)] where nothing may open. doors: [(x, kind)]. blind: windows (counted along) that somebody walled up."""
    import random
    r = random.Random(seed)
    n = max(1, round(L / 2.55))
    holes, wins = [], []
    k_ = 0
    for k in range(floors):
        for i in range(n):
            x = L * (i + 0.5) / n + r.uniform(-0.16, 0.16)
            w, h = r.choice(((0.92, 1.62), (0.92, 1.62), (0.62, 1.0))) if k else (0.92, 1.35)
            z = (4.0 + (k - 1) * 3.3 + 0.86 if k else 1.45) + r.choice((0, 0, 0, -0.9 if k > 1 and i % 4 == 2 else 0))
            k_ += 1
            if k < first or any(a - 0.5 < x < b + 0.5 for a, b in skip) or not k and any(abs(x - q) < 1.4 for q, _ in doors):
                continue
            if k_ in blind:
                s.box(wall, x - w / 2, x + w / 2, 0.055, 0.2, z, z + h, "k"); s.reveal(wall, F._outline(x - w / 2, x + w / 2, z, z + h), 0, 0.055)
                holes.append((x - w / 2, x + w / 2, z, z + h, 0)); F._sill(s, x, z, w, "Dressed stone", 0.05, 0.08, ends=0.05)
                continue
            holes.append((x - w / 2, x + w / 2, z, z + h, 0)); wins.append((x, z, w, h))
    for x, kind in doors:
        w = 2.6 if kind in ("loading", "garage", "roller") else 1.0
        holes.append((x - w / 2, x + w / 2, 0.0, 2.9 if w > 2 else 2.2, 0))
    s.wall(wall, 0, L, z0, top, holes)
    for x, z, w, h in wins:
        s.reveal(wall, F._outline(x - w / 2, x + w / 2, z, z + h), 0, 0.14)
        F.window(s, x, z, w, h, "sash", 0, "Paint cream", r.random() < lit, "home" if h > 1.1 else "stair", 0.14, r.choice(("2/2", "1/1")))
        F._sill(s, x, z, w, "Dressed stone", 0.05, 0.08, ends=0.05)
        F._lintel(s, x, z + h, w)
    for x, kind in doors:
        w = 2.6 if kind in ("loading", "garage", "roller") else 1.0
        h = 2.9 if w > 2 else 2.2
        s.reveal(wall, F._outline(x - w / 2, x + w / 2, 0, h), 0, 0.2, bottom=False)
        F.door(s, x, w, h, 0, kind, "Paint dark" if kind == "steel" else "Old timber", "Paint dark", 0.16, 0, False, 0.0 if w > 2 else 0.12)
        F._lintel(s, x, h, w)
    if pipes:
        for i in range(1, n, 3):
            x = L * i / n
            if not any(a - 0.2 < x < b + 0.2 for a, b in skip) and not any(abs(x - q) < (1.6 if k_ in ("loading", "garage", "roller") else 0.8) for q, k_ in doors):
                F.downpipe(s, x, 0.0, top - 0.5, 0.0, hopper=True, bend=r.choice((0, 0, 0.35)))
    if wins and r.random() < 0.9:
        x, z, w, h = wins[r.randrange(len(wins))]
        F.aircon(s, x, z + 0.05, 0.03, "window")


def infill(s, x0, x1, y0, y1, roof, top, wall="Brick common"):
    """The body the game's hollow row of house fronts stands on: a tar roof with a low wall round it."""
    s.add("Tar roof", [(x0, y0, roof), (x1, y0, roof), (x1, y1, roof), (x0, y1, roof)], [(0, 1, 2, 3)])
    for a, b in (((x1, y0), (x0, y0)), ((x0, y0), (x0, y1)), ((x0, y1), (x1, y1)), ((x1, y1), (x1, y0))):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        with s.turn(a[0], a[1], 0, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))):
            s.box(wall, 0, d, -0.26, 0.0, roof, top, "blrt")
            s.box("Dressed stone", -0.05, d + 0.05, -0.31, 0.04, top, top + 0.07, "b")


def ray(x, y, z, yaw, far=12):
    """How far the first wall is, looking along yaw (degrees from +X). For checks."""
    dg = bpy.context.evaluated_depsgraph_get()
    a = math.radians(yaw)
    hit = C.scene.ray_cast(dg, Vector((x, y, z)), Vector((math.cos(a), math.sin(a), 0)), distance=far)
    return (round((hit[1] - Vector((x, y, z))).length, 2), hit[4].name) if hit[0] else None


def count():
    """Triangles by reach, and the materials that are really used."""
    r, mats, big = {}, set(), {}
    for o in C.scene.objects:
        if o.type != "MESH" or o.name.startswith("Backdrop"):
            continue
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        k = int(o.get("reach", 0))
        r[k] = r.get(k, 0) + t
        q = o.name.split(".")[0].split(" ")[0]
        a = big.setdefault(q, [0, 0]); a[k > 0] += t
        for m in o.data.materials:
            if m:
                mats.add(m.name)
    print("COUNT always", r.get(0, 0), "in all", sum(r.values()), "by reach", dict(sorted(r.items())), len(mats), "materials", flush=True)
    print("MATERIALS", sorted(mats), flush=True)
    print("PARTS", {k: v for k, v in sorted(big.items(), key=lambda q: -sum(q[1]))[:26]}, flush=True)


SAME = {                                                   # kit materials that are the same stuff by night: one name instead of two saves a draw call each
    "Shop paint black": "Paint dark", "Shop paint cream": "Paint cream", "Shop steel": "Zinc", "Steel": "Zinc", "Chrome": "Zinc", "Shop timber": "Old timber", "Street timber": "Old timber",
    "Shop glass": "Window glass", "Street glass": "Window glass", "Car glass": "Window glass", "Black trim": "Street rubber", "Tyre": "Street rubber", "Cabin": "Paint dark", "Street cast": "Ironwork",
    "Street steel": "Ironwork", "Brake lens": "Traffic sheet", "Shop paint navy": "Paint dark", "Street concrete": "Dressed stone", "Neon dead": "Paint cream", "Street sheet": None, "Dressed stone": "Limestone", "Stucco red": "Brick common",
    "Shop paint oxblood": "Paint colour", "Amber lens": "Traffic sheet", "Headlamp": "Traffic sheet", "Lamp glass": "Traffic sheet", "Red lens": "Traffic sheet", "Street earth": "Street bark", "Shop tile": "Paint cream",
}
SHORT = {                                                  # street things and shop trim that need not be drawn from across the city
    "Street hydrant": 70, "Street grate": 45, "Street drain": 45, "Street bicycle": 75, "Street sacks": 70, "Street bench": 80, "Street bin": 75, "Street news": 80, "Street mail": 80, "Street plate": 60,
    "Shopfront art": 90, "Shopfront steel": 80, "Shopfront neon": 130, "Street planter": 75, "Street pallet": 70, "Street crate": 60, "Street meter": 60, "Street dumpster": 90, "Hotel sign neon": 150, "Street puddle": 45,
}


def fewer(extra=None):
    """Fold those together, and forget materials nothing in the block uses."""
    book = {**SAME, **(extra or {})}
    for i in bpy.data.images:                              # the parked vehicles look for their sheet one folder too high
        if i.source == "FILE" and i.filepath.endswith("/art/traffic_sheet.png") and not Path(bpy.path.abspath(i.filepath)).exists():
            i.filepath = str(Path(__file__).resolve().parents[2] / "art/traffic_sheet.png")
    seen = set()
    for o in C.scene.objects:
        if o.name.startswith("Backdrop") or not getattr(o.data, "materials", None) or o.data.name in seen:
            continue
        seen.add(o.data.name)
        for i, m in enumerate(o.data.materials):
            to = book.get(m.name) if m else None
            if to and to in MATS:
                o.data.materials[i] = bpy.data.materials[to]
    used = {m.name for o in C.scene.objects if getattr(o.data, "materials", None) for m in o.data.materials if m}
    for n in [n for n in MATS if n not in used]:
        del MATS[n]


def shorten(extra=None):
    for o in C.scene.objects:
        if o.type == "MESH" and not o.get("reach", 0):
            for k, m in {**SHORT, **(extra or {})}.items():
                if o.name.startswith(k):
                    o["reach"] = m


def heavy(n=30):
    big = {}
    for o in C.scene.objects:
        if o.type == "MESH" and not o.name.startswith("Backdrop") and not o.get("reach", 0):
            q = o.name.split(".")[0]
            a = big.setdefault(q, [0, 0]); a[0] += sum(len(p.vertices) - 2 for p in o.data.polygons); a[1] += 1
    print("HEAVY", sorted(big.items(), key=lambda q: -q[1][0])[:n], flush=True)


def close(extra=None, reach=None):
    fewer(extra)
    shorten(reach)
    count(); heavy()
    for o in C.scene.objects:                                  # the neighbours keep what they came with
        if o.name.startswith("Backdrop"):
            o["own"] = True
    finish()
