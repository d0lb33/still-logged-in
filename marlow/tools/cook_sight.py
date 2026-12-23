"""What of each block can be seen from where, for the C++ blocks.

The city pack knows it for its own parts (see.bin, one set of bits per 4 m of
ground). cook_city.py joins those parts into larger batches, so a batch is in
sight when any of its members is. Run after cook_city.py. Writes s_<tile>.bin.
"""
from pathlib import Path
import json
import struct
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cook_city import CONTENT, DEFAULT, KINDS, PART

city = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
total = 0
for tile in json.loads((city/'city.json').read_bytes())['tiles']:
    folder = city/'tiles'/tile
    room = json.loads((folder/'room.json').read_bytes())
    # The same grouping as make_near().
    groups = {}
    for i, p in enumerate(room['parts']):
        reach = p.get('reach', 0)
        band = 0 if reach == 0 else 45 if reach <= 45 else 90 if reach <= 90 else 200 if reach <= 200 else reach
        cluster = (tuple(int((a+b)//68) for a, b in zip(p['lo'][:2], p['hi'][:2]))
                   if band or p['count'] >= 480 else (0, 0))
        groups.setdefault((KINDS.index(room['mats'][p['mat']]['kind']), p['mat'], band, cluster), []).append(i)
    batches = [g for _, g in sorted(groups.items())]
    mesh = (CONTENT/f't_{tile}.bin').read_bytes()
    count = struct.unpack_from('<I', mesh, 8)[0]
    made = [PART.size+24, count]          # each batch is followed by its bounds
    sizes = [struct.unpack_from('<I', mesh, 12+made[0]*k+4)[0] for k in range(count)]
    if sizes != [sum(room['parts'][i]['count'] for i in g) for g in batches]:
        raise ValueError(f'{tile}: t_{tile}.bin was not made from this room.json')

    raw = np.frombuffer((folder/'see.bin').read_bytes(), '<u4')
    parts, triangles, w, h = (int(v) for v in raw[:4])
    if parts != len(room['parts']) or triangles != sum(p['count'] for p in room['parts'])//3:
        raise ValueError(f'{tile}: see.bin belongs to another mesh')
    place, bits = raw[7:7+w*h], raw[7+w*h:].reshape(-1, (parts+31)//32)
    seen = np.unpackbits(bits.astype('<u4').view('u1').reshape(len(bits), -1), axis=1, bitorder='little')[:, :parts]
    merged = np.stack([seen[:, g].any(1) for g in batches], 1)
    # Joined batches make many sets alike. Keep each once.
    rows, which = np.unique(merged, axis=0, return_inverse=True)
    which = which.reshape(-1)
    spot = np.full(w*h, 0xffff, '<u2')
    known = place != 0xffffffff
    if len(rows) >= 0xffff:
        raise ValueError(f'{tile}: too many sets')
    spot[known] = which[place[known]]
    packed = np.packbits(np.pad(rows, ((0, 0), (0, -count % 8))), axis=1, bitorder='little')
    data = struct.pack('<4I', count, w, h, len(rows)) + raw[4:7].tobytes() + spot.tobytes() + packed.tobytes()
    (CONTENT/f's_{tile}.bin').write_bytes(data)
    total += len(data)
    print(f'{tile:15s} {parts:5d} parts in {count:4d} batches, {len(rows):5d} sets, {merged.mean():.0%} in sight on average')
print(f'{total/1e6:.1f} MB')
