"""Parts of the far west, shared by depot.py and gasworks.py: the railway viaduct and what stands on it, containers, wire fences, floodlights, wagons, what lies beyond.

Everything is built with West, facade.Soup with four more kinds of surface:
  "~red"        old street paint (street.PAINTS), laid by the metre
  "=price"      a picture of _west_art.py on a quad (0..1 across it)       "*tube"  the same, shining       "#mesh"  the same, cut out
Lines of things are modelled along x with their seen side to -Y, like the buildings, and turned into place with at()."""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "blender")); sys.path.insert(0, str(HERE.parent))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import city as CT  # noqa: E402
from city import *  # noqa: E402,F401,F403
import facade as F  # noqa: E402
import street as S  # noqa: E402
from _west_art import UV  # noqa: E402

COLD, SODIUM_ = (0.72, 0.90, 1.0), (1.0, 0.50, 0.17)


def west_mats():
    """Made once a block."""
    S.M("paint")
    mat("West sheet", image=CT.K.ART / "city_depot.png", color=(0.85, 0.85, 0.85), rough=0.38, coat=0.3, dirt=0.3, stain=0.2, stain_scale=1.2)
    mat("West lit", image=CT.K.ART / "city_depot.png", color=(1, 1, 1), rough=0.35, dirt=0, stain=0, emit=(5.0, "night"))
    mat("West cut", image=CT.K.ART / "city_gasworks.png", color=(0.8, 0.8, 0.8), rough=0.55, cutout=True, dirt=0.0, stain=0.2, stain_scale=1.0)
    mat("Ballast", "gravel_floor_02", 1.4, (0.055, 0.050, 0.046), (0.35, 0.95), normal=2.0, dirt=0.4, stain=0.6, stain_scale=0.5)
    mat("Coal", "tarred_gravel", 1.1, (0.016, 0.015, 0.016), (0.10, 0.75), normal=2.2, coat=0.3, dirt=0.3, stain=0.5, stain_scale=0.6)
    S.M("wood"); S.M("rubber")


class West(F.Soup):
    def add(s, m, v, f, off=None, turn=0, uv=None):
        c = m[0]
        if c == "~":
            f = np.asarray(f, np.int64).reshape(-1, 4)
            if not len(f):
                return
            v = np.asarray(v, np.float64).reshape(-1, 3)
            i = S.PAINTS.index(m[1:])
            tri = f[:, 3] < 0
            q = v[np.where(f < 0, f[:, :1], f)]                                   # m, 4, 3
            n = np.abs(np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])); n[tri] = np.abs(np.cross(q[tri, 1] - q[tri, 0], q[tri, 2] - q[tri, 0]))
            pr = F._PAIR[n.argmax(1)]
            p = np.take_along_axis(q, np.repeat(pr[:, None, :], 4, 1), 2) / 1.28
            lo, hi = p.min(1), p.max(1)
            size = np.maximum(hi - lo, 1e-5)
            k = np.minimum(1.0, 0.92 / size)
            g = np.random.default_rng(int(s.rng.random() * 1e9))
            room = np.maximum(0, 0.94 - size * k)
            at_ = 0.03 + g.random((len(f), 2)) * room
            uv = (p - lo[:, None]) * k[:, None] + at_[:, None]
            uv[..., 0] = (i % 4 + uv[..., 0]) / 4
            uv[..., 1] = 1 - (i // 4 + 1 - uv[..., 1]) / 4
            m = "Street paint"
        elif c in "=*#":
            name = m[1:]; a = UV[name]; m = {"=": "West sheet", "*": "West lit", "#": "West cut"}[c]
            f = np.asarray(f, np.int64).reshape(-1, 4)
            if uv is None:                                                       # only a quad or a patch of flat colour
                w = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)
                uv = np.repeat(w[None], len(f), 0) if len(f) == 1 else np.full((len(f), 4, 2), 0.5)
            uv = np.asarray(uv, float).reshape(-1, 4, 2)
            uv = np.array([a[1], a[2]]) + uv * np.array([a[3] - a[1], a[4] - a[2]])
        F.Soup.add(s, m, v, f, off, turn, uv)

    def sweep(s, m, *a, **k):
        if m[0] != "~":
            return F.Soup.sweep(s, m, *a, **k)
        F.MATS[m] = dict(tile=1.0)                                                # the kit only wants a size from it
        try:
            F.Soup.sweep(s, m, *a, **k)
        finally:
            del F.MATS[m]

    def grid(s, m, a, b, c, d, step=1.15):
        """A big flat sheet a b c d in pieces no larger than the paint can cover."""
        a, b, c, d = (np.array(q, float) for q in (a, b, c, d))
        n, k = max(1, round(np.linalg.norm(b - a) / step)), max(1, round(np.linalg.norm(d - a) / step))
        P = lambda u, w: (a * (1 - u) + b * u) * (1 - w) + (d * (1 - u) + c * u) * w
        v = [P(i / n, j / k) for j in range(k + 1) for i in range(n + 1)]
        s.add(m, v, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(k) for i in range(n)])

    def pic(s, name, x, y, z, w, h=None, mode="=", face="-y"):
        """A picture, bottom middle at x, y, z. face: -y, +y, -x, +x."""
        h = h or w / UV[name][5]
        u = {"-y": (1, 0), "+y": (-1, 0), "+x": (0, 1), "-x": (0, -1)}[face]
        p = lambda e, g: (x + u[0] * e, y + u[1] * e, z + g)
        s.add(mode + name, (p(-w / 2, 0), p(w / 2, 0), p(w / 2, h), p(-w / 2, h)), ((0, 1, 2, 3),))
        return h

    def pane_(s, m, x, y0, y1, z0, z1, e):
        """A flat patch facing +x (e 1) or -x (e -1)."""
        a, b = (y1, y0) if e < 0 else (y0, y1)
        s.add(m, [(x, a, z0), (x, b, z0), (x, b, z1), (x, a, z1)], ((0, 1, 2, 3),))

    def disc(s, m, x, y, z, r, t, sides=10):
        """A flat iron disc on a wall that faces -Y: its face at y, its edge back to y + t."""
        a = np.arange(sides) * 2 * math.pi / sides
        v = [(x + r * math.cos(q), y, z + r * math.sin(q)) for q in a] + [(x + r * math.cos(q), y + t, z + r * math.sin(q)) for q in a]
        s.add(m, v, [(0, i, i + 1, -1) for i in range(1, sides - 1)] + [((i + 1) % sides, i, i + sides, (i + 1) % sides + sides) for i in range(sides)])

    def rivets(s, m, a, b, n, r=0.018, out=(0, -1, 0)):
        """Domes along a line: four-sided, for near by."""
        a, b, o = np.array(a, float), np.array(b, float), np.array(out, float)
        d = b - a; d /= max(1e-9, np.linalg.norm(d)); e = np.cross(o, d)
        v, f = [], []
        for i in range(n):
            c = a + (b - a) * ((i + .5) / n); k = len(v)
            v += [c + d * r, c + e * r, c - d * r, c - e * r, c + o * r * .8]
            f += [(k + j, k + (j + 1) % 4, k + 4, -1) for j in range(4)]
        s.add(m, v, f)

    def ibeam(s, m, a, b, h=0.25, w=0.14, t=0.018):
        """A rolled beam from a to b, standing up."""
        a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a)
        up = np.array([0, 0, 1.0]) if abs(d[2]) < .9 else np.array([1.0, 0, 0])
        e = np.cross(d, up); e /= np.linalg.norm(e); up = np.cross(e, d)
        for q, ww, hh in ((h / 2, w, t), (-h / 2, w, t), (0, t, h)):
            v = [p + e * (x * ww / 2) + up * (q + z * hh / 2) for p in (a, b) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            s.add(m, v, [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])

    def wheel(s, x, y, z, r, w=0.12, m="Ironwork", side=1, sides=14):
        """A solid wheel whose face looks to -Y (side 1) or +Y (-1)."""
        a = np.arange(sides) * 2 * math.pi / sides
        y0, y1 = y - w / 2 * side, y + w / 2 * side
        ring = [(r, y0 + .02 * side), (r * .84, y0), (r * .80, y0 + .035 * side), (r * .30, y0 + .02 * side), (r * .22, y0 - .03 * side), (0.001, y0 - .03 * side)]
        v = [(x + q * math.cos(t), yy, z + q * math.sin(t)) for q, yy in ring for t in a] + [(x + r * math.cos(t), y1, z + r * math.sin(t)) for t in a]
        n = sides; f = []
        for j in range(len(ring) - 1):
            for i in range(n):
                q = (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i); f.append(q if side > 0 else q[::-1])
        k = len(ring) * n
        for i in range(n):
            q = (k + i, k + (i + 1) % n, (i + 1) % n, i); f.append(q if side > 0 else q[::-1])
        s.add(m, v, f)


# ---------------------------------------------------------------- things that are used many times share their meshes
_stamps = {}


def stamp(key, build, x=0.0, y=0.0, z=G, yaw=0.0):
    """build(soup) once; put the same meshes down again after that."""
    kept = _stamps.get(key)
    if kept is None:
        s = West(key); build(s); kept = []
        for o in s.flush(key):
            kept.append((o.data, o.get("reach"))); bpy.data.objects.remove(o)
        _stamps[key] = kept
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    out = []
    for d, reach in kept:
        o = put(d, key); o.matrix_world = m; o["own"] = True
        if reach:
            o["reach"] = reach
        out.append(o)
    return out


def tally():
    """Triangles by reach, everything counted where it stands, and the materials in use."""
    book, used, by = {}, set(), {}
    for o in C.scene.objects:
        if o.type == "MESH" and not o.name.startswith("Backdrop"):
            o.data.calc_loop_triangles(); r = int(o.get("reach", 0)); n = len(o.data.loop_triangles); book[r] = book.get(r, 0) + n
            used |= {m.name for m in o.data.materials if m}
            k = " ".join(w for w in o.name.split(".")[0].split()[:2]); a = by.setdefault(k, [0, 0]); a[0] += n if not r else 0; a[1] += n
    print("TALLY no reach", book.get(0, 0), "all", sum(book.values()), dict(sorted(book.items())), "materials", len(used), sorted(used), flush=True)
    print("TALLY by part", sorted(((k, *v) for k, v in by.items()), key=lambda q: -q[2])[:26], flush=True)


def settle(merge, thin):
    """Last thing before finish(). merge: {material: one already here that will do for it}. thin: {start of an object's name: reach} for clutter that says nothing from far off.
    Small parts of parked vehicles go at 90 m, their bodies and wheels stay."""
    for im in bpy.data.images:                                                    # parked.blend remembers its pictures from another folder
        if im.source == "FILE" and im.filepath and not Path(bpy.path.abspath(im.filepath)).exists():
            q = CT.K.ART / Path(im.filepath).name
            if q.exists():
                im.filepath = str(q); im.reload()
    done = set()
    for o in C.scene.objects:
        if o.type == "LIGHT":
            o.visible_camera = False
        if o.type != "MESH" or o.name.startswith("Backdrop"):
            continue
        d = o.data
        if d.name not in done:
            done.add(d.name)
            for i, m in enumerate(d.materials):
                if m:
                    n = re.sub(r"\.\d{3}$", "", m.name); q = merge.get(n, n)
                    if q != m.name:
                        d.materials[i] = bpy.data.materials.get(q) or F.M(q)
        if not o.get("reach"):
            for k, r in thin.items():
                if o.name.startswith(k):
                    o["reach"] = r; break
            else:
                if o.name.startswith("Thing") and d.materials and d.materials[0].name.split(" (")[0] not in ("Body paint", "Traffic sheet", "Car glass", "Tyre", "Street rubber"):
                    o["reach"] = 90


CARS = {"Tyre": "Street rubber", "Chrome": "Steel", "Headlamp": "Lamp glass", "Brake lens": "Red lens", "Cabin": "Black trim"}
KITS = {"Brick buff": "Brick red", "Granite": "Dressed stone", "Paint dark": "Ironwork", "Drain iron": "Ironwork", "Street cast": "Ironwork", "Street timber": "Old timber", "Street concrete": "Concrete", "Street earth": "Ballast", "Zinc": "Street steel",
        "Street glass": "Window glass", "Street sheeting": "Street rubber", "Limestone": "Dressed stone"}
THIN = {"Street pallets": 70, "Street crates": 70, "Street sacks": 50, "Street skip": 80, "Street dumpster": 80, "Street bin": 60, "Street drain": 40, "Street hydrant": 70, "Street newspaper": 60, "Tire heap": 70, "Weeds": 45, "Street pole": 0}


# ---------------------------------------------------------------- floors
def floor(rects, edge=None, z=G, step=6.0, name="Floor"):
    """rects: [(material, x0, x1, y0, y1)] side by side with no gaps. edge(y): a slanting right-hand side for those that reach the greatest x."""
    s = West(name); right = max(r[2] for r in rects)
    for m, x0, x1, y0, y1 in rects:
        nx, ny = max(1, math.ceil((x1 - x0) / step)), max(1, math.ceil((y1 - y0) / step))
        ys = [y0 + (y1 - y0) * j / ny for j in range(ny + 1)]
        X = lambda i, y: edge(y) if edge and i == nx and abs(x1 - right) < 1e-6 else x0 + (x1 - x0) * i / nx
        v = [(X(i, y), y, z) for y in ys for i in range(nx + 1)]
        s.add(m, v, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)], off=(0, 0, 0))
    return s.flush(name)


# ---------------------------------------------------------------- wire fence
def fence(points, h=2.4, z=None, barbs=True, plinth=True, seed=0, sway=0.03, holes=()):
    """Chain link along (x, y) points, its street side to the right of the walk. holes: numbers of bays where the wire is gone."""
    s = West(f"fence{seed}"); r = s.rng
    for a, b in zip(points, points[1:]):
        a, b = Vector(a), Vector(b); L = (b - a).length; n = max(1, round(L / 2.5)); yaw = math.degrees(math.atan2(b.y - a.y, b.x - a.x)); w = L / n
        for i in range(n + 1):
            p = a.lerp(b, i / n); g = (height(p.x, p.y) + G) if z is None else z
            q = a.lerp(b, min(1, (i + 1) / n)); g2 = (height(q.x, q.y) + G) if z is None else z
            with s.turn(p.x, p.y, g, yaw):
                t = r.uniform(-sway, sway)
                if barbs:
                    s.tube("~steel", [(0, 0, -.1), (t * .5, t * .3, h), (t * .5, t * .3 - .30, h + .34)], 0.028, 5, caps=True)
                else:
                    s.tube("~steel", [(0, 0, -.1), (t * .5, t * .3, h + .06)], 0.028, 5, caps=True)
                if i == n:
                    continue
                d = g2 - g
                if i not in holes:
                    s.add("#mesh", [(0.02, 0.0, .10), (w - .02, 0.0, .10 + d), (w - .02, 0, h - .03 + d), (.02, 0, h - .03)], ((0, 1, 2, 3),))
                s.tube("~steel", [(0, 0, h - .03), (w, 0, h - .03 + d)], 0.019, 4)
                with s.near(60):
                    s.tube("~steel", [(0, 0, .14), (w, 0, .14 + d)], 0.006, 3)
                if barbs:
                    for k in range(3):
                        y, zz = -.10 * (k + 1), h + .113 * (k + 1)
                        s.add("#barb", [(0, y, zz - .035), (w, y, zz - .035 + d), (w, y, zz + .035 + d), (0, y, zz + .035)], ((0, 1, 2, 3),))
                if plinth:
                    s.box("Concrete", 0, w, -.07, .07, -.05 + min(0, d), .10 + max(0, d) * .5, "lrb")
    return s.flush("Fence")


# ---------------------------------------------------------------- floodlight masts
def floodmast(x, y, z=G, h=13.5, yaw=0.0, heads=3, power=5200, aim=None, color=COLD, lit=True):
    """A tapering steel mast. Its lamps look to -Y (turned by yaw). The light is one wide spot for all the heads."""
    def build(s):
        s.box("Concrete", -.42, .42, -.42, .42, -.1, .22, "b")
        s.lathe("~steel", 0, 0, [(.17, .22), (.15, 2.2), (.11, h * .6), (.075, h)], 8)
        s.box("~steel", -.20, .20, -.20, .20, .22, .25, "b")
        s.box("~steel", -.11, .11, -.20, -.13, .9, 1.5, "k")
        s.box("~steel", -1.15, 1.15, -.06, .06, h - .10, h + .02, "")
        for i in range(heads):
            c = (i - (heads - 1) / 2) * (.82 if heads < 4 else .6)
            q = [(-.10, h + .06), (-.46, h - .10), (-.38, h + .34), (-.06, h + .30)]                 # side of the lamp, leaning down
            s.prism("~black", q, c - .24, c + .24, "x", ends=2)
            s.add(("*sodium" if color == SODIUM_ else "*tube") if lit else "=face", [(c - .21, -.452, h - .075), (c + .21, -.452, h - .075), (c + .21, -.392, h + .315), (c - .21, -.392, h + .315)], ((0, 1, 2, 3),))
            s.box("~steel", c - .03, c + .03, -.14, .04, h, h + .20, "")
        with s.near(45):
            for i in range(26):
                k = 2.4 + i * .4
                if k < h - .4:
                    q = 1 if i % 2 else -1; s.tube("~steel", [(q * .08, 0, k), (q * .30, 0, k), (q * .30, 0, k + .04)], .011, 4)
            for a in (-.15, .15):
                for b in (-.15, .15):
                    s.lathe("~steel", a, b, [(.022, .25), (.022, .29), (0, .30)], 6)
    stamp(f"Floodmast {h} {heads} {lit} {color[2]}", build, x, y, z, yaw)
    if lit:
        a = math.radians(yaw); f = (math.sin(a), -math.cos(a))
        t = aim or (x + f[0] * 13, y + f[1] * 13, z)
        light("spot", (x + f[0] * .75, y + f[1] * .75, z + h + .05), color, power * heads, "night", 0.35, aim=t, angle=128, blend=0.75, name="Floodlight")


# ---------------------------------------------------------------- containers
def container(x, y, z=G, yaw=0.0, L=6.06, color="red", word=None, code="code1"):
    """A shipping box, L along x, doors at its +x end. x, y: its middle."""
    w, h, c = 2.44, 2.59, "~" + color

    def build(s):
        a, b = -L / 2, L / 2
        for sx in (a, b - .16):
            for sy in (-w / 2, w / 2 - .16):
                s.box(c, sx, sx + .16, sy, sy + .16, 0, h, "tb")
                for zz in (0, h - .118):
                    s.box(c, sx - .006, sx + .166, sy - .006, sy + .166, zz, zz + .118, "")
        for sy in (-w / 2, w / 2 - .06):
            s.box(c, a + .1, b - .1, sy, sy + .06, 0.02, .17, "lr"); s.box(c, a + .1, b - .1, sy, sy + .06, h - .12, h - .012, "lr")
        s.grid(c, (a + .1, -w / 2 + .05, .15), (b - .1, -w / 2 + .05, .15), (b - .1, -w / 2 + .05, h - .1), (a + .1, -w / 2 + .05, h - .1))
        s.grid(c, (b - .1, w / 2 - .05, .15), (a + .1, w / 2 - .05, .15), (a + .1, w / 2 - .05, h - .1), (b - .1, w / 2 - .05, h - .1))
        s.grid(c, (a + .05, w / 2 - .1, .02), (a + .05, -w / 2 + .1, .02), (a + .05, -w / 2 + .1, h - .02), (a + .05, w / 2 - .1, h - .02))
        s.grid(c, (a, -w / 2, h - .03), (b, -w / 2, h - .03), (b, w / 2, h - .03), (a, w / 2, h - .03))
        s.grid(c, (b - .06, -w / 2 + .1, .02), (b - .06, w / 2 - .1, .02), (b - .06, w / 2 - .1, h - .02), (b - .06, -w / 2 + .1, h - .02))
        with s.near(70):                                       # the folds of the sheet: trapezes that stand proud
            pitch = .278
            n = int((L - .36) / pitch); x0 = -(n * pitch) / 2
            v, f = [], []
            for sy, q in ((-w / 2 + .05, -1), (w / 2 - .05, 1)):
                for i in range(n):
                    e = x0 + i * pitch; k = len(v)
                    v += [(e + t, sy + q * d, zz) for zz in (.17, h - .12) for t, d in ((.03, 0), (.10, .036), (.18, .036), (.25, 0))]
                    g = [(k + j, k + j + 1, k + j + 5, k + j + 4) for j in range(3)]
                    f += g if q < 0 else [t[::-1] for t in g]
            s.add(c, v, f)
            v, f = [], []
            for i in range(8):
                e = -w / 2 + .14 + i * .278; k = len(v)
                v += [(a + .05 - d, e + t, zz) for zz in (.10, h - .10) for t, d in ((.03, 0), (.10, .036), (.18, .036), (.25, 0))]
                f += [(k + j, k + j + 1, k + j + 5, k + j + 4)[::-1] for j in range(3)]
            s.add(c, v, f)
        with s.near(45):                                       # doors: four bars, their cams and handles
            s.box("~black", b - .062, b - .050, -.012, .012, .15, h - .14, "l")
            for q in (-.92, -.42, .42, .92):
                s.tube("~steel", [(b - .015, q, .10), (b - .015, q, h - .10)], .017, 5)
                for zz in (.16, .8, 1.7, h - .2):
                    s.box("~steel", b - .06, b + .006, q - .045, q + .045, zz, zz + .07, "l")
                t = -1 if q in (-.92, .42) else 1; zz = 1.12 + (.12 if abs(q) > .5 else 0)
                s.box("~steel", b - .012, b + .012, min(q, q - t * .36), max(q, q - t * .36), zz, zz + .04, "")
            for q in (-w / 2 + .10, w / 2 - .10):
                for zz in (.35, 1.0, 1.65, 2.2):
                    s.box("~steel", b - .06, b + .01, q - .05, q + .05, zz, zz + .11, "l")
        ww = {"kitti": 3.6, "orla": 3.0, "moyne": 3.4}.get(word)
        if ww:
            ww *= 1.5 if L > 8 else 1
            s.pic(word, 0, -w / 2 - .004, 1.15, ww, mode="#"); s.pic(word, 0, w / 2 + .004, 1.15, ww, mode="#", face="+y")
        s.pic(code, b - 1.0, -w / 2 - .003, 2.02, 1.3, mode="#"); s.pic(code, a + 1.0, w / 2 + .003, 2.02, 1.3, mode="#", face="+y")
        s.pic(code, b - .046, .66, 2.0, .7, mode="#", face="+x")
    return stamp(f"Container {L} {color} {word} {code}", build, x, y, z, yaw)


# ---------------------------------------------------------------- the railway
DECK, RAIL = 6.55, 6.86           # height of the ballast's foot and of the rails above the pavement


def viaduct(n, pitch=10.0, fills=None, seed=0, plain=False, end=(False, False), lamps=()):
    """n brick arches along x from 0, their face at y 0, the line behind (y .4 .. 8.6). fills: one word an arch:
    brick, doors, lit, roller, sheet, vault (open, 6 m deep), blind. plain: only the shape, for far off."""
    s = West(f"viaduct{seed}"); r = s.rng
    m, trim, L = "Brick soot", "Brick soot" if plain else "Dressed stone", n * pitch
    fills = fills or ["brick"] * n
    pier, crown, rise = 1.9, 5.0, 2.55
    top = DECK + .95
    holes = [(i * pitch + pier / 2, (i + 1) * pitch - pier / 2, -.05, crown, rise) for i in range(n)]
    s.wall(m, 0, L, 0, top, holes, 0.0, off=(0, 0, 0))
    s.quad(m, (L, .42, DECK), (0, .42, DECK), (0, .42, top), (L, .42, top), off=(0, 0, 0))
    s.sweep(trim, [(0, 0), (L, 0)], [(-.47, top), (.06, top), (.06, top + .10), (-.2, top + .16), (-.47, top + .10), (-.47, top)])
    s.sweep(trim, [(0, 0), (L, 0)], [(0, DECK - .42), (.09, DECK - .34), (.14, DECK - .22), (.14, DECK - .12), (0, DECK - .06)], caps=False)
    if not plain:
        with s.near(110):
            for k in range(int(L / .62)):                          # brick teeth under the string course
                s.box(m, k * .62 + .1, k * .62 + .36, -.075, 0, DECK - .66, DECK - .40, "kt")
    for i in range(n + 1):                                          # piers stand out, on a stone foot
        x = i * pitch; a, b = max(0, x - pier / 2 + .28), min(L, x + pier / 2 - .28)
        s.box(m, a, b, -.16, 0, 0, DECK - .42, "kbt", off=(0, 0, 0)); s.box(trim, a - .05, b + .05, -.24, 0, 0, .55, "kb"); s.prism(trim, [(-.24, .55), (0, .55), (0, .72), (-.16, .68)], a - .05, b + .05, "x", ends=2)
    kinds = dict(brick=.45, doors=.55, lit=.55, roller=.45, sheet=.40, blind=.30, vault=6.0)
    for i, kind in enumerate(fills):
        a, b = holes[i][:2]; w = b - a; d = kinds[kind]; o = F._outline(a, b, 0, crown, rise)
        s.reveal(m, o, 0, d, bottom=False)
        if not plain:
            F._voussoirs(s, (a + b) / 2, crown, w, rise, m, .42, .03)
        c = (a + b) / 2
        if kind == "blind":
            s.flat("Brick common", o, d); continue
        if kind == "brick":
            s.flat("Brick common", o, d)
            q = c + r.uniform(-1.6, 1.6); s.box(trim, q - .62, q + .62, d - .08, d, 1.45, 1.57, "k")
            s.quad("Old timber", (q - .5, d - .02, 1.57), (q + .5, d - .02, 1.57), (q + .5, d - .02, 2.5), (q - .5, d - .02, 2.5))
            with s.near(50):
                for k in range(5):
                    s.block("Old timber", q - .5 + k * .2 + .01, q - .5 + k * .2 + .19, d - .05, d - .02, 1.58 + r.uniform(0, .04), 2.48 + r.uniform(-.05, .05), .008)
                s.box("Old timber", q - .55, q + .55, d - .075, d - .05, 1.8, 1.92, "k")
        elif kind in ("doors", "lit"):
            lit = kind == "lit"; dw, dh = 3.6, 3.0
            hs = [(c - dw / 2, c + dw / 2, 0, dh, 0), (c - 2.9, c - 2.05, 1.3, 2.6, 0), (c - 1.5, c + 1.5, 3.35, 4.25, 0)]
            _arched(s, "Brick common", o, hs, d)
            with s.turn(0, d, 0):
                for q0, q1, z0, z1, _ in hs:
                    s.reveal("Old timber", F._outline(q0, q1, z0, z1), 0, .1)
                F.window(s, c - 2.475, 1.3, .85, 1.3, "steel", 0, "Paint dark", lit, "office", .1, plain=True)
                F.window(s, c, 3.35, 3.0, .9, "steel", 0, "Paint dark", 1.2 if lit else 0, "office", .1, plain=True)
                col = r.choice(("green", "burgundy", "blue", "olive", "brown"))
                for sgn in (-1, 1):
                    x0, x1 = (c - dw / 2 + .03, c - .015) if sgn < 0 else (c + .015, c + dw / 2 - .03)
                    s.grid("~" + col, (x0, .08, .06), (x1, .08, .06), (x1, .08, dh - .02), (x0, .08, dh - .02))
                    for z0, z1 in ((.06, .30), (1.42, 1.58), (dh - .2, dh - .02)):
                        s.box("~" + col, x0 + .16, x1 - .16, .045, .08, z0, z1, "klr")
                    for q in (x0, x1 - .16):
                        s.box("~" + col, q, q + .16, .04, .08, .06, dh - .02, "k")
                    with s.near(45):
                        for k in range(1, 9):
                            q = x0 + (x1 - x0) * k / 9; s.box("~black", q - .006, q + .006, .074, .082, .1, dh - .1, "k")
                        for z0 in (.42, dh - .42):
                            q0, q1 = (x0, x0 + 1.0) if sgn < 0 else (x1 - 1.0, x1); s.box("Ironwork", q0, q1, .025, .05, z0, z0 + .07, "k")
                s.box(trim, c - dw / 2 - .1, c + dw / 2 + .1, -.06, .0, 0, .10, "kb")
                s.box(trim, c - dw / 2 - .2, c + dw / 2 + .2, -.03, .0, dh, dh + .24, "k")
        elif kind == "roller":
            dw, dh = 5.0, 3.7
            _arched(s, "Corrugated", o, [(c - dw / 2, c + dw / 2, 0, dh, 0)], d)
            roller(s, c, d + .02, 0, dw, dh, r.choice(("grey", "teal", "steel")))
        elif kind == "sheet":
            s.flat("Corrugated", o, d)
            s.box("~black", c + .9, c + 1.85, d - .05, d, 0, 2.1, "kb"); s.quad("~grey", (c + .97, d - .055, .05), (c + 1.78, d - .055, .05), (c + 1.78, d - .055, 2.04), (c + .97, d - .055, 2.04))
            with s.near(60):
                for k in range(2):
                    s.box("Old timber", a + .15, b - .15, d - .05, d, 2.45 + k * .9, 2.57 + k * .9, "k")
        elif kind == "vault":
            s.flat("Brick common", o, d)
    for i in range(0, n + 1, 2):                                     # rain comes down off the line
        if 0 < i < n and not plain:
            F.downpipe(s, i * pitch + .1, .3, DECK - .3, -.16, "Ironwork", .06, True)
    if not plain:                                                    # bricks made good in another colour, tie plates
        for i in range(n):
            if r.random() < .6:
                x = max(.2, i * pitch + r.uniform(-.5, .1)); z = r.uniform(1, 4.5); F._patch(s, x, x + r.uniform(.3, .55), z, z + r.uniform(.4, 1.1), r.choice(("Brick red", "Brick buff")), -.164)
            with s.near(60):
                s.disc("Ironwork", i * pitch + pitch / 2, -.03, DECK - .85, .2, .03)
    for i in lamps:                                                  # a caged lamp on a pier
        with s.turn(i * pitch + .55, -.16, 0):
            bulkhead(s, 0, 0, 3.35, "sodium", .30, .16); s.tube("Ironwork", [(0, -.02, 3.5), (0, -.02, DECK - .45)], .014, 4)
        light("point", (i * pitch + .55, -.55, 3.42), SODIUM_, 420, "night", .10, name="Arch lamp")
    track(s, 0, L)
    if end[0]:
        s.quad(m, (0, 8.6, 0), (0, 0, 0), (0, 0, top), (0, 8.6, top))
    if end[1]:
        s.quad(m, (L, 0, 0), (L, 8.6, 0), (L, 8.6, top), (L, 0, top))
    s.quad(m, (L, 8.6, 0), (0, 8.6, 0), (0, 8.6, DECK + .5), (L, 8.6, DECK + .5))
    return s.flush("Viaduct")


def _arched(s, m, outline, holes, y):
    """A flat wall filling an arch, with square holes that stay under the curve: columns of quads between their edges."""
    xs = sorted({round(p[0], 4) for p in outline} | {round(q, 4) for h in holes for q in h[:2]})
    xs = [xs[0]] + [b for a, b in zip(xs, xs[1:]) if b - a > .002]
    for a, b in zip(xs, xs[1:]):
        t0, t1 = F._under(outline, a), F._under(outline, b); c = (a + b) / 2
        z = 0.0
        for h in sorted((h for h in holes if h[0] - .003 < c < h[1] + .003), key=lambda h: h[2]):
            if h[2] > z:
                s.quad(m, (a, y, z), (b, y, z), (b, y, h[2]), (a, y, h[2]), off=(0, 0, 0))
            z = h[3]
        s.quad(m, (a, y, z), (b, y, z), (b, y, max(z, t1)), (a, y, max(z, t0)), off=(0, 0, 0))


def roller(s, x, y, z, w, h, color="grey", up=0.0):
    """A roll-up steel door in the wall behind y: slats near by, guides, a hood. up: how far it stands open."""
    c = "~" + color; b = z + up * h
    s.grid(c, (x - w / 2, y, b), (x + w / 2, y, b), (x + w / 2, y, z + h), (x - w / 2, y, z + h))
    for q in (-1, 1):
        s.box("~steel", x + q * w / 2 - .06, x + q * w / 2 + .06, y - .07, y, z, z + h, "kb")
    s.box("~steel", x - w / 2 - .1, x + w / 2 + .1, y - .32, y, z + h - .04, z + h + .36, "k")
    s.box("~black", x - w / 2 + .05, x + w / 2 - .05, y - .035, y, b, b + .10, "k")
    with s.near(55):
        n = int((z + h - b) / .11); v, f = [], []
        for i in range(n):
            e = b + .10 + i * .11
            if e + .11 > z + h:
                break
            k = len(v); v += [(x + q * (w / 2 - .05), y - d, zz) for zz, d in ((e, .004), (e + .04, .022), (e + .08, .022), (e + .108, .004)) for q in (-1, 1)]
            f += [(k + 2 * j, k + 2 * j + 1, k + 2 * j + 3, k + 2 * j + 2) for j in range(3)]
        s.add(c, v, f)


def track(s, x0, x1, y=(2.3, 6.4), z=DECK):
    """Ballast, sleepers and rails. y: the middle of each line."""
    s.quad("Ballast", (x0, .42, z + .02), (x1, .42, z + .02), (x1, 8.6, z + .02), (x0, 8.6, z + .02))
    for c in y:
        s.sweep("Ballast", [(x0, c), (x1, c)], [(1.55, z + .02), (1.25, z + .15), (-1.25, z + .15), (-1.55, z + .02)], caps=False)
        for q in (-.7175, .7175):
            s.box("Ironwork", x0, x1, c + q - .035, c + q + .035, z + .17, z + .31, "blr")
        with s.near(45):
            for i in range(int((x1 - x0) / .7)):
                e = x0 + .3 + i * .7; s.box("Old timber", e, e + .23, c - 1.25, c + 1.25, z + .13, z + .19, "b")


def _bogie(s, x):
    for k in (-.88, .88):
        s.wheel(x + k, -.75, .42, .42, .13)
        s.box("~black", x + k - .16, x + k + .16, -1.05, -.91, .28, .58, "k")
    s.box("~black", x - 1.25, x + 1.25, -1.0, -.90, .42, .62, "k"); s.box("~black", x - .35, x + .35, -1.03, -.91, .28, .78, "k")


def _under_frame(s, L):
    s.box("~black", -L / 2, L / 2, -1.32, 1.32, .92, 1.12, "")
    for e in (-L / 2 - .45, L / 2):
        s.box("Ironwork", e, e + .45, -.12, .12, .78, 1.0, "")
    for e in (-1, 1):
        _bogie(s, e * (L / 2 - 1.9))
        with s.near(70):
            q = e * (L / 2 - .3)
            for k in range(4):
                s.box("~black", q - .22, q + .22, -1.56, -1.52, .35 + k * .3, .39 + k * .3, "")
            for w in (-.22, .22):
                s.box("~black", q + w - .02, q + w + .02, -1.56, -1.50, .33, 1.3, "")


def wagon(kind, x, y=2.3, color="brown", word="road1"):
    """A goods wagon standing on the line, long side along x, on rails at RAIL. y: which line. Use inside at() of the viaduct. Its far side is plain."""
    L = dict(box=12.4, tank=11.0, open=11.6, flat=13.0, caboose=9.4, shunter=10.6)[kind]
    c = "~" + color

    def build(s):
        r = s.rng; h = L / 2
        _under_frame(s, L)
        if kind == "box":
            s.grid(c, (-h, -1.42, 1.05), (h, -1.42, 1.05), (h, -1.42, 3.85), (-h, -1.42, 3.85))
            s.grid(c, (h, 1.42, 1.05), (-h, 1.42, 1.05), (-h, 1.42, 3.85), (h, 1.42, 3.85), 2.4)
            pts = [(-1.5, 3.82), (-1.42, 3.95), (-.8, 4.16), (0, 4.24), (.8, 4.16), (1.42, 3.95), (1.5, 3.82)]
            for e in (-1, 1):
                a, b = (1.42, -1.42) if e < 0 else (-1.42, 1.42)
                s.grid(c, (e * h, a, 1.05), (e * h, b, 1.05), (e * h, b, 3.85), (e * h, a, 3.85)); s.prism(c, pts, e * h, e * h + e * .02, "x", ends=2)
            for (a, za), (b, zb) in zip(pts, pts[1:]):
                s.quad("~steel", (h + .05, a, za), (h + .05, b, zb), (-h - .05, b, zb), (-h - .05, a, za))
            for i in range(17):                                                                      # ribs
                e = -h + .06 + i * (L - .12) / 16
                if abs(e) > 1.45:
                    s.box(c, e - .035, e + .035, -1.50, -1.42, 1.05, 3.82, "ktb")
            s.grid(c, (-1.35, -1.54, 1.12), (1.35, -1.54, 1.12), (1.35, -1.54, 3.72), (-1.35, -1.54, 3.72)); s.box(c, -1.35, 1.35, -1.54, -1.42, 1.12, 3.72, "fk")
            for z in (1.0, 3.74):
                s.box("~black", -1.5, 4.0, -1.58, -1.42, z, z + .08, "k")
            with s.near(70):
                for z in (1.7, 2.4, 3.1):
                    s.box(c, -1.33, 1.33, -1.565, -1.54, z, z + .05, "k")
                s.box("~steel", -1.2, -1.14, -1.62, -1.54, 1.5, 2.3, "k")
            s.pic(word, 3.6, -1.506, 2.95, 2.9, mode="#"); s.pic("ton", 3.2, -1.506, 1.45, 1.3, mode="#")
        elif kind == "tank":
            n = 16; R = 1.36; zc = 2.55
            prof = [(-h + .35, .01), (-h + .38, .8), (-h + .55, 1.18), (-h + .85, R)] + [(e, R) for e in np.linspace(-h + 1.6, h - 1.6, 6)] + [(h - .85, R), (h - .55, 1.18), (h - .38, .8), (h - .35, .01)]
            v = [(e, q * math.cos(t), zc + q * math.sin(t)) for e, q in prof for t in np.arange(n) * 2 * math.pi / n]
            s.add(c, v, [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n)[::-1] for j in range(len(prof) - 1) for i in range(n)])
            for e in (-3.2, 0, 3.2):
                s.tube("~black", [(e, 1.39 * math.cos(t), zc + 1.39 * math.sin(t)) for t in np.linspace(math.pi * 1.45, -math.pi * .45, 17)], .035, 4)
            s.lathe(c, 0, 0, [(.62, 3.85), (.62, 4.18), (.5, 4.28), (0, 4.32)], 12); s.box("~black", -1.4, 1.4, -.75, -.66, 3.86, 3.92, ""); s.tube("~steel", [(-1.4, -.72, 3.7), (-1.4, -.72, 4.75), (1.4, -.72, 4.75), (1.4, -.72, 3.7)], .02, 4)
            for e in (-3.6, 3.6):
                s.box("~black", e - .3, e + .3, -1.1, 1.1, 1.1, 1.6, "")
            with s.near(70):
                for k in range(7):
                    s.box("~black", -.22, .22, -1.46, -1.44, 1.3 + k * .32, 1.34 + k * .32, "")
                for w in (-.22, .22):
                    s.tube("~black", [(w, -1.45, 1.1), (w, -1.45, 3.3), (w, -.72, 3.9)], .02, 4)
            s.pic(word, 2.4, -1.385, 2.42, 1.9, mode="#")
        elif kind == "open":
            for q, k in ((-1.42, 1), (1.42, -1)):
                s.grid(c, (-h * k, q, 1.05), (h * k, q, 1.05), (h * k, q, 2.62), (-h * k, q, 2.62))
                s.quad(c, (h * k, q + k * .05, 2.2), (-h * k, q + k * .05, 2.2), (-h * k, q + k * .05, 2.62), (h * k, q + k * .05, 2.62))
            for e in (-1, 1):
                s.box(c, e * h - .05, e * h + .05, -1.42, 1.42, 1.05, 2.62, "")
            s.box("~black", -h, h, -1.50, -1.36, 2.56, 2.70, "")
            for i in range(11):
                e = -h + .1 + i * (L - .2) / 10; s.box(c, e - .05, e + .05, -1.52, -1.42, 1.05, 2.56, "ktb")
            heap(s, "Coal", (-h + .1, h - .1), (-1.35, 1.35), 2.3, .75, r)
            s.pic(word, 2.9, -1.427, 1.7, 1.02, mode="#")
        elif kind == "flat":
            s.box("Old timber", -h, h, -1.38, 1.38, 1.12, 1.2, "b")
            for i in range(9):
                e = -h + .5 + i * (L - 1) / 8; s.box("~black", e - .05, e + .05, -1.44, -1.36, .95, 1.5, "")
        elif kind == "caboose":
            b0 = h - 1.0
            s.grid(c, (-b0, -1.40, 1.05), (b0, -1.40, 1.05), (b0, -1.40, 3.35), (-b0, -1.40, 3.35)); s.grid(c, (b0, 1.40, 1.05), (-b0, 1.40, 1.05), (-b0, 1.40, 3.35), (b0, 1.40, 3.35), 2.4)
            for e in (-1, 1):
                a, b = (1.4, -1.4) if e < 0 else (-1.4, 1.4)
                s.grid(c, (e * b0, a, 1.05), (e * b0, b, 1.05), (e * b0, b, 3.35), (e * b0, a, 3.35)); s.box("~cream", e * b0 - .03, e * b0 + .03, -.35, .35, 1.12, 3.05, "tb"); s.pane_("*warm" if e < 0 else "=face", e * (b0 + .035), -.2, .2, 2.2, 2.85, e)
                s.box("~black", e * (h - .5) - .5, e * (h - .5) + .5, -1.35, 1.35, 1.06, 1.12, "")
                s.tube("~yellow", [(e * h, -1.3, 1.1), (e * h, -1.3, 2.1), (e * h, 1.3, 2.1), (e * h, 1.3, 1.1)], .025, 5); s.tube("~yellow", [(e * h, -1.3, 1.6), (e * h, 1.3, 1.6)], .018, 4)
            pts = [(-1.62, 3.30), (-1.0, 3.52), (0, 3.62), (1.0, 3.52), (1.62, 3.30)]
            for (a, za), (b, zb) in zip(pts, pts[1:]):
                s.quad("~black", (h, a, za), (h, b, zb), (-h, b, zb), (-h, a, za)); s.quad("~black", (-h, a, za - .06), (-h, b, zb - .06), (h, b, zb - .06), (h, a, za - .06))
            s.box(c, -1.3, 1.3, -1.05, 1.05, 3.4, 4.25, "b"); s.box("~black", -1.45, 1.45, -1.2, 1.2, 4.25, 4.33, "")
            for e in (-.75, .0, .75):
                s.pic("warm", e, -1.056, 3.72, .46, .36, "*"); s.box("~cream", e - .27, e + .27, -1.075, -1.05, 3.68, 3.72, "k")
            for e, q in ((-2.4, 1), (-1.2, 1), (1.2, 0), (2.5, 1)):
                s.box("~cream", e - .36, e + .36, -1.43, -1.40, 2.02, 2.94, "k"); s.pic("warm" if q else "dim", e, -1.434, 2.08, .58, .78, "*" if q else "=")
                with s.near(60):
                    s.box("~cream", e - .015, e + .015, -1.445, -1.43, 2.08, 2.86, "k"); s.box("~cream", e - .29, e + .29, -1.445, -1.43, 2.45, 2.48, "k")
            s.tube("~black", [(2.0, .3, 3.5), (2.0, .3, 4.7)], .09, 8); s.lathe("~black", 2.0, .3, [(.16, 4.7), (.16, 4.76), (0, 4.9)], 8)
            for q in (-1.15, 1.15):
                s.box("~black", -h - .06, -h + .06, q - .09, q + .09, 2.12, 2.42, ""); s.box("*red", -h - .075, -h - .06, q - .07, q + .07, 2.18, 2.36, "r"); s.box("*red", -h - .045, -h + .045, q - .105, q + .105, 2.18, 2.36, "rl")
        elif kind == "shunter":
            s.box(c, -h + .5, h - 3.2, -.95, .95, 1.12, 2.75, "b"); s.prism(c, [(-.95, 2.75), (.95, 2.75), (.6, 2.98), (-.6, 2.98)], -h + .5, h - 3.2, "x", ends=2)
            s.box(c, h - 3.2, h - 1.0, -1.42, 1.42, 1.12, 3.65, "b"); pts = [(-1.5, 3.6), (-.8, 3.85), (.8, 3.85), (1.5, 3.6)]
            for (a, za), (b, zb) in zip(pts, pts[1:]):
                s.quad("~black", (h - .85, a, za), (h - .85, b, zb), (h - 3.35, b, zb), (h - 3.35, a, za))
            for e in (h - 2.65, h - 1.6):
                s.pic("dim", e, -1.425, 2.45, .75, .85)
            for a, b in ((-h + .02, -h + .5), (h - .5, h - .02)):
                s.box("~yellow", a, b, -1.36, 1.36, .88, 1.35, "")
            for i in range(7):
                e = -h + .9 + i * .85; s.box("~black", e, e + .62, -.965, -.95, 1.35, 2.35, "k")
            s.tube("~yellow", [(-h + .1, -1.3, 1.1), (-h + .1, -1.3, 2.05), (h - 3.3, -1.3, 2.05)], .022, 5)
            for e in (-h + 1.6, -h + 3.2, h - 4):
                s.tube("~yellow", [(e, -1.3, 1.1), (e, -1.3, 2.05)], .02, 4)
            s.lathe("~black", -h + 2.6, 0, [(.18, 2.95), (.18, 3.35), (.24, 3.4), (0, 3.41)], 10)
    return stamp(f"Wagon {kind} {color} {word}", build, x, y, RAIL, 0)


def heap(s, m, xs, ys, z, h, r, n=14, k=6):
    """Something loose that was tipped: rough, highest along the middle."""
    v = []
    for j in range(k + 1):
        for i in range(n + 1):
            u, w = i / n, j / k
            e = (max(0, math.sin(math.pi * w)) ** .7) * (min(1, 6 * u, 6 * (1 - u)) ** .6)
            v.append((xs[0] + (xs[1] - xs[0]) * u, ys[0] + (ys[1] - ys[0]) * w, z + h * e * (.62 + .38 * math.sin(u * 13 + 1.3 * math.sin(u * 5))) * r.uniform(.86, 1.08)))
    s.add(m, v, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(k) for i in range(n)])


# ---------------------------------------------------------------- small things
def weeds(points, seed=0, size=(.35, .8), n=2):
    """Crossed cards of dead grass and dock at (x, y)."""
    s = West(f"weeds{seed}"); r = s.rng
    with s.near(45):
        for p in points:
            z = height(*p[:2]) + G if len(p) < 3 else p[2]
            h = r.uniform(*size); k = f"#weed{r.randrange(4)}"; w = h * r.uniform(1.0, 1.4); t = r.uniform(0, 3.1)
            for j in range(n):
                a, b = math.cos(t + j * math.pi / n) * w / 2, math.sin(t + j * math.pi / n) * w / 2
                s.add(k, [(p[0] - a, p[1] - b, z - .03), (p[0] + a, p[1] + b, z - .03), (p[0] + a, p[1] + b, z + h), (p[0] - a, p[1] - b, z + h)], ((0, 1, 2, 3),))
    return s.flush("Weeds")


def tyre(s, x, y, z, r=.33, w=.2, stand=False):
    """One old tyre lying flat, or standing on its tread facing -Y."""
    prof = [(r * .62, 0), (r * .8, -.01), (r, .04), (r, w - .04), (r * .8, w + .01), (r * .62, w), (r * .56, w / 2), (r * .62, 0)]
    if not stand:
        s.lathe("Street rubber", x, y, [(q, z + t) for q, t in prof], 14)
    else:
        n = 14; a = np.arange(n) * 2 * math.pi / n
        v = [(x + q * math.cos(t), y + e - w / 2, z + r + q * math.sin(t)) for q, e in prof for t in a]
        s.add("Street rubber", v, [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(len(prof) - 1) for i in range(n)])


def bulkhead(s, x, y, z, name="tube", w=.22, h=.12):
    """A caged lamp on a wall that faces -Y."""
    s.box("~black", x - w / 2 - .03, x + w / 2 + .03, y - .05, y, z - .03, z + h + .03, "k"); s.box("*" + name, x - w / 2, x + w / 2, y - .11, y - .05, z, z + h, "k")
    with s.near(35):
        for q in (-.3, 0, .3):
            s.box("~black", x + q * w - .006, x + q * w + .006, y - .122, y - .05, z - .012, z + h + .012, "k")


def reeded(s, x, y, z, w, name="tube"):
    """A long tube lamp under a tin hood, hung along x."""
    s.prism("~steel", [(-.11, z), (.11, z), (.04, z + .07), (-.04, z + .07)], x - w / 2 - .04, x + w / 2 + .04, "x", ends=2)
    s.box("*" + name, x - w / 2, x + w / 2, y - .022, y + .022, z - .045, z + .002, "t")


# ---------------------------------------------------------------- what lies beyond the edge
def beyond(shapes, lamps=(), name="Far"):
    """Shapes nobody can reach, black against the sky. shapes: ("box", x0, x1, y0, y1, z0, z1), ("stack", x, y, h, r), ("gable", x0, x1, y0, y1, eaves, rise), ("crane", x, y, h, reach). lamps: (x, y, z, size, name of a lit patch)."""
    mat("Far dark", None, 1.0, (0.010, 0.011, 0.013), 0.9, dirt=0, stain=0)
    s = West(name)
    for q in shapes:
        k = q[0]
        if k == "box":
            s.box("Far dark", *q[1:], skip="b")
        elif k == "stack":
            _, x, y, h, r = q; s.lathe("Far dark", x, y, [(r, 0), (r * .72, h * .96), (r * .84, h * .965), (r * .84, h), (0, h)], 9)
        elif k == "gable":
            _, x0, x1, y0, y1, e, u = q; s.box("Far dark", x0, x1, y0, y1, 0, e, "bt"); c = (y0 + y1) / 2
            s.add("Far dark", [(x0, y0, e), (x1, y0, e), (x1, c, e + u), (x0, c, e + u), (x0, y1, e), (x1, y1, e)], ((0, 1, 2, 3), (3, 2, 5, 4), (1, 5, 2, -1), (4, 0, 3, -1)))
        elif k == "crane":
            _, x, y, h, reach = q
            for a, b in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
                s.tube("Far dark", [(x + a, y + b, 0), (x + a * .5, y + b * .5, h * .55)], .28, 4)
            s.box("Far dark", x - 1.6, x + 1.6, y - 2.2, y + 1.6, h * .55, h * .55 + 3, "b")
            s.tube("Far dark", [(x, y, h * .6), (x + reach, y - reach * .25, h)], .34, 4); s.tube("Far dark", [(x - 1, y, h * .8), (x + reach, y - reach * .25, h)], .10, 3); s.tube("Far dark", [(x - 1, y, h * .55), (x - 1, y, h * .8)], .2, 4)
            s.tube("Far dark", [(x + reach, y - reach * .25, h), (x + reach, y - reach * .25, h * .35)], .07, 3)
    for x, y, z, a, n in lamps:
        s.add("*" + n, [(x, y - a, z), (x, y + a, z), (x, y + a, z + a), (x, y - a, z + a)], ((0, 1, 2, 3),)); s.add("*" + n, [(x - a, y, z), (x + a, y, z), (x + a, y, z + a), (x - a, y, z + a)], ((0, 1, 2, 3),))
    return s.flush(name)


# ---------------------------------------------------------------- floors of any outline, dark land, pipes
def _clip(p, k, c, sign):
    """Keep the part of polygon p where sign * (p[k] - c) >= 0."""
    out = []
    for i in range(len(p)):
        a, b = p[i - 1], p[i]; da, db = sign * (a[k] - c), sign * (b[k] - c)
        if (da >= 0) != (db >= 0):
            t = da / (da - db); out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        if db >= 0:
            out.append(b)
    return out


def land(poly, pick, step=6.0, z=None, name="Floor"):
    """A floor over any outline, cut on a grid. pick(x, y) names the material of a square. z: a number, or None to follow the ground."""
    s = West(name); xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    for i in range(int(math.floor(min(xs) / step)), int(math.ceil(max(xs) / step))):
        for j in range(int(math.floor(min(ys) / step)), int(math.ceil(max(ys) / step))):
            q = poly
            for k, c, g in ((0, i * step, 1), (0, (i + 1) * step, -1), (1, j * step, 1), (1, (j + 1) * step, -1)):
                q = _clip(q, k, c, g) if q else q
            r = []
            for p in q or ():
                if not r or math.dist(p, r[-1]) > 1e-4:
                    r.append(p)
            if len(r) > 2 and math.dist(r[0], r[-1]) < 1e-4:
                r.pop()
            if len(r) < 3 or abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1]))) < .02:
                continue
            v = [(x, y, height(x, y) + G if z is None else z) for x, y in r]; m = pick((i + .5) * step, (j + .5) * step)
            if len(r) == 4:
                f = [(0, 1, 2, 3)]
            else:
                f = [(a, b, c, -1) for a, b, c in F._tess(r)]
            area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1]))
            if len(r) == 4 and area < 0:
                f = [(3, 2, 1, 0)]
            s.add(m, v, f, off=(0, 0, 0))
    return s.flush(name)


def rounded(pts, r=.6, n=4):
    """The same path with its corners bent."""
    p = [Vector(q) for q in pts]; out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, w = (a - b), (c - b); k = min(r, u.length * .45, w.length * .45); a1, c1 = b + u.normalized() * k, b + w.normalized() * k
        out += [a1.lerp(b, t).lerp(b.lerp(c1, t), t) for t in (i / n for i in range(n + 1))]
    return [tuple(q) for q in out + [p[-1]]]


def pipe(s, pts, r, m="~grey", every=3.0, sides=10, bend=None):
    """A flanged iron main."""
    path = rounded(pts, bend or r * 3); s.tube(m, path, r, sides, caps=True)
    with s.near(90):
        for a, b in zip(pts, pts[1:]):
            a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a) / L; n = max(1, round(L / every))
            for i in range(n + 1):
                t = min(max(i * L / n, r * 3.2), L - r * 3.2)
                if 0 < t < L:
                    c = a + d * t
                    for q in (-.035, .035):
                        s.tube(m, [tuple(c + d * (q - .025)), tuple(c + d * (q + .025))], r * 1.22 + .02, sides, caps=True)


def valve(s, x, y, z, r=.36, m="~red", up=True):
    """A hand wheel on its spindle."""
    s.tube("~steel", [(x, y, z - .7), (x, y, z + .05)], .03, 5); a = [(x + r * math.cos(t), y + r * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 14)[:-1]]
    s.tube(m, a, .028, 5, closed=True)
    for t in (0, 2.1, 4.2):
        s.tube(m, [(x, y, z), (x + r * math.cos(t), y + r * math.sin(t), z)], .02, 4)


def ring(s, m, r, z0, z1, n=48, rows=1, lap=.018, out=True, x=0, y=0):
    """A riveted cylinder: every plate its own face, every second course a lap further out."""
    v, f = [], []
    a = np.arange(n) * 2 * math.pi / n
    for j in range(rows):
        q = r + (lap if j % 2 else 0); za, zb = z0 + (z1 - z0) * j / rows, z0 + (z1 - z0) * (j + 1) / rows; k = len(v)
        v += [(x + q * math.cos(t), y + q * math.sin(t), zz) for zz in (za, zb) for t in a]
        g = [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)]
        f += g if out else [t[::-1] for t in g]
    s.add(m, v, f)


def band(s, m, r, z, h=.09, t=.03, n=48):
    """A strip round a cylinder."""
    a = np.arange(n) * 2 * math.pi / n; p = [(r, z - h / 2), (r + t, z - h / 2), (r + t, z + h / 2), (r, z + h / 2)]
    s.add(m, [(q * math.cos(b), q * math.sin(b), e) for q, e in p for b in a], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)])
