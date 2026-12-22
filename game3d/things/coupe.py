"""The Vesperine: a long-nosed two-door from about 1974, low, with a fast tail and four round lamps. Somebody still loves it.  See _body.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _body import *  # noqa: E402,F401,F403

FRONT, REAR, R = -1.35, 1.15, 0.31


def shell():
    f = Mask(-1, [(0.15, -2.06), (0.40, -2.10), (0.52, -2.125), (0.66, -2.150), (0.76, -2.155)], [(0, 0), (0.35, 0.015), (0.62, 0.060), (0.85, 0.165)], 0.06, 0.18)
    r = Mask(1, [(0.15, 2.04), (0.42, 2.105), (0.62, 2.130), (0.78, 2.135), (0.90, 2.12)], [(0, 0), (0.42, 0.014), (0.66, 0.055), (0.86, 0.130)], 0.06, 0.18)
    tuck = (0.17, 0.070, 0.022, 0.0, 0.045, 0.110)
    rails = [[f.on(0.55, 0.235), f.on(0.62, 0.245), f.on(0.665, 0.375), f.on(0.690, 0.530), f.on(0.665, 0.655), f.on(0.62, 0.676), f.on(0.42, 0.692), f.on(0, 0.700)],
             ring(-1.90, 0.790, (0.215, 0.215, 0.375, 0.555, 0.700, 0.724), (0.44, -2.09, 0.728), (0, -2.135, 0.735), tuck, (0, 0, -0.02, -0.04, -0.07, -0.10)),
             ring(-1.35, 0.850, (0.20, 0.185, 0.375, 0.615, 0.800, 0.828), (0.46, -1.35, 0.812), (0, -1.38, 0.838), tuck),
             ring(-0.42, 0.846, (0.20, 0.185, 0.375, 0.630, 0.822, 0.852), (0.625, -0.42, 0.878), (0, -0.56, 0.902), tuck),
             ring(0.16, 0.842, (0.20, 0.185, 0.375, 0.635, 0.828, 0.858), (0.520, 0.20, 1.222), (0, 0.10, 1.262), tuck),
             ring(0.62, 0.850, (0.20, 0.185, 0.375, 0.640, 0.842, 0.872), (0.520, 0.62, 1.228), (0, 0.62, 1.278), tuck),
             ring(1.02, 0.862, (0.20, 0.185, 0.375, 0.655, 0.866, 0.896), (0.500, 1.00, 1.170), (0, 1.02, 1.222), tuck),
             ring(1.60, 0.850, (0.215, 0.205, 0.380, 0.660, 0.868, 0.892), (0.545, 1.76, 0.915), (0, 1.80, 0.930), tuck),
             ring(1.96, 0.805, (0.235, 0.235, 0.390, 0.645, 0.846, 0.868), (0.480, 2.070, 0.890), (0, 2.115, 0.900), tuck, (0, 0, 0.01, 0.02, 0.04, 0.065)),
             [r.on(0.56, 0.255), r.on(0.62, 0.265), r.on(0.665, 0.39), r.on(0.695, 0.62), r.on(0.665, 0.795), r.on(0.62, 0.818), r.on(0.44, 0.840), r.on(0, 0.848)]]
    bt = [0, 0.070, 0.45, [0.3] * 6 + [0.045, 0.045], [0.3] * 6 + [0.12, 0.13], 0.30, 0.30, [0.3] * 6 + [0.08, 0.08], 0.035, 0]
    bv = [0, 0.035, 0.12, 0.060, 0.040, 0.026, 0.090, 0.36]
    return Loft(rails, bt, bv, 4, 4, [(FRONT, R, 0.340, 0.020, 0.10), (REAR, R, 0.340, 0.022, 0.10)]), f, r


def model():
    views(4.4, 1.28)
    M("Body paint", (0.26, 0.095, 0.012))
    car = Car(*shell())
    L, f, r = car.loft, car.front, car.rear
    t, v = L.tk, L.vk
    car.arch(FRONT, R, 0.350); car.arch(REAR, R, 0.350)
    car.screen = (t[3] + 0.045, t[4] - 0.045)
    car.pane(L, car.top(*car.screen, v[6] + 0.046, 0.08), car.holes, "Chrome", 0.018, True, step=0.2)
    car.pane(L, car.top(t[6] + 0.040, t[7] - 0.070, v[6] + 0.060, 0.09), car.holes, "Chrome", 0.018, True, step=0.2)
    car.window(car.house(-0.45, 0.690, 0.0, 0.02, top=0.044), 0.030, "Chrome")
    car.window(car.house(0.775, 1.330, 0.02, -0.18, top=0.050), 0.040, "Chrome")
    car.door(car.house(-0.350, 0.732, low=0.250, top=0.018), 0.045)
    car.gap(L, car.top(t[1] + 0.075, t[3] - 0.030, (v[6] - 0.02, v[6] + 0.0), 0.06), car.rings, True)
    car.gap(L, car.top(t[7] + 0.030, t[8] - 0.030, (v[6] - 0.02, v[6] + 0.0), 0.05), car.rings, True)
    # nose: a slim oval mouth, two lamps a side in black pits
    g = rect(-0.560, 0.560, 0.490, 0.640, 0.060, 6)
    car.fh.append(g)
    skin(f, M("Black trim"), g, off=-0.060, step=0.3, name="Grille back")
    strip(f, g, [(-0.012, 0.0), (-0.009, 0.009), (0.0, 0.007), (0.006, -0.060)], M("Chrome"), "Grille frame")
    for i in range(pick(5, 2)):
        z = 0.517 + i * pick(0.024, 0.09)
        strip(f, [(-0.270, z), (0.270, z)], [(0.004, -0.05), (0.003, -0.016), (-0.003, -0.016), (-0.004, -0.05)], M("Chrome"), "Grille bar", False, 0.3)
    for x in (0.330, 0.475):
        at_both(lambda q: round_lamp(car.spot(f, q * x, 0.565, -0.042), 0.058, deep=0.030))
    lens(car, f, 0.460, 0.590, 0.345, 0.385, "Amber lens", "lens_amber", 0.012, 0.005)
    b = [(0.014, 0.034), (0.052, 0.030), (0.066, 0.014), (0.066, -0.014), (0.052, -0.030), (0.010, -0.036)]
    car.bumper(f, 0.430, -1.72, b, M("Chrome")); car.bumper(r, 0.470, 1.55, b, M("Chrome"))
    for m, y in ((f, -1), (r, 1)):
        for q in (-1, 1):
            c = m.P(q * 0.33, 0.45)[0]
            box(c[0], c[1] + y * 0.062, 0.385 if y < 0 else 0.425, 0.034, 0.040, 0.105, M("Chrome"), 0.013, "Overrider", 1)
    plate(f, 0, 0.262, "plate3", y=float(f.y(0, 0.33)) - 0.030)
    # tail: a black panel with round lamps
    p = rect(-0.625, 0.625, 0.585, 0.765, 0.035)
    car.rh.append(p)
    skin(r, M("Black trim"), p, off=-0.018, step=0.3, name="Tail panel")
    strip(r, p, [(-0.008, 0.0), (-0.005, 0.005), (0.002, 0.003), (0.004, -0.018)], M("Chrome"), "Tail panel rim")
    for x, kind, cell in ((0.545, "Red lens", "lens_red"), (0.415, "Brake lens", "lens_red"), (0.290, "Amber lens", "lens_amber")):
        at_both(lambda q: round_lamp(car.spot(r, q * x, 0.675, -0.016), 0.049 if x > 0.3 else 0.042, kind, cell, deep=0.024))
    plate(r, 0, 0.592, "plate3", y=float(r.y(0, 0.67)) - 0.014)
    flat("b_coupe", 0.17, 0.026, car.spot(r, 0.0, 0.800, 0.002))
    # a crease of chrome along the sill, vents behind the front wheel
    twin(strip(L, L.level(0.262, -0.96, 0.76, pick(14, 5)), [(0.010, 0.0), (0.008, 0.007), (-0.008, 0.007), (-0.010, 0.0)], M("Chrome"), "Sill strip", False, 0.4, True))
    strip(L, L.level(0.262, -0.96, 0.76, pick(14, 5)), [(0.010, 0.0), (0.008, 0.007), (-0.008, 0.007), (-0.010, 0.0)], M("Chrome"), "Sill strip", False, 0.4, True)
    for i in range(3):
        y = -0.79 + i * 0.075
        l = car.side(soften([(y, 0.545), (y + 0.022, 0.545), (y + 0.052, 0.665), (y + 0.030, 0.665)], 0.003, 1), 0.2)
        car.holes.append(l)
        for o in (skin(L, M("Black trim"), l, off=-0.016, step=0.4, name="Wing vent"), strip(L, l, [(-0.005, 0.0), (-0.002, 0.004), (0.002, -0.016)], M("Black trim"), "Wing vent")):
            twin(o)
    handle(car, 0.625, 0.755, m="Chrome", w=0.12, h=0.020)
    door_mirror(car, -0.20, 0.865, m="Chrome", w=0.13, h=0.085, out=0.075)
    wipers(car, (((0.08, 0.03), (0.54, 0.12)), ((-0.42, 0.03), (0.02, 0.11))), m="Chrome")
    car.panels()
    car.lining(t[3] + 0.02, t[7] - 0.02)
    cabin(-0.65, 1.72, 1.28, 0.25, -0.18, 0.855, [(0.24, "pair"), (0.88, "bench")], wheel_x=0.34, seat_z=0.27, tall=0.94, shelf=(1.35, 1.75, 0.850))
    under(-1.92, 1.95, 1.12, z=0.165, exhaust=(-0.36, 2.10, 0.026))
    under(1.4, 1.9, 0.8, z=0.165, exhaust=(-0.27, 2.10, 0.026))
    wheels(FRONT, REAR, 1.43, R, width=0.20, style="alloy")


if __name__ == "__main__":
    build("coupe", model, 7000)
