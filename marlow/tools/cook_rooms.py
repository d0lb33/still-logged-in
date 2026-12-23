"""Translate the baked Marlow interiors into portable geometry and RGBA8 textures.

Run after compiling cook_city.swift. Preserve the native pack's 28-byte vertices,
triangle lists, probe volumes and signed-distance walking fields without resampling.
"""
from pathlib import Path
import json
import struct
import subprocess
import sys

from cook_room_astc import generate
from room_chunks import CHUNK, validate_chunks

ROOT = Path(__file__).resolve().parents[1]
PACK = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parents[1] / "Still Logged In/game3d/packs/marlow"
OUT = ROOT / 'build/content'
TMP = ROOT / 'build/rooms'
OUT.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)
# Keep room geometry and the portable RGBA fallback inside the 2 GiB APK
# limit together with the cast, audio and streets. The Apple pack is separate.
ROOM_BUDGET = 382 * 1024**2
CHUNK_LIMIT = 48 * 1024**2
jobs = {}
names = ['lobby', 'upstairs']


def texture(path, limit=512, mode='material'):
    if not path:
        return 0
    source = PACK / path
    if not source.is_file():
        raise FileNotFoundError(source)
    if source not in jobs:
        index = len(jobs) + 1
        jobs[source] = (index, TMP / f'map_{index}.tex', limit, mode)
    return jobs[source][0]


def material(name, mat):
    # Readable clues need more detail than repeating wood, metal and plaster.
    c = mat.get('c', '')
    label = Path(c).name.startswith(('fire_', 'sign_', 'upstairs_'))
    diffuse = texture(c, 2048 if label else 512)
    shape = texture(mat.get('s'), 512)
    kind = ['solid', 'cut', 'glass', 'glow'].index(mat['kind'])
    power, layer = mat.get('emit') or [0, '']
    # Below zero: it burns with the house lights only.
    emit = {'booth': power, 'lit': -power}.get(layer, 0)
    if kind == 3:
        emit = {'night': 1., 'booth': 1., 'lit': -1.}.get(mat['layer'], 0.)
    if name == 'Phone screen':
        kind = 4
    if name == 'Television':
        emit = 0 # off tonight
    # Glass has dirt and rain on its far side where the rest have varnish and nap.
    top = (mat.get('dirt') or 0, float(mat.get('rain') is True)) if kind == 2 else (mat.get('coat', 0), mat.get('sheen', 0))
    return struct.pack('<II12f', diffuse, shape, *mat['color'], kind,
                       *mat.get('rough', [.5, .5]), mat.get('metal', 0), mat.get('normal', 1),
                       *top, mat.get('metalmap', 0), emit)


def room(place):
    base = Path('rooms') / place
    src = PACK / base
    data = json.loads((src / 'room.json').read_text())
    meta = data['meta']
    probes = meta['probes']
    assert len(probes) == 4
    # Night, booth and vary maps are native 2048. For the 4096 lit maps use
    # the matching 2048 mip. Direction maps are already native at 1024.
    images = [texture(base / 'light-night.ktx', 2048, 'light'),
              texture(base / 'way-night.ktx', 1024),
              texture(base / 'light-lit.ktx', 2048, 'light'),
              texture(base / 'light-booth.ktx', 2048, 'light') if place == 'lobby' else 0]
    images.extend(texture(base / f'probe-{i}-night.ktx', 1024, 'radiance') for i in range(4))
    mats, parts, nav, doors = data['mats'], data['parts'], data['nav'], meta['doors']
    uses = list(meta['uses'])
    for d in doors:
        name=d['name'].split('.')[0].replace('office_', '')
        if name in ('front0','front2','manager','cash'):
            x,y,z=d['hinge']
            a,b=d['width']
            uses.append(dict(id='door.'+name,center=[x+.5*a,y+.5*b,z+1.1],reach=1.7))
    mesh = (src / 'room.mesh').read_bytes()
    nv, ni = struct.unpack_from('<2I', mesh)
    assert len(mesh) == 8 + nv * 28 + ni * 4
    walk = (src / 'nav.bin').read_bytes()
    out = bytearray(struct.pack('<4s16I', b'MRM2', *images, nv, ni, len(mats), len(parts),
                                len(doors), len(uses), len(nav), len(walk)))
    for p in probes:
        out += struct.pack('<9f', *p['at'], *p['lo'], *p['hi'])
    for name, mat in mats.items():
        out += material(name, mat)
    door_indices = {d['name']: i+1 for i, d in enumerate(doors)}
    for p in parts:
        assert p['first'] + p['count'] <= ni
        out += struct.pack('<4I6f', p['first'], p['count'], list(mats).index(p['mat']),
                           {'booth.phone':255, 'booth.loupe':254, 'booth.recorder':253}.get(p['node'], door_indices.get(p['node'], 0)),
                           *p['lo'], *p['hi'])
    for d in doors:
        out += struct.pack('<24s6f', d['name'].encode(), *d['hinge'], *d['width'], d['open'])
    for u in uses:
        out += struct.pack('<24s7f', u['id'].encode(), *u['center'], u['reach'], *u.get('size',[0,0,0]))
    for sheet in nav:
        assert sheet['at'] + sheet['w'] * sheet['h'] <= len(walk)
        out += struct.pack('<3I7f', sheet['w'], sheet['h'], sheet['at'], sheet['x'], sheet['y'],
                           sheet['cell'], sheet['reach'], *sheet['plane'])
    out += mesh[8:]
    out += walk
    (TMP / f'room_{place}.bin').write_bytes(out)
    print(f'{place}: {nv:,} vertices, {ni // 3:,} triangles, {len(nav)} navigation fields')


for name in names:
    room(name)
plan = TMP / 'materials.tsv'
plan.write_text(''.join(f'{path}\t{file}\t{edge}\t{mode}\n'
                        for path, (_, file, edge, mode) in jobs.items()))
decoder = ROOT / 'build/cook_city'
if not decoder.is_file():
    subprocess.run(['swiftc', '-O', ROOT / 'tools/cook_city.swift', '-o', decoder], check=True)
subprocess.run([decoder, plan], check=True)
# Keep whole textures in map ID order without buffering all chunks in RAM.
chunks = [[]]
size = CHUNK.size
for _, file, _, _ in jobs.values():
    length = file.stat().st_size
    if CHUNK.size + length > CHUNK_LIMIT:
        raise ValueError(f'Room texture exceeds chunk limit: {file}')
    if size + length > CHUNK_LIMIT:
        chunks.append([])
        size = CHUNK.size
    chunks[-1].append(file)
    size += length

scenes = [TMP / f'room_{place}.bin' for place in names]
maps = [TMP / f'room_maps{i}.bin' for i in range(len(chunks))]
total = sum(path.stat().st_size for path in scenes) + len(chunks) * CHUNK.size
total += sum(file.stat().st_size for chunk in chunks for file in chunk)
if total > ROOM_BUDGET:
    raise ValueError(f'Rooms need {total:,} bytes, exceeding the {ROOM_BUDGET:,}-byte Android budget')
for dest, chunk in zip(maps, chunks):
    with dest.open('wb') as output:
        output.write(CHUNK.pack(b'MTX1', len(chunks), len(jobs)))
        for file in chunk:
            output.write(file.read_bytes())
    print(f'{dest.name}: {dest.stat().st_size / 1024**2:.1f} MiB')
validate_chunks(maps)
print(f'{len(jobs)} interior textures, {total:,} bytes including scenes')

generate(jobs, PACK, OUT)

# Publish only complete cooks. Replacing the files also keeps any hard-linked
# mobile staging directory intact until the next mobile staging pass.
for path in maps + scenes:
    path.replace(OUT / path.name)
