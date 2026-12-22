"""The Ostrel, in the colours of Harbour Cabs: a big square saloon from the 1970s that will be driven until it falls apart. Cream over dark red, a lit sign on the roof.  See _body.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _body import *  # noqa: E402,F401,F403

FRONT, REAR, R = -1.50, 1.36, 0.32


def shell():
    f = Mask(-1, [(0.15, -2.30), (0.45, -2.335), (0.62, -2.34), (0.78, -2.33), (0.90, -2.31)], [(0, 0), (0.50, 0.012), (0.78, 0.040), (0.95, 0.085)], 0.06, 0.14)
    r = Mask(1, [(0.15, 2.28), (0.45, 2.33), (0.70, 2.335), (0.90, 2.315), (1.00, 2.29)], [(0, 0), (0.50, 0.010), (0.78, 0.035), (0.95, 0.075)], 0.06, 0.14)
    tuck = (0.17, 0.062, 0.016, 0.0, 0.022, 0.072)
    rails = [[f.on(0.66, 0.245), f.on(0.76, 0.255), f.on(0.80, 0.42), f.on(0.815, 0.64), f.on(0.795, 0.792), f.on(0.75, 0.804), f.on(0.56, 0.820), f.on(0, 0.832)],
             ring(-2.21, 0.890, (0.23, 0.235, 0.42, 0.66, 0.822, 0.838), (0.60, -2.285, 0.866), (0, -2.315, 0.884), tuck, (0, 0, -0.01, -0.02, -0.03, -0.045)),
             ring(-1.50, 0.915, (0.22, 0.21, 0.42, 0.70, 0.885, 0.904), (0.63, -1.50, 0.926), (0, -1.52, 0.954), tuck),
             ring(-0.86, 0.920, (0.22, 0.21, 0.42, 0.71, 0.918, 0.944), (0.715, -0.84, 0.975), (0, -0.95, 0.990), tuck),
             ring(-0.34, 0.922, (0.22, 0.21, 0.42, 0.72, 0.928, 0.955), (0.640, -0.31, 1.430), (0, -0.40, 1.478), tuck),
             ring(0.42, 0.922, (0.22, 0.21, 0.42, 0.72, 0.932, 0.959), (0.655, 0.42, 1.458), (0, 0.42, 1.512), tuck),
             ring(1.18, 0.920, (0.22, 0.21, 0.42, 0.72, 0.934, 0.961), (0.640, 1.17, 1.432), (0, 1.25, 1.482), tuck),
             ring(1.55, 0.912, (0.23, 0.22, 0.42, 0.72, 0.934, 0.961), (0.705, 1.52, 0.985), (0, 1.62, 0.998), tuck),
             ring(2.20, 0.885, (0.25, 0.25, 0.43, 0.71, 0.918, 0.940), (0.600, 2.275, 0.962), (0, 2.310, 0.976), tuck, (0, 0, 0.01, 0.015, 0.025, 0.04)),
             [r.on(0.66, 0.265), r.on(0.74, 0.275), r.on(0.785, 0.43), r.on(0.805, 0.69), r.on(0.785, 0.880), r.on(0.74, 0.896), r.on(0.55, 0.914), r.on(0, 0.924)]]
    bt = [0, 0.045, 0.40, [0.3] * 6 + [0.040, 0.040], [0.3] * 6 + [0.09, 0.10], 0.42, [0.3] * 6 + [0.10, 0.11], [0.3] * 6 + [0.040, 0.040], 0.038, 0]
    bv = [0, 0.035, 0.13, 0.035, 0.020, 0.018, 0.065, 0.45]
    return Loft(rails, bt, bv, 5, 4, [(FRONT, R, 0.360, 0.012, 0.07), (REAR, R, 0.360, 0.012, 0.07)]), f, r


def model():
    views(4.9, 1.6)
    M("Body paint", (0.58, 0.49, 0.33))
    car = Car(*shell())
    L, f, r = car.loft, car.front, car.rear
    t, v = L.tk, L.vk
    car.arch(FRONT, R, 0.370, "Chrome"); car.arch(REAR, R, 0.370, "Chrome")
    car.screen = (t[3] + 0.045, t[4] - 0.045)
    car.pane(L, car.top(*car.screen, v[6] + 0.050, 0.08), car.holes, "Chrome", 0.018, True, step=0.2)
    car.pane(L, car.top(t[6] + 0.050, t[7] - 0.050, v[6] + 0.070, 0.08), car.holes, "Chrome", 0.018, True, step=0.2)
    car.window(car.house(-0.90, 0.215, top=0.052), 0.030, "Chrome")
    car.window(car.house(0.300, 1.27, 0.0, -0.06, top=0.052), 0.040, "Chrome")
    car.door(car.house(-0.80, 0.252, low=0.275, top=0.020), 0.040)
    car.door(around(car.house(0.262, 1.27, 0.0, 0.03, low=0.275, top=0.020), (REAR, R), 0.430), 0.040)
    car.gap(L, car.top(t[1] + 0.045, t[3] - 0.030, (v[6] - 0.03, v[6] - 0.02), 0.05), car.rings, True)
    car.gap(L, car.top(t[7] + 0.045, t[8] - 0.030, (v[6] - 0.02, v[6] - 0.03), 0.05), car.rings, True)
    # the nose: one long chromed mouth with four round lamps in it
    g = rect(-0.760, 0.760, 0.590, 0.775, 0.022)
    car.fh.append(g)
    skin(f, M("Black trim"), g, off=-0.040, step=0.3, name="Grille back")
    strip(f, g, [(-0.016, 0.0), (-0.013, 0.012), (-0.002, 0.012), (0.004, -0.040)], M("Chrome"), "Grille frame")
    for i in range(pick(6, 3)):
        z = 0.612 + i * pick(0.0275, 0.066)
        strip(f, [(-0.385, z), (0.385, z)], [(0.006, -0.03), (0.004, -0.002), (-0.004, -0.002), (-0.006, -0.03)], M("Chrome"), "Grille bar", False, 0.3)
    for x in (0.470, 0.650):
        at_both(lambda q: round_lamp(car.spot(f, q * x, 0.683, -0.034), 0.068, deep=0.032))
    lens(car, f, 0.560, 0.740, 0.505, 0.555, "Amber lens", "lens_amber", 0.012, 0.006, frame="Chrome")
    b = [(0.030, 0.062), (0.085, 0.056), (0.112, 0.034), (0.118, 0.0), (0.110, -0.040), (0.080, -0.066), (0.020, -0.080)]
    car.bumper(f, 0.420, -1.92, b, M("Chrome")); car.bumper(r, 0.440, 1.80, b, M("Chrome"))
    for m, y in ((f, -1), (r, 1)):                           # rubber-faced overriders
        for q in (-1, 1):
            c = m.P(q * 0.42, 0.42)[0]
            box(c[0], c[1] + y * 0.112, 0.330, 0.050, 0.050, 0.170, M("Black trim"), 0.016, "Overrider", 1)
    plate(f, 0, 0.345, "plate_taxi", y=float(f.y(0, 0.43)) - 0.120)
    # the tail: wide flat lamps, the plate in the middle of the boot
    lens(car, r, 0.610, 0.775, 0.665, 0.800, "Red lens", "lens_red", 0.010, 0.006, frame="Chrome")
    lens(car, r, 0.490, 0.592, 0.665, 0.800, "Brake lens", "lens_red", 0.010, 0.006, frame="Chrome")
    lens(car, r, 0.370, 0.472, 0.735, 0.800, "Amber lens", "lens_amber", 0.010, 0.005)
    lens(car, r, 0.370, 0.472, 0.665, 0.727, "Lamp glass", "lens_clear", 0.010, 0.005)
    plate(r, 0, 0.650, "plate_taxi")
    car.gap(r, rect(-0.345, 0.345, 0.545, 0.895, 0.03), car.rr)
    flat("b_taxi", 0.17, 0.026, car.spot(r, 0.230, 0.858, 0.002))
    # two colours, with a bright strip where they meet
    split = float(L.inv(0.3, 0.700)[0, 1])
    for a, c in ((-2.13, -0.01), (0.0, 2.12)):
        o = strip(L, [(k, split) for k in np.linspace(L.t_at(3, a), L.t_at(3, c), pick(8, 5))], [(0.009, 0.0), (0.007, 0.007), (-0.007, 0.007), (-0.009, 0.0)], M("Chrome"), "Waist strip", False, 0.4, True)
        twin(o)
    handle(car, 0.125, 0.830, m="Chrome"); handle(car, 1.120, 0.835, m="Chrome")
    decal(L, "fare", car.side(rect(-0.62, 0.00, 0.765, 0.875, 0.004), 0.3), (1, 2), both=True)
    decal(L, "fleet", car.side(rect(1.80, 1.98, 0.570, 0.655, 0.004), 0.3), (1, 2), both=True)
    door_mirror(car, -0.68, 0.955, m="Chrome", w=0.16, h=0.10)
    wipers(car, (((0.10, 0.03), (0.66, 0.10)), ((-0.50, 0.03), (0.04, 0.09))))
    # the sign
    z = 1.512
    box(0, 0.10, z - 0.006, 0.46, 0.17, 0.030, M("Black trim"), 0.008, "Sign foot", 1)
    k = mesh([(sx * w, 0.10 + sy * d, h) for h, w, d in ((z + 0.024, 0.215, 0.070), (z + 0.155, 0.195, 0.036)) for sy in (-1, 1) for sx in (-1, 1)],
             [(0, 1, 5, 4), (3, 2, 6, 7), (2, 0, 4, 6), (1, 3, 7, 5), (4, 5, 7, 6)], M("Traffic sheet lit"), "Taxi sign")
    picture(k, "light_warm", (0, 1))
    for q in (-1, 1):
        flat("taxi_sign", 0.385, 0.118, Matrix.Translation((0, 0.10 + q * 0.0545, z + 0.090)) @ Matrix.Rotation(0 if q < 0 else math.pi, 4, "Z") @ Matrix.Rotation(math.radians(75.5), 4, "X"), "Traffic sheet lit", "Taxi sign")
    car.panels(0.48, 25, split=(split, "c_red"))
    car.lining(t[3] + 0.02, t[7] - 0.02)
    cabin(-1.05, 1.65, 1.46, 0.29, -0.60, 0.945, [(-0.16, "bench"), (0.76, "bench")], wheel_x=0.39, seat_z=0.40, shelf=(1.24, 1.68, 0.930))
    under(-2.14, 2.14, 1.28, z=0.19, exhaust=(-0.52, 2.30, 0.026))
    wheels(FRONT, REAR, 1.54, R, width=0.195, style="disc", face="Chrome")


if __name__ == "__main__":
    build("taxi", model, 7000)
