"""The native evening against ours: the same streets, lights, cars and people, second by second."""
import math, sys


def read(path):
    fixed, moving = [], {}
    for line in open(path):
        w = line.split()
        if w[0] in ('auto', 'walker'):
            moving.setdefault(int(w[1]), {})[(w[0], w[2])] = w[3:]
        else:
            fixed.append(w)
    return fixed, moving


(fa, ma), (fb, mb) = read(sys.argv[1]), read(sys.argv[2])
seconds = float(sys.argv[3]) if len(sys.argv) > 3 else 60
off, wrong = {}, {}
assert len(fa) == len(fb), (len(fa), len(fb))
for p, q in zip(fa, fb):
    assert p[0] == q[0] and len(p) == len(q), (p, q)
    for x, y in zip(p[1:], q[1:]):
        if '.' in x and '.' in y:
            off[p[0]] = max(off.get(p[0], 0), abs(float(x) - float(y)))
        elif x != y:
            wrong[p[0]] = wrong.get(p[0], 0) + 1
print('streets, pavements, stops and lights: largest difference', {k: round(v, 4) for k, v in off.items()}, 'wrong words', wrong)
until, worst, seen = None, 0, 0
for s in sorted(ma):
    a, b = ma[s], mb.get(s, {})
    bad = a.keys() != b.keys()
    far = 0
    for k in a.keys() & b.keys():
        i = 4 if k[0] == 'auto' else 2
        far = max(far, math.dist([float(x) for x in a[k][i:i+3]], [float(x) for x in b[k][i:i+3]]))
        bad |= a[k][0] != b[k][0]
    if bad or far > .5:
        until = s
        print('they part at second', s, 'by', round(far, 3), 'm;', 'other cars or people' if a.keys() != b.keys() else '')
        break
    worst, seen = max(worst, far), seen + len(a)
print('the same cars and people in the same places for', until if until is not None else len(ma), 'seconds,', seen, 'positions, worst', round(worst, 4), 'm')
sys.exit(bool(wrong) or max(off.values()) > .05 or (until is not None and until < seconds))
