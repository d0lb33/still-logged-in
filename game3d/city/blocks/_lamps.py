"""The city's night: what every block does with its light before it is finished, and the lamps and small things that were put in once the whole city could be walked.
  import _lamps; _lamps.night()       just before finish()
Everything here has a reason to shine: the town's glow on low cloud, a lantern on a path, a tin shade over a yard door, a set left on upstairs."""
import math, random, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "blender")]
from city import *  # noqa
import city as CT, facade as F, street as S, shops

WARM, COLD_ = (1.0, 0.62, 0.30), (0.72, 0.88, 1.0)
AIR = dict(town=12.0, sky=6.5, moon=5.0)                             # what the low cloud gives back; a camera set for a lit street sees this much in its shadows
WALL_LAMPS = 3.0                                                    # a tin lamp in a yard, against the street's own 1900 and 11000 watts


def g(x, y, up=0.0):
    return height(x, y) + G + up


def air(town, sky, moon):
    """The light that comes from nowhere in particular."""
    t = C.scene.world.node_tree
    for n in t.nodes:
        if n.type == "BACKGROUND":
            n.inputs[1].default_value *= sky if n.name == "Background" else town
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name.startswith("Moon"):
            o.data.energy *= moon; o.data.angle = max(o.data.angle, math.radians(24))      # behind cloud: no hard shadow on the ground


# ---------------------------------------------------------------- the street's own lamps, as old as they are
def ages(dead=(), tall=2.2, old=2.3):
    """No two lamps in a street are the same age. dead: places of lamps that have gone out."""
    for o in [o for o in bpy.data.objects if o.type == "LIGHT" and o.name.startswith(("Street light", "Lantern"))]:
        x, y, z = o.location; r = random.Random(f"{x:.1f} {y:.1f}"); high = o.name.startswith("Street light")
        if any(math.dist((x, y), q) < 2.6 for q in dead):
            put_out(x, y); bpy.data.objects.remove(o); continue
        k = r.uniform(0.82, 1.22)
        o.data.energy *= k * (tall if high else old)
        a = r.uniform(-1, 1); c = o.data.color                      # an old sodium tube goes pink before it goes; a dirty mantle goes orange
        o.data.color = (c[0], c[1] * (1 + 0.10 * a), c[2] * (1 + 0.28 * a))


def put_out(x, y):
    m = shops.M("dead")
    for o in bpy.data.objects:
        if o.type == "MESH" and math.dist(o.matrix_world.translation[:2], (x, y)) < 2.6 and any(q and q.name in ("Lantern mantle", "Street sodium") for q in o.data.materials):
            o.data = o.data.copy()
            for i, q in enumerate(o.data.materials):
                if q.name in ("Lantern mantle", "Street sodium"): o.data.materials[i] = m
    meta["lamps"][:] = [l for l in meta["lamps"] if math.dist(l["at"][:2], (x, y)) > 2.6]


# ---------------------------------------------------------------- lamps to put up
def lantern(x, y, yaw=0.0, z=None, watts=1.0):
    """One more of the old iron lanterns."""
    z = g(x, y) if z is None else z
    with at(x, y, z, yaw):
        q = S.lamp("old")
    for o in q or (): o["reach"] = 160.0
    light("point", (x, y, z + 3.45), LANTERN, 1900 * watts, "night", 0.06, name="Path lantern"); meta["lamps"].append(dict(at=[x, y, z], yaw=yaw, kind="old"))


def tin(x, y, z, yaw=0.0, watts=260, color=WARM, out=0.45, reach=120, bulb=True):
    """A tin shade on a bent pipe, fixed to a wall that faces yaw (0 looks along -Y)."""
    with at(x, y, z, yaw):
        with near(reach):
            s = F.Soup(f"tin {x:.1f} {y:.1f}")
            s.tube("Ironwork", [(0, 0, 0), (0, -out * 0.5, 0.12), (0, -out, 0.10), (0, -out, 0)], 0.014, 5)
            s.lathe("Verdigris", 0, -out, [(0.17, -0.10), (0.15, -0.06), (0.05, 0), (0.0, 0.03)], 9); s.lathe("Verdigris", 0, -out, [(0.0, -0.02), (0.05, -0.03), (0.165, -0.10)], 9)
            s.flush("Wall lamp")
        lathe([(0, -0.055), (0.030, -0.045), (0.036, -0.015), (0.022, 0.02), (0, 0.03)], glow("Yard bulb", WARM, 26, "night") if bulb else shops.M("dead"), "Bulb", 6, loc=(0, -out, -0.075))
        if watts: light("spot", (0, -out, -0.13), color, watts * WALL_LAMPS, "night", 0.05, aim=(0, -out - 0.3, -3), angle=150, blend=0.9, name="Tin lamp")


def tube_(x, y, z, yaw=0.0, L=1.2, watts=150, lit=True, color=COLD_, reach=120):
    """A cold tube in its tray over a door."""
    with at(x, y, z, yaw):
        with near(reach):
            s = F.Soup(f"tray {x:.1f} {y:.1f}"); s.box("Zinc", -L / 2 - 0.05, L / 2 + 0.05, -0.11, 0, 0.03, 0.09, "k"); s.flush("Tube fitting")
        box(0, -0.075, 0.018, L, 0.034, 0.034, glow("Shop cold tube", (0.80, 0.92, 1.0), 7, "night") if lit else shops.M("dead"), 0.0, name="Tube")
        if lit: light("area", (0, -0.12, 0.0), color, watts * WALL_LAMPS, "night", L, aim=(0, -0.8, -3), size_y=0.06, name="Tube lamp")


def bulkhead(x, y, z, yaw=0.0, watts=60, color=WARM, reach=60):
    """An oval ship's lamp with a cage over the glass."""
    with at(x, y, z, yaw):
        with near(reach):
            s = F.Soup(f"bulkhead {x:.1f} {y:.1f}"); s.box("Ironwork", -0.13, 0.13, -0.05, 0, -0.08, 0.08, "k")
            for q in (-0.045, 0.045): s.tube("Ironwork", [(q, -0.03, -0.085), (q, -0.10, -0.05), (q, -0.10, 0.05), (q, -0.03, 0.085)], 0.005, 3)
            s.flush("Bulkhead")
        box(0, -0.066, 0, 0.19, 0.04, 0.10, glow("Yard bulb", WARM, 26, "night"), 0.012, name="Bulkhead glass")
        light("point", (0, -0.17, -0.02), color, watts * WALL_LAMPS, "night", 0.05, name="Bulkhead")


def brick_light(x, y, z, yaw=0.0, watts=26):
    """A slot of light let into a parapet, that shows people where to put their feet and keeps out of the view."""
    with at(x, y, z, yaw):
        with near(70):
            s = F.Soup(f"slot {x:.1f}"); s.box("Ironwork", -0.15, 0.15, -0.035, 0.02, -0.055, 0.055, "k"); s.box("Ironwork", -0.17, 0.17, -0.09, 0.02, 0.055, 0.07, "k"); s.flush("Slot lamp")
        box(0, -0.037, 0, 0.25, 0.008, 0.07, glow("Slot glass", (1.0, 0.60, 0.28), 6, "night"), 0.0, name="Slot glass")
        light("area", (0, -0.06, 0.02), (1.0, 0.60, 0.28), watts * 1.6, "night", 0.24, aim=(0, -0.9, -0.42), size_y=0.05, name="Slot lamp")


def tall(x, y, to):
    """A steel road light at the kerb of a crossing that had none. to: the place its arm reaches for."""
    yaw = math.degrees(math.atan2(to[0] - x, -(to[1] - y))); z = height(x, y) + G
    with at(x, y, z, yaw): S.lamp("tall")
    CT.lamp_light("tall", x, y, z, yaw); meta["lamps"].append(dict(at=[x, y, z], yaw=yaw, kind="tall"))


WAY = dict(n=(0, 1), s=(0, -1), e=(1, 0), w=(-1, 0))


def wall(x, y, way, z, far=14.0, any_=False):
    """The wall one meets walking from x, y toward way ("n", "e"... or degrees from north, clockwise), z above the ground there. Returns its place and the yaw of what hangs on it."""
    C.view_layer.update()
    d = WAY[way] if way in WAY else (math.sin(math.radians(way)), math.cos(math.radians(way)))
    dg = C.evaluated_depsgraph_get(); h = height(x, y) + G + z; seen = []
    for off in (0, 0.45, -0.45, 0.9, -0.9, 1.4, -1.4, 1.9, -1.9, 2.5, -2.5):   # a lamp is screwed to a wall, not to a pane or a drainpipe
        o = Vector((x - d[1] * off, y + d[0] * off, h)); ok, p, n, _, ob, _ = C.scene.ray_cast(dg, o, Vector((*d, 0)), distance=far)
        if not ok or abs(n.z) > 0.2: continue
        if n.dot(Vector((*d, 0))) > 0: n = -n
        m = ob.data.materials[0].name if ob.type == "MESH" and ob.data.materials else ob.type
        seen.append((off, m))
        if any_ or any(k in m for k in ("Brick", "brick", "tone", "Stucco", "Clapboard", "oncrete", "orrugated", "ranite", "laster", "panel")):
            print("WALL", (x, y, way, z), "at", round((p - o).length, 2), m, "sidestep", off, flush=True)
            return p.x, p.y, p.z, math.degrees(math.atan2(n.x, -n.y))
    print("NO WALL", x, y, way, z, seen, flush=True); return None


def hang(kind, x, y, way, z, watts=None, any_=False, **k):
    q = wall(x, y, way, z, any_=any_)
    if q: kind(*q, **({} if watts is None else dict(watts=watts)), **k)


def doorlight(x, y, way, w=0.95, h=2.05, z=0.0, watts=130, color=(1.0, 0.70, 0.38)):
    """A back door on the latch: a hand's width of kitchen light round its edge, and what falls out over the step."""
    q = wall(x, y, way, z + 1.0)
    if not q: return
    with at(q[0], q[1], q[2] - 1.0, q[3]):
        s = F.Soup(f"latch {x:.0f}"); s.box("Paint dark", -w / 2 - 0.07, w / 2 + 0.07, -0.045, 0, 0, h + 0.07, "bk"); s.flush("Door frame")
        box(0, -0.052, h / 2 + 0.01, w, 0.012, h - 0.02, glow("Slot glass", (1.0, 0.60, 0.28), 6, "night"), 0.0, name="Kitchen light")
        with at(-w / 2, -0.06, 0, -24):
            s = F.Soup(f"leaf {x:.0f}"); s.box("Paint colour", 0, w, -0.045, 0, 0.012, h, ""); s.box("Paint dark", 0.1, w - 0.1, -0.05, -0.045, 0.2, h * 0.45, "k"); s.box("Paint dark", 0.1, w - 0.1, -0.05, -0.045, h * 0.52, h - 0.15, "k"); s.lathe("Shop brass" if "Shop brass" in MATS else "Ironwork", w - 0.09, -0.075, [(0.0, 1.0), (0.028, 1.01), (0.028, 1.05), (0, 1.06)], 7); s.flush("Door leaf")
        light("area", (0.12, -0.42, 1.25), color, watts * WALL_LAMPS, "night", 0.35, aim=(1.0, -2.4, 0), size_y=1.7, name="Kitchen door")


def brazier(x, y, z=None):
    """An oil drum with holes knocked in it and a fire left to die down, crates pulled up to it."""
    z = g(x, y) if z is None else z
    with at(x, y, z, 15):
        s = F.Soup(f"drum {x:.0f}"); s.lathe("Ironwork", 0, 0, [(0.27, 0.10), (0.285, 0.12), (0.285, 0.36), (0.295, 0.38), (0.285, 0.40), (0.285, 0.64), (0.295, 0.66), (0.285, 0.68), (0.285, 0.86), (0.27, 0.86), (0.27, 0.60), (0.0, 0.60)], 14)
        for a in (30, 150, 270):
            c_, s_ = 0.2 * math.cos(math.radians(a)), 0.2 * math.sin(math.radians(a)); s.box("Brick red", c_ - 0.06, c_ + 0.06, s_ - 0.05, s_ + 0.05, 0, 0.12, "b")
        s.flush("Brazier"); hot = glow("Embers", (1.0, 0.17, 0.016), 3.2, "night")
        for i in range(14):
            a, r = i * 2.4, 0.06 * math.sqrt(i); 
            with at(r * math.cos(a), r * math.sin(a), 0.60 + 0.03 * (i % 3), i * 47): box(0, 0, 0.02, 0.09, 0.06, 0.05, hot, 0.0, name="Ember")
        for a in range(8):
            t = math.radians(a * 45 + 11)
            with at(0.287 * math.cos(t), 0.287 * math.sin(t), 0.24 + 0.24 * (a % 2), a * 45 + 11 + 90): box(0, 0, 0, 0.045, 0.006, 0.07, hot, 0.0, name="Hole")
        light("point", (0, 0, 0.98), (1.0, 0.34, 0.08), 5200, "night", 0.16, name="Fire")
        for a, r in ((60, 1.15), (185, 1.25)):
            c_, s_ = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
            with at(c_, s_, 0, a * 1.3): S.crate()


def cats_eyes(road, every=9.0, side=0.0):
    """Glass studs down the middle of an unlit road."""
    q = [Vector(p) for p in PLAN["roads"][road]["line"]]; s = F.Soup("studs"); left, n = 3.0, 0; w = glow("Road stud", (0.80, 0.92, 1.0), 1.6, "night")
    with near(75):
        for a, b in zip(q, q[1:]):
            d = b - a; L = d.length
            if L < 1e-6: continue
            while left < L:
                p = a + d * (left / L); left += every
                yaw = math.degrees(math.atan2(d.y, d.x)); n += 1
                with at(p.x, p.y, height(p.x, p.y) + 0.004, yaw):
                    box(0, 0, 0.004, 0.13, 0.10, 0.008, mat("Drain iron", "rusty_metal_04", 0.8, (0.03, 0.026, 0.023), (0.2, 0.6), metal=0.5, coat=0.4), 0.0, name="Stud"); box(0, 0, 0.012, 0.075, 0.055, 0.010, w, 0.0, name="Stud glass")
            left -= L
    print("studs", n)


# ---------------------------------------------------------------- things people left
def flask(x, y, z, yaw=0.0):
    """A steel flask with its cup beside it, still upright."""
    with at(x, y, z, yaw), near(28):
        lathe([(0, 0), (0.038, 0), (0.040, 0.01), (0.040, 0.20), (0.034, 0.225), (0.030, 0.23), (0.030, 0.265), (0.026, 0.272), (0, 0.272)], shops.M("steel"), "Flask", 14)
        lathe([(0.0405, 0.045), (0.041, 0.05), (0.041, 0.13), (0.0405, 0.135)], shops.M("chip:bottle") if "chip:bottle" in shops.NAMES else shops.M("steel"), "Flask band", 14)
        lathe([(0, 0), (0.026, 0), (0.034, 0.055), (0.032, 0.055), (0.025, 0.006), (0, 0.006)], shops.M("steel"), "Cup", 12, loc=(0.115, 0.03, 0))


def umbrella(x, y, z, yaw=0.0, lean=17):
    """Rolled up, leaning, forgotten."""
    with at(x, y, z, yaw), near(28):
        a = math.radians(lean); P = lambda r: (r * math.sin(a), 0, r * math.cos(a))
        s = F.Soup(f"umbrella {x:.1f}"); s.tube("Ironwork", [P(0), P(0.10)], 0.004, 5); s.tube("Ironwork", [P(0.72), P(0.82)], 0.006, 6)
        for r0, r1, w0, w1 in ((0.10, 0.35, 0.010, 0.030), (0.35, 0.62, 0.030, 0.026), (0.62, 0.73, 0.026, 0.010)):
            for k in range(3):
                b = 2.1 * k; dx, dy = 0.4 * w0 * math.cos(b), 0.4 * w0 * math.sin(b); p, q = P(r0), P(r1); s.tube("Street rubber" if "Street rubber" in bpy.data.materials else "Paint dark", [(p[0] + dx, dy, p[2]), (q[0] + dx, dy, q[2])], w1, 6)
        hook = [P(0.82)] + [(P(0.82)[0] + 0.045 - 0.045 * math.cos(t), 0, P(0.82)[2] + 0.045 * math.sin(t) + 0.02) for t in np.linspace(0, math.pi * 1.05, 8)]
        s.tube("Street timber" if "Street timber" in bpy.data.materials else "Ironwork", hook, 0.009, 6); s.flush("Umbrella")


# ---------------------------------------------------------------- place by place
def hill():
    cats_eyes("hill"); tall(138.44, 241.78, (140, 232)); tall(-110.45, 241.8, (-112, 236))
    for x, y, yaw in ((-114.6, 256.6, 90), (-108.6, 268.4, 120), (-92.0, 290.6, 90), (-34.0, 312.0, 0), (56.0, 318.0, 0)): lantern(x, y, yaw, watts=0.9)
    # the terrace of the lookout: slots in the foot of the parapet, so the city stays the brightest thing
    T = [(-103.4, 369.4), (-104, 365.5), (-101, 361.6), (-95, 359.4), (-86, 358.6), (-77, 359.2), (-70, 361.8), (-66.6, 366.0)]
    for i, (a, b) in enumerate(zip(T, T[1:])):
        x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
        yaw = math.degrees(math.atan2(nx, -ny))
        if i != 2: brick_light(x + nx * 0.27, y + ny * 0.27, g(x, y, 0.40), yaw)
    flask(-88.35, 358.72, g(-88.35, 358.7, 0.755), 30)
    umbrella(-99.0, 365.6, g(-99.0, 365.6), 200)


def beyond():
    light("point", (-109.5, 394.1, g(-109.5, 394.2) + 2.05), (0.80, 0.92, 1.0), 110, "night", 0.08, name="Kiosk")
    a = math.radians(6)                                             # a hooded strip over the board
    with at(-86.6, 395.0, g(-86.6, 395.0), 6):
        s = F.Soup("board lamp"); s.box("Ironwork", -0.62, 0.62, -0.32, -0.22, 2.50, 2.56, "")
        for q in (-0.5, 0.5): s.tube("Ironwork", [(q, 0.0, 2.58), (q, -0.27, 2.56)], 0.012, 5)
        s.flush("Board lamp"); box(0, -0.27, 2.487, 1.05, 0.03, 0.022, glow("Slot glass", (1.0, 0.60, 0.28), 6, "night"), 0.0, name="Strip")
        light("area", (0, -0.28, 2.47), (1.0, 0.66, 0.36), 60, "night", 1.05, aim=(0, 0.0, 1.5), size_y=0.05, name="Board lamp")
    lantern(-60.5, 389.6, 0); lantern(-122.4, 386.2, 90, watts=0.8)


def gasworks():
    lantern(-218.6, 208.8, 180, watts=1.1)                          # between the big holder and the purifiers
    tall(-184.55, 157.7, (-176, 150)); tall(-180.85, 239.53, (-176, 236))
    brazier(-229.0, 257.2)                                          # in the corner of what was a store, out of the wind
    lantern(-197.6, 243.2, 180); lantern(-213.0, 231.4, 180, watts=0.8)
    for y in (212.0, 228.0): hang(tin, -190.0, y, "e", 2.9, 420)
    lantern(-206.0, 206.0, 90, watts=0.9); hang(bulkhead, -215.0, 205.0, 250, 2.6, 150, any_=True); hang(bulkhead, -215.0, 205.0, 160, 2.0, 120, any_=True)


def marlow():
    tall(-8.65, 54.69, (-11.9, 62.0))
    hang(bulkhead, -11.2, 1.7, "w", 2.5, 70); hang(tin, -11.2, 5.2, "w", 3.3, 420); hang(bulkhead, -11.2, 9.4, "e", 2.6, 60); hang(tin, -11.2, 17.0, "w", 3.0, 420); hang(tin, -11.6, 31.5, "e", 3.1, 300)
    with at(0.4, 40.0, G + 17.5, 180):                              # the old name on the stage house, for the people on the hill
        shops.roof_sign("MARLOW", h=2.9, color="red", legs=1.5)
        with shops.bags("Hill sign", fine=90) as (bag, fine_):
            h = 2.9; pen = -(sum(shops.STROKES[c][0] for c in "MARLOW") * h + 0.24 * h * 5) / 2
            for c in "MARLOW":
                q = shops.STROKES[c][0]; shops.channel(bag, c, pen + q * h / 2, -0.02, 1.5 + 0.10, h - 0.20, "glow:white", "steel", 0.02, fit=q * h * 0.94); pen += (q + 0.24) * h


def bellrow():
    tall(132.65, -2.28, (140, -13.6))
    hang(tin, 88.0, 33.0, "w", 3.1, 520); hang(tin, 96.0, 15.5, "s", 3.1, 420); doorlight(92.0, 36.0, "n"); hang(tube_, 100.5, 34.0, "e", 3.0, 170)
    for y in (12.0, 30.0): hang(tin, 137.5, y, "w", 3.3, 380)


def terrace():
    hang(bulkhead, 14.0 - 2.4, 20.0, "e", 2.7, 70)


def tv():
    tall(-16.78, 68.02, (-11.9, 62.0)); tv_wash()


def station():
    for x, on in ((-99.0, 1), (-90.5, 0), (-83.0, 1), (-73.0, 1)): hang(tin, x, 143.0, "s", 3.7, 520 if on else 0, bulb=bool(on))


def hospital():
    with at(-144.65, 160.1, G, 0):                                  # the name by the gates, under a strip in a hood
        s = F.Soup("name lamp"); s.box("Ironwork", -3.3, 3.3, -0.40, -0.31, 1.70, 1.77, "")
        for q in (-3.0, -1.0, 1.0, 3.0): s.tube("Ironwork", [(q, 0.0, 1.62), (q, -0.05, 1.74), (q, -0.34, 1.745)], 0.012, 5)
        s.flush("Name lamp"); box(0, -0.355, 1.683, 6.4, 0.03, 0.022, glow("Slot glass", (1.0, 0.60, 0.28), 6, "night"), 0.0, name="Strip")
        light("area", (0, -0.36, 1.67), (1.0, 0.78, 0.52), 300, "night", 6.3, aim=(0, 0.0, 1.10), size_y=0.05, name="Name lamp")
    tall(-168.76, 158.94, (-176, 150))
    lantern(-145.0, 167.4, 90); lantern(-145.0, 177.4, 90)
    for y in (172.0, 190.0): hang(tin, -154.0, y, "w", 3.0, 300)
    for y in (172.0, 187.0, 205.0): hang(tin, -173.0, y, "e", 3.2, 420)


def print_():
    hang(tin, -148.0, 119.0, "e", 5.2, 1100); hang(bulkhead, -150.0, 114.0, "s", 3.5, 260); hang(tin, -148.0, 117.5, "w", 4.6, 900)      # the yard between the works and the store
    for y in (84.0, 100.0, 116.0): hang(tin, -173.0, y, "e", 3.4, 420)
    hang(tin, -148.0, 112.0, "e", 3.4, 420); hang(tin, -148.0, 97.0, "w", 3.2, 380); hang(tin, -134.0, 128.0, "s", 3.4, 420)


def millrow():
    tall(-168.65, -2.88, (-176, -14.2))
    for y in (14.0, 30.0, 45.0): hang(tin, -173.0, y, "e", 3.2, 380)
    hang(tin, -146.0, 30.0, "e", 3.0, 320)


def westbank():
    for y in (10.0, 24.0, 98.0, 111.0, 126.0): hang(tin, -179.0, y, "w", 3.0, 420)
    for i, x in enumerate((-219.0, -212.0, -205.0)):                # lamps let into the girders of the bridge, at the height of a hand
        hang(bulkhead, x, -25.3, "n", 0.78, 150, any_=True)
        if i != 1: hang(bulkhead, x, -3.0, "s", 0.78, 150, any_=True)
    nav(-217.5, -26.2, 0.0, 0, True); nav(-206.5, -26.2, 0.0, 0, False)


def gusset():
    hang(tin, -78.0, 36.0, 225, 3.6, 900); hang(tube_, -90.5, 30.0, 135, 3.1, 330); hang(bulkhead, -90.0, 36.0, "w", 2.6, 200)      # the court: a lamp on each side of it
    for x, y in ((-33.0, 38.0), (-40.0, 30.5), (-56.0, 12.5)): hang(bulkhead, x, y, 312, 3.0, 230)
    hang(tin, -76.0, 34.0, 48, 3.0, 420); hang(bulkhead, -74.0, 33.0, "s", 2.6, 70)


def seaview():
    lantern(221.0, 117.0, 0); lantern(203.6, 109.0, 90); lantern(242.0, 95.0, 0); lantern(228.0, 128.5, 0, watts=0.8)
    tall(147.03, 69.8, (140, 62))


def crescent():
    tall(147.24, 158.94, (140, 150)); tall(148.65, 221.21, (140, 232))


def hotel():
    tall(133.24, 159.3, (140, 150))


def depot():
    tall(-296.13, 144.48, (-290, 150))


def nav(x, y, z, yaw, red):
    """A lamp for boats: a can with a coloured glass, on a bracket."""
    c = (1.0, 0.05, 0.02) if red else (0.04, 1.0, 0.40)
    with at(x, y, z, yaw):
        s = F.Soup(f"nav {x:.0f}"); s.box("Ironwork", -0.02, 0.02, -0.30, 0, 0.0, 0.03, "b"); s.lathe("Ironwork", 0, -0.26, [(0.0, -0.13), (0.10, -0.13), (0.10, -0.10), (0.0, -0.10)], 8); s.lathe("Ironwork", 0, -0.26, [(0.11, 0.10), (0.05, 0.16), (0, 0.17)], 8); s.flush("Boat lamp")
        lathe([(0, -0.10), (0.085, -0.10), (0.085, 0.10), (0, 0.10)], glow("Boat red" if red else "Boat green", c, 7, "night"), "Boat glass", 8, loc=(0, -0.26, 0))
        light("point", (0, -0.62, 0), c, 260, "night", 0.1, name="Boat lamp")


def angler(x, y, z, yaw=0.0):
    """Somebody fishes here most nights: a folding stool, a tin with the lid off, a rod against the rail and a small lamp still burning."""
    with at(x, y, z, yaw):
        s = F.Soup("angler")
        for q in (-0.17, 0.17):
            s.tube("Ironwork", [(q, -0.16, 0.0), (q, 0.16, 0.42)], 0.010, 6); s.tube("Ironwork", [(q, 0.16, 0.0), (q, -0.16, 0.42)], 0.010, 6)
        s.tube("Ironwork", [(-0.17, -0.16, 0.42), (0.17, -0.16, 0.42)], 0.010, 6); s.tube("Ironwork", [(-0.17, 0.16, 0.42), (0.17, 0.16, 0.42)], 0.010, 6)
        n = 7                                                        # the canvas has taken the shape of him
        for k in range(n):
            t0, t1 = -0.17 + 0.34 * k / n, -0.17 + 0.34 * (k + 1) / n; d = lambda t: 0.425 - 0.055 * (1 - (t / 0.17) ** 2)
            s.quad("Paint dark", (-0.16, t0, d(t0)), (0.16, t0, d(t0)), (0.16, t1, d(t1)), (-0.16, t1, d(t1))); s.quad("Paint dark", (0.16, t0, d(t0) - 0.004), (-0.16, t0, d(t0) - 0.004), (-0.16, t1, d(t1) - 0.004), (0.16, t1, d(t1) - 0.004))
        s.flush("Stool")
        with near(28):
            s = F.Soup("bait"); s.lathe("Ironwork", 0.36, 0.10, [(0.0, 0.004), (0.050, 0.004), (0.053, 0.075), (0.050, 0.075), (0.047, 0.012), (0.0, 0.012)], 14); s.lathe("Ironwork", 0.47, 0.02, [(0.055, 0.0), (0.055, 0.008), (0.0, 0.009)], 14); s.flush("Bait tin")
            s = F.Soup("rod"); s.tube("Ironwork", [(-0.42, 0.30, 0.0), (-0.40, 0.02, 0.62), (-0.36, -0.40, 1.75)], 0.009, 5); s.tube("Ironwork", [(-0.36, -0.40, 1.75), (-0.32, -0.86, 2.70)], 0.004, 4); s.lathe("Ironwork", -0.45, 0.12, [(0, 0.40), (0.035, 0.40), (0.035, 0.44), (0, 0.44)], 10); s.flush("Rod")
        with at(0.34, -0.22, 0, 20):                                 # a storm lantern
            s = F.Soup("storm lamp"); s.lathe("Verdigris", 0, 0, [(0.0, 0.0), (0.075, 0.0), (0.080, 0.02), (0.078, 0.055), (0.035, 0.075), (0.0, 0.075)], 14); s.lathe("Verdigris", 0, 0, [(0.050, 0.205), (0.052, 0.215), (0.034, 0.255), (0.0, 0.262)], 12)
            for q in (-1, 1): s.tube("Ironwork", [(q * 0.066, 0, 0.05), (q * 0.080, 0, 0.12), (q * 0.062, 0, 0.225)], 0.005, 5)
            s.tube("Ironwork", [(0.066 * math.cos(t), 0, 0.20 + 0.13 * math.sin(t)) for t in np.linspace(0, math.pi, 9)], 0.003, 4); s.flush("Storm lamp")
            lathe([(0.0, 0.08), (0.030, 0.082), (0.046, 0.13), (0.030, 0.195), (0.0, 0.20)], glow("Slot glass", (1.0, 0.60, 0.28), 6, "night"), "Storm glass", 10)
        light("point", (0.34, -0.22, 0.36), (1.0, 0.56, 0.22), 170, "night", 0.05, name="Storm lamp")


def upwash(x, y, z, yaw, aim, watts=900, color=(1.0, 0.72, 0.42)):
    """A flood in a tin box at the foot of a wall, washing it upward."""
    with at(x, y, z, yaw), near(120):
        s = F.Soup(f"wash {x:.0f}"); s.box("Ironwork", -0.19, 0.19, -0.11, 0.11, 0.05, 0.22, "b"); s.box("Ironwork", -0.03, 0.03, -0.03, 0.03, 0, 0.06, "bt"); s.flush("Wash light"); box(0, 0, 0.228, 0.32, 0.17, 0.01, glow("Slot glass", (1.0, 0.60, 0.28), 6, "night"), 0.0, name="Wash glass")
    light("spot", (x, y, z + 0.32), color, watts, "night", 0.08, aim=aim, angle=78, blend=0.95, name="Wash light")


def quay():
    angler(-1.72, -26.5, G, 8)


def tv_wash():
    from importlib import import_module
    W = sys.modules["__main__"].W; yaw = sys.modules["__main__"].YAW
    for k, s_ in enumerate((31.0, 39.0, 47.0, 55.0, 63.0)):          # one of the five has gone
        x, y = W(s_, -0.55); tx, ty = W(s_, 0.25)
        if k != 3: upwash(x, y, G + 4.62, yaw, (tx, ty, G + 17.0), 1500, (1.0, 0.80, 0.56) if k != 1 else (0.80, 0.92, 1.0))


def mole():
    """Somebody waited in the shelter for a long time, and went without the umbrella."""
    m = sys.modules["__main__"]; x, y, yaw = m.SHORE.at(m.SHELTERS[0], -3.15)
    with at(x, y, G, yaw): umbrella(2.66, 0.0, 0.03, 180); flask(-0.55, 0.30, 0.448, 20)


def park():
    for o in bpy.data.objects:                                      # the gardens' own lanterns, against the sky they stand under
        if o.type == "LIGHT" and o.name.startswith("Old lamp"): o.data.energy *= 1.9


def cannery():
    for y in (20.0, 60.0, 100.0): hang(tin, -234.0, y, "w", 3.2, 380)


def ferry():
    tall(-174.44, -24.08, (-176, -14.2))


def cannery_quay():
    pass


def cliffs():
    cats_eyes("cliff") if "cliff" in PLAN["roads"] else None


WILD = dict(town=7.5, sky=4.2, moon=4.4)                           # grass and gorse drink light: the hill, the waste ground, the cliffs
OPEN = dict(town=8.5, sky=4.6, moon=4.0)                           # squares and quays see the whole sky
FRONT = dict(town=5.0, sky=2.6, moon=2.2)                           # the marquee owns this street: nothing may cool it
PLACE = dict({"marlow": FRONT}, **{n: WILD for n in ("hill", "beyond", "cliffs", "gasworks")}, **{n: OPEN for n in ("quay", "ferry", "mole", "seaview", "cannery_quay", "park", "market", "depot")})
DEAD = dict()                                                       # lamps that have gone out, by block


def thin():
    """What is too small to see from far away is not drawn from far away."""
    C.view_layer.update(); L = [l["at"][:2] for l in meta["lamps"]]; a = b = 0
    for o in bpy.data.objects:
        if o.type != "MESH" or o.get("reach") or not len(o.data.polygons): continue
        q = [o.matrix_world @ Vector(c) for c in o.bound_box]; d = [max(p[i] for p in q) - min(p[i] for p in q) for i in range(3)]
        shines = any(m and m.name in bpy.data.materials and "Far" in m.name for m in o.data.materials)
        if shines: continue
        if o.name.startswith("Lamp") and max(d) > 3: o["reach"] = 170.0; a += len(o.data.polygons)
        elif max(d) < 0.35: o["reach"] = 90.0; b += len(o.data.polygons)
        elif max(d) < 0.8: o["reach"] = 130.0; b += len(o.data.polygons)
    print("THIN lamps", a, "small", b, flush=True)


def night(**more):
    n = BLOCK["name"]
    f = globals().get(dict(print="print_").get(n, n))
    if f: f()
    thin(); ages(DEAD.get(n, ()))
    k = {**AIR, **PLACE.get(n, {}), **more}; air(k["town"], k["sky"], k["moon"])
    print("NIGHT", n, k, flush=True)
