"""The corner diner: a steel and enamel lunch counter with a round corner, all glass, open all night. Modelled whole, inside too.
diner() builds it with the corner of the lot at the origin: x east along Harbour Street (15 m), y north up Bell Street (9 m), z 0 the pavement."""
import math
import random

import numpy as np
from mathutils import Vector

import facade as F
import shops as SH
from city import at, near
from kit import light

W, D, R = 15.0, 9.0, 3.0                   # along Harbour Street, along Bell Street, the round corner
DOOR = (4.05, 5.65)
GLASS0, GLASS1 = 0.98, 2.56


def plan(inset=0.0, a=0.0, b=0.0, n=9):
    """The street line, left to right as the street sees it: down Bell Street, round, along Harbour Street."""
    r = R - inset
    p = [(inset, D - a)] + [(R - r * math.cos(t), R - r * math.sin(t)) for t in np.linspace(0, math.pi / 2, n)] + [(W - b, inset)]
    return p


def band(b, path, prof, finish, smooth=30, caps=False):
    """Run a profile (out, z), bottom to top, along a street line."""
    n = []
    for i, p in enumerate(path):
        u = Vector(path[max(0, i - 1)]); w = Vector(path[min(len(path) - 1, i + 1)])
        d = (w - u).normalized()
        n.append(Vector((d.y, -d.x)))
    k = len(prof)
    v = [(p[0] + m.x * o, p[1] + m.y * o, z) for p, m in zip(path, n) for o, z in prof]
    f = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(len(path) - 1) for j in range(k - 1)]
    if caps:
        f += [tuple(range(k))[::-1], tuple((len(path) - 1) * k + j for j in range(k))]
    b.add(finish, v, f, smooth=smooth)


def slab(b, poly, z0, z1, finish, top=True, bottom=False):
    """An upright solid with any convex outline (x, y), anticlockwise from above."""
    n = len(poly)
    v = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    f = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    b.add(finish, v, f, smooth=35)
    if top:
        b.add(finish, v[n:], [tuple(range(n))])
    if bottom:
        b.add(finish, v[:n], [tuple(range(n))[::-1]])


def cut_path(path, x0, x1):
    """The part of the street line before a gap in the Harbour Street side, and the part after it."""
    end = path[-1]
    return path[:-1] + [(x0, end[1])], [(x1, end[1]), end]


def stool(b, x, y):
    b.lathe([(0.17, 0.02), (0.155, 0.04), (0.028, 0.06), (0.026, 0.66), (0.17, 0.67), (0.172, 0.72)], x, y, 0, "chip:silver", 11); b.lathe([(0.172, 0.72), (0.16, 0.755), (0, 0.775)], x, y, 0, "chip:red", 11, 80)


def bench(b, x, face, seat="chip:oxblood", w=1.15):
    """A booth seat in red leathercloth across y, its sitter looking along +x (face 1) or -x."""
    b.box(x, 0, 0.02, 0.44, w, 0.32, "chip:walnut", skip="ud"); b.box(x + face * 0.01, 0, 0.34, 0.48, w - 0.02, 0.11, seat, 0.03)
    b.box(x - face * 0.20, 0, 0.40, 0.12, w - 0.02, 0.62, seat, 0.03); b.box(x - face * 0.20, 0, 1.02, 0.13, w, 0.025, "chip:silver", skip="d")


def diner(name="THE LATE PLATE", seed=4):
    r = random.Random(seed)
    b, f, far = SH.Bag(r), SH.Bag(r), SH.Bag(r)
    line = plan(n=11)
    left, right = cut_path(line, DOOR[0], DOOR[1])

    # ---- the wall below the glass: black tile, fluted steel, two red enamel stripes
    for part in (left, right):
        band(b, part, [(0.03, 0.0), (0.03, 0.16), (0.0, 0.18)], "tile")
        band(b, part, [(0.0, 0.18), (0.0, 0.40)], "steel"); band(b, part, [(0.012, 0.40), (0.016, 0.43), (0.016, 0.49), (0.012, 0.52)], "chip:red"); band(b, part, [(0.0, 0.52), (0.0, 0.62)], "steel")
        band(b, part, [(0.012, 0.62), (0.016, 0.65), (0.016, 0.71), (0.012, 0.74)], "chip:red"); band(b, part, [(0.0, 0.74), (0.0, 0.90)], "steel")
        band(b, part, [(0.0, 0.90), (0.055, 0.905), (0.065, 0.93), (0.055, 0.955), (-0.10, 0.985), (-0.22, 0.985)], "steel")
        band(b, [(q[0], q[1]) for q in part][::-1], [(0.22, 0.0), (0.22, 0.985)], "chip:cream")          # its inside face
    for x, k in ((DOOR[0], 1), (DOOR[1], -1)):                                                   # the ends of that wall, at the door
        q = [(x, 0.0, 0.0), (x, 0.22, 0.0), (x, 0.22, 0.985), (x, 0.0, 0.985)]
        b.quad(q if k > 0 else [q[1], q[0], q[3], q[2]], "chip:cream")
    # flutes: thin upright ribs, only near
    step = 0.15
    pts = np.array(line); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); total = seg.sum(); cum = np.concatenate([[0], np.cumsum(seg)])
    for d in np.arange(step, total, step):
        i = min(len(seg) - 1, int(np.searchsorted(cum, d) - 1)); t = (d - cum[i]) / seg[i]
        p, u = pts[i] * (1 - t) + pts[i + 1] * t, (pts[i + 1] - pts[i]) / seg[i]
        if p[1] < 0.01 and DOOR[0] - 0.05 < p[0] < DOOR[1] + 0.05:
            continue
        yaw = math.degrees(math.atan2(u[1], u[0]))
        with f.at(p[0], p[1], 0, yaw):
            for z0, z1 in ((0.19, 0.395), (0.745, 0.895)):
                f.quad([(-0.022, -0.001, z0), (0.0, -0.014, z0), (0.0, -0.014, z1), (-0.022, -0.001, z1)], "steel"); f.quad([(0.0, -0.014, z0), (0.022, -0.001, z0), (0.022, -0.001, z1), (0.0, -0.014, z1)], "steel")

    # ---- glass and its steel
    pane = plan(0.10, n=11)
    gl, gr = cut_path(pane, DOOR[0], DOOR[1])
    for part in (gl, gr):
        band(b, part, [(0, GLASS0), (0, GLASS1)], "glass", smooth=40)
        band(b, part, [(0.03, GLASS0 - 0.01), (0.035, GLASS0 + 0.035), (-0.03, GLASS0 + 0.035)], "steel"); band(b, part, [(-0.03, GLASS1 - 0.35), (0.028, GLASS1 - 0.35), (0.028, GLASS1 - 0.31), (-0.03, GLASS1 - 0.31)], "steel")
    posts = [((0.10, y), -90) for y in (8.9, 7.45, 6.0, 4.55, 3.1)] + [((R - 2.9 * math.cos(t), R - 2.9 * math.sin(t)), -90 + math.degrees(t)) for t in (math.pi / 6, math.pi / 3)] + [((x, 0.10), 0) for x in (3.05, DOOR[0], DOOR[1], 7.2, 8.78, 10.36, 11.94, 13.5, 14.9)]
    for (x, y), yaw in posts:
        with b.at(x, y, 0, yaw):
            b.box(0, 0.0, GLASS0, 0.055, 0.09, GLASS1 - GLASS0, "steel", skip="ud")

    # ---- the band over the glass: cream enamel between steel ribs, three red tubes all the way round
    band(b, line, [(-0.22, GLASS1), (0.10, GLASS1), (0.12, GLASS1 + 0.03), (0.12, GLASS1 + 0.10), (0.06, GLASS1 + 0.13)], "steel")
    band(b, line, [(0.06, 2.69), (0.075, 2.72), (0.075, 3.62), (0.06, 3.65)], "chip:ivory")
    band(b, line, [(0.06, 3.65), (0.16, 3.67), (0.19, 3.72), (0.16, 3.77), (0.12, 3.78), (0.17, 3.81), (0.20, 3.86), (0.17, 3.91), (0.12, 3.92), (0.17, 3.95), (0.20, 4.00), (0.16, 4.06), (-0.10, 4.08)], "steel", smooth=50)
    band(b, line, [(-0.10, 4.08), (-0.10, 4.02), (-0.10, 3.70)], "chip:grey")
    for z, c in ((2.80, "red"), (3.53, "red"), (4.12, "teal")):
        o = 0.125 if z < 4 else 0.06
        q = plan(-o, n=11)
        b.tube([(x, y, z) for x, y in [(q[0][0], q[0][1] - 0.15)] + q[1:-1] + [(q[-1][0] - 0.15, q[-1][1])]], 0.0125, "neon." + c, 5)
        for d in np.arange(0.4, total, 0.9):
            i = min(len(seg) - 1, int(np.searchsorted(cum, d) - 1)); t = (d - cum[i]) / seg[i]
            p, u = pts[i] * (1 - t) + pts[i + 1] * t, (pts[i + 1] - pts[i]) / seg[i]
            m = (u[1], -u[0])
            f.rod((p[0] + m[0] * (0.07 if z < 4 else -0.05), p[1] + m[1] * (0.07 if z < 4 else -0.05), z - (0 if z < 4 else 0.05)), (p[0] + m[0] * o, p[1] + m[1] * o, z), 0.006, "dead", 4)

    # ---- its name, in standing red letters with a tube in each
    for x, y, yaw, words, fit in ((9.9, -0.075, 0, name, 8.2), (-0.075, 6.0, -90, "EGGS & PIE", 4.6)):
        with b.at(x, y, 0, yaw), f.at(x, y, 0, yaw):
            h = 0.44 if yaw == 0 else 0.36
            SH.channel(b, words, 0, -0.07, 3.17 - h / 2, h, "chip:oxblood", "steel", 0.07, fit=fit)
            SH.neon(b, f, words, 0, -0.105, 3.17 - h / 2 + 0.02, h * 0.90, "white" if yaw else "red", fit=fit * 0.985, back=0.03, r=0.0115)

    # ---- the door: two glazed leaves in steel, a tiled step, a red canopy lip over it
    dx, dw = (DOOR[0] + DOOR[1]) / 2, DOOR[1] - DOOR[0]
    b.box(dx, 0.02, 0.0, dw, 0.44, 0.045, "tile")
    b.box(dx, 0.12, 2.22, dw, 0.09, 0.05, "steel"); b.pane(dx, 0.12, 2.27, dw - 0.06, GLASS1 - 2.27)
    for s in (-1, 1):                                            # both leaves hooked back into the room: come in out of the rain
        with b.at(dx + s * (dw / 2 - 0.03), 0.14, 0, -s * 88), f.at(dx + s * (dw / 2 - 0.03), 0.14, 0, -s * 88):
            x = -s * dw / 4
            b.pane(x, 0.0, 0.30, dw / 2 - 0.14, 1.88)
            for q in (-1, 1):
                b.box(x + q * (dw / 4 - 0.045), 0.0, 0.05, 0.075, 0.05, 2.16, "steel", skip="ud")
            b.box(x, 0.0, 0.05, dw / 2 - 0.12, 0.05, 0.26, "steel", skip="d"); b.box(x, 0.0, 2.13, dw / 2 - 0.12, 0.05, 0.08, "steel")
            for e in (-1, 1):
                f.tube([(x - s * 0.24, e * 0.02, 0.85), (x - s * 0.24, e * 0.09, 0.88), (x - s * 0.24, e * 0.09, 1.42), (x - s * 0.24, e * 0.02, 1.45)], 0.012, "steel", 6)
            f.pic("sticker.pull", x + s * 0.04, -0.006, 1.12, 0.14)
            f.box(x, -0.031, 0.09, dw / 2 - 0.16, 0.012, 0.18, "brass", 0.003)
            if s < 0:
                f.pic("card.open", x + 0.05, -0.008, 1.55, 0.22)
    f.box(dx, -0.45, 0.0, 1.15, 0.60, 0.014, "chip:charcoal", 0.004)

    # ---- roof and back walls
    foot = [(0.10, D), *plan(0.10, n=11)[1:-1], (W, 0.10), (W, D)]
    b.add("chip:charcoal", [(x, y, 3.72) for x, y in foot], [tuple(range(len(foot)))])
    b.quad([(W, D, 0.0), (0, D, 0.0), (0, D, 4.08), (W, D, 4.08)], "chip:tan"); b.quad([(0, D - 0.2, 3.7), (W, D - 0.2, 3.7), (W, D - 0.2, 4.08), (0, D - 0.2, 4.08)], "chip:tan"); b.quad([(0, D - 0.2, 4.08), (W, D - 0.2, 4.08), (W, D, 4.08), (0, D, 4.08)], "chip:grey")

    # ================================================================ inside
    X0, X1, Y0, Y1, KY, KX, H = 0.32, W - 0.12, 0.32, D - 0.22, 6.30, 3.5, 2.92
    for i in range(7):                                                                          # chequered floor, two metres a picture
        for j in range(4):
            x0, x1, y0, y1 = 0.12 + i * 2.1, min(0.12 + (i + 1) * 2.1, X1), 0.12 + j * 2.17, 0.12 + (j + 1) * 2.17
            if j == 3 and i > 1:
                continue
            if i == 0 and j == 0:                                                               # the round corner's own piece
                box_ = SH.BOOK["paint"]["floor.black"]
                p = [(R - 2.88 * math.cos(t), R - 2.88 * math.sin(t)) for t in np.linspace(0.32, math.pi / 2 - 0.32, 5)]
                p = [(0.12, y1)] + [q for q in p if q[0] < x1 and q[1] < y1] + [(x1, 0.12), (x1, y1)]
                b.add("art", [(x, y, 0.02) for x, y in p], [tuple(range(len(p)))], [(box_[0] + (box_[2] - box_[0]) * (0.01 + 0.98 * min(1, max(0, (x - x0) / 2.1))), box_[1] + (box_[3] - box_[1]) * (0.01 + 0.98 * min(1, max(0, (y - y0) / 2.17)))) for x, y in p])
                continue
            b.quad([(x0, y0, 0.02), (x1, y0, 0.02), (x1, y1, 0.02), (x0, y1, 0.02)], "pic:floor.black")
    ceil = [(0.12, Y1), (X1, Y1), (X1, 0.12), *plan(0.12, n=7)[1:-1][::-1]]
    b.add("chip:cream", [(x, y, H) for x, y in ceil], [tuple(range(len(ceil)))])
    for z0, z1, c in ((0, 1.05, "chip:teal"), (1.05, H, "chip:cream")):                          # walls round the back
        b.quad([(X0 - 0.1, Y1, z0), (KX, Y1, z0), (KX, Y1, z1), (X0 - 0.1, Y1, z1)], c); b.quad([(KX, Y1, z0), (KX, KY, z0), (KX, KY, z1), (KX, Y1, z1)], c)
        b.quad([(KX, KY, z0), (X1, KY, z0), (X1, KY, z1), (KX, KY, z1)], c); b.quad([(X1, KY, z0), (X1, 0.12, z0), (X1, 0.12, z1), (X1, KY, z1)], c)
    for p, q in (((X0, Y1 - 0.012), (KX, Y1 - 0.012)), ((KX + 0.012, KY - 0.012), (X1, KY - 0.012))):
        b.box((p[0] + q[0]) / 2, p[1], 1.03, q[0] - p[0], 0.03, 0.05, "steel", skip="b")
    # the counter: red fluted front, cream top with a steel edge, its near end round
    cy, c0, c1 = 4.25, 4.9, 13.1
    half = 0.24
    for z0, z1, g, c in ((0.02, 1.0, half, "chip:oxblood"), (1.0, 1.045, half + 0.09, "chip:cream"), (1.004, 1.036, half + 0.105, "chip:silver")):
        o = [(c1, cy - g), (c1, cy + g)] + [(c0 - g * math.sin(t), cy + g * math.cos(t)) for t in np.linspace(0, math.pi, 9)]
        slab(b, o, z0, z1, c, top=z0 != 1.004, bottom=c == "chip:cream")
    for x in np.arange(c0, c1, 0.2):
        f.box(x, cy - half - 0.006, 0.15, 0.09, 0.014, 0.80, "chip:silver", skip="bud")
    f.box((c0 + c1) / 2, cy - half - 0.02, 0.02, c1 - c0, 0.04, 0.12, "black", skip="b"); f.rod((c0, cy - half - 0.15, 0.21), (c1, cy - half - 0.15, 0.21), 0.02, "steel", 6)
    n = 10
    for i in range(n):
        x = c0 + 0.25 + i * (c1 - c0 - 0.5) / (n - 1)
        stool(f, x, cy - 0.78)
        if r.random() < 0.55:
            f.lathe([(0.05, 0), (0.075, 0.008), (0.078, 0.014), (0, 0.010)], x, cy - 0.10, 1.045, "chip:white", 9); SH.r_cups(f, x, cy - 0.10, 1.055, 1, r=r)
        if i % 3 == 1:                                                                          # napkins, red sauce, sugar
            f.box(x + 0.30, cy + 0.02, 1.045, 0.10, 0.08, 0.12, "steel", 0.008); f.lathe([(0.026, 0), (0.028, 0.10), (0.010, 0.15), (0.008, 0.18), (0, 0.18)], x + 0.41, cy + 0.03, 1.045, "chip:red", 7); f.lathe([(0.022, 0), (0.02, 0.07), (0.012, 0.09), (0, 0.095)], x + 0.47, cy + 0.0, 1.045, "chip:white", 7)
    f.lathe([(0.17, 0), (0.05, 0.02), (0.02, 0.05), (0.02, 0.10), (0.18, 0.12), (0.18, 0.13), (0, 0.13)], 6.1, cy, 1.045, "chip:silver", 14); SH.i_cake(f, 6.1, cy, 1.175, r, 0.12)
    f.box(11.9, cy + 0.02, 1.045, 0.42, 0.36, 0.36, "steel", 0.02); f.box(11.9, cy - 0.165, 1.12, 0.34, 0.008, 0.10, "chip:black"); f.pic("tickets", 11.9, cy - 0.172, 1.30, 0.18, 0.08, crop=(0, 0.5, 0.3, 0.9))
    # behind it: steel cupboards, urns, shelves of cups, the pass with the kitchen's cold light, the lit menu
    b.box(9.3, KY - 0.27, 0.02, 9.6, 0.50, 0.90, "steel", skip="db")
    b.pic("menu.diner", 9.0, KY - 0.05, 2.14, 4.6, 0.70); b.box(9.0, KY - 0.02, 2.11, 4.68, 0.05, 0.76, "steel", skip="b")
    b.quad([(6.0, KY - 0.012, 1.16), (7.7, KY - 0.012, 1.16), (7.7, KY - 0.012, 1.86), (6.0, KY - 0.012, 1.86)], "chip:silver"); b.box(6.85, KY - 0.05, 1.80, 1.5, 0.05, 0.04, "glow:cold", skip="b"); SH._frame(f, 6.85, 1.12, 1.78, 0.78, KY - 0.04, 0.05, 0.06, "steel"); f.box(6.85, KY - 0.17, 1.12, 1.78, 0.30, 0.03, "steel")
    f.rod((6.05, KY - 0.09, 1.80), (7.65, KY - 0.09, 1.80), 0.012, "steel", 5)
    for i in range(6):
        f.pic("tickets", 6.2 + i * 0.24, KY - 0.105, 1.66, 0.07, 0.13, crop=(0.02, 0.55, 0.30, 0.95))
    for i in range(3):
        f.lathe([(0.10, 0), (0.12, 0.02), (0, 0.012)], 6.3 + i * 0.5, KY - 0.18, 1.15, "chip:white", 10)
    for x in (10.2, 10.65):
        f.lathe([(0.16, 0), (0.16, 0.42), (0.14, 0.48), (0.03, 0.52), (0.02, 0.56), (0, 0.57)], x, KY - 0.27, 0.92, "steel", 14); f.box(x, KY - 0.45, 1.0, 0.03, 0.06, 0.05, "black"); f.box(x, KY - 0.434, 1.08, 0.02, 0.006, 0.20, "glow:amber", skip="b")
    for z in (1.42, 1.74):
        f.box(12.3, KY - 0.13, z, 2.2, 0.22, 0.025, "steel"); SH.r_cups(f, 12.3, KY - 0.13, z + 0.025, 9, 0.22, r)
    f.box(12.6, KY - 0.28, 0.92, 0.62, 0.40, 0.42, "glass"); f.box(12.6, KY - 0.28, 1.34, 0.66, 0.44, 0.02, "steel")
    for i in range(4):
        SH.i_cake(f, 12.40 + 0.38 * (i % 2), KY - 0.28, 0.93 + 0.20 * (i // 2), r, 0.10)
    b.pic("clock", 4.4, KY - 0.03, 2.12, 0.46)
    # booths under the Harbour Street window, one up the Bell Street side
    for x in (7.0, 9.05, 11.1, 13.15):
        with f.at(0, 0.98):
            for s in (-1, 1):
                bench(f, x + s * 0.66, -s)
        SH.r_table(f, x, 0.98, 0.66, 1.05); f.box(x, 0.42, 0.74, 0.10, 0.08, 0.12, "steel", 0.008); f.pic("menu.card", x - 0.12, 0.44, 0.745, 0.14)
        if r.random() < 0.6:
            SH.r_cups(f, x + 0.1, 1.1, 0.74, 2, 0.24, r)
    for y in (4.2, 6.3):
        with f.at(1.0, y, 0, 90):
            for s in (-1, 1):
                bench(f, s * 0.66, -s)
            SH.r_table(f, 0, 0.0, 0.66, 1.05); f.box(0, 0.44, 0.74, 0.10, 0.08, 0.12, "steel", 0.008)
    # the jukebox against the end wall
    with b.at(1.9, Y1 - 0.36, 0.02), f.at(1.9, Y1 - 0.36, 0.02):
        b.plate([(-0.42, 0), (0.42, 0), (0.42, 1.05), (0.36, 1.25), (0.21, 1.40), (0, 1.46), (-0.21, 1.40), (-0.36, 1.25), (-0.42, 1.05)], -0.28, 0.30, "chip:walnut")
        b.pic("jukebox", 0, -0.285, 0.05, 0.74, 1.34)
    for s, (x, y, yaw), n in ((0, (X1 - 0.02, 3.2, -90), "poster.pier"), (0, (X1 - 0.02, 4.4, -90), "poster.brass"), (0, (KX - 0.02, 7.4, -90), "poster.jazz")):
        with b.at(x, y, 1.35, yaw), f.at(x, y, 1.35, yaw):
            b.pic(n, 0, -0.012, 0, 0.56); SH._frame(f, 0, -0.02, 0.60, 0.88, -0.014, 0.028, 0.022, "steel")
    # light: long tubes in the ceiling, red shades over the counter and the booths
    for x in (3.0, 6.4, 9.8, 13.0):
        b.box(x, 2.75, H - 0.06, 1.9, 0.15, 0.05, "glow:white", skip="u"); f.box(x, 2.75, H - 0.02, 2.0, 0.22, 0.02, "steel")
        b.box(x, 5.35, H - 0.06, 1.9, 0.15, 0.05, "glow:white", skip="u") if x > 4 else None
    for x in (5.5, 7.4, 9.3, 11.2, 13.0):
        SH.r_pendant(b, f, x, cy, 1.92, "chip:red", "glow:white", H)
    for x in (7.0, 9.05, 11.1, 13.15):
        SH.r_pendant(b, f, x, 0.98, 1.62, "chip:red", "glow:white", H, 0.17)
    # on the glass
    SH.type_(f, "OPEN ALL NIGHT", "red", 8.0, 0.094, 2.02, 0.13, fit=1.35, gap=0.08); SH.type_(f, "CHOWDER", "red", 11.15, 0.094, 2.02, 0.13, fit=1.2, gap=0.08); SH.type_(f, "PIE", "red", 12.7, 0.094, 2.02, 0.13, fit=1.2, gap=0.08)
    SH.neon(b, f, "cup", 6.4, 0.26, 1.62, 0.52)
    SH.neon(b, f, "OPEN", 9.57, 0.26, 1.78, 0.20, "red", fit=0.8)
    with b.at(0.26, 5.25, 0, -90), f.at(0.26, 5.25, 0, -90):
        SH.neon(b, f, "EATS", 0, 0, 1.70, 0.27, "amber", fit=1.1)
    b.done("Diner")
    with near(48):
        f.done("Diner inside")

    # ---- on the roof
    with at(3.1, 3.1, 3.72, -45):
        SH.roof_sign("DINER", 1.55, "red", legs=1.0)
    with at(11.0, 6.4, 3.72):
        F.aircon(0, 0, 0, "roof")
    with at(8.0, 7.4, 3.72):
        F.vents(0, 0, 0, 3, 1.8)
    s = F.Soup(9)                                              # the kitchen's flue: up the neighbour's wall and over his roof
    s.box("Zinc", 13.6, 14.0, 7.3, 7.7, 3.7, 5.2, "b"); s.box("Zinc", 13.52, 14.08, 7.22, 7.78, 5.2, 5.3); s.lathe("Zinc", 13.8, 7.5, [(0.13, 5.3), (0.13, 5.7), (0.26, 5.75), (0.26, 5.80), (0.0, 5.98)], 10)
    s.flush("Diner flue")

    # ---- light: the room spills over the pavement and into the road; the tubes add red
    warm = (1.0, 0.70, 0.40)
    for x in (6.6, 9.8, 13.0):
        light("area", (x, 2.7, 2.80), warm, 210, "night", 2.2, aim=(x, 1.2, 0), size_y=0.6, name="Diner light")
        light("area", (x, 5.3, 2.80), warm, 60, "night", 2.0, aim=(x, 5.0, 0), size_y=0.4, name="Diner light")
    light("area", (2.0, 3.4, 2.80), warm, 200, "night", 1.6, aim=(0.8, 2.2, 0), name="Diner light"); light("area", (1.6, 6.6, 2.80), warm, 150, "night", 1.4, aim=(0.6, 6.4, 0), name="Diner light")
    for x in (5.0, 8.5, 12.0):
        light("area", (x, -0.35, 3.2), SH.THROW["red"], 330, "night", 2.8, aim=(x, -3.2, 0), size_y=0.7, name="Diner neon")
    light("area", (-0.35, 5.8, 3.2), SH.THROW["red"], 330, "night", 2.8, aim=(-3.0, 5.8, 0), size_y=0.7, name="Diner neon"); light("area", (0.55, 0.55, 3.2), SH.THROW["red"], 300, "night", 2.0, aim=(-1.6, -1.6, 0), size_y=0.7, name="Diner neon")
