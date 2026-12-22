"""The Tender 20: a plain high-sided delivery van from the late 1990s, short sloping bonnet, black bumpers, two doors at the back. No name on it; it could be anybody's.  See _body.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _body import *  # noqa: E402,F401,F403

FRONT, REAR, R = -1.60, 1.30, 0.33
TUCK = (0.16, 0.060, 0.012, 0.0, 0.010, 0.026)


def shell():
    f = Mask(-1, [(0.20, -2.38), (0.45, -2.440), (0.68, -2.440), (0.95, -2.36)], [(0, 0), (0.48, 0.022), (0.76, 0.080), (0.96, 0.180)], 0.10, 0.18)
    r = Mask(1, [(0.20, 2.44), (0.50, 2.475), (1.10, 2.480), (2.10, 2.445)], [(0, 0), (0.70, 0.006), (0.86, 0.022), (0.97, 0.050)], 0.20, 0.08)
    z = (0.25, 0.245, 0.45, 0.77, 1.040, 1.068)
    rails = [[f.on(0.70, 0.265), f.on(0.80, 0.275), f.on(0.84, 0.45), f.on(0.855, 0.68), f.on(0.835, 0.845), f.on(0.79, 0.862), f.on(0.60, 0.884), f.on(0, 0.905)],
             ring(-2.27, 0.918, (0.25, 0.255, 0.45, 0.71, 0.895, 0.915), (0.66, -2.34, 0.952), (0, -2.40, 0.975), TUCK, (0, 0, -0.01, -0.02, -0.04, -0.05)),
             ring(-1.66, 0.955, (0.25, 0.245, 0.45, 0.76, 1.015, 1.042), (0.770, -1.72, 1.105), (0, -1.90, 1.135), TUCK),
             ring(-1.00, 0.965, z, (0.800, -0.94, 1.905), (0, -1.07, 1.985), TUCK),
             ring(0.10, 0.970, z, (0.835, 0.10, 1.985), (0, 0.10, 2.080), TUCK),
             ring(1.90, 0.968, z, (0.835, 1.90, 1.985), (0, 1.90, 2.078), TUCK),
             ring(2.40, 0.958, z, (0.822, 2.385, 1.965), (0, 2.385, 2.056), TUCK),
             [r.on(0.73, 0.28), r.on(0.84, 0.285), r.on(0.905, 0.46), r.on(0.925, 0.77), r.on(0.915, 1.035), r.on(0.898, 1.060), r.on(0.785, 1.925), r.on(0, 2.018)]]
    bt = [0, 0.060, [0.3] * 6 + [0.060, 0.060], [0.3] * 6 + [0.13, 0.14], 0.45, 0.20, 0.034, 0]
    bv = [0, 0.035, 0.14, 0.090, 0.040, 0.030, 0.170, 0.50]
    return Loft(rails, bt, bv, 4, 4, [(FRONT, R, 0.360, 0.014, 0.080), (REAR, R, 0.360, 0.014, 0.080)]), f, r


def model():
    views(5.0, 2.06)
    M("Body paint", (0.40, 0.41, 0.41))
    car = Car(*shell())
    L, f, r = car.loft, car.front, car.rear
    t, v = L.tk, L.vk
    car.arch(FRONT, R, 0.370, "Black trim"); car.arch(REAR, R, 0.370, "Black trim")
    car.screen = (t[2] + 0.050, t[3] - 0.050)
    car.pane(L, car.top(*car.screen, v[6] + 0.050, 0.10), car.holes, None, 0.030, True, step=0.2)
    car.window(car.house(-1.72, -0.420, 0.0, 0.0, top=0.115, foot=0.035), 0.060)
    car.door(clip(around(car.house(-1.560, -0.345, 0.0, 0.0, low=0.300, top=0.060), (FRONT, R), 0.435), (0, 0.315), (1, 0.315)), 0.050)
    car.gap(L, car.top(t[1] + 0.030, t[2] - 0.025, (v[6] - 0.03, v[6] - 0.01), 0.07), car.rings, True)
    # the load space: pressed ribs in the sheet, a sliding door and its rail on the kerb side
    for a, b in ((-0.215, 0.640), (0.720, 1.450), (1.530, 2.270)):
        o = strip(L, car.side(soften([(a, 1.145), (b, 1.145), (b, 1.790), (a, 1.790)], 0.06, 3), 0.2), [(-0.016, 0.0002), (-0.006, 0.0065), (0.006, 0.0065), (0.016, 0.0002)], M("Body paint"), "Rib", fine=0.35)
        twin(o)
    q = rect(-0.265, 0.880, 0.330, 1.900, 0.06)
    car.other([strip(L, car.side(q, 0.2), [(-0.0035, 0.0018), (0.0035, 0.0018)], M("Black trim"), "Shut line", fine=0.3),
               strip(L, L.level(1.085, 0.86, 2.20, pick(9, 4)), [(0.016, 0.0012), (0.010, 0.0030), (-0.010, 0.0030), (-0.016, 0.0012)], M("Black trim"), "Door rail", False, 0.4)])
    R1 = car.on_side(-0.165, 1.000)
    car.other([stick(box(0, 0, 0.004, 0.13, 0.030, 0.024, M("Black trim"), 0.008, "Door handle", 1), R1)])
    handle(car, -0.460, 0.985)
    twin(strip(L, L.level(0.560, -1.19, 0.88, pick(12, 5)), [(0.040, 0.0), (0.034, 0.013), (-0.034, 0.013), (-0.040, 0.0)], M("Black trim"), "Side strip", False, 0.4, True))
    strip(L, L.level(0.560, -1.19, 0.88, pick(12, 5)), [(0.040, 0.0), (0.034, 0.013), (-0.034, 0.013), (-0.040, 0.0)], M("Black trim"), "Side strip", False, 0.4, True)
    # the face: a deep grey bumper with the plate in it, a slot of a grille, big slanting lamps
    b = [(0.012, 0.150), (0.070, 0.140), (0.095, 0.100), (0.098, 0.0), (0.090, -0.110), (0.060, -0.150), (0.0, -0.160)]
    car.bumper(f, 0.420, -2.02, b, M("Black trim"))
    g = rect(-0.420, 0.420, 0.655, 0.765, 0.030)
    car.fh.append(g)
    skin(f, M("Black trim"), g, off=-0.050, step=0.4, name="Grille back")
    strip(f, g, [(-0.010, 0.0), (-0.007, 0.006), (0.0, 0.005), (0.004, -0.050)], M("Black trim"), "Grille frame")
    for i in range(3):
        strip(f, [(-0.418, 0.683 + i * 0.027), (0.418, 0.683 + i * 0.027)], [(0.006, -0.04), (0.004, -0.004), (-0.004, -0.004), (-0.006, -0.04)], M("Black trim"), "Grille bar", False, 0.3)
    lens(car, f, 0.470, 0.700, 0.615, 0.785, "Headlamp", "lens_head", 0.030, 0.014)
    lens(car, f, 0.712, 0.800, 0.625, 0.785, "Amber lens", "lens_amber", 0.026, 0.010)
    plate(f, 0, 0.350, "plate5", y=float(f.y(0, 0.42)) - 0.098)
    # the back: two doors, a window in each, lamps up the corner posts
    for s in (-1, 1):
        x = sorted((s * 0.0035, s * 0.770))
        car.gap(r, rect(x[0], x[1], 0.430, 1.880, 0.030), car.rr)
        x = sorted((s * 0.075, s * 0.660))
        car.pane(r, rect(x[0], x[1], 1.200, 1.745, 0.06), car.rh, None, 0.024)
        for z in (0.62, 1.10, 1.72):                           # hinges
            c = r.P(s * 0.782, z)[0]
            box(c[0], c[1] + 0.010, z - 0.03, 0.075, 0.026, 0.055, M("Body paint"), 0.007, "Hinge", 1)
    lens(car, r, 0.812, 0.890, 0.700, 0.840, "Red lens", "lens_red", 0.010, 0.008)
    lens(car, r, 0.812, 0.888, 0.848, 0.945, "Brake lens", "lens_red2", 0.010, 0.008)
    lens(car, r, 0.812, 0.884, 0.953, 1.040, "Amber lens", "lens_amber", 0.010, 0.008)
    b = [(0.010, 0.080), (0.085, 0.074), (0.100, 0.050), (0.100, -0.060), (0.080, -0.090), (0.0, -0.100)]
    car.bumper(r, 0.350, 1.72, b, M("Black trim"))
    plate(r, -0.390, 0.640, "plate5")
    box(0.070, float(r.y(0, 1.02)) + 0.016, 0.985, 0.035, 0.032, 0.15, M("Black trim"), 0.010, "Back handle", 1)
    flat("b_van", 0.26, 0.040, car.spot(r, 0.520, 1.000, 0.002))
    door_mirror(car, -1.36, 1.10, w=0.17, h=0.24, out=0.13)
    wipers(car, (((0.12, 0.03), (0.72, 0.09)), ((-0.55, 0.03), (0.05, 0.08))))
    car.panels()
    car.lining(t[2] + 0.02, t[3] + 0.90, v[5])
    cabin(-1.75, 0.10, 1.62, 0.42, -1.22, 1.090, [(-0.72, "pair")], wheel_x=0.44, seat_z=0.60, tall=1.03)
    q = [(-0.88, 0.42), (0.88, 0.42), (0.90, 1.05), (0.76, 1.93), (-0.76, 1.93), (-0.90, 1.05)]
    mesh([(x, 0.05, z) for x, z in q], [tuple(range(6))], M("Cabin"), "Bulkhead")
    under(-2.20, 2.34, 1.24, z=0.22, h=0.20, exhaust=(-0.55, 2.42, 0.026))
    wheels(FRONT, REAR, 1.62, R, width=0.205, style="steel")


if __name__ == "__main__":
    build("van", model, 7000)
