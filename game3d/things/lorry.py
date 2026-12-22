"""Fish Quay Ice: a seven-metre Hollin box lorry, cab over the front axle, a white cold box with a chiller on its brow, twin wheels behind.  See _body.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _body as B  # noqa: E402
from _body import *  # noqa: E402,F401,F403

FRONT, REAR, R = -2.45, 1.45, 0.42
TUCK = (0.14, 0.050, 0.012, 0.0, 0.012, 0.032)
Z = (0.53, 0.520, 0.68, 0.98, 1.235, 1.262)
X, Y0, Y1, Z0, Z1 = 1.165, -1.56, 3.40, 0.98, 3.06        # the box


def cab():
    f = Mask(-1, [(0.40, -3.360), (0.70, -3.415), (1.00, -3.415), (1.35, -3.36)], [(0, 0), (0.60, 0.018), (0.85, 0.065), (1.04, 0.150)], 0.12, 0.14)
    r = Mask(1, [(0.40, -1.700), (2.40, -1.715)], [(0, 0), (0.80, 0.008), (1.04, 0.045)], 0.2, 0.12)
    rails = [[f.on(0.86, 0.54), f.on(0.93, 0.55), f.on(0.965, 0.69), f.on(0.975, 0.95), f.on(0.960, 1.140), f.on(0.930, 1.160), f.on(0.76, 1.186), f.on(0, 1.205)],
             ring(-3.24, 1.030, (0.53, 0.53, 0.68, 0.96, 1.200, 1.225), (0.850, -3.285, 1.268), (0, -3.350, 1.288), TUCK, (0, 0, 0, -0.01, -0.02, -0.03)),
             ring(-2.86, 1.048, Z, (0.875, -2.90, 2.120), (0, -3.00, 2.215), TUCK),
             ring(-2.30, 1.050, Z, (0.890, -2.30, 2.185), (0, -2.30, 2.290), TUCK),
             ring(-1.775, 1.046, Z, (0.880, -1.785, 2.180), (0, -1.785, 2.285), TUCK),
             [r.on(0.88, 0.55), r.on(0.965, 0.55), r.on(1.005, 0.69), r.on(1.018, 0.98), r.on(1.006, 1.230), r.on(0.985, 1.255), r.on(0.845, 2.145), r.on(0, 2.245)]]
    bt = [0, 0.055, [0.25] * 6 + [0.10, 0.11], 0.22, 0.030, 0]
    bv = [0, 0.030, 0.10, 0.060, 0.030, 0.026, 0.110, 0.45]
    return Loft(rails, bt, bv, 3, 4, [(FRONT, R, 0.470, 0.012, 0.08)]), f, r


def cargo():
    """The cold box: smooth white panels held in dull metal rails, a roll-up door behind."""
    white, steel, dark = M("Traffic sheet"), M("Steel"), M("Black trim")
    y, d = (Y0 + Y1) / 2, Y1 - Y0
    # panels with a little belly, so the street lamps slide along them
    ys, zs = np.linspace(Y0 + 0.03, Y1 - 0.03, pick(11, 5)), np.linspace(Z0 + 0.02, Z1 - 0.02, pick(6, 3))

    def belly(a, b):                                           # straight between the panel's own lines, so what is laid on it follows it exactly
        def g(c, d_):
            return X - 0.012 + 0.016 * (1 - ((c - y) / (d / 2)) ** 4) * (1 - ((d_ - (Z0 + Z1) / 2) / (Z1 - Z0) * 2) ** 4)
        return float(np.interp(b, zs, [np.interp(a, ys, [g(c, d_) for c in ys]) for d_ in zs]))
    for q in (-1, 1):
        V = [(q * belly(a, b), a, b) for b in zs for a in ys]
        n = len(ys)
        F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)[::q] for j in range(len(zs) - 1) for i in range(n - 1)]
        picture(mesh(V, F, white, "Side panel", smooth=180), "c_white", (1, 2))
    xs = np.linspace(-X + 0.02, X - 0.02, pick(7, 4))
    n = len(xs)
    V = [(a, b, Z1 + 0.030 * (1 - (a / X) ** 2)) for b in (Y0 + 0.02, Y1 - 0.02) for a in xs]
    picture(mesh(V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], white, "Roof", smooth=180), "c_white", (0, 1))
    picture(mesh([(-X + 0.02, Y0 + 0.012, Z0), (X - 0.02, Y0 + 0.012, Z0), (X - 0.02, Y0 + 0.012, Z1), (-X + 0.02, Y0 + 0.012, Z1)], [(0, 1, 2, 3)], white, "Bulkhead"), "c_white", (0, 2))
    e = pick(2, 1)
    for q in (-1, 1):
        box(q * (X - 0.012), y, Z1 - 0.055, 0.060, d, 0.085, steel, 0.022, "Top rail", e)
        box(q * (X - 0.012), y, Z0 - 0.045, 0.050, d, 0.120, steel, 0.008, "Bottom rail", 1)
        for b in (Y0 + 0.025, Y1 - 0.030):
            box(q * (X - 0.014), b, Z0 - 0.04, 0.062, 0.070, Z1 - Z0 + 0.06, steel, 0.022, "Corner post", e)
    box(0, Y0 + 0.020, Z1 - 0.050, 2 * X - 0.05, 0.060, 0.080, steel, 0.022, "Front rail", e)
    box(0, y, Z0 - 0.050, 2 * X - 0.06, d - 0.04, 0.040, dark, 0, "Box floor")
    # the back: a frame, slats, a handle, a strap
    box(0, Y1 - 0.030, Z1 - 0.165, 2 * X - 0.05, 0.070, 0.200, steel, 0.012, "Door head", 1)
    box(0, Y1 - 0.020, Z0 - 0.060, 2 * X - 0.02, 0.090, 0.110, steel, 0.012, "Door sill", 1)
    n = pick(11, 6)
    a, b = Z0 + 0.05, Z1 - 0.165
    h = (b - a) / n
    V, F = [], []
    for i in range(n):
        for z, o in ((0.0, 0.0), (0.10, 0.012), (0.90, 0.012), (1.0, 0.0)):
            V += [(s * (X - 0.045), Y1 - 0.055 + o, a + (i + z) * h) for s in (-1, 1)]
    F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(4 * n - 1)]
    picture(mesh(V, F, white, "Slats", smooth=20), "c_white", (0, 2))
    for i in range(1, n):
        box(0, Y1 - 0.055, a + i * h - 0.004, 2 * X - 0.10, 0.006, 0.008, dark, 0, "Slat gap")
    box(0, Y1 - 0.030, a + 0.02, 0.34, 0.040, 0.050, steel, 0.008, "Door handle", 1)
    box(0.34, Y1 - 0.034, a - 0.03, 0.035, 0.012, 0.30, dark, 0, "Strap")
    for q in (-1, 1):
        for x in (0.98,):
            flat("lens_red", 0.115, 0.045, upright(q * x, Y1 + 0.0065, Z1 - 0.075, 1), "Red lens", "Red lens")
    # what it says on the sides
    for q in (-1, 1):
        for cell, a, b, z0, z1 in (("fish_quay", -1.32, 1.56, 1.62, 2.42), ("ice", 1.74, 3.084, 1.62, 2.42)):
            if q < 0:                                          # read from the kerb the words run the other way along the lorry
                a, b = Y0 + Y1 - b, Y0 + Y1 - a
            ya, za = sorted({a, b, *(c for c in ys if a < c < b)}), sorted({z0, z1, *(c for c in zs if z0 < c < z1)})
            g = [(q * (belly(c, e_) + pick(0.0015, 0.0045)), c, e_) for e_ in za for c in ya]
            m = len(ya)
            k = mesh(g, [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i)[::q] for j in range(len(za) - 1) for i in range(m - 1)], white, "Lettering", smooth=180)
            picture(k, cell, (1, 2), flip=q < 0)
    # the chiller on the brow, over the cab
    k = box(0, Y0 - 0.165, 2.44, 1.42, 0.35, 0.52, M("Traffic sheet"), 0.045, "Chiller", pick(3, 1))
    picture(k, "c_white", (0, 2))
    box(0, Y0 - 0.342, 2.53, 1.10, 0.012, 0.32, dark, 0.004, "Chiller grille", 1)
    for i in range(pick(8, 4)):
        box(0, Y0 - 0.350, 2.548 + i * pick(0.037, 0.080), 1.06, 0.010, 0.010, steel, 0, "Chiller slat")


def model():
    views(7.0, 3.1)
    shot("night", (-2.9, 12.4, 1.55), (0.1, 3.0, 1.45), 34, {"brake": 1, "blink": 1})
    shot("rear34", (-5.4, 9.6, 1.65), (0, 0.4, 1.45), 38, {"brake": 0, "blink": 0})
    shot("side", (12.6, 0, 1.5), (0, 0, 1.5), 48, {"brake": 0, "blink": 0})
    M("Body paint", (0.030, 0.085, 0.130))
    car = Car(*cab())
    L, f, r = car.loft, car.front, car.rear
    t, v = L.tk, L.vk
    car.arch(FRONT, R, 0.485, "Black trim", deep=0.60)
    car.screen = (t[1] + 0.055, t[2] - 0.050)
    car.pane(L, car.top(*car.screen, v[6] + 0.050, 0.09), car.holes, None, 0.032, True, step=0.2)
    car.window(car.house(-3.20, -2.020, 0.0, 0.0, top=0.095, foot=0.030), 0.055)
    car.door(around(car.house(-3.095, -1.945, 0.0, 0.0, low=0.70, top=0.050), (FRONT, R), 0.555), 0.045)
    car.pane(r, rect(-0.40, 0.40, 1.50, 2.00, 0.06), car.rh, None, 0.026)
    # the face
    g = rect(-0.560, 0.560, 0.880, 1.080, 0.020)
    car.fh.append(g)
    skin(f, M("Black trim"), g, off=-0.050, step=0.4, name="Grille back")
    strip(f, g, [(-0.012, 0.0), (-0.009, 0.008), (0.0, 0.007), (0.004, -0.050)], M("Black trim"), "Grille frame")
    for i in range(4):
        strip(f, [(-0.558, 0.915 + i * 0.043), (0.558, 0.915 + i * 0.043)], [(0.010, -0.04), (0.007, 0.0), (-0.007, 0.0), (-0.010, -0.04)], M("Black trim"), "Grille bar", False, 0.3)
    flat("b_lorry", 0.40, 0.062, car.spot(f, 0, 1.128, 0.003))
    b = [(0.012, 0.130), (0.070, 0.122), (0.100, 0.090), (0.104, 0.0), (0.094, -0.100), (0.060, -0.135), (0.0, -0.145)]
    car.bumper(f, 0.560, -3.00, b, M("Steel"))
    y = float(f.y(0.72, 0.58)) - 0.098
    for q in (-1, 1):                                          # its lamps sit in the bumper
        box(q * 0.715, y + 0.022, 0.485, 0.36, 0.050, 0.170, M("Black trim"), 0.012, "Lamp box", 1)
    m = Mask(-1, [(0, y - 0.006), (2, y - 0.006)], [(0, 0), (1.2, 0)])
    lens(car, m, 0.555, 0.765, 0.500, 0.640, "Headlamp", "lens_head", 0.012, 0.010)
    lens(car, m, 0.777, 0.880, 0.500, 0.640, "Amber lens", "lens_amber", 0.012, 0.008)
    plate(f, 0, 0.490, "plate_lorry", y=float(f.y(0, 0.55)) - 0.106, w=0.34)
    handle(car, -2.085, 1.130)
    wipers(car, (((0.10, 0.03), (0.74, 0.08)), ((-0.60, 0.03), (0.02, 0.07))))
    p = Vector(L.P(*L.inv(-3.02, 1.90)[0])[0])
    for q in (-1, 1):                                          # tall mirrors out on brackets, wide enough to see past the box
        for z in (1.98, 1.42):
            s = Vector(L.P(*L.inv(-3.02 if z > 1.6 else -3.12, z if z < 1.6 else 1.90)[0])[0])
            tube([(q * (s.x - 0.02), s.y, s.z), (q * 1.19, -3.14, z), (q * 1.25, -3.14, z - (0.05 if z > 1.6 else -0.05))], 0.012, M("Black trim"), "Mirror arm", res=pick(1, 0))
        box(q * 1.25, -3.15, 1.46, 0.20, 0.070, 0.48, M("Black trim"), 0.028, "Mirror", pick(2, 1))
        mesh([(q * 1.25 + a * 0.082, -3.1135, z) for a, z in ((-1, 1.50), (1, 1.50), (1, 1.90), (-1, 1.90))], [(3, 2, 1, 0)], M("Chrome"), "Mirror glass")
    car.panels(0.38, 22)
    car.lining(t[2] - 0.15, L.end - 0.05, v[5])
    cabin(-3.20, -1.76, 1.80, 0.86, -2.86, 1.290, [(-2.50, "pair")], wheel_x=0.48, seat_z=0.94, tall=1.03)
    cargo()
    # ---- under it: two long rails, a tank, a battery box, mudguards, the bar at the back with its lamps
    dark, steel = M("Black trim"), M("Steel")
    for q in (-1, 1):
        box(q * 0.40, 0.55, 0.700, 0.080, 5.60, 0.200, dark, 0, "Chassis rail")
        for yy in ((-1.2, -0.3, 0.6, 2.3, 3.1) if not B.LOW else (0.6,)):
            box(0 if q > 0 else 0.0, yy, 0.880, 2.20, 0.070, 0.060, dark, 0, "Cross bearer") if q > 0 else None
        box(q * 1.10, REAR + 0.545, 0.300, 0.30 if q else 0, 0.012, 0.56, dark, 0, "Mudflap")
        box(q * 1.01, REAR, 0.880, 0.34, 1.02, 0.030, dark, 0.010, "Mudguard", 1)
        for z in (0.50, 0.70):                                 # side guards
            box(q * 1.10, -0.22, z, 0.030, 1.96, 0.075, steel, 0.008, "Side guard", 1)
        for yy in (-1.05, 0.60):
            box(q * 1.075, yy, 0.480, 0.030, 0.050, 0.46, dark, 0, "Guard post")
    k = lathe([(0.001, -0.44), (0.23, -0.44), (0.25, -0.42), (0.25, 0.42), (0.23, 0.44), (0.001, 0.44)], steel, "Tank", pick(20, 10), 42, loc=(0, 0, 0))
    k.location, k.rotation_euler = (0.80, -0.55, 0.620), (math.pi / 2, 0, 0)
    box(-0.78, -0.75, 0.440, 0.46, 0.62, 0.38, dark, 0.020, "Battery box", 1)
    box(0, Y1 - 0.10, 0.440, 2.06, 0.090, 0.150, steel, 0.012, "Rear bar", 1)
    for q in (-1, 1):
        box(q * 0.52, Y1 - 0.12, 0.560, 0.07, 0.07, 0.36, dark, 0, "Bar hanger")
        box(q * 0.800, Y1 - 0.046, 0.448, 0.44, 0.030, 0.134, dark, 0.008, "Lamp box", 1)
    m = Mask(1, [(0, Y1 - 0.029), (2, Y1 - 0.029)], [(0, 0), (1.2, 0)])
    lens(car, m, 0.880, 1.005, 0.460, 0.570, "Red lens", "lens_red", 0.010, 0.010)
    lens(car, m, 0.745, 0.870, 0.460, 0.570, "Brake lens", "lens_red", 0.010, 0.010)
    lens(car, m, 0.595, 0.735, 0.460, 0.570, "Amber lens", "lens_amber", 0.010, 0.010)
    plate(m, 0, 0.440, "plate_lorry", y=Y1 - 0.050, w=0.34)
    tube([(-0.60, 1.0, 0.60), (-0.60, 2.4, 0.60), (-0.62, 2.85, 0.56), (-0.64, 3.12, 0.50)], 0.040, steel, "Exhaust", res=pick(1, 0))
    for q, d in ((1, "l"), (-1, "r")):
        wheel("f" + d, q * 0.905, FRONT, R, width=0.225, rim=0.235, style="truck")
        wheel("r" + d, q * 1.010, REAR, R, width=0.225, rim=0.235, style="truck", twin_tyre=True)


if __name__ == "__main__":
    build("lorry", model, 7000)
