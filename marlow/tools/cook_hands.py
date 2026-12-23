#!/usr/bin/env python3
"""Pack Jules's arms as Hands.swift reads them: bones, pressed flesh, movements, coat.

Usage: tools/cook_hands.py [/path/to/game3d/packs/city]
The movements are played live by src/hands.inl; nothing is baked into poses here.
"""
from pathlib import Path
import json
import shutil
import struct
import sys

import numpy as np

import cook_characters as cook

ROOT = Path(__file__).resolve().parents[1]
CITY = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'build/input/game3d/packs/city'
HANDS = CITY / 'things/hands_jules'
# The order of src/hands.inl's enum Clip.
CLIPS = ['steer', 'phone_up', 'phone_down', 'phone_hold', 'wide_up', 'wide_down', 'wide_hold',
         'phone_turn', 'phone_unturn', 'cradle_tap', 'window_down', 'door_push', 'handle_pull']


def main():
    rig, read = cook.packed(HANDS / 'hands')
    n = rig['points']
    assert rig['width'] == 41 and len(rig['joints']) == 19 and len(rig['grips']) == 12
    out = bytearray(b'JHD1')
    drawn, faces = read('drawn', 'V16'), read('list', '<u4')
    frames, stuff = read('frames', '41<f4'), read('stuff', 'V28')
    coat, spans = [], []
    order = read('stufflist', '<u4')
    for name in ('sleeve', 'shoulder'):
        first, count = rig['stuff'][name]
        spans.append((len(coat), count))
        coat.extend(order[first:first + count])
    used, coat = np.unique(coat, return_inverse=True)
    clips, kept = [], []
    for name in CLIPS:
        c = next(c for c in rig['clips'] if c['name'] == name)
        clips.append(struct.pack('<8i2f', len(kept) and sum(map(len, kept)), c['count'], c['hands'], c['side'] == 'left',
                                 c['loop'], c['a'], c['b'], c['zoom'] is not None, c['zoom'] or 1, c['out']))
        kept.append(frames[c['first']:c['first'] + c['count'] * c['hands']])
    kept = np.concatenate(kept)
    out += struct.pack('<9I', n, len(drawn), len(faces), len(kept), len(CLIPS), len(used), len(coat), spans[0][1], spans[1][1])
    out += np.array(rig['joints'], '<f4').tobytes() + np.array(rig['axes'], '<f4').tobytes()
    out += np.array(rig['parent'], '<i4').tobytes() + np.array([(r + [0])[:5] for r in rig['rest']], '<f4').tobytes()
    out += np.array(rig['half'], '<f4').tobytes() + np.array(rig['full'], '<f4').tobytes()
    for grip in rig['grips']:
        hold = rig['holds'].get(grip)
        out += np.array(hold['R'] if hold else np.eye(3), '<f4').tobytes()
        out += np.array(hold['at'] if hold else [0, 0, 0], '<f4').tobytes()
    out += np.array([rig['thumbX'], rig['thumbY'], rig['wideY']], '<f4').tobytes()
    r = rig['read']
    out += np.array([*r['from'], *r['to'], *r['turn'], r['zoom']], '<f4').tobytes()
    for block in clips:
        out += block
    raw = (HANDS / 'hands.bin').read_bytes()
    def whole(name):
        a = rig['arrays'][name]
        return raw[a['at']:a['at'] + a['bytes']]
    out += whole('base') + whole('fix') + whole('left') + whole('drawn') + whole('list')
    out += kept.tobytes() + whole('thumb') + whole('thumb2')
    out += stuff[used].tobytes() + coat.astype('<u4').tobytes()
    scratch = cook.CACHE / 'jules_hands.tmp'
    cook.CACHE.mkdir(parents=True, exist_ok=True)
    scratch.write_bytes(out)
    scratch.replace(ROOT / 'build/content/jules_hands.bin')
    print(f'jules_hands.bin: {len(out):,} bytes, {n:,} points, {len(kept):,} frames')

    # Colour, relief of the open and the bent hand, and roughness/creases/stretch/nails.
    for name, stem, size in [('hand-c', 'color', 2048), ('hand-s', 'shape', 2048), ('hand-m', 'more', 1024)]:
        cook.maps(f'jules_{name}', [HANDS / stem], size, single=True, srgb=name == 'hand-c')
        ktx = (HANDS / f'{stem}.ktx').read_bytes()
        h = struct.unpack_from('<13I', ktx, 12)
        kind, width, height, levels, skip = h[4], h[6], h[7], h[11], h[12]
        assert kind in (0x93b0, 0x93d0) and width == height
        blocks, at = bytearray(struct.pack('<4I', width, height, levels, kind)), 64 + skip
        for level in range(levels):
            size_, = struct.unpack_from('<I', ktx, at)
            blocks += ktx[at + 4:at + 4 + size_]
            at += 4 + (size_ + 3) // 4 * 4
        scratch.write_bytes(blocks)
        scratch.replace(ROOT / f'build/content/actor_jules_{name}.astc')


main()
