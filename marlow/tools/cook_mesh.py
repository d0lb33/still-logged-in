"""Cook the benchmark street and its procedural geometry into one indexed mesh."""

import json
import math
import sys
from pathlib import Path
import shutil
import struct


MARLOW = Path(__file__).resolve().parents[1]
CITY = Path(sys.argv[1]) if len(sys.argv)>1 else MARLOW.parents[1]/"Still Logged In/game3d/packs/city"
ASSETS = MARLOW.parent / "benchmark" / "Assets"
CONTENT = MARLOW / "build" / "content"
SOURCE_VERTEX = struct.Struct("<3f3bx2H")
VERTEX = struct.Struct("<8f")
INDEX = struct.Struct("<I")
DRAW = struct.Struct("<16sII")


def unit(x, y, z):
    length = math.sqrt(x * x + y * y + z * z)
    return x / length, y / length, z / length


class Mesh:
    def __init__(self):
        self.vertices = bytearray()
        self.indices = bytearray()
        self.draws = []

    def add(self, name, vertices, indices):
        base = len(self.vertices) // VERTEX.size
        start = len(self.indices) // INDEX.size
        for vertex in vertices:
            self.vertices.extend(VERTEX.pack(*vertex))
        end = len(self.vertices) // VERTEX.size
        for index in indices:
            if not 0 <= index < end - base:
                raise ValueError(f"Index {index} outside {name}")
            self.indices.extend(INDEX.pack(base + index))
        count = len(self.indices) // INDEX.size - start
        if not count or count % 3:
            raise ValueError(f"Invalid triangle count for {name}")
        self.draws.append(DRAW.pack(name.encode("ascii"), start, count))

    def save(self, path):
        nv = len(self.vertices) // VERTEX.size
        ni = len(self.indices) // INDEX.size
        with path.open("wb") as output:
            output.write(struct.pack("<III", nv, ni, len(self.draws)))
            output.writelines(self.draws)
            output.write(self.vertices)
            output.write(self.indices)
        print(f"{path.name}: {nv:,} vertices, {ni // 3:,} triangles, {len(self.draws)} draws")


def add_scene(mesh):
    with (CITY / "street.mesh").open("rb") as source:
        header_size, = struct.unpack("<I", source.read(4))
        parts = json.loads(source.read(header_size))
        for part in parts:
            raw = source.read(part["vertices"] * SOURCE_VERTEX.size)
            ids = source.read(part["indices"] * INDEX.size)
            if len(raw) != part["vertices"] * SOURCE_VERTEX.size or len(ids) != part["indices"] * INDEX.size:
                raise ValueError(f"Truncated scene.mesh at {part['name']}")
            vertices = (
                (x, y, z, *unit(nx, ny, nz), u / 65535, 1 - v / 65535)
                for x, y, z, nx, ny, nz, u, v in SOURCE_VERTEX.iter_unpack(raw)
            )
            mesh.add(part["name"], vertices, (i for i, in INDEX.iter_unpack(ids)))


def add_bulbs(mesh, bulbs):
    # Renderer.makeBulb's radius and height pairs, from glass tip to socket.
    profile = (
        (0.0001, -0.118), (0.016, -0.115), (0.029, -0.103), (0.036, -0.085),
        (0.035, -0.066), (0.026, -0.045), (0.016, -0.028), (0.015, -0.01),
        (0.03, 0.0), (0.03, 0.02),
    )
    sides = 10
    shape, faces = [], []
    for ring, (radius, z) in enumerate(profile):
        ra, za = profile[max(0, ring - 1)]
        rb, zb = profile[min(len(profile) - 1, ring + 1)]
        for side in range(sides):
            angle = math.tau * side / sides
            c, s = math.cos(angle), math.sin(angle)
            normal = unit((zb - za) * c, (zb - za) * s, ra - rb)
            shape.append((radius * c, radius * s, z, normal, min(1, max(0, -z / 0.1))))
            if ring + 1 < len(profile):
                a = ring * sides + side
                b = ring * sides + (side + 1) % sides
                faces.extend((a, b, b + sides, a, b + sides, a + sides))

    vertices = (
        (x + dx, y + dy, z + dz, *normal, on, down)
        for x, y, z, _, _, on in bulbs
        for dx, dy, dz, normal, down in shape
    )
    indices = (k * len(shape) + i for k in range(len(bulbs)) for i in faces)
    mesh.add("bulb", vertices, indices)


def add_ground(mesh):
    # One sea plane below the streamed roads and harbour retaining walls.
    mesh.add("ground", [(x, y, -1.7, 0, 0, 1, 0, 0)
             for x, y in [(-1600,-1500), (1600,-1500), (1600,1500), (-1600,1500)]],
             [0,1,2,0,2,3])


def add_glass(mesh, windows, doors):
    vertices, indices = [], []

    def polygon(points, normal, is_door):
        base = len(vertices)
        vertices.extend((*p, *normal, is_door, 0) for p in points)
        for i in range(1, len(points) - 1):
            indices.extend((base, base + i, base + i + 1))

    for points in windows:
        if len(points) < 3:
            continue
        ax, ay, az = (p - q for p, q in zip(points[1], points[0]))
        bx, by, bz = (p - q for p, q in zip(points[2], points[0]))
        cross = (ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx)
        if math.hypot(*cross) > 1e-6:
            polygon(points, unit(*cross), 0)
    for x0, x1, z0, z1, y in doors:
        polygon(((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)), (0, -1, 0), 1)
    mesh.add("pane", vertices, indices)


def main():
    live = json.loads((ASSETS / "live.json").read_bytes())
    mesh = Mesh()
    add_scene(mesh)
    add_bulbs(mesh, live["bulbs"])
    add_ground(mesh)
    add_glass(mesh, json.loads((CITY / "panes.json").read_bytes()), live["glass"])
    CONTENT.mkdir(parents=True, exist_ok=True)
    mesh.save(CONTENT / "street.bin")
    shutil.copyfile(ASSETS / "film.lut", CONTENT / "film.lut")


if __name__ == "__main__":
    main()
