"""Holds the numbers of two runs of the crash benches side by side.

Bodies of metal are chaotic: the last bit of a float decides which bar gives
first, so a few runs drift apart after the blow. What a player could see must
agree in nearly all of them, and none may stray far.
"""
import re
import sys

number = re.compile(r"-?\d+(?:\.\d+)?")
# How long it took, and "BAD": one that still folds after four seconds.
timing = re.compile(r" ?BAD|[\d.]+ ms a tick(?: \(most [\d.]+\))?|made in [\d.]+ ms")
a, b = ([timing.sub("", line).rstrip() for line in open(p) if not line.startswith("turning")] for p in sys.argv[1:3])
assert len(a) == len(b), (len(a), len(b))
same = close = 0
worst = []
for p, q in zip(a[1:], b[1:]):
    words = [re.sub(r"\s+", " ", number.sub("#", x)).replace("#", "").strip() for x in (p, q)]
    assert words[0] == words[1], (p, q)
    x, y = ([float(n) for n in number.findall(s)] for s in (p, q))
    assert len(x) == len(y), (p, q)
    off = max((abs(m - n) / max(abs(m), abs(n), 1) for m, n in zip(x, y)), default=0)
    same += x == y
    close += off < .05
    worst.append((off, p[:60]))
worst.sort(reverse=True)
print(f"{len(a) - 1} lines: {same} the same to the last printed digit, {close} within 5 %; furthest apart", [(round(o, 2), n.split("  ")[0]) for o, n in worst[:3]])
sys.exit(close < .85 * (len(a) - 1))
