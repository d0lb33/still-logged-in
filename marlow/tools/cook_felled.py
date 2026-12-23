"""What the street's posts leave behind when a car brings them down, for the C++ blocks.

posts.bin says where each post of uproot.json stands in the index list of its
t_<tile>.bin, as runs: the renderer leaves those out and draws the post itself.
Behind them, where every street lamp burns and which way it points, and how
light each corner in those runs has stayed (red of the block's a_<tile>.tex).
wreck.bin holds the broken ends of the posts (things/stubs) and what falls off a
car (things/debris). wreck-*.tex are their materials, spill.astc and spill.tex
the pictures of crumbs, coolant and broken paving.
Run after cook_city.py. The posts keep the order of uproot.json.
"""
from pathlib import Path
import json
import struct
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cook_city import BUILD, CONTENT, DEFAULT, MARLOW, PART, STEP, VTX, batches, load_mesh, plan
import originals

city = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
posts = json.loads((city/'uproot.json').read_bytes())
listed = np.fromfile(city/'uproot.bin', '<u4')
info = json.loads((city/'city.json').read_bytes())


class put:
    """A file of the content, whole or not at all: a game may be reading the old one."""
    def __init__(self, name):
        self.to = CONTENT/name
        self.new = CONTENT/(name+'.new')

    def __enter__(self):
        self.f = self.new.open('wb')
        return self.f

    def __exit__(self, wrong, *_):
        self.f.close()
        self.new.unlink() if wrong else self.new.replace(self.to)


def places(tile):
    """Which draw each triangle of the pack went to in cook_city.py, and where in it."""
    room = json.loads((city/'tiles'/tile/'room.json').read_bytes())
    total = sum(p['count'] for p in room['parts'])//3
    draw, at = np.zeros(total, '<u4'), np.zeros(total, '<u4')
    offset, sizes = 0, []
    for n, (_, _, group) in enumerate(batches(room)):
        group = [room['parts'][i] for i in group]
        sizes.append(sum(p['count'] for p in group))
        for p in group:
            a, k = p['first']//3, p['count']//3
            draw[a:a+k] = n
            at[a:a+k] = offset//3+np.arange(k)
            offset += p['count']
    mesh = (CONTENT/f't_{tile}.bin').read_bytes()
    nv, ni, count = struct.unpack_from('<3I', mesh)
    step = PART.size+24
    if [struct.unpack_from('<I', mesh, 12+step*k+4)[0] for k in range(count)] != sizes:
        raise ValueError(f'{tile}: t_{tile}.bin was not made from this room.json')
    # The same corners in both lists, or the numbers mean nothing.
    new = np.frombuffer(mesh, '<u4', ni, 12+step*count+28*nv).reshape(-1, 3)
    _, old = load_mesh(city/'tiles'/tile/'room.mesh', VTX)
    if not np.array_equal(new[at], old.reshape(-1, 3)):
        raise ValueError(f'{tile}: the triangles of t_{tile}.bin stand elsewhere')
    size, _, levels = struct.unpack('<3I', (CONTENT/f'a_{tile}.tex').open('rb').read(12))
    if levels >> 20 != 1 << 4:
        raise ValueError(f'a_{tile}.tex is not a picture of age')
    age = np.fromfile(CONTENT/f'a_{tile}.tex', 'u1', size*size*2, offset=12).reshape(size, size, 2)[..., 0]
    points = np.frombuffer(mesh, VTX, nv, 12+step*count)['lm'][new.ravel()].astype('u4')
    return draw, at, age[points[:, 1]*size >> 16, points[:, 0]*size >> 16]


def uprooted():
    known, runs, records, years = {}, [], [], []
    for p in posts:
        tile = p['block']
        if tile not in known:
            known[tile] = places(tile)
        draw, at, age = known[tile]
        t = np.sort(at[listed[p['first']:p['first']+p['count']]])
        d = np.empty(len(draw), '<u4')
        d[at] = draw                             # by its new place
        cuts = np.flatnonzero((np.diff(t) != 1) | (np.diff(d[t]) != 0))+1
        first = len(runs)
        for part in np.split(t, cuts):
            runs.append((d[part[0]], part[0]*3, len(part)*3, sum(map(len, years))))
            years.append(age[part[0]*3:(part[-1]+1)*3])
        records.append(struct.pack('<4i', info['tiles'].index(tile), first, len(runs)-first, len(t)*3))
    lamps = []
    for p in info['posts']:
        a, tall = np.radians(p['yaw']), p['kind'] != 'old'
        f = np.array([np.sin(a), -np.cos(a), 0])
        at = np.array(p['at'])+(f*1.7+[0, 0, 7.35] if tall else [0, 0, 3.45])
        way = np.array([f[0]*.9, f[1]*.9, -7.35])
        lamps.append([*at, float(tall), *(way/np.linalg.norm(way)), p['at'][2]])
    with put('posts.bin') as f:
        f.write(struct.pack('<4s3I', b'PST2', len(posts), len(runs), len(lamps)))
        f.write(b''.join(records)+np.array(runs, '<u4').tobytes()+np.array(lamps, '<f4').tobytes()+np.concatenate(years).tobytes())
    print(f'{len(posts)} posts in {len(runs)} runs, {len(lamps)} lamps')


def leaves(v, ix, room, order, mats, nodes, pieces, first, base):
    """Off a bush: three greens and a brown one, in the paint of a flake but dull. Shards.swift."""
    flake = next(p for p in room['parts'] if p.get('node') == 'deb.paint1')
    like = v[ix[flake['first']]]
    head = mats[order[flake['mat']]][:8]
    corners = []
    greens = [(.030, .052, .014), (.048, .066, .020), (.020, .036, .012), (.085, .050, .020)]
    for i, (a, k) in enumerate(zip((.034, .026, .040, .030), (.40, .50, .32, .45))):
        b, up = a*k, a*.35
        e = np.array([(-a, 0, up), (-a*.1, b, .2*up), (-a*.1, -b, .2*up), (-a*.1, 0, 0), (a, 0, up*.8)], 'f')
        n = e*[-4, 6, 0]+[0, 0, 1]
        n /= np.linalg.norm(n, axis=1)[:, None]
        t = np.array([(0, 3, 1), (0, 2, 3), (3, 4, 1), (3, 2, 4)])
        nodes.append(struct.pack('<24s2I', f'leaf{i}'.encode(), len(pieces), 1))
        pieces.append((len(mats), first+len(corners), len(t)*6))
        mats.append(head+struct.pack('<12f', *greens[i], 0, .55, .55, 0, 1, 0, 0, 0, 0))
        for side in (1, -1):
            p = np.repeat(like, len(e))
            p['xyz'] = e
            p['normal'][:, :3] = np.rint(n*side*127)
            corners += list((t[:, ::side]+base+len(v)).ravel())
            v = np.concatenate([v, p])
    return v, corners


def wreckage(ids):
    own = {'materials/wreck-c.ktx': -1, 'materials/wreck-s.ktx': -2, 'materials/halden_sheet-c.ktx': -3}
    sheets = []
    for i, name in enumerate(['stubs', 'debris']):
        for j, k in enumerate(['light', 'vary']):
            sheets.append((city/'things'/name/f'{k}.ktx', STEP/f'thing-{name}-{k}.tex', 1024, 'material'))
    sheets += [(city/'materials/wreck-c.ktx', CONTENT/'wreck-c.tex', 1024, 'material'),
               (city/'materials/wreck-s.ktx', CONTENT/'wreck-s.tex', 512, 'material'),
               (city/'materials/halden_sheet-c.ktx', STEP/'halden.tex', 1024, 'material')]
    sheets += [(city/f'pictures/{n}.ktx', STEP/f'spill-{n}.tex', 1024, 'material') for n in ('crumbs', 'coolant', 'paving')]
    jobs = STEP/'felled.tsv'
    jobs.write_text(''.join('\t'.join(map(str, j))+'\n' for j in sheets))
    source, tool = MARLOW/'tools/cook_city.swift', BUILD/'cook_city'
    if not tool.is_file() or source.stat().st_mtime > tool.stat().st_mtime:
        subprocess.run(['swiftc', '-module-cache-path', BUILD/'swift-modules', source, '-o', tool], check=True)
    subprocess.run([tool, jobs], check=True)
    originals.keep({f'wreck-{k}.tex': city/f'materials/wreck-{k}.ktx' for k in 'cs'})

    def picture(path):
        raw = path.read_bytes()
        w, h, levels = struct.unpack_from('<3I', raw)
        return np.frombuffer(raw, 'u1', w*h*4, 12).reshape(h, w, 4)

    mats, nodes, pieces, verts, index = [], [], [], [], []
    base = 0
    for name in ('stubs', 'debris'):
        room = json.loads((city/'things'/name/'room.json').read_bytes())
        v, ix = load_mesh(city/'things'/name/'room.mesh', VTX)
        v = v.copy()
        # How open each point lies and how old it looks go with the point: the
        # pictures of these small things say little more.
        light, vary = (picture(STEP/f'thing-{name}-{k}.tex').astype('f')/255 for k in ('light', 'vary'))

        def look(p, uv):
            h, w = p.shape[:2]
            q = np.clip(uv*[w, h]-.5, 0, [w-1.001, h-1.001])
            a = q.astype(int)
            f = q-a
            x, y = a.T
            fx, fy = f[:, :1], f[:, 1:]
            return (p[y, x]*(1-fx)+p[y, x+1]*fx)*(1-fy)+(p[y+1, x]*(1-fx)+p[y+1, x+1]*fx)*fy
        lm = np.stack([v['lm'][:, 0], 65535-v['lm'][:, 1].astype('i4')], 1)/65535.     # rows run from the top
        openly, age = look(light, lm)[:, 1], look(vary, lm)
        v['lm'][:, 0] = np.rint(openly*65535)
        v['lm'][:, 1] = np.rint(age[:, 0]*65535)
        v['normal'][:, 3] = np.rint(age[:, 1]*127)
        first = len(mats)
        order = {}
        for key, m in room['mats'].items():
            order[key] = first+len(order)
            shape = m.get('s')
            kind = {'solid': 0, 'cut': 1, 'glow': 3, 'glass': 5}[m['kind']]
            rough = m.get('rough', [.5, .5])
            mats.append(struct.pack('<2i12f', *(own.get(m.get(k), ids.get(m.get(k), 0)) for k in ('c', 's')),
                        *m.get('color', [1, 1, 1]), kind, *rough, m.get('metal', 0), m.get('normal', 1),
                        0, float(bool(m.get('metalmap')) and shape is not None), m.get('coat', 0), m.get('dirt', 0)))
        names = list(room['meta']['nodes'])
        for n in names:
            start = len(pieces)
            for p in room['parts']:
                if p.get('node') != n:
                    continue
                corners = ix[p['first']:p['first']+p['count']]
                if p['mat'] == 'Halden pictures':
                    q = np.unique(corners)
                    v['uv'][q] = (v['uv'][q]-[0, .84375])/[.3125, .15625]
                pieces.append((order[p['mat']], len(index), p['count']))
                index.extend(corners+base)
            if len(pieces) > start:
                nodes.append(struct.pack('<24s2I', n.encode(), start, len(pieces)-start))
        v['uv'][:, 1] = 1-v['uv'][:, 1]
        if name == 'debris':
            v, corners = leaves(v, ix, room, order, mats, nodes, pieces, len(index), base)
            index.extend(corners)
        verts.append(v)
        base += len(v)
    v = np.concatenate(verts)
    with put('wreck.bin') as f:
        f.write(struct.pack('<4s5I', b'WRK1', len(mats), len(nodes), len(pieces), len(v), len(index)))
        f.write(b''.join(mats)+b''.join(nodes)+np.array(pieces, '<u4').tobytes()+v.tobytes()+np.array(index, '<u4').tobytes())

    def levels(top):
        out = [top]
        while out[-1].shape[0] > 1 or out[-1].shape[1] > 1:
            p = out[-1].astype('f')
            p = p.reshape(max(1, p.shape[0]//2), -1, *p.shape[1:]).mean(1) if p.shape[0] > 1 else p
            p = p.reshape(p.shape[0], max(1, p.shape[1]//2), -1, 4).mean(2) if p.shape[1] > 1 else p
            out.append(np.rint(p).astype('u1'))
        return out
    # The number plate, out of the car's sheet of pictures.
    sheet = picture(STEP/'halden.tex')
    plate = sheet[:160, :320]
    from PIL import Image
    plate = levels(np.asarray(Image.fromarray(plate).resize((256, 128), Image.LANCZOS)))
    with put('wreck-p.tex') as f:
        f.write(struct.pack('<3I', 256, 128, len(plate))+b''.join(p.tobytes() for p in plate))

    # Crumbs, coolant, paving: three layers. The blocks of the pack as they are
    # where the machine reads them, plain ones elsewhere.
    raw = [(city/f'pictures/{n}.ktx').read_bytes() for n in ('crumbs', 'coolant', 'paving')]
    packed, plain = [], [picture(STEP/f'spill-{n}.tex') for n in ('crumbs', 'coolant', 'paving')]
    for r in raw:
        head = struct.unpack_from('<13I', r, 12)
        if head[4] != 37812 or head[6:8] != (1024, 1024) or head[11] != 7:
            raise ValueError('The pictures of the road are no longer 1024 wide in blocks of 6')
        at, mine = 64+head[12], []
        for _ in range(7):
            size = struct.unpack_from('<I', r, at)[0]
            mine.append(r[at+4:at+4+size])
            at += 4+(size+3)//4*4
        packed.append(mine)
    with put('spill.astc') as f:
        f.write(struct.pack('<4I', 1024, 1024, 7, 3)+b''.join(p[k] for k in range(7) for p in packed))
    plain = [levels(p)[:7] for p in plain]
    with put('spill.bin') as f:
        f.write(struct.pack('<4I', 1024, 1024, 7, 3)+b''.join(p[k].tobytes() for k in range(7) for p in plain))
    print(f'wreck.bin: {len(nodes)} pieces, {len(v)} points, {len(index)//3} triangles')


if __name__ == '__main__':
    uprooted()
    wreckage(plan(city)[1])
