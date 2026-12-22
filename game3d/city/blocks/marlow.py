"""Theatre Row. The approved theatre stands here already and the game draws it: its front, and the hollow row of house fronts west of it. This file builds what
belongs behind and beside: the auditorium's brick flank on the Passage, the stage house with its painted wall, the scene dock and its yard, the alley and where it comes
out, the rest of Harbour Street to the wedge corner, all of Station Road and the Lantern Street end. Lower, darker and quieter than the theatre."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _row_help import *  # noqa: E402,F401,F403
from _row_help import F, S, shops  # noqa: E402

b = block("marlow")
harbour, passage, lantern, station = (fronts(n)[0] for n in ("harbour", "passage", "lantern", "station"))
conc, paving = yard_concrete(), bpy.data.materials["Paving"]
ground_materials()
setts = bpy.data.materials["Street setts"]
A = Vector((-52.55, 0.0))
U = (Vector((-4.899, 53.3)) - A).normalized()              # up Station Road
N = Vector((U.y, -U.x))                                    # into the block
LS = 71.49


def st(t, d=0.0):
    """A place by Station Road: t metres up from the wedge, d into the block."""
    p = A + U * t + N * d
    return p.x, p.y


# ---------------------------------------------------------------- the ground
g0, g1 = 48.5, 51.9                                        # where the alley comes out on Station Road
i0, i1 = st(g0, (7.22) / N.x), st(g1, 4.96 / N.x)          # its two sides, where they reach the alley
floor([(-33.6, 0), (EDGE + 0.04, 0), (EDGE + 0.04, 0.72), (-33.6, 0.72)], paving, G, "Lot walk")
floor([(-52.55, 0), (-33.6, 0), (-33.6, 0.72), (EDGE + 0.04, 0.72), (-12.99, 29.7), st(g0)], conc, G, "Lot west")
floor([(-12.99, 0), (-8.3, 0), (-8.3, 13.0), (-9.2, 13.0), (-9.2, 34.26), (-12.99, 34.26), st(g1), st(g0), (-12.99, 29.7)], setts, G, "Alley setts")
floor([(-8.3, 0), (8.4, 0), (8.4, 0.72), (-8.3, 0.72)], paving, G, "Theatre walk")
floor([(-8.3, 0.72), (8.4, 0.72), (8.4, 13.0), (-8.3, 13.0)], conc, 0.10, "Under the foyer")
floor([(-9.2, 13), (8.4, 13), (8.4, 53.3), (-4.899, 53.3), st(g1), (-12.99, 34.26), (-9.2, 34.26)], conc, G, "Lot north")

# ---------------------------------------------------------------- the west row's body
ROOF, TOP = 12.36, 12.93
RX0, RX1, RY = -33.6, -12.99, 9.6
s = F.Soup("west row body")
with s.turn(0, 0, G):
    infill(s, RX0, RX1, 1.5, RY, ROOF, TOP)
    with s.turn(RX1, RY, 0, 180):
        plain_back(s, RX1 - RX0, TOP, 5, "Brick common", 3, skip=((0, 7.3),), doors=((10.2, "steel"), (17.6, "plank")), blind=(9, 14), lit=0.2, first=0)
    with s.turn(RX1, 0.66, 0, 90):                         # the end of the row, down the side of the alley
        L = RY - 0.66
        hs = [(3.2, 4.1, 5.0, 6.6, 0), (6.4, 7.0, 8.4, 9.5, 0), (3.3, 4.1, 8.3, 9.9, 0)]
        s.wall("Brick common", 0, L, 0, TOP, hs)
        for x0, x1, z0, z1, _ in hs:
            s.reveal("Brick common", F._outline(x0, x1, z0, z1), 0, 0.14)
            F.window(s, (x0 + x1) / 2, z0, x1 - x0, z1 - z0, "sash", 0, "Paint cream", z0 < 6, "stair", 0.14, "2/2")
            F._sill(s, (x0 + x1) / 2, z0, x1 - x0, "Dressed stone", 0.05, 0.08, ends=0.05); F._lintel(s, (x0 + x1) / 2, z1, x1 - x0)
        s.box("Brick common", 0, 0.05, 0, 0.08, 0, TOP, "tb")
        for k in range(21):
            w = 0.42 if k % 2 else 0.28
            s.block("Dressed stone", -0.02, w, -0.025, 0.06, 0.05 + k * 0.6, 0.05 + k * 0.6 + 0.56, 0.012, "k")
        s.box("Dressed stone", -0.3, L, -0.06, 0.10, TOP, TOP + 0.08, "b")
        s.prism("Dressed stone", [(0, 11.95), (0, TOP), (-0.32, TOP), (-0.32, TOP - 0.35), (-0.14, TOP - 0.62)], -0.03, 0.07)
        F.downpipe(s, 2.3, 0, 12.0, 0); F.aircon(s, 5.4, 4.6, 0, "wall")
    # west party wall, above its lower neighbour
    with s.turn(RX0, RY, 0, -90):
        s.wall("Brick common", 0, RY - 0.74, 0, TOP, [])
    F.chimney(s, -28.0, 5.2, ROOF, 2.0, 1.5, 0.6, 5); F.chimney(s, -20.6, 8.6, ROOF, 1.8, 1.1, 0.6, 3); F.chimney(s, -15.0, 5.0, ROOF, 1.7, 0.9, 0.6, 2)
    F.penthouse(s, -23.8, 5.6, ROOF, 2.6, 3.2, 2.4, "Brick common", kind="slope"); F.skylight(s, -17.6, 6.0, ROOF, 1.9, 1.2, False)
    F.vents(s, -31.4, 4.0, ROOF, 3, 1.2); F.vents(s, -14.6, 7.8, ROOF, 2, 0.7); F.aerial(s, -28.4, 5.2, ROOF + 2.0, 2.2); F.aerial(s, -20.2, 8.6, ROOF + 1.8, 1.7)
s.flush("West row body")

# ---------------------------------------------------------------- the theatre behind its front: foyer, auditorium, stage
E0, E1 = -9.2, 8.36                                        # the auditorium's flanks
FY, AY, SY = 1.30, 13.0, 33.6
SYN, SW = 40.2, -7.6                                       # the stage house's back, and its west wall
FT, AT, ST = 7.75, 11.7, 17.6                              # how high each stands
q = F.Soup("theatre")
wall = "Brick soot"


def pier_run(L, top, xs, z=0.0, m=wall, head=0.0):
    """Piers with a stone offset, and arched heads of brick between them."""
    for x in xs:
        q.box(m, x - 0.34, x + 0.34, -0.13, 0, z, top - 1.35, "tb")
        q.prism("Dressed stone", [(0, top - 1.36), (-0.15, top - 1.36), (-0.15, top - 1.30), (0, top - 1.08)], x - 0.36, x + 0.36, "x", ends=2)
        q.box("Dressed stone", x - 0.38, x + 0.38, -0.17, 0, z, z + 0.62, "b")


def corbel(path, top, m=wall):
    q.sweep(m, path, [(0, top - 0.78), (0.03, top - 0.78), (0.03, top - 0.66), (0.07, top - 0.66), (0.07, top - 0.50), (0.12, top - 0.50), (0.12, top)], caps=False)
    with q.near(70):
        for x, y, yaw in F._walk(path, 0.27, 0.12):
            with q.turn(x, y, 0, yaw):
                q.box(m, -0.06, 0.06, -0.075, -0.02, top - 0.94, top - 0.78, "kt")
    q.sweep("Dressed stone", path, [(0.17, top), (0.17, top + 0.06), (-0.12, top + 0.12), (-0.34, top + 0.06), (-0.34, top)], caps=False)


def exit_doors(x, n=2, step=0.0):
    """A pair of steel exit doors in a brick arch, 1.7 wide: only from inside."""
    q.reveal(wall, F._outline(x - 0.85, x + 0.85, 0, 2.35), 0, 0.22, bottom=False)
    F.door(q, x, 1.7, 2.35, 0, "steel", "Paint colour", "Paint dark", 0.2, 0, False, step)
    q.box("Dressed stone", x - 1.05, x + 1.05, -0.03, 0.0, 2.35, 2.62, "k")


with q.turn(0, 0, G):
    # the Passage flank, walked north from the front
    P = [(E1, FY), (E1, SYN)]
    with q.turn(E1, FY, 0, 90):
        L1, L2, L3 = AY - FY, SY - FY, SYN - FY
        dl, d2, d3 = 9.2, 17.35, 27.05                     # exit doors
        ex = lambda x: (x - 0.85, x + 0.85, 0, 2.35, 0)
        hi = [(x - 0.42, x + 0.42, 4.75, 6.05, 0) for x in (2.1, 5.2, 8.3)]
        q.wall(wall, 0, L1, 0, FT, [ex(dl)] + hi)
        for h in hi:
            q.reveal(wall, F._outline(*h[:4]), 0, 0.14); F.window(q, (h[0] + h[1]) / 2, h[2], 0.84, 1.3, "steel", 0, "Paint dark", h[0] > 7, "stair", 0.14)
            F._sill(q, (h[0] + h[1]) / 2, h[2], 0.84, "Dressed stone", 0.05, 0.08, ends=0.05); F._lintel(q, (h[0] + h[1]) / 2, h[3], 0.84)
        q.wall(wall, L1, L2, 0, AT, [ex(d2), ex(d3)])
        q.wall(wall, L2, L3, 0, ST, [(L2 + 2.6, L2 + 4.0, 11.6, 13.4, 0)])
        for x in (dl, d2, d3):
            exit_doors(x)
        px = [L1 + 0.42 + i * 4.09 for i in range(5)] + [L2 - 0.36]
        pier_run(L2, AT, px)
        for a, e in zip(px, px[1:]):                       # a blind arch in every bay, one brick deep
            m_ = (a + e) / 2; r_ = (e - a) / 2 - 0.34
            z_ = AT - 1.6
            o = F._over(m_ - r_, m_ + r_, z_, 0.62)
            q.arch(wall, o, 0.34, -0.10, 0.0)
            with q.near(60):
                q.block("Dressed stone", m_ - 0.12, m_ + 0.12, -0.13, 0, z_ - 0.02, z_ + 0.44, 0.015)
        for x in (L2 + 0.4, L3 - 0.36):
            q.box(wall, x - 0.34, x + 0.34, -0.13, 0, 0, ST - 1.4, "tb"); q.box("Dressed stone", x - 0.38, x + 0.38, -0.17, 0, 0, 0.62, "b")
        F.downpipe(q, 0.35, 0, FT - 0.6, 0); F.downpipe(q, L1 - 0.32, 0, FT - 0.5, 0); F.downpipe(q, px[2] + 0.55, 0, AT - 1.7, 0); F.downpipe(q, L2 - 0.95, 0, AT - 1.7, 0); F.downpipe(q, L3 - 1.0, 0, ST - 1.0, 0)
        # louvres high in the stage wall
        q.reveal("Dressed stone", F._outline(L2 + 2.6, L2 + 4.0, 11.6, 13.4), 0, 0.12)
        q.box("Paint dark", L2 + 2.6, L2 + 4.0, 0.12, 0.14, 11.6, 13.4, "k")
        for i in range(9):
            q.prism("Zinc", [(0.02, 11.66 + i * 0.195), (0.12, 11.78 + i * 0.195), (0.12, 11.80 + i * 0.195)], L2 + 2.62, L2 + 3.98, "x")
        # iron plates that tie the walls to the roof trusses
        for x in [L1 + 2.46 + i * 4.09 for i in range(5)]:
            with q.near(80):
                q.tube("Ironwork", [(x - 0.28, -0.03, 9.02), (x + 0.28, -0.03, 9.58)], 0.03, 4, caps=True); q.tube("Ironwork", [(x + 0.28, -0.03, 9.02), (x - 0.28, -0.03, 9.58)], 0.03, 4, caps=True)
    corbel([(E1, FY + 0.02), (E1, AY)], FT + 0.28); corbel([(E1, AY), (E1, SY)], AT + 0.3); corbel([(E1, SY), (E1, SYN), (SW, SYN), (SW, SY)], ST + 0.35)
    # the alley flank
    with q.turn(-8.3, AY, 0, -90):
        q.wall(wall, 0, AY - 2.95, 0, FT, [(3.0, 4.1, 0, 2.25, 0), (6.1, 6.8, 4.6, 5.8, 0)])
        q.reveal(wall, F._outline(3.0, 4.1, 0, 2.25), 0, 0.2, bottom=False); F.door(q, 3.55, 1.1, 2.25, 0, "steel", "Paint dark", "Paint dark", 0.18, 0, False, 0.12); F._lintel(q, 3.55, 2.25, 1.1)
        q.reveal(wall, F._outline(6.1, 6.8, 4.6, 5.8), 0, 0.14); F.window(q, 6.45, 4.6, 0.7, 1.2, "steel", 0, "Paint dark", True, "stair", 0.14); F._sill(q, 6.45, 4.6, 0.7, "Dressed stone", 0.05, 0.08, ends=0.05)
        F.downpipe(q, 1.2, 0, FT - 0.5, 0)
    with q.turn(E0, SY, 0, -90):
        L = SY - AY
        q.wall(wall, 0, L, 4.2, AT, [])
        q.wall("Stucco cream", 0, L, 0, 4.2, [(3.1, 4.8, 0, 2.35, 0), (11.0, 12.0, 0, 2.2, 0)])
        q.box("Dressed stone", 0, L, -0.05, 0, 4.16, 4.30, "k")
        q.reveal("Stucco cream", F._outline(3.1, 4.8, 0, 2.35), 0, 0.2, bottom=False); F.door(q, 3.95, 1.7, 2.35, 0, "steel", "Paint colour", "Paint dark", 0.18, 0, False, 0.0)
        q.reveal("Stucco cream", F._outline(11.0, 12.0, 0, 2.2), 0, 0.2, bottom=False); F.door(q, 11.5, 1.0, 2.2, 0, "steel", "Paint dark", "Paint dark", 0.18, 0, False, 0.12)
        for x in (1.4, 8.6, 15.6):
            F.downpipe(q, x, 0, AT - 0.6, 0)
        F.fire_escape(q, 17.2, 4.9, 2, 4.2)
        F.aircon(q, 6.6, 3.1, 0, "wall")
    corbel([(E0, SY), (E0, AY)], AT + 0.3)
    with q.turn(E0, AY, 0, 0):                             # where the auditorium steps out past the foyer
        q.wall(wall, 0, 0.9, 0, AT, [])
    q.add(wall, [(-8.3, AY, FT), (E1, AY, FT), (E1, AY, AT), (-8.3, AY, AT)], [(0, 1, 2, 3)])
    q.box("Dressed stone", E0 - 0.1, E1 + 0.1, AY - 0.1, AY + 0.3, AT + 0.3, AT + 0.4, "")
    q.box(wall, E0, E1, AY, AY + 0.24, AT - 0.1, AT + 0.3, "")
    # stage house: the wall over the auditorium's roof, the west wall, the back with its great dock doors
    with q.turn(E0, SY, 0, 0):
        q.wall(wall, SW - E0, E1 - E0, AT - 0.1, ST, [])
    with q.turn(SW, SYN, 0, -90):
        q.wall(wall, 0, SYN - SY, 0, ST, [(2.4, 3.3, 9.2, 10.8, 0)])
        q.reveal(wall, F._outline(2.4, 3.3, 9.2, 10.8), 0, 0.14); F.window(q, 2.85, 9.2, 0.9, 1.6, "steel", 0, "Paint dark", 0, "stair", 0.14)
        for x in (0.36, SYN - SY - 0.36):
            q.box(wall, x - 0.34, x + 0.34, -0.13, 0, 0, ST - 1.4, "tb")
        F.downpipe(q, 1.2, 0, ST - 1.0, 0)
    with q.turn(E1, SYN, 0, 180):
        W = E1 - SW
        dk = (6.2, 9.4, 0.0, 5.4, 0)
        q.wall(wall, 0, W, 0, ST, [dk, (2.3, 3.3, 0, 2.2, 0), (12.6, 13.5, 1.5, 2.9, 0)])
        q.reveal("Dressed stone", F._outline(6.2, 9.4, 0, 5.4), 0, 0.3, bottom=False)
        F.door(q, 7.8, 3.2, 5.4, 0, "loading", "Old timber", "Paint dark", 0.24, 0, False, 0.0)
        q.box("Ironwork", 5.9, 9.7, -0.04, 0.0, 5.4, 5.72, "k")
        q.box("Granite", 5.9, 9.7, -0.5, 0.1, 0, 0.09, "b")
        q.reveal(wall, F._outline(2.3, 3.3, 0, 2.2), 0, 0.2, bottom=False); F.door(q, 2.8, 1.0, 2.2, 0, "steel", "Paint colour", "Paint dark", 0.18, 0, False, 0.12); F._lintel(q, 2.8, 2.2, 1.0)
        q.reveal(wall, F._outline(12.6, 13.5, 1.5, 2.9), 0, 0.14); F.window(q, 13.05, 1.5, 0.9, 1.4, "steel", 0, "Paint dark", 0, "office", 0.14); F._sill(q, 13.05, 1.5, 0.9, "Dressed stone", 0.05, 0.08, ends=0.05); F._lintel(q, 13.05, 2.9, 0.9)
        for x in (0.36, W - 0.36):
            q.box(wall, x - 0.34, x + 0.34, -0.13, 0, 0, ST - 1.4, "tb")
        F.downpipe(q, 1.25, 0, ST - 1.0, 0); F.downpipe(q, W - 1.2, 0, ST - 1.0, 0, bend=-0.3)
        # hoist beam over the dock, and a cat ladder to the roof
        q.box("Ironwork", 7.7, 7.9, -1.5, 0.1, 6.55, 6.85, ""); q.tube("Ironwork", [(7.8, -1.25, 6.55), (7.8, -1.25, 5.9)], 0.012, 4); q.lathe("Ironwork", 7.8, -1.25, [(0, 5.62), (0.09, 5.68), (0.1, 5.82), (0, 5.92)], 7)
        lx = 14.55
        for x in (lx - 0.24, lx + 0.24):
            q.box("Ironwork", x - 0.025, x + 0.025, -0.24, -0.19, 2.6, ST + 1.2, "")
        for k in range(int((ST - 1.8) / 0.33)):
            with q.near(70):
                q.tube("Ironwork", [(lx - 0.24, -0.215, 2.75 + k * 0.33), (lx + 0.24, -0.215, 2.75 + k * 0.33)], 0.011, 4)
        for z in (4, 7, 10, 13, 16):
            for x in (lx - 0.24, lx + 0.24):
                q.box("Ironwork", x - 0.02, x + 0.02, -0.2, 0, z, z + 0.05, "b")
    # roofs
    for x0, x1, y0, y1, z in ((-8.3, E1, 1.9, AY, FT - 0.1), (E0, E1, AY, SY, AT - 0.1), (SW, E1, SY, SYN, ST - 0.1)):
        q.add("Tar roof", [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], off=(x0, y0, 0))
        with q.turn(0, 0, 0):                              # the inside faces of the parapets
            t_ = z + 0.45
            q.sweep(wall, [(x1 - 0.3, y0), (x1 - 0.3, y1)], [(0, t_), (0, z)], caps=False); q.sweep(wall, [(x0 + 0.3, y1), (x0 + 0.3, y0)], [(0, t_), (0, z)], caps=False)
    q.add(wall, [(-8.3, 2.9, 4.4), (-8.3, 1.9, 4.4), (E1, 1.9, 4.4), (E1, 1.9, FT + 0.2), (-8.3, 1.9, FT + 0.2)], [(1, 2, 3, 4)])
    zR = AT - 0.1
    F.aircon(q, 3.0, zR, 17.0, "roof"); F.aircon(q, -4.4, zR, 24.4, "roof"); F.vents(q, 0.0, 21.0, zR, 4, 4.5); F.skylight(q, -3.0, 15.6, zR, 2.0, 1.2, False)
    q.box("Zinc", -1.0, 0.0, 17.2, 31.4, zR + 0.3, zR + 0.95, "")   # the duct that blows warm air over the stalls
    for y in (18, 22, 26, 30.4):
        q.box("Ironwork", -0.9, -0.1, y, y + 0.08, zR, zR + 0.3, "b")
    q.box("Zinc", -1.3, 0.3, 31.2, 32.8, zR, zR + 1.7, "b")
    zS = ST - 0.1                                          # over the stage: a lantern that falls open if the scenery burns
    q.box(wall, -2.2, 2.8, 35.2, 38.6, zS, zS + 0.8, "tb")
    q.prism("Zinc", [(35.0, zS + 0.8), (38.8, zS + 0.8), (36.9, zS + 2.0)], -2.4, 3.0, "x", ends=2)
    F.vents(q, 5.4, 37.0, zS, 2, 0.8)
q.flush("Theatre body")

ghost = mat("Marlow wall sign", image=ROOT / "art/city_marlow.png", color=(0.52, 0.50, 0.46), rough=0.75, cutout=True, dirt=0.25, stain=0.3, stain_scale=0.7)


def picture(x0, x1, z, m, y=-0.012, name="Painted wall"):
    h = (x1 - x0) / 2
    o = lib.mesh([(x0, y, z), (x1, y, z), (x1, y, z + h), (x0, y, z + h)], [(0, 1, 2, 3)], m, name)
    lay = o.data.uv_layers.new(name="Tile")
    for l, uv in zip(lay.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l.uv = uv
    o["own"] = True
    return o


with at(E1, SYN, G, 180):                                  # read from Lantern Street, over the roofs
    picture(2.3, 13.3, 10.6, ghost)
    s = F.Soup("sign lamps")
    for x in (4.4, 7.8, 11.2):
        s.tube("Ironwork", [(x, 0, 16.55), (x, -0.75, 16.75), (x, -0.95, 16.5)], 0.018, 5); s.lathe("Shop paint green" if "Shop paint green" in F.BOOK else "Verdigris", x, -0.95, [(0.20, 16.36), (0.12, 16.46), (0.04, 16.54), (0, 16.55)], 10)
    s.flush("Sign lamps")
    for x in (4.4, 11.2):                                  # the middle one has gone
        light("spot", (x, -0.95, 16.36), kelvin(2600), 1500, "night", 0.06, aim=(x + (0.6 if x < 7 else -0.6), 0.0, 12.0), angle=110, blend=1.0, name="Sign lamp")

# ---------------------------------------------------------------- lamps and paper on the Passage flank
with at(E1, FY, G, 90):
    for x, w in ((9.2, 260), (27.05, 240)):
        lamp_wall(x, 2.98, w, out=0.38)
    tube_light(17.35, 2.80, 0.9, 70)
    with at(3.4, 0, 0):
        shops.poster_board(None, 2.6, 1.7, 0.85, 3)
    with at(13.9, 0, 0):
        shops.flyposter_patch(2.2, 1.7, 0.5, 4)

# ---------------------------------------------------------------- the workshop and the block between the alley and the yard
w_ = F.Soup("workshop")
WX = -19.9
with w_.turn(0, 0, G):
    with w_.turn(-12.99, 9.6, 0, 90):                      # its alley side
        hs = [(1.0, 2.4, 1.3, 2.7, 0), (3.4, 6.2, 0, 2.9, 0), (7.4, 8.8, 1.3, 2.7, 0)]
        w_.wall("Brick red", 0, 9.4, 0, 6.0, hs)
        for h in hs:
            w_.reveal("Brick red", F._outline(*h[:4]), 0, 0.16, bottom=h[2] > 0)
            if h[2] > 0:
                F.window(w_, (h[0] + h[1]) / 2, h[2], 1.4, 1.4, "steel", 0, "Paint dark", 0, "office", 0.16); F._sill(w_, (h[0] + h[1]) / 2, h[2], 1.4, "Dressed stone", 0.05, 0.1, ends=0.05); F._lintel(w_, (h[0] + h[1]) / 2, h[3], 1.4)
        F.door(w_, 4.8, 2.8, 2.9, 0, "roller", "Zinc", "Paint dark", 0.2, 0, False, 0); F._lintel(w_, 4.8, 2.9, 2.8)
        F.downpipe(w_, 0.4, 0, 5.6, 0); F.downpipe(w_, 6.8, 0, 5.6, 0)
    with w_.turn(WX, 19.0, 0, -90):                        # and the yard side
        hs = [(1.6, 3.0, 1.3, 2.7, 0), (5.2, 6.2, 0, 2.2, 0)]
        w_.wall("Brick red", 0, 9.4, 0, 6.0, hs)
        w_.reveal("Brick red", F._outline(1.6, 3.0, 1.3, 2.7), 0, 0.16); F.window(w_, 2.3, 1.3, 1.4, 1.4, "steel", 0, "Paint dark", True, "office", 0.16); F._sill(w_, 2.3, 1.3, 1.4, "Dressed stone", 0.05, 0.1, ends=0.05); F._lintel(w_, 2.3, 2.7, 1.4)
        w_.reveal("Brick red", F._outline(5.2, 6.2, 0, 2.2), 0, 0.2, bottom=False); F.door(w_, 5.7, 1.0, 2.2, 0, "plank", "Old timber", "Paint dark", 0.18, 0, False, 0.12); F._lintel(w_, 5.7, 2.2, 1.0)
    infill(w_, WX, -12.99, 9.6, 19.0, 5.45, 6.0, "Brick red")
    F.skylight(w_, -16.4, 12.6, 5.45, 3.4, 1.6, True); F.skylight(w_, -16.4, 16.2, 5.45, 3.4, 1.6, False); F.vents(w_, -14.4, 14.4, 5.45, 2, 0.6)
    # the tall one: five-sided, filling what Station Road's houses leave
    r0, r1 = st(g0 - 0.02, 9.5), st(41.4, 9.5)
    r1 = (WX, r0[1] + (WX - r0[0]) * U.y / U.x)            # along the backs of Station Road, as far as its own west wall
    H2 = 12.0
    for (a, c_), nm, wins in ((((-12.99, 19.0), (-12.99, 29.68)), "alley", 3), (((WX, r1[1]), (WX, 19.0)), "yard", 1)):
        L = math.dist(a, c_)
        with w_.turn(a[0], a[1], 0, math.degrees(math.atan2(c_[1] - a[1], c_[0] - a[0]))):
            plain_back(w_, L, H2, 7 if nm == "alley" else 8, "Brick common", 3, doors=((2.4, "steel"),) if nm == "alley" else (), lit=0.25, first=0)
    with w_.turn(WX, 19.0, 0, 0):
        w_.wall("Brick common", 0, -12.99 - WX, 5.4, H2, [])
    with w_.turn(-12.99, 29.68, 0, 90 + 48.2):
        w_.wall("Brick common", 0, math.dist((-12.99, 29.68), r0), 0, H2, [])
    with w_.turn(r0[0], r0[1], 0, 228.2):
        w_.wall("Brick common", 0, math.dist(r0, r1), 0, H2, [])
    pts = [(-12.99, 19.0), (-12.99, 29.68), r0, r1, (WX, 19.0)]
    for t_ in F._tess(pts):
        w_.add("Tar roof", [(*pts[i], H2 - 0.45) for i in t_], [(0, 1, 2, -1)])
    w_.sweep("Brick common", pts, [(-0.28, H2), (-0.28, H2 - 0.45)], closed=True, caps=False)
    w_.sweep("Dressed stone", pts, [(-0.32, H2), (0.04, H2), (0.04, H2 + 0.07), (-0.32, H2 + 0.07), (-0.32, H2)], closed=True, caps=False)
    F.chimney(w_, -17.4, 20.0, H2 - 0.45, 1.8, 1.1, 0.6, 3); F.penthouse(w_, -15.6, 23.2, H2 - 0.45, 2.4, 3.0, 2.4, "Brick common", kind="slope")
w_.flush("Workshop")


# ---------------------------------------------------------------- the houses
def house(f, at_, w, d, floors, style, seed, deal_=None, **kw):
    with f.at(at_):
        e = F.building(w, d, floors, style, seed, **kw)
        if deal_:
            deal(e, deal_)
    return e


SHUT, DOWN, OPEN = "closed", "shuttered", "open"
WA, WB = 19.0, 15.0                                        # the wedge: up Station Road, along Harbour Street
with station.at(LS - WA):
    wedge = F.corner_building(WA, WB, 48.2, 3, "italianate", 71, cut=2.4, round_=True, depth=11, ground="shops", side_ground="shops", ends=(10.6, 10.6), back=True, wall="Brick red", oriel=0, balcony=0, fire=0, lit=0.2)
    deal(wedge, [("chemist", SHUT, dict(seed=1)), ("hardware", DOWN, dict(seed=2)), ("tailor", SHUT, dict(seed=1)), ("cafe", SHUT, dict(seed=2, awning="green folded")), ("travel agent", SHUT, dict(seed=1)), ("empty shop", "empty", dict(seed=1)), ("barber", DOWN, dict(seed=2)), ("bookshop", SHUT, dict(seed=1))])
thin = house(harbour, WB, RX0 - (-52.55 + WB), 9.6, 3, "stucco", 72, [("locksmith", SHUT, dict(seed=1))], ground="shops", left=10.6, right=12.9, wall="Stucco cream", balcony=0, shutters=0.5, lit=0.25)
s1 = house(station, LS - 26.5, 7.5, 6.8, 3, "tenement", 73, [("pawnbroker", SHUT, dict(seed=2)), ("corner grocery", DOWN, dict(seed=1))], ground="shops", left=True, right=10.6, wall="Brick common", oriel=0, fire=0, lit=0.3)
s2 = house(station, LS - 39.0, 9.1, 9.5, 4, "italianate", 74, [("cafe", OPEN, dict(seed=1, sign="painted")), ("florist", SHUT, dict(seed=2))], ground="shops", left=10.6, right=True, wall="Brick soot", oriel=0, balcony=0, fire=0, lit=0.25)
s3 = house(station, LS - g0, 9.5, 9.5, 3, "commercial", 75, [("bank branch", SHUT, dict(seed=1)), ("camera shop", SHUT, dict(seed=1))], ground="shops", left=True, right=13.9, wall="Limestone", lit=0.1)
n1 = house(station, LS - 61.0, 61.0 - g1, 6.0, 3, "stucco", 76, [("record shop", SHUT, dict(seed=0)), ("bakery", DOWN, dict(seed=1))], ground="shops", left=10.6, right=True, wall="Stucco cream", balcony=0, shutters=0.4, lit=0.3)
with lantern.at(6.9):
    tip = F.corner_building(6.4, LS - 61.0, 131.8, 3, "tenement", 77, cut=1.8, depth=6.0, ground="shops", side_ground="shops", ends=(10.6, 10.6), back=True, wall="Brick common", oriel=0, fire=0, lit=0.3)
    deal(tip, [("liquor store", OPEN, dict(seed=1, sign="neon")), ("tailor", SHUT, dict(seed=2)), ("barber", SHUT, dict(seed=3)), ("hardware", SHUT, dict(seed=3)), ("locksmith", DOWN, dict(seed=2))])
end = house(lantern, 0.0, 6.9, 9.0, 3, "italianate", 78, [("empty shop", "empty", dict(seed=2)), ("chemist", SHUT, dict(seed=2))], corner="left", side_ground="blank", ground="shops", right=10.6, wall="Brick soot", oriel=0, balcony=0, fire=0, lit=0.3)

# ---------------------------------------------------------------- ways in: the alley's two ends, the yard off Station Road, the scene dock
y_ = F.Soup("gates")
with y_.turn(0, 0, G):
    with y_.turn(*st(29.9, 0.7), 0, math.degrees(math.atan2(-U.y, -U.x))):
        open_gate(y_, 3.0, 2.5, 1.7, 0.0, "iron", None, 74, True)
        y_.box("Dressed stone", 0.0, 3.4, -0.14, 0.14, 3.2, 3.5, ""); y_.box("Brick common", 0.0, 3.4, -0.11, 0.11, 3.5, 4.3, "b"); y_.box("Dressed stone", -0.03, 3.43, -0.17, 0.17, 4.3, 4.4, "")
    with y_.turn(*st(g1, 0.9), 0, math.degrees(math.atan2(-U.y, -U.x))):
        open_gate(y_, 3.0, 2.3, 1.7, 0.0, "mesh", None, 82, True)
    with y_.turn(-12.99, 34.4, 0, 0):                      # the top of the alley, chained
        F.gate(y_, 3.4, 2.6, 1.9, 0.0, "mesh", None, 0, True)
    with y_.turn(8.2, SYN, 0, 90):                         # the dock's gates on the Passage
        L = 44.3 - SYN
        F.wall_strip(y_, L, 3.0, wall, gaps=((0.3, 3.8),), piers=9)
        open_gate(y_, 3.5, 2.7, 2.05, 0.12, "sheet", None, 68, False)
y_.flush("Gates")
with at(E1, SYN, G, 180):
    lamp_wall(4.6, 3.6, 1300, out=0.5)
with at(5.6, 44.3, G, 0):
    tube_light(0, 3.3, 1.1, 170)
with at(E0, 24.0, G, -90):
    lamp_wall(0, 3.35, 900)
with at(-8.3, 7.4, G, -90):
    tube_light(0, 2.7, 1.1, 120)
with at(RX1 - 9.0, RY, G, 180):
    lamp_wall(0, 3.3, 2000)
with at(*st(g0, 3.0), G, math.degrees(math.atan2(-N.x, N.y)) + 180):
    lamp_wall(0, 3.3, 1700)
for x, y, yaw, fn in ((-11.95, 21.2, 90, lambda: S.dumpster("green", True)), (-12.45, 17.4, 90, lambda: S.sacks(4, 11)), (-8.85, 9.4, -90, lambda: S.crates(4, 5)), (-12.35, 27.0, 90, lambda: S.pallets(5, 5)),
                      (-9.75, 30.6, -90, lambda: S.sacks(3, 12)), (-20.6, 13.4, -90, lambda: S.pallets(3, 9)), (-24.4, 10.5, 180, lambda: S.dumpster("blue", False)), (-30.6, 10.2, 180, lambda: S.sacks(5, 14)),
                      (3.6, 43.2, 0, lambda: S.crates(6, 8))):
    with at(x, y, G, yaw):
        fn()
with at(WX, 15.4, G, -90):
    lamp_wall(0, 3.2, 1300)
with at(-12.99, 25.4, G, 90):
    tube_light(0, 2.75, 1.1, 170)
loose("bin", -9.8, 20.0); loose("crate", -21.4, 16.4); loose("bin", 5.7, 41.0); loose("barrel", -1.8, 44.0)
S.puddle_leaves([(-10.8, 11.0, G), (-11.4, 24.6, G), (-24.8, 13.0, G), (1.2, 42.0, G)], 7)

# ---------------------------------------------------------------- pavements
with by(harbour, -36.0 + 52.55, 3.35):
    S.bus_shelter()
with by(harbour, -39.6 + 52.55, 4.3):
    S.bus_stop()
for x, back, turn_, fn in ((-44.6, 4.3, 180, lambda: S.hydrant("red")), (-30.4, 4.35, 180, lambda: S.bin_cast("green")), (-22.4, 4.3, 180, lambda: S.newspaper_boxes(3, 7)), (-16.2, 4.35, 180, lambda: S.mailbox("blue")), (-26.0, 4.3, 180, lambda: S.parking_meter(True))):
    with by(harbour, x + 52.55, back, turn_):
        fn()
for t_, back, turn_, fn in ((9.4, 3.3, 180, lambda: S.hydrant("yellow")), (16.6, 3.3, 180, lambda: S.parking_meter(True)), (34.4, 3.2, 180, lambda: S.bench(1.8, True, None, 5)), (46.0, 3.3, 180, lambda: S.bin_wire(0.9, 6)), (57.4, 3.2, 180, lambda: S.newspaper_boxes(2, 9)), (63.6, 3.3, 180, lambda: S.parking_meter(True))):
    with by(station, LS - t_, back, turn_):
        fn()
with by(station, LS - 24.6, 0.4):
    S.sacks(4, 15)
for t_, sd, k in ((12.6, 4, "plane"), (55.0, 8, "plane")):
    with by(station, LS - t_, 3.25):
        S.tree(k, 7.6, sd, wall=3.25); S.tree_grate()
for t_, kind, dy, dr in ((20.6, "hatch", 0.02, 0.9), (43.2, "sedan", -0.04, -1.2)):
    x, y = st(t_, -(4.0 + 1.05 + dy))
    thing(kind, x, y, 0.0, math.degrees(math.atan2(U.x, -U.y)) + dr, (0.085, 0.018, 0.014))

# ---------------------------------------------------------------- where to look at it from
theatre()
shot("star", (-6, -17.5, 1.5), (-9, 2, 5.5), 18)
shot("west", (-30, -15, 1.5), (-40, 3, 4.5), 18)
shot("wedge", (-67, -10.5, 1.4), (-44, 7, 4.6), 22)
shot("station", (-47.5, 22.5, 1.4), (-28, 27, 5), 18)
shot("stationup", (-26.0, 45.0, 1.4), (-20, 32, 5), 18)
shot("tip", (-14, 65.5, 1.5), (-1, 48, 6.5), 20)
shot("sign", (6.0, 69.3, 1.6), (0, 41, 9.5), 24)
shot("flank", (12.6, 3.0, 1.4), (8.4, 24, 5.0), 20)
shot("flankdown", (11.6, 50, 1.4), (7.4, 28, 6.0), 20)
shot("dock", (6.9, 42.4, 1.76), (-2, 40.6, 3.0), 18)
shot("alley", (-11.0, -1.8, 1.76), (-11.0, 14, 3.6), 20)
shot("alley2", (-11.2, 31.6, 1.76), (-10.8, 12, 3.4), 20)
shot("out", (-20.0, 38.6, 1.6), (-12.0, 30.0, 3.0), 20)
shot("yard", (-31.0, 11.4, 1.76), (-20.0, 15.5, 3.4), 18)
shot("yardin", (-33.2, 26.6, 1.6), (-26.0, 14.0, 3.0), 20)
shot("stop", (-30.0, -2.0, 1.76), (-38.0, -3.0, 1.9), 24)
shot("walk", (-41.0, -1.6, 1.76), (-20, -1.2, 3.2), 20)
shot("above", (-62, -26, 46), (-20, 20, 3), 28)
shot("aboven", (16, 78, 46), (-8, 26, 5), 28)
shot("roofs", (-20, 26, 74), (-20, 26.5, 0), 24)
close({"Neon pink": "Neon red", "Neon blue": "Neon teal", "Neon green": "Neon teal", "Neon amber": "Neon white", "Concrete": "Limestone", "Corrugated": "Zinc", "Verdigris": "Shop paint green", "Slate": "Tar roof", "Body paint (0.085, 0.018, 0.014)": "Paint colour", "Shop art unlit": "Shop art", "Street bark": "Old timber", "Street earth": "Old timber", "Brick buff": "Brick common",
       "Street cold tube": "Shop cold tube", "Yard bulb": "Lantern mantle", "Drain iron": "Ironwork", "Lantern glass": "Window glass", "Shop brass": "Paint cream"})
