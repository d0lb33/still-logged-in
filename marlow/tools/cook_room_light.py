#!/usr/bin/env python3
"""What the rooms' reflection pictures throw on a hand held up in them.

Usage: tools/cook_room_light.py [/path/to/game3d/packs/marlow]
Offline handSeek (Hands.metal): the strongest light of each picture, the strongest
from the side that is seen, and what is left as nine harmonics of irradiance.
Needs build/cook_city, as cook_rooms.py does. Writes build/content/room_light.dat.
"""
from pathlib import Path
import json
import struct
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PACK = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parents[1] / 'Still Logged In/game3d/packs/marlow'
TMP = ROOT / 'build/rooms/light'
TMP.mkdir(parents=True, exist_ok=True)
Y = np.array([.3, .6, .1])


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / max(1e-9, np.linalg.norm(v))


def basis(d):
    x, y, z = d.T
    return np.stack([np.full(len(d), .282095), .488603 * y, .488603 * z, .488603 * x, 1.092548 * x * y,
                     1.092548 * y * z, .315392 * (3 * z * z - 1), 1.092548 * x * z, .546274 * (x * x - y * y)])


plan, plates = [], []
for room in ('lobby', 'upstairs'):
    meta = json.loads((PACK / 'rooms' / room / 'room.json').read_text())['meta']
    for i, probe in enumerate(meta['probes']):
        plate = TMP / f'{room}{i}.tex'
        plan.append(f'{PACK}/rooms/{room}/probe-{i}-night.ktx\t{plate}\t256\tradiance\n')
        plates.append((plate, probe))
(TMP / 'plan.tsv').write_text(''.join(plan))
subprocess.run([ROOT / 'build/cook_city', TMP / 'plan.tsv'], check=True)

out = bytearray(b'RML1' + struct.pack('<I', len(plates)))
for plate, probe in plates:
    raw = plate.read_bytes()
    w, h = struct.unpack_from('<2I', raw)
    skip = len(raw) - sum(4 * max(1, w >> i) * max(1, h >> i) for i in range(w.bit_length()))
    if skip not in (8, 12, 16):
        skip = 12
    pixels = np.frombuffer(raw, np.uint8, w * h * 4, skip).reshape(h, w, 4)[..., :3] / 255.
    light = (np.exp2(pixels * 16) - 1) / 256
    u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
    a, lat = (u - .5) * 2 * np.pi, (.5 - v) * np.pi
    way = np.stack([np.sin(a) * np.cos(lat), np.cos(a) * np.cos(lat), np.sin(lat)], -1).reshape(-1, 3)
    solid = (np.cos(lat) * 2 * np.pi * np.pi / (w * h)).reshape(-1, 1)
    e = light.reshape(-1, 3)
    n = 64
    z = 1 - (2 * np.arange(n) + 1.) / n
    t = np.arange(n) * 2.3999632
    d = np.stack([np.sqrt(1 - z * z) * np.cos(t), np.sqrt(1 - z * z) * np.sin(t), z], 1)
    near = np.exp((d @ way.T - 1) * 40) * solid.T
    c = near @ e / near.sum(1, keepdims=True)
    mean = c.mean(0)
    # The hand is seen from anywhere: the side light keeps clear of the first
    # one only, and shaders weigh it by which way the hand faces.
    k = np.argmax((c @ Y) @ smooth(.76, .94, d @ d.T))
    more = np.maximum(c - mean, 0) * smooth(.76, .93, d @ d[k])[:, None]
    first, one = unit((d * (more @ Y)[:, None]).sum(0)), more.sum(0) * 4 / n
    open_ = d @ first <= .5
    k = np.argmax(np.where(open_, (c @ Y) @ smooth(.76, .94, d @ d.T), -1))
    more = np.maximum(c - mean * .15, 0) * (smooth(.5, .9, d @ d[k]) * smooth(.85, .5, d @ first))[:, None]
    second, two = unit((d * (more @ Y)[:, None]).sum(0)), more.sum(0) * 4 / n
    # Radiance to nine lobes, scaled as characters.cpp's project() scales a lamp.
    b = basis(way)
    s = (b * solid.T) @ e * np.array([1] + [.98] * 3 + [.945] * 5)[:, None]
    lobe = basis(np.stack([first, second])) * np.pi * np.array([1] + [.98] * 3 + [.945] * 5)[:, None]
    s -= .55 * (lobe[:, :1] * one + lobe[:, 1:] * two)
    s[0] = np.maximum(s[0], .25 * (b[0] @ (e * solid)))
    out += struct.pack('<9f', *probe['at'], *probe['lo'], *probe['hi'])
    out += np.concatenate([first, one, second, two]).astype('<f4').tobytes() + s.astype('<f4').tobytes()
    print(plate.stem, 'mean', np.round(s[0] * .282095, 3), 'key', np.round(first, 2), np.round(one, 3), 'side', np.round(second, 2), np.round(two, 3))
scratch = TMP / 'room_light.tmp'
scratch.write_bytes(out)
scratch.replace(ROOT / 'build/content/room_light.dat')
