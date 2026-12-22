"""The rooms behind the city's windows: 64 furnished boxes in one picture, art/city_rooms.png.

8 by 8 cells, cell 0 top left. Each is a box 1 wide, 0.75 high, 1 deep, its front open, seen from in front at a distance equal
to its depth, so the opening fills the cell and the back wall its middle half. 0-31 homes, 32-43 offices, 44-59 shops, 60-63 stairs.

  Blender -b --factory-startup -P city/rooms_atlas.py                 all cells, then the atlas
  ONLY=3,40-43 SAMPLES=64 Blender -b ... -P city/rooms_atlas.py       some cells, then the atlas
  python3 city/rooms_develop.py                                       exposure, white and the atlas again from the kept cells
  python3 city/rooms_develop.py test 3 9                              two cells looked at from the left and from below"""
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rooms_parts as P  # noqa: E402
from rooms_parts import *  # noqa: E402,F401,F403
from rooms_parts import K, S, C, lib  # noqa: E402

OUT = K.ROOT / "build/rooms_atlas"
CELL = 512      # pixels a cell
rooms = []


def room(note, key=0.17, kind=""):
    """key: how bright (linear) the picture's upper-middle values come out."""
    def add(f):
        rooms.append((f, note, key))
        return f
    return add


# ---------------------------------------------------------------- floors and walls used often
def boards(c="#7d5a38"): return surf("boards " + c, c, 0.4, scan="wood_floor_worn", tile=2.0)
def boards_dark(): return surf("boards dark", "#4a3322", 0.35, scan="old_wooden_floor_02", tile=2.0)
def carpet(c): return surf("carpet " + c, c, 0.95, scan="own_carpet", tile=1.5)      # figured, as in hotels and front rooms
def plain(c): return surf("plain carpet " + c, c, 0.95, scan="terry_cloth", tile=0.9, stain=0.35, sheen=0.3, grey=True)
def lino(c="#8a7f62"): return surf("lino " + c, c, 0.35, scan="old_linoleum_flooring_01", tile=1.6)
def check(a="#d2c9b2", b="#3a3632", tile=0.6): return printed("check", a, b, tile=tile, rough=0.3)
def plaster(c): return surf("plaster " + c, c, 0.85, scan="painted_plaster_wall", tile=2.2, dirt=0.5, stain=0.3)
def tiles(a="#cfd3c6", b="#6f6a5c", tile=0.6): return printed("tile", a, b, tile=tile, rough=0.18, bump=0)
def metro(a="#d5d2c4", b="#7a7466", tile=0.6): return printed("brick", a, b, tile=tile, rough=0.15)
def panelled(): return wood("walnut", 1)
def concrete(c="#7d7a72"): return surf("concrete " + c, c, 0.8, scan="concrete_floor_worn_001", tile=2.5)


def scan(name, x, y, z=0.0, turn=0.0, s=1.0, **kw): return K.place(name, (x, y, z), turn, s, wet=0, **kw)


def wardrobe(x, w=1.05, h=1.95, m=None, d=0.55):
    m = m or wood("walnut", 1)
    cabinet(x, w, h, d, m, 2, 1, drawer_h=0.0001, over=0.03)
    box(x, -d / 2, h, w + 0.06, d + 0.04, 0.06, m, 0.02, "Wardrobe cornice")


def nightstand(x, m=None, h=0.55):
    cabinet(x, 0.42, h, 0.36, m or wood("walnut"), 1, 1)


# ================================================================ homes
@room("sitting room: striped paper, coal fire, armchair under a lamp")
def r00():
    shell(printed("stripe", "#b89a6a", "#a88656", "#8a5a3a", 0.5), boards(), rail=2.1)
    rug(0, 1.7, 2.1, 1.5, 0)
    with against("back", 0.0):
        fireplace(0, surf("mantel", "#b9ad98", 0.4))
        scan("mantel_clock_01", 0, -0.09, 1.075, 0, 1.2); scan("ceramic_vase_02", -0.5, -0.09, 1.075, 0, 0.7); scan("standing_picture_frame_01", 0.45, -0.08, 1.075, -1.4)
        mirror(0, 1.35, 0.7, 0.55)
        shelves(-1.32, 0.8, 1.5, 0.28, wood("oak", 1), 4, seed=2)
        table_lamp(1.45, -0.25, 0.62, 2500, 16, "#7a3d2c"); table(1.45, 0.45, 0.4, 0.62, wood("walnut"))
        picture(1.35, 1.45, 0.5, 0.4, 1); picture(-1.3, 1.62, 0.42, 0.34, 6)
    with against("right", 1.9): armchair(0, cloth("#6b3b2c"), pillows=[cloth("#b59a5c")])
    with against("left", 2.0): sofa(0, 1.7, cloth("#5d6248"), pillows=[cloth("#a5532f"), cloth("#c2a878")]); picture(0, 1.3, 0.8, 0.55, 0)
    with against("right", 1.9): picture(0.1, 1.4, 0.55, 0.42, 7)
    drapes(cloth("#7b3a2a"), 0.6)
    rose(0, 1.7); pendant(0, 1.7, 2700, 0.5, 0.45, 0.2); slippers(1.0, 2.35, yaw=0.3); newspaper(-1.2, 2.0, 0.44, 0.5)


@room("kitchen: green cupboards, sink under the dark window, washing on the rack")
def r01():
    shell(plaster("#b7b48c"), check("#c9c1a6", "#5a6a58", 0.6), dado=(tiles("#c8cfbc", "#7b7a68", 0.6), 1.25), skirt=0.1)
    with against("back", 0):
        kitchen_run(-0.55, 2.3, paint("#7f9a82", 0.35), sink=-0.35, wall_units=False)
        night_window(-0.35, 1.32, 0.95, 0.85)
        scan("electric_stove", 0.95, -0.34); shelves(1.5, 0.5, 1.9, 0.3, paint("#7f9a82", 0.35), 5, fill=["tins", "jars", "plates", "cups", "jars"], seed=4)
        cabinet(-1.4, 0.75, 0.62, 0.3, paint("#7f9a82", 0.35), 2, 0, z=1.5); scan("pot_enamel_01", 0.85, -0.25, 0.87)
        scan("vintage_electric_kettle", 1.1, -0.42, 0.87, 0.6, 0.8); pans(0.95, 1.95, 3)
    with against("left", 1.9): table(0, 1.0, 0.65, cloth_=printed("gingham", "#d9d0b8", "#a8483a", tile=0.2)); scan("tea_set_01", 0, -0.35, 0.75, 0.3, 0.8); newspaper(0.3, -0.3, 0.755); shelves(0, 0.95, 0.5, 0.18, paint("#d0c7ab", 0.4), 2, z=1.45, fill=["plates", "cups"], seed=9)
    with against("left", 1.0): scan("painted_wooden_chair_01", 0, -0.35, 0, 1.6)
    with against("right", 1.7): fridge(0); clock(0.0, 1.95); scan("wicker_basket_01", 0, -0.3, 1.45)
    airer(0, 2.0); pendant(0, 1.1, 2800, 60, 0.4, 0.19, "#3f5f4a", "enamel")


@room("bedroom: flowered paper, double bed, two bedside lamps")
def r02():
    shell(printed("sprig", "#c9b591", "#a85a4a", "#6b7a52", 0.45), carpet("#7a6a52"), rail=2.15)
    with against("back", 0.1):
        bed(0, 1.4, 2.0, wood("walnut"), cloth("#8c4a42"), seed=3)
        for s in (-1, 1): nightstand(s * 0.98); table_lamp(s * 0.98, -0.18, 0.55, 2500, 15, "#b08a5a", "#f0d6a6", 0.85)
        picture(0, 1.4, 0.75, 0.5, 2)
    with against("left", 2.5): wardrobe(0); scan("vintage_suitcase", 0.02, -0.28, 2.02, 0, 0.6)
    with against("right", 2.2): cabinet(0, 1.0, 0.85, 0.45, wood("walnut"), 0, 2, rows=4, drawer_h=0.18); mirror(0, 1.1, 0.6, 0.7); scan("jug_01", 0.3, -0.2, 0.85)
    with against("right", 1.1): scan("ArmChair_01", 0, -0.45)
    with against("left", 1.2): door(0)
    rug(-0.95, 1.6, 0.7, 1.4, 7, 0.03); slippers(-0.95, 1.9); drapes(printed("sprig", "#cbb88f", "#a4604a", "#6d7a50", 0.5, through=0.3), 0.55, seed=5)


@room("study: books to the ceiling, desk with a green lamp")
def r03():
    shell(plaster("#6f5a3c"), boards_dark(), surf("ceiling study", "#b9ab8f", 0.85))
    m = wood("mahogany", 1)
    with against("back", 0):
        shelves(-1.05, 1.45, 2.45, 0.3, m, 7, seed=11); shelves(1.05, 1.45, 2.45, 0.3, m, 7, seed=12)
        cabinet(0, 0.66, 0.85, 0.3, wood("mahogany"), 1, 1); picture(0, 1.25, 0.52, 0.66, 5); scan("mantel_clock_01", 0, -0.15, 0.86); sconce(0, 2.05, 2400, 7)
    with against("left", 1.9): desk(0, 1.4, 0.68, wood("mahogany"), top=surf("leather green", "#2f4a34", 0.45)); papers(0.1, -0.35, 0.76, 7, 0.3, 2); lathe([(0, 0), (0.09, 0), (0.08, 0.02), (0.012, 0.035), (0.012, 0.32)], brass(), "Lamp", 24, loc=(-0.42, -0.25, 0.75)); box(-0.42, -0.27, 1.05, 0.28, 0.14, 0.08, shade_mat("#7fa88a"), 0.035, "Green shade", 5); point(-0.42, -0.28, 1.03, 2600, 16); phone(0.5, -0.25, 0.75); picture(0, 1.4, 0.95, 0.65, 4); picture(-0.85, 1.55, 0.35, 0.45, 11)
    with against("right", 1.8): shelves(0, 2.0, 2.45, 0.28, m, 7, seed=14)
    with against("free", (-0.75, 1.75)): scan("GreenChair_01", 0, 0, 0, -1.2)
    rug(0.2, 1.7, 1.9, 1.4, 1); ceiling_bowl(0, 1.9, 2600, 30)


@room("living room in the dark, blue with television", 0.05)
def r04():
    shell(printed("trellis", "#8f8a78", "#7a7664", "#6a5a4a", 0.5), plain("#5a4a3a"))
    with against("left", 2.35): cabinet(0, 1.3, 0.5, 0.45, wood("teak"), 3, 0, legs=0.14); television(0, -0.24, 0.5, watts=30, w=0.72, k=(0.5, 0.7, 1.0)); picture(0.0, 1.45, 0.7, 0.5, 9)
    with against("right", 2.0): sofa(0, 1.9, cloth("#6a5240"), pillows=[cloth("#a86a3a"), cloth("#7c8a80")]); picture(-0.35, 1.35, 0.5, 0.4, 3); picture(0.35, 1.4, 0.45, 0.35, 1)
    with against("back", 0): night_window(0, 0.95, 1.1, 1.2); shelves(1.3, 0.8, 1.7, 0.28, wood("teak", 1), 5, fill=["books", "vases", "books", "sleeves", "books"], seed=21); scan("potted_plant_01", -1.35, -0.4); curtain(-0.95, -0.58, 0.1, 2.35, cloth("#7a5a3a"), seed=2); curtain(0.58, 0.88, 0.1, 2.35, cloth("#7a5a3a"), seed=3); radiator(0, 1.0, 0.55)
    rug(0, 1.8, 1.7, 1.3, 7)


@room("nursery: cot, paper stars on strings, a small lamp")
def r05():
    shell(printed("dots", "#c5cfc0", "#e6dcb8", tile=0.35), boards("#a07a4e"), back=printed("stripe", "#c9d2c4", "#b9c6ba", "#d9b87a", 0.6), rail=0.9)
    m = paint("#e2dac4", 0.35)
    with against("back", -0.55):
        for q in (0, -0.68): box(0, -0.06 + q, 0.12, 1.25, 0.03, 0.05, m, 0.006); box(0, -0.06 + q, 0.92, 1.25, 0.035, 0.05, m, 0.01); [box(-0.58 + i * 0.105, -0.06 + q, 0.15, 0.018, 0.018, 0.78, m, 0.004, "Cot bar") for i in range(12)]
        for s in (-1, 1): box(s * 0.62, -0.4, 0, 0.035, 0.74, 1.0, m, 0.012, "Cot end")
        soft(0, -0.4, 0.38, 1.18, 0.64, 0.14, paint("#dcd5c2", 0.9), 0.14); soft(-0.1, -0.4, 0.5, 0.9, 0.62, 0.05, cloth("#8fb0b5"), 0.3); picture(0, 1.35, 0.5, 0.4, 7)
        b = Bits()
        for i in range(6):
            a = i * pi / 3; b.blob(0.22 * math.cos(a), -0.4 + 0.22 * math.sin(a), 1.85 - 0.08 * (i % 3), 0.09, 0.09, 0.09, ("#d9a441", "#c4532d", "#5f8f9a")[i % 3], 1); b.box(0.22 * math.cos(a), -0.4 + 0.22 * math.sin(a), 1.9, 0.003, 0.003, 0.35, "#d8d0b8")
        b.box(0, -0.4, 2.24, 0.46, 0.012, 0.012, "#a07a4e"); b.box(0, -0.4, 2.24, 0.012, 0.46, 0.012, "#a07a4e"); b.box(0, -0.4, 2.25, 0.004, 0.004, 0.45, "#d8d0b8"); b.done()
    with against("back", 1.05): cabinet(0, 1.1, 0.8, 0.45, m, 0, 2, rows=3, drawer_h=0.22, knob=paint("#c4532d")); table_lamp(0.35, -0.22, 0.8, 2500, 20, "#c98a5a", "#f2d9a4", 0.85); toys(-0.2, -0.22, 0.8, 4); shelves(0, 1.0, 0.75, 0.22, m, 2, z=1.35, fill=["books", "vases"], seed=8)
    with against("left", 1.9): shelves(0, 1.2, 1.0, 0.32, m, 3, fill=["boxes", "books", "folds"], seed=17, cols=["#c4532d", "#d9a441", "#5f8f9a", "#7b8f6a", "#e2dac4"]); toys(0, -0.16, 1.03, 6); picture(-0.2, 1.5, 0.45, 0.35, 1); picture(0.35, 1.5, 0.35, 0.45, 9)
    with against("right", 1.8): armchair(0, cloth("#b08a5a"), 0.75); picture(0, 1.4, 0.7, 0.5, 0)
    toys(0.4, 1.7, 0.0, 7, 0.6, 0.55); rug(0, 1.6, 1.6, 1.2, 4); drapes(printed("gingham", "#dcd4bd", "#8fb0b5", tile=0.2, through=0.35), 0.5); pendant(0, 1.8, 2700, 14, 0.5, 0.2, "#f0e2c0", "globe")


def toys(x, y, z, n=5, spread=0.3, deep=0.06):
    b = Bits()
    for i in range(n):
        px, py = x + (i / max(1, n - 1) - 0.5) * 2 * spread, y + R.uniform(-deep, deep)
        c = R.choice(["#c4532d", "#d9a441", "#5f8f9a", "#7b8f6a", "#8a5a3a"])
        k = i % 3
        if k == 0:      # a bear
            c = "#9a6b3c"
            b.blob(px, py, z + 0.08, 0.12, 0.1, 0.16, c); b.blob(px, py - 0.01, z + 0.2, 0.11, 0.1, 0.1, c)
            for s in (-1, 1): b.blob(px + s * 0.045, py, z + 0.25, 0.04, 0.02, 0.04, c); b.blob(px + s * 0.07, py - 0.03, z + 0.12, 0.04, 0.09, 0.04, c); b.blob(px + s * 0.045, py - 0.08, z + 0.03, 0.05, 0.12, 0.05, c)
        elif k == 1:
            for j in range(3): b.box(px + R.uniform(-0.012, 0.012), py, z + j * 0.06, 0.06, 0.06, 0.059, R.choice(["#c4532d", "#d9a441", "#5f8f9a", "#e2dac4"]), R.uniform(-0.3, 0.3))
        else:
            b.blob(px, py, z + 0.06, 0.12, 0.12, 0.12, c)
    b.done()


@room("hall of a flat: coats, telephone table, the lit bowl")
def r06():
    shell(printed("damask", "#9c7f52", "#8a6d42", tile=0.5), tiles("#a5573c", "#4a3a2c", 0.8), dado=(paint("#5a3a26", 0.35), 1.0))
    with against("back", 0): door(-0.95, wood("mahogany", 1)); door(0.95, wood("mahogany", 1), knob=-1, glazed=True); table(0, 0.7, 0.3, 0.8, wood("mahogany")); phone(-0.1, -0.18, 0.8); table_lamp(0.22, -0.18, 0.8, 2500, 8, s=0.7); mirror(0, 1.35, 0.5, 0.75)
    with against("left", 2.0): coats(0, 1.65, 5, w=1.2); box(0, -0.14, 0, 1.2, 0.28, 0.42, wood("oak"), 0.008); scan("rubber_boots", 0, -0.42, 0, 0.1, 0.9)
    with against("right", 2.0): radiator(0.2, 0.9); picture(-0.55, 1.4, 0.45, 0.6, 5); picture(0.1, 1.45, 0.4, 0.5, 11); picture(0.65, 1.4, 0.4, 0.55, 2)
    with against("right", 0.9): door(0, wood("mahogany", 1)); 
    rug(0, 1.8, 0.95, 2.6, 5); ceiling_bowl(0, 1.9, 2700, 50)


@room("nearly bare: a mattress, a suitcase and a bulb")
def r07():
    shell(surf("peeling", "#a3946f", 0.9, scan="decrepit_wallpaper", tile=2.4, stain=0.4), boards("#6b5038"), surf("ceiling bad", "#b3a88e", 0.9, scan="worn_plaster_wall", tile=2.7, stain=0.5), skirt=0.18)
    with against("back", -0.6): soft(0, -0.45, 0.0, 1.9, 0.85, 0.17, printed("stripe", "#c9c0a8", "#8d99a0", tile=0.16), 0.14); soft(0.68, -0.45, 0.16, 0.42, 0.6, 0.14, paint("#d9d2bf", 0.9), 0.45); soft(-0.3, -0.42, 0.14, 1.1, 0.8, 0.09, cloth("#5a5f52"), 0.4)
    with against("back", 1.1): door(0, surf("door old", "#8f8465", 0.5)); 
    with against("right", 2.2): scan("vintage_suitcase", 0, -0.2, 0, 0.1); coats(0.0, 1.65, 3, ("#3a3f45", None, None), 0.6)
    with against("left", 2.0): radiator(0, 0.7); scan("painted_wooden_chair_01", 0.75, -0.3, 0, 0.3); scan("cassette_player", 0.75, -0.3, 0.58, 0.2)
    bulb(0.05, 1.8, 2.05, 2400, 55, flex=True); mug(-0.95, 2.75, 0, "#7d95a0"); newspaper(0.15, 2.55, 0.0, 0.5); slippers(0.55, 2.45, "#2a2422", 0.4)


@room("lounge, 1974: circles on the wall, teak, an orange globe")
def r08():
    shell(paint("#c9b48a", 0.85), plain("#8a4a22"), surf("ceiling boards", None, 0.45, img=paper_image("tongue", "#b98a55", "#6a4424"), tile=0.8), back=printed("circles", "#c9a45a", "#a8501f", "#5e2f18", 0.7), cornice=0.04)
    with against("back", 0): cabinet(0.1, 1.9, 0.62, 0.42, wood("teak"), 4, 0, legs=0.15); television(-0.45, -0.22, 0.62, w=0.55, on=False); table_lamp(0.7, -0.2, 0.62, 2400, 16, "#c4642a", "#f09a4a", 1.1); scan("potted_plant_01", -1.4, -0.38, 0, 1); b = Bits(); row(b, "vases", 0.05, 0.45, -0.2, 0.62, 0.25, ["#c4642a", "#5e2f18", "#d9a441"]); b.done("gloss")
    with against("left", 1.9): sofa(0, 1.9, cloth("#7a4a24"), seats=3, pillows=[cloth("#d98a3a"), cloth("#c9b07a")]); poster(0, 1.35, 1.0, 0.7, 3)
    with against("right", 2.3): shelves(0, 1.3, 1.9, 0.3, wood("teak", 1), 5, fill=["sleeves", "books", "vases", "books", "books"], seed=31)
    with against("right", 1.05): armchair(0, cloth("#a8582a"))
    rug(0, 1.7, 1.6, 1.6, 4); pendant(0, 1.75, 2500, 50, 0.55, 0.24, "#f0a050", "globe"); drapes(printed("circles", "#c98a3a", "#a8501f", "#e0c890", 0.5, through=0.35), 0.5)


@room("dining room: carved dresser, plates, a chandelier")
def r09():
    shell(printed("damask", "#7a3a30", "#8f4a3a", tile=0.55), boards_dark(), rail=2.1, dado=(paint("#d0c5a8", 0.4), 0.9))
    with against("back", 0): scan("vintage_cabinet_01", 0, -0.3); picture(-1.42, 1.3, 0.5, 0.65, 5); picture(1.42, 1.3, 0.5, 0.65, 2)
    with against("left", 1.9): table(0, 1.5, 0.75, 0.75, wood("mahogany"), cloth_=paint("#ddd5c2", 0.9)); scan("tea_set_01", 0, -0.4, 0.76); sconce(-0.6, 1.65, 2300, 7); sconce(0.6, 1.65, 2300, 7); picture(0, 1.35, 0.85, 0.6, 0)
    with against("right", 2.5): scan("dining_chair_02", 0, -0.35)
    with against("right", 1.75): cabinet(0, 0.9, 0.85, 0.4, wood("mahogany"), 2, 2); picture(0, 1.3, 0.8, 0.6, 1); table_lamp(0.2, -0.2, 0.85, 2400, 8, s=0.8); scan("wine_bottles_01", -0.4, -0.2, 0.85, 0, 0.8)
    with against("right", 1.0): scan("dining_chair_02", 0, -0.35)
    rug(0, 1.8, 1.7, 2.0, 1); rose(0, 1.8, 0.4); scan("Chandelier_02", 0, 1.8, S["H"] - 0.91); [point(0.24 * math.cos(a), 1.8 + 0.24 * math.sin(a), S["H"] - 0.45, 2400, 7, 0.02) for a in np.linspace(0, 2 * pi, 6, endpoint=False)]
    drapes(surf("velvet red", "#5e1c1a", 0.8, scan="velour_velvet", tile=0.6, sheen=0.6), 0.6)


@room("kitchen, 1958: yellow units, big fridge, table for two")
def r10():
    shell(paint("#cdbb84", 0.6), check("#d6cdb4", "#8c3a2c", 0.6), skirt=0.1, cornice=0.05)
    m = paint("#d6b24e", 0.3)
    with against("back", 0): kitchen_run(-0.45, 1.9, m, paint("#a83a2c", 0.25), sink=-0.75, tiles=metro(), units=4, wall_m=paint("#ddd2b2", 0.35)); fridge(1.42, 0.66, 1.65, 0.62, "#c9d2c4"); scan("electric_stove", 0.8, -0.34); clock(0.82, 1.8, 0.15, paint("#a83a2c", 0.3))
    with against("right", 1.6): table(0, 0.9, 0.7, 0.75, paint("#c9c2ae", 0.2)); scan("tea_set_01", 0, -0.35, 0.76, 0, 0.7); picture(0, 1.35, 0.55, 0.42, 2); shelves(0, 0.9, 0.3, 0.16, m, 1, z=1.85, fill="jars", seed=5)
    with against("right", 0.85): scan("painted_wooden_chair_01", 0, -0.35, 0, -1.6)
    with against("left", 1.9): shelves(0, 1.1, 0.75, 0.2, m, 2, z=1.35, fill=["plates", "tins"], seed=41); cabinet(0, 1.2, 0.9, 0.4, m, 2, 2, top=paint("#a83a2c", 0.25)); scan("vintage_electric_kettle", 0.2, -0.2, 0.9); b = Bits(); row(b, "loaves", -0.45, -0.1, -0.2, 0.9, 0.2); b.done()
    pendant(0, 1.7, 3000, 60, 0.5, 0.2, "#c9402c", "enamel"); drapes(printed("gingham", "#e0d8c0", "#c08a2c", tile=0.16, through=0.35), 0.42)


@room("bedsit: a divan, a basin, a gas ring, everything in one room")
def r11():
    shell(printed("trellis", "#b0a27c", "#9a8a62", "#7a4a3a", 0.35), lino("#7a5a40"), surf("ceiling cracked", "#c4b48f", 0.9, scan="worn_plaster_wall", tile=2.7, stain=0.4))
    with against("back", -0.55): daybed(0, 1.95, 0.85, wood("oak"), cloth("#7a3a30"), seed=4); shelves(0, 1.1, 0.35, 0.2, wood("oak"), 1, z=1.35, fill="books", seed=6, open_=True); picture(-0.1, 1.8, 0.45, 0.33, 7)
    with against("back", 1.15): cabinet(0, 0.95, 0.85, 0.5, paint("#9aa58a", 0.4), 2, 1); scan("pot_enamel_01", -0.2, -0.25, 0.85); shelves(0, 0.95, 0.7, 0.2, paint("#9aa58a", 0.4), 2, z=1.4, fill=["tins", "cups"], seed=7); sconce(-0.55, 1.75, 2500, 8)
    with against("left", 1.9): wardrobe(0, 0.95, 1.85, wood("oak", 1)); scan("cardboard_box_01", 0, -0.28, 1.92)
    with against("right", 2.1): basin(0); mirror(0, 1.35, 0.4, 0.5); box(0, -0.007, 0.95, 0.75, 0.014, 0.4, metro(), 0); tube([(-0.6, -0.08, 1.95), (0.6, -0.08, 1.95)], 0.005, iron()); 
    with against("right", 1.1): radiator(0, 0.6, 0.55); picture(0, 1.3, 0.4, 0.55, 5)
    rug(0.1, 1.7, 1.3, 0.9, 6, 0.05); pendant(0.1, 1.8, 2600, 42, 0.5, 0.18, "#d9a878"); drapes(cloth("#8a7a4a"), 0.55)


def basin(x, z=0.8):
    lathe([(0.0, 0), (0.12, 0.0), (0.24, 0.1), (0.27, 0.15), (0.255, 0.155), (0.2, 0.09), (0, 0.05)], white(), "Basin", 32, loc=(x, -0.24, z - 0.12), scale=(1, 0.82, 1))
    lathe([(0.1, 0), (0.07, 0.1), (0.07, 0.6), (0.11, 0.7)], white(), "Pedestal", 24, loc=(x, -0.2, 0))
    for s in (-1, 1): lathe([(0.012, 0), (0.012, 0.06), (0.028, 0.065), (0, 0.085)], steel(), "Tap", 12, loc=(x + s * 0.1, -0.08, z + 0.02)); tube([(x + s * 0.1, -0.08, z + 0.05), (x + s * 0.1, -0.16, z + 0.05), (x + s * 0.1, -0.17, z + 0.03)], 0.009, steel(), "Spout", res=2)


@room("the piano room: upright piano, sheet music, a standard lamp")
def r12():
    shell(printed("damask", "#8b9476", "#7c8566", tile=0.6), boards(), rail=2.05)
    with against("back", 0.2): piano(0); picture(-0.42, 1.45, 0.4, 0.5, 5); picture(0.1, 1.5, 0.5, 0.4, 2); picture(0.58, 1.45, 0.34, 0.45, 11); scan("standing_picture_frame_01", -0.5, -0.17, 1.23, -1.3); scan("ceramic_vase_02", 0.5, -0.17, 1.23, 0, 0.9)
    with against("free", (0.2, 2.72)): box(0, 0, 0.42, 0.6, 0.34, 0.08, surf("leather b", "#3a1f18", 0.4), 0.02); [box(a * 0.25, c * 0.12, 0, 0.04, 0.04, 0.42, wood("black"), 0.004) for a in (-1, 1) for c in (-1, 1)]
    with against("back", -1.3): shelves(0, 0.8, 1.35, 0.3, wood("walnut", 1), 4, fill="books", seed=51); scan("mantel_clock_01", 0, -0.15, 1.36)
    with against("free", (1.4, 3.1)): floor_lamp(0, 0, 2500, 30, 1.65)
    with against("left", 1.7): scan("Sofa_01", 0, -0.42, 0, 0, 1.05); picture(0, 1.3, 1.0, 0.65, 0)
    with against("right", 1.7): night_window(0, 0.85, 0.9, 1.4); radiator(0, 0.9, 0.5); curtain(-0.85, -0.46, 0.1, 2.4, cloth("#a8894a"), seed=8); curtain(0.46, 0.85, 0.1, 2.4, cloth("#a8894a"), seed=9)
    rug(0, 1.6, 2.0, 1.4, 0); rose(0, 1.8, 0.36); newspaper(-1.35, 1.75, 0.45, 1.2)


@room("a young person's room: posters, single bed, clip lamp, cassettes")
def r13():
    shell(paint("#7f95a0", 0.75), plain("#4a5560"), cornice=0.05)
    with against("left", 2.2): daybed(0, 2.0, 0.9, paint("#ddd6c4"), printed("check", "#3f5a78", "#c9563a", tile=0.5), seed=7); poster(-0.5, 1.15, 0.6, 0.8, 40); poster(0.2, 1.25, 0.5, 0.65, 41); poster(0.72, 1.1, 0.42, 0.6, 42)
    with against("back", 0.55): desk(0, 1.4, 0.6, wood("pine")); scan("desk_lamp_arm_01", 0.55, -0.2, 0.84, 0.4, 0.75); point(0.42, -0.36, 1.2, 2800, 22); papers(-0.1, -0.35, 0.76, 5, 0.25, 4); scan("cassette_player", -0.5, -0.2, 0.87, 0, 1.3); shelves(0, 1.4, 0.75, 0.22, wood("pine"), 2, z=1.45, fill=["books", "boxes"], seed=61, open_=True); poster(-1.35, 1.2, 0.55, 0.75, 44)
    with against("free", (0.5, 2.6)): swivel(0, 0, "#9a3a2c", 2.9)
    with against("right", 2.3): wardrobe(0, 0.9, 1.85, paint("#d2cab4", 0.4)); 
    with against("right", 1.3): shelves(0, 0.8, 1.2, 0.3, wood("pine", 1), 4, fill=["sleeves", "boxes", "books", "boxes"], seed=62); scan("television_02", 0, -0.18, 1.22, 0, 0.9); poster(0, 1.75, 0.6, 0.45, 27)
    rug(0.2, 1.5, 1.2, 1.2, 4); pendant(0, 1.6, 2800, 0.25, 0.4, 0.24, "#f2ead8", "globe"); drapes(cloth("#3f5a78", 0.3), 0.5); slippers(-0.35, 1.7, "#d2cab4", 0.7); slippers(0.8, 1.3, "#9a3a2c", 1.1); basket(1.25, 3.2)


@room("bathroom: a bath along the wall, white tiles, a fan of steam-dulled mirror", 0.22)
def r14():
    shell(paint("#a9bdb4", 0.5), check("#d6d2c4", "#2f3a38", 0.4), dado=(tiles("#d3d6cc", "#8a8a7c", 0.6), 1.45), skirt=0, cornice=0.05)
    with against("back", -0.65):
        box(0, -0.38, 0, 1.75, 0.75, 0.5, paint("#c9cfc6", 0.3), 0.01, "Bath panel"); box(0, -0.38, 0.5, 1.8, 0.8, 0.06, white(), 0.03, "Bath rim", 4); box(0, -0.38, 0.561, 1.5, 0.52, 0.002, surf("bath bowl", "#8f948c", 0.15), 0, "Bowl")
        for s in (-1, 1): lathe([(0.014, 0), (0.014, 0.1), (0.03, 0.11), (0, 0.13)], steel(), "Tap", 12, loc=(-0.75, -0.38 + s * 0.09, 0.56))
        tube([(-1.0, -0.76, 2.1), (0.95, -0.76, 2.1)], 0.012, steel(), "Rail"); curtain(0.5, 0.92, 0.45, 2.1, printed("dots", "#d9d6c8", "#7fa0a0", tile=0.2, through=0.4), 0.04, rod=False, seed=4)
        night_window(-0.25, 1.65, 0.6, 0.6, bars=(1, 2))
    with against("back", 0.95): basin(0); mirror(0, 1.35, 0.5, 0.65); tube_light_wall(0, 2.1); shelves(0, 0.55, 0.2, 0.12, white(), 1, z=1.12, fill="jars", seed=3, open_=True)
    with against("right", 2.4): scan("wicker_basket_01", 0, -0.25, 0, 0, 1.6); tube([(-0.35, -0.07, 1.2), (0.35, -0.07, 1.2)], 0.01, steel()); curtain(-0.28, 0.2, 0.6, 1.2, cloth("#b5603a"), 0.02, 3, rod=False)
    with against("right", 1.3): cabinet(0, 0.6, 1.7, 0.35, paint("#d5d0bf", 0.35), 1); 
    with against("left", 1.5): door(0, paint("#d5d0bf", 0.35)); coats(-0.75, 1.55, 2, ("#c9c2ae", "#7fa0a0"), 0.4)
    rug(0.6, 2.2, 0.8, 0.5, 6); ceiling_bowl(0, 1.9, 2900, 50, 0.15)


def tube_light_wall(x, z, w=0.45, k=3200, watts=14):
    box(x, -0.03, z, w, 0.05, 0.05, white(), 0.01, "Mirror light"); o = tube([(x - w / 2 + 0.03, -0.07, z + 0.02), (x + w / 2 - 0.03, -0.07, z + 0.02)], 0.016, glow(k, 9), "Tube", res=3); o.visible_diffuse = False
    point(x, -0.12, z, k, watts, 0.05)


@room("a grandmother's parlour: carved settee, many small pictures, china")
def r15():
    shell(printed("sprig", "#b59f86", "#8a4a52", "#5f6b48", 0.3), carpet("#6a3a34"), rail=2.15)
    with against("back", 0):
        scan("Sofa_01", -0.15, -0.42, 0, 0, 1.1); r = random.Random(3)
        for i, (x, z) in enumerate(((-0.95, 1.2), (-0.5, 1.15), (-0.05, 1.2), (0.42, 1.15), (-0.75, 1.65), (-0.25, 1.62), (0.25, 1.65), (0.62, 1.62))): picture(x, z, r.uniform(0.28, 0.4), r.uniform(0.3, 0.42), (5, 11, 2, 17, 1, 23, 8, 29)[i], brass() if i % 3 == 0 else None)
        cabinet(1.35, 0.75, 0.8, 0.4, wood("mahogany"), 2, 1); table_lamp(1.35, -0.2, 0.8, 2400, 22, "#a86a6a", "#f0c89a", 1.1); table(-1.45, 0.45, 0.45, 0.62, wood("mahogany"), cloth_=paint("#ddd5c2", 0.9)); table_lamp(-1.45, -0.25, 0.62, 2400, 16, "#c9b89a", "#f0c89a")
    with against("left", 1.7): scan("ArmChair_01", 0, -0.45); scan("fancy_picture_frame_01", 0, 0, 1.6, 0, 1.6)
    with against("right", 1.8): shelves(0, 1.1, 1.75, 0.32, wood("mahogany", 1), 5, fill=["books", "plates", "cups", "vases", "plates"], seed=71, kind="gloss"); scan("wall_clock", 0, 0, 2.1, 0, 1)
    rug(0, 1.8, 2.0, 1.5, 0); drapes(surf("velvet gold", "#8a6a2c", 0.8, scan="velour_velvet", tile=0.6, sheen=0.6), 0.65); rose(0, 1.7, 0.36)


@room("a painter's room: canvases against the walls, an easel, a hard lamp")
def r16():
    shell(plaster("#c4b99c"), boards("#8a7050"), cornice=0)
    for w, s, n, sd in (("back", 0.9, 3, 0), ("left", 2.2, 3, 3), ("right", 2.4, 2, 7)):
        with against(w, s):
            for i in range(n):
                a, b = (0.9, 0.7) if i % 2 else (0.6, 0.85); o = box((i - 1) * 0.35, -0.16 - i * 0.05, 0, a, 0.02, b, paint("#cfc4a4", 0.9), 0.002, "Canvas", rot=(-0.14, 0, 0)); q = pic((i - 1) * 0.35, -0.172 - i * 0.05, 0.0, a - 0.01, b - 0.01, P._art.setdefault(sd + i, image(f"art {sd + i}", art_image(sd + i)))); q.rotation_euler = (-0.14, 0, 0)
    with against("back", -0.7):
        for a in (-0.25, 0.25): tube([(a, -0.35, 0), (a * 0.15, -0.12, 1.9)], 0.018, wood("pine"), "Easel", res=2)
        box(0, -0.32, 0.72, 0.6, 0.05, 0.03, wood("pine"), 0.004); o = box(0, -0.29, 0.75, 0.75, 0.02, 0.9, paint("#cfc4a4", 0.9), 0.002, "Canvas", rot=(-0.1, 0, 0)); q = pic(0, -0.302, 0.75, 0.74, 0.89, P._art.setdefault(12, image("art 12", art_image(12)))); q.rotation_euler = (-0.1, 0, 0)
    with against("back", 0.9): poster(0, 1.4, 0.6, 0.45, 13); poster(0.5, 1.55, 0.3, 0.4, 9); poster(-0.45, 1.6, 0.35, 0.28, 19)
    with against("left", 1.1): table(0, 1.0, 0.55, 0.78, wood("pine")); b = Bits(); row(b, "jars", -0.45, 0.45, -0.3, 0.78, 0.2, ["#3a5a7a", "#a8322a", "#d6a83c", "#d8d0b8", "#3e6b4a"]); b.done(); shelves(0, 1.0, 0.7, 0.2, wood("pine"), 2, z=1.35, fill=["jars", "tins"], seed=15, open_=True)
    with against("right", 1.1): scan("metal_stool_01", 0, -0.35); poster(0, 1.3, 0.7, 0.5, 6)
    with against("back", 0.05): scan("wooden_ladder", 0.0, -0.4, 0, 0.3)
    bulb(-0.2, 1.9, 2.15, 3200, 60, 1.3, flex=True)


@room("sewing room: a dress on a form, bolts of cloth, the machine by its lamp")
def r17():
    shell(printed("stripe", "#c0a894", "#b39a86", "#96685e", 0.4), boards(), rail=2.1)
    with against("back", -0.95): shelves(0, 1.45, 1.95, 0.35, wood("oak", 1), 5, fill="folds", seed=81, cols=["#7a2f38", "#3f5a78", "#c9a35c", "#5f7a5a", "#d8cdb0", "#8a5a7a", "#2f2b2a", "#b5643a"])
    with against("back", 0.55): dress(0, -0.35, "#3f5f6a", 1.5, 0.28, seed=5); picture(0.0, 1.75, 0.5, 0.35, 8)
    with against("back", 1.35): dress(0, -0.32, "#8a3a30", 1.45, 0.16, seed=8, sleeve=True)
    with against("left", 1.7): table(0, 1.2, 0.6, 0.76, wood("walnut")); b = Bits(); b.box(0, -0.32, 0.76, 0.42, 0.18, 0.05, "#141210"); b.box(0.13, -0.32, 0.81, 0.08, 0.1, 0.2, "#141210"); b.box(-0.03, -0.32, 0.98, 0.36, 0.09, 0.08, "#141210"); b.turn(0.23, -0.32, 0.93, [(0, 0), (0.07, 0), (0.07, 0.02), (0, 0.02)], "#b9a35c", 1, 18, "x"); b.box(-0.17, -0.32, 0.84, 0.03, 0.03, 0.15, "#8b8778"); b.done("gloss"); table_lamp(0.48, -0.2, 0.76, 2700, 20, "#5a7a6a"); soft(-0.35, -0.36, 0.76, 0.3, 0.35, 0.06, cloth("#7a2f38"), 0.5); pinboard(0, 1.3, 0.9, 0.6, 3)
    with against("right", 1.9): mirror(0, 0.25, 0.65, 1.6); 
    with against("right", 1.1): scan("Ottoman_01", 0, -0.35, 0, 0, 0.8); coats(0, 1.7, 4, ("#c9a35c", "#5f7a5a", "#8a5a7a", None), 0.8)
    rug(0.1, 1.6, 1.4, 1.0, 7); pendant(0, 1.8, 2900, 40, 0.42, 0.22); drapes(cloth("#b9a67e", 0.35), 0.45)


@room("a kitchen after supper: only the light over the stove", 0.08)
def r18():
    shell(paint("#a89a7c", 0.6), boards("#6b5038"), skirt=0.1)
    m = wood("oak")
    with against("back", 0): kitchen_run(-0.95, 1.6, m, surf("worktop dark", "#4a4238", 0.25), sink=-1.1, tiles=metro("#b8b39c", "#5a5546"), units=3); scan("electric_stove", 0.2, -0.34); box(0.2, -0.22, 1.6, 0.6, 0.44, 0.12, steel(), 0.02, "Hood"); box(0.2, -0.12, 1.72, 0.3, 0.24, 0.98, steel(), 0.01, "Flue"); K.light("area", (0.2, -0.22, 1.59), 2700, 20, "lit", 0.4, size_y=0.2); box(0.2, -0.22, 1.592, 0.36, 0.16, 0.007, glow(2700, 6), 0); scan("pot_enamel_01", 0.1, -0.24, 0.87); kitchen_run(1.15, 1.25, m, surf("worktop dark", "#4a4238", 0.25), tiles=metro("#b8b39c", "#5a5546"), units=3)
    with against("left", 2.0): table(0, 1.1, 0.7, 0.75, m); scan("wine_bottles_01", -0.3, -0.3, 0.75, 0, 0.9, only=["wine_bottles_01_b"]); picture(0, 1.3, 0.6, 0.45, 2)
    with against("right", 1.6): fridge(0, 0.7, 1.8, 0.65, "#b9bab0"); 
    with against("left", 1.1): scan("painted_wooden_chair_01", 0, -0.35, 0, 1.5)
    pendant(-0.2, 1.7, 2500, 4, 0.55, 0.2, "#7a4a2a", "enamel")


@room("dressing table with a ring of bulbs, a rosy bedroom")
def r19():
    shell(printed("damask", "#b98a7c", "#a87869", tile=0.5), carpet("#8a5a52"), rail=2.2)
    with against("back", 0.7):
        cabinet(-0.5, 0.42, 0.76, 0.42, paint("#ddcfb8", 0.3), 0, 1, rows=4, drawer_h=0.16); cabinet(0.5, 0.42, 0.76, 0.42, paint("#ddcfb8", 0.3), 0, 1, rows=4, drawer_h=0.16); box(0, -0.22, 0.76, 1.45, 0.46, 0.03, paint("#ddcfb8", 0.3), 0.01); mirror(0, 0.95, 0.85, 0.75, paint("#ddcfb8", 0.3))
        for i in range(4):
            for s in (-1, 1): bulb(s * 0.47, -0.06, 0.98 + i * 0.22, 2600, 3, 0.8)
        b = Bits(); row(b, "jars", -0.5, 0.5, -0.2, 0.79, 0.12, ["#d9b8a0", "#a85a5a", "#e0d6c0", "#7a9a9a"], gaps=0.4); b.done("gloss"); scan("Ottoman_01", 0, -0.75, 0, 0, 0.65)
    with against("back", -0.95): bed(0, 1.25, 1.9, paint("#ddcfb8", 0.3), cloth("#a8606a"), seed=9); picture(0, 1.35, 0.6, 0.45, 8)
    with against("right", 2.0): wardrobe(0, 1.3, 2.05, paint("#d9c9ae", 0.35)); 
    with against("left", 1.2): cabinet(0, 0.7, 1.0, 0.4, paint("#ddcfb8", 0.3), 0, 1, rows=5, drawer_h=0.17); table_lamp(0, -0.2, 1.0, 2400, 12, "#c98a8a", "#f5c0a0"); picture(0, 1.6, 0.4, 0.5, 2)
    drapes(surf("satin rose", "#a86a6a", 0.4, scan="floral_jacquard", tile=0.5, sheen=0.5), 0.6)


@room("a fish tank for a lamp: green water light, a sleeping sitting room", 0.075)
def r20():
    shell(printed("atom", "#a89f80", "#7a4a34", "#4f6a68", 0.8), plain("#5a5a48"), cornice=0.05)
    with against("back", -0.1):
        cabinet(0, 1.3, 0.72, 0.42, wood("teak"), 3, 0); box(0, -0.2, 0.72, 1.05, 0.38, 0.03, iron(), 0.004); box(0, -0.2, 1.24, 1.05, 0.38, 0.06, iron(), 0.008)
        g = Graph("tank") if "tank" not in P._m else None
        if g: z = g.split(g.node("TexCoord").outputs["Generated"])[2]; P._m["tank"] = g.finish(g.node("Emission", {0: g.mix(z, (0.02, 0.16, 0.13), (0.25, 0.75, 0.6)), 1: 0.8}).outputs[0])
        box(0, -0.2, 0.75, 1.0, 0.34, 0.49, P._m["tank"], 0, "Tank"); b = Bits()
        for i in range(12): b.blob(R.uniform(-0.42, 0.42), -0.375, 0.85 + R.random() * 0.33, 0.06, 0.004, 0.03, R.choice(["#e07a2a", "#d9b23c", "#c8c8c0"]))
        for i in range(24): b.box(R.uniform(-0.48, 0.48), -0.374, 0.76, 0.012, 0.004, R.uniform(0.1, 0.34), "#1f4a2a", lean=R.uniform(-0.25, 0.25))
        b.box(0, -0.373, 0.75, 1.0, 0.004, 0.05, "#a08a5a"); b.done(); K.light("area", (0, -0.42, 1.0), (0.5, 1.0, 0.85), 12, "lit", 1.0, aim=(0, -2, 0.9), size_y=0.45); K.light("area", (0, -0.2, 1.31), (0.5, 1.0, 0.85), 4, "lit", 0.9, aim=(0, -0.2, 3), size_y=0.3)
        picture(0, 1.65, 0.8, 0.5, 9)
    with against("back", 1.25): shelves(0, 0.85, 1.9, 0.3, wood("teak", 1), 5, fill=["books", "books", "vases", "books", "sleeves"], seed=91)
    with against("left", 1.8): sofa(0, 1.8, cloth("#6a6a4a"), pillows=[cloth("#b5643a")]); poster(0, 1.35, 0.9, 0.6, 15)
    with against("right", 1.6): armchair(0, cloth("#8a5a34")); picture(0, 1.4, 0.5, 0.4, 7)
    with against("free", (1.4, 1.1)): floor_lamp(0, 0, 2300, 14, 1.5, "#e0a868")


@room("box room: trunks, cartons, a bicycle wheel, a model ship")
def r21():
    shell(plaster("#a5977a"), boards("#7a6040"), surf("ceiling", "#d8d0bf", 0.85), left=surf("tongue", None, 0.6, img=paper_image("tongue", "#b5a684", "#6f6248"), tile=0.7))
    with against("back", 0): shelves(-0.85, 1.6, 1.9, 0.4, wood("pine", 1), 4, fill=["boxes", "folds", "boxes", "books"], seed=101); scan("vintage_suitcase", -0.85, -0.2, 1.93, 0, 0.75); scan("wooden_crate_01", 0.8, -0.3); scan("cardboard_box_01", 0.65, -0.3, 0.33, 0.2, 1.1); scan("cardboard_box_01", 1.35, -0.35, 0, -0.3, 1.4); ship(0.8, -0.2, 1.45); box(0.8, -0.16, 1.4, 1.2, 0.3, 0.03, wood("pine"), 0.004)
    with against("left", 1.9): scan("metal_tool_chest", 0, -0.3); scan("wooden_ladder", 0.7, -0.35, 0, 1.5); lathe([(0.3, -0.012), (0.315, 0), (0.3, 0.012), (0.29, 0)], iron(), "Wheel", 40, loc=(-0.1, -0.03, 1.5), rot=(pi / 2, 0, 0)); [tube([(-0.1, -0.03, 1.5), (-0.1 + 0.3 * math.cos(a), -0.03, 1.5 + 0.3 * math.sin(a))], 0.0025, steel(), "Spoke", res=1) for a in np.linspace(0, 2 * pi, 18, endpoint=False)]
    with against("right", 2.0): cabinet(0, 1.1, 0.95, 0.45, wood("oak"), 2, 2); scan("filmstrip_projector_8mm", 0.2, -0.22, 0.95, 0.4); scan("vintage_video_camera", -0.3, -0.2, 0.95); picture(0, 1.5, 0.7, 0.5, 4)
    with against("right", 1.0): scan("wooden_broom", 0, -0.12, 0.13, 0.1); scan("hand_truck", 0.35, -0.3)
    bulb(0, 1.7, 2.3, 2600, 50, flex=True)


def ship(x, y, z, s=1.0):
    b = Bits(); b.blob(x, y, z + 0.09 * s, 0.6 * s, 0.13 * s, 0.13 * s, "#4a2416", 0.7); b.box(x, y, z + 0.12 * s, 0.5 * s, 0.1 * s, 0.02 * s, "#a07a4e"); b.box(x, y, z, 0.3 * s, 0.1 * s, 0.03 * s, "#2a1c14")
    for i, h in ((-0.17, 0.42), (0.0, 0.5), (0.17, 0.4)):
        b.box(x + i * s, y, z + 0.13 * s, 0.01, 0.01, h * s, "#6b4326")
        for k in range(3): b.box(x + i * s, y - 0.012, z + (0.2 + k * 0.12) * s, (0.17 - k * 0.03) * s, 0.012, 0.1 * s, "#ddd3b8")
    b.done()


@room("landing: stairs going up along the wall, a lamp on the newel")
def r22():
    shell(printed("stripe", "#8f9a86", "#7f8a76", "#c9b88a", 0.4), carpet("#5e2f28"), dado=(paint("#cfc5aa", 0.4), 0.95))
    with against("back", 0): flight(-0.55, 9, 0.19, 0.235, 0.8, paint("#cfc5aa", 0.4), wood("oak"), side=paint("#cfc5aa", 0.4), carpet=carpet("#7a2f28")); picture(-1.35, 1.35, 0.4, 0.5, 5); picture(-0.55, 1.6, 0.38, 0.32, 1); picture(0.1, 1.95, 0.38, 0.32, 7)
    with against("left", 2.1): door(0, paint("#cfc5aa", 0.4)); picture(-0.85, 1.3, 0.4, 0.55, 11)
    with against("right", 1.4): scan("painted_wooden_cabinet", 0, -0.35, 0, 0, 0.8); phone(-0.15, -0.3, 0.95, "#5a1f1a"); table_lamp(0.2, -0.3, 0.95, 2500, 16, "#4f6a68"); mirror(0, 1.5, 0.5, 0.6)
    pendant(-0.4, 1.5, 2700, 45, 0.5, 0.17, "#f0e4c8", "globe"); rug(-0.3, 1.4, 1.2, 1.8, 5)


@room("a flat done up in 1991: pale sofa, an uplighter washing the ceiling", 0.2)
def r23():
    shell(paint("#c9bfae", 0.8), boards("#a8845a"), cornice=0.0, back=paint("#a9b0a8", 0.8))
    with against("back", 0): sofa(-0.1, 2.1, cloth("#c2b8a4"), seats=3, pillows=[cloth("#3f5f6a"), cloth("#b5643a"), cloth("#d9c9a0")]); poster(-0.1, 1.2, 1.3, 0.85, 3)
    with against("free", (1.4, 3.2)): lathe([(0, 0), (0.15, 0), (0.15, 0.02), (0.012, 0.03), (0.012, 1.75), (0.03, 1.77), (0.15, 1.86), (0.145, 1.86), (0.0, 1.78)], iron(), "Uplighter", 32); lathe([(0, 1.82), (0.12, 1.845)], glow(2900, 14), "Lamp", 24); K.light("spot", (0, 0, 1.87), 2900, 160, "lit", 0.1, aim=(0, -0.2, 3), angle=150)
    with against("left", 2.2): cabinet(0, 1.5, 0.5, 0.45, paint("#2a2826", 0.3), 3, 0); scan("television_02", -0.3, -0.24, 0.5, 0, 1.3); b = Bits(); row(b, "boxes", 0.1, 0.7, -0.22, 0.5, 0.2, ["#2a2826", "#3a3a3a", "#6b2a24"]); b.done(); poster(0, 1.4, 0.8, 0.6, 9)
    with against("right", 1.9): shelves(0, 1.6, 2.1, 0.32, paint("#ddd6c6", 0.4), 6, fill=["boxes", "books", "books", "vases", "books", "boxes"], seed=111)
    with against("back", -1.47): scan("potted_plant_01", 0, -0.3, 0, 2.0, 1.0)      # big plants stand at the back: near the opening they stretch
    rug(-0.1, 1.7, 1.8, 1.2, 7)


@room("a rich man's library: panelling, gilt frames, green chair, chandelier")
def r24():
    shell(panelled(), boards_dark(), surf("ceiling lib", "#c0b08c", 0.8), trim=wood("mahogany"), cornice=0.14); raised(wood("walnut", 1), 2.3); rose(0, 1.8, 0.4)
    with against("back", 0): fireplace(0, surf("marble dark", "#4a4640", 0.2, scan="marble_01", tile=1.0), 1.4, 1.15); scan("fancy_picture_frame_01", 0, -0.035, 1.6, 0, 1.7); shelves(-1.3, 0.95, 2.3, 0.3, wood("mahogany", 1), 6, seed=121, cols=["#5a2320", "#26384a", "#3b4a31", "#7a5b33", "#3f2a1d"]); shelves(1.3, 0.95, 2.3, 0.3, wood("mahogany", 1), 6, seed=122, cols=["#5a2320", "#26384a", "#3b4a31", "#7a5b33", "#3f2a1d"]); scan("mantel_clock_01", 0, -0.09, 1.105, 0, 1.3)
    with against("left", 2.1): scan("GreenChair_01", 0, -0.42, 0, 0, 1.05); scan("fancy_picture_frame_01", 0, -0.035, 1.6, 0, 1.3); sconce(-0.6, 1.6, 2300, 7); sconce(0.6, 1.6, 2300, 7)
    with against("right", 2.0): scan("vintage_cabinet_01", 0, -0.28, 0, 0, 0.85)
    with against("left", 1.0): table(0, 0.55, 0.5, 0.65, wood("mahogany")); table_lamp(0, -0.28, 0.65, 2400, 16, "#7a5a2a", "#e6b870")
    rug(0, 1.7, 2.2, 1.7, 0); scan("Chandelier_02", 0, 1.8, S["H"] - 0.91); [point(0.24 * math.cos(a), 1.8 + 0.24 * math.sin(a), S["H"] - 0.45, 2400, 8, 0.02) for a in np.linspace(0, 2 * pi, 6, endpoint=False)]


@room("kitchen, 1977: brown units, orange tiles, a strip light", 0.22)
def r25():
    shell(printed("circles", "#c2a468", "#a5682c", "#6a4a24", 0.35), lino("#7a4a28"), skirt=0.1, cornice=0.0)
    m = surf("unit brown", "#6a4224", 0.3)
    with against("back", 0): kitchen_run(0, 2.9, m, paint("#c9b88c", 0.25), sink=0.1, tiles=tiles("#c9642a", "#8a7a58", 0.5), wall_units=False, units=6); cabinet(-1.05, 0.85, 0.65, 0.32, m, 2, z=1.5, knob=steel()); cabinet(1.1, 0.85, 0.65, 0.32, m, 2, z=1.5, knob=steel()); night_window(0.05, 1.35, 1.0, 0.85, bars=(2, 1)); scan("vintage_electric_kettle", -0.8, -0.3, 0.89); b = Bits(); row(b, "jars", 0.7, 1.3, -0.25, 0.89, 0.2, ["#c9642a", "#8a5a2a"]); b.done()
    with against("left", 2.1): scan("electric_stove", 0, -0.35); box(0, -0.25, 1.55, 0.6, 0.5, 0.15, m, 0.01, "Hood"); pans(0.75, 1.75, 2)
    with against("left", 1.15): cabinet(0, 0.9, 0.88, 0.5, m, 2, 2, top=paint("#c9b88c", 0.25), knob=steel()); scan("jug_01", 0.1, -0.25, 0.88); picture(0, 1.45, 0.5, 0.4, 3)
    with against("right", 1.9): fridge(0, 0.62, 1.5, 0.6, "#b9a060"); clock(0, 1.95, 0.16, paint("#c9642a", 0.3))
    with against("right", 1.0): scan("bar_chair_round_01", 0, -0.3)
    tube_light(0, 1.7, 1.2, 3600, 46)


@room("an old man's bedroom: iron bed, wireless, a clock, one lamp", 0.13)
def r26():
    shell(printed("trellis", "#9a8f70", "#887c5c", "#6a5038", 0.4), lino("#5a4632"), surf("ceiling smoked", "#b59a68", 0.85, scan="painted_plaster_wall", tile=2.5, stain=0.5), rail=2.0)
    m = iron()
    with against("back", -0.5):
        for x in np.linspace(-0.42, 0.42, 7): tube([(x, -0.04, 0.3), (x, -0.04, 1.1)], 0.008, m, "Bar", res=2); tube([(x, -1.95, 0.3), (x, -1.95, 0.72)], 0.008, m, "Bar", res=2)
        for y, h in ((-0.04, 1.12), (-1.95, 0.74)): tube([(-0.5, y, 0), (-0.5, y, h), (0.5, y, h), (0.5, y, 0)], 0.016, m, "Bedstead", res=3); [lathe([(0, 0), (0.025, 0.012), (0.025, 0.035), (0, 0.05)], brass(), "Ball", 14, loc=(s * 0.5, y, h + 0.01)) for s in (-1, 1)]
        soft(0, -1.0, 0.28, 0.98, 1.86, 0.2, paint("#d0c8b2", 0.9), 0.14); soft(0, -0.28, 0.45, 0.62, 0.4, 0.15, paint("#ded7c6", 0.9), 0.45); blanket(0, -0.55, 0.95, 1.36, 0.46, cloth("#5f5a48"), seed=12); picture(0, 1.4, 0.5, 0.4, 5)
    with against("back", 0.4): nightstand(0, wood("oak"), 0.6); table_lamp(-0.05, -0.18, 0.6, 2300, 22, "#8a6a4a", "#e8b878", 0.9); scan("alarm_clock_01", 0.14, -0.2, 0.6)
    with against("back", 1.25): wardrobe(0, 0.95, 1.95, wood("oak", 1)); 
    with against("left", 1.3): door(0, wood("oak", 1))
    with against("right", 1.8): cabinet(0, 0.95, 0.8, 0.42, wood("oak"), 0, 2, rows=3, drawer_h=0.22); b = Bits(); radio(b, -0.1, -0.2, 0.8, 0.46, 0.22, 0.32, random.Random(4)); b.done(); picture(-0.25, 1.35, 0.3, 0.4, 11); picture(0.2, 1.4, 0.35, 0.28, 17); clock(0.0, 1.95, 0.13)
    with against("left", 2.4): scan("vintage_telephone_wall_clock", 0, 0, 1.4); scan("painted_wooden_chair_01", 0, -0.35)
    rug(0.6, 1.8, 0.7, 1.3, 6); drapes(cloth("#6a5a3a"), 0.55)


@room("records all along the wall, a red-shaded lamp, a gramophone", 0.12)
def r27():
    shell(plaster("#6a4a42"), boards_dark(), surf("ceiling red", "#a08a78", 0.85))
    with against("back", 0): shelves(-0.6, 2.2, 1.15, 0.36, wood("walnut", 1), 3, fill=["books", "books", "sleeves"], seed=131, cols=TINS + BOOKS, gaps=0.02); b = Bits(); b.box(-1.1, -0.2, 1.17, 0.45, 0.34, 0.14, "#3a2416"); b.turn(-1.1, -0.2, 1.31, [(0, 0), (0.15, 0), (0.15, 0.01), (0.05, 0.012), (0.05, 0.013), (0, 0.013)], "#0e0d0c", 1, 28); b.box(-0.93, -0.2, 1.33, 0.012, 0.2, 0.012, "#b9b6ab"); b.done("gloss"); table_lamp(-0.2, -0.2, 1.17, 2200, 20, "#2a2422", "#e8603a", 1.1); poster(-0.65, 1.8, 0.8, 0.5, 43); poster(0.3, 1.55, 0.55, 0.75, 46); cabinet(1.15, 1.0, 0.9, 0.42, wood("walnut"), 2, 0); b = Bits(); [radio(b, 0.9 + i * 0.48, -0.2, 0.9, 0.42, 0.22, 0.34, random.Random(i + 7)) for i in range(2)]; b.done()
    with against("left", 1.9): scan("Sofa_01", 0, -0.42, 0, 0, 1.1); poster(-0.4, 1.25, 0.6, 0.8, 48); poster(0.4, 1.3, 0.6, 0.75, 45)
    with against("right", 1.9): shelves(0, 1.4, 1.9, 0.34, wood("walnut", 1), 5, fill=["books", "sleeves", "books", "sleeves", "books"], seed=133, cols=TINS + BOOKS)
    with against("right", 1.0): floor_lamp(0, -0.3, 2200, 16, 1.55, "#d87a3a")
    rug(0, 1.7, 1.9, 1.5, 0)


@room("the plant room: pots on every ledge, a wicker chair")
def r28():
    shell(paint("#a9b294", 0.7), tiles("#b0805a", "#6a5038", 0.9), back=metro("#c5c9b4", "#7a7c68", 0.7))
    def pot(x, y, z, s, k): scan("potted_plant_01", x, y, z, k * 1.3, s)
    with against("back", 0): night_window(0, 0.95, 1.7, 1.35, bars=(3, 2)); cabinet(0, 2.6, 0.8, 0.4, paint("#5f7a62", 0.4), 5, 0); [pot(-1.1 + i * 0.44, -0.2, 0.8, 0.42 + 0.12 * (i % 3), i) for i in range(6)]
    with against("left", 2.0): shelves(0, 1.5, 1.4, 0.32, paint("#5f7a62", 0.4), 3, fill=None, open_=True); [pot(-0.5 + (i % 3) * 0.5, -0.17, 0.02 + (i // 3) * 0.467, 0.28 + 0.05 * (i % 2), i * 2) for i in range(9)]; pot(-0.2, -0.17, 1.42, 0.55, 3)
    with against("right", 1.8): armchair(0, cloth("#a07c4a"), 0.85, pillows=[cloth("#6f8a5a")]); picture(0, 1.35, 0.6, 0.45, 2)
    with against("back", 1.5): pot(0, -0.27, 0, 1.0, 5)
    with against("right", 0.9): box(0, -0.13, 1.2, 0.9, 0.24, 0.03, paint("#5f7a62", 0.4), 0.005); [pot(-0.27 + i * 0.27, -0.13, 1.23, 0.3 + 0.05 * i, i + 4) for i in range(3)]; radiator(0, 0.8)
    for i, x in enumerate((-0.9, 0.0, 0.85)): pot(x, 2.6, 2.05, 0.3, i); tube([(x, 2.6, 2.1), (x, 2.6, 2.7)], 0.004, brass(), "Hanger", res=1)
    pendant(0, 1.6, 2800, 50, 0.4, 0.2, "#4a6a52", "enamel")


@room("a seaman's lodging: charts, a brass lamp, a lifebuoy, a tidy bunk")
def r29():
    shell(surf("tongue green", None, 0.5, img=paper_image("tongue", "#7d9088", "#3f4a46"), tile=0.7), boards("#8a6a44"), dado=(surf("tongue white", None, 0.5, img=paper_image("tongue", "#c9c4b0", "#7a7666"), tile=0.7), 1.0))
    with against("back", -0.55): daybed(0, 1.95, 0.8, wood("mahogany"), cloth("#2f4458"), seed=15); poster(-0.1, 1.15, 1.2, 0.85, 4); 
    with against("back", 1.15): desk(0, 1.0, 0.55, wood("mahogany")); lathe([(0, 0), (0.08, 0), (0.08, 0.02), (0.05, 0.05), (0.06, 0.1), (0.03, 0.13)], brass(), "Oil lamp", 20, loc=(0.25, -0.25, 0.75)); lathe([(0.035, 0), (0.055, 0.06), (0.03, 0.14), (0.025, 0.22)], shade_mat("#f6e2b0"), "Chimney", 20, loc=(0.25, -0.25, 0.88)); point(0.25, -0.25, 0.96, 2200, 20, 0.02); papers(-0.15, -0.3, 0.76, 4, 0.12, 8); shelves(0, 1.0, 0.36, 0.2, wood("mahogany"), 1, z=1.35, fill="books", seed=16, open_=True); ship(0, -0.12, 1.8, 0.9); box(0, -0.12, 1.77, 0.8, 0.2, 0.025, wood("mahogany"), 0.004)
    with against("left", 1.7): scan("lifebuoy", 0, -0.09, 1.65, 0, 0.85); scan("wooden_crate_01", 0, -0.3, 0, 0, 1.1); 
    with against("right", 2.0): cabinet(0, 1.0, 0.9, 0.42, wood("mahogany"), 0, 2, rows=4, drawer_h=0.2, knob=brass()); mirror(0, 1.35, 0.42, 0, round_=True) ; poster(0.75, 1.3, 0.5, 0.4, 10); coats(-0.85, 1.7, 2, ("#26323c", "#c9a23c"), 0.5)
    rug(0, 1.7, 1.2, 0.8, 6); ceiling_bowl(0, 1.7, 2500, 5, 0.14); mug(0.95, 3.2, 0.76); beams(wood("mahogany"), 4)


@room("to let: pale squares where pictures hung, paint pots, a stepladder")
def r30():
    shell(printed("sprig", "#a5946c", "#8c6a48", "#7a7a50", 0.4), boards("#8a6c48"), rail=2.15)
    with against("back", 0):
        for x, z, w, h in ((-1.0, 1.25, 0.6, 0.5), (0.0, 1.35, 0.9, 0.55), (0.95, 1.2, 0.45, 0.6)): box(x, -0.002, z, w, 0.004, h, printed("sprig", "#bfae86", "#a5694c", "#7d8456", 0.4), 0, "Pale square"); 
        scan("wooden_ladder", -0.75, -0.45, 0, 0.35, 1.15); radiator(0.7, 1.0)
    with against("back", 0.0): b = Bits(); [b.turn(-0.1 + i * 0.22, -0.3 - 0.1 * (i % 2), 0, [(0, 0), (0.09, 0), (0.09, 0.2), (0.085, 0.2), (0, 0.19)], c, 1, 18) for i, c in enumerate(("#b9b6ab", "#8f8d84", "#a7a49a"))]; b.done("gloss")
    with against("left", 1.9): door(0.2); scan("cardboard_box_01", -0.9, -0.3, 0, 0.3, 1.2)
    with against("right", 1.9): box(0, -0.35, 0, 1.6, 0.7, 0.02, cloth("#c9c0a4"), 0.004); scan("wooden_broom", 0.6, -0.12, 0.13, 0.05); box(-0.1, -0.003, 1.3, 0.8, 0.005, 0.6, printed("sprig", "#bfae86", "#a5694c", "#7d8456", 0.4), 0)
    bulb(0, 1.8, 2.1, 2800, 60, flex=True)


@room("velvet curtains nearly closed, a parlour in lamplight", 0.13)
def r31():
    shell(printed("damask", "#5f6a52", "#4f5a44", tile=0.55), boards_dark(), rail=2.1)
    with against("back", 0): scan("Sofa_01", 0, -0.42, 0, 0, 1.2); scan("fancy_picture_frame_01", 0, 0, 1.55, 0, 1.8); [picture(s * 1.05, 1.35, 0.4, 0.5, 5 if s > 0 else 2, brass()) for s in (-1, 1)]; [(table(s * 1.4, 0.42, 0.42, 0.62, wood("mahogany")), table_lamp(s * 1.4, -0.24, 0.62, 2300, 18, "#6a2f2a", "#e8b070", 1.05)) for s in (-1, 1)]
    with against("left", 2.2): cabinet(0, 1.2, 0.9, 0.42, wood("mahogany"), 2, 2); scan("mantel_clock_01", 0, -0.2, 0.9, 0, 1.2); mirror(0, 1.25, 0.8, 0.8, brass())
    with against("right", 2.2): scan("ArmChair_01", 0, -0.45); picture(0, 1.4, 0.7, 0.5, 6, brass())
    rug(0, 1.8, 2.2, 1.6, 0); v = surf("velvet red", "#5e1c1a", 0.8, scan="velour_velvet", tile=0.6, sheen=0.6); drapes(v, 1.25, seed=21); [soft(s * 1.62, 1.2, 0.9, 0.2, 0.09, 0.08, brass(), 0.6, name="Tie") for s in (-1, 1)]


# ================================================================ offices
@room("typing office: desks, covered machines, green cabinets, tubes", 0.27)
def r32():
    shell(paint("#b3b59c", 0.7), lino("#6a6a58"), dado=(paint("#7a8470", 0.4), 1.2), cornice=0.0)
    with against("back", 0): desk(-0.75, 1.3, 0.65, wood("oak")); typewriter(-0.75, -0.36, 0.75); papers(-0.25, -0.35, 0.75, 4, 0.08); desk(0.8, 1.3, 0.65, wood("oak")); typewriter(0.8, -0.36, 0.75, "#6a6a5a"); phone(1.28, -0.3, 0.75); clock(0, 2.0, 0.17); pinboard(-0.85, 1.25, 1.1, 0.6, 2); pic(0.85, -0.01, 1.25, 1.0, 0.7, P._art.setdefault(4, image("art 4", art_image(4))))
    with against("left", 2.2): [ (lambda i: (cabinet_steel_at(-0.7 + i * 0.48, 4)))(i) for i in range(4)]
    with against("right", 1.8): shelves(0, 1.8, 2.0, 0.32, paint("#8a8f7c", 0.4), 6, fill=["boxes", "books", "books", "boxes", "books", "boxes"], seed=201, cols=["#4a4a42", "#6a2f28", "#2f4458", "#8a7a5a"])
    for x in (-0.75, 0.8):
        with against("free", (x, 2.35)): swivel(0, 0, "#4a5a3a", pi + 0.3 * x)
    tube_light(-0.0, 1.0, 1.5, 4200, 50); tube_light(0, 2.4, 1.5, 4200, 50)


def cabinet_steel_at(x, n=4, **kw):
    h = cabinet_steel(x, n, **kw)
    b = Bits(); b.box(x + R.uniform(-0.05, 0.05), -0.3, h, 0.3, 0.35, R.uniform(0.05, 0.22), R.choice(["#8a7a5a", "#a08a60", "#5a5a50"]), R.uniform(-0.15, 0.15)); b.done("matt")


@room("the file room: cabinets on three sides, one drawer left out", 0.2)
def r33():
    shell(paint("#a8a48c", 0.7), lino("#5a5a4c"), cornice=0.0)
    with against("back", 0): [cabinet_steel_at(-1.45 + i * 0.485, 5 if i != 3 else 4, c=("#6d7466", "#5c665e", "#7a765f")[i % 3], open_=2 if i == 4 else None) for i in range(7)]
    with against("left", 1.9): [cabinet_steel_at(-0.95 + i * 0.48, 5 if i % 2 else 4, c="#5c665e") for i in range(5)]
    with against("right", 1.9): shelves(0, 2.4, 2.25, 0.4, paint("#7a7a68", 0.4), 6, fill=["boxes", "boxes", "books", "boxes", "books", "boxes"], seed=211, cols=["#8a7a5a", "#a08a60", "#6a5a42", "#4a4a42"])
    with against("back", 0.4): scan("wooden_ladder", 0.0, -0.95, 0, 0.2)
    tube_light(0, 1.8, 1.5, 4300, 60, "y")


@room("drawing office: tilted boards, a plan chest, arm lamps", 0.24)
def r34():
    shell(paint("#c2bca4", 0.7), boards("#8a6c48"), cornice=0.05)
    def board(x, c=0):
        for s in (-1, 1): box(x + s * 0.5, -0.4, 0, 0.05, 0.5, 0.8, wood("oak", 1), 0.006, "Trestle")
        box(x, -0.42, 0.98, 1.25, 0.85, 0.03, wood("pine"), 0.005, "Board", rot=(0.62, 0, 0)); q = pic(x, -0.43, 1.0, 1.05, 0.72, P._art.setdefault(f"plan{c}", image(f"plan{c}", plan_image(c))), up=True); q.rotation_euler = (0.62, 0, 0); q.location = (x, -0.43, 1.02); box(x, -0.74, 0.77, 1.2, 0.05, 0.03, wood("oak"), 0.004, "Ledge"); o = scan("desk_lamp_arm_01", x + 0.5, -0.2, 1.25, 0.5, 0.8); point(x + 0.35, -0.4, 1.65, 3000, 9)
    with against("back", 0): board(-0.9, 0); board(0.75, 1); [poster_plan(-0.9 + i * 0.95, 1.75, 0.8, 0.55, i + 2) for i in range(3)]
    with against("left", 1.7): cabinet(0, 1.3, 0.95, 0.75, wood("oak"), 0, 1, rows=7, drawer_h=0.11); papers(0, -0.38, 0.95, 8, 0.4, 5); poster_plan(0, 1.35, 1.2, 0.8, 5); b = Bits(); [b.turn(-0.5 + i * 0.07, -0.15, 0.95 , [(0, 0), (0.03, 0), (0.03, 0.55), (0, 0.55)], c, 1, 12) for i, c in enumerate(("#d9d2ba", "#c9c0a2", "#9fb0b5", "#d9d2ba"))]; b.done("matt")
    with against("right", 1.9): shelves(0, 1.6, 1.9, 0.35, wood("oak", 1), 5, fill=["boxes", "books", "books", "boxes", "books"], seed=221); 
    for x in (-0.9, 0.75):
        with against("free", (x, 2.35)): scan("metal_stool_01", 0, 0, 0, x)
    tube_light(0, 1.6, 1.5, 4000, 55, drop=0.25)


def plan_image(seed):
    r = np.random.default_rng(seed + 40); a = np.zeros((200, 290, 3), np.float32) + (_hx("#3a5f8a") if seed % 3 == 2 else _hx("#ded8c4")); ink = _hx("#dfe6ea") if seed % 3 == 2 else _hx("#4a4a48")
    for _ in range(16):
        x0, y0, w, h = r.integers(20, 200), r.integers(20, 130), r.integers(15, 80), r.integers(10, 60)
        for ys, xs in ((slice(y0, y0 + 1), slice(x0, x0 + w)), (slice(y0 + h, y0 + h + 1), slice(x0, x0 + w)), (slice(y0, y0 + h), slice(x0, x0 + 1)), (slice(y0, y0 + h), slice(x0 + w, x0 + w + 1))): a[ys, xs] = ink
    a[8:9, 8:-8] = a[-9:-8, 8:-8] = ink; a[8:-8, 8:9] = a[8:-8, -9:-8] = ink; a[165:190, 215:280] = a[165:190, 215:280] * 0.6 + ink * 0.4
    return a


def _hx(c): return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
def poster_plan(x, z, w, h, seed): pic(x, -0.005, z, w, h, P._art.setdefault(f"plan{seed}", image(f"plan{seed}", plan_image(seed))))


@room("newsroom: long desk of typewriters, four clocks, pinned pages", 0.26)
def r35():
    shell(paint("#a89f84", 0.7), lino("#5a4a3a"), dado=(paint("#5a4634", 0.4), 1.1), cornice=0.0)
    with against("back", 0): table(0, 3.3, 0.7, 0.76, wood("oak")); [(typewriter(-1.2 + i * 0.8, -0.36, 0.76, ("#2f3a38", "#5a5a4a", "#3a2a24", "#4a5a62")[i]), papers(-0.85 + i * 0.8, -0.35, 0.76, 5, 0.07, i)) for i in range(4)]; [clock(-1.05 + i * 0.7, 2.15, 0.15) for i in range(4)]; pinboard(-0.8, 1.2, 1.6, 0.72, 5, n=30); pinboard(0.95, 1.2, 1.4, 0.72, 6, n=24)
    with against("left", 1.9): desk(0, 1.4, 0.7, wood("oak")); phone(0.4, -0.3, 0.75); phone(0.1, -0.3, 0.75); papers(-0.35, -0.35, 0.75, 14, 0.2, 9); scan("desk_lamp_arm_01", 0.6, -0.2, 0.84, 0.3, 0.75); point(0.5, -0.4, 1.2, 2800, 14); pinboard(0, 1.25, 1.5, 0.85, 8, n=26)
    with against("right", 2.3): shelves(0, 1.5, 2.1, 0.34, wood("oak", 1), 6, fill=["boxes", "folds", "folds", "books", "folds", "boxes"], seed=231, cols=["#d2c9ae", "#c4b998", "#b0a688", "#8a8470"])
    with against("right", 1.0): cabinet_steel_at(-0.25); cabinet_steel_at(0.24)
    for x in (-1.1, 0.3, 1.1):
        with against("free", (x, 2.5)): swivel(0, 0, "#5a3a2a", pi + x * 0.4)
    tube_light(-0.0, 1.0, 1.5, 3900, 45, drop=0.2); tube_light(0, 2.3, 1.5, 3900, 45, drop=0.2)


@room("the manager has gone home: panelled room, one desk lamp left on", 0.1)
def r36():
    shell(panelled(), carpet("#3f4a38"), surf("ceiling b", "#a89c80", 0.85), trim=wood("walnut"), cornice=0.12); raised(wood("walnut", 1), 2.25)
    with against("back", 0): desk(0, 1.7, 0.75, wood("walnut"), top=surf("leather green", "#2f4a34", 0.45)); lathe([(0, 0), (0.09, 0), (0.08, 0.02), (0.012, 0.035), (0.012, 0.34)], brass(), "Lamp", 24, loc=(-0.45, -0.25, 0.75)); box(-0.45, -0.27, 1.07, 0.3, 0.15, 0.085, shade_mat("#7fa88a"), 0.035, "Green shade", 5); point(-0.45, -0.28, 1.05, 2600, 30); papers(0.1, -0.4, 0.755, 5, 0.2, 3); phone(0.55, -0.3, 0.75); scan("fancy_picture_frame_01", 0, -0.035, 1.55, 0, 1.7); shelves(1.4, 0.7, 2.0, 0.3, wood("walnut", 1), 5, seed=241); shelves(-1.4, 0.7, 2.0, 0.3, wood("walnut", 1), 5, seed=242)
    with against("left", 1.8, gap=0.03): scan("ArmChair_01", -0.5, -0.45); cabinet(0.45, 0.9, 0.85, 0.4, wood("walnut"), 2, 1); scan("wine_bottles_01", 0.2, -0.2, 0.85, 0, 0.8); picture(0, 1.35, 0.9, 0.6, 0)
    with against("right", 1.8, gap=0.03): door(0.6, wood("walnut", 1)); coats(-0.45, 1.7, 3, ("#2f2f33", None, "#5a4a34"), 0.6)
    rug(0, 1.7, 1.9, 1.3, 1); basket(1.15, 3.1)


@room("open plan, 1986: grey desks, screens, one tube still lit", 0.19)
def r37():
    shell(paint("#aeb2ac", 0.7), plain("#5a646a"), printed("tile", "#cfcfc6", "#a5a59c", tile=2.4, rough=0.9), cornice=0.0, skirt=0.08)
    def screen(x, y, z, on=False):
        box(x, y, z + 0.04, 0.38, 0.36, 0.32, paint("#c2bba4", 0.4), 0.03, "Monitor", 3); v, f = blob_mesh(0.3, 0.03, 0.23, 0.25, 28, 14); mesh(v, f, glow((0.1, 0.6, 0.25), 0.9) if on else surf("dead screen", (0.01, 0.013, 0.012), 0.05, dirt=0), "Screen", smooth=180, loc=(x, y - 0.18, z + 0.2)); box(x, y - 0.3, z, 0.42, 0.15, 0.025, paint("#b5ae98", 0.5), 0.006, "Keyboard")
    with against("back", 0): scan("metal_office_desk", -0.75, -0.5, 0, 0, 0.8); screen(-0.75, -0.42, 0.635); papers(-0.25, -0.4, 0.635, 4, 0.1, 1); scan("metal_office_desk", 0.95, -0.5, 0, 0, 0.8); screen(0.95, -0.42, 0.635, True); phone(1.45, -0.35, 0.635, "#c2bba4"); blind(0, 1.2, 2.35, 3.2)
    with against("left", 1.8): box(0, -0.03, 0, 2.4, 0.05, 1.5, cloth("#6a7f8a"), 0.008, "Screen"); desk(0, 1.5, 0.7, paint("#c2bba4", 0.4), 0.72); screen(0.2, -0.4, 0.72); papers(-0.35, -0.4, 0.72, 8, 0.15, 6); b = Bits(); [b.box(-0.9 + i * 0.35, -0.062, 1.0 + 0.06 * (i % 3), 0.21, 0.003, 0.29, c, lean=0.03 * (i % 3 - 1)) for i, c in enumerate(("#e2dbc6", "#d9c06a", "#e2dbc6", "#b0c4c8", "#e2dbc6"))]; b.done("matt")
    with against("right", 1.9): [cabinet_steel_at(-0.75 + i * 0.48, 3, c="#a5a290") for i in range(4)]; pinboard(0, 1.4, 1.5, 0.75, 12, n=18, m=cloth("#7a8a90"))
    for x in (-0.75, 0.9):
        with against("free", (x, 2.3)): swivel(0, 0, "#3f5a6a", pi + 0.5 * x)
    with against("right", 1.9): scan("potted_plant_01", -0.6, -0.3, 1.0, 1, 0.45)
    with against("right", 0.75): coats(0, 1.6, 3, ("#3a4048", None, "#6a5a48"), 0.6)
    tube_light(0.6, 2.3, 1.2, 4600, 60); tube_light(-0.6, 1.1, 1.2, on=False)


@room("the cleaner is in: trolley, mop, chairs up on the desks", 0.17)
def r38():
    shell(paint("#b5ad92", 0.7), lino("#7a7460"), dado=(paint("#6a7a78", 0.4), 1.15), cornice=0.0)
    with against("back", 0): desk(-0.7, 1.4, 0.7, wood("oak")); desk(0.95, 1.3, 0.7, wood("oak")); [K.place("painted_wooden_chair_01", (x, -0.35, 1.7), a, 0.95, wet=0).rotation_euler.__setitem__(0, pi) for x, a in ((-0.9, 0.2), (0.8, 2.9))]; clock(0.1, 2.05, 0.16); pinboard(-0.0, 1.2, 0.5, 0.7, 4, n=8)
    with against("left", 1.8):      # the trolley
        for z in (0.2, 0.62): box(0, -0.35, z, 0.95, 0.48, 0.03, paint("#5f7f86", 0.35), 0.008, "Tray"); 
        for sx in (-1, 1):
            for sy in (-1, 1): tube([(sx * 0.46, -0.35 + sy * 0.22, 0.08), (sx * 0.46, -0.35 + sy * 0.22, 1.0)], 0.012, steel(), "Post", res=2); lathe([(0, -0.02), (0.05, -0.02), (0.05, 0.02), (0, 0.02)], iron(), "Wheel", 16, loc=(sx * 0.46, -0.35 + sy * 0.22, 0.05), rot=(pi / 2, 0, 0))
        soft(0.68, -0.35, 0.25, 0.42, 0.42, 0.75, surf("sack", "#8a3a2c", 0.6), 0.4, name="Sack"); b = Bits(); b.turn(-0.25, -0.35, 0.23, [(0, 0), (0.13, 0), (0.16, 0.3), (0.15, 0.3), (0, 0.25)], "#c9a23c", 1, 20); row(b, "bottles", -0.4, 0.4, -0.35, 0.65, 0.26, ["#3f7a8a", "#c9c2a0", "#c4532d", "#5f8a4a"]); b.done("gloss"); tube([(-0.6, -0.3, 0.1), (-0.72, -0.04, 1.6)], 0.013, wood("pine"), "Mop", res=2); soft(-0.6, -0.32, 0.0, 0.26, 0.2, 0.12, cloth("#c9c0a8"), 0.8)
    with against("right", 1.9): [cabinet_steel_at(-0.6 + i * 0.48, 4, c="#7a765f") for i in range(3)]; scan("wooden_broom", 1.0, -0.12, 0.13)
    b = Bits(); b.turn(0.35, 2.3, 0, [(0, 0), (0.13, 0), (0.16, 0.3), (0.15, 0.3), (0, 0.24)], "#b9b6ab", 1, 22); b.done("gloss"); tube_light(0, 2.3, 1.5, 4000, 60); tube_light(0, 1.0, 1.5, on=False)


@room("shipping office: a wall chart, pigeonholes full of papers", 0.2)
def r39():
    shell(plaster("#b3a37c"), boards(), dado=(wood("oak", 1), 1.0), rail=2.2)
    with against("back", 0): picture(-0.65, 1.15, 1.7, 1.05, 4, wood("mahogany"), False); desk(-0.65, 1.6, 0.7, wood("mahogany")); papers(-0.9, -0.4, 0.755, 7, 0.25, 4); phone(-0.05, -0.3, 0.75); pigeonholes(1.1, 1.3, 1.25, 0.95); cabinet(1.1, 1.3, 0.92, 0.42, wood("mahogany"), 2, 2)
    with against("left", 1.8): shelves(0, 1.8, 0.35, 0.22, wood("mahogany"), 1, z=1.85, fill="books", seed=251, open_=True); picture(-0.4, 1.2, 0.7, 0.5, 0); picture(0.45, 1.2, 0.7, 0.5, 6); cabinet(0, 1.6, 0.85, 0.4, wood("mahogany"), 3, 3); ship(-0.2, -0.2, 0.86, 0.95); table_lamp(0.6, -0.2, 0.85, 2600, 14, "#3a5a4a", "#cfe0b0", 0.9)
    with against("right", 1.9): door(0.5, wood("mahogany", 1), glazed=True, w=0.85); scan("lifebuoy", -0.65, -0.08, 1.6, 0, 0.8); radiator(-0.65, 0.8)
    with against("free", (-0.6, 2.35)): swivel(0, 0, "#5a2f24", 2.9)
    pendant(0, 1.7, 3000, 60, 0.45, 0.24, "#3f5a4a", "enamel")


def pigeonholes(x, z, w, h, nx=7, nz=6):
    m = wood("oak"); b = Bits(); r = random.Random(4)
    box(x, -0.13, z, w, 0.26, 0.02, m, 0.002); box(x, -0.01, z, w, 0.012, h, m, 0)
    for i in range(nx + 1): box(x - w / 2 + w * i / nx, -0.13, z, 0.014, 0.26, h, m, 0, "Upright")
    for j in range(1, nz + 1): box(x, -0.13, z + h * j / nz - 0.006, w, 0.26, 0.013, m, 0, "Floor")
    for i in range(nx):
        for j in range(nz):
            if r.random() < 0.8: t = r.uniform(0.02, h / nz * 0.7); b.box(x - w / 2 + w * (i + 0.5) / nx + r.uniform(-0.01, 0.01), -0.14 - r.uniform(0, 0.05), z + h * j / nz + 0.01, w / nx * 0.8, 0.22, t, r.choice(["#e2dbc6", "#d2c8a8", "#c9b06a", "#b8c4c0", "#c98a6a"]), r.uniform(-0.05, 0.05))
    b.done("matt")


@room("meeting room: long table, blackboard, eight chairs", 0.23)
def r40():
    shell(paint("#a8b0a0", 0.7), plain("#6a5a48"), rail=2.1)
    with against("back", 0): box(0, -0.015, 1.0, 2.2, 0.03, 1.1, surf("blackboard", "#26302b", 0.7, stain=0.5), 0.003); [box(0, -0.02, z, 2.28, 0.04, 0.05, wood("oak"), 0.006) for z in (0.96, 2.09)]; b = Bits(); r = random.Random(8); [b.box(-0.9 + i * 0.12, -0.0315, 1.15 + 0.08 * i + r.uniform(-0.05, 0.05), 0.09, 0.001, 0.012, "#c9cdc4", lean=-0.5) for i in range(9)]; [b.box(0.5, -0.0315, 1.85 - i * 0.09, r.uniform(0.3, 0.8), 0.001, 0.012, "#b5bab0") for i in range(7)]; b.done("matt"); [scan("dining_chair_02", x, -0.35) for x in (-1.4, 1.4)]
    with against("left", 1.8): [scan("dining_chair_02", -0.95 + i * 0.62, -0.32) for i in range(4)]; picture(-0.5, 1.35, 0.8, 0.55, 9); picture(0.5, 1.35, 0.8, 0.55, 3)
    with against("right", 1.8): [scan("dining_chair_02", -0.95 + i * 0.62, -0.32) for i in range(4)]; blind(0, 1.15, 2.2, 1.9)
    with against("free", (0, 2.0)): box(0, 0, 0.7, 1.0, 1.9, 0.04, wood("walnut"), 0.01); [box(0, y, 0, 0.5, 0.06, 0.7, wood("walnut"), 0.01) for y in (-0.7, 0.7)]; papers(0, 0.2, 0.74, 5, 0.3, 2)
    tube_light(-0.5, 1.8, 1.5, 3900, 40, "y"); tube_light(0.5, 1.8, 1.5, 3900, 40, "y")


@room("counting-house: ledgers wall to wall, adding machine, green shades", 0.17)
def r41():
    shell(plaster("#a8946a"), boards_dark(), dado=(wood("mahogany", 1), 1.05))
    led = ["#5a2320", "#26384a", "#3b4a31", "#7a5b33", "#8c3b2a"]
    with against("back", 0): shelves(0, 3.3, 1.2, 0.32, wood("mahogany", 1), 3, z=1.25, fill="books", seed=261, cols=led, gaps=0.03); table(0, 3.2, 0.62, 0.8, wood("mahogany")); [papers(x, -0.34, 0.8, 6, 0.18, int(x * 9)) for x in (-1.1, 0.2, 1.2)]; b = Bits(); b.box(-0.45, -0.34, 0.8, 0.26, 0.32, 0.14, "#2f3a38"); b.box(-0.45, -0.2, 0.94, 0.22, 0.1, 0.08, "#2f3a38"); [b.box(-0.53 + (i % 5) * 0.04, -0.44 + (i // 5) * 0.04, 0.94, 0.025, 0.025, 0.01, "#ddd3b8") for i in range(20)]; b.done()
    for x in (-0.9, 0.7):
        with against("back", x): lathe([(0, 0), (0.08, 0), (0.07, 0.02), (0.012, 0.03), (0.012, 0.32)], brass(), "Lamp", 20, loc=(0, -0.2, 0.8)); box(0, -0.22, 1.1, 0.28, 0.14, 0.075, shade_mat("#7fa88a"), 0.03, "Green shade", 4); point(0, -0.23, 1.08, 2600, 18)
    with against("left", 1.9): shelves(0, 2.0, 2.35, 0.32, wood("mahogany", 1), 6, seed=262, cols=led, gaps=0.04)
    with against("right", 2.2): b = Bits(); b.box(0, -0.35, 0, 0.8, 0.65, 1.15, "#26302b"); b.box(0, -0.68, 0.1, 0.66, 0.03, 0.95, "#2f3b34"); b.turn(0.12, -0.7, 0.62, [(0.06, 0), (0.05, 0.03), (0, 0.03)], "#c9b06a", 1, 18, "-y"); b.box(-0.15, -0.71, 0.58, 0.03, 0.04, 0.14, "#c9b06a"); b.done("satin"); picture(0, 1.4, 0.6, 0.45, 5); scan("binder_notebook", 0, -0.35, 1.15)
    with against("right", 1.1): cabinet_steel_at(0, 4, c="#5c5040")
    ceiling_bowl(0, 1.7, 2700, 22)


@room("radio room: racks with small lamps, a chart, headphones on a hook", 0.13)
def r42():
    shell(paint("#7d8a86", 0.7), lino("#4a4a44"), printed("tile", "#b5b5a8", "#8f8f84", tile=1.6, rough=0.9), cornice=0.0)
    with against("back", 0):
        b, g = Bits(), Bits(); r = random.Random(5)
        for k in range(4):
            x = -1.32 + k * 0.72; b.box(x, -0.25, 0, 0.68, 0.5, 2.1, "#4a534f")
            for j in range(7):
                z = 0.1 + j * 0.28; b.box(x, -0.51, z, 0.62, 0.02, 0.26, r.choice(["#5f6a64", "#3a403d", "#77796c", "#5f6a64"]))
                for i in range(r.randint(2, 4)): b.turn(x - 0.22 + i * 0.13, -0.52, z + 0.09, [(0.03, 0), (0.026, 0.025), (0, 0.025)], "#191a19", 1, 14, "-y")
                if r.random() < 0.6: g.box(x + 0.2, -0.523, z + 0.14, 0.13, 0.006, 0.07, "#f0c060")
                for i in range(3): g.blob(x - 0.2 + i * 0.05, -0.525, z + 0.21, 0.016, 0.012, 0.016, "#ff5030" if r.random() < 0.5 else "#60ff90")
        b.done("satin"); m = bpy.data.materials.get("dials")
        if m is None: q = Graph("dials"); a = q.node("Attribute"); a.attribute_name = "Col"; m = q.finish(q.node("Emission", {0: a.outputs["Color"], 1: 2.5}).outputs[0])
        g.done(m)
    with against("back", 1.35): cabinet_steel_at(0.12, 3, c="#4a534f"); 
    with against("left", 1.7): desk(0, 1.5, 0.7, paint("#6a7068", 0.4)); typewriter(-0.2, -0.38, 0.75); b = Bits(); radio(b, 0.45, -0.25, 0.75, 0.4, 0.25, 0.3, random.Random(9)); b.done(); scan("desk_lamp_arm_01", -0.6, -0.2, 0.84, -0.2, 0.75); point(-0.5, -0.4, 1.2, 2800, 22); poster(0, 1.3, 1.3, 0.85, 4)
    with against("right", 1.8): shelves(0, 1.4, 2.0, 0.35, paint("#6a7068", 0.4), 5, fill=["boxes", "radios", "books", "radios", "boxes"], seed=271)
    with against("free", (-0.75, 1.75)): swivel(0, 0, "#3a3a34", -1.4)
    tube_light(0.4, 1.6, 1.2, 4400, 14)


@room("a dentist's waiting room: chairs in a row, magazines, a plant", 0.24)
def r43():
    shell(paint("#b9b490", 0.7), lino("#8a7a5a"), dado=(paint("#8a9a88", 0.4), 0.95), cornice=0.06)
    with against("back", 0): door(0.95, paint("#c9c2a8"), glazed=True); [scan("GreenChair_01", -1.25 + i * 0.75, -0.4, 0, 0, 0.92) for i in range(2)]; picture(-0.9, 1.35, 0.8, 0.55, 0); clock(0.0, 1.85, 0.15)
    with against("left", 1.7): [scan("dining_chair_02", -0.75 + i * 0.52, -0.32) for i in range(4)]; picture(-0.4, 1.35, 0.55, 0.42, 1); picture(0.4, 1.35, 0.55, 0.42, 7)
    with against("right", 2.1): cabinet(0, 1.3, 1.05, 0.5, wood("oak"), 3, 0); phone(0.4, -0.25, 1.05, "#c9c0a4"); papers(-0.2, -0.25, 1.05, 5, 0.2, 7); pinboard(0, 1.4, 0.8, 0.55, 9, n=9)
    with against("back", 0.16): scan("potted_plant_01", 0, -0.27, 0, 0, 0.8)
    with against("right", 0.85): radiator(0, 0.9); picture(0, 1.35, 0.5, 0.65, 11)
    with against("free", (-0.1, 1.9)): box(0, 0, 0.38, 1.0, 0.5, 0.03, wood("teak"), 0.008); [box(a * 0.42, c * 0.18, 0, 0.04, 0.04, 0.38, wood("teak"), 0.005) for a in (-1, 1) for c in (-1, 1)]; papers(0, 0, 0.41, 7, 0.3, 11)
    ceiling_bowl(0, 1.7, 3300, 70, 0.22)


# ================================================================ shops: 5.2 m wide, 3.9 high, 5.2 deep
def shop(wall, floor, **kw):
    kw.setdefault("cornice", 0.07); kw.setdefault("skirt", 0.12)
    shell(wall, floor, W=5.2, **kw)


@room("grocer: tins to the ceiling, a long counter, scales, crates of fruit", 0.27)
def r44():
    shop(paint("#b9ab82", 0.7), check("#cfc6ac", "#5a3a2c", 0.8))
    with against("back", 0): shelves(0, 4.9, 2.9, 0.35, paint("#7f8f72", 0.4), 7, fill=["boxes", "bottles", "tins", "jars", "tins", "boxes", "tins"], seed=301, gaps=0.04)
    with against("back", 0.3, gap=1.05): counter(0, 3.0, 0.6, 0.95, -0.3, paint("#7f8f72", 0.4), wood("oak")); till(-1.0, -0.3, 0.95); b = Bits(); b.box(0.4, -0.3, 0.95, 0.3, 0.3, 0.12, "#b5402c"); b.turn(0.4, -0.3, 1.07, [(0.02, 0), (0.02, 0.1), (0.17, 0.12), (0.18, 0.14), (0, 0.13)], "#c9c6ba", 1, 24); row(b, "jars", 0.8, 1.4, -0.3, 0.95, 0.25); b.done("gloss")
    with against("left", 2.6): shelves(0, 3.6, 2.6, 0.38, paint("#7f8f72", 0.4), 6, fill=["bottles", "boxes", "tins", "tins", "jars", "boxes"], seed=302, gaps=0.04)
    with against("right", 2.6):
        for i in range(4):
            box(-1.4 + i * 0.85, -0.55, 0.35 + 0.0, 0.78, 0.6, 0.18, wood("pine"), 0.006, "Crate", rot=(0.3, 0, 0)); box(-1.4 + i * 0.85, -0.4, 0, 0.7, 0.4, 0.35, wood("pine"), 0.006, "Stand"); b = Bits(); c = ("#b5302a", "#d98a2a", "#7a9a3c", "#c9a23c")[i]
            for k in range(42): b.blob(-1.4 + i * 0.85 + (k % 7 - 3) * 0.1 + R.uniform(-0.02, 0.02), -0.8 + (k // 7) * 0.095, 0.47 + (k // 7) * 0.029 + 0.06, 0.095, 0.095, 0.085, c, 1, 0, 10, 6)
            b.done("gloss")
        shelves(0, 3.6, 1.5, 0.3, paint("#7f8f72", 0.4), 3, z=1.35, fill=["loaves", "boxes", "tins"], seed=303)
    [pendant(x, 2.4, 3100, 120, 0.7, 0.28, "#d8d2c0", "enamel") for x in (-1.3, 1.3)]


@room("dress shop, closed: gowns on forms, one lamp left on", 0.16)
def r45():
    shop(printed("damask", "#b09a86", "#a08a76", tile=0.7), plain("#6a4a44"), rail=3.0)
    with against("back", 0): [dress(-1.7 + i * 0.85, -0.45, c, 1.62, sk, seed=i + 2, sleeve=i % 2 == 1) for i, (c, sk) in enumerate((("#7a2f38", 0.35), ("#2f4458", 0.12), ("#c9b48a", 0.4), ("#3f5a42", 0.18), ("#a8604a", 0.35)))]; box(0, -0.45, -0.0, 4.6, 0.95, 0.06, wood("walnut"), 0.01); mirror(-0.42, 1.95, 1.2, 0.9, brass()); [sconce(x, 2.2, 2500, 14) for x in (-1.9, 1.3)]
    with against("left", 2.7): tube([(-1.6, -0.35, 1.7), (1.6, -0.35, 1.7)], 0.016, brass(), "Rail"); [curtain_dress(-1.5 + i * 0.15, i) for i in range(20)]; shelves(0, 3.2, 0.55, 0.35, wood("walnut"), 1, z=2.1, fill="boxes", seed=311, cols=["#c9a89a", "#e0d6c0", "#8a9a9a", "#b98a7c"], open_=True)
    with against("right", 3.2): counter(0, 1.9, 0.6, 0.95, -0.5, glass_=True, fill="folds", light=2700); till(0.5, -0.5, 0.95, 0.8); mirror(0, 1.35, 0.8, 1.2, brass())
    with against("right", 1.3): dress(0, -0.5, "#d2c4a0", 1.62, 0.45, seed=9); 
    scan("Ottoman_01", 0.2, 2.4, 0, 0.2, 1.1); rug(0, 2.4, 2.4, 1.8, 3); scan("Chandelier_02", 0, 2.4, S["H"] - 0.91 * 1.2, 0, 1.2); [point(0.28 * math.cos(a), 2.4 + 0.28 * math.sin(a), S["H"] - 0.55, 2600, 7, 0.02) for a in np.linspace(0, 2 * pi, 6, endpoint=False)]


def curtain_dress(x, i, z=1.68):
    c = ("#7a2f38", "#3f5a78", "#c9a35c", "#5f7a5a", "#d8cdb0", "#8a5a7a", "#2f2b2a", "#b5643a")[i % 8]; h = R.uniform(0.9, 1.25); v = []
    for j in range(6):
        t = j / 5
        for k in range(16):
            a = 2 * pi * k / 16; v.append((x + (0.035 + 0.02 * t) * math.cos(a), -0.35 + (0.2 + 0.05 * t) * math.sin(a) * (1 + 0.1 * math.sin(3 * a + i)), z - 0.05 - h * t))
    mesh(v, [(j * 16 + k, j * 16 + (k + 1) % 16, (j + 1) * 16 + (k + 1) % 16, (j + 1) * 16 + k) for j in range(5) for k in range(16)], cloth(c), "Dress on rail", smooth=180); tube([(x, -0.17, z - 0.06), (x, -0.35, z), (x, -0.53, z - 0.06)], 0.006, wood("pine"), "Hanger", res=1)


@room("wine merchant: racks of bottles, barrels, a lamp over the counter", 0.17)
def r46():
    shop(surf("brick wine", "#8a6248", 0.85, scan="worn_brick_wall", tile=2.2), boards_dark(), cornice=0)
    wine = ["#1f2f1c", "#2a1c14", "#3a1418", "#4a4a22", "#16241c", "#6a5a2a"]
    with against("back", 0): shelves(-1.3, 2.3, 2.9, 0.4, wood("oak", 1), 7, fill="bottles", seed=321, cols=wine, gaps=0.02, kind="gloss"); shelves(1.3, 2.3, 2.9, 0.4, wood("oak", 1), 7, fill="bottles", seed=322, cols=wine, gaps=0.02, kind="gloss")
    with against("left", 2.6): shelves(0, 3.8, 2.6, 0.4, wood("oak", 1), 6, fill="bottles", seed=323, cols=wine, gaps=0.03, kind="gloss")
    with against("right", 3.3): counter(0, 2.0, 0.65, 1.0, -0.6, wood("oak")); till(0.4, -0.6, 1.0, 0.8); scan("wine_bottles_01", -0.75, -0.55, 1.0); picture(0, 1.5, 1.2, 0.85, 1); shelves(0, 1.9, 0.4, 0.25, wood("oak"), 1, z=2.55, fill="bottles", cols=wine, open_=True, seed=4)
    with against("right", 1.25): shelves(0, 1.7, 1.25, 0.28, wood("oak", 1), 3, fill="bottles", seed=324, cols=wine, gaps=0.05, kind="gloss"); poster(0, 1.6, 1.1, 0.8, 6)
    with against("back", 0, gap=0.45): barrel(-1.72, -0.34); barrel(-1.05, -0.34); [scan("wooden_crate_01", -0.2 + i * 0.95, -0.4, 0, 0.1 * i) for i in range(2)]
    pendant(1.7, 3.2, 2600, 90, 1.2, 0.26, "#3f5a4a", "enamel"); pendant(-0.8, 2.4, 2500, 60, 0.9, 0.26, "#3f5a4a", "enamel")


@room("second-hand books: shelves on every wall, tables, a green lamp", 0.17)
def r47():
    shop(plaster("#8f7a54"), boards(), cornice=0.05)
    with against("back", 0): [shelves(-1.75 + i * 1.75, 1.7, 3.0, 0.34, wood("oak", 1), 8, seed=331 + i) for i in range(3)]
    with against("left", 2.7): [shelves(-1.05 + i * 2.1, 2.05, 2.8, 0.34, wood("oak", 1), 7, seed=335 + i) for i in range(2)]
    with against("right", 3.4): [shelves(0, 2.6, 2.8, 0.34, wood("oak", 1), 7, seed=338)]
    with against("right", 1.2): desk(0, 1.3, 0.7, wood("walnut")); papers(0.1, -0.4, 0.75, 6, 0.2); lathe([(0, 0), (0.09, 0), (0.08, 0.02), (0.012, 0.035), (0.012, 0.34)], brass(), "Lamp", 24, loc=(-0.35, -0.3, 0.75)); box(-0.35, -0.32, 1.07, 0.3, 0.15, 0.085, shade_mat("#7fa88a"), 0.035, "Green shade", 5); point(-0.35, -0.33, 1.05, 2600, 30); picture(0, 1.5, 1.0, 0.7, 4)
    with against("back", 0, gap=1.0): table(-0.2, 2.2, 0.8, 0.75, wood("oak")); b = Bits(); books(b, -1.2, 0.8, -0.3, 0.76, 0.25, 0.18, random.Random(3)); books(b, -1.2, 0.8, -0.6, 0.76, 0.23, 0.18, random.Random(4)); b.done()
    with against("left", 2.6): scan("wooden_ladder", 0.2, -0.65, 0, 1.6, 1.4)
    pendant(0, 2.3, 2700, 130, 0.75, 0.3, "#e6d3a4"); rug(0, 1.9, 2.0, 1.2, 2)


@room("fishmonger: white tiles, marble slab, the day's fish on ice", 0.36)
def r48():
    shop(metro("#ced4cc", "#7f8880", 0.9), surf("wet floor", "#5f6664", 0.25, scan="concrete_floor_worn_001", tile=2.5), cornice=0, skirt=0, rail=2.5)
    m = surf("marble slab", "#c9cbc6", 0.15, scan="marble_01", tile=1.4)
    with against("back", 0, gap=0.25):
        box(0, -0.6, 0, 4.4, 0.9, 0.75, metro("#6f97a0", "#4a5a5c", 0.6), 0.01); box(0, -0.62, 0.78, 4.5, 1.1, 0.07, m, 0.01, "Slab", rot=(0.18, 0, 0)); ice, f = Bits(), Bits(); r = random.Random(2)
        for i in range(500): y = r.uniform(-1.08, -0.15); ice.blob(r.uniform(-2.15, 2.15), y, 0.85 + (y + 0.62) * 0.18, 0.07, 0.07, 0.05, "#d9e4e6", 0.7, r.random() * 3, 6, 4)
        for i in range(44):
            x, y = -2.0 + (i % 11) * 0.4 + r.uniform(-0.05, 0.05), -0.95 + (i // 11) * 0.24; z = 0.9 + (y + 0.62) * 0.18; c = ("#9aa5a8", "#7f8c92", "#c98a6a", "#6a7470")[(i // 5) % 4]; a = 0.35 + r.uniform(-0.15, 0.15); L = r.uniform(0.26, 0.38)
            f.blob(x, y, z, L, 0.09, 0.06, c, 0.9, a); f.box(x + math.cos(a) * L * 0.52, y + math.sin(a) * L * 0.52, z - 0.02, 0.05, 0.1, 0.02, c, a)
        ice.done("gloss"); f.done("gloss")
    with against("back", 0): tube([(-2.1, -0.15, 2.35), (2.1, -0.15, 2.35)], 0.014, steel(), "Hook rail"); b = Bits(); [b.blob(-1.8 + i * 0.4, -0.17, 2.1, 0.09, 0.05, 0.36, "#8a7a5a" if i % 3 else "#a58a5a", 0.9) for i in range(10)]; b.done("gloss"); clock(0, 2.9, 0.2, steel())
    with against("left", 2.4): box(0, -0.35, 0, 2.2, 0.7, 0.9, metro("#6f97a0", "#4a5a5c", 0.6), 0.01); box(0, -0.35, 0.9, 2.3, 0.75, 0.06, m, 0.01); scan("plastic_crate_01", -0.6, -0.35, 0.96, 0.1, 1.3); scan("plastic_crate_01", 0.1, -0.35, 0.96, -0.1, 1.3); b = Bits(); b.box(0.75, -0.35, 0.96, 0.3, 0.3, 0.12, "#c9c6ba"); b.turn(0.75, -0.35, 1.08, [(0.02, 0), (0.02, 0.1), (0.17, 0.12), (0.18, 0.14), (0, 0.13)], "#c9c6ba", 1, 24); b.done("gloss"); poster(0, 1.6, 1.3, 0.8, 0)
    with against("right", 2.6): basin(0.7, 0.9); coats(-0.5, 1.8, 3, ("#c9c6ba", "#d2cfc2", None), 1.0); scan("rubber_boots", -0.5, -0.3, 0, 0, 1.0); scan("plastic_crate_01", -1.4, -0.35, 0, 0, 1.6); scan("plastic_crate_01", -1.4, -0.35, 0.42, 0.1, 1.6)
    tube_light(0, 1.4, 2.2, 4400, 90, drop=0.3); [pendant(x, 4.1, 3600, 90, 0.9, 0.26, "#d9d6c8", "enamel") for x in (-1.5, 0, 1.5)]


@room("laundrette: a wall of machines, plastic chairs, cold tubes", 0.3)
def r49():
    shop(paint("#a9b9b2", 0.6), check("#c9c6b6", "#8a9a9a", 0.8), dado=(tiles("#c2d0c8", "#8a968e", 0.7), 1.5), cornice=0, skirt=0.08)
    with against("back", 0): [washer(-2.1 + i * 0.7, on=i in (2,)) for i in range(7)]; box(0, -0.3, 0.95, 5.0, 0.62, 0.05, paint("#d6a83c", 0.35), 0.01, "Shelf"); [dryer(-1.8 + i * 0.9) for i in range(5)]
    with against("left", 2.7): [washer(-1.5 + i * 0.68, c="#c2c8bf") for i in range(5)]; pinboard(0, 1.4, 1.4, 0.8, 21, n=16)
    with against("right", 2.6): box(0, -0.3, 0.42, 3.0, 0.45, 0.05, paint("#c9642a", 0.35), 0.015, "Bench"); [box(x, -0.3, 0, 0.06, 0.4, 0.42, steel(), 0.005) for x in (-1.3, 0, 1.3)]; scan("wicker_basket_01", 0.8, -0.3, 0.47, 0, 1.6); soft(0.8, -0.3, 0.55, 0.5, 0.35, 0.25, cloth("#b5a88c"), 0.7); clock(0, 2.6, 0.2); poster(-0.8, 1.3, 0.8, 0.6, 15); b = Bits(); b.box(1.6, -0.2, 0.9, 0.5, 0.35, 1.0, "#b5402c"); [b.box(1.45 + (i % 2) * 0.3, -0.385, 1.0 + (i // 2) * 0.28, 0.2, 0.01, 0.2, "#e2d8bc") for i in range(6)]; b.done("gloss")
    [tube_light(x, 2.4, 2.4, 4700, 90, "y") for x in (-1.3, 1.3)]


def dryer(x, z=1.4, w=0.82, h=0.95):
    box(x, -0.3, z, w, 0.6, h, surf("washer #cfd3cc", "#cfd3cc", 0.2, coat=0.4), 0.02, "Dryer", 3); lathe([(0.3, 0), (0.3, 0.03), (0.27, 0.045), (0.24, 0.02)], steel(), "Dryer rim", 36, loc=(x, -0.6, z + 0.42), rot=(pi / 2, 0, 0)); lathe([(0, 0.02), (0.24, 0.02)], surf("porthole", (0.012, 0.016, 0.02), 0.05, coat=1), "Dryer glass", 30, loc=(x, -0.6, z + 0.42), rot=(pi / 2, 0, 0)); box(x, -0.605, z + h - 0.13, 0.6, 0.01, 0.07, paint("#6f8f9a", 0.3), 0.002)


@room("barber: two chairs, long mirror, bottles, a striped pole inside", 0.27)
def r50():
    shop(paint("#b9b494", 0.6), check("#d2ccb8", "#28302e", 0.7), dado=(metro("#cfd4c8", "#7f8880", 0.8), 1.4), cornice=0.06)
    with against("back", 0): box(0, -0.24, 0.8, 4.2, 0.48, 0.06, surf("marble slab", "#c9cbc6", 0.15, scan="marble_01", tile=1.4), 0.01); cabinet(-1.2, 1.7, 0.8, 0.42, wood("mahogany"), 3, 3); cabinet(1.2, 1.7, 0.8, 0.42, wood("mahogany"), 3, 3); [mirror(x, 1.1, 1.7, 1.2, wood("mahogany")) for x in (-1.1, 1.1)]; b = Bits(); row(b, "bottles", -2.0, 2.0, -0.12, 0.86, 0.26, ["#5fa08a", "#c9a23c", "#8a3a2c", "#c9d2cc", "#3f6a8a"], random.Random(7), gaps=0.3); b.done("gloss"); [tube_light_wall(x, 2.45, 1.0, 3600, 45) for x in (-1.1, 1.1)]; basin(0, 0.95)
    [barber_chair(x, 3.75, yaw=0.15 * x) for x in (-1.15, 1.15)]
    with against("left", 2.2): [scan("painted_wooden_chair_01", -0.9 + i * 0.6, -0.35) for i in range(4)]; picture(-0.6, 1.6, 0.7, 0.55, 1); picture(0.4, 1.6, 0.7, 0.55, 0); coats(1.6, 1.8, 3, ("#3a3f45", None, None), 0.8)
    with against("right", 2.6): shelves(0, 1.6, 1.5, 0.25, wood("mahogany"), 4, z=1.2, fill=["bottles", "jars", "bottles", "folds"], seed=351, kind="gloss"); till(0.9, -0.3, 0.95, 0.8); counter(0.2, 2.0, 0.5, 0.95, -0.3)
    with against("right", 0.7): pole(0)
    pendant(0, 2.4, 3300, 120, 0.6, 0.26, "#f4eee0", "globe")


def pole(x, z=1.2, h=1.1):
    a = np.zeros((128, 64, 3), np.float32); y, xx = np.mgrid[0:128, 0:64]; k = ((xx / 64 + y / 32) % 1); a[:] = _hx("#ded8c8"); a[k < 0.28] = _hx("#a8281f"); a[(k > 0.5) & (k < 0.75)] = _hx("#28487a"); m = surf("barber stripes", None, 0.2, img=P._art.setdefault("stripes", image("stripes", a)), uv=True, dirt=0); o = lathe([(0.09, 0), (0.09, h)], m, "Pole", 24, loc=(x, -0.16, z)); t = o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops: v = o.data.vertices[l.vertex_index].co; t.data[l.index].uv = ((math.atan2(v.y, v.x) / 2 / pi) % 1, v.z / h)
    for q in (0, h): lathe([(0, -0.05), (0.1, -0.05), (0.11, 0), (0.1, 0.05), (0, 0.07)], brass(), "Pole cap", 24, loc=(x, -0.16, z + q))


@room("chemist: rows of small drawers, coloured carboys, white jars", 0.25)
def r51():
    shop(paint("#a9b39a", 0.6), check("#cfcab4", "#4a5a50", 0.6), rail=2.95)
    m = wood("mahogany")
    with against("back", 0):
        for i in range(12): [box(-2.2 + i * 0.4, -0.2, 0.08 + j * 0.2, 0.385, 0.42, 0.185, m, 0.008, "Drawer") for j in range(5)]
        b = Bits(); [b.turn(-2.2 + i * 0.4, -0.41, 0.17 + j * 0.2, [(0.02, 0), (0.016, 0.02), (0, 0.022)], "#d9cfb4", 1, 12, "-y") for i in range(12) for j in range(5)]; b.done("gloss"); shelves(0, 4.8, 1.75, 0.3, wood("mahogany", 1), 5, z=1.12, fill=["jars", "bottles", "jars", "bottles", "jars"], seed=361, cols=["#d9d4c4", "#6a3a1c", "#2f5a7a", "#d9d4c4", "#3f6a4a"], kind="gloss", gaps=0.04)
        b = Bits(); [b.turn(-1.8 + i * 1.2, -0.2, 2.9, [(0, 0), (0.1, 0), (0.17, 0.1), (0.18, 0.2), (0.1, 0.32), (0.04, 0.38), (0.05, 0.45), (0.03, 0.5), (0, 0.55)], c, 1, 24) for i, c in enumerate(("#b5302a", "#2f7a4a", "#c9902a", "#2f5a9a"))]; b.done("glass"); [point(-1.8 + i * 1.2, -0.08, 3.1, 3000, 6, 0.03) for i in range(4)]
    with against("back", 0.2, gap=1.1): counter(0, 3.4, 0.6, 1.0, -0.3, m, glass_=True, fill="boxes", light=3000); till(-1.2, -0.3, 1.0, 0.8); b = Bits(); b.box(0.6, -0.3, 1.0, 0.5, 0.25, 0.05, "#6b4326"); b.box(0.6, -0.3, 1.05, 0.02, 0.02, 0.35, "#c9a35c"); b.box(0.6, -0.3, 1.38, 0.42, 0.015, 0.015, "#c9a35c"); [b.turn(0.6 + s * 0.2, -0.3, 1.12, [(0, 0), (0.08, 0.02)], "#c9a35c", 1, 18) for s in (-1, 1)]; b.done("gloss")
    with against("left", 2.6): cabinet(0, 3.4, 0.9, 0.45, m, 6, 0); shelves(0, 3.4, 1.9, 0.28, wood("mahogany", 1), 5, z=0.92, fill=["bottles", "boxes", "jars", "boxes", "bottles"], seed=363, kind="gloss")
    with against("right", 2.4): scan("painted_wooden_chair_01", -0.7, -0.35); scan("painted_wooden_chair_01", 0, -0.35); picture(-0.3, 1.5, 0.9, 0.7, 2); shelves(1.5, 1.3, 2.4, 0.3, wood("mahogany", 1), 6, fill=["boxes", "bottles", "jars", "boxes"], seed=365)
    [pendant(x, 2.5, 3300, 110, 0.6, 0.24, "#f4eee0", "globe") for x in (-1.3, 1.3)]


@room("bakery before dawn: trays of loaves, cakes under glass", 0.27)
def r52():
    shop(tiles("#cdc4a8", "#8a8068", 0.9), check("#c9bfa2", "#7a4a34", 0.7), cornice=0.05, skirt=0)
    with against("back", 0): shelves(-0.9, 2.9, 2.2, 0.5, wood("pine", 1), 5, fill="loaves", seed=371, gaps=0.02); shelves(1.55, 1.7, 2.2, 0.5, wood("pine", 1), 5, fill=["loaves", "boxes", "loaves", "loaves", "loaves"], seed=372); clock(0.6, 2.7, 0.2); picture(-1.1, 2.4, 1.0, 0.7, 1)
    with against("back", 0, gap=1.2): counter(0, 4.0, 0.7, 1.05, -0.35, paint("#a8604a", 0.4), glass_=True, light=2900)
    with against("back", 0, gap=1.2):
        b = Bits(); r = random.Random(5)
        for i in range(12):
            x = -1.8 + i * 0.32; c = r.choice(["#e6d3b0", "#5a2f1c", "#c98a6a", "#e8dfc8", "#a83a3a"]); b.turn(x, -0.4, 0.69, [(0, 0), (0.12, 0), (0.12, 0.1), (0.11, 0.11), (0, 0.11)], c, 1, 20); [b.blob(x + 0.08 * math.cos(a), -0.4 + 0.08 * math.sin(a), 0.81, 0.03, 0.03, 0.03, "#a8242a") for a in np.linspace(0, 6.28, 6, endpoint=False)]
            [b.blob(x + (k % 2) * 0.13 - 0.06, -0.5 + (k // 2) * 0.12, 0.46, 0.1, 0.09, 0.06, r.choice(["#c98d45", "#9a5a22", "#e0b878"])) for k in range(4)]
        b.done("satin"); till(1.6, -0.35, 1.05, 0.8); b = Bits(); row(b, "loaves", -1.8, -0.6, -0.35, 1.05, 0.2); b.done()
    with against("left", 2.4): [baker_rack(-0.7 + i * 1.3, i) for i in range(2)]
    with against("right", 2.6): box(0, -0.35, 0.86, 2.6, 0.7, 0.05, wood("pine"), 0.008); [box(x, -0.35, 0, 0.08, 0.6, 0.86, wood("pine"), 0.006) for x in (-1.2, 0, 1.2)]; [scan("wicker_basket_01", -0.9 + i * 0.6, -0.35, 0.91, 0.1 * i, 1.35) for i in range(4)]; b = Bits(); [b.blob(-0.9 + (i % 4) * 0.6 + R.uniform(-0.1, 0.1), -0.35 + R.uniform(-0.08, 0.08), 1.05, 0.12, 0.28, 0.09, "#b5742f", 0.8, R.random()) for i in range(16)]; b.done(); picture(0, 1.6, 1.3, 0.85, 2)
    [pendant(x, 2.3, 2900, 110, 0.7, 0.27, "#e8e2d0", "enamel") for x in (-1.4, 0, 1.4)]


def baker_rack(x, seed=0):
    for s in (-1, 1): [tube([(x + s * 0.5, -0.1 - k * 0.5, 0), (x + s * 0.5, -0.1 - k * 0.5, 2.0)], 0.014, steel(), "Rack", res=2) for k in (0, 1)]
    b = Bits(); r = random.Random(seed)
    for j in range(7):
        z = 0.2 + j * 0.27; b.box(x, -0.35, z, 1.0, 0.56, 0.015, "#5a5650")
        [b.blob(x - 0.4 + (i % 6) * 0.16, -0.5 + (i // 6) * 0.17, z + 0.05, 0.14, 0.13, 0.08, r.choice(["#b5742f", "#c98d45", "#a5662a"])) for i in range(18) if r.random() < 0.93]
    b.done()


@room("ironmonger: tools on hooks, tins of paint, coils of rope", 0.22)
def r53():
    shop(plaster("#a5946c"), boards(), cornice=0)
    with against("back", 0): shelves(-1.3, 2.4, 3.0, 0.35, wood("pine", 1), 7, fill=["boxes", "tins", "tins", "jars", "boxes", "tins", "boxes"], seed=381, gaps=0.04); toolwall(1.3, 1.1, 2.3, 1.9); cabinet(1.3, 2.3, 0.95, 0.45, wood("pine"), 4, 6)
    with against("back", 0.3, gap=1.1): counter(0, 2.8, 0.6, 0.95, -0.3, wood("oak")); till(0.9, -0.3, 0.95, 0.85); scan("metal_tool_chest", -0.8, -0.3, 0.95, 0, 0.8)
    with against("left", 2.6): toolwall(0, 1.3, 3.4, 1.8, 3); [scan("metal_trash_can", -0.9 + i * 0.1, -0.4, 0, 0) for i in range(1)]; [scan("wooden_broom", 0.7 + i * 0.3, -0.15, 0.13, 0.1) for i in range(3)]; scan("wooden_ladder", 1.4, -0.45, 0, 1.3, 1.5)
    with against("right", 2.6): shelves(0, 3.4, 2.6, 0.4, wood("pine", 1), 5, fill=["tins", "tins", "boxes", "tins", "boxes"], seed=383)
    [pendant(x, 2.3, 2900, 120, 0.7, 0.28, "#3f5a4a", "enamel") for x in (-1.2, 1.2)]
    b = Bits(); [b.turn(-1.6 + i * 0.75, 2.9, 3.0 + 0.1 * (i % 2), [(0, 0), (0.12, 0), (0.15, 0.22), (0.14, 0.22), (0, 0.2)], "#a9aaa4", 1, 20) for i in range(5)]; b.done("gloss"); [tube([(-1.6 + i * 0.75, 2.9, 3.2), (-1.6 + i * 0.75, 2.9, 3.9)], 0.004, iron(), "Cord", res=1) for i in range(5)]


def toolwall(x, z, w, h, seed=1):
    box(x, -0.012, z, w, 0.024, h, surf("pegboard", "#b09a6a", 0.8), 0.003, "Pegboard"); b = Bits(); r = random.Random(seed); n, k = int(w / 0.17), int(h / 0.45)
    for j in range(k):
        t = r.randrange(5)
        for i in range(n):
            px, pz = x - w / 2 + 0.1 + i * 0.17, z + 0.06 + j * 0.45
            if i % 5 == 0: t = r.randrange(5)
            s = 0.75 + 0.05 * (i % 5)
            if t == 0: b.box(px, -0.045, pz, 0.026, 0.03, 0.3 * s, "#a5682c"); b.box(px, -0.045, pz + 0.3 * s, 0.13 * s, 0.035, 0.035, "#4a4c4c")      # hammer
            elif t == 1: b.box(px, -0.04, pz, 0.03, 0.012, 0.33 * s, "#8b8f8c"); b.box(px, -0.04, pz + 0.3 * s, 0.07, 0.014, 0.05, "#8b8f8c")          # spanner
            elif t == 2: b.box(px, -0.04, pz + 0.08, 0.09, 0.006, 0.3 * s, "#b0b2ac", lean=0.05); b.box(px, -0.045, pz, 0.1, 0.03, 0.1, "#8a3a1c")       # saw
            elif t == 3: b.turn(px, -0.04, pz + 0.18, [(0.075, -0.015), (0.085, 0), (0.075, 0.015), (0.05, 0.015), (0.05, -0.015), (0.075, -0.015)], "#b99b62", s, 18, "-y")   # rope
            else: b.box(px, -0.04, pz + 0.12, 0.012, 0.012, 0.2 * s, "#b0b2ac"); b.turn(px, -0.04, pz, [(0.0, 0), (0.017, 0), (0.017, 0.12), (0, 0.12)], ("#c4532d", "#d6a83c", "#2f5a7a")[j % 3], s, 10)   # screwdriver
    b.done("satin")


@room("radio and television repairs: sets in rows, three of them on", 0.15)
def r54():
    shop(printed("atom", "#a5a08a", "#7a5a3a", "#5a7a7a", 1.0), lino("#5a5a50"), cornice=0.04)
    with against("back", 0): shelves(-0.0, 4.8, 1.5, 0.45, wood("teak"), 3, z=1.35, fill=["radios", "radios", "radios"], seed=391, gaps=0.02); [cabinet(-1.8 + i * 1.2, 1.15, 0.5, 0.5, wood("teak"), 2, 0) for i in range(4)]; [television(-1.8 + i * 1.2, -0.26, 0.5, w=0.85, watts=22, on=i != 1, m=wood(("teak", "walnut", "oak", "black")[i])) for i in range(4)]
    with against("left", 2.6): shelves(0, 3.4, 2.5, 0.45, wood("teak", 1), 5, fill=["radios", "radios", "boxes", "radios", "boxes"], seed=392)
    with against("right", 2.8): table(0, 2.4, 0.75, 0.9, wood("oak")); [television(-0.6, -0.3, 0.9, w=0.55, on=False)]; b = Bits(); radio(b, 0.2, -0.3, 0.9, 0.4, 0.2, 0.28, random.Random(2)); row(b, "boxes", 0.5, 1.1, -0.25, 0.9, 0.2); b.done(); scan("desk_lamp_arm_01", 0.95, -0.3, 1.0, 0.3, 0.9); point(0.8, -0.5, 1.45, 2700, 34); toolwall(0, 1.55, 2.2, 1.0, 6)
    pendant(0.6, 2.4, 2700, 14, 0.8, 0.26, "#8a3a2c", "enamel", shadow=False)


@room("shoe shop: boxes to the ceiling, shoes on glass, fitting stools", 0.25)
def r55():
    shop(paint("#c0ab8c", 0.7), carpet("#6a3a30"), rail=3.0)
    cols = ["#d6cbb0", "#c9bda0", "#a8604a", "#6a7a78", "#d9d2c0"]
    with against("back", 0): shelves(0, 4.9, 2.9, 0.4, wood("walnut", 1), 5, fill="shoebox", seed=401, cols=cols, gaps=0.05)
    with against("left", 2.7): shelves(0, 3.4, 1.3, 0.35, wood("walnut"), 4, z=1.1, fill=None); shoes(0, 1.1, 3.3, 4); cabinet(0, 3.4, 0.95, 0.4, wood("walnut"), 5, 0); mirror(0, 2.55, 2.0, 0.5, wood("walnut"))
    with against("right", 2.7): shelves(0, 3.6, 2.8, 0.38, wood("walnut", 1), 5, fill="shoebox", seed=403, cols=cols, gaps=0.05)
    with against("back", 0, gap=0.9): [scan("GreenChair_01", x, -0.45, 0, 0, 1.0) for x in (-1.0, -0.2)]; counter(1.3, 1.5, 0.55, 0.95, -0.4, wood("walnut")); till(1.6, -0.4, 0.95, 0.8)
    scan("Ottoman_01", -0.6, 2.6, 0, 0.2, 0.8); rug(-0.2, 2.2, 2.4, 1.6, 1); [pendant(x, 2.4, 2900, 120, 0.6, 0.27, "#f0e6d0", "drum") for x in (-1.2, 1.2)]


def shoes(x, z, w, n):
    b = Bits(); r = random.Random(3)
    for j in range(n):
        for i in range(int(w / 0.26)):
            px, pz, c = x - w / 2 + 0.15 + i * 0.26, z + 0.01 + j * 0.32 * 1.0, r.choice(["#1a1614", "#5a2f1c", "#8a5a34", "#7a1f1c", "#c9b48a", "#26323c"])
            for s in (-1, 1): b.blob(px + s * 0.045, -0.2, pz + 0.035, 0.075, 0.24, 0.07, c, 0.8); b.blob(px + s * 0.045, -0.12, pz + 0.06, 0.07, 0.1, 0.1, c, 0.7); b.box(px + s * 0.045, -0.1, pz - 0.006, 0.06, 0.07, 0.03, "#15110f")
    b.done("gloss")


@room("florist: buckets of flowers up the steps, ferns, a zinc table", 0.24)
def r56():
    shop(plaster("#a9b08c"), tiles("#a89a80", "#5f5848", 0.9), dado=(surf("tongue green b", None, 0.5, img=paper_image("tongue", "#6f8a6c", "#3a4a3a"), tile=0.7), 1.3))
    cols = ["#c8433a", "#e3b04b", "#e9d9c8", "#c46a8a", "#8a5aa0", "#e07a3a", "#efe9da"]
    b, g = Bits(), Bits()
    with against("back", 0):
        for j in range(3): box(0, -0.25 - j * 0.42, 0, 4.4, 0.42, 1.05 - j * 0.35, wood("pine"), 0.006, "Step"); [bucket_flowers(b, g, -1.95 + i * 0.43, -0.25 - j * 0.42, 1.05 - j * 0.35, cols, random.Random(i + 11 * j)) for i in range(10)]
        b.done(); g.done(); shelves(0, 4.2, 1.0, 0.28, wood("pine"), 2, z=2.0, fill="vases", seed=411, cols=["#7a9a8a", "#c9c2a8", "#a8603a", "#3f5a6a"], kind="gloss", open_=True)
    b, g = Bits(), Bits()
    with against("left", 2.3): box(0, -0.3, 0.0, 2.8, 0.55, 0.45, wood("pine"), 0.006); [bucket_flowers(b, g, -1.15 + i * 0.46, -0.3, 0.45, cols, random.Random(i + 40), 1.1) for i in range(6)]; b.done(); g.done(); [scan("potted_plant_01", -1.0 + i * 1.0, -0.2, 1.65, i, 0.5) for i in range(3)]; box(0, -0.18, 1.6, 2.8, 0.32, 0.04, wood("pine"), 0.005)
    with against("right", 2.8): counter(0, 2.4, 0.65, 0.92, -0.45, paint("#6f8a6c", 0.4), steel()); b = Bits(); [b.turn(-0.9 + i * 0.1, -0.45, 1.0, [(0.0, -0.3), (0.04, -0.3), (0.04, 0.3), (0, 0.3)], c, 1, 12, "x") for i, c in enumerate(("#c9a878", "#d9c9a0", "#a8b89a"))]; b.done("matt"); till(0.7, -0.45, 0.92, 0.8); picture(0, 1.6, 1.1, 0.8, 2)
    with against("right", 0.95): box(0, -0.18, 1.6, 1.0, 0.32, 0.04, wood("pine"), 0.005); [scan("potted_plant_01", -0.25 + i * 0.5, -0.2, 1.65, i + 1, 0.45) for i in range(2)]
    [pendant(x, 2.2, 3000, 110, 0.7, 0.27, "#5a7a62", "enamel") for x in (-1.2, 1.2)]


@room("music shop: guitars on the wall, an upright piano, bins of records", 0.18)
def r57():
    shop(paint("#8a4a34", 0.7), boards_dark(), back=paint("#b08a54", 0.7), rail=3.05)
    with against("back", 0): [guitar(-2.1 + i * 0.6, 1.6, i) for i in range(8)]; [record_bin(-1.7 + i * 1.12, i) for i in range(4)]
    with against("left", 3.2): piano(0); picture(0, 1.6, 0.9, 0.65, 3)
    with against("left", 1.3): [guitar(-0.6 + i * 0.6, 1.4, i + 3) for i in range(3)]; record_bin(0, 9)
    with against("right", 2.6): shelves(0, 3.2, 2.7, 0.38, wood("walnut", 1), 6, fill=["sleeves", "books", "sleeves", "radios", "sleeves", "books"], seed=421, cols=TINS + BOOKS)
    pendant(0, 2.4, 2500, 90, 0.8, 0.3, "#e0a050", "drum"); [K.light("spot", (x, 2.6, 3.7), 2700, 60, "lit", 0.05, aim=(x, 5.2, 1.9), angle=70) for x in (-1.3, 1.3)]; rug(0, 2.2, 2.2, 1.6, 0)


def guitar(x, z, i=0):
    c = ("#a5622a", "#3a1c10", "#c98a3c", "#7a1f1a", "#1c1a18", "#b5742f")[i % 6]; b = Bits(); b.blob(x, -0.08, z + 0.16, 0.36, 0.09, 0.32, c, 0.8); b.blob(x, -0.08, z + 0.42, 0.27, 0.09, 0.26, c, 0.8); b.turn(x, -0.118, z + 0.33, [(0, 0), (0.045, 0.008)], "#120d0a", 1, 18, "-y"); b.box(x, -0.12, z + 0.45, 0.045, 0.03, 0.5, "#2a1a12"); b.box(x, -0.12, z + 0.95, 0.07, 0.03, 0.14, "#2a1a12"); b.box(x, -0.135, z + 0.12, 0.12, 0.015, 0.02, "#1a1210"); b.done("gloss")


def record_bin(x, seed=0):
    m = wood("pine"); box(x, -0.35, 0, 1.05, 0.65, 0.62, m, 0.008, "Bin"); [box(x + s * 0.51, -0.35, 0.6, 0.02, 0.65, 0.2, m, 0.004) for s in (-1, 0, 1)]; b = Bits(); r = random.Random(seed)
    for c in (-0.255, 0.255): [b.box(x + c + r.uniform(-0.01, 0.01), -0.62 + k * 0.032, 0.62, 0.31, 0.008, 0.29 + 0.02 * r.random(), r.choice(TINS + BOOKS)) for k in range(18)]
    b.done("satin")


@room("ship's chandler: ropes, lanterns, floats, oilskins, a lamp left on", 0.16)
def r58():
    shop(surf("tongue chandler", None, 0.6, img=paper_image("tongue", "#8a7a5a", "#4a3f2c"), tile=0.9), boards(), cornice=0)
    with against("back", 0): toolwall(-1.5, 1.4, 1.8, 1.6, 9); shelves(1.0, 2.9, 2.9, 0.4, wood("oak", 1), 6, fill=["boxes", "tins", "folds", "jars", "boxes", "tins"], seed=431); b = Bits(); [b.turn(-2.1 + i * 0.6, -0.35, k * 0.1, [(0.12, 0), (0.24, 0), (0.26, 0.05), (0.24, 0.1), (0.12, 0.1)], ("#b99b62", "#a5854a", "#c9b07a")[i % 3], 1, 24) for i in range(3) for k in range(5 - i)]; b.done("matt"); ship(-1.5, -0.2, 3.1, 1.2); box(-1.5, -0.2, 3.06, 1.6, 0.36, 0.04, wood("oak"), 0.005)
    with against("left", 2.6): [scan("lifebuoy", -1.3 + i * 1.0, -0.1, 2.3, 0, 1.05) for i in range(3)]; coats(0, 1.75, 6, ("#c9a23c", "#c9a23c", "#3a4a3a", "#c9a23c", "#26323c", "#3a4a3a"), 2.6); scan("rubber_boots", -0.6, -0.3); scan("rubber_boots", 0.6, -0.3)
    with against("right", 3.0): counter(0, 2.2, 0.65, 0.95, -0.5, wood("oak")); till(0.6, -0.5, 0.95, 0.85); poster(0, 1.4, 1.7, 1.15, 4); b = Bits(); [b.blob(-0.8 + i * 0.28, -0.5, 1.06, 0.22, 0.22, 0.22, c) for i, c in enumerate(("#3f7a6a", "#5a8a9a", "#3f7a6a"))]; b.done("gloss")
    with against("right", 1.1): toolwall(0, 1.15, 1.3, 1.3, 8)
    with against("back", 0, gap=0.42): barrel(0.0, -0.34); scan("wooden_crate_01", 0.8, -0.36, 0, 0.12)
    [lantern(-1.6 + i * 0.8, 3.0, 2.75, i == 3) for i in range(5)]; pendant(1.6, 3.1, 2500, 90, 1.1, 0.27, "#3a3a34", "enamel")


def lantern(x, y, z, on=False):
    b = Bits(); b.turn(x, y, z, [(0, 0), (0.1, 0), (0.1, 0.04), (0.07, 0.05)], "#8a6a2c", 1, 16); b.turn(x, y, z + 0.27, [(0.07, 0), (0.1, 0.01), (0.05, 0.08), (0.02, 0.12), (0, 0.12)], "#8a6a2c", 1, 16); b.done("gloss"); lathe([(0.07, 0.05), (0.085, 0.16), (0.07, 0.27)], shade_mat("#f6dca0") if on else pane(), "Lantern glass", 20, loc=(x, y, z)); tube([(x, y, z + 0.38), (x, y, S["H"])], 0.005, iron(), "Cord", res=1)
    if on: point(x, y, z + 0.15, 2300, 40, 0.03)


@room("cafe, closed: chairs on the tables, the counter lamp, an urn", 0.17)
def r59():
    shop(paint("#a8986c", 0.6), check("#c9c0a4", "#6a2f28", 0.7), dado=(tiles("#7f9a8c", "#4a5a50", 0.7), 1.3), cornice=0.06)
    with against("back", 0): shelves(0, 4.2, 1.5, 0.32, wood("walnut"), 4, z=1.35, fill=["cups", "plates", "bottles", "jars"], seed=441, kind="gloss"); cabinet(0, 4.4, 0.95, 0.45, wood("walnut"), 6, 0); b = Bits(); b.turn(-1.2, -0.25, 0.95, [(0, 0), (0.17, 0), (0.17, 0.05), (0.16, 0.06), (0.16, 0.5), (0.1, 0.56), (0.03, 0.58), (0.03, 0.62), (0, 0.63)], "#b0a898", 1, 28); b.done("gloss")
    with against("back", 0, gap=1.1): counter(0, 3.8, 0.6, 1.05, -0.3, paint("#7a2f28", 0.35), surf("marble slab", "#c9cbc6", 0.15, scan="marble_01", tile=1.4)); till(1.3, -0.3, 1.05, 0.8); scan("tea_set_01", 0.2, -0.3, 1.05); [scan("metal_stool_01", -1.5 + i * 0.75, -0.95) for i in range(5)]
    for w, y in (("left", 1.3), ("left", 2.7), ("right", 1.4), ("right", 2.8)):
        with against(w, y): table(0, 0.8, 0.7, 0.74, paint("#c9c2ae", 0.25)); [K.place("painted_wooden_chair_01", (dx, -0.4, 1.68), a, 0.95, wet=0).rotation_euler.__setitem__(0, pi) for dx, a in ((-0.2, 0.1), (0.22, 3.0))]; picture(0, 1.85, 0.7, 0.5, int(y * 10) % 12)
    [pendant(x, 4.0, 2600, 70, 1.3, 0.2, "#8a2f24", "enamel") for x in (-1.2, 0, 1.2)]


# ================================================================ stairs
@room("tenement stair: cream and green tiles, iron rail, a bare bulb", 0.2)
def r60():
    shell(plaster("#b5a67c"), concrete("#77716a"), dado=(metro("#5f7a62", "#3a4a3c", 0.6), 1.35), cornice=0, skirt=0)
    with against("back", 0): flight(-1.55, 14, 0.186, 0.235, 1.0, concrete("#8a857a"), concrete("#a09a8c"), side=plaster("#b5a67c"), rail_m=wood("mahogany"), bal_m=iron())
    with against("left", 1.6): door(0, paint("#5a2f24", 0.4), w=0.85)
    with against("back", 1.05, gap=1.015): door(0, paint("#5a2f24", 0.4), w=0.7, h=1.35, panels=((0.14, 1.2),))      # the cupboard under the stairs
    with against("back", 0.2, gap=1.015): b = Bits(); [b.box(-0.05 + i * 0.26, -0.06, 0.72 , 0.2, 0.12, 0.26, "#26282a") for i in range(2)]; [b.box(-0.05 + i * 0.26, -0.122, 0.84, 0.12, 0.004, 0.08, "#c9c2a8") for i in range(2)]; b.done("satin")
    with against("right", 1.3): door(0, paint("#5a2f24", 0.4), w=0.85); tube([(0.75, -0.04, 0), (0.75, -0.04, 2.7)], 0.03, paint("#8a8468"), "Pipe"); scan("wooden_broom", -0.8, -0.1, 0.13)
    bulb(-0.5, 1.6, 2.35, 2600, 55, flex=True)


@room("house stair: wood and wallpaper, a carpet runner, a hall lantern", 0.18)
def r61():
    shell(printed("damask", "#a58a5c", "#947a4e", tile=0.55), boards(), dado=(paint("#d0c5a8", 0.4), 1.0), rail=None)
    with against("left", 1.85): flight(-1.5, 14, 0.186, 0.23, 0.95, paint("#d0c5a8", 0.4), wood("oak"), side=paint("#d0c5a8", 0.4), carpet=carpet("#6a2620")); [picture(-1.0 + i * 0.6, 1.35 + i * 0.42, 0.36, 0.3, 5 + i * 3) for i in range(3)]
    with against("back", 0.55): door(0, wood("mahogany", 1), glazed=True, w=0.85); picture(0.9, 1.35, 0.4, 0.5, 2)
    with against("right", 2.2): cabinet(0, 0.9, 0.8, 0.32, wood("mahogany"), 2, 1); mirror(0, 1.15, 0.6, 0.8); table_lamp(0.28, -0.17, 0.8, 2500, 9, s=0.75); coats(-1.0, 1.65, 3, ("#3a3f45", "#6b4a2c", None), 0.6)
    pendant(0.35, 1.7, 2600, 45, 0.6, 0.18, "#f0e0b8", "globe"); rug(0.5, 1.8, 0.9, 2.2, 5)


@room("fire stair: bare concrete, steel handrail, one cold tube", 0.17)
def r62():
    shell(surf("block wall", "#8f918a", 0.85, scan="painted_brick", tile=2.0, grey=True), concrete("#6a6a66"), surf("ceiling concrete", "#8a8a84", 0.85, scan="concrete_wall_007", tile=2.7), cornice=0, skirt=0, dado=(paint("#4a6a78", 0.45), 1.2))
    with against("back", 0): flight(-0.3, 9, 0.18, 0.235, 1.1, concrete("#85857f"), concrete("#9a9a92"), rail=False, closed=False); [tube([(-0.3 + 2.1 * t0, -1.06, 0.18 + 1.6 * t0 + h), (-0.3 + 2.1, -1.06, 1.78 + h)], 0.02, paint("#b5a23c", 0.4), "Rail", res=3) for t0, h in ((0, 0.9), (0, 0.5))]; [tube([(-0.2 + i * 0.5, -1.06, 0.2 + i * 0.38), (-0.2 + i * 0.5, -1.06, 1.1 + i * 0.38)], 0.016, paint("#b5a23c", 0.4), "Post", res=2) for i in range(5)]
    with against("left", 2.0): door(0, paint("#7a3a30", 0.4), w=0.9, panels=()); box(0, -0.03, 2.25, 0.5, 0.05, 0.2, glow((0.1, 0.8, 0.35), 0.9), 0.005, "Exit lamp"); scan("korean_fire_extinguisher_01", 0.85, -0.15, 0.0)
    with against("right", 1.2): [tube([(x, -0.06, 0), (x, -0.06, 2.7)], 0.035, paint("#8a3a30", 0.4), "Riser pipe") for x in (-0.2, 0.0)]; scan("plastic_crate_01", 0.6, -0.3)
    tube_light(-0.5, 1.4, 1.2, 4800, 45)


@room("apartment house stair, 1931: marble, brass rail, a lift door, a globe", 0.22)
def r63():
    shell(surf("marble wall", "#b5a585", 0.2, scan="marble_01", tile=1.6, coat=0.3), surf("terrazzo", "#8a7f6c", 0.2, scan="terrazzo_tiles", tile=1.6), trim=surf("bronze", (0.18, 0.11, 0.05), 0.35, metal=0.8), cornice=0.16)
    with against("back", 0.85):         # the lift
        for s in (-1, 1): box(s * 0.62, -0.03, 0, 0.16, 0.06, 2.35, surf("marble black", "#1c1b19", 0.12, coat=0.6), 0.008); box(s * 0.265, -0.012, 0.02, 0.52, 0.02, 2.1, brass(), 0.004); [box(s * 0.265 + k * 0.12, -0.026, 0.12, 0.02, 0.01, 1.9, surf("bronze", (0.18, 0.11, 0.05), 0.35, metal=0.8), 0.003) for k in (-1, 0, 1)]
        box(0, -0.03, 2.12, 1.4, 0.06, 0.25, surf("marble black", "#1c1b19", 0.12, coat=0.6), 0.008); lathe([(0, 0.0), (0.09, 0.0)], glow(2600, 2.5), "Dial", 24, loc=(0, -0.062, 2.245), rot=(pi / 2, 0, 0))
    with against("left", 1.85): flight(-1.5, 14, 0.186, 0.23, 1.0, surf("marble step", "#c2b698", 0.2, scan="marble_01", tile=1.1), side=surf("marble wall", "#b5a585", 0.2), rail_m=brass(), bal_m=surf("bronze", (0.18, 0.11, 0.05), 0.35, metal=0.8), carpet=carpet("#5a1f1c")); sconce(-0.9, 1.75, 2500, 10); sconce(0.2, 2.3, 2500, 10)
    with against("back", -0.35): scan("potted_plant_01", 0.0, -0.35, 0, 1, 0.9)
    with against("right", 1.8): pigeonholes(0, 1.0, 1.3, 0.8, 8, 4); scan("GreenChair_01", 1.0, -0.42); radiator(-0.1, 0.9, 0.55); sconce(-1.0, 1.75, 2500, 9); sconce(1.0, 1.75, 2500, 9)
    pendant(0.3, 1.8, 2700, 55, 0.5, 0.24, "#f4eee0", "globe"); rug(0.5, 1.8, 1.2, 2.0, 1)


# ================================================================ rendering
def clear():
    for o in list(C.scene.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for kind in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for d in [d for d in kind if d.users == 0]:
            kind.remove(d)


def render(i, samples, px):
    t = time.time()
    clear()
    R.seed(i * 7 + 1)
    rooms[i][0]()
    s, w = C.scene, S["W"]
    lib.setup(px, px, samples)
    s.render.pixel_aspect_x, s.render.pixel_aspect_y = 4 / 3, 1
    s.render.use_persistent_data = False
    s.cycles.adaptive_threshold = 0.02
    s.cycles.sample_clamp_indirect = 4
    c = bpy.data.cameras.new("Camera")
    o = put(c, "Camera", (0, -w, w * 0.375), (pi / 2, 0, 0))
    c.sensor_fit, c.sensor_width, c.lens, c.clip_start = "HORIZONTAL", 36, 36, 0.1
    s.camera = o
    s.render.image_settings.file_format, s.render.image_settings.color_depth = "OPEN_EXR", "16"
    s.render.filepath = str(OUT / "cell.exr")
    bpy.ops.render.render(write_still=True)
    m = bpy.data.images.load(s.render.filepath, check_existing=False)
    a = np.empty(px * px * 4, np.float32)
    m.pixels.foreach_get(a)
    bpy.data.images.remove(m)
    k = px // CELL if px >= CELL else 1
    a = a.reshape(px, px, 4)[::-1, :, :3]
    a = np.minimum(a, np.percentile(a, 99.9) * 3)
    a = a.reshape(px // k, k, px // k, k, 3).mean((1, 3))
    np.save(OUT / f"cell_{i:02d}.npy", a.astype(np.float16))
    print("CELL", i, rooms[i][1], f"{time.time() - t:.1f}s", flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lib.fresh()
    C.scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0
    only = os.environ.get("ONLY", "")
    pick = range(64) if not only else [] if only == "none" else [n for p in only.split(",") for n in (range(int(p.split("-")[0]), int(p.split("-")[1]) + 1) if "-" in p else [int(p)])]
    bad = []
    for i in pick:
        try:
            render(i, int(os.environ.get("SAMPLES", 160)), int(os.environ.get("RES", 1024)))
        except Exception:
            traceback.print_exc()
            bad.append(i)
    (OUT / "rooms.json").write_text(json.dumps([dict(note=n, key=k) for _, n, k in rooms], indent=1))
    subprocess.run(["python3", str(Path(__file__).with_name("rooms_develop.py"))], check=True)
    if bad:
        raise SystemExit(f"cells that failed: {bad}")


assert len(rooms) == 64, len(rooms)
if __name__ == "__main__":
    main()
