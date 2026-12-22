"""The Pipit: a small three-door from about 1981. Upright glass, a short tail, round lamps in a black panel, thin black bumpers.  See _body.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _body as B  # noqa: E402
from _body import *  # noqa: E402,F401,F403

FRONT, REAR, R = -1.22, 1.18, 0.28


def shell():
    f = Mask(-1, [(0.15, -1.70), (0.40, -1.755), (0.55, -1.765), (0.66, -1.745), (0.80, -1.69)], [(0, 0), (0.38, 0.018), (0.62, 0.065), (0.82, 0.135)], 0.06, 0.15)
    r = Mask(1, [(0.15, 1.70), (0.42, 1.755), (0.62, 1.765), (0.80, 1.745), (0.95, 1.71)], [(0, 0), (0.38, 0.014), (0.62, 0.055), (0.82, 0.115)], 0.06, 0.15)
    rails = [[f.on(0.55, 0.225), f.on(0.62, 0.235), f.on(0.655, 0.39), f.on(0.672, 0.560), f.on(0.65, 0.675), f.on(0.615, 0.688), f.on(0.45, 0.702), f.on(0, 0.710)],
             ring(-1.60, 0.752, (0.21, 0.215, 0.39, 0.58, 0.712, 0.728), (0.49, -1.70, 0.750), (0, -1.745, 0.763), dy=(0, 0, -0.01, -0.02, -0.035, -0.05)),
             ring(-1.22, 0.785, (0.20, 0.19, 0.39, 0.64, 0.815, 0.834), (0.54, -1.22, 0.852), (0, -1.25, 0.876)),
             ring(-0.72, 0.796, (0.20, 0.19, 0.39, 0.66, 0.868, 0.892), (0.612, -0.71, 0.920), (0, -0.84, 0.938)),
             ring(-0.20, 0.800, (0.20, 0.19, 0.39, 0.67, 0.880, 0.904), (0.545, -0.17, 1.335), (0, -0.27, 1.378)),
             ring(0.40, 0.800, (0.20, 0.19, 0.39, 0.67, 0.885, 0.909), (0.555, 0.40, 1.350), (0, 0.40, 1.402)),
             ring(1.05, 0.795, (0.20, 0.19, 0.39, 0.67, 0.890, 0.914), (0.540, 1.17, 1.318), (0, 1.26, 1.362)),
             ring(1.50, 0.775, (0.22, 0.21, 0.39, 0.66, 0.893, 0.916), (0.585, 1.575, 0.945), (0, 1.66, 0.955)),
             ring(1.63, 0.755, (0.235, 0.235, 0.40, 0.65, 0.880, 0.903), (0.560, 1.695, 0.922), (0, 1.755, 0.930), dy=(0, 0, 0.01, 0.015, 0.025, 0.035)),
             [r.on(0.56, 0.25), r.on(0.62, 0.26), r.on(0.655, 0.40), r.on(0.672, 0.63), r.on(0.65, 0.835), r.on(0.615, 0.850), r.on(0.46, 0.866), r.on(0, 0.873)]]
    bt = [0, 0.05, 0.35, [0.25] * 6 + [0.045, 0.045], [0.25] * 6 + [0.10, 0.11], 0.32, [0.2] * 6 + [0.12, 0.13], [0.08] * 6 + [0.035, 0.035], 0.030, 0]
    bv = [0, 0.035, 0.12, 0.050, 0.026, 0.020, 0.080, 0.40]
    return Loft(rails, bt, bv, 5, 4, [(FRONT, R, 0.312, 0.012, 0.07), (REAR, R, 0.312, 0.012, 0.07)]), f, r


def model():
    views(3.8, 1.40)
    M("Body paint", (0.20, 0.035, 0.022))
    car = Car(*shell())
    L, f, r = car.loft, car.front, car.rear
    t, v = L.tk, L.vk
    car.arch(FRONT, R, 0.322); car.arch(REAR, R, 0.322)
    car.screen = (t[3] + 0.040, t[4] - 0.040)
    car.pane(L, car.top(*car.screen, v[6] + 0.046, 0.08), car.holes, None, 0.020, True, step=0.2)
    car.pane(L, car.top(t[6] + 0.060, t[7] - 0.045, v[6] + 0.060, 0.08), car.holes, None, 0.020, True, step=0.2)
    car.window(car.house(-0.80, 0.375, top=0.048), 0.035)
    car.window(car.house(0.470, 1.22, 0.02, -0.12, top=0.050), 0.060)
    car.door(car.house(-0.665, 0.418, low=0.255, top=0.018), 0.045)
    car.gap(L, car.top(t[1] + 0.050, t[3] - 0.028, (v[6] - 0.04, v[6] - 0.02), 0.05), car.rings, True)
    # lamps: two round ones in a black panel that runs the width of the nose
    p = rect(-0.595, 0.595, 0.515, 0.652, 0.030)
    car.fh.append(p)
    skin(f, M("Black trim"), p, off=-0.022, step=0.3, name="Lamp panel")
    strip(f, p, [(-0.006, 0.0), (0.002, 0.003), (0.004, -0.022)], M("Black trim"), "Panel edge")
    for i in range(pick(4, 2)):
        z = 0.545 + i * pick(0.026, 0.05)
        strip(f, [(-0.375, z), (0.375, z)], [(0.006, -0.022), (0.004, -0.008), (-0.004, -0.008), (-0.006, -0.022)], M("Black trim"), "Grille bar", False, 0.25)
    at_both(lambda q: round_lamp(car.spot(f, q * 0.480, 0.583, -0.020), 0.056, deep=0.028))
    lens(car, f, 0.600, 0.668, 0.535, 0.640, "Amber lens", "lens_amber", 0.012, 0.005)
    # thin bumpers
    b = [(0.020, 0.045), (0.070, 0.040), (0.088, 0.024), (0.088, -0.026), (0.068, -0.046), (0.015, -0.055)]
    car.bumper(f, 0.415, -1.52, b, M("Black trim")); car.bumper(r, 0.435, 1.49, b, M("Black trim"))
    plate(f, 0, 0.335, "plate1", y=float(f.y(0, 0.41)) - 0.090)
    # the tail
    lens(car, r, 0.525, 0.655, 0.615, 0.700, "Red lens", "lens_red", 0.010, 0.005)
    lens(car, r, 0.525, 0.655, 0.708, 0.765, "Amber lens", "lens_amber", 0.010, 0.005)
    lens(car, r, 0.525, 0.655, 0.772, 0.830, "Brake lens", "lens_red2", 0.010, 0.005)
    lens(car, r, 0.440, 0.517, 0.615, 0.700, "Lamp glass", "lens_clear", 0.010, 0.004)
    car.gap(r, rect(-0.420, 0.420, 0.520, 0.852, 0.03), car.rr)
    plate(r, 0, 0.590, "plate1")
    box(0, float(r.y(0, 0.77)) + 0.012, 0.752, 0.34, 0.030, 0.022, M("Black trim"), 0.008, "Tail handle", 1)
    flat("b_hatch", 0.15, 0.023, car.spot(r, 0.285, 0.815, 0.002))
    twin(strip(L, L.level(0.455, -0.86, 0.84, pick(16, 6)), [(0.014, 0.0), (0.011, 0.007), (-0.011, 0.007), (-0.014, 0.0)], M("Black trim"), "Side strip", False, 0.4, True))
    strip(L, L.level(0.455, -0.86, 0.84, pick(16, 6)), [(0.014, 0.0), (0.011, 0.007), (-0.011, 0.007), (-0.014, 0.0)], M("Black trim"), "Side strip", False, 0.4, True)
    handle(car, 0.290, 0.775)
    door_mirror(car, -0.56, 0.905, w=0.15, h=0.10, out=0.085)
    wipers(car, (((0.10, 0.03), (0.54, 0.11)), ((-0.42, 0.03), (0.02, 0.10))))
    if not B.LOW:                                              # and one on the back window
        q = [Vector(L.P(t[7] - 0.06 - k * 0.03, L.mid)[0]) + Vector((-0.30 * k, 0.018, 0.012)) for k in (0, 0.5, 1)]
        tube([tuple(k) for k in q], 0.006, M("Black trim"), "Wiper arm", res=0)
    car.panels()
    car.lining(t[3] + 0.02, t[7] - 0.02)
    cabin(-0.95, 1.55, 1.24, 0.26, -0.46, 0.885, [(-0.06, "pair"), (0.62, "bench")], wheel_x=0.33, shelf=(1.10, 1.60, 0.885))
    under(-1.58, 1.60, 1.08, exhaust=(-0.40, 1.74, 0.019))
    wheels(FRONT, REAR, 1.35, R, width=0.165, style="disc")


if __name__ == "__main__":
    build("hatch", model, 7000)
