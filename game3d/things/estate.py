"""The Wayland GL: a long wagon from the middle 1980s, rails on the roof and a seat full of dog hair.  See _body.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _body import *  # noqa: E402,F401,F403

FRONT, REAR, R = -1.46, 1.30, 0.30


def shell():
    f = Mask(-1, [(0.15, -2.19), (0.42, -2.235), (0.58, -2.24), (0.72, -2.205), (0.85, -2.15)], [(0, 0), (0.42, 0.020), (0.70, 0.070), (0.90, 0.140)], 0.07, 0.18)
    r = Mask(1, [(0.15, 2.20), (0.45, 2.255), (0.70, 2.265), (0.86, 2.250), (1.00, 2.22)], [(0, 0), (0.42, 0.010), (0.70, 0.045), (0.90, 0.100)], 0.06, 0.16)
    rails = [[f.on(0.62, 0.225), f.on(0.70, 0.235), f.on(0.735, 0.40), f.on(0.752, 0.590), f.on(0.728, 0.715), f.on(0.69, 0.728), f.on(0.50, 0.744), f.on(0, 0.754)],
             ring(-2.07, 0.840, (0.21, 0.215, 0.40, 0.61, 0.752, 0.768), (0.545, -2.165, 0.794), (0, -2.205, 0.810), dy=(0, 0, -0.01, -0.02, -0.04, -0.055)),
             ring(-1.46, 0.870, (0.20, 0.19, 0.40, 0.66, 0.850, 0.868), (0.590, -1.46, 0.886), (0, -1.49, 0.910)),
             ring(-0.84, 0.878, (0.20, 0.19, 0.40, 0.68, 0.888, 0.914), (0.672, -0.82, 0.944), (0, -0.96, 0.962)),
             ring(-0.18, 0.880, (0.20, 0.19, 0.40, 0.69, 0.900, 0.927), (0.600, -0.12, 1.372), (0, -0.22, 1.420)),
             ring(0.60, 0.880, (0.20, 0.19, 0.40, 0.69, 0.905, 0.932), (0.612, 0.60, 1.402), (0, 0.60, 1.456)),
             ring(1.65, 0.872, (0.20, 0.19, 0.40, 0.69, 0.908, 0.935), (0.598, 1.86, 1.378), (0, 1.92, 1.428)),
             ring(2.03, 0.852, (0.215, 0.21, 0.40, 0.69, 0.908, 0.934), (0.655, 2.115, 0.965), (0, 2.175, 0.975)),
             ring(2.13, 0.835, (0.235, 0.235, 0.41, 0.68, 0.896, 0.918), (0.600, 2.190, 0.940), (0, 2.250, 0.950), dy=(0, 0, 0.01, 0.015, 0.02, 0.030)),
             [r.on(0.60, 0.25), r.on(0.68, 0.26), r.on(0.715, 0.41), r.on(0.735, 0.66), r.on(0.71, 0.855), r.on(0.67, 0.870), r.on(0.50, 0.886), r.on(0, 0.894)]]
    bt = [0, 0.055, 0.42, [0.3] * 6 + [0.045, 0.045], [0.3] * 6 + [0.11, 0.12], 0.42, [0.18] * 6 + [0.10, 0.11], [0.09] * 6 + [0.035, 0.035], 0.030, 0]
    bv = [0, 0.035, 0.13, 0.060, 0.026, 0.020, 0.075, 0.42]
    return Loft(rails, bt, bv, 5, 4, [(FRONT, R, 0.335, 0.012, 0.08), (REAR, R, 0.335, 0.012, 0.08)]), f, r


def model():
    views(4.75, 1.46)
    M("Body paint", (0.055, 0.085, 0.060))
    car = Car(*shell())
    L, f, r = car.loft, car.front, car.rear
    t, v = L.tk, L.vk
    car.arch(FRONT, R, 0.345); car.arch(REAR, R, 0.345)
    car.screen = (t[3] + 0.045, t[4] - 0.045)
    car.pane(L, car.top(*car.screen, v[6] + 0.050, 0.09), car.holes, "Chrome", 0.020, True, step=0.2)
    car.pane(L, car.top(t[6] + 0.050, t[7] - 0.045, v[6] + 0.055, 0.07), car.holes, None, 0.020, True, step=0.2)
    car.window(car.house(-0.90, 0.170, top=0.052), 0.035, "Chrome")
    car.window(car.house(0.255, 1.000, 0.0, 0.0, top=0.052), 0.035, "Chrome")
    car.window(car.house(1.100, 1.900, 0.0, -0.10, top=0.055), 0.050, "Chrome")
    car.door(car.house(-0.775, 0.207, low=0.255, top=0.020), 0.045)
    car.door(around(car.house(0.217, 1.050, 0.0, 0.0, low=0.255, top=0.020), (REAR, R), 0.405), 0.045)
    car.gap(L, car.top(t[1] + 0.055, t[3] - 0.030, (v[6] - 0.05, v[6] - 0.03), 0.05), car.rings, True)
    # face: a chromed frame round grille and lamps together
    g = rect(-0.340, 0.340, 0.555, 0.690, 0.012)
    car.fh.append(g)
    skin(f, M("Black trim"), g, off=-0.045, step=0.4, name="Grille back")
    strip(f, g, [(-0.013, 0.0), (-0.011, 0.010), (-0.001, 0.010), (0.004, -0.045)], M("Chrome"), "Grille frame")
    for i in range(pick(13, 6)):
        x = (i - pick(6, 2.5)) * pick(0.050, 0.108)
        strip(f, [(x, 0.557), (x, 0.688)], [(0.004, -0.03), (0.003, 0.002), (-0.003, 0.002), (-0.004, -0.03)], M("Chrome"), "Grille bar", False, 0.3)
    lens(car, f, 0.360, 0.610, 0.555, 0.690, "Headlamp", "lens_head", 0.012, 0.012, frame="Chrome")
    lens(car, f, 0.624, 0.735, 0.555, 0.690, "Amber lens", "lens_amber", 0.012, 0.006)
    b = [(0.026, 0.060), (0.080, 0.056), (0.106, 0.036), (0.110, 0.0), (0.106, -0.036), (0.080, -0.056), (0.020, -0.066)]
    for m, z, back in ((f, 0.435, -1.84), (r, 0.455, 1.68)):
        car.bumper(m, z, back, b, M("Chrome"))
        car.bumper(m, z, back, [(0.104, 0.022), (0.119, 0.016), (0.119, -0.016), (0.104, -0.022)], M("Black trim"), "Bumper strip", foot=0.020)
    plate(f, 0, 0.350, "plate2", y=float(f.y(0, 0.43)) - 0.120)
    # tail: tall lamps at the corners, a deep tailgate between
    lens(car, r, 0.570, 0.720, 0.560, 0.680, "Red lens", "lens_red", 0.010, 0.006)
    lens(car, r, 0.570, 0.720, 0.688, 0.755, "Brake lens", "lens_red2", 0.010, 0.006)
    lens(car, r, 0.570, 0.720, 0.763, 0.835, "Amber lens", "lens_amber", 0.010, 0.006)
    lens(car, r, 0.500, 0.562, 0.560, 0.680, "Lamp glass", "lens_clear", 0.010, 0.005)
    car.gap(r, rect(-0.485, 0.485, 0.525, 0.872, 0.03), car.rr)
    plate(r, 0, 0.600, "plate2")
    box(0, float(r.y(0, 0.78)) + 0.012, 0.768, 0.46, 0.028, 0.030, M("Chrome"), 0.008, "Tail handle", 1)
    flat("b_estate", 0.17, 0.026, car.spot(r, 0.340, 0.835, 0.002))
    for z, a, c, m, w in ((0.470, -1.09, 0.93, "Black trim", 0.018), (0.700, -1.98, 2.02, "Chrome", 0.006)):
        o = strip(L, L.level(z, a, c, pick(17, 7)), [(w, 0.0), (w * 0.8, 0.008), (-w * 0.8, 0.008), (-w, 0.0)], M(m), "Side strip", False, 0.4, True)
        twin(o)
    handle(car, 0.085, 0.795, m="Chrome"); handle(car, 0.850, 0.800, m="Chrome")
    door_mirror(car, -0.64, 0.925)
    wipers(car, (((0.10, 0.03), (0.61, 0.10)), ((-0.47, 0.03), (0.02, 0.09))))
    # roof rails on five little feet a side, with two bars across
    def rack(q):
        o = []
        y = np.linspace(0.02, 1.76, pick(9, 5))
        p = L.P(np.interp(y, *zip(*[(L.P(k, v[6] + 0.10)[0, 1], k) for k in np.linspace(t[4], t[6] + 0.1, 40)])), np.full(len(y), v[6] + 0.10))
        o.append(tube([(q * a[0], a[1], a[2] + 0.045) for a in p], 0.0125, M("Chrome"), "Roof rail", res=pick(1, 0)))
        for a in p[:: pick(2, 4)]:
            o.append(box(q * a[0], a[1], a[2] - 0.008, 0.022, 0.050, 0.050, M("Black trim"), 0.006, "Rail foot", 1))
        return o
    at_both(rack)
    for y in (0.35, 1.30):
        box(0, y, 1.475, 1.06, 0.045, 0.018, M("Black trim"), 0.006, "Roof bar", 1)
    car.panels(0.42, 23)
    car.lining(t[3] + 0.02, t[7] - 0.02)
    cabin(-1.0, 2.05, 1.36, 0.27, -0.54, 0.91, [(-0.12, "pair"), (0.68, "bench")], shelf=(1.30, 2.10, 0.885))
    under(-2.05, 2.08, 1.20, exhaust=(0.46, 2.22, 0.024))
    wheels(FRONT, REAR, 1.47, R, style="cap")


if __name__ == "__main__":
    build("estate", model, 7000)
