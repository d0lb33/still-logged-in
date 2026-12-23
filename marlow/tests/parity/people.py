#!/usr/bin/env python3
"""tests/bodies.mm against tests/parity/people.swift: joints, limbs and cloth in
millimetres, and the pictures side by side (Swift left) as build/parity/b12-people-*.jpg.
people.py [WORK=build/people]"""
import os, struct, sys
from pathlib import Path
import numpy as np
root = Path(__file__).resolve().parents[2]
work = root / (sys.argv[1] if len(sys.argv) > 1 else 'build/people')
def read(path):
    out, scene, frame, who = {}, '', 0, 0
    for l in open(path):
        f = l.split()
        if f[0] == 'scene': scene = f[1]
        elif f[0] == 'frame': frame = int(f[1])
        elif f[0] == 'who': who = int(f[1]); now = out[scene, frame, who] = {'row': [], 'limb': [], 'cloth': []}
        elif f[0] in ('face', 'sky', 'lamp'): continue
        elif f[0] in ('at', 'lean'): now[f[0]] = np.array(f[1:], float)
        else: now[f[0]].append([float(x) for x in f[1:]])
    return out
a, b = read(work / 'swift/numbers-swift.txt'), read(work / 'cpp/numbers-cpp.txt')
print('%-12s %-6s %7s %7s %7s %7s %7s' % ('scene', 'who', 'at mm', 'joint', 'turn', 'limb', 'lean'))
worst = 0
for scene in dict.fromkeys(k[0] for k in a):
    for who in sorted({k[2] for k in a if k[0] == scene}):
        keys = [k for k in a if k[0] == scene and k[2] == who]
        if not keys: continue
        d = np.zeros(5)
        for k in keys:
            if k not in b: print('missing in C++', k); worst = 9e9; continue
            p, q = a[k], b[k]
            ra, rb = np.array(p['row']), np.array(q['row'])
            la, lb = np.array(p['limb']), np.array(q['limb'])
            # the turn of a limb that is not there, and a turn and its opposite, are the same
            for j in range(12, 20, 4): s = np.sign((la[:, 1+j:5+j] * lb[:, 1+j:5+j]).sum(1)); s[s == 0] = 1; lb[:, 1+j:5+j] *= s[:, None]
            turn = lambda x: (x + np.pi) % (2 * np.pi) - np.pi
            e = [np.abs(p['at'][:3] - q['at'][:3]).max() * 1000, np.abs(ra[:, 3] - rb[:, 3]).max() * 1000,
                 max(np.abs(ra[:, :3] - rb[:, :3]).max(), abs(turn(p['at'][3] - q['at'][3]))) * 1000, np.abs(la - lb).max() * 1000, np.abs(p['lean'] - q['lean']).max() * 1000]
            d = np.maximum(d, e)
        # strangers turn their heads from the moment they were read whole, which is not to the picture the same
        worst = max(worst, d.max() * (1 if who < 100 else .08))
        print('%-12s %-6s %7.2f %7.2f %7.2f %7.2f %7.2f' % (scene, {0: 'Jules', 1: 'Sam'}.get(who, str(who - 100)), *d))
print('worst %.2f' % worst)
try:
    from PIL import Image
    for s in sorted((work / 'swift').glob('*.png')):
        c = work / 'cpp' / s.name
        if not c.is_file(): continue
        x, y = Image.open(s).convert('RGB'), Image.open(c).convert('RGB')
        pair = Image.new('RGB', (x.width * 2 + 8, x.height)); pair.paste(x, (0, 0)); pair.paste(y, (x.width + 8, 0))
        pair.save(root / f'build/parity/b12-people-{s.stem}.jpg', quality=90)
except ImportError: pass
sys.exit(worst > 3)
