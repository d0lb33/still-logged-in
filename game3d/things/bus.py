"""The number 9: an eleven-metre Halcyard of Harbour Transit, cream over dark green, lights on inside all night. Doors on the kerb side (-x).  See _body.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _body as B  # noqa: E402
from _body import *  # noqa: E402,F401,F403

FRONT, REAR, R = -2.90, 2.70, 0.48
TUCK = (0.14, 0.050, 0.010, 0.0, 0.004, 0.008)
Z = (0.34, 0.335, 0.52, 0.80, 1.120, 1.150)
FLOOR = 0.80


def shell():
    f = Mask(-1, [(0.30, -5.360), (0.80, -5.415), (1.25, -5.420), (2.30, -5.350), (2.95, -5.270)], [(0, 0), (0.70, 0.022), (1.00, 0.075), (1.24, 0.210)], 0.25, 0.20)
    r = Mask(1, [(0.30, 5.380), (0.80, 5.420), (1.40, 5.420), (2.95, 5.330)], [(0, 0), (0.80, 0.012), (1.05, 0.050), (1.24, 0.140)], 0.25, 0.14)

    def end(m):
        return [m.on(1.06, 0.36), m.on(1.115, 0.365), m.on(1.158, 0.53), m.on(1.170, 0.80), m.on(1.168, 1.115), m.on(1.164, 1.145), m.on(1.065, 2.590), m.on(0, 2.745)]
    rails = [end(f)] + [ring(y, w, Z, (w - 0.105, y + d, h), (0, y + e, h + 0.205), TUCK) for y, w, h, d, e in
                        ((-5.13, 1.238, 2.632, 0.03, 0.0), (-4.70, 1.250, 2.660, 0, 0), (-1.0, 1.250, 2.665, 0, 0), (2.7, 1.250, 2.665, 0, 0), (4.95, 1.250, 2.660, 0, 0), (5.25, 1.240, 2.634, -0.03, -0.02))] + [end(r)]
    bt = [0, 0.055, 0.20, 0.6, 0.6, 0.15, 0.050, 0]
    bv = [0, 0.035, 0.10, 0.08, 0.020, 0.020, 0.240, 0.60]
    return Loft(rails, bt, bv, 3, 4, [(FRONT, R, 0.540, 0.010, 0.09), (REAR, R, 0.540, 0.010, 0.09)]), f, r


def seat(x, y, w=0.84):
    """A bench for two on a steel foot, covered in Harbour Transit moquette."""
    e = pick(0.035, 0)
    for k in (box(x, y + 0.21, FLOOR + 0.36, w, 0.42, 0.10, M("Traffic sheet lit"), e, "Seat", 1), box(x, y + 0.45, FLOOR + 0.42, w, 0.08, 0.62, M("Traffic sheet lit"), e, "Seat", 1)):
        picture(k, "moquette", (0, 2) if k.dimensions.z > 0.3 else (0, 1))
    if not B.LOW:
        box(x, y + 0.24, FLOOR, 0.10, 0.30, 0.37, M("Steel"), 0, "Seat foot")
        tube([(x - w * 0.46, y + 0.47, FLOOR + 1.02), (x - w * 0.40, y + 0.47, FLOOR + 1.11), (x + w * 0.40, y + 0.47, FLOOR + 1.11), (x + w * 0.46, y + 0.47, FLOOR + 1.02)], 0.013, M("Chrome"), "Seat rail", res=0)


def rider(x, y, s=1.0, turn=0.0):
    """Somebody going home: a dark shape, no face."""
    if B.LOW:
        return
    m = M("Cabin")
    z = FLOOR + 0.45
    k = lathe([(a * s, b * s) for a, b in ((0.02, 0.0), (0.18, 0.02), (0.17, 0.16), (0.20, 0.34), (0.21, 0.44), (0.17, 0.53), (0.075, 0.58), (0.058, 0.66))], m, "Rider", 12, 180)
    k.scale, k.location, k.rotation_euler = (1, 0.64, 1), (x, y + 0.26, z), (-0.06, 0, turn)
    k = lathe([(0.001, -0.115), (0.060, -0.08), (0.082, 0.0), (0.086, 0.05), (0.060, 0.105), (0.001, 0.125)], m, "Rider", 12, 180)
    k.scale, k.location, k.rotation_euler = (0.96 * s, 1.16 * s, s), (x, y + 0.24, z + 0.74 * s), (0.18, 0, turn)


def model():
    views(11.0, 2.95)
    on = {"brake": 1, "blink": 1}
    shot("front34", (7.6, -12.6, 1.7), (0.0, -0.9, 1.35), 38, {"brake": 0, "blink": 0})
    shot("rear34", (-6.9, 13.0, 1.75), (0, 0.9, 1.35), 34, {"brake": 0, "blink": 0})
    shot("kerb", (-13.5, -3.4, 1.65), (0, -0.4, 1.4), 38, {"brake": 0, "blink": 0})
    shot("side", (15.5, -0.6, 1.65), (0, 0, 1.4), 38, {"brake": 0, "blink": 0})
    shot("night", (-2.6, 12.9, 1.55), (0.1, 5.0, 1.45), 34, on)
    shot("inside", (-3.9, -1.6, 1.7), (0.2, 0.4, 1.8), 30, on)
    M("Body paint", (0.50, 0.44, 0.31))
    car = Car(*shell())
    L, f, r = car.loft, car.front, car.rear
    t, v = L.tk, L.vk
    car.arch(FRONT, R, 0.560, "Black trim", deep=0.74); car.arch(REAR, R, 0.560, "Black trim", deep=0.62)

    # ---- glass down the sides
    def side(y0, y1, s, z0=1.340, z1=2.300, r=0.07):
        k = car.side(rect(y0, y1, z0, z1, r, 3), 0.45)
        o = car.pane(L, k, car.sided[s], None, 0.026, step=0.6)
        if z1 - z0 < 1.2 and not B.LOW:                         # the hopper: a sliding light across the top
            o.append(strip(L, L.level(z1 - 0.27, y0 + 0.02, y1 - 0.02, 3), [(0.012, -0.012), (0.010, 0.002), (-0.010, 0.002), (-0.012, -0.012)], M("Black trim"), "Hopper", False, 1.0))
        return o
    side(-5.02, -4.10, 1, 1.22)
    for y in np.arange(-3.98, 4.0, 1.265):
        side(y, y + 1.175, 1)
    kerb = []
    for a, b in ((-3.72, -2.62), (-2.53, -1.43), (-1.34, -0.24), (1.26, 2.41), (2.50, 3.65), (3.74, 4.89)):
        kerb += side(a, b, -1)
    for a, b in ((-5.00, -3.86), (-0.10, 1.12)):              # two doors, two leaves each
        m = (a + b) / 2
        for q in ((a + 0.045, m - 0.030), (m + 0.030, b - 0.045)):
            kerb += car.pane(L, car.side(rect(q[0], q[1], 0.480, 2.250, 0.05, 3), 0.45), car.sided[-1], None, 0.034, step=0.6)
            z = np.linspace(1.00, 1.50, 2)
            kerb.append(strip(L, [tuple(k) for k in L.inv(np.full(2, m + (0.075 if q[0] > m else -0.075)), z)], [(0.012, 0.0), (0.008, 0.030), (-0.008, 0.030), (-0.012, 0.0)], M("Chrome"), "Door bar", False, 1, True))
        kerb.append(strip(L, car.side(rect(a, b, 0.400, 2.330, 0.04, 2), 0.5), [(-0.006, 0.006), (0.006, 0.006)], M("Black trim"), "Shut line", fine=0.5))
        kerb.append(strip(L, [tuple(k) for k in L.inv(np.full(2, m), A([0.41, 2.32]))], [(0.014, 0.0), (0.010, 0.006), (-0.010, 0.006), (-0.014, 0.0)], M("Black trim"), "Door seal", False, 1))
    car.other(kerb)

    # ---- the face
    car.pane(f, rect(-1.075, 1.075, 1.230, 2.230, 0.10), car.fh, None, 0.034, step=0.3)
    strip(f, [(0, 1.235), (0, 2.225)], [(0.018, -0.008), (0.014, 0.006), (-0.014, 0.006), (-0.018, -0.008)], M("Black trim"), "Screen bar", False, 0.4)
    for m, cell, x, z0, z1, holes in ((f, "board_front", 0.640, 2.335, 2.557, car.fh), (r, "board_nine", 0.120, 2.335, 2.535, car.rh)):
        q = rect(-x, x, z0, z1, 0.015, 2)
        holes.append(q)
        k = skin(m, M("Traffic sheet lit"), q, off=-0.020, step=0.4, name="Board", fine=0.3)
        picture(k, cell, (0, 2), (-x, z0), (x, z1), flip=m is r)
        skin(m, M("Black trim"), rect(-x - 0.03, x + 0.03, z0 - 0.03, z1 + 0.03, 0.015, 2), off=-0.040, step=0.4, name="Board back", fine=0.4)
        strip(m, q, [(-0.016, 0.0), (-0.010, 0.008), (0.0, 0.006), (0.004, -0.022)], M("Black trim"), "Board frame", fine=0.4)
    for x in (0.760, 0.945):
        at_both(lambda q: round_lamp(car.spot(f, q * x, 0.690, -0.004), 0.078, deep=0.026))
    lens(car, f, 0.700, 0.860, 0.850, 0.915, "Amber lens", "lens_amber", 0.012, 0.010, frame="Chrome")
    b = [(0.012, 0.115), (0.065, 0.108), (0.092, 0.075), (0.096, 0.0), (0.090, -0.085), (0.060, -0.115), (0.0, -0.125)]
    car.bumper(f, 0.460, -4.75, b, M("Black trim")); car.bumper(r, 0.470, 4.72, b, M("Black trim"))
    plate(f, 0, 0.395, "plate_bus", y=float(f.y(0, 0.46)) - 0.096, w=0.34)
    flat("b_bus", 0.42, 0.065, car.spot(f, 0, 0.940, 0.003))
    skin(f, M("Black trim"), rect(-0.50, 0.50, 0.625, 0.800, 0.02), off=0.003, step=0.4, name="Grille")
    for i in range(pick(6, 3)):
        z = 0.640 + i * pick(0.029, 0.066)
        strip(f, [(-0.49, z), (0.49, z)], [(0.009, 0.003), (0.004, 0.012), (-0.004, 0.012), (-0.009, 0.003)], M("Chrome"), "Grille bar", False, 0.5)

    # ---- the tail: a window up high, the engine's louvres, lamps up the corners
    car.pane(r, rect(-0.830, 0.830, 1.540, 2.230, 0.09), car.rh, None, 0.030, step=0.3)
    car.gap(r, rect(-0.780, 0.780, 0.640, 1.200, 0.03), car.rr)
    for i in range(pick(9, 5)):
        z = 0.700 + i * pick(0.050, 0.095)
        for q in (-1, 1):
            a = sorted((q * 0.240, q * 0.720))
            strip(r, [(a[0], z), (a[1], z)], [(0.017, 0.001), (-0.006, 0.013), (-0.013, 0.001)], M("Black trim"), "Louvre", False, 0.6)
    plate(r, 0, 0.720, "plate_bus", w=0.34)
    lens(car, r, 0.960, 1.090, 0.700, 0.850, "Red lens", "lens_red", 0.014, 0.012, frame="Black trim")
    lens(car, r, 0.960, 1.090, 0.880, 1.030, "Brake lens", "lens_red", 0.014, 0.012, frame="Black trim")
    lens(car, r, 0.960, 1.090, 1.060, 1.180, "Amber lens", "lens_amber", 0.014, 0.012, frame="Black trim")
    lens(car, r, 0.900, 0.980, 2.560, 2.600, "Red lens", "lens_red", 0.008, 0.008)
    k = skin(r, M("Traffic sheet"), rect(-0.640, 0.640, 1.225, 1.495, 0.006, 1), off=0.004, step=0.5, name="Decal", fine=0.4)
    picture(k, "advert", (0, 2), flip=True)

    # ---- what is written on it
    split = float(L.inv(0.0, 1.060)[0, 1])
    for z, w, h, m in ((1.060, 0.012, 0.010, "Chrome"),):
        for s, runs in ((1, ((-4.95, 5.10),)), (-1, ((-5.12, -5.01), (-3.85, -0.11), (1.13, 5.10)))):
            o = [strip(L, L.level(z, a, c, pick(8, 4) if c - a > 1 else 2), [(w, 0.0), (w * 0.8, h), (-w * 0.8, h), (-w, 0.0)], M(m), "Waist strip", False, 1.3, True) for a, c in runs]
            if s < 0:
                car.other(o)
    k = decal(L, "transit", car.side(rect(-2.10, -0.80, 2.352, 2.491, 0.004, 1), 0.4), (1, 2), pick(0.004, 0.011), both=True)
    k = decal(L, "fleet", car.side(rect(4.55, 4.86, 0.840, 0.985, 0.004, 1), 0.4), (1, 2), pick(0.004, 0.011), both=True)
    decal(L, "advert", car.side(rect(-1.75, 0.38, 0.480, 0.980, 0.004, 1), 0.4), (1, 2), pick(0.004, 0.011))
    k = decal(L, "board_front", car.side(rect(-3.62, -2.76, 2.350, 2.500, 0.004, 1), 0.4), (1, 2), pick(0.004, 0.011), kind="Traffic sheet lit", flip=True)
    car.other(k)
    # flaps and lids in the skirt
    for a, c in ((-1.95, -1.90), (0.55, 1.20), (1.30, 1.95), (3.55, 4.35)):
        if c - a > 0.1:
            strip(L, car.side(rect(a, c, 0.420, 0.800, 0.02, 2), 0.4), [(-0.004, 0.005), (0.004, 0.005)], M("Black trim"), "Shut line", fine=0.6)
    car.panels(0.75, 24, split=(split, "c_green"))

    # ---- inside: a lit ceiling, benches, poles, a few people going home
    car.lining(t[1] + 0.05, t[6] - 0.03, v[5] + 0.02, "Traffic sheet lit", "light_dim")
    box(0, 0.0, FLOOR - 0.05, 2.36, 10.3, 0.05, M("Cabin"), 0, "Floor")
    for q in (-1, 1):
        box(q * 1.195, 0.10 if q > 0 else 0.10, FLOOR, 0.02, 9.6 if q > 0 else 0.01, 0.46, M("Cabin"), 0, "Side wall")
    for a, b in ((-3.80, -0.16), (1.18, 4.90)):
        box(-1.195, (a + b) / 2, FLOOR, 0.02, b - a, 0.46, M("Cabin"), 0, "Side wall")
    for q in (-1, 1):
        for y in np.linspace(-3.4, pick(4.4, 3.8), pick(6, 3)):
            k = box(q * 0.62, y, 2.672, 0.16, pick(1.25, 2.4), 0.035, M("Traffic sheet lit"), pick(0.010, 0), "Tube light", 1)
            picture(k, "light_warm", (0, 1))
    rows = [y for y in np.arange(-2.25, 4.6, 0.80)]
    for y in rows:
        seat(0.735, y)
        if not -0.95 < y < 1.15:
            seat(-0.735, y)
    box(0, 5.00, FLOOR, 2.3, 0.30, 0.62, M("Cabin"), 0, "Engine box")
    for x, y in ((-0.32, -3.70), (0.32, -2.30), (-0.32, -0.25), (-0.32, 1.22), (0.32, 0.92), (0.32, 3.32), (-0.32, 3.32)):
        tube([(x, y, FLOOR), (x, y, 2.74)], 0.017, M("Chrome"), "Pole", res=pick(1, 0))
    for q in (-1, 1):
        tube([(q * 0.33, -3.7, 2.42), (q * 0.33, 4.6, 2.42)], 0.015, M("Chrome"), "Grab rail", res=pick(1, 0))
        if not B.LOW:
            for y in np.arange(-3.0, 4.4, 0.62):
                box(q * 0.33, y, 2.22, 0.025, 0.09, 0.20, M("Black trim"), 0.008, "Strap", 1)
    for x, y, s, a in ((0.93, rows[1], 1.0, 0.0), (0.90, rows[4], 0.93, 0.35), (-0.92, rows[6], 1.02, -0.1), (0.52, rows[7], 0.96, 0.1), (0.93, rows[7], 1.0, -0.2)):
        rider(x, y, s, a)
    # the driver's corner
    box(0.10, -5.03, FLOOR, 2.06, 0.34, 0.36, M("Cabin"), pick(0.08, 0), "Dash", 2)
    if not B.LOW:
        flat("light_dash", 0.40, 0.075, Matrix.Translation((0.62, -4.852, 1.115)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.radians(70), 4, "X"), "Traffic sheet lit", "Dials")
        steering(0.62, -4.66, 1.22, 0.235, 1.12)
        bench(0.62, -4.42, FLOOR + 0.20, 0.50, 0.66)
        driver(0.62, -4.08, FLOOR + 0.40, (0.62, -4.62, 1.20), 1.02)
        box(0.66, -3.62, FLOOR, 1.02, 0.03, 1.25, M("Cabin"), 0, "Cab wall")
    # ---- outside bits
    for y in (-2.2, 2.4):
        box(0, y, 2.845, 0.66, 0.66, 0.055, M("Body paint"), 0.020, "Roof hatch", 1)
    for q, y1 in ((1, -5.30), (-1, -5.34)):                    # mirrors on long arms
        p = Vector(f.P(q * 1.06, 2.40)[0])
        tube([tuple(p), (q * 1.20, -5.44, 2.46), (q * 1.34, -5.42, 2.36), (q * 1.345, -5.40, 2.16)], 0.015, M("Black trim"), "Mirror arm", res=pick(1, 0))
        k = box(q * 1.35, -5.395, 1.80, 0.20, 0.075, 0.37, M("Black trim"), 0.030, "Mirror", pick(2, 1))
        mesh([(q * 1.35 + a * 0.082, -5.3555, z) for a, z in ((-1, 1.835), (1, 1.835), (1, 2.135), (-1, 2.135))], [(3, 2, 1, 0)], M("Chrome"), "Mirror glass")
    for x0, x1 in ((0.98, 0.32), (-0.18, -0.84)):              # wipers lie on the flat screen
        q = [Vector(f.P(x0 + (x1 - x0) * k, 1.215 + 0.13 * k)[0]) + Vector((0, -0.018, 0)) for k in (0, 0.5, 1)]
        tube([tuple(k) for k in q], 0.009, M("Black trim"), "Wiper arm", res=0)
    under(-4.95, 5.05, 1.36, z=0.30, h=0.34, exhaust=(0.72, 5.36, 0.045))
    for q, d in ((1, "l"), (-1, "r")):
        wheel("f" + d, q * 1.065, FRONT, R, width=0.27, rim=0.285, style="truck")
        wheel("r" + d, q * 1.065, REAR, R, width=0.27, rim=0.285, style="truck", twin_tyre=True)


if __name__ == "__main__":
    build("bus", model, 10000)
