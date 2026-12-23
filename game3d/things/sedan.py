"""The Corran 1.8: the four-door everybody's uncle drove. Squared-off, late 1980s, black bumpers, steel wheels with a small cap.  See _body.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _body as B  # noqa: E402
from _body import *  # noqa: E402,F401,F403

FRONT, REAR, R = -1.42, 1.22, 0.30


def shell():
    """The bare body, shared with the patrol car."""
    f = Mask(-1, [(0.15, -2.09), (0.42, -2.135), (0.60, -2.14), (0.70, -2.125), (0.80, -2.085)], [(0, 0), (0.42, 0.016), (0.70, 0.060), (0.90, 0.125)], 0.06, 0.16)
    r = Mask(1, [(0.15, 2.09), (0.45, 2.15), (0.70, 2.165), (0.88, 2.15), (0.95, 2.13)], [(0, 0), (0.42, 0.012), (0.70, 0.050), (0.90, 0.105)], 0.06, 0.16)
    #        under                 sill                  low door              waist                 shoulder              glass line            roof rail             middle
    rails = [[f.on(0.62, 0.225), f.on(0.70, 0.235), f.on(0.735, 0.40), f.on(0.75, 0.585), f.on(0.725, 0.700), f.on(0.69, 0.712), f.on(0.50, 0.726), f.on(0, 0.735)],
             [(0.69, -1.98, 0.21), (0.785, -1.99, 0.215), (0.822, -2.00, 0.40), (0.832, -2.01, 0.60), (0.802, -2.03, 0.735), (0.755, -2.045, 0.750), (0.55, -2.095, 0.772), (0, -2.13, 0.785)],
             [(0.71, -1.42, 0.20), (0.805, -1.42, 0.19), (0.848, -1.42, 0.40), (0.858, -1.42, 0.65), (0.828, -1.42, 0.835), (0.775, -1.42, 0.853), (0.59, -1.42, 0.868), (0, -1.45, 0.892)],
             [(0.71, -0.80, 0.20), (0.810, -0.80, 0.19), (0.855, -0.80, 0.40), (0.868, -0.80, 0.67), (0.838, -0.80, 0.878), (0.790, -0.80, 0.905), (0.665, -0.79, 0.932), (0, -0.92, 0.948)],
             [(0.71, -0.15, 0.20), (0.812, -0.15, 0.19), (0.858, -0.15, 0.40), (0.872, -0.15, 0.68), (0.842, -0.15, 0.892), (0.794, -0.15, 0.920), (0.590, -0.10, 1.338), (0, -0.20, 1.388)],
             [(0.71, 0.40, 0.20), (0.812, 0.40, 0.19), (0.858, 0.40, 0.40), (0.872, 0.40, 0.68), (0.842, 0.40, 0.897), (0.794, 0.40, 0.925), (0.600, 0.40, 1.362), (0, 0.40, 1.418)],
             [(0.71, 0.95, 0.20), (0.810, 0.95, 0.19), (0.856, 0.95, 0.40), (0.870, 0.95, 0.68), (0.840, 0.95, 0.901), (0.792, 0.95, 0.929), (0.585, 0.93, 1.340), (0, 1.02, 1.390)],
             [(0.70, 1.48, 0.21), (0.800, 1.48, 0.20), (0.846, 1.48, 0.40), (0.858, 1.48, 0.68), (0.828, 1.48, 0.903), (0.780, 1.48, 0.931), (0.645, 1.46, 0.952), (0, 1.56, 0.966)],
             [(0.67, 2.02, 0.235), (0.765, 2.02, 0.235), (0.805, 2.04, 0.41), (0.815, 2.05, 0.67), (0.785, 2.07, 0.888), (0.735, 2.085, 0.912), (0.55, 2.115, 0.932), (0, 2.14, 0.944)],
             [r.on(0.60, 0.25), r.on(0.68, 0.26), r.on(0.715, 0.41), r.on(0.735, 0.65), r.on(0.71, 0.848), r.on(0.67, 0.868), r.on(0.50, 0.884), r.on(0, 0.892)]]
    bt = [0, 0.055, 0.40, [0.3] * 6 + [0.045, 0.045], [0.3] * 6 + [0.10, 0.12], 0.35, [0.3] * 6 + [0.13, 0.15], [0.3] * 6 + [0.05, 0.05], 0.045, 0]
    bv = [0, 0.035, 0.13, 0.045, 0.024, 0.020, 0.075, 0.42]
    return Loft(rails, bt, bv, 5, 4, [(FRONT, R, 0.335, 0.014, 0.075), (REAR, R, 0.335, 0.012, 0.075)]), f, r


def body(car, glass_trim=None, doors=None):
    """Everything cut into the shell: glass, doors, lids, arches."""
    L = car.loft
    t, v = L.tk, L.vk
    car.arch(FRONT, R, 0.345)
    car.arch(REAR, R, 0.345)
    car.screen = (t[3] + 0.045, t[4] - 0.045)
    car.pane(L, car.top(*car.screen, v[6] + 0.050, 0.09), car.holes, None, 0.022, True, step=0.2)
    car.pane(L, car.top(t[6] + 0.055, t[7] - 0.05, v[6] + 0.065, 0.10), car.holes, None, 0.022, True, step=0.2)
    car.window(car.house(-0.86, 0.215, top=0.052), 0.035, glass_trim)
    car.window(car.house(0.300, 1.03, 0.0, -0.13, top=0.052), 0.045, glass_trim)
    car.door(car.house(-0.735, 0.252, low=0.255, top=0.020), 0.045, doors)
    car.door(around(car.house(0.262, 1.17, 0.0, -0.10, low=0.255, top=0.020), (REAR, R), 0.405), 0.045, doors)
    car.gap(L, car.top(t[1] + 0.055, t[3] - 0.030, (v[6] - 0.05, v[6] - 0.03), 0.05), car.rings, True)
    car.gap(L, car.top(t[7] + 0.045, t[8] - 0.030, (v[6] - 0.02, v[6] - 0.05), 0.05), car.rings, True)


def fittings(car, plate_, badge):
    f, r = car.front, car.rear
    black = [(0.030, 0.075), (0.088, 0.066), (0.108, 0.045), (0.112, 0.0), (0.108, -0.050), (0.085, -0.078), (0.020, -0.090)]
    car.bumper(f, 0.43, -1.79, black, M("Black trim"))
    car.bumper(r, 0.45, 1.60, black, M("Black trim"))
    for m, z in ((f, 0.445), (r, 0.465)):
        car.bumper(m, z, -1.79 if m is f else 1.60, [(0.107, 0.012), (0.117, 0.0), (0.107, -0.012)], M("Chrome"), "Bumper strip", foot=0.020)
    # the front: a dark grille between two square lamps, winkers round the corners
    g = rect(-0.365, 0.365, 0.545, 0.665, 0.018)
    car.fh.append(g)
    skin(f, M("Black trim"), g, off=-0.05, step=0.4, name="Grille back")
    strip(f, g, [(-0.012, 0.0), (-0.010, 0.008), (0.0, 0.008), (0.004, -0.05)], M("Black trim"), "Grille frame")
    for i in range(pick(6, 3)):
        z = 0.563 + i * 0.0168 * pick(1, 2.4)
        strip(f, [(-0.363, z), (0.363, z)], [(0.0045, -0.03), (0.0045, 0.002), (-0.0045, 0.002), (-0.0045, -0.03)][:: pick(1, 1)], M("Black trim"), "Grille bar", False, 0.2)
    strip(f, [(-0.363, 0.605), (0.363, 0.605)], [(0.007, 0.0), (0.005, 0.008), (-0.005, 0.008), (-0.007, 0.0)], M("Chrome"), "Grille bright bar", False, 0.2)
    lens(car, f, 0.385, 0.625, 0.545, 0.665, "Headlamp", "lens_head", 0.012, 0.010, frame="Black trim")
    lens(car, f, 0.637, 0.735, 0.545, 0.665, "Amber lens", "lens_amber", 0.012, 0.006)
    plate(f, 0, 0.355, plate_, y=float(f.y(0, 0.43)) - 0.116)
    # the back: lamps in three parts, the plate between them
    lens(car, r, 0.585, 0.725, 0.625, 0.785, "Red lens", "lens_red", 0.012, 0.006)
    lens(car, r, 0.485, 0.577, 0.708, 0.785, "Amber lens", "lens_amber", 0.010, 0.005)
    lens(car, r, 0.485, 0.577, 0.625, 0.700, "Lamp glass", "lens_clear", 0.010, 0.005)
    lens(car, r, 0.375, 0.477, 0.625, 0.785, "Brake lens", "lens_red", 0.010, 0.005)
    w = rect(-0.225, 0.225, 0.600, 0.785, 0.02)
    car.rh.append(w)
    skin(r, M("Body paint"), w, off=-0.03, step=0.4, name="Plate well")
    strip(r, w, [(0.0, 0.0), (0.012, -0.03)], M("Body paint"), "Plate well edge")
    plate(r, 0, 0.612, plate_, y=float(r.y(0, 0.69)) - 0.026)
    car.gap(r, rect(-0.345, 0.345, 0.575, 0.858, 0.03), car.rr)
    flat(badge, 0.17, 0.026, car.spot(r, 0.235, 0.832, 0.002))
    # sides
    for y0, y1 in ((-1.055, 0.835),):
        o = strip(car.loft, car.loft.level(0.475, y0, y1, pick(20, 6)), [(0.021, 0.0), (0.017, 0.010), (-0.017, 0.010), (-0.021, 0.0)], M("Black trim"), "Side strip", False, 0.4, True)
        twin(o)
    handle(car, 0.125, 0.775)
    handle(car, 0.965, 0.780)
    door_mirror(car, -0.60, 0.915)
    wipers(car, (((0.10, 0.03), (0.60, 0.10)), ((-0.46, 0.03), (0.02, 0.09))))


def model(paint=(0.055, 0.075, 0.115), plate_="plate0", badge="b_sedan"):
    views(4.55, 1.42)
    M("Body paint", paint)
    car = Car(*shell())
    body(car)
    fittings(car, plate_, badge)
    car.panels()
    car.lining(car.loft.tk[3] + 0.02, car.loft.tk[7] - 0.02)
    cabin(-1.0, 1.55, 1.36, 0.27, -0.50, 0.90, [(-0.08, "pair"), (0.72, "bench")], shelf=(1.14, 1.62, 0.90))
    under(-1.95, 1.98, 1.20, exhaust=(-0.46, 2.12, 0.022))
    wheels(FRONT, REAR, 1.46, R)


if __name__ == "__main__":
    build("sedan", model, 7000)
