"""Reads each traffic car's model and writes the frame it folds on: rows from bumper to bumper, half widths, heights, roof.
/opt/miniconda3/bin/python3 city/frames.py packs/city/things packs/city/frames.json"""
import json, sys, numpy as np
src, out = sys.argv[1:3]
MASS = dict(sedan=1300, hatch=900, estate=1400, taxi=1600, coupe=1200, pickup=1600, van=1900, bus=10500, lorry=6500, police=1450)
table = {}
for kind, mass in MASS.items():
    d = json.load(open(f'{src}/{kind}/room.json')); b = open(f'{src}/{kind}/room.mesh', 'rb').read()
    nv, idx_n = map(int, np.frombuffer(b, '<u4', 2)); b = b[8:]
    v = np.frombuffer(b, np.uint8, nv * 28).reshape(nv, 28)[:, :12].copy().view('<f4'); ix = np.frombuffer(b, '<u4', idx_n, nv * 28)
    def samples(names):                         # points spread evenly over the triangles, so that long ones count
        t = np.concatenate([ix[p['first']:p['first'] + p['count']] for p in d['parts'] if p['node'] == '' and p['mat'] in names]).reshape(-1, 3)
        T = v[t]; area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
        k = np.random.default_rng(1).choice(len(T), 200000, p=area / area.sum()); r = np.random.default_rng(2).random((200000, 2)); f = r.sum(1) > 1; r[f] = 1 - r[f]
        return T[k, 0] + (T[k, 1] - T[k, 0]) * r[:, :1] + (T[k, 2] - T[k, 0]) * r[:, 1:]
    body, all_, glass = samples(['Body paint']), samples([m for m in d['mats'] if m not in ('Car glass', 'Tyre')]), samples(['Car glass'])
    n = d['meta']['nodes']; axle, rear, wheel = n['wheel.fl']['pivot'][1], n['wheel.rl']['pivot'][1], n['wheel.fl']['pivot'][2]; seat = n['driver']['pivot'][1]
    side = glass[np.abs(glass[:, 0]) > 0.6 * np.abs(glass[:, 0]).max()]; waist = max(0.88, float(np.percentile(side[:, 2], 3)))
    y0, y1 = float(np.percentile(all_[:, 1], 0.1)), float(np.percentile(all_[:, 1], 99.9))
    wall = min(axle + 0.45, seat - 0.70); back = rear - 0.22 if kind != 'bus' else rear + 1.2
    if kind == 'lorry': back = 0.2
    if kind == 'pickup': back = 0.75
    nose, tail = [y0 + 0.012, y0 + 0.21], [y1 - 0.21, y1 - 0.012]
    nose += [nose[1] + (wall - nose[1]) * q for q in (0.36, 0.70)]; tail = [back + (tail[0] - back) * q for q in (0.45,)] + tail
    m = max(3, min(5, round((back - wall) / 0.55))); cell = [wall + (back - wall) * q / m for q in range(m + 1)]
    rows = nose + cell + tail; half, low, mid, top, roof = [], [], [], [], {}
    for j, y in enumerate(rows):
        s = body[np.abs(body[:, 1] - y) < 0.09]
        if len(s) < 60: s = all_[np.abs(all_[:, 1] - y) < 0.12]
        h = float(np.percentile(np.abs(s[:, 0]), 98.5)); hi = float(np.percentile(s[np.abs(s[:, 0]) < 0.6 * h][:, 2] if (np.abs(s[:, 0]) < 0.6 * h).sum() > 20 else s[:, 2], 97)); lo = max(0.16, float(np.percentile(s[:, 2], 1)))
        near_wheel = min(abs(y - axle), abs(y - rear)) < wheel + 0.1
        if near_wheel: lo = wheel * 0.62
        end = j in (0, len(rows) - 1)
        if hi > waist + 0.24 and not end and j != 1 or (kind in ('bus', 'van', 'lorry') and hi > waist + 0.6 and not end):
            up = s[s[:, 2] > hi - 0.12]; roof[j] = [y, hi, float(np.percentile(np.abs(up[:, 0]), 95))]; tp = waist
        else: tp = min(hi, waist + 0.05) if not end else min(hi, waist)
        if tp - lo < 0.2: lo = tp - 0.2
        half.append(h); low.append(lo); top.append(tp); mid.append((lo + tp) / 2)
    ks = sorted(roof)
    for j in range(ks[0], ks[-1] + 1):
        if j not in roof: a, c = roof[max(k for k in ks if k < j)], roof[min(k for k in ks if k > j)]; roof[j] = [rows[j], (a[1] + c[1]) / 2, (a[2] + c[2]) / 2]; top[j] = waist
    # One odd slice (a pillar, a lamp, a beacon) must not make a dent in the frame.
    N = len(rows); med = lambda l, j: float(np.median(l[max(0, j - 1):j + 2]))
    low = [min(low[j], med(low, j), 0.45) for j in range(N)]; low[0] = min(low[0], low[1] + 0.12); low[-1] = min(low[-1], low[-2] + 0.12)
    half = [max(half[j], med(half, j)) for j in range(N)]; half[0] = max(half[0], half[1] * 0.93); half[-1] = max(half[-1], half[-2] * 0.93)
    ks = sorted(roof); w = [roof[j][2] for j in ks]
    for i, j in enumerate(ks): roof[j][2] = max(w[i], med(w, i), 0.62 * half[j])
    if kind == 'pickup': top = [t if j in roof else max(t, 0.95) for j, t in enumerate(top)]
    top[0] = max(top[0], low[0] + 0.3); top[-1] = max(top[-1], low[-1] + 0.3); mid = [(a + b) / 2 for a, b in zip(low, top)]
    r = lambda l: [round(float(q), 3) for q in l]
    table[kind] = dict(rows=r(rows), half=r(half), low=r(low), mid=r(mid), top=r(top), roof={str(j): r(q) for j, q in sorted(roof.items())}, cell=[4, 4 + m], mass=mass,
                       waist=round(waist, 3), wheel=round(wheel, 3), hubs=[r(n[k]['pivot']) for k in ('wheel.fl', 'wheel.fr', 'wheel.rl', 'wheel.rr')])
    print(kind, len(rows), 'rows', r(rows), 'cell', table[kind]['cell'], '\n   half', r(half), '\n   low', r(low), '\n   top', r(top), '\n   roof', table[kind]['roof'])
json.dump(table, open(out, 'w'), separators=(',', ':'))
