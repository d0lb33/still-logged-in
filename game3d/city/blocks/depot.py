"""The freight depot at the end of Harbour Street: an all-night gas station on the corner, a wet yard, a loading dock, and the raised goods line that shuts the city off from the west.

Metres: the viaduct's face stands at x -343.5 from y 0 to 153, its bridge crosses the whole of Harbour Street at x -352..-343.5 with the dock gates shut beneath it.
Gas station x -325..-299, y 0..28. Tire shop x -341.5..-328.5. Yard x -338..-301, y 30..76, open and empty: gate on Cannery Road y 52..62. Shed x -343..-322, y 79..149, dock to x -318.5, second gate y 118..128."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender")); sys.path.insert(0, str(Path(__file__).resolve().parent))
from _west_kit import *  # noqa: E402,F401,F403
import _west_kit as W  # noqa: E402
import facade as F  # noqa: E402
import street as S  # noqa: E402

b = block("depot")
west_mats()
mat("Yard concrete", "concrete_floor_worn_001", 2.6, (0.07, 0.066, 0.06), (0.15, 0.7), coat=0.3, stain=0.5, stain_scale=0.3)
MATS["Yard concrete"].update(kind="road", style="tar")          # so the game keeps it wet like the street
rng = random.Random(20817)
VX = -343.5                                                    # face of the viaduct


def edge(y):                                                   # the lot's side along Cannery Road
    return -298.7 - 0.3 * min(y, 150) / 150 if y <= 150 else -299.0 + 0.53 * (y - 150) / 3.01


floor([("Yard concrete", -352, VX, 0, 153.01), ("Wet tar", VX, -325, 0, 28), ("Yard concrete", -325, -298.7, 0, 28), ("Wet tar", VX, -298.7, 28, 76),
       ("Yard concrete", VX, -318.5, 76, 153.01), ("Wet tar", -318.5, -298.7, 76, 153.01)], edge)

# ---------------------------------------------------------------- the goods line
with at(VX, 3.0, G, 90):
    viaduct(15, fills=["roller", "lit", "brick", "vault", "doors", "sheet", "lit", "blind", "blind", "blind", "blind", "blind", "blind", "blind", "brick"], seed=5, lamps=(1, 3, 6))
    for k, x, c, w in (("caboose", -9.5, "burgundy", None), ("box", 3.0, "brown", "road1"), ("box", 16.6, "burgundy", "road1"), ("tank", 29.4, "black", "road1"), ("tank", 41.4, "grey", "road1"), ("open", 53.8, "olive", "road1"), ("open", 66.4, "olive", "road1"),
                       ("box", 79.6, "brown", "road1"), ("flat", 93.4, "brown", None), ("box", 107.2, "teal", "road1"), ("open", 120.2, "brown", "road1"), ("tank", 132.6, "black", "road1")):
        wagon(k, x, 2.3, c, w or "road1")
    container(93.4, 2.3, RAIL + 1.2, 0, 12.19, "blue", "orla", "code2")


def bridge():
    """Plate girders over the street, a brick abutment each side, and the way to the staithe."""
    s = West("bridge"); r = s.rng
    m, t = "Brick soot", "Dressed stone"
    for y0, y1 in ((0.0, 3.0), (-27.72, -24.4)):                # abutments, right across under the line
        s.box(m, -352, VX, y0, y1, 0, 5.05, "b", off=(0, 0, 0)); s.box(m, -352, VX, y0 if y0 < 0 else .9, y1 if y0 >= 0 else y1 - .9, 5.05, W.DECK + .95, "b", off=(0, 0, 0))
        s.box(t, -352.05, VX + .12, y0 - .06, y1 + .06, 4.80, 5.10, "")
        s.box(t, -352.05, VX + .12, y0 - .06, y1 + .06, 0, .5, "b")
        a, e = (y0 if y0 < 0 else .9), (y1 if y0 >= 0 else y1 - .9)
        s.box(t, -352.05, VX + .1, a - .06, e + .06, W.DECK + .95, W.DECK + 1.10, "b")
    with s.turn(0, 0, 0, 90):                                   # along the bridge: x is the city's y, y is -(the city's x)
        a, e = -24.9, .95
        for q, side in ((-VX - .05, -1), (351.75, 1)):
            z0, z1 = 5.12, 7.62
            s.grid("~olive", (a, q, z0), (e, q, z0), (e, q, z1), (a, q, z1)) if side < 0 else s.grid("~olive", (e, q, z0), (a, q, z0), (a, q, z1), (e, q, z1))
            s.grid("~olive", (e, q + .04, z0), (a, q + .04, z0), (a, q + .04, z1), (e, q + .04, z1)) if side < 0 else s.grid("~olive", (a, q - .04, z0), (e, q - .04, z0), (e, q - .04, z1), (a, q - .04, z1))
            for z in (z0, z1 - .05):
                s.box("~olive", a, e, q - .24, q + .24, z, z + .05, "")
            n = 14
            for i in range(n + 1):
                x = a + (e - a) * i / n
                s.box("~olive", x - .05, x + .05, q - .20, q + .20, z0 + .05, z1 - .05, "tb")
                if side < 0:
                    with s.near(45):
                        for u in (-.09, .09):
                            s.rivets("~olive", (x + u, q - .003, z0 + .12), (x + u, q - .003, z1 - .12), 16, .022)
            if side < 0:
                with s.near(45):
                    for z in (z0 + .15, z1 - .15):
                        s.rivets("~olive", (a, q - .003, z), (e, q - .003, z), 150, .02)
        for i in range(13):                                     # cross girders, troughing between them
            x = a + .6 + i * (e - a - 1.2) / 12; s.box("~black", x - .12, x + .12, -VX, 351.7, 5.22, 5.62, "lr")
        s.grid("~black", (a, 351.7, 5.62), (e, 351.7, 5.62), (e, -VX, 5.62), (a, -VX, 5.62), 2.2)
        s.quad("Ballast", (a, -VX, W.DECK + .02), (e, -VX, W.DECK + .02), (e, 351.7, W.DECK + .02), (a, 351.7, W.DECK + .02))
        for c in (-VX + 2.3, -VX + 6.4):
            for g in (-.7175, .7175):
                s.box("Ironwork", a - 3, e + 2.2, c + g - .035, c + g + .035, W.DECK + .17, W.DECK + .31, "b")
            s.box("Old timber", a, e, c - 1.2, c + 1.2, W.DECK + .02, W.DECK + .18, "b")
        s.pic("headroom", -14.2, -VX - .30, 5.55, 9.0, 1.0); s.box("~steel", -18.75, -9.65, -VX - .295, -VX - .06, 5.5, 6.6, "f")
        for q in (-9.0, -19.4):
            s.box("~black", q - .16, q + .16, -VX - .42, -VX - .28, 5.65, 6.05, ""); s.lathe("*red", q, -VX - .43, [(.0, 5.70), (.11, 5.75), (.11, 5.95), (0, 6.0)], 8)
    # what drips off it
    s.flush("Bridge")


bridge()
light("point", (-342.9, -9.0, 5.6), (1.0, .05, .02), 160, "night", .1, name="Bridge lamp"); light("point", (-342.9, -19.4, 5.6), (1.0, .05, .02), 160, "night", .1, name="Bridge lamp")


with at(VX, 0, G, 90):
    s = West("abutlamps")
    for x in (.55, -25.6):
        with s.turn(x, 0, 0):
            bulkhead(s, 0, 0, 3.9, "sodium", .34, .18)
        light("point", (x, -.5, 3.95), SODIUM_, 700, "night", .1, name="Bridge lamp")
    s.flush("Abutment lamps")


def dock_gates():
    """Harbour Street stops here: brick piers, two pairs of iron gates that have not opened tonight, and a hut nobody is in."""
    s = West("gates"); r = s.rng
    x = -346.6
    with s.turn(x, 0, 0, 90):                                   # x is the city's y again; seen from -Y (the east)
        for q, w in ((-.35, .7), (-5.3, .8), (-14.2, .9), (-23.1, .8), (-24.2, .5)):
            z = .16 if q > -4.9 or q < -23.5 else 0
            s.box("Brick soot", q - w / 2, q + w / 2, -.35, .45, z, 4.2, "b"); s.box("Dressed stone", q - w / 2 - .08, q + w / 2 + .08, -.43, .53, 4.2, 4.36, ""); s.prism("Dressed stone", [(q - w / 2, 4.36), (q + w / 2, 4.36), (q, 4.62)], -.3, .4, "y", ends=2)
        for a, e in ((-4.9, -.7), (-23.95, -23.5)):            # over the pavements: wall
            s.box("Brick soot", a, e, -.1, .2, 0, 3.6, "b"); s.sweep("Dressed stone", [(a, -.1), (e, -.1)], [(-.35, 3.6), (.06, 3.6), (.06, 3.68), (-.15, 3.76), (-.35, 3.68)], caps=False)
        for a, e in ((-13.75, -5.7), (-22.7, -14.65)):
            mid = (a + e) / 2
            for q0, q1 in ((a, mid - .03), (mid + .03, e)):
                tilt = r.uniform(-.02, .02)
                for z0, z1 in ((.12, .24), (2.05, 2.17), (3.55, 3.67)):
                    s.box("~green", q0, q1, -.05, .05, z0, z1 , "")
                for q in (q0, q1 - .12):
                    s.box("~green", q, q + .12, -.05, .05, .12, 3.67, "")
                s.grid("~green", (q0 + .1, -.01 + tilt, .22), (q1 - .1, -.01 + tilt, .22), (q1 - .1, -.01, 2.08), (q0 + .1, -.01, 2.08)); s.grid("~green", (q1 - .1, .012, .22), (q0 + .1, .012, .22), (q0 + .1, .012, 2.08), (q1 - .1, .012, 2.08), 2.4)
                n = int((q1 - q0) / .16)
                for i in range(1, n):
                    c = q0 + (q1 - q0) * i / n; s.box("~green", c - .014, c + .014, -.014, .014, 2.17, 3.92 if i % 2 else 3.8, "b")
                with s.near(50):
                    for i in range(1, 8):
                        c = q0 + (q1 - q0) * i / 8; s.box("~green", c - .02, c + .02, -.03, -.01, .24, 2.05, "k")
                    s.tube("~green", [(q0 + .1, -.03, .3), (q1 - .1, -.03, 2.0)], .025, 4)
            with s.near(40):
                s.tube("~steel", [(mid - .2, -.08, 1.25), (mid - .05, -.13, 1.05), (mid + .06, -.12, 1.08), (mid + .2, -.08, 1.28)], .016, 5); s.box("~yellow", mid - .04, mid + .04, -.16, -.10, .93, 1.05, "")
        s.pic("dockest", -9.7, -.075, 2.25, 3.0); s.box("~steel", -11.2, -8.2, -.07, -.05, 2.25, 3.32, "f")
        s.pic("dockest", -18.7, -.075, 2.25, 3.0); s.box("~steel", -20.2, -17.2, -.07, -.05, 2.25, 3.32, "f")
        for q in (-5.3, -14.2, -23.1):
            s.lathe("~black", q, 0.05, [(.14, 4.62), (.16, 4.66), (.05, 4.7), (.05, 4.78)], 8); s.lathe("*sodium" if q == -14.2 else "*dim", q, .05, [(.05, 4.76), (.13, 4.82), (.13, 5.0), (0, 5.04)], 8)
        for i in range(6):                                      # concrete blocks along the foot
            c = -21.6 + i * 3.0 + r.uniform(-.2, .2); t = r.uniform(-3, 3)
            with s.turn(c, -1.6 + r.uniform(-.15, .15), 0, t):
                s.prism("Concrete", [(-.30, 0), (.30, 0), (.30, .12), (.14, .45), (.11, .82), (-.11, .82), (-.14, .45), (-.30, .12)], -1.0, 1.0, "x", ends=2)
                s.pic("hz", 0, -.318, .0, 1.7, .118, "#")
    s.flush("Dock gates")


dock_gates()
light("point", (-345.7, -14.2, 4.9), SODIUM_, 1900, "night", .12, name="Gate lamp")


def staithe():
    """The coal pier the line runs out on: timber trestles in the sea. Nothing has been tipped from it for years."""
    s = West("staithe"); r = s.rng
    a, e = -27.7, -66.0; xs = (-351.4, -347.7, -344.1)
    n = 8
    for i in range(n + 1):
        y = a + .2 + (e - a) * i / n
        if i:
            for k, x in enumerate(xs):
                s.tube("Old timber", [(x + (k - 1) * .75, y, -4.5), (x, y, 5.9)], .20, 6, off=None)
            s.tube("Old timber", [(xs[0] - .6, y - .22, -1.2), (xs[2], y - .22, 5.4)], .12, 4); s.tube("Old timber", [(xs[2] + .6, y - .22, -1.2), (xs[0], y - .22, 5.4)], .12, 4)
            for z in (-.9, 2.6):
                s.box("Old timber", xs[0] - .7, xs[2] + .7, y - .16, y + .16, z, z + .28, "")
        s.box("Old timber", xs[0] - .5, xs[2] + .7, y - .2, y + .2, 5.8, 6.15, "")
        if i < n and i % 2 == 0:
            for x in (xs[0], xs[2]):
                s.tube("Old timber", [(x + .1, y, .2), (x + .1, y + (e - a) / n, 5.6)], .10, 4)
    for x in np.linspace(xs[0], xs[2], 5):
        s.box("Old timber", x - .14, x + .14, e - .4, a, 6.15, 6.5, "tk")
    s.quad("Old timber", (xs[2] + .5, e - .5, 6.56), (xs[2] + .5, a, 6.56), (xs[0] - .5, a, 6.56), (xs[0] - .5, e - .5, 6.56)); s.box("Old timber", xs[0] - .5, xs[2] + .5, e - .5, a, 6.48, 6.55, "t")
    with s.turn(0, 0, 0, 90):
        for c in (-VX + 2.3, -VX + 6.4):
            for g in (-.7175, .7175):
                s.box("Ironwork", e, a + 1, c + g - .035, c + g + .035, 6.6, 6.86, "b")
        for x in np.arange(e, a, 2.4):
            s.tube("Old timber", [(x, -VX + .1, 6.5), (x + r.uniform(-.05, .05), -VX + .08, 7.6)], .05, 4)
        s.tube("Old timber", [(e, -VX + .09, 7.55), (a, -VX + .09, 7.55)], .045, 4); s.tube("Old timber", [(e, -VX + .09, 7.1), (a, -VX + .09, 7.1)], .035, 4)
    for y in (-38, -50, -61):                                   # tipping chutes hang over the water
        s.prism("~black", [(VX + .3, 6.4), (VX + .3, 6.7), (VX + 3.0, 4.2), (VX + 3.0, 3.8)], y - .9, y + .9, "y", ends=2); s.tube("~steel", [(VX + 2.9, y, 4.1), (VX - .2, y, 8.8)], .03, 4); s.box("Old timber", VX - .5, VX - .1, y - 1.1, y + 1.1, 6.5, 8.9, "b")
    s.lathe("~black", xs[2] + .3, e - .2, [(.05, 6.5), (.05, 8.2), (.12, 8.25), (.12, 8.3)], 6); s.lathe("*red", xs[2] + .3, e - .2, [(.0, 8.3), (.10, 8.32), (.10, 8.55), (0, 8.6)], 8)
    s.flush("Staithe")


staithe()


def quay_end():
    """The last of the quay, where the canal builder's stops: its wall, its edge, a rail up to the abutment."""
    s = West("quayend")
    with s.turn(-352, -27.75, 0, 0):
        s.wall("Dressed stone", 0, 14.0, -3.0, G - .28, [], 0, off=(0, 0, 0)); s.box("Granite kerb", 0, 14.0, -.10, .02, G - .28, G + .015, "b", off=(0, 0, 0)); s.box("Granite kerb", 8.6, 14.0, .02, .5, G - .1, G + .015, "bf", off=(0, 0, 0))
        for x in (9.6, 12.8):
            s.box("Old timber", x - .15, x + .15, -.34, -.10, -2.8, G - .1, "k"); s.box("Ironwork", x - .17, x + .17, -.36, -.10, -.3, -.2, "k")
    s.flush("Quay end")
    S.railing([(-343.3, -27.45, G), (-338.0, -27.45, G)], "quay")
    with at(-341.0, -26.6, G):
        S.bollard("steel")


quay_end()
light("point", (-343.2, -66.4, 8.4), (1, .05, .02), 60, "night", .1, name="Staithe lamp")
with at(VX, 0, G, 90):
    wagon("open", -46.0, 2.3, "brown", "road1"); wagon("open", -34.0, 2.3, "olive", "road1")

# what lies beyond: flat dark land, sheds, tanks, a crane, a few lamps of somebody else's night
beyond([("box", -560, -352, -31, 153, -2, .1), ("gable", -420, -372, -30, 6, 7.5, 3), ("gable", -430, -380, 20, 66, 11, 4), ("box", -412, -366, 84, 120, 0, 13), ("stack", -404, 74, 46, 2.4), ("stack", -424, 132, 34, 1.9), ("stack", -417, 132, 34, 1.9), ("crane", -388, 4, 30, 24), ("crane", -452, -22, 34, -26),
        ("box", -500, -440, 60, 100, 0, 19), ("box", -470, -452, 108, 124, 0, 27), ("stack", -376, 146, 14.5, 7), ("stack", -394, 150, 12.5, 7)],
       [(-365, 2, 14.6, .5, "sodium"), (-399, 110, 16, .5, "sodium"), (-403, 74, 44.4, .5, "red"), (-388, 4, 21, .4, "red"), (-446, 60, 15, .7, "sodium"), (-452, 110, 24, .6, "warm"), (-478, -15.5, 33.9, .5, "red"), (-370, 40, 12, .4, "tube")])


# ---------------------------------------------------------------- the gas station
def canopy(cx, cy, w=15.0, d=10.0):
    s = West("canopy"); r = s.rng
    z0, z1 = 4.75, 5.62
    with s.turn(cx, cy, G):
        for q in (-1, 1):                                       # fascia all round, lit from inside where the name is
            s.pic("fascia", 0, q * -d / 2 * 1.0, z0, w, z1 - z0, "*", "-y" if q > 0 else "+y")
            s.pic("fascia", q * w / 2, 0, z0, d, z1 - z0, "*", "+x" if q > 0 else "-x")
        s.sweep("~steel", [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], [(-.3, z1), (.05, z1), (.05, z1 + .07), (-.3, z1 + .07)], closed=True); s.sweep("~steel", [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], [(-.3, z0 - .05), (.04, z0 - .05), (.04, z0)], closed=True)
        s.quad("Tar roof", (-w / 2, -d / 2, z1 - .15), (w / 2, -d / 2, z1 - .15), (w / 2, d / 2, z1 - .15), (-w / 2, d / 2, z1 - .15))
        n = 6                                                   # the underside: long white pans, one sagging, one patched
        for i in range(n):
            y0, y1 = -d / 2 + .3 + i * (d - .6) / n, -d / 2 + .3 + (i + 1) * (d - .6) / n
            s.grid("~cream", (-w / 2 + .1, y1 - .015, z0 - .02), (w / 2 - .1, y1 - .015, z0 - .02), (w / 2 - .1, y0 + .015, z0 - .02), (-w / 2 + .1, y0 + .015, z0 - .02), 1.25)
        s.quad("~black", (-w / 2, d / 2, z0), (w / 2, d / 2, z0), (w / 2, -d / 2, z0), (-w / 2, -d / 2, z0))
        for i, x in enumerate((-5.4, -1.8, 1.8, 5.4)):
            for j, y in enumerate((-2.8, 2.8)):
                dead = i == 0 and j == 1
                s.box("~steel", x - .75, x + .75, y - .34, y + .34, z0 - .10, z0 - .02, "t"); s.box("=dim" if dead else "*tube", x - .68, x + .68, y - .27, y + .27, z0 - .115, z0 - .095, "t")
                if not dead:
                    light("area", (cx + x, cy + y, G + z0 - .16), (.86, .95, 1.0), 260, "night", 1.3, aim=(cx + x, cy + y, 0), size_y=.5, name="Canopy light")
        for y in (-2.8, 2.8):                                   # islands, posts, pumps
            s.block("Concrete", -4.9, 4.9, y - .62, y + .62, 0, .15, .03, "b"); s.box("~yellow", -4.92, 4.92, y - .635, y + .635, .02, .13, "tb")
            for x in (-4.1, 4.1):
                s.box("~cream", x - .13, x + .13, y - .13, y + .13, .15, z0, "tb"); s.box("~teal", x - .145, x + .145, y - .145, y + .145, .15, 1.25, "b")
                s.box("~steel", x - .22, x + .22, y - .22, y + .22, .15, .18, "b")
        for x in (-4.6, 4.6):
            for y in (-2.8, 2.8):
                s.tube("~yellow", [(x + (.55 if x > 0 else -.55), y - .38, 0), (x + (.55 if x > 0 else -.55), y - .38, .72), (x + (.55 if x > 0 else -.55), y + .38, .72), (x + (.55 if x > 0 else -.55), y + .38, 0)], .05, 6)
        s.flush("Canopy")
    for y, k in ((-2.8, 0), (2.8, 1)):
        for x in (-1.75, 1.75):
            stamp("Gas pump", pump, cx + x, cy + y, G + .15, 0)


def pump(s):
    """Two-sided, square shouldered, a lit crown with the bird on it, one hose a side."""
    w, d, h = .82, .52, 1.62
    s.box("~black", -w / 2 - .02, w / 2 + .02, -d / 2 - .02, d / 2 + .02, 0, .09, "b")
    s.block("~cream", -w / 2, w / 2, -d / 2, 0, .09, h, .025, "b"); 
    with s.turn(0, 0, 0, 180):
        s.block("~cream", -w / 2, w / 2, -d / 2, 0, .09, h, .025, "b")
    for q in (-1, 1):
        s.box("~teal", q * w / 2 - .02, q * w / 2 + .02, -d / 2 - .012, d / 2 + .012, .09, h + .02, "b")
    s.box("~steel", -w / 2 - .03, w / 2 + .03, -d / 2 - .03, d / 2 + .03, h, h + .035, "")
    s.box("~teal", -.30, .30, -.10, .10, h + .035, h + .10, "b")
    s.prism("*warm", [(-.32, h + .10), (.32, h + .10), (.32, h + .36), (.24, h + .44), (-.24, h + .44), (-.32, h + .36)], -.075, .075, "y", ends=2)
    for yaw in (0, 180):
        with s.turn(0, 0, 0, yaw):
            y = -d / 2
            s.pic("pump", 0, y - .006, .62, .56, .95); s.ring("~steel", F._outline(-.30, .30, .60, 1.59), F._outline(-.28, .28, .62, 1.57), y - .022, y, out=y)
            s.pic("star", 0, -.079, h + .13, .27, .27, "#")
            with s.near(40):
                s.box("~grey", -.32, .32, y - .008, y, .16, .55, "k")
                for k in range(5):
                    s.box("~black", -.26, .26, y - .012, y - .007, .22 + k * .06, .24 + k * .06, "k")
                s.box("~black", .30, .40, y - .10, y, .98, 1.32, "k")                          # the nozzle in its boot
                s.tube("~steel", [(.35, y - .12, 1.30), (.35, y - .13, 1.12), (.35, y - .05, .98)], .022, 6); s.box("~black", .325, .375, y - .17, y - .11, 1.12, 1.33, "")
                s.tube("Street rubber", [(.35, y - .14, 1.30), (.42, y - .20, 1.42), (.46, y - .24, .9), (.44, y - .22, .35), (.36, y - .16, .24), (.26, y - .10, .42), (.24, y - .03, .8), (.24, y - .01, 1.5)], .017, 6)
                s.tube("~steel", [(.24, y - .02, 1.45), (.24, y - .02, 1.98), (.30, y - .10, 2.06)], .012, 5)


CX, CY = -311.0, 10.2
canopy(CX, CY)


def shop():
    """The kiosk: a flat-roofed box of cream boards, plate glass, one tired person's worth of stock."""
    x0, x1, y0, y1, h = -320.5, -307.5, 19.6, 26.2, 3.55
    s = West("kiosk"); r = s.rng
    with s.turn(x0, y0, G):
        w, d = x1 - x0, y1 - y0
        hs = [(1.0, 5.4, .75, 2.75, 0), (6.0, 7.1, 0, 2.75, 0), (7.6, 11.2, .75, 2.75, 0)]
        s.wall("Stucco cream", 0, w, 0, h, hs, 0, off=(0, 0, 0))
        s.box("Brick soot", 0, 6.0, -.05, 0, 0, .55, "kr"); s.box("Brick soot", 7.1, w, -.05, 0, 0, .55, "kl")
        for a, e, z0, z1, _ in hs:
            s.reveal("~teal", F._outline(a, e, z0, z1), -.03, .14, bottom=z0 > 0); o = F._outline(a, e, z0, z1); s.ring("~steel", o, F._inset(o, .05), .05, .12)
            n = 3 if e - a > 4 else 2 if e - a > 2 else 1
            for i in range(1, n):
                c = a + (e - a) * i / n; s.box("~steel", c - .03, c + .03, .04, .12, z0, z1, "ktb")
            s.quad("Window glass", (a, .09, z0), (e, .09, z0), (e, .09, z1), (a, .09, z1))
        s.box("~steel", 6.05, 7.05, .05, .11, 1.0, 1.08, "k"); s.tube("~steel", [(6.92, .02, .95), (6.92, .02, 1.35)], .016, 6); s.box("~steel", 6.05, 7.05, .05, .11, .05, .25, "k")
        # inside: a back wall seen in depth, real shelves in front of it
        s.pane(3.4, 2.3, .02, 6.6, 3.0, "shop", 1.6, 0, 0.0, 6.6); s.pane(9.7, 2.3, .02, 6.0, 3.0, "shop", 1.6, 9, 0.0, 6.0)
        s.quad("~grey", (.12, .14, .02), (w - .12, .14, .02), (w - .12, 2.31, .02), (.12, 2.31, .02)); s.quad("~cream", (.12, 2.31, 3.0), (w - .12, 2.31, 3.0), (w - .12, .14, 3.0), (.12, .14, 3.0))
        s.quad("~cream", (.12, 2.31, .02), (.12, .14, .02), (.12, .14, 3.0), (.12, 2.31, 3.0)); s.quad("~cream", (w - .12, .14, .02), (w - .12, 2.31, .02), (w - .12, 2.31, 3.0), (w - .12, .14, 3.0))
        for x in (2.4, 4.9, 9.0, 11.4):
            s.box("*tube", x - .6, x + .6, 1.0, 1.1, 2.93, 2.98, "t")
        with s.near(45):                                        # stock
            for a, e, y, top in ((1.2, 5.2, .55, 1.25), (7.8, 11.0, .60, 1.05)):
                for k, z in enumerate(np.arange(.12, top + .01, .38)):
                    s.box("~steel", a, e, y - .16, y + .16, z - .025, z, "")
                    x = a + .05
                    while x < e - .2:
                        bw, bh = r.uniform(.07, .24), r.uniform(.12, .31); c = r.choice(("red", "yellow", "blue", "green", "orange", "white", "teal", "cream", "burgundy"))
                        if r.random() < .85:
                            if r.random() < .4:
                                s.lathe("~" + c, x + bw / 2, y - .02, [(.045, z), (.045, z + bh * .7), (.02, z + bh * .85), (.02, z + bh)], 7)
                            else:
                                s.box("~" + c, x, x + bw - .015, y - .12, y + .08, z, z + bh, "b")
                        x += bw
            s.box("~brown", 5.6, 6.0, .9, 1.7, 0, 1.0, "b"); s.box("~black", 7.4, 8.6, 1.5, 2.1, 0, .95, "b"); s.box("~grey", 7.5, 7.9, 1.6, 1.9, .95, 1.22, "b")
            for i in range(3):                                  # tins of flowers by the door, past their best
                s.lathe("~steel", 5.15 + i * .28, -.30 - (i % 2) * .1, [(.09, 0), (.12, .30), (.10, .30), (.09, .24), (0, .24)], 8)
                s.add(f"#weed{1 + i % 3}", [(5.15 + i * .28 - .2, -.30, .22), (5.15 + i * .28 + .2, -.30, .22), (5.15 + i * .28 + .2, -.30, .66), (5.15 + i * .28 - .2, -.30, .66)], ((0, 1, 2, 3),))
        s.pic("hours", 4.35, .06, 1.95, 1.0, None, "*"); s.box("~black", 3.83, 4.87, .065, .085, 1.93, 2.58, "f")
        s.pic("kiosk", w / 2, -.17, 2.92, 8.4, .62, "*"); s.box("~steel", w / 2 - 4.25, w / 2 + 4.25, -.165, 0, 2.87, 3.58, "fk")
        # the other walls and the roof
        with s.turn(w, 0, 0, 90):
            s.wall("Stucco cream", 0, d, 0, h, [(2.4, 3.3, 0, 2.1, 0)], off=(0, 0, 0)); s.box("~grey", 2.4, 3.3, .02, .06, 0, 2.1, "kb"); s.box("Brick soot", 0, 2.35, -.05, 0, 0, .55, "k"); s.box("Brick soot", 3.35, d, -.05, 0, 0, .55, "k"); s.pic("noadmit", 2.85, .015, 1.35, .42); bulkhead(s, 2.85, 0, 2.3, "sodium")
        with s.turn(0, d, 0, -90):
            s.wall("Stucco cream", 0, d, 0, h, off=(0, 0, 0)); s.box("Brick soot", 0, d, -.05, 0, 0, .55, "k"); F.aircon(s, 2.2, 2.3, 0, "wall")
        with s.turn(w, d, 0, 180):
            s.wall("Stucco cream", 0, w, 0, h, [(2.0, 2.9, 1.7, 2.3, 0)], off=(0, 0, 0)); s.box("~black", 2.0, 2.9, .02, .05, 1.7, 2.3, "k"); s.box("Brick soot", 0, w, -.05, 0, 0, .55, "k"); F.downpipe(s, 6.0, .1, h - .1, 0)
        s.sweep("~teal", [(0, 0), (w, 0), (w, d), (0, d)], [(-.25, h), (.09, h), (.09, h + .22), (-.05, h + .22), (-.05, h), (-.25, h)], closed=True)
        s.quad("Tar roof", (0, 0, h + .04), (w, 0, h + .04), (w, d, h + .04), (0, d, h + .04))
        s.lathe("Zinc", 3, 4, [(.14, h), (.12, h + .5), (.22, h + .55), (.22, h + .7), (0, h + .85)], 8); F.aircon(s, 9.0, h + .05, 4.2, "roof"); 
        # out front
        s.box("~white", 11.55, 12.75, -.95, -.12, .08, 1.72, "b"); s.box("~steel", 11.55, 12.75, -.95, -.12, 0, .08, "b"); s.pic("ice", 12.15, -.958, .62, 1.1, .85); s.box("~steel", 11.62, 12.68, -.965, -.95, .2, .5, "k")
        s.box("~red", .0 - 1.25, -.30, -.85, -.05, .05, 1.92, "b"); s.pic("vend", -.775, -.86, .30, .88, 1.5, "*"); s.box("~black", -1.25, -.3, -.8, -.05, 0, .05, "b")
        with s.turn(w, 0, 0, 90):                               # by the side door: gas bottles in a cage, a bill for the ferry
            for x in (.35, .75, 1.15):
                for k in (0, 1):
                    s.lathe("~" + ("orange", "grey")[(x > .5) ^ (k > 0)], x + .02 * k, -.32, [(.0, .06 + k * .62), (.14, .08 + k * .62), (.15, .14 + k * .62), (.15, .42 + k * .62), (.09, .53 + k * .62), (.05, .54 + k * .62), (.05, .60 + k * .62), (0, .61 + k * .62)], 10)
            s.add("#mesh", [(.12, -.55, .05), (1.4, -.55, .05), (1.4, -.55, 1.45), (.12, -.55, 1.45)], ((0, 1, 2, 3),)); s.add("#mesh", [(1.4, -.55, .05), (1.4, -.05, .05), (1.4, -.05, 1.45), (1.4, -.55, 1.45)], ((0, 1, 2, 3),))
            for x, y in ((.12, -.55), (1.4, -.55), (1.4, -.06), (.12, -.06)):
                s.box("~steel", x - .02, x + .02, y - .02, y + .02, 0, 1.5, "b")
            for z in (.04, .69, 1.46):
                s.box("~steel", .12, 1.4, -.57, -.04, z, z + .025, "")
            s.pic("danger", .76, -.575, .95, .5); s.box("~black", 3.95, 5.55, -.04, 0, .95, 2.05, "k"); s.pic("board", 4.75, -.045, 1.0, 1.5, 1.0); F.downpipe(s, 6.2, .1, h - .1, 0)
    s.flush("Kiosk")
    light("point", (x1 + .45, y0 + 2.85, G + 2.4), SODIUM_, 420, "night", .1, name="Side door lamp")
    for x in (3.4, 9.6):
        light("area", (x0 + x, y0 + 1.1, G + 2.88), (1.0, .93, .80), 170, "night", 2.6, aim=(x0 + x, y0 + .7, 0), size_y=.4, name="Shop light")
    light("area", (x0 + w_mid(x0, x1), y0 - .5, G + 3.1), (1.0, .92, .78), 160, "night", 7.0, aim=(x0 + w_mid(x0, x1), y0 - 2.0, 0), size_y=.25, name="Shop sign")
    light("area", (x0 - .78, y0 - 1.0, G + 1.1), (1.0, .25, .15), 14, "night", .8, aim=(x0 - .78, y0 - 3.0, .2), size_y=1.2, name="Pop machine")


def w_mid(a, e):
    return (e - a) / 2


shop()


def price_sign(x, y, yaw=45):
    s = West("price")
    with s.turn(x, y, G, yaw):
        s.box("Concrete", -.9, .9, -.4, .4, -.1, .25, "b")
        for q in (-.62, .62):
            s.box("~steel", q - .07, q + .07, -.07, .07, .25, 6.4, "b")
        s.box("~steel", -.84, .84, -.17, .17, 3.05, 6.32, "fk"); s.pic("price", 0, -.175, 3.09, 1.62, 3.18, "*"); s.pic("price", 0, .175, 3.09, 1.62, 3.18, "*", "+y")
        for q in (-.84, .80):
            s.box("~steel", q, q + .04, -.19, .19, 3.05, 6.32, "")
        with s.near(40):
            s.tube("~black", [(.5, .02, .25), (.5, .05, 1.8), (.55, 0, 3.05)], .02, 5); s.box("~grey", -.72, -.5, -.16, -.07, 1.1, 1.5, "k")
    s.flush("Price sign")
    a = math.radians(yaw)
    for q in (1, -1):
        fx, fy = math.sin(a) * q, -math.cos(a) * q
        light("area", (x + fx * .3, y + fy * .3, G + 4.6), (1.0, .88, .66), 130, "night", 1.4, aim=(x + fx * 4, y + fy * 4, 0), size_y=2.8, name="Price sign")


price_sign(-301.6, 3.1)


def garage():
    """Tires, brakes: a brick shed with two up-and-over doors, shut. Old tyres stacked where they always are."""
    with at(-341.4, .6, G):
        q = F.building(12.6, 15.0, 1, "shed", seed=12, left=False, right=True, back=True, lit=0.0)
        s = West("tires"); r = s.rng
        s.box("~steel", 3.0, 9.6, -.10, -.02, 3.62, 5.26, "f"); s.pic("tires", 6.3, -.104, 3.65, 6.5, 1.58)
        for x, y, n in ((.75, -.10, 5), (13.15, 3.2, 6), (13.35, 4.1, 4), (13.2, 5.0, 3)):
            for i in range(n):
                tyre(s, x + r.uniform(-.03, .03), y + r.uniform(-.03, .03), i * .205, .33)
        tyre(s, 13.0, 6.3, 0, .36, .2, True)
        s.lathe("~blue", 13.3, 7.4, [(.28, 0), (.29, .3), (.285, .32), (.29, .6), (.28, .88), (.25, .87), (0, .86)], 12); s.lathe("~olive", 13.25, 8.2, [(.28, 0), (.29, .3), (.285, .32), (.29, .6), (.28, .88), (.25, .87), (0, .86)], 12)
        s.flush("Tire heap")
    return q


garage()
# air and water, bins, papers, a phone
S.M("paint")
with at(-324.2, 14.2, G, 90):
    def air(s):
        s.box("Concrete", -.5, .5, -.4, .4, 0, .12, "b"); s.box("~teal", -.26, .26, -.2, .2, .12, 1.35, "b"); s.box("~cream", -.28, .28, -.22, .22, 1.35, 1.40, ""); s.lathe("~cream", 0, 0, [(.10, 1.40), (.16, 1.5), (.16, 1.62), (.05, 1.7), (0, 1.7)], 10)
        s.pic("clock", 0, -.205, .95, .3, .3); s.tube("Street rubber", [(.2, -.22, .8), (.34, -.3, .4), (.1, -.36, .15), (-.25, -.3, .3), (-.2, -.24, .85)], .016, 5)
    stamp("Air", air, 0, 0, 0)
with at(-306.6, 18.9, G):
    S.bin_cast("green")
with at(-314.2, 7.4, G + .15):
    S.bin_wire(.7, 3)
with at(-308.0, 13.0, G + .15):
    S.bin_wire(.9, 4)
with at(-322.9, 19.1, G, 0):
    S.newspaper_boxes(2, 5)
with at(-297.9, 27.0, G, 90):
    S.kiosk("red")
with at(-296.4, 34.0, G, 90):
    S.hydrant("yellow")
for x, y in ((-304.4, 1.0), (-306.2, .7), (-300.0, 6.6), (-299.9, 8.4)):
    with at(x, y, G):
        S.bollard("steel")
thing("estate", -312.7, 4.9, G, 90 + 1.5, (.050, .075, .055))


# ---------------------------------------------------------------- the shed and its dock
def shed():
    X, Y, L, D, EAVE, RISE = -322.0, 79.0, 70.0, 21.3, 8.4, 3.1
    s = West("freight"); r = s.rng
    FL = 1.2
    n, pit = 9, L / 9
    doors = [pit * (i + .5) for i in range(n)]
    with s.turn(X, Y, G, 90):
        hs = [(c - 1.75, c + 1.75, FL, FL + 3.4, 0) for c in doors]
        clere = [(c - 2.6, c + 2.6, 6.35, 7.45, 0) for i, c in enumerate(doors) if i not in (3, 4, 5)]
        s.wall("Brick soot", 0, L, 0, FL + 1.1, hs, 0, off=(0, 0, 0)); s.wall("Corrugated", 0, L, FL + 1.1, EAVE, hs + clere, 0, off=(0, 0, 0))
        for a, e, z0, z1, _ in hs:
            s.reveal("Concrete", F._outline(a, e, z0, z1), 0, .3)
        for i, (a, e, z0, z1, _) in enumerate(clere):
            F.window(s, (a + e) / 2, z0, e - a, z1 - z0, "steel", 0, "Paint dark", (1.0 if i == 4 else 0), "office", .08, plain=True)
        openings = {3: 1.0, 6: .45, 7: 1.0}
        for i, c in enumerate(doors):
            up = openings.get(i, 0.0)
            if up < 1:
                roller(s, c, .22, FL, 3.5, 3.4, ("grey", "steel", "teal", "grey", "steel")[i % 5], up)
            else:
                s.box("~steel", c - 1.85, c + 1.85, -.1, .22, FL + 3.3, FL + 3.7, "k"); s.box("~grey", c - 1.7, c + 1.7, .16, .22, FL + 3.12, FL + 3.4, "k")
            s.pic(f"n{i + 1}", c - 2.35, -.03, FL + 2.3, .62); s.box("~steel", c - 2.67, c - 2.03, -.025, 0, FL + 2.29, FL + 2.93, "f")
            with s.near(60):                                    # rubber to back against, a lamp on an arm
                for q in (-1.3, 1.3):
                    s.block("Street rubber", c + q - .14, c + q + .14, -3.66, -3.5, .45, 1.12, .03)
        # what shows where a door is up: 5 m of lit store
        for i, wide in ((3, 1), (6, 0), (7, 1)):
            c = doors[i]; a, e, y1, z1 = c - 3.4, c + 3.4, 5.6, FL + 3.9
            s.quad("Concrete", (a, .3, FL), (e, .3, FL), (e, y1, FL), (a, y1, FL)); s.quad("Stucco cream", (a, y1, FL), (e, y1, FL), (e, y1, z1), (a, y1, z1)); s.quad("Stucco cream", (a, .3, FL), (a, y1, FL), (a, y1, z1), (a, .3, z1)); s.quad("Stucco cream", (e, y1, FL), (e, .3, FL), (e, .3, z1), (e, y1, z1))
            s.quad("~black", (a, y1, z1), (e, y1, z1), (e, .3, z1), (a, .3, z1)); s.quad("Corrugated", (c - 1.75, .31, FL), (a, .31, FL), (a, .31, z1), (c - 1.75, .31, z1)); s.quad("Corrugated", (e, .31, FL), (c + 1.75, .31, FL), (c + 1.75, .31, z1), (e, .31, z1)); s.quad("Corrugated", (c + 1.75, .31, FL + 3.4), (c - 1.75, .31, FL + 3.4), (c - 1.75, .31, z1), (c + 1.75, .31, z1))
            reeded(s, c, 2.2, z1 - .1, 2.2)
        # the dock
        s.box("Concrete", -.2, L + .2, -3.5, 0, 0, FL, "bk", off=(0, 0, 0)); s.box("~yellow", -.2, L + .2, -3.53, -3.40, FL - .16, FL + .012, "kb"); s.box("~steel", -.2, L + .2, -3.56, -3.5, FL - .30, FL - .16, "k")
        for i, c in enumerate(doors):                           # dock levellers and scuffed plates
            s.box("~steel", c - 1.0, c + 1.0, -3.42, -1.2, FL, FL + .015, "b")
        with s.near(60):
            for x in np.arange(2, L, 4):
                s.box("~steel", x - .02, x + .02, -3.56, -3.545, .1, FL - .3, "k")
        for x, sg in ((-.2, -1), (L + .2, 1)):                  # steps at both ends
            for k in range(6):
                q0, q1 = (x - (k + 1) * .3, x) if sg < 0 else (x, x + (k + 1) * .3); s.box("Concrete", q0, q1, -1.6, -.2, FL - .2 * (k + 1), FL - .2 * k, "b")
            s.tube("~yellow", [(x + sg * 1.8, -1.65, 0), (x + sg * 1.8, -1.65, .95), (x, -1.65, 2.15), (x, -3.4, 2.15), (x, -3.4, 1.2)], .026, 6); s.tube("~yellow", [(x, -1.65, 1.2), (x, -1.65, 2.15)], .024, 6)
        # its roof: tin on steel arms, tubes under it, two of them out
        z0, z1, out = 5.15, 5.75, -5.4
        s.add("Corrugated", [(-.4, out, z0), (L + .4, out, z0), (L + .4, 0, z1), (-.4, 0, z1)], ((0, 1, 2, 3),), off=(0, 0, 0)); s.add("Corrugated", [(-.4, 0, z1 - .04), (L + .4, 0, z1 - .04), (L + .4, out, z0 - .04), (-.4, out, z0 - .04)], ((0, 1, 2, 3),), off=(0, 0, 0))
        s.box("~green", -.4, L + .4, out - .05, out, z0 - .28, z0 + .06, "k"); s.tube("~steel", [(-.4, out - .10, z0 - .04), (L + .4, out - .10, z0 - .04)], .07, 6)
        for i in range(n + 1):
            x = min(L - .1, max(.1, i * pit)); s.prism("~green", [(0, z1 - .10), (out + .05, z0 - .08), (out + .05, z0 - .2), (0, z1 - .34)], x - .05, x + .05, "x", ends=2); s.tube("~green", [(x, -.02, FL + 2.9), (x, out * .62, z0 + .05)], .04, 5); s.box("~green", x - .09, x + .09, -.10, 0, FL + 2.7, z1, "k")
        for i in (0, 2, 3, 5, 6, 7, 8):
            reeded(s, doors[i], -2.4, z0 + .10, 2.4, "tube" if i not in (2,) else "sodium")
        # name board over it all, its own lamps
        s.box("~steel", L / 2 - 9.1, L / 2 + 9.1, -.16, 0, 6.12, 8.32, "fk"); s.pic("freight", L / 2, -.165, 6.15, 18.1, 2.14)
        with s.near(120):
            for q in (-6.5, -2.2, 2.2, 6.5):
                s.tube("~black", [(L / 2 + q, -.05, 8.35), (L / 2 + q, -.5, 8.72), (L / 2 + q, -1.0, 8.6), (L / 2 + q, -1.1, 8.45)], .018, 5); s.lathe("~green", L / 2 + q, -1.1, [(.20, 8.26), (.17, 8.34), (.05, 8.46), (0, 8.47)], 10); s.lathe("*warm", L / 2 + q, -1.1, [(0, 8.24), (.09, 8.27), (.09, 8.31)], 8)
        # roof
        k = RISE / (D / 2); ov = .35
        zE = EAVE - ov * k
        s.add("Corrugated", [(-.25, -ov, zE), (L + .25, -ov, zE), (L + .25, D / 2, EAVE + RISE), (-.25, D / 2, EAVE + RISE)], ((0, 1, 2, 3),), off=(0, 0, 0), turn=0); s.add("Corrugated", [(L + .25, D + ov, zE), (-.25, D + ov, zE), (-.25, D / 2, EAVE + RISE), (L + .25, D / 2, EAVE + RISE)], ((0, 1, 2, 3),), off=(0, 0, 0))
        s.box("~green", -.25, L + .25, -ov - .02, -ov + .02, zE - .22, zE + .03, ""); s.tube("~steel", [(-.25, -ov - .09, zE - .02), (L + .25, -ov - .09, zE - .02)], .08, 6)
        s.prism("Corrugated", [(D / 2 - .9, EAVE + RISE - .1), (D / 2 - .9, EAVE + RISE + .7), (D / 2, EAVE + RISE + 1.15), (D / 2 + .9, EAVE + RISE + .7), (D / 2 + .9, EAVE + RISE - .1)], 6, L - 6, "x", ends=2)
        for i in range(8):                                      # glass in the roof
            for sg in (-1, 1):
                x = 5 + i * 8.4; q0, q1 = D / 2 + sg * D * .16, D / 2 + sg * D * .36; h0, h1 = EAVE + RISE - abs(q0 - D / 2) * k + .06, EAVE + RISE - abs(q1 - D / 2) * k + .06
                p = [(x, q1, h1), (x + 1.4, q1, h1), (x + 1.4, q0, h0), (x, q0, h0)]; s.add("Window glass", p if sg < 0 else p[::-1], ((0, 1, 2, 3),)); p = [(a, q, z - .02) for a, q, z in p]; s.add("*dim" if i in (3, 6) else "~black", p if sg < 0 else p[::-1], ((0, 1, 2, 3),))
        for i in (0, 3, 6, 9):
            F.downpipe(s, min(L - .2, max(.2, i * pit)), z1 + .1, zE - .1, 0, "Ironwork", .06)
    # both ends: brick, tin, a door, big windows; the south one closes the yard
    for (ex, ey, yaw), full in (((-343.3, Y, 0), True), ((X, Y + L, 180), False)):
        with s.turn(ex, ey, G, yaw):
            hs = [(2.0, 5.2, 1.9, 4.3, 0), (6.2, 9.4, 1.9, 4.3, 0), (11.2, 12.3, 0, 2.3, 0), (14.0, 18.4, 0, 4.2, 0)] if full else []
            s.wall("Brick soot", 0, D, 0, 2.3, hs, off=(0, 0, 0)); s.wall("Corrugated", 0, D, 2.3, EAVE, hs, off=(0, 0, 0)); s.flat("Corrugated", [(0, EAVE), (D, EAVE), (D / 2, EAVE + RISE)], 0, off=(0, 0, 0))
            for sg in (-1, 1):
                x0 = D / 2 + sg * (D / 2 + .3); s.prism("~green", [(x0, zE - .22), (x0, zE + .06), (D / 2, EAVE + RISE + .06), (D / 2, EAVE + RISE - .24)], -.27, -.22, "y", ends=2)
            if full:
                for a, e, z0, z1, _ in hs:
                    s.reveal("Concrete", F._outline(a, e, z0, z1), 0, .2, bottom=z0 > 0)
                F.window(s, 3.6, 1.9, 3.2, 2.4, "steel", 0, "Paint dark", 1.0, "office", .12); F.window(s, 7.8, 1.9, 3.2, 2.4, "steel", 0, "Paint dark", 0, "office", .12)
                s.box("Dressed stone", 1.9, 9.5, -.1, .02, 1.78, 1.9, "k")
                s.grid("~green", (11.2, .14, 0), (12.3, .14, 0), (12.3, .14, 2.3), (11.2, .14, 2.3)); s.pic("noadmit", 11.75, .134, 1.4, .5); bulkhead(s, 11.75, 0, 2.55, "sodium", .26, .14)
                roller(s, 16.2, .18, 0, 4.4, 4.2, "teal")
                s.box("~black", 12.75, 13.75, -.06, 0, 1.2, 1.9, "k"); s.pic("board", 13.25, -.065, 1.22, .96, .66); s.pic("clock", 11.75, -.05, 3.05, .8, .8); s.box("~black", 11.33, 12.17, -.045, 0, 3.03, 3.87, "k")
                s.pic("co", D / 2, -.03, 6.3, 13.0, 1.4, "#"); s.box("~black", 9.6, 10.6, -.05, 0, 1.3, 1.9, "k"); s.pic("danger", 10.1, -.055, 1.32, .8)
                F.downpipe(s, .5, .2, zE, 0, "Ironwork", .06); F.downpipe(s, D - .3, .2, zE, 0, "Ironwork", .06)
    s.flush("Freight shed")
    P = lambda x, y: (X - y, Y + x)                             # along the dock, back from its wall
    for i in (0, 3, 5, 6, 7, 8):
        x, y = P(doors[i], -2.4); light("area", (x, y, G + 5.0), (.80, .93, 1.0), 330, "night", .3, aim=(x + .3, y, 0), size_y=2.4, name="Dock tube")
    x, y = P(doors[2], -2.4); light("area", (x, y, G + 5.0), SODIUM_, 300, "night", .3, aim=(x, y, 0), size_y=2.4, name="Dock tube")
    for i in (3, 6, 7):
        x, y = P(doors[i], 2.2); light("area", (x, y, G + 4.8), (1.0, .93, .80), 620, "night", .4, aim=(x, y, 0), size_y=2.2, name="Store light")
    for q in (-5, 0, 5):
        x, y = P(L / 2 + q, -1.1); light("spot", (x, y, G + 8.3), kelvin(2700), 900, "night", .1, aim=(x - 1.1, y, G + 7.0), angle=130, blend=.8, name="Board lamp")
    light("point", (-343.3 + 11.75, Y - .35, G + 2.6), SODIUM_, 320, "night", .1, name="Door lamp")
    return doors, P, FL


doors, P, FL = shed()
for i, dy, c in ((1, .1, None), (4, -.15, None), (7, .05, None)):
    x, y = P(doors[i] + dy, -7.05); thing("lorry", x, y, G, 90 + rng.uniform(-1.2, 1.2))
thing("lorry", -303.4, 134.0, G, 180 + .8); thing("lorry", -307.4, 135.2, G, 180 - 1.0)
thing("pickup", *P(doors[8] + .6, -7.6), G, -88, (.16, .035, .022))


def goods():
    """On the dock and in the open bays."""
    def piano(s):
        s.box("~brown", -.76, .76, -.30, .30, .12, 1.24, "b"); s.box("~brown", -.76, .76, -.62, -.28, .62, .74, ""); s.box("~cream", -.70, .70, -.60, -.33, .74, .752, "b"); s.box("~black", -.70, .70, -.44, -.33, .752, .765, "b")
        for q in (-.7, .7):
            s.box("~brown", q - .05, q + .05, -.60, -.50, 0, .62, "b"); s.box("~black", q - .06, q + .06, -.3, .3, 0, .12, "b")
        s.box("~brown", -.80, .80, -.34, .32, 1.24, 1.28, "b")
        v = []                                                  # half a tarpaulin over it
        for j in range(9):
            for i in range(9):
                u, t = i / 8, j / 8; x = -.86 + 1.1 * u; q = -.42 + 1.9 * t
                z = 1.31 if t < .42 else 1.31 - (t - .42) * 1.9; y = min(q, .38 + .06 * math.sin(i * 1.7)) if t >= .42 else q
                v.append((x + .02 * math.sin(j * 2.1), y, z + .012 * math.sin(i * 2.3 + j)))
        s.add("~olive", v, [(j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i) for j in range(8) for i in range(8)])
    x, y = P(doors[3] + .7, 2.6); stamp("Piano", piano, x, y, G + FL, 80)
    k = 0
    for i, a, q, n in ((3, -1.6, 3.4, 5), (3, -1.3, 1.6, 2), (6, .9, 3.0, 6), (6, -1.2, 3.8, 4), (7, -1.4, 3.6, 5), (7, 1.0, 3.9, 6), (0, 2.6, -1.5, 3), (2, 3.1, -1.1, 5), (5, 2.4, -1.4, 4), (8, -3.0, -1.0, 3)):
        k += 1; x, y = P(doors[i] + a, q)
        with at(x, y, G + FL, 90 + rng.uniform(-8, 8)):
            (S.crates(n, k) if k % 2 else S.pallets(n, k % 4))
    x, y = P(doors[4] + 2.7, -1.2)
    with at(x, y, G + FL, 90):
        S.sacks(4, 3)


goods()


# ---------------------------------------------------------------- weighbridge, gates, fences, the yard
def weighbridge():
    s = West("weigh"); r = s.rng
    x0, y0 = -307.6, 64.4
    with s.turn(x0, y0, G):                                     # the hut: 4.6 by 3.0, its window over the plate
        w, d, h = 4.6, 3.0, 2.75
        hs = [(.5, 2.7, .95, 2.05, 0), (3.2, 4.1, 0, 2.1, 0)]
        s.wall("Brick soot", 0, w, 0, h, hs, off=(0, 0, 0))
        for a, e, z0, z1, _ in hs:
            s.reveal("Dressed stone", F._outline(a, e, z0, z1), -.02, .12, bottom=z0 > 0)
        o = F._outline(.5, 2.7, .95, 2.05); s.ring("~cream", o, F._inset(o, .06), .04, .12); s.box("~cream", 1.57, 1.63, .04, .1, .95, 2.05, "ktb"); s.quad("Window glass", (.5, .08, .95), (2.7, .08, .95), (2.7, .08, 2.05), (.5, .08, 2.05)); s.box("Dressed stone", .4, 2.8, -.1, .02, .85, .95, "k")
        s.pane(1.6, .95, .55, 2.6, 1.8, "office", 1.6, 4, .55, 2.6); s.quad("~brown", (.4, .12, .9), (2.8, .12, .9), (2.8, .96, .9), (.4, .96, .9))
        s.box("~grey", 2.05, 2.45, .3, .6, .9, 1.35, "b"); s.pic("clock", 2.25, .295, 1.02, .28, .28); s.lathe("~green", .95, .5, [(.09, .9), (.02, .93), (.02, 1.2), (.13, 1.22), (.05, 1.34), (0, 1.34)], 8); s.lathe("~cream", 1.35, .35, [(.035, .9), (.04, .99), (.03, .99), (0, .92)], 8)
        s.box("~green", 3.2, 4.1, .07, .11, 0, 2.1, "kb"); s.pic("noadmit", 3.65, .065, 1.4, .5); bulkhead(s, 3.65, 0, 2.28, "sodium")
        s.pic("weigh", 1.6, -.03, 2.14, 1.8); s.box("~steel", .68, 2.52, -.028, 0, 2.13, 2.70, "f")
        for (a, e, q), dd in (((w, 0, 90), d), ((0, d, -90), d), ((w, d, 180), w)):
            with s.turn(a, e, 0, q):
                s.wall("Brick soot", 0, dd, 0, h, [(1.0, 2.0, 1.1, 1.9, 0)] if q == 90 else [], off=(0, 0, 0))
                if q == 90:
                    F.window(s, 1.5, 1.1, 1.0, .8, "sash", 0, "Paint cream", 1.0, "office", .12, "1/1", "bare")
        s.box("Concrete", -.3, w + .3, -.45, d + .3, h, h + .16, ""); s.quad("Tar roof", (-.3, -.45, h + .165), (w + .3, -.45, h + .165), (w + .3, d + .3, h + .165), (-.3, d + .3, h + .165))
        s.tube("~black", [(.6, 2.4, h + .1), (.6, 2.4, h + 1.2)], .07, 8); s.lathe("~black", .6, 2.4, [(.14, h + 1.2), (0, h + 1.35)], 8)
    with s.turn(-306.5, 57.0, G):                               # the plate, flush with the ground
        s.box("Ironwork", -5.0, 5.0, -1.55, 1.55, -.05, .012, "b"); s.box("~black", -5.12, 5.12, -1.67, 1.67, -.05, .008, "b")
        with s.near(45):
            for i in range(1, 5):
                s.box("~black", -5 + i * 2 - .012, -5 + i * 2 + .012, -1.55, 1.55, .0, .016, "b")
        for q in (-1.95, 1.95):
            s.box("~yellow", -5.1, 5.1, q - .07, q + .07, 0, .17, "b")
        for x in (-5.3, 5.3):
            for q in (-2.0, 2.0):
                s.tube("~yellow", [(x, q, 0), (x, q, .95)], .055, 7, caps=True)
    with s.turn(-301.2, 62.6, G):                               # a pole that has been left up
        s.box("~grey", -.2, .2, -.2, .2, 0, 1.05, "b"); a = math.radians(78); s.tube("~white", [(0, -.25, .95), (0, -.25 - math.cos(a) * 5.4, .95 + math.sin(a) * 5.4)], .05, 6, caps=True)
        for t in (1.2, 2.6, 4.0, 5.1):
            s.tube("~red", [(0, -.25 - math.cos(a) * t, .95 + math.sin(a) * t), (0, -.25 - math.cos(a) * (t + .5), .95 + math.sin(a) * (t + .5))], .054, 6)
    s.flush("Weighbridge")
    light("area", (x0 + 1.6, y0 + .7, G + 2.3), kelvin(2800), 90, "night", 1.6, aim=(x0 + 1.6, y0 - 1.5, 0), size_y=.6, name="Hut light"); light("point", (x0 + 3.65, y0 - .35, G + 2.3), SODIUM_, 220, "night", .1, name="Hut lamp")


weighbridge()
FX = -299.25
fence([(FX, 28.4), (FX, 51.6)], seed=1, z=G, holes=(5,)); fence([(FX, 62.6), (FX, 117.8)], seed=2, z=G)


def yard_gates():
    """Mesh gates that slide: both stand open. The posts take the knocks."""
    s = West("ygates"); r = s.rng
    for y0, y1, out in ((52, 62, -1), (118, 128, -1)):
        for y in (y0 - .15, y1 + .15):
            s.box("~yellow", FX - .12, FX + .12, y - .12, y + .12, G, G + 2.9, "b"); s.box("~black", FX - .14, FX + .14, y - .14, y + .14, G + .9, G + 1.3, "")
        with s.turn(FX - .35, y0 - .2 - (y1 - y0) * .97, G, 90):   # rolled back behind the fence
            L = (y1 - y0) * .96
            for i in range(4):
                a, e = L * i / 4, L * (i + 1) / 4; s.add("#mesh", [(a, 0, .15), (e, 0, .15), (e, 0, 2.3), (a, 0, 2.3)], ((0, 1, 2, 3),)); s.tube("~steel", [(e, 0, .12), (e, 0, 2.32)], .028, 5)
            for z in (.12, 1.2, 2.32):
                s.tube("~steel", [(0, 0, z), (L, 0, z)], .028, 5)
            s.tube("~steel", [(0, 0, .12), (0, 0, 2.32)], .028, 5); s.wheel(.6, 0, .08, .08, .05, "Ironwork", 1, 8); s.wheel(L - .6, 0, .08, .08, .05, "Ironwork", 1, 8)
        s.box("~steel", FX - .37, FX - .33, y0 - 9.8, y1, G - .02, G + .014, "b")
    with s.turn(FX + .04, 63.9, G, 90):
        s.pic("visitors", 0, -.06, 1.3, 1.0); s.box("~steel", -.52, .52, -.055, -.03, 1.29, 1.92, "f")
    s.flush("Yard gates")


yard_gates()
with at(FX, 128.3, G, 90):
    s = West("nwall"); F.wall_strip(s, 24.4, 3.0, "Brick soot", y=0, glass_=True); s.pic("co", 12, -.012, 1.3, 9.0, .98, "#"); s.flush("Wall")
with at(-322.6, 28.0, G, 0):
    s = West("swall"); F.wall_strip(s, 23.2, 2.4, "Brick soot", y=0, glass_=True); s.pic("n4", 3, -.01, 1.2, .5); s.flush("Wall")

# boxes: a wall of them along the viaduct, more by the shed
for x, y, yaw, L, c, w, k, z in ((-341.6, 51.2, 90, 12.19, "blue", "orla", "code2", 0), (-341.5, 64.2, 91, 12.19, "orange", "kitti", "code1", 0), (-341.65, 57.0, 89.4, 12.19, "teal", "moyne", "code3", 1), (-338.6, 72.4, 0.8, 6.06, "burgundy", "kitti", "code1", 0),
                                 (-331.9, 72.9, -1.2, 6.06, "green", None, "code3", 0), (-338.4, 72.6, 181, 6.06, "grey", "moyne", "code3", 1), (-341.6, 47.9, 270, 6.06, "burgundy", "kitti", "code1", 1), (-302.3, 82.5, 90, 6.06, "blue", None, "code2", 0), (-302.3, 89.0, 268, 6.06, "orange", "kitti", "code1", 0)):
    container(x, y, G + z * 2.6, yaw, L, c, w, k)

floodmast(-300.6, 75.4, yaw=-52, heads=3, power=11500)          # over the empty yard
floodmast(-339.6, 30.2, yaw=140, heads=3, power=10500)
floodmast(-301.4, 114.6, yaw=-90, heads=2, power=10500)
floodmast(-303.0, 147.5, yaw=-30, heads=2, power=10500, lit=False)


def marks():
    """Paint on the ground, joints in it, drains."""
    s = West("marks"); r = s.rng; z = G + .012
    for i in range(9):                                          # bays on the dock's apron
        y = 79 + (i + .5) * 70 / 9
        for q in (-1.7, 1.7):
            s.quad("Road paint yellow", (-318.3, y + q - .05, z), (-309.5, y + q - .05, z), (-309.5, y + q + .05, z), (-318.3, y + q + .05, z), off=(0, 0, 0))
    def word(n, x, y, w, yaw):
        h = w / UV[n][5] * 2.2
        with s.turn(x, y, z, yaw):
            s.add("#" + n, [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, h, 0), (-w / 2, h, 0)], ((0, 1, 2, 3),))
    word("keep", -306, 121.6, 6.0, 90); word("keep", -312.5, 50.0, 5.5, 90)
    for y in (31.5, 44.0, 75.6):                                # iron gutters across the yard
        s.box("Drain iron", -338, -300.5, y - .12, y + .12, G - .05, G + .012, "b")
    with s.near(45):                                            # the forecourt was poured in bays
        for x in np.arange(-324.9, -299, 4.4):
            s.quad("Tar roof", (x - .012, .0, z - .008), (x + .012, .0, z - .008), (x + .012, 19.5, z - .008), (x - .012, 19.5, z - .008))
        for y in np.arange(4.3, 28, 4.6):
            s.quad("Tar roof", (-324.9, y - .012, z - .008), (-299, y - .012, z - .008), (-299, y + .012, z - .008), (-324.9, y + .012, z - .008))
    for a in (-331, -313):
        s.quad("Road paint", (a - .05, 32, z), (a + .05, 32, z), (a + .05, 43, z), (a - .05, 43, z), off=(0, 0, 0))
    for x0, x1 in ((-309.5, -300.2), (-323.6, -315.5)):          # tar put over the pavement where cars cross it
        s.box("Tar roof", x0, x1, -3.9, -.02, G - .02, G + .014, "b")
    for y0, y1 in ((4.0, 15.5), (52, 62), (118, 128)):
        s.box("Tar roof", -298.68, -295.9, y0, y1, G - .02, G + .014, "b")
    s.flush("Marks")


marks()


def clutter():
    s = West("clutter"); r = s.rng
    # the open arch: tyres, drums, a bench under a lamp. Arch 4 stands at y 33..43
    with s.turn(VX, 33.0, G, 90):
        for i in range(5):
            tyre(s, 2.0 + .75 * (i % 3), 4.6 + .4 * (i // 3), .21 * (i % 2), .36)
        for x, y, c in ((7.9, 3.0, "blue"), (8.3, 3.7, "olive"), (7.7, 4.4, "orange")):
            s.lathe("~" + c, x, y, [(.28, 0), (.29, .3), (.285, .32), (.29, .6), (.28, .88), (.25, .87), (0, .86)], 12)
        s.box("Old timber", 3.2, 6.6, 5.3, 5.95, .84, .92, "")
        for x in (3.3, 6.4):
            s.box("Old timber", x, x + .12, 5.35, 5.45, 0, .84, "b"); s.box("Old timber", x, x + .12, 5.8, 5.9, 0, .84, "b")
        with s.near(45):
            for i in range(9):
                x = 3.4 + i * .34; s.box("~" + r.choice(("red", "grey", "steel", "teal", "black")), x, x + r.uniform(.1, .28), 5.45, 5.7, .92, .92 + r.uniform(.06, .3), "b")
        reeded(s, 5.0, 3.6, 4.1, 1.5, "warm"); s.tube("~black", [(4.4, 3.6, 4.17), (4.4, 3.6, 4.9)], .008, 3); s.tube("~black", [(5.6, 3.6, 4.17), (5.6, 3.6, 4.9)], .008, 3)
    # signal at the end of the line, over the bridge
    with s.turn(VX - .1, 1.6, G, 180):
        s.tube("~steel", [(-.3, .0, W.DECK + 1.0), (-.3, 0, W.DECK + 5.2)], .07, 6); s.box("~black", -.52, -.08, -.18, .06, W.DECK + 3.9, W.DECK + 5.1, ""); s.disc("*red", -.3, -.20, W.DECK + 4.75, .11, .02); s.disc("=face", -.3, -.20, W.DECK + 4.25, .11, .02)
    # north boundary of the lot
    s.flush("Yard clutter")
    light("area", (VX - 3.6, 38.0, G + 4.0), kelvin(2700), 260, "night", .3, aim=(VX - 3.6, 38.0, 0), size_y=1.5, name="Arch light")


clutter()
thing("hatch", VX - 2.4, 37.2, G, 92, (.050, .075, .055))
with at(-341.9, 43.6, G, 90):
    S.pallets(6, 2)
with at(-341.8, 30.6, G, 80):
    S.dumpster("green", .6)
with at(-324.6, 77.6, G, 0):
    S.pallets(4, 1)
with at(-327.2, 78.0, G, 4):
    S.crates(5, 2)
with at(-301.2, 100.5, G, -88):
    S.skip("orange", True)
for i, (a, c) in enumerate((((-300.3, 31.0), True), ((-300.3, 77.5), False), ((-300.3, 109.5), False), ((-300.6, 151.0), True))):
    with at(*a, G, 90):
        S.utility_pole(c)
ps = [S.pole_ends(-300.3, y, G, 90) for y in (31.0, 77.5, 109.5)] + [S.pole_ends(-300.6, 151.0, G, 90)]
for p, q in zip(ps, ps[1:]):
    for a, e in list(zip(p, q))[:5]:
        S.cables([a, e], .02)
for k, x, y in (("cone", -302.2, 50.6), ("cone", -302.6, 63.2), ("cone", -309.8, 69.8), ("barrel", -336.9, 45.0), ("barrel", -336.4, 45.9), ("cone", -326.5, 76.0), ("crate", -321.0, 76.2), ("crate", -320.3, 77.2), ("sign", -304.8, 17.6), ("cone", -323.7, 27.2), ("bin", -302.0, 66.2)):
    loose(k, x, y)
weeds([(FX + .25 + rng.uniform(-.1, .12), rng.uniform(29, 51)) for _ in range(16)] + [(FX + .2 + rng.uniform(-.1, .12), rng.uniform(63.5, 117)) for _ in range(30)] + [(-343.1 + rng.uniform(0, .4), rng.uniform(4, 78)) for _ in range(16)] + [(rng.uniform(-342, -322), 150 + rng.uniform(0, 2.5)) for _ in range(20)]
      + [(rng.uniform(-346, -345), rng.uniform(-4.5, -.8)) for _ in range(4)] + [(-302 + rng.uniform(-1, 1), rng.uniform(92, 98)) for _ in range(6)], 3)
sound("depot_pump", (CX, CY, 4), "loop_dying_lamp", .5); sound("depot_shop", (-314, 19, 1.5), "loop_fridge", .8); sound("depot_dock", (-319, 113, 4), "loop_gutter", .7); sound("depot_sea", (-348, -30, 0), "loop_harbour", .8)
spot("pumps", (-303.5, 9.8, G), (-314, 17, 2)); spot("yard", (-304, 57, G), (-330, 60, 3)); spot("dock", (-318, 77, G), (-321, 110, 3))

shot("sta_road", (-287.5, -9.5, 1.3), (-312, 12, 3.0), 24)
shot("sta_pave", (-297.2, 21.5, 1.76), (-314, 11, 2.2), 24)
shot("sta_in", (-316.0, 3.0, 1.76), (-313.0, 21, 1.9), 26)
shot("pump", (-309.6, 5.6, 1.76), (-312.6, 7.6, 1.2), 28)
shot("dockend", (-315.5, 152, 1.76), (-321, 120, 2.6), 24)
shot("hut", (-303.6, 59.2, 1.76), (-306.2, 65.5, 1.5), 24)
shot("tires", (-327.0, -3.0, 1.76), (-336, 4, 2.2), 24)
shot("arch", (-337.0, 38.5, 1.76), (-346, 37, 1.8), 22)
shot("boxes", (-333, 62, 1.76), (-341, 54, 2.4), 22)
shot("gatewalk", (-297.0, 62.8, 1.76), (-300, 48, 1.6), 24)
shot("west", (-292, -16.5, 1.3), (-352, -13, 5.0), 24)
shot("west2", (-318, -11, 1.3), (-348, -13.5, 3.2), 24)
shot("yard_in", (-300.5, 57, 1.3), (-335, 60, 4.0), 22)
shot("yard_out", (-333, 40, 1.5), (-300, 62, 3.0), 22)
shot("dock", (-309, 77.5, 1.76), (-321, 104, 3.0), 24)
shot("dock2", (-313.5, 100, 1.76), (-322, 107, 2.8), 24)
shot("cannery", (-291.5, 70, 1.3), (-312, 116, 5), 24)
shot("cannery_s", (-288.5, 140, 1.3), (-303, 60, 5), 24)
shot("quay", (-300, -25.8, 1.76), (-348, -36, 5), 24)
shot("above", (-262, -30, 60), (-325, 62, 0), 22)
shot("top", (-325, 70, 150), (-325, 74, 0), 24)
settle({**W.CARS, **W.KITS, "Paint cream": "Stucco cream", "Slate": "Corrugated", "Road paint yellow": "Road paint yellow", "Amber lens": "Red lens", "Street cold tube": "Street sodium", "Coal": "Ballast", "Brick common": "Brick red", "Body paint (0.16, 0.035, 0.022)": "Body paint (0.05, 0.075, 0.055)"}, {**W.THIN, "Street rail": 90})
tally()
import _lamps; _lamps.night()
finish()
