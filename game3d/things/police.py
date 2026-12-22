"""The harbour police patrol car: the big-engined Corran, dark blue with white doors and a two-lamp bar on the roof.  Body from sedan.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sedan as S  # noqa: E402
import _body as B  # noqa: E402
from _body import *  # noqa: E402,F401,F403


def bar():
    """The roof bar: a chromed tray on two feet, a red and a blue lamp, a speaker between. Its lamps are in layer "blink"."""
    z, y = 1.418, 0.33
    for q in (-1, 1):
        box(q * 0.46, y, z - 0.035, 0.05, 0.16, 0.050, M("Black trim"), 0.008, "Bar foot", 1)
    box(0, y, z + 0.012, 1.10, 0.24, 0.028, M("Chrome"), 0.010, "Bar tray", pick(2, 1))
    for q, kind, cell in ((1, "Beacon blue", "lens_blue"), (-1, "Beacon red", "lens_flash")):
        k = box(q * 0.345, y, z + 0.040, 0.40, 0.215, 0.115, M(kind), 0.035, kind, pick(3, 1))
        C.view_layer.update()
        deps = C.evaluated_depsgraph_get()
        d = bpy.data.meshes.new_from_object(k.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
        k.modifiers.clear(); k.data = d
        picture(k, cell, (0, 2))
    box(0, y, z + 0.040, 0.27, 0.19, 0.095, M("Black trim"), 0.02, "Speaker", pick(2, 1))
    if not B.LOW:
        for i in range(5):
            box(0, y - 0.096, z + 0.055 + i * 0.015, 0.21, 0.006, 0.006, M("Chrome"), 0, "Speaker slat")


def model():
    views(4.55, 1.5)
    M("Body paint", (0.012, 0.022, 0.055))
    car = Car(*S.shell())
    S.body(car, None, "c_white")
    S.fittings(car, "plate_police", "b_police")
    L = car.loft
    a = car.side(rect(-0.60, 0.115, 0.560, 0.715, 0.004), 0.3)
    decal(L, "police", a, (1, 2), both=True)
    a = car.side(rect(1.45, 1.62, 0.70, 0.80, 0.004), 0.3)
    decal(L, "unit", a, (1, 2), both=True)
    car.panels()
    car.lining(L.tk[3] + 0.02, L.tk[7] - 0.02)
    cabin(-1.0, 1.55, 1.36, 0.27, -0.50, 0.90, [(-0.08, "pair"), (0.72, "bench")], shelf=(1.14, 1.62, 0.90))
    under(-1.95, 1.98, 1.20, exhaust=(-0.46, 2.12, 0.026))
    wheels(S.FRONT, S.REAR, 1.46, S.R, style="disc")
    bar()
    # a spotlight by the driver's screen post, and a whip aerial on the boot
    p = Vector(L.P(L.tk[3] + 0.16, L.vk[6])[0])
    k = lathe([(0.001, 0.075), (0.035, 0.070), (0.052, 0.040), (0.056, 0.0), (0.050, -0.004), (0.001, -0.006)], M("Chrome"), "Spotlight", pick(16, 8))
    k.matrix_basis = Matrix.Translation(p + Vector((0.075, -0.03, 0.03))) @ Matrix.Rotation(-math.pi / 2, 4, "X")
    tube([tuple(p + Vector((0.0, 0, 0))), tuple(p + Vector((0.075, 0, 0.03)))], 0.010, M("Chrome"), "Spotlight arm", res=0)
    tube([(-0.42, 1.80, 0.93), (-0.425, 1.86, 1.35), (-0.43, 1.97, 1.72)], 0.004, M("Black trim"), "Aerial", res=0)


if __name__ == "__main__":
    build("police", model, 7000)
