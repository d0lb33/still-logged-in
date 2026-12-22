"""What the three seaside blocks (coastrow, seaview, crescent) share: a curved building line, terraces whose houses all differ,
mews garages, garden walls, boarded windows, parked cars, bulbs, and the counting at the end.

  from _coast_kit import *
  L = Line(fronts("harbour"))           # s metres along the curve, left to right as the street sees it
  with L.at(12.0, back=3): ...          # model with -Y to the street
  terrace(L, 12, [dict(w=7, style="stucco", floors=4, wall="Stucco red"), ...])
  done()                                # small parts step back, materials are pruned, the budget is printed; then finish()"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from city import *  # noqa: E402,F401,F403
import city as CT  # noqa: E402
import facade as F  # noqa: E402
import kit as K  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import random  # noqa: E402
import shops  # noqa: E402
import street as S  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from kit import MATS  # noqa: E402

RED, NAVY, CREAM, GREEN, GREY, TEAL = (0.16, 0.018, 0.014), (0.012, 0.022, 0.06), (0.36, 0.31, 0.21), (0.02, 0.06, 0.04), (0.10, 0.105, 0.11), (0.03, 0.12, 0.12)


def begin(name):
    """block(), with the neighbours' materials moved out of the way: they come in under the very names this block is about to use."""
    b = block(name)
    for m in bpy.data.materials:
        if m.name not in MATS or MATS[m.name].get("theirs"):
            m.name = "Next door " + m.name
    return b


def _tagged(mod, name, label):
    """COSTS=1: remember which call made what, so the budget can be read house by house."""
    fn = getattr(mod, name)

    def run(*a, **k):
        had = {o.name for o in bpy.data.objects}
        out = fn(*a, **k)
        n = _tagged.n = getattr(_tagged, "n", 0) + 1
        for o in bpy.data.objects:
            if o.name not in had and "src" not in o:
                o["src"] = f"{n} {name} " + label(a, k)
        return out
    setattr(mod, name, run)


if os.environ.get("COSTS"):
    for m_, names_ in ((F, ("building", "corner_building", "fire_escape", "balcony", "wall_strip", "gate")), (shops, ("shopfront", "hotel_sign", "roof_sign", "neon_sign", "blade_sign", "box_sign")), (S, ("tree", "hydrant", "bench", "dumpster", "cafe", "sacks", "crates", "cabinet", "utility_pole", "hedge", "shrub", "railing", "bin_cast", "bin_wire", "mailbox", "cables", "stall", "planter"))):
        for n_ in names_:
            _tagged(m_, n_, lambda a, k: " ".join(str(q) for q in a if isinstance(q, (int, float, str)))[:40] + " " + str(k.get("style", k.get("seed", ""))))


class Line:
    """A building line made of several fronts (or points), walked left to right as the street sees it."""
    def __init__(l, src):
        l.p = [Vector(q[:2]) for q in src] if not hasattr(src[0], "a") else [src[0].a.copy()] + [f.b.copy() for f in src]
        l.run = [0.0]
        for a, b in zip(l.p, l.p[1:]):
            l.run.append(l.run[-1] + (b - a).length)
        l.length = l.run[-1]

    def _seg(l, s):
        for i in range(len(l.p) - 1):
            if s <= l.run[i + 1] or i == len(l.p) - 2:
                return i

    def raw(l, s):
        i = l._seg(s)
        return l.p[i] + (l.p[i + 1] - l.p[i]) * ((s - l.run[i]) / (l.run[i + 1] - l.run[i]))

    def dir(l, s, soft=3.0):
        a, b = l.raw(max(0, s - soft)), l.raw(min(l.length, s + soft))
        return (b - a).normalized()

    def yaw(l, s, soft=3.0):
        d = l.dir(s, soft)
        return math.degrees(math.atan2(d.y, d.x))

    def point(l, s, back=0.0, soft=3.0):
        p, d = l.raw(s), l.dir(s, soft)
        return Vector((p.x - d.y * back, p.y + d.x * back))

    def at(l, s, back=0.0, z=G, yaw=0.0, soft=3.0):
        p = l.point(s, back, soft)
        return CT.at(p.x, p.y, z, l.yaw(s, soft) + yaw)

    def eye(l, s, out, z):
        p = l.point(s, -out)
        return (p.x, p.y, z)


def terrace(line, s, specs, back=0.0, d=11.0, ends=(True, True), rear=True):
    """Houses side by side along a Line. Each spec: w, style, floors, seed, lit, ground, roof and any keyword of facade.building. The side
    of a taller house shows above its neighbour. Returns dicts with their own frame: use `with house(h): ...` (x 0..w)."""
    out, cuts = [], [s]
    for q in specs:
        cuts.append(cuts[-1] + q["w"])
    P = [line.point(c, back) for c in cuts]
    N = [line.point(c, back + d) for c in cuts]
    high = [F.GROUND + F.STOREY * (q.get("floors", 4) - 1) + (2.9 if q.get("roof") == "mansard" else 0.3) for q in specs]
    side = lambda v: 0.0 if v is True else None if v in (False, None) else float(v)
    for i, q in enumerate(specs):
        q = dict(q); q.pop("w")
        style, floors, seed, lit = q.pop("style"), q.pop("floors", 4), q.pop("seed", i), q.pop("lit", None)
        q.setdefault("ground", "doors"); q.setdefault("roof", None)
        bays = q.pop("bays", None)
        c = F._Plan(style, floors, seed, lit, q)
        t = F.Soup(f"row{seed}{i}{style}")
        a, b, ia, ib = P[i], P[i + 1], N[i], N[i + 1]
        r = side(ends[1]) if i == len(specs) - 1 else (high[i + 1] if high[i] > high[i + 1] + 0.5 else None)
        l = side(ends[0]) if i == 0 else (high[i - 1] if high[i] > high[i - 1] + 0.5 else None)
        with CT.at(0, 0, G):
            e = F._mass(t, [(tuple(a), tuple(b), None, "main")], [(tuple(b), tuple(ib), "party", r), (tuple(ib), tuple(ia), "rear", side(rear)), (tuple(ia), tuple(a), "party", l)], c, bays=bays)
            for o in t.flush("Facade"):
                o["src"] = f"row {seed} {style} {floors}"
        g = e["sides"][0]
        e.update(x=a.x, y=a.y, yaw=g["yaw"], w=(b - a).length, d=d, windows=g["windows"], style=style)
        out.append(e)
    return out


def house(h, x=0.0, y=0.0, z=0.0, yaw=0.0):
    """The frame of a terrace house: x along its front from the left, -Y to the street, z from its floor."""
    a = math.radians(h["yaw"])
    return CT.at(h["x"] + x * math.cos(a) - y * math.sin(a), h["y"] + x * math.sin(a) + y * math.cos(a), G + z, h["yaw"] + yaw)


def fill(b, frame, kinds):
    """Shops for the bays of a building. b: what facade returned; frame: a function (side) -> context at that side; kinds: one (kind, kwargs) a bay."""
    k = 0
    for e in b["sides"]:
        for x0, x1 in e["bays"]:
            q = kinds[k % len(kinds)]; k += 1
            if q is None:
                continue
            with frame(e):
                with CT.at((x0 + x1) / 2, 0, 0):
                    shops.shopfront(x1 - x0, q[0], **q[1])


def corner(f, s, b_, kinds=()):
    """Shops for a corner building that stands at f.at(s): works out where its sides are in the block."""
    x, y = f.point(s)
    a = math.radians(f.yaw)
    def frame(e):
        return CT.at(x + e["x"] * math.cos(a) - e["y"] * math.sin(a), y + e["x"] * math.sin(a) + e["y"] * math.cos(a), G, f.yaw + e["yaw"])
    if kinds:
        fill(b_, frame, kinds)
    return frame


def boards(windows, seed=0, doors=()):
    """Sheets of ply and old planks screwed over windows (x, z, w, h in the house's frame), the way a council does it: neatly, once."""
    s = F.Soup(f"boards{seed}")
    r = s.rng
    for q in windows:
        x, z, w, h = q["x"], q["z"], q["w"], q["h"]
        if r.random() < 0.62:                                    # one sheet, a hand oversize, hung by eye
            t = math.radians(r.uniform(-0.7, 0.7)); o = 0.07
            p = [(-w / 2 - o, -o), (w / 2 + o, -o), (w / 2 + o, h + o), (-w / 2 - o, h + o)]
            p = [(x + a * math.cos(t) - b * math.sin(t), z + a * math.sin(t) + b * math.cos(t)) for a, b in p]
            s.prism("Old timber", p, -0.055, -0.037)
            with s.near(30):
                for a, b in p:
                    for k in (0.12, 0.5):
                        c = (a + (x - a) * k, b + (z + h / 2 - b) * 0.05)
                        s.box("Zinc", c[0] - 0.012, c[0] + 0.012, -0.060, -0.055, c[1] - 0.012, c[1] + 0.012, "k")
        else:                                                    # planks, with a gap where one has gone
            n = max(4, int(h / 0.24)); gone = r.randrange(1, n + 3)
            for k in range(n):
                if k == gone:
                    continue
                a = z + k * h / n; t = r.uniform(-0.02, 0.02)
                s.prism("Old timber", [(x - w / 2 - 0.12, a - t), (x + w / 2 + 0.10, a + t), (x + w / 2 + 0.10, a + t + h / n - 0.02), (x - w / 2 - 0.12, a - t + h / n - 0.02)], -0.055 - 0.004 * (k % 2), -0.03)
    for x, w, h, z in doors:
        s.box("Zinc", x - w / 2 - 0.04, x + w / 2 + 0.04, -0.035, -0.012, z + 0.02, z + h, "k")
        s.box("Ironwork", x + w * 0.2, x + w * 0.2 + 0.10, -0.055, -0.035, z + 1.1, z + 1.28, "k")
        with s.near(30):
            for k in range(7):
                for q in (-w / 2 + 0.02, w / 2 - 0.02):
                    s.box("Ironwork", x + q - 0.011, x + q + 0.011, -0.041, -0.035, z + 0.1 + k * (h - 0.2) / 6, z + 0.122 + k * (h - 0.2) / 6, "k")
    s.flush("Boards")


def garages(n, seed=0, w=3.1, d=5.6, wall="Brick common", h=2.75, back=True, lamp_=(), open_=(), left=True, right=True):
    """A row of lock-ups: 0..n*w along x, doors to -Y, a parapet over them and a felt roof that falls to the back. Numbers have worn off."""
    s = F.Soup(f"garages{seed}")
    r, W = s.rng, n * w
    top = h + 0.55
    holes = [(i * w + 0.30, (i + 1) * w - 0.30, 0, 2.25, 0) for i in range(n)]
    s.wall(wall, 0, W, 0, top, holes)
    for i, q in enumerate(holes):
        s.reveal(wall, F._outline(*q[:4]), 0, 0.16, bottom=False)
        x, ww = (q[0] + q[1]) / 2, q[1] - q[0]
        s.box("Concrete", q[0] - 0.14, q[1] + 0.14, -0.02, 0.0, 2.25, 2.45, "k")
        if i in open_:                                           # up and over, left up: a dark hole with a shelf in it
            s.box("Paint dark", q[0], q[1], 0.12, 1.6, 2.12, 2.17, "")
            s.box("Brick soot", q[0] - 0.2, q[1] + 0.2, d - 0.35, d - 0.3, 0, 2.6, "klrtb")
            for a, yaw in ((q[0] - 0.02, 90), (q[1] + 0.02, -90)):
                s.quad("Brick soot", *([(a, d - 0.3, 0), (a, 0.16, 0), (a, 0.16, 2.6), (a, d - 0.3, 2.6)] if yaw < 0 else [(a, 0.16, 0), (a, d - 0.3, 0), (a, d - 0.3, 2.6), (a, 0.16, 2.6)])[::-1])
            with s.near(45):
                for z in (0.9, 1.45, 1.95):
                    s.box("Old timber", q[0] + 0.1, q[1] - 0.1, d - 0.75, d - 0.35, z, z + 0.03, "k")
                    for k in range(5):
                        a = r.uniform(q[0] + 0.15, q[1] - 0.45)
                        s.box(r.choice(("Paint colour", "Zinc", "Paint cream", "Old timber")), a, a + r.uniform(0.12, 0.32), d - 0.7, d - 0.42, z + 0.03, z + r.uniform(0.14, 0.38), "kb")
        else:
            F.door(s, x, ww, 2.25, 0, r.choice(("garage", "garage", "roller", "plank")), r.choice(("Paint colour", "Verdigris", "Paint dark", "Paint cream")), "Paint dark", 0.13, 0, False, 0.0)
        with s.near(35):
            s.box("Paint cream", x - 0.09, x + 0.09, -0.032, -0.02, 2.29, 2.41, "k")
            s.box("Paint dark", x - 0.03, x + 0.03, -0.035, -0.032, 2.31, 2.39, "k")
    s.box("Dressed stone", -0.06, W + 0.06, -0.07, 0.24, top, top + 0.09, "")
    s.box(wall, 0, W, 0.18, 0.22, h - 0.1, top, "fbtlr")
    for x, yaw, show in ((W, 90, right), (0, -90, left)):
        if show:
            with s.turn(x, 0 if yaw > 0 else d, 0, yaw):
                s.flat(wall, [(0, 0), (d, 0), (d, h - 0.25 if yaw > 0 else top), (0, top if yaw > 0 else h - 0.25)], 0)
    if back:
        with s.turn(W, d, 0, 180):
            s.box(wall, 0, W, 0, 0.1, 0, h - 0.25, "klrtb")
    s.add("Tar roof", [(0, 0.2, h - 0.02), (W, 0.2, h - 0.02), (W, d + 0.1, h - 0.24), (0, d + 0.1, h - 0.24)], ((0, 1, 2, 3),))
    s.tube("Ironwork", [(0, d + 0.14, h - 0.30), (W, d + 0.14, h - 0.30)], 0.05, 5)
    s.flush("Garages")
    for i in lamp_:
        wall_lamp(i * w, 2.62)


def wall_lamp(x=0.0, z=2.7, y=0.0, cold=True, watts=150):
    """A bulkhead light: a cage over a tube that hums."""
    s = F.Soup(f"lamp{x}")
    s.box("Zinc", x - 0.17, x + 0.17, y - 0.10, y, z, z + 0.14, "k")
    s.flush("Lamp")
    m = glow("Street cold tube", (0.72, 0.90, 1.0), 16, "night") if cold else glow("Shop art warm bulb", (1.0, 0.62, 0.30), 14, "night")
    box(x, y - 0.115, z + 0.02, 0.27, 0.03, 0.09, m, 0, "Lamp tube")
    light("area", (x, y - 0.16, z + 0.02), CT.WHITE if cold else (1.0, 0.62, 0.32), watts, "night", 0.3, (x, y - 1.4, 0), size_y=0.1, name="Yard light")


def to_wall(x, y, yaw, z=3.0, off=1.6):
    """The spot on the wall behind x, y where something facing yaw should be screwed: piers and breasts stand out from a wall further than its plan says."""
    a = math.radians(yaw); f = Vector((math.sin(a), -math.cos(a), 0))
    C.view_layer.update()
    ok, p, *_ = C.scene.ray_cast(C.evaluated_depsgraph_get(), Vector((x, y, z)) + f * off, -f, distance=off + 1.0)
    print("to_wall", ok, (round(p.x, 2), round(p.y, 2)) if ok else None, (x, y), flush=True)
    return (p.x, p.y) if ok else (x, y)


def floor(points, material, lift=0.02, name="Yard floor"):
    """A patch of ground in the block's metres: setts in a lane, grass in a garden."""
    from mathutils.geometry import tessellate_polygon
    p = [(x, y) for x, y in points]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) < 0:
        p = p[::-1]
    t = tessellate_polygon([[Vector((x, y, 0)) for x, y in p]])
    fs = []
    for a, b, c in t:
        k = (p[b][0] - p[a][0]) * (p[c][1] - p[a][1]) - (p[b][1] - p[a][1]) * (p[c][0] - p[a][0])
        fs.append((a, b, c) if k > 0 else (a, c, b))
    m = bpy.data.materials[material] if isinstance(material, str) else material
    return mesh([(x, y, G + lift) for x, y in p], fs, m, name)


def ramp(x, y, yaw, w=4.2):
    """A dropped kerb of steel plate and cement: somebody wanted the car in."""
    with CT.at(x, y, 0.0, yaw):
        s = F.Soup("ramp")
        s.add("Concrete", [(-w / 2, -0.42, 0.012), (w / 2, -0.42, 0.012), (w / 2, 0.02, G + 0.004), (-w / 2, 0.02, G + 0.004), (-w / 2 - 0.3, 0.02, 0.0), (w / 2 + 0.3, 0.02, 0.0)], ((0, 1, 2, 3), (0, 3, 4, -1), (1, 5, 2, -1)))
        s.flush("Ramp")


def car(name, x, y, yaw, paint=None, z=0.0):
    for o in thing(name, x, y, z, yaw, paint):
        o["reach"] = 105.0
    for i in bpy.data.images:                                   # their pictures are named from another folder
        if i.source == "FILE" and i.filepath and not Path(bpy.path.abspath(i.filepath)).exists() and (CT.ROOT / "art" / Path(i.filepath).name).exists():
            i.filepath = str(CT.ROOT / "art" / Path(i.filepath).name)


def bulbs(points, lit=(), r=0.045, reach=None, cap=True):
    """Bare lamps at points, all dead but the numbers in lit. One mesh for the dead, one for the lit."""
    sets = {"Neon dead": [p for i, p in enumerate(points) if i not in lit], "Fair bulb": [p for i, p in enumerate(points) if i in lit]}
    glow("Fair bulb", (1.0, 0.50, 0.16), 26, "night"); shops.M("dead")
    for m, ps in sets.items():
        if not ps:
            continue
        v, f = [], []
        for x, y, z in ps:
            k = len(v)
            v += [(x, y, z + r * 1.15), (x, y, z - r * 1.15)] + [(x + r * math.cos(a), y + r * math.sin(a), z) for a in (0.4, 1.97, 3.54, 5.11)]
            for i in range(4):
                a, b = k + 2 + i, k + 2 + (i + 1) % 4
                f += [(k, a, b), (k + 1, b, a)]
        o = mesh(v, f, bpy.data.materials[m], "Bulbs", smooth=80)
        if reach and m != "Fair bulb":
            o["reach"] = float(reach)


def garden(w, d, door, seed=0, wall="Dressed stone", h=0.72, gate_=True, hedge_=True, bush=True):
    """A front garden: 0..w along the street at y 0, the house at y d. A low wall, a gate, a path to the door, grass, something that has survived."""
    r = random.Random(f"garden{seed}")
    F.wall_strip(w, h, m=wall, cap="Concrete", thick=0.24, gaps=[(door - 0.55, door + 0.55)], piers=2.6, seed=seed)
    if gate_:
        F.gate(0.98, 0.95, x=door, y=0.12, kind="iron", open_={0: 74, 8: 80, 34: 86}[r.choice((0, 8, 34))], posts=False, seed=seed)
    s = F.Soup(f"garden{seed}")
    for a, b in ((0.05, door - 0.62), (door + 0.62, w - 0.05)):
        if b - a > 0.3:
            s.box("Wet grass", a, b, 0.26, d - 0.35, 0, 0.045, "b")
            s.box("Concrete", a, b, 0.25, d - 0.33, 0, 0.03, "tb")
    s.flush("Garden")
    if hedge_:
        a, b = (door + 0.9, w - 0.35) if door < w / 2 else (0.35, door - 0.9)
        if b - a > 0.8:
            S.hedge([(a, 0.62), (b, 0.62)], r.uniform(0.85, 1.25), 0.5)
    if bush:
        with CT.at((w * 0.8 if door < w / 2 else w * 0.2), d - 0.95, 0.03):
            S.shrub(r.uniform(0.7, 1.1), seed)


def iron(points, h=1.05, step=0.135, seed=0, spear=True, reach=50, m="Ironwork", stays=2.4):
    """Railings along points (x, y) in the frame you are in: two flat bars, square spears, a stouter one now and then. The rails and every other
    spear are always drawn."""
    s = F.Soup(f"iron{seed}{len(points)}")
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        l = math.dist((x0, y0), (x1, y1))
        if l < 0.05:
            continue
        with s.turn(x0, y0, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))):
            s.box("Dressed stone", 0, l, -0.09, 0.09, 0, 0.13, "b")
            for z in (0.24, h - 0.10):
                s.box(m, 0, l, -0.016, 0.016, z, z + 0.022, "lr")
            n = max(1, round(l / step)); k = max(1, round(stays / step))
            def bar(i):
                x = l * i / n
                if i % k == 0:
                    s.box(m, x - 0.019, x + 0.019, -0.019, 0.019, 0.1, h + 0.04, "tb"); s.lathe(m, x, 0, [(0.027, h + 0.04), (0.036, h + 0.075), (0.0, h + 0.15)], 4)
                else:
                    s.lathe(m, x, 0, [(0.0105, 0.12), (0.0105, h - 0.01), (0.021, h + 0.02), (0.0, h + 0.11)] if spear else [(0.0105, 0.12), (0.0105, h - 0.09)], 3)
            for i in range(0, n + 1, 2):
                bar(i)
            with s.near(reach):
                for i in range(1, n + 1, 2):
                    bar(i)
    s.flush("Railing")


def number(text, x, z, y=-0.02, h=0.16, style="gilt", board=None):
    """Painted figures by a door. A number on a wall never hurt anybody."""
    b_ = shops.Bag(random.Random(text))
    if board:
        b_.box(x, y + 0.008, z - h * 0.35, h * (0.62 * len(text) + 0.7), 0.012, h * 1.7, board)
    shops.type_(b_, text, style, x, y, z, h)
    with near(40):
        b_.done("Number")


def lane(line, a, b, near_, far, material="Street setts", lift=0.02, step=4.0, tail=(), head=()):
    """A lane that follows a Line at a distance behind it, from s=a to b, between near_ and far metres back. head and tail: more corners at its ends."""
    n = max(2, round(abs(b - a) / step))
    q = [a + (b - a) * i / n for i in range(n + 1)]
    return floor([tuple(line.point(s, near_)) for s in q] + list(tail) + [tuple(line.point(s, far)) for s in q[::-1]] + list(head), material, lift)


# ---------------------------------------------------------------- the end of a block
def _parts(f, n):
    """A label for every vertex: which loose piece it belongs to."""
    lab = np.arange(n)
    while True:
        m = lab[f].min(1)
        new = lab.copy()
        for k in range(f.shape[1]):
            np.minimum.at(new, f[:, k], m)
        new = new[new]
        if (new == lab).all():
            return lab
        lab = new


def slim(reach=95.0, keep=("Rooms",)):
    """Loose pieces too small for the far picture of the block (it leaves out what is under 1.1 by 0.5 m) need not be drawn from the far end of the
    street either: they get a reach. Lamps, windows and things keep theirs."""
    C.view_layer.update()
    n = 0
    done_ = set()
    for o in list(C.scene.objects):
        if o.type != "MESH" or "reach" in o or o.get("ground") or o.name.startswith("Backdrop"):
            continue
        if o.name.startswith("Street"):                          # drains, hydrants, bins: a whole small thing goes at once
            q = sorted(o.dimensions)
            if q[2] < 1.4 or o.name.startswith(("Street drain", "Street grate", "Street plate", "Street cover")):
                o["reach"] = 70.0; n += len(o.data.polygons); continue
        if o.data.users > 1:
            continue
        kinds = {MATS.get(m.name, {}).get("kind") for m in o.data.materials if m}
        if kinds & {"glow", "rooms", "road", "glass"} or any(MATS.get(m.name, {}).get("emit") for m in o.data.materials if m):
            continue
        d = o.data
        t = len(d.polygons)
        if t < 40 or o.modifiers:
            continue
        d.calc_loop_triangles()
        q = np.empty(len(d.loop_triangles) * 3, np.int64); d.loop_triangles.foreach_get("vertices", q); q = q.reshape(-1, 3)
        co = np.empty(len(d.vertices) * 3, np.float64); d.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        # the same point used twice is one point
        _, one = np.unique(np.round(co, 4), axis=0, return_inverse=True)
        lab = _parts(one[q.reshape(-1)].reshape(-1, 3), one.max() + 1)
        L = lab[one.reshape(-1)]
        lo, hi = np.full((one.max() + 1, 3), 1e9), np.full((one.max() + 1, 3), -1e9)
        np.minimum.at(lo, L, co); np.maximum.at(hi, L, co)
        big = np.sort(hi - lo, axis=1)
        small = ~((big[:, 2] > 1.1) & (big[:, 1] > 0.5)) & (big[:, 2] < 3.0)
        first = np.empty(t, np.int64); d.polygons.foreach_get("loop_start", first)
        lv = np.empty(len(d.loops), np.int64); d.loops.foreach_get("vertex_index", lv)
        pick = small[L[lv[first]]]
        if pick.sum() < 12:
            continue
        if pick.all():
            o["reach"] = float(reach); n += t
            continue
        import bmesh
        twin = o.copy(); twin.data = d.copy(); C.scene.collection.objects.link(twin)
        twin["reach"] = float(reach)
        for ob, drop in ((o, pick), (twin, ~pick)):
            bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(drop)], context="FACES")
            bm.to_mesh(ob.data); bm.free()
        n += int(pick.sum())
    print("slim", n, "faces step back", flush=True)


def lose(reach, z, inner=7.0, low=4.4):
    """Take away fine work with this reach or less that sits higher than z: nobody on the pavement ever gets that close to it. On walls that face
    the inside of the lot (more than `inner` metres from any street) the line is `low`."""
    import bmesh
    C.view_layer.update()
    L = np.array(CT.BLOCK["lot"][0]["poly"]); A, B = L, np.roll(L, -1, 0); D = B - A
    n = 0
    for o in list(C.scene.objects):
        if o.type != "MESH" or not 0 < o.get("reach", 0) <= reach or o.data.users > 1 or o.name.startswith(("Backdrop", "Thing", "Fair")):
            continue
        d, k = o.data, len(o.data.polygons)
        if not k:
            continue
        c = np.empty(k * 3); d.polygons.foreach_get("center", c)
        m = np.array(o.matrix_world); c = c.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        t = np.clip(((c[:, None, :2] - A) * D).sum(2) / (D * D).sum(1), 0, 1)
        away = np.linalg.norm(c[:, None, :2] - (A + D * t[..., None]), axis=2).min(1)
        gone = np.flatnonzero(c[:, 2] > np.where(away > inner, low, z))
        n += len(gone)
        if len(gone) == k:
            bpy.data.objects.remove(o)
        elif len(gone):
            bm = bmesh.new(); bm.from_mesh(d); bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in gone], context="FACES")
            bm.to_mesh(d); bm.free()
    print("lose", n, "faces", flush=True)


def swap(names):
    """Use one material where two would look the same: {"Street concrete": "Concrete"}."""
    for a, b in names.items():
        m = bpy.data.materials.get(a)
        if m is None or a not in MATS:
            continue
        if b in F.BOOK:
            F.M(b)
        for d in bpy.data.meshes:
            for i, q in enumerate(d.materials):
                if q == m:
                    d.materials[i] = bpy.data.materials[b]


SAME = {"Street concrete": "Concrete", "Shop steel": "Zinc", "Street steel": "Zinc", "Street timber": "Old timber", "Drain iron": "Ironwork", "Lantern glass": "Window glass", "Street glass": "Window glass", "Shop glass": "Window glass",
        "Shop paint black": "Paint dark", "Shop paint oxblood": "Paint colour", "Shop paint cream": "Paint cream", "Street rubber": "Paint dark", "Street bark dark": "Street bark", "Street setts lit": "Street setts",
        "Brick buff": "Brick common", "Brick soot": "Brick common", "Granite": "Dressed stone", "Street cast": "Ironwork", "Street earth": "Street bark", "Shop timber": "Old timber", "Shop paint navy": "Paint dark",
        "Shop tile": "Paint cream", "Neon blue": "Neon teal", "Neon green": "Neon teal"}


def day():
    """DAY=1: plain light from a sun, to judge the modelling by. Never for a picture anyone else sees."""
    n = C.scene.world.node_tree
    end = next(q for q in n.nodes if q.type == "OUTPUT_WORLD")
    bg = n.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value, bg.inputs[1].default_value = (0.75, 0.85, 1.0, 1), 1.3
    n.links.new(bg.outputs[0], end.inputs[0])
    q = light("sun", (0, 0, 60), (1.0, 0.86, 0.7), 6, "night", size=0.02, name="Sun")
    q.rotation_euler = Vector((-0.45, 0.75, -0.9) if CT.BLOCK["name"] != "crescent" else (-0.75, -0.5, -0.8)).to_track_quat("-Z", "Y").to_euler()


def done(small=95.0, high=None, same=None):
    if os.environ.get("DAY"):
        day()
    for o in C.scene.objects:                                  # a neighbour's floor may come without a UV map, and the kit's finish() stumbles on it
        if o.name.startswith("Backdrop") and o.type == "MESH" and not o.data.uv_layers:
            o.data.uv_layers.new(name="Tile")
    swap({**SAME, **(same or {})})
    slim(small)
    if high:
        lose(30, 3.9)
        lose(75, high)
    used, cars, r = set(), set(), {}
    for o in C.scene.objects:
        if o.name.startswith("Backdrop") or o.type != "MESH":
            continue
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        k = int(o.get("reach", 0)); r[k] = r.get(k, 0) + t
        w = {m.name for m in o.data.materials if m}
        used |= w
        if o.name.startswith("Thing"):
            cars |= w
    if not os.environ.get("AROUND"):
        for k in list(MATS):
            if k not in used:
                MATS.pop(k)
    print("BUDGET", CT.BLOCK["name"], "shell", r.get(0, 0), "all", sum(r.values()), "by reach", dict(sorted(r.items())), "materials", len(used), "of them on vehicles", len(cars), flush=True)
    print("MATERIALS", sorted(used - cars), flush=True)
    by = {}
    for o in C.scene.objects:
        if o.type == "MESH" and not o.name.startswith("Backdrop"):
            q = by.setdefault(" ".join(w for w in o.name.split(".")[0].split()[:2]), [0, 0]); q["reach" in o] += sum(len(p.vertices) - 2 for p in o.data.polygons)
    if os.environ.get("COSTS"):
        src = {}
        for o in C.scene.objects:
            if o.type == "MESH" and not o.name.startswith("Backdrop"):
                q = src.setdefault(o.get("src") or " ".join(w for w in o.name.split(".")[0].split()[:1]), [0, 0]); q["reach" in o] += sum(len(p.vertices) - 2 for p in o.data.polygons)
        for k, v in sorted(src.items(), key=lambda q: -sum(q[1]))[:70]:
            print("COST", k, *v, flush=True)
    print("BY NAME", [(q[0], q[1], q[2]) for q in sorted(((k, *v) for k, v in by.items() if sum(v) > 2500), key=lambda q: -q[1] - q[2])], flush=True)
