"""Cook the cars' second meshes: what is drawn once a crash has bent one.

    python3 tools/cook_bent.py [the baked city pack]

Port of Bent.finer in game3d/Engine/Bent.swift. Writes build/content/
bent-<kind>.bin (the car's own mesh and a finer skin beside it),
bent-haldenbay.bin (what a crash brings to light) and bent-art.bin (cracks,
crumbs, scuffs, and the sheet the bay wears). A whole car never reads them.
Run tools/cook_cars.py first: it leaves the shade of each car in build/car-cook.
"""
import json
import math
import struct
import subprocess
from pathlib import Path

import numpy as np

import cook_cars as cars

CITY, OUT, TMP = cars.CITY, cars.OUT, cars.TMP
# Bolted to the body and stiff, yet no joint of their own in a whole car.
BOLTED = ['visor.fl', 'visor.fr', 'winder.fr', 'lever.fr', 'belt.fr', 'glovebox', 'stalk.l', 'cup', 'map', 'winder.fl']
BLOCKS = ['block.engine', 'block.alternator', 'block.filter', 'block.servo']
TAILS = {'Lens red', 'Lens clear', 'Lens amber'} | {f'{lamp}{part}' for lamp in ('Tail lamp', 'Brake lamp', 'Indicator')
                                                    for part in ('', ' 0.42', ' 0.16')}
BUMPER = {'Rubber', 'Dull chrome', 'Black trim', 'Halden pictures'}
NOSE, TAIL = -.74, 1.18
UNDER = 1 << 31


def swap(p, mat):
    """The part that leaves the car when its broken twin takes its place, by the middle of a triangle:
    lamp.l lamp.r blink.l blink.r radiator tail.l tail.r liner.l liner.r"""
    x, y, z = abs(p[0]), p[1], p[2]
    side = 0 if p[0] > 0 else 1
    if mat == 'Underbody' and .53 < x < .82 and -1.82 < y < -1.43 and .23 < z < .70:
        return 7 + side
    if 2.02 < y < 2.24 and .612 < x < .86 and .632 < z < .872 and (mat in TAILS or mat in ('Black trim', 'Underbody')):
        return 5 + side
    if mat == 'Underbody':
        return 4 if x < .41 and -2.14 < y < -2.12 and .39 < z < .80 else None
    if not -2.26 < y < -1.95:
        return None
    if .346 < x < .6145 and .584 < z < .772 and mat in ('Lamp glass', 'Headlamp lens', 'Headlamp', 'Dull chrome', 'Black trim'):
        return side
    if .6145 <= x < .84 and .578 < z < .778 and (mat in ('Black trim', 'Lens amber') or mat.startswith('Indicator')):
        return 2 + side
    return None


class Mesh:
    """The pack's points, and the ones cut in between them."""
    def __init__(self, name):
        folder = CITY / 'things' / name
        self.obj = json.loads((folder / 'room.json').read_text())
        self.raw = (folder / 'room.mesh').read_bytes()
        n, m = struct.unpack_from('<2I', self.raw)
        self.indices = np.frombuffer(self.raw, '<u4', m, 8 + n * 28)
        points = [cars.RAW.unpack_from(self.raw, 8 + 28 * i) for i in range(n)]
        self.at = [p[:3] for p in points]
        self.up = [p[3:6] for p in points]
        self.parents = [None] * n
        self.soft = [0] * n
        self.lid = [False] * n

    def add(self, at, up, parents, lid):
        self.at.append(at)
        self.up.append(up)
        self.parents.append(parents)
        self.soft.append(0)
        self.lid.append(lid)
        return len(self.at) - 1

    def middle(self, a, b):
        a, b = min(a, b), max(a, b)
        p, q = self.at[a], self.at[b]
        w = [self.up[a][k] + self.up[b][k] + (1e-4 if k == 2 else 0) for k in range(3)]
        d = math.sqrt(sum(v * v for v in w))
        return self.add(tuple((p[k] + q[k]) / 2 for k in range(3)), tuple(max(-127, min(127, round(v / d * 127))) for v in w),
                        (a, b), self.lid[a] and self.lid[b])

    def under(self, i):
        d = math.sqrt(sum(v * v for v in self.up[i]))
        w = [v / d for v in self.up[i]]
        return self.add(tuple(self.at[i][k] - w[k] * .007 for k in range(3)), tuple(round(-v * 127) for v in w), (i, i | UNDER), True)

    def bonnet(self):
        """Which points belong to it: the painted piece that lies by itself over the engine."""
        root, seen, mine = list(range(len(self.at))), {}, set()

        def top(i):
            while root[i] != i:
                root[i] = root[root[i]]
                i = root[i]
            return i
        for part in self.obj['parts']:
            if part['mat'] != 'Body paint' or part['node'] not in ('', 'outside'):
                continue
            tri = self.indices[part['first']:part['first'] + part['count']].tolist()
            for k, i in enumerate(tri):
                mine.add(i)
                key = tuple(round(v * 4000) for v in self.at[i])
                if key in seen:
                    root[top(i)] = top(seen[key])
                else:
                    seen[key] = i
                root[top(i)] = top(tri[k - k % 3])
        box = {}
        for i in mine:
            box.setdefault(top(i), []).append(self.at[i])
        lids = set()
        for t, points in box.items():
            lo, hi = np.min(points, 0), np.max(points, 0)
            if lo[2] > .77 and hi[1] < -.6 and lo[1] > -2.2 and hi[0] - lo[0] > 1:
                lids.add(t)
        for i in mine:
            self.lid[i] = top(i) in lids


def split(m, tri, zones, most):
    """Cuts long edges in half until none is left. Two triangles that share one cut it at the same place."""
    for _ in range(8):
        mid, out, parts, cut = {}, [], [], False

        def half(a, b):
            p, q = m.at[a], m.at[b]
            if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 <= most(a, b, (p[1] + q[1]) / 2) ** 2:
                return None
            key = (a, b) if a < b else (b, a)
            if key not in mid:
                mid[key] = m.middle(a, b)
            return mid[key]
        for k in range(0, len(tri), 3):
            a, b, c = tri[k:k + 3]
            x, y, z = half(a, b), half(b, c), half(c, a)
            if x is None and y is None and z is None:
                new = (a, b, c)
            else:
                cut = True
                if y is None and z is None:
                    new = (a, x, c, x, b, c)
                elif x is None and z is None:
                    new = (a, b, y, a, y, c)
                elif x is None and y is None:
                    new = (a, b, z, z, b, c)
                elif z is None:
                    new = (x, b, y, a, x, y, a, y, c)
                elif x is None:
                    new = (z, y, c, a, b, y, a, y, z)
                elif y is None:
                    new = (a, x, z, x, b, c, x, c, z)
                else:
                    new = (a, x, z, x, b, y, z, y, c, x, y, z)
            out.extend(new)
            parts.extend([zones[k // 3]] * (len(new) // 3))
        tri, zones = out, parts
        if not cut:
            break
    return tri, zones


def near_skin(shape):
    """Close under the skin of somebody else's car: sides, pillars, roof, the dashboard's ends."""
    rows, roof = shape['rows'], {int(k): v for k, v in shape['roof'].items()}
    front = rows[min(roof)] - .15 if roof else -9
    tops, half = shape['top'], shape['half']

    def test(p):
        j = 0
        while j < len(rows) - 2 and p[1] > rows[j + 1]:
            j += 1
        t = min(1, max(0, (p[1] - rows[j]) / (rows[j + 1] - rows[j])))

        def at(a, b):
            return a + (b - a) * t
        top = at(tops[j], tops[j + 1])
        high = at(roof[j][1] if j in roof else tops[j], roof[j + 1][1] if j + 1 in roof else tops[j + 1])
        wide = at(half[j], half[j + 1])
        over = at(roof[j][2] if j in roof else half[j], roof[j + 1][2] if j + 1 in roof else half[j + 1])
        k = min(1, max(0, (p[2] - top) / max(high - top, .05)))
        return (abs(p[0]) > wide + (over - wide) * k - .17 or p[2] > max(high, top) - .12 and p[2] > top + .1 or
                p[1] < front and (abs(p[0]) > .48 or p[1] < rows[shape['cell'][0]] + .22))
    return test


def record(m, i, part, mat, joint, textures, shade, worn, wreck):
    """One of the pack's points as vehicles.cpp wants it, 48 bytes: see cook_cars.py. The last byte is which way it gives."""
    x, y, z, nx, ny, nz, _, u, v, lx, ly = cars.RAW.unpack_from(m.raw, 8 + 28 * i)
    color, layer, emit = mat.get('color', [1, 1, 1]), mat.get('layer'), 0
    if mat.get('emit'):
        emit, layer = mat['emit']
    if mat['kind'] == 'glow':
        emit = max(color)
        color = [c / emit for c in color]
    layer = {None: 0, 'lamps': 1, 'brake': 2, 'blink': 3}.get(layer, 0)
    tex = 0
    if mat.get('c'):
        tex = 4 if wreck else textures.index(Path(mat['c']).stem[:-2]) + 1
    role = {'Body paint': 1, 'Car glass': 2, 'Lamp glass': 3, 'Shard glass': 3, 'Mirror': 4}.get(part['mat'], 0)
    lo, hi = mat.get('rough', [.3, .3])
    rough, metal, coat = (round(255 * value) for value in ((lo + hi) / 2, mat.get('metal', 0), mat.get('coat', 0)))
    grain = mat.get('normal', 1) if mat.get('s') else 0
    # vehicles.cpp takes the driver's pane and the arm of its crank out of the door.
    if joint == 13 and role == 2:
        joint = 21
    if part['node'] == 'winder.fl' and rough <= 127 and .750 < x < .796 and -.377 < y < -.263 and .540 < z < .630:
        joint = 22
    return cars.VERT.pack(x, y, z, nx, ny, nz, joint, u, 1 - v, *color, emit, rough, metal, coat, shade,
                          *cars.tagged(role, layer, tex, int(mat.get('mirror', 0)), worn), lx, 65535 - ly,
                          round(255 * lo), round(255 * hi), round(127 * grain), m.soft[i])


def cook(name, textures, shape):
    m = Mesh(name)
    wreck, own = name == 'haldenbay', name.startswith('halden')
    light = (TMP / f'{name}.tex').read_bytes()
    ends, big = (NOSE, TAIL), 1
    if not own:
        rows = shape['rows']
        ends = rows[shape['cell'][0]] - .02, rows[shape['cell'][1]] + .02
        big = max(1, (rows[-1] - rows[0]) / 4.6)                                  # a bus has larger folds
    if name == 'halden':
        m.bonnet()
    lines = None if own else near_skin(shape)
    nodes = sorted({p['node'] for p in m.obj['parts']})

    def zone(t):
        y = [m.at[i][1] for i in t]
        return 0 if min(y) < ends[0] else 2 if max(y) > ends[1] else 1

    jobs = []
    for part in m.obj['parts']:
        node, label = part['node'], part['mat']
        if node == 'driver':
            continue
        skin = not wreck and (node in ('', 'outside') or node.startswith('door'))
        gives = skin or node == 'inside' or node.startswith('window') or wreck and not node.startswith('block')
        plain = m.indices[part['first']:part['first'] + part['count']].tolist()
        painted = label == 'Body paint'
        flat = label in ('Halden pictures', 'Black trim') and node == 'outside'   # a number plate and what it is screwed to have to bend alike
        before = [zone(plain[k:k + 3]) for k in range(0, len(plain), 3)]
        fine, after = plain, before
        if skin:
            def most(a, b, y):
                if not own:
                    return ((.052 if painted else .090) if y < ends[0] or y > ends[1] else .12) * big
                if m.lid[a] and m.lid[b]:
                    return .026
                if flat:
                    return .045
                if painted:
                    return .036 if y < -.75 else .050 if y > 1.55 else .080
                return .070 if y < -.75 else .110
            fine, after = split(m, plain, before, most)
            fine, after, twin = list(fine), list(after), {}                       # and the bonnet's other side, which nobody saw until now

            def under(i):
                if i not in twin:
                    twin[i] = m.under(i)
                return twin[i]
            for k in range(0, len(fine), 3):
                a, b, c = fine[k:k + 3]
                if not (m.lid[a] and m.lid[b] and m.lid[c]):
                    continue
                p, q, r = (np.array(m.at[i]) for i in (a, b, c))
                up = np.cross(q - p, r - p)
                if up[2] > .6 * np.linalg.norm(up):
                    fine.extend((under(a), under(c), under(b)))
                    after.append(after[k // 3])
        if gives:
            for i in set(fine):
                p = m.at[i]
                if not own:
                    m.soft[i] = 1 if label != 'Cabin' else 4 if lines(p) else 0
                elif m.lid[i] or wreck and node == 'bonnet':
                    m.soft[i] = 2
                elif node == 'inside':
                    m.soft[i] = 3
                elif wreck and node.startswith('bay') or label == 'Underbody':
                    m.soft[i] = 4
                else:
                    m.soft[i] = 5 if node == 'outside' and label in BUMPER and p[2] < .578 and abs(p[1]) > 1.8 else 1
        jobs.append((part, plain, before, fine, after, skin))

    def group(t, part):
        if wreck:
            return nodes.index(part['node'])
        s = swap(np.mean([m.at[i] for i in t], 0), part['mat']) if part['node'] == 'outside' else None
        return 0 if s is None else s + 1

    # Each part of the skin twice: 1...3 as it was, 4...6 finer. What is in no part has number 0 and is always there.
    lists = {}
    for at, (part, plain, before, fine, after, skin) in enumerate(jobs):
        glass = int(m.obj['mats'][part['mat']]['kind'] == 'glass')
        for tri, zones, base in ((plain, before, 1), (fine, after, 4)) if skin else ((fine, before, None),):
            for k in range(0, len(tri), 3):
                t = tri[k:k + 3]
                key = (glass, group(t, part), 0 if base is None else base + zones[k // 3])
                lists.setdefault(key, []).extend((at, i) for i in t)

    # The pack's points come first, one for each material that uses it.
    old, new, soft, number, shades, wear = bytearray(), [], bytearray(), {}, {}, {}
    wide, high, _ = struct.unpack_from('<3I', light)
    for corners in lists.values():
        for at, i in corners:
            if (at, i) in number or m.parents[i] is not None:
                continue
            part = jobs[at][0]
            node = part['node']
            if wreck:
                joint = BLOCKS.index(node) + 1 if node in BLOCKS else 0
            elif node in ('window.fl', 'window.fr'):
                joint = 13 if node == 'window.fl' else 20
            elif node in BOLTED:
                joint = 23 + BOLTED.index(node)
            else:
                joint = cars.JOINTS.index(node) if node in cars.JOINTS else 0
            if at not in shades:
                own = m.indices[part['first']:part['first'] + part['count']].tolist()
                shades[at] = cars.shades(m.raw, own, light, wide, high,
                                         cars.signs(m.raw, m.obj) if part['mat'] in cars.PAINTED and not wreck else None)
                wear[at] = cars.worn_at(m.raw, own, name)
            number[at, i] = len(old) // 48
            old.extend(record(m, i, part, m.obj['mats'][part['mat']], joint, textures, shades[at][i], wear[at][i], wreck))

    def place(at, i):
        """The others are found again from the two they lie between, which always come before them."""
        if (at, i) in number:
            return number[at, i]
        a, b = m.parents[i]
        a, b = place(at, a), place(at, b & ~UNDER) | b & UNDER
        n = number[at, i] = len(old) // 48 + len(new)
        new.append((a, b))
        soft.append(m.soft[i])
        return n
    indices, ranges = [], []
    for key in sorted(lists):
        first = len(indices)
        indices.extend(place(at, i) for at, i in lists[key])
        ranges.append(struct.pack('<4B2I', *key, 0, first, len(indices) - first))
    joints = m.obj['meta']['nodes']
    pivots = [struct.pack('<3f', *joints[n]['pivot']) for n in (BLOCKS if wreck else BOLTED) if n in joints]
    names = [n.encode().ljust(24, b'\0') for n in nodes] if wreck else []
    soft.extend(bytes(-len(soft) % 4))
    head = struct.pack('<4s6I', b'BEN2', len(old) // 48, len(new), len(indices), len(ranges), len(pivots), len(names))
    blob = b''.join((head, *ranges, *pivots, *names, old, np.array(new, '<u4').tobytes(), soft, np.array(indices, '<u4').tobytes()))
    store(f'bent-{name}.bin', blob)
    print(f'{name}: {len(old) // 48:,} -> {len(old) // 48 + len(new):,} points, '
          f'{len(indices) // 3:,} triangles in {len(ranges)} runs, {len(blob) / 1e6:.1f} MB')


def store(name, blob):
    (TMP / name).write_bytes(blob)
    (TMP / name).replace(OUT / name)


def scuffs():
    """What scraped paint looks like close up: grain, hair scratches that run along it, and clouds of where it was touched."""
    n, seed = 512, 5

    def r():
        nonlocal seed
        seed = (seed * 6364136223846793005 + 1442695040888963407) & 0xffffffffffffffff
        return (seed >> 40) / (1 << 24)

    def cloud(w, h):
        g = np.array([r() for _ in range(w * h)]).reshape(h, w)
        x, y = np.arange(n) / n * w, np.arange(n) / n * h
        a, b = x.astype(int), y.astype(int)
        u, v = x - a, y - b
        s, t = u * u * (3 - 2 * u), (v * v * (3 - 2 * v))[:, None]

        def at(p, q):
            return g[(b + q) % h][:, (a + p) % w]
        return (at(0, 0) * (1 - s) + at(1, 0) * s) * (1 - t) + (at(0, 1) * (1 - s) + at(1, 1) * s) * t
    a, b, c, d, e = (cloud(*size) for size in ((180, 60), (60, 20), (9, 26), (5, 13), (23, 70)))
    hair = np.zeros((n, n))
    for _ in range(900):
        x, y = r() * n, r() * n
        long = 20 + 260 * r() * r()
        slope = (r() - .5) * .06
        bright, whole = .35 + .65 * r(), long
        while long > 0:
            i, j = int(y) % n, int(x) % n
            hair[i, j] = max(hair[i, j], bright * min(1, min(long, whole - long) / 14 + .15))
            x, y, long = (x + 1) % n, (y + slope) % n, long - 1
            if r() < .01:
                slope += (r() - .5) * .04
    now = np.full((n, n, 4), 255, np.uint8)
    now[..., 0], now[..., 1], now[..., 2] = 255 * (a * .6 + b * .4), 255 * np.minimum(1, hair), 255 * (c * .3 + d * .4 + e * .3)
    out = [struct.pack('<3I', n, n, n.bit_length()), now.tobytes()]
    while len(now) > 1:
        now = (now.astype(int).reshape(len(now) // 2, 2, -1, 2, 4).sum((1, 3)) // 4).astype(np.uint8)
        out.append(now.tobytes())
    return b''.join(out)


def art():
    plan = [(CITY / 'things/haldenbay/light.ktx', 'haldenbay', 1024, 1, 'linear'),
            (CITY / 'things/haldenbay/vary.ktx', 'haldenbay-worn', 512, 1, 'linear'),
            (CITY / 'pictures/windscreen_crack.ktx', 'windscreen_crack', 2048, 7, 'wide'),
            (CITY / 'pictures/side_crumbs.ktx', 'side_crumbs', 1024, 7, 'wide'),
            (CITY / 'materials/wreck-c.ktx', 'wreck-c', 1024, 10, 'linear'),
            (CITY / 'materials/wreck-s.ktx', 'wreck-s', 1024, 10, 'linear')]
    (TMP / 'bent.tsv').write_text(''.join(f'{src}\t{TMP / name}.tex\t{side}\t{levels}\t{mode}\n' for src, name, side, levels, mode in plan))
    tool, source = cars.BUILD / 'cook_vehicle_textures', cars.ROOT / 'tools/cook_vehicle_textures.swift'
    if not tool.exists() or tool.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(['swiftc', '-module-cache-path', cars.BUILD / 'vmodules', source, '-o', tool], check=True)
    subprocess.run([tool, TMP / 'bent.tsv'], check=True)
    blobs = [(TMP / 'windscreen_crack.tex').read_bytes(), (TMP / 'side_crumbs.tex').read_bytes(), scuffs()]
    for name in ('wreck-c', 'wreck-s'):                                          # as an array of one, like the cabin's cloths
        plate = (TMP / f'{name}.tex').read_bytes()
        blobs.append(plate[:12] + struct.pack('<I', 1) + plate[12:])
    store('bent-art.bin', b'BEA1' + b''.join(struct.pack('<I', len(b)) + b for b in blobs))


def main():
    art()
    frames = json.loads((CITY / 'frames.json').read_text())
    mats = {Path(q['c']).stem[:-2] for n in cars.NAMES
            for q in json.loads((CITY / 'things' / n / 'room.json').read_text())['mats'].values() if 'c' in q}
    textures = cars.SHEETS + sorted(mats.difference(cars.SHEETS))
    for name in cars.NAMES + ['haldenbay']:
        cook(name, textures, frames.get(name))


if __name__ == '__main__':
    main()
