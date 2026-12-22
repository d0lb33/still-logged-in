"""A stand-in for a block nobody has built yet: plain houses along every front, so the city can be driven and lit.
  Blender -b --factory-startup -P city/blocks/_box.py -- NAME"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from city import *  # noqa
import city, random
name = sys.argv[sys.argv.index("--") + 1]
b = block(name)
yard(mat("Yard concrete", "concrete_floor_worn_001", 2.6, (0.07, 0.066, 0.06), (0.15, 0.7), coat=0.3, stain=0.5, stain_scale=0.3))
walls = [mat("Stand-in brick", "large_red_bricks", 2.0, (0.13, 0.055, 0.038), (0.4, 0.9), coat=0.15, stain=0.4, stain_scale=0.4), mat("Stand-in stone", "white_sandstone_bricks", 2.4, (0.20, 0.17, 0.13), (0.4, 0.9), coat=0.1, stain=0.5, stain_scale=0.4),
         mat("Stand-in plaster", "yellow_plaster", 2.4, (0.19, 0.15, 0.10), (0.4, 0.9), coat=0.1, stain=0.5, stain_scale=0.3)]
roof, pane = mat("Stand-in roof", "tarred_gravel", 2.0, (0.03, 0.03, 0.032), (0.4, 0.9)), glass("City glass", (0.9, 0.95, 0.95), rain=True)
def wall(w, h, m, t, holes):
    zs = sorted({(a[2], a[3]) for a in holes}); z = 0
    for z0, z1 in zs:
        box(0, t / 2, z, w, t, z0 - z, m, 0, "Wall")
        x = -w / 2
        for a in sorted(q for q in holes if q[2] == z0):
            box((x + a[0]) / 2, t / 2, z0, a[0] - x, t, z1 - z0, m, 0, "Wall"); x = a[1]
        box((x + w / 2) / 2, t / 2, z0, w / 2 - x, t, z1 - z0, m, 0, "Wall"); z = z1
    box(0, t / 2, z, w, t, h - z, m, 0, "Wall")


signs = [glow("Stand-in sign red", (1.0, 0.10, 0.04), 9, "night"), glow("Stand-in sign green", (0.1, 0.9, 0.5), 5, "night"), glow("Stand-in sign amber", (1.0, 0.45, 0.10), 8, "night")]
hilly = name in ("hill", "beyond", "cliffs")
for f in fronts(longer=7) if not hilly else fronts(longer=7)[:3]:
    s = 0.0
    while s < f.length - 6:
        w = min(random.uniform(9, 15), f.length - s)
        if f.length - s - w < 6: w = f.length - s
        n, d = random.randint(2, 5), 10.0
        x, y = f.point(s + w / 2)
        if name == "marlow" and x > -34 and f.road in ("harbour", "passage") and y < 45 or name == "terrace" and f.road == "passage" and y < 26:
            s += w; continue
        with f.at(s + w / 2, z=height(x, y) + G):
            h = 4 + 3.3 * (n - 1) + 0.8
            m = random.choice(walls)
            holes = []
            for k in range(n):
                c = max(2, int(w / 2.6))
                for i in range(c):
                    X = -w / 2 + (i + 0.5) * w / c
                    holes.append((X - 0.55, X + 0.55, 1.0 if k == 0 else 4 + 3.3 * (k - 1) + 0.9, 3.0 if k == 0 else 4 + 3.3 * (k - 1) + 2.7))
            wall(w, h, m, 0.3, holes)
            for x0, x1, z0, z1 in holes:
                if random.random() < 0.3:
                    room_pane((x0 + x1) / 2, 0.3, z0, x1 - x0, z1 - z0, "home")
                else:
                    box((x0 + x1) / 2, 0.34, z0, x1 - x0, 0.04, z1 - z0, roof, 0, "Dark")
                box((x0 + x1) / 2, 0.14, z0, x1 - x0, 0.01, z1 - z0, pane, 0, "Glass")
            box(0, d / 2 + 0.36, 0, w, d - 0.4, h - 0.8, m, 0, "Mass")
            box(0, d / 2 + 0.2, h - 0.78, w, d - 0.4, 0.05, roof, 0, "Roof")
            box(0, -0.06, h, w, 0.36, 0.3, walls[1], 0.02, "Cornice")
            if random.random() < 0.45:
                box(random.uniform(-w / 4, w / 4), -0.12, 3.5, min(4, w / 2), 0.08, 0.45, random.choice(signs), 0.02, "Sign")
        s += w
shot("street", (b["box"][0] + 4, b["box"][1] - 6, 1.6 + 0.0), (b["box"][2], b["box"][1] - 3, 3), 28, None)
finish()
