"""The approved theatre and its row, as it stands in the city: something to build beside, and a light for its neighbours. Never saved with a block.
marlow.stand() brings it in. The game draws the approved meshes themselves."""
from pathlib import Path
import bpy
from mathutils import Vector
SRC = Path(__file__).resolve().parents[2] / "benchmark/build/prepared.blend"
GONE = ("Road", "Pavement", "Side street", "Light.017", "Sheet", "Backdrop", "Camera")


def stand():
    with bpy.data.libraries.load(str(SRC), link=False) as (src, to):
        to.objects = [o for o in src.objects if not o.startswith(GONE)]
    n = 0
    lamps = 0
    for o in to.objects:
        if o is None or o.type not in ("MESH", "LIGHT", "EMPTY", "CURVE", "FONT"):
            continue
        if o.type == "LIGHT" and o.data.type == "AREA" and o.matrix_world.translation.z > 12:
            continue                                                  # its two moons: the city has its own
        bpy.context.scene.collection.objects.link(o)
        o.name = "Backdrop " + o.name
        n += 1
    bpy.context.view_layer.update()
    print("the Marlow stands,", n, "objects", flush=True)
