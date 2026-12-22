"""What the bus station and the television building share: a Soup that also knows flat paints, lit colours and this block's own pictures,
curved glass walls, floors cut to fit a lot exactly, big lit letters, cold yard lamps, vehicles with a name on their side."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import *  # noqa: E402,F401,F403
import city  # noqa: E402
import facade as F  # noqa: E402
import shops  # noqa: E402
import street as S  # noqa: E402
import bmesh  # noqa: E402
import _civic_art as A  # noqa: E402
from facade import FINE, FINEST  # noqa: E402

SHEET = "station"
COLD, NEUTRAL, WARM = (0.72, 0.88, 1.0), kelvin(4300), kelvin(3000)
SHORT = {"steel", "brass", "timber", "tile", "tube", "dead"} | {"neon." + k for k in shops.NEON}


def signs(lit):
    """This block's one sheet of pictures, as painted signs or with tubes behind it."""
    n = f"City {SHEET} signs" + (" lit" if lit else "")
    if n not in MATS:
        img = city.ROOT / "art" / f"city_{SHEET}.png"
        mat(n, image=img, rough=0.28, coat=0.3, dirt=0.0, stain=0.0, emit=(1.7, "night")) if lit else mat(n, image=img, rough=0.42, coat=0.2, dirt=0.3, stain=0.2)
    return n


class Civic(F.Soup):
    """A Soup whose materials can also be "chip:red" (flat paint), "glow:white" (a colour that shines), or a short name of the shop kit."""
    paint = None

    def sweep(s, m, *a, **k):
        if m in SHORT:
            shops.M(m); m = shops.NAMES[m]
        if ":" in m:                                       # a flat paint has no scan to lay along the line
            s.paint = m; super().sweep("Ironwork", *a, **k); s.paint = None
        else:
            super().sweep(m, *a, **k)

    def add(s, m, v, f, off=None, turn=0, uv=None):
        m = s.paint or m
        kind, _, n = m.partition(":")
        if kind in ("chip", "glow"):
            r = shops.BOOK["paint" if kind == "chip" else "lit"]["chip." + n]
            m = shops.NAMES["art" if kind == "chip" else "lit"]; shops.M("art" if kind == "chip" else "lit")
            f = np.asarray(f, np.int64).reshape(-1, 4)
            a, b = s.rng.uniform(0.25, 0.75), s.rng.uniform(0.25, 0.75)
            q = np.array([(a - 0.1, b - 0.1), (a + 0.1, b - 0.1), (a + 0.1, b + 0.1), (a - 0.1, b + 0.1)])
            uv = np.repeat((np.array(r[:2]) + (np.array(r[2:4]) - np.array(r[:2])) * q)[None], len(f), 0)
        elif m in SHORT:
            shops.M(m); m = shops.NAMES[m]
        super().add(m, v, f, off, turn, uv)

    def pic(s, name, x, y, z, w, h=None, lit=False, sheet=None, crop=(0, 0, 1, 1)):
        """A picture of this block's sheet (or one of the shop kit's, by sheet="shop"), bottom centre at x, y, z, facing -Y."""
        if sheet == "shop":
            k, r = shops.WHERE[name]; m = shops.NAMES["art" if k == "paint" else k]; shops.M("art" if k == "paint" else k)
        else:
            r, m = A.rect(SHEET, name), signs(lit)
        h = h or w / r[4]
        a, b, c, d = r[0] + (r[2] - r[0]) * crop[0], r[1] + (r[3] - r[1]) * crop[1], r[0] + (r[2] - r[0]) * crop[2], r[1] + (r[3] - r[1]) * crop[3]
        s.add(m, [(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], ((0, 1, 2, 3),), uv=[[(a, b), (c, b), (c, d), (a, d)]])
        return h

    def disc(s, name, x, y, z, r, lit=True, n=28):
        """The round middle of a picture."""
        q, m = A.rect(SHEET, name), signs(lit)
        t = [i * 2 * math.pi / n for i in range(n)]
        v = [(x, y, z)] + [(x + r * math.cos(a), y, z + r * math.sin(a)) for a in t]
        c, k = ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2), ((q[2] - q[0]) / 2, (q[3] - q[1]) / 2)
        w = [c] + [(c[0] + k[0] * 0.985 * math.cos(a), c[1] + k[1] * 0.985 * math.sin(a)) for a in t]
        f = [(0, 1 + i, 1 + (i + 1) % n, -1) for i in range(n)]
        s.add(m, v, f, uv=[[w[0], w[1 + i], w[1 + (i + 1) % n], w[0]] for i in range(n)])

    def sign(s, name, x, y, z, w, h=None, lit=False, deep=0.06, m="Paint dark", sheet=None):
        """A picture on a board with a rim: its back at y, bottom at z."""
        h = h or w / A.rect(SHEET, name)[4]
        s.block(m, x - w / 2 - 0.03, x + w / 2 + 0.03, y - deep, y, z - 0.03, z + h + 0.03, 0.01, "")
        s.pic(name, x, y - deep - 0.004, z, w, h, lit)
        return h

    def bar(s, m, a, b, t=0.05, t2=None):
        """A square bar from a to b, anywhere."""
        s.tube(m, [a, b], t * 0.707, 4, caps=False)

    def clock(s, x, y, z, r, time=(11, 8), lit=True, rim="Zinc", box=0.0):
        """A dial facing -Y, centre at x, y, z."""
        n = 28
        t = [i * 2 * math.pi / n for i in range(n)]
        ring = lambda k: [(x + r * k * math.cos(a), z + r * k * math.sin(a)) for a in t]
        s.ring(rim, ring(1.10), ring(0.985), y - 0.12, y - 0.02, out=y + 0.02)
        s.disc("dial", x, y - 0.03, z, r * 0.99, lit, n)
        for a, l, w in ((math.pi / 6 * (time[0] % 12 + time[1] / 60), 0.52, 0.085), (math.pi / 30 * time[1], 0.80, 0.055)):
            c, q = math.cos(a), math.sin(a)
            p = [(-w * 0.5, -0.16), (w * 0.5, -0.16), (w * 0.62, l * 0.7), (0, l), (-w * 0.62, l * 0.7)]
            s.prism("Paint dark", [(x + r * (u * c + v * q), z + r * (-u * q + v * c)) for u, v in p], y - 0.085, y - 0.055)
        s.prism("Paint dark", [(x + r * 0.06 * math.cos(a), z + r * 0.06 * math.sin(a)) for a in t[::3]], y - 0.10, y - 0.05)


def local(a, b):
    """x, y, yaw of a frame that starts at a, runs along x to b, and looks out to the right of the walk."""
    return a[0], a[1], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.hypot(b[0] - a[0], b[1] - a[1])


def curve(cx, cy, r, a0, a1, step=12.0):
    n = max(2, round(abs(a1 - a0) / step) + 1)
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]


def divide(path, pitch):
    """The same line with a point every so many metres on its long straights."""
    out = [path[0]]
    for a, b in zip(path, path[1:]):
        n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / pitch))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return out


def shift(path, d):
    """The line moved d metres outward (to the right of the walk)."""
    n = lib.offsets([tuple(p) for p in path])
    return [(p[0] + o.x * d, p[1] + o.y * d) for p, o in zip(path, n)]


def floors(lot, base, regions, z=G, name="Floor"):
    """One flat floor over a lot, cut into regions [(material, polygon)], later ones on top: no gaps, nothing lying on anything."""
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((x, y, z)) for x, y in lot])
    names = [base]
    tag = bm.faces.layers.int.new("m")
    for m, poly in regions:
        if m not in names:
            names.append(m)
        poly = [tuple(p) for p in poly]
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) < 0:
            poly = poly[::-1]
        lo, hi = np.min(poly, 0) - 1e-4, np.max(poly, 0) + 1e-4
        near_ = lambda: [f for f in bm.faces if not (min(v.co.x for v in f.verts) > hi[0] or max(v.co.x for v in f.verts) < lo[0] or min(v.co.y for v in f.verts) > hi[1] or max(v.co.y for v in f.verts) < lo[1])]
        for a, b in zip(poly, poly[1:] + poly[:1]):
            fs = near_()
            geom = list({e for f in fs for e in f.verts}) + list({e for f in fs for e in f.edges}) + fs
            bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(a[0], a[1], z), plane_no=(b[1] - a[1], a[0] - b[0], 0))
        for f in near_():
            c = f.calc_center_median()
            if city.inside((c.x, c.y), poly):
                f[tag] = names.index(m)
        for f in bm.faces:
            f.material_index = f[tag]
        bmesh.ops.dissolve_limit(bm, angle_limit=0.01, verts=bm.verts, edges=bm.edges, delimit={"MATERIAL"})
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    for i, n in enumerate(names):
        d = bpy.data.meshes.new(name)
        c = bm.copy()
        bmesh.ops.delete(c, geom=[f for f in c.faces if f.material_index != i], context="FACES")
        if len(c.faces):
            for f in c.faces:
                f.material_index = 0
            c.to_mesh(d)
            d.materials.append(bpy.data.materials.get(n) or F.M(n))
            put(d, f"{name} {n}")
        c.free()
    bm.free()


def line(a, b, w):
    """A painted line from a to b, w wide, as a polygon for floors()."""
    d = Vector((b[0] - a[0], b[1] - a[1])).normalized(); n = (-d.y * w / 2, d.x * w / 2)
    return [(a[0] - n[0], a[1] - n[1]), (b[0] - n[0], b[1] - n[1]), (b[0] + n[0], b[1] + n[1]), (a[0] + n[0], a[1] + n[1])]


def words(text, x, y, h, yaw=0.0, stretch=1.0, z=G + 0.006, m="Road paint"):
    """Letters painted on the ground, read by whoever looks along +Y turned by yaw."""
    p, f, _, w = shops.solid(text, F_FONT)
    o = lib.mesh([(a * h, c * h * stretch, 0) for a, c in p], f, bpy.data.materials[m], "Ground words", loc=(x, y, z), rot=(0, 0, math.radians(yaw)))
    return o


F_FONT = "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf"


def letters3d(text, h, color="red", face="chip:oxblood", deep=0.22, tube=0.030, gap=0.26, dead=(), halo=True, watts=60, back=0.09, twice=False):
    """Big standing letters with open trays and a tube in each, centred on x, feet at z 0, faces at y -deep. Returns their width."""
    b = shops.Bag()
    wide = sum(shops.STROKES[c][0] if c in shops.STROKES else 0.42 for c in text) * h + gap * h * (len(text) - 1)
    pen = -wide / 2
    for i, c in enumerate(text):
        q = shops.STROKES.get(c, (0.42, []))[0]
        if c in shops.STROKES:
            shops.channel(b, c, pen + q * h / 2, -deep, 0, h, face, "steel", deep)
            shops.neon(b, None, c, pen + q * h / 2, -deep - tube * 1.6, h * 0.06, h * 0.88, color, lit=i not in dead, r=tube, back=back)
        pen += (q + gap) * h
    b.done("Letters")
    if halo:
        n = max(1, round(wide / 3.5))
        for i in range(n):
            light("point", (-wide / 2 + (i + 0.5) * wide / n, -deep - 0.9, h * 0.5), shops.THROW[color], watts * h * wide / n, "night", 0.5, name="Letters light")
    return wide


def yard_lamp(x, y, yaw, h=9.0, watts=5200, heads=2, color=COLD):
    """A steel mast with cold floodlights leaning over a yard; they shine the way it faces."""
    s = Civic(int(x * 7 + y))
    with at(x, y, G, yaw):
        s.lathe("Zinc", 0, 0, [(0.26, 0.0), (0.26, 0.03), (0.12, 0.05), (0.105, 1.4), (0.085, h * 0.55), (0.062, h), (0.0, h + 0.05)], 8)
        s.box("Zinc", -0.11, 0.11, -0.13, -0.09, 0.5, 1.1, "k")
        s.bar("Zinc", (-0.55 * (heads - 1) - 0.3, 0, h - 0.12), (0.55 * (heads - 1) + 0.3, 0, h - 0.12), 0.08)
        with s.near(FINE):
            for a in (0.8, 2.36, 3.93, 5.5):
                s.lathe("Ironwork", 0.2 * math.cos(a), 0.2 * math.sin(a), [(0.02, 0.03), (0.02, 0.075), (0, 0.08)], 6)
            for k in range(int((h - 3) / 0.4)):
                q = 2.6 + k * 0.4; s.tube("Zinc", [(-0.24, 0, q), (0.24, 0, q)], 0.011, 4)
        for i in range(heads):
            c = (i - (heads - 1) / 2) * 1.1
            v = []
            for u, d in ((0.0, 0.0), (0.42, 0.16)):                       # a shallow box looking down and out
                for a in (-0.30, 0.30):
                    v += [(c + a, -0.06 - u, h - 0.10 + d), (c + a, -0.06 - u + 0.06, h + 0.06 + d)]
            s.add("Zinc", v, ((0, 4, 6, 2), (1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3), (4, 5, 7, 6), (0, 2, 3, 1)))
            g = lambda a, u: (c + a, -0.06 - u, h - 0.104 + 0.16 * u / 0.42 - 0.004)          # noqa: E731
            S.M("cold"); s.add("Street cold tube", [g(-0.26, 0.03), g(0.26, 0.03), g(0.26, 0.39), g(-0.26, 0.39)], ((3, 2, 1, 0),))
        s.flush("Yard lamp")
        light("spot", (0, -0.45, h - 0.12), color, watts, "night", 0.35, aim=(0, -h * 0.55, 0), angle=140, blend=0.7, name="Yard lamp")


def ramp(a, b, out=0.55, m="Granite kerb"):
    """A dropped kerb: from the kerb line a..b down to the road. The road lies to the right of a -> b."""
    d = Vector((b[0] - a[0], b[1] - a[1])).normalized(); n = Vector((d.y, -d.x)) * out
    k = 0.5
    v = [(a[0], a[1], G + 0.004), (b[0], b[1], G + 0.004), (b[0] + n.x - d.x * k, b[1] + n.y - d.y * k, 0.004), (a[0] + n.x + d.x * k, a[1] + n.y + d.y * k, 0.004), (a[0], a[1], 0.0), (b[0], b[1], 0.0)]
    s = F.Soup(3); M_ = bpy.data.materials[m]                                      # noqa: F841
    s.add(m, v, ((3, 2, 1, 0), (0, 4, 3, -1), (1, 2, 5, -1)))
    s.flush("Dropped kerb")


def side_text(name, dims, x, y, yaw, art, h, z, along, lit=False):
    """A name painted on both sides of a parked vehicle. dims: half width. along: where its middle is along the body (+ is the tail)."""
    s = Civic(4)
    with at(x, y, 0, yaw):
        for sg in (-1, 1):
            with s.turn(sg * dims, along, z, 90 * sg):
                s.pic(art, 0, 0, 0, h * A.rect(SHEET, art)[4], h, lit)
        s.flush("Livery")


def pictures():
    """Vehicles come out of their own file with picture paths relative to it; put them right or they turn magenta."""
    for i in bpy.data.images:
        q = Path(bpy.path.abspath(i.filepath)) if i.filepath else None
        if q and not q.exists() and (city.ROOT / "art" / q.name).exists():
            i.filepath = str(city.ROOT / "art" / q.name); i.reload()


SAME = {"Street steel": "Zinc", "Street cast": "Ironwork", "Street bronze": "Ironwork", "Street concrete": "Concrete", "Street timber": "Old timber", "Street cold tube": "Shop cold tube",
        "Street glass": "Window glass", "Shop glass": "Window glass", "Shop paint black": "Paint dark", "Shop paint navy": "Paint dark", "Shop paint green": "Paint colour", "Street rubber": "Paint dark",
        "Neon blue": "Neon white", "Slate": "Tar roof", "Corrugated": "Zinc", "Street sheeting": "Paint dark"}


def merge(more={}, keep=()):
    """One material where three kits each have their own: fewer changes of surface for the phone to draw. Vehicles are left alone."""
    for a, c in {**SAME, **more}.items():
        a, c = bpy.data.materials.get(a), bpy.data.materials.get(c)
        if a and c and a.name not in keep:
            for o in bpy.data.objects:
                if o.type == "MESH" and not o.name.startswith("Thing"):
                    for q in o.material_slots:
                        if q.material == a: q.material = c


def report(name):
    """Triangles as the game will count them, split by what is always drawn."""
    t, k = {}, {}
    for o in C.scene.objects:
        if o.type != "MESH" or o.name.startswith("Backdrop"):
            continue
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        g = "vehicles" if o.name.startswith("Thing") else "ground" if o.get("ground") else "reach" if "reach" in o else "shell"
        t[g] = t.get(g, 0) + n
        key = o.name.split(".")[0]; k[(g, key)] = k.get((g, key), 0) + n
    print("BUDGET", name, t, "all", sum(t.values()), flush=True)
    for (g, n), c in sorted(k.items(), key=lambda q: -q[1])[:int(os.environ.get("TOP", 16))]:
        print("   ", g, n, c)
    used = {m.name for o in C.scene.objects if o.type == "MESH" and not o.name.startswith("Backdrop") for m in o.data.materials if m}
    print("MATERIALS", len(used), sorted(used), flush=True)


def day():
    """Plain light, to judge the modelling by."""
    if os.environ.get("DAY"):
        w = C.scene.world.node_tree; b = w.nodes["Background"].inputs
        for l in list(b[0].links):
            w.links.remove(l)
        b[0].default_value, b[1].default_value = (0.75, 0.85, 1.0, 1), 1.3
        q = light("sun", (0, 0, 60), (1.0, 0.86, 0.7), 6, "night", size=0.02, name="Sun")
        q.rotation_euler = Vector((0.6, 0.7, -0.8)).to_track_quat("-Z", "Y").to_euler()
