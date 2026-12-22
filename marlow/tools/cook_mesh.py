"""Cook the benchmark street and its procedural geometry into one indexed mesh."""

import json
import math
from pathlib import Path
import shutil
import struct


MARLOW = Path(__file__).resolve().parents[1]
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
    with (ASSETS / "scene.mesh").open("rb") as source:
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
    vertices, indices = [], []
    for x0, y0, x1, y1, z in (
        (-220, -23.52, 220, -4.9, 0),
        (-220, -27.5, 220, -23.52, 0.135),
        (-540, -530, 540, -27.5, -1.6),
        (9.3, -4.9, 14, 40, 0),
        (-60, -4.9, 9.3, 40, 0.16),
        (14, -4.9, 60, 40, 0.16),
    ):
        nx = max(1, int((x1 - x0) / (50 if z < 0 else 6)))
        ny = max(1, int((y1 - y0) / (50 if z < 0 else 6)))
        base = len(vertices)
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            for j in range(ny + 1):
                y = y0 + (y1 - y0) * j / ny
                vertices.append((x, y, z, 0, 0, 1, (x + 20) / 44, 1 - (y + 24) / 44))
                if i < nx and j < ny:
                    a = base + i * (ny + 1) + j
                    b = a + ny + 1
                    indices.extend((a, b, b + 1, a, b + 1, a + 1))
    # Vertical lip on the harbour kerb.
    k = len(vertices)
    for x, z in ((-220, 0), (220, 0), (220, .14), (-220, .14)):
        vertices.append((x, -23.52, z, 0, 1, 0, (x + 20) / 44, .99))
    indices.extend((k, k+1, k+2, k, k+2, k+3))
    mesh.add("ground", vertices, indices)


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


def add_harbour(mesh):
    # The original benchmark only faced north. Use baked low-detail blocks
    # for the other views without loading the whole city or its simulation.
    far_vertex = struct.Struct("<3f2H")
    for path in sorted((MARLOW / "data/horizon").glob("*.mesh")):
        data = path.read_bytes()
        vcount, icount = struct.unpack_from("<II", data)
        end = 8 + vcount * far_vertex.size
        if end + icount * 4 != len(data):
            raise ValueError(f"Bad horizon geometry: {path}")
        vertices = ((x, y, z, 0, 0, 1, u / 65535, 1 - v / 65535)
                    for x, y, z, u, v in far_vertex.iter_unpack(data[8:end]))
        mesh.add(path.stem, vertices, (i for i, in INDEX.iter_unpack(data[end:])))


def add_quay(mesh):
    # At this range the far model has holes. Keep the real quay silhouette
    # and baked lighting, using the material tint in place of detail normals.
    root = MARLOW / "data/quay"
    meta = json.loads((root / "room.json").read_bytes())
    raw = (root / "room.mesh").read_bytes()
    count, index_count = struct.unpack_from("<II", raw)
    vtx = struct.Struct("<3f4x2f2H")
    offset = 8 + count * vtx.size
    if len(raw) != offset + index_count * 4:
        raise ValueError("Invalid quay geometry")
    batches = {}
    for part in meta["parts"]:
        m = meta["mats"][part["mat"]]
        kind = m["kind"]
        if kind == "glass" or (kind == "road" and part["mat"] != "Street setts"):
            continue
        if part["reach"] and part["reach"] < max(0, part["lo"][0]-11, -14-part["hi"][0]):
            continue
        group = "dock"
        tint = m.get("color", [.24,.16,.10])
        if kind == "glow":
            group = "beacon"
        elif m.get("c", "").endswith("city_quay-c.ktx"):
            group = "shop"
        elif m.get("emit"):
            group = "beacon"
            tint = [.14*x for x in tint]
        elif m.get("c"):
            # Average reflectance for the non-hero background material.
            reflectance = {"Street paint": .16, "Street cast": .065, "Sea timber": .18,
                          "Brick red": .3, "Ironwork": .19, "Hut boards": .08}.get(part["mat"],.22)
            tint = [x*reflectance for x in tint]
        vertices, indices, remap = batches.setdefault(group, ([], [], {}))
        for i, in struct.iter_unpack("<I", raw[offset+4*part["first"]:offset+4*(part["first"]+part["count"])]):
            key = (i, part["mat"])
            if key not in remap:
                x,y,z,t,u,lx,ly = vtx.unpack_from(raw,8+i*vtx.size)
                params = (t, 1-u, float(kind=="cut")) if group=="shop" else tint
                remap[key] = len(vertices)
                vertices.append((x,y,z,*params,lx/65535,1-ly/65535))
            indices.append(remap[key])
    for group,(vertices,indices,_) in batches.items():
        mesh.add(group, vertices, indices)


def main():
    live = json.loads((ASSETS / "live.json").read_bytes())
    mesh = Mesh()
    add_scene(mesh)
    add_bulbs(mesh, live["bulbs"])
    add_ground(mesh)
    add_harbour(mesh)
    add_quay(mesh)
    add_glass(mesh, live["panes"], live["glass"])
    CONTENT.mkdir(parents=True, exist_ok=True)
    mesh.save(CONTENT / "street.bin")
    shutil.copyfile(ASSETS / "film.lut", CONTENT / "film.lut")


if __name__ == "__main__":
    main()
