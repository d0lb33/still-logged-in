"""The Drayman: a working pickup from the early 1980s. Cab and bed are two pressings with a gap between, as on the real thing; a toolbox, a spare and a bar behind the cab.  See _body.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _body import *  # noqa: E402,F401,F403

FRONT, REAR, R = -1.62, 1.33, 0.34
TUCK = (0.17, 0.070, 0.016, 0.0, 0.018, 0.058)


def cab():
    f = Mask(-1, [(0.20, -2.36), (0.50, -2.405), (0.68, -2.41), (0.82, -2.40), (0.95, -2.37)], [(0, 0), (0.50, 0.012), (0.76, 0.045), (0.92, 0.100)], 0.05, 0.14)
    r = Mask(1, [(0.20, 0.600), (1.00, 0.605), (1.30, 0.590), (1.65, 0.560)], [(0, 0), (0.50, 0.004), (0.75, 0.018), (0.92, 0.045)], 0.10, 0.12)
    rails = [[f.on(0.66, 0.300), f.on(0.76, 0.310), f.on(0.80, 0.45), f.on(0.815, 0.68), f.on(0.795, 0.855), f.on(0.75, 0.868), f.on(0.56, 0.886), f.on(0, 0.898)],
             ring(-2.28, 0.870, (0.29, 0.295, 0.45, 0.70, 0.885, 0.902), (0.60, -2.355, 0.930), (0, -2.385, 0.948), TUCK, (0, 0, -0.01, -0.02, -0.03, -0.045)),
             ring(-1.62, 0.895, (0.27, 0.265, 0.45, 0.74, 0.950, 0.970), (0.64, -1.62, 0.990), (0, -1.64, 1.016), TUCK),
             ring(-0.86, 0.900, (0.27, 0.265, 0.45, 0.75, 0.978, 1.005), (0.700, -0.84, 1.038), (0, -0.96, 1.054), TUCK),
             ring(-0.36, 0.900, (0.27, 0.265, 0.45, 0.75, 0.982, 1.010), (0.625, -0.32, 1.535), (0, -0.42, 1.580), TUCK),
             ring(0.12, 0.900, (0.27, 0.265, 0.45, 0.75, 0.984, 1.012), (0.635, 0.12, 1.560), (0, 0.12, 1.612), TUCK),
             ring(0.535, 0.896, (0.27, 0.265, 0.45, 0.75, 0.984, 1.012), (0.625, 0.505, 1.542), (0, 0.505, 1.592), TUCK),
             [r.on(0.70, 0.30), r.on(0.80, 0.305), r.on(0.850, 0.46), r.on(0.868, 0.75), r.on(0.850, 0.965), r.on(0.812, 0.990), r.on(0.590, 1.508), r.on(0, 1.558)]]
    bt = [0, 0.045, 0.40, [0.3] * 6 + [0.040, 0.040], [0.3] * 6 + [0.10, 0.11], 0.20, 0.026, 0]
    bv = [0, 0.035, 0.12, 0.040, 0.020, 0.020, 0.070, 0.45]
    return Loft(rails, bt, bv, 5, 4, [(FRONT, R, 0.385, 0.014, 0.075)]), f, r


def bed():
    """Outside up to the rail, over it, down the inside and across the floor."""
    f = Mask(-1, [(0.20, 0.650), (1.10, 0.650)], [(0, 0), (0.92, 0.0)], 0.05, 0.1)
    r = Mask(1, [(0.20, 2.385), (0.60, 2.420), (1.10, 2.420)], [(0, 0), (0.70, 0.0), (0.92, 0.035)], 0.08, 0.05)
    out = [(0.73, 0.27), (0.83, 0.265), (0.884, 0.45), (0.900, 0.75), (0.888, 0.990), (0.800, 0.990), (0.790, 0.625), (0, 0.630)]
    end = [(0.72, 0.30), (0.81, 0.305), (0.862, 0.46), (0.878, 0.75), (0.868, 0.968), (0.808, 0.968), (0.796, 0.640), (0, 0.642)]
    rails = [[f.on(*q) for q in end]] + [[(x, y, z) for x, z in out] for y in (0.680, REAR, 2.375)] + [[r.on(*q) for q in end]]
    L = Loft(rails, [0, 0.014, 0.3, 0.018, 0], [0, 0.030, 0.12, 0.040, 0.020, 0.018, 0.030, 0.2], 2, 4, [(REAR, R, 0.385, 0.014, 0.075)])
    L.reach = L.vk[4]
    return L, f, r


def model():
    views(4.95, 1.62)
    M("Body paint", (0.19, 0.21, 0.20))
    car, back = Car(*cab()), Car(*bed())
    L, f, r = car.loft, car.front, back.rear
    t, v = L.tk, L.vk
    car.arch(FRONT, R, 0.395)
    back.arch(REAR, R, 0.395, deep=0.58)
    car.screen = (t[3] + 0.045, t[4] - 0.045)
    car.pane(L, car.top(*car.screen, v[6] + 0.050, 0.07), car.holes, None, 0.020, True, step=0.2)
    car.window(car.house(-0.88, 0.355, 0.0, 0.0, top=0.052), 0.040)
    car.door(car.house(-0.775, 0.405, 0.0, 0.0, low=0.330, top=0.020), 0.045)
    car.gap(L, car.top(t[1] + 0.045, t[3] - 0.030, (v[6] - 0.03, v[6] - 0.02), 0.05), car.rings, True)
    car.pane(car.rear, rect(-0.525, 0.525, 1.085, 1.455, 0.05), car.rh, None, 0.022)
    # the face: a wide steel mouth, square lamps, the maker's name on the bonnet's lip
    g = rect(-0.735, 0.735, 0.590, 0.800, 0.020)
    car.fh.append(g)
    skin(f, M("Black trim"), g, off=-0.040, step=0.3, name="Grille back")
    strip(f, g, [(-0.014, 0.0), (-0.011, 0.010), (-0.002, 0.010), (0.004, -0.040)], M("Chrome"), "Grille frame")
    for i in range(3):
        z = 0.645 + i * 0.050
        strip(f, [(-0.440, z), (0.440, z)], [(0.011, -0.03), (0.009, 0.000), (-0.009, 0.000), (-0.011, -0.03)], M("Steel"), "Grille bar", False, 0.3)
    for x in np.linspace(-0.36, 0.36, pick(9, 5)):
        strip(f, [(x, 0.594), (x, 0.796)], [(0.006, -0.034), (0.005, -0.008), (-0.005, -0.008), (-0.006, -0.034)], M("Black trim"), "Grille post", False, 0.3)
    lens(car, f, 0.465, 0.710, 0.612, 0.778, "Headlamp", "lens_head", 0.012, 0.012, off=-0.012, frame="Black trim")
    lens(car, f, 0.500, 0.700, 0.500, 0.555, "Amber lens", "lens_amber", 0.012, 0.006)
    b = [(0.025, 0.080), (0.080, 0.076), (0.104, 0.050), (0.092, 0.0), (0.104, -0.050), (0.080, -0.076), (0.015, -0.085)]
    car.bumper(f, 0.405, -2.10, b, M("Chrome"))
    plate(f, 0, 0.330, "plate4", y=float(f.y(0, 0.42)) - 0.108)
    # the tailgate between its posts, a step bumper below
    y = 2.402
    box(0, y, 0.655, 1.575, 0.045, 0.325, M("Body paint"), 0.010, "Tailgate", pick(2, 1))
    q = [(-0.70, 0.705), (0.70, 0.705), (0.70, 0.925), (-0.70, 0.925)]
    strip(Mask(1, [(0, y + 0.0225), (2, y + 0.0225)], [(0, 0), (1, 0)]), soften(q, 0.03, 3), [(-0.012, 0.0), (-0.006, 0.006), (0.006, 0.006), (0.012, 0.0)], M("Body paint"), "Tailgate pressing", fine=0.6)
    flat("b_pickup", 0.52, 0.080, upright(0, y + 0.024, 0.815, 1))
    box(0, y + 0.012, 0.938, 0.20, 0.045, 0.026, M("Black trim"), 0.006, "Tailgate latch", 1)
    lens(back, r, 0.806, 0.870, 0.650, 0.760, "Red lens", "lens_red", 0.008, 0.006)
    lens(back, r, 0.806, 0.870, 0.768, 0.860, "Brake lens", "lens_red2", 0.008, 0.006)
    lens(back, r, 0.806, 0.866, 0.868, 0.935, "Amber lens", "lens_amber", 0.008, 0.006)
    back.bumper(r, 0.420, 2.16, [(0.010, 0.075), (0.110, 0.070), (0.120, 0.055), (0.112, 0.0), (0.112, -0.060), (0.100, -0.075), (0.010, -0.080)], M("Chrome"))
    box(0, 2.50, 0.4925, 1.30, 0.085, 0.006, M("Black trim"), 0, "Bumper tread")
    plate(r, 0, 0.340, "plate4", y=2.536)
    # sides
    for l, a, c in ((L, -1.17, 0.50), (back.loft, 0.70, 0.91), (back.loft, 1.75, 2.12)):
        twin(strip(l, l.level(0.500, a, c, pick(10, 4)), [(0.020, 0.0), (0.016, 0.010), (-0.016, 0.010), (-0.020, 0.0)], M("Black trim"), "Side strip", False, 0.4, True))
        strip(l, l.level(0.500, a, c, pick(10, 4)), [(0.020, 0.0), (0.016, 0.010), (-0.016, 0.010), (-0.020, 0.0)], M("Black trim"), "Side strip", False, 0.4, True)
    handle(car, 0.270, 0.850)
    door_mirror(car, -0.64, 1.02, w=0.17, h=0.19, out=0.12)
    wipers(car, (((0.10, 0.03), (0.60, 0.10)), ((-0.46, 0.03), (0.04, 0.09))))
    # what is in the bed
    for q in (-1, 1):                                          # the bar behind the cab
        tube([(q * 0.835, 0.755, 0.985), (q * 0.79, 0.755, 1.30), (q * 0.700, 0.755, 1.585), (0, 0.755, 1.640)], 0.028, M("Black trim"), "Bar", res=pick(2, 0))
        tube([(q * 0.835, 1.10, 0.990), (q * 0.750, 0.755, 1.48)], 0.020, M("Black trim"), "Bar stay", res=pick(1, 0))
        k = box(q * 0.40, 0.755, 1.622, 0.17, 0.07, 0.11, M("Black trim"), 0.02, "Work lamp", 1)
        flat("lens_clear", 0.145, 0.085, upright(q * 0.40, 0.718, 1.677, -1), "Lamp glass", "Work lamp glass")
    box(0, 0.93, 0.640, 1.46, 0.40, 0.42, M("Steel"), 0.012, "Toolbox", 1)
    box(0, 0.93, 1.060, 1.50, 0.43, 0.035, M("Steel"), 0.010, "Toolbox lid", 1)
    s = R - 0.21
    k = lathe([(0.205, 0.05), (0.26, 0.095), (0.325, 0.085), (R, 0.05), (R, -0.05), (0.325, -0.085), (0.21, -0.08)], M("Tyre"), "Spare", pick(24, 12), 42)
    k.location, k.rotation_euler = (-0.22, 1.72, 0.735), (0.03, -0.05, 0.4)
    k = lathe([(0.21, 0.04), (0.19, -0.02), (0.10, 0.01), (0.09, 0.03), (0.001, 0.03)], M("Steel"), "Spare", pick(24, 12), 42)
    k.location, k.rotation_euler = (-0.22, 1.72, 0.735), (0.03, -0.05, 0.4)
    for i, (x, yy, a) in enumerate(((0.42, 1.60, 0.05), (0.40, 1.61, -0.09))):   # two stacked fish boxes
        k = box(0, 0, 0, 0.42, 0.62, 0.15, M("Traffic sheet"), 0.012, "Crate", 1)
        k.location, k.rotation_euler = (x, yy, 0.645 + i * 0.156), (0, 0, a)
        picture(k, ("c_tan", "c_cream")[i], (0, 1))
    car.panels(); back.panels()
    car.lining(t[3] + 0.02, L.end - 0.03)
    cabin(-1.0, 0.54, 1.44, 0.36, -0.50, 1.000, [(-0.20, "bench")], wheel_x=0.38, seat_z=0.50, shelf=None)
    under(-2.22, 2.28, 1.10, z=0.27, h=0.24, exhaust=(0.50, 2.36, 0.026))
    wheels(FRONT, REAR, 1.50, R, width=0.215, style="steel")


if __name__ == "__main__":
    build("pickup", model, 7000)
