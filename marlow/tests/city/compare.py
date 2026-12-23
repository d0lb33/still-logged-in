"""Row by row: the native car against ours, and against itself started a hair aside.

"look" is the eye's own test: a finger drags, rests, lets go, something calls. It is judged for as
long as both cars are in the same place, for the car against a wall is chaotic.

Half a metre and two percent of speed is the bound, unless the native car
strays further from itself: over a row of kerbs nothing smaller can be asked."""
import math, sys


def rows(path):
    return [line.split() for line in open(path)]


def apart(a, b):
    assert len(a) == len(b), (len(a), len(b))
    turn = lambda u, v: abs((u - v + math.pi) % (2*math.pi) - math.pi)
    worst = {}
    off = False
    for p, q in zip(a, b):
        assert p[0] == q[0]
        x, y = list(map(float, p[1:])), list(map(float, q[1:]))
        w = worst.setdefault(p[0], [0]*6)
        if p[0] == 'look':
            off = x[0] > .1 and (off or math.dist(x[1:4], y[1:4]) > .03)
            if off: continue
        if p[0] == 'other':
            w[0] = max(w[0], math.dist(x[:2], y[:2])); continue
        for i, v in enumerate((math.dist(x[1:4], y[1:4]), abs(x[5]-y[5]), turn(x[4], y[4]), abs(x[6]-y[6]), math.dist(x[10:13], y[10:13]), turn(x[13], y[13]))):
            w[i] = max(w[i], v)
    return worst


native = rows(sys.argv[1])
ours, itself = apart(native, rows(sys.argv[2])), apart(native, rows(sys.argv[3]))
bad = False
print('60 s each       car m  speed m/s  heading  revs   eye m   view     native car against itself: car m  speed m/s')
for n, w in ours.items():
    s = itself[n]
    good = w[0] <= max(.5, 1.3*s[0]) and w[1] <= max(.3, 1.3*s[1]) and (n != "look" or (w[4] < max(.1, 1.3*s[4]) and w[5] < max(.03, 1.3*s[5])))
    print('%-5s %-4s %9.4f %9.4f %9.5f %6.1f %8.4f %8.5f %42.4f %9.4f' % (n, 'ok' if good else 'BAD', *w, s[0], s[1]))
    bad |= not good
sys.exit(bad)
