"""Cook the plan's terrain, obstacle field and the extra Marlow frontages."""
import json
import math
from pathlib import Path
import shutil
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT.parent.parent / "Still Logged In/game3d/packs/city"


def frontages(path, plan, grid, w, h):
    """The original city pack omits street.mesh from the tile collision bake.

    Intersect triangles with the bumper and walking planes. Merge the distance
    to those obstacles, preserving existing obstacles, material and road edge.
    """
    x0, y0, x1, _ = plan['bounds']
    step = (x1-x0) / w
    points = set()

    def line(x, y, X, Y):
        count = max(1, math.ceil(math.hypot(x-X, y-Y) * 2 / step))
        for i in range(count+1):
            col = math.floor((x + (X-x)*i/count - x0) / step)
            row = math.floor((y + (Y-y)*i/count - y0) / step)
            if 0 <= col < w and 0 <= row < h:
                points.add((col, row))

    # The closed entry glass is procedural and isn't in the solid mesh.
    line(-3.7, .555, 3.7, .555)
    with path.open('rb') as f:
        header, = struct.unpack('<I', f.read(4))
        for part in json.loads(f.read(header)):
            if part['name'] not in ('facade', 'street', 'far'):
                f.seek(part['vertices']*20 + part['indices']*4, 1)
                continue
            pts = list(struct.iter_unpack('<fff8x', f.read(part['vertices']*20)))
            for a, b, c in struct.iter_unpack('<III', f.read(part['indices']*4)):
                tri = (pts[a], pts[b], pts[c])
                if min(p[2] for p in tri) > 1.35 or max(p[2] for p in tri) < .58:
                    continue
                for z in (.58, 1.35):
                    hits = []
                    for i, (x, y, low) in enumerate(tri):
                        X, Y, high = tri[i-1]
                        if (low < z) != (high < z):
                            t = (z-low)/(high-low)
                            hits.extend((x+(X-x)*t, y+(Y-y)*t))
                    if len(hits) == 4:
                        line(*hits)

    radius = math.ceil(5/step)
    stencil = [(3*(i+j*w), max(0, round((math.hypot(i, j)-.5)*step/.02)))
               for i in range(-radius, radius+1) for j in range(-radius, radius+1)
               if math.hypot(i,j) <= radius]
    for x, y in points:
        if not radius <= x < w-radius or not radius <= y < h-radius:
            raise ValueError("Marlow street beyond city terrain")
        origin = 8+3*(x+w*y)
        for offset, value in stencil:
            k = origin+offset
            if grid[k] > value:
                grid[k] = value
    print(f'Added {len(points)} theatre, frontage and street furniture collision cells')


def cook(source, output):
    plan = json.loads((source / 'city.json').read_bytes())
    x0, y0, x1, y1 = plan['bounds']
    output.mkdir(parents=True, exist_ok=True)
    for name, stride in [('ground.bin', 3), ('hill.bin', 2)]:
        src = source / name
        with src.open('rb') as f:
            w, h = struct.unpack('<II', f.read(8))
        if w < 2 or h < 2 or src.stat().st_size != 8 + w*h*stride:
            raise ValueError(f'Bad terrain data in {src}')
        if abs((x1-x0)/w - (y1-y0)/h) > .0001:
            raise ValueError(f'Non-square cells in {src}')
        if name == 'ground.bin':
            grid = bytearray(src.read_bytes())
            frontages(source/'street.mesh', plan, grid, w, h)
            (output/name).write_bytes(grid)
        else:
            shutil.copyfile(src, output/name)
    (output/'bounds.bin').write_bytes(struct.pack('<5f', x0, y0, x1, y1, plan['kerb']))
    print(f'City ground: {x1-x0} × {y1-y0} m')


if __name__ == '__main__':
    cook(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, ROOT/'build/content')
