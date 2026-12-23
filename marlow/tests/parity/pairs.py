#!/usr/bin/env python3
"""Swift left, C++ right: build/parity/look-*.jpg and a table of how far apart they are.  pairs.py [names...]"""
import os, sys
import numpy as np
from PIL import Image
root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
work, out = root + '/build/work/picture', root + '/build/parity'
names = [l.split()[0] for l in open(root + '/tests/parity/views.txt') if l.strip() and l[0] != '#']
if sys.argv[1:]: names = [n for n in names if n in sys.argv[1:]]
def stats(a):
    y = a @ [.2126, .7152, .0722]
    return y.mean(), y.std(), (a[..., 0].mean() - a[..., 2].mean())
rows = ['%-15s %6s %6s %6s  %6s %6s %6s  %6s %6s  %s' % ('view', 'mean S', 'mean C', 'ratio', 'cont S', 'cont C', 'ratio', 'r-b S', 'r-b C', 'C/S mean by region (3 rows of 3, top left first)')]
for n in names:
    try: s, c = [Image.open('%s/%s/%s.png' % (work, e, n)).convert('RGB') for e in ('swift', 'cpp')]
    except FileNotFoundError: continue
    w, h = s.size; pair = Image.new('RGB', (w * 2 + 8, h)); pair.paste(s, (0, 0)); pair.paste(c, (w + 8, 0))
    if pair.width > 2600: pair = pair.resize((2600, h * 2600 // pair.width), Image.LANCZOS)
    pair.save('%s/look-%s.jpg' % (out, n), quality=90)
    a, b = np.asarray(s, float), np.asarray(c, float); p, q = stats(a), stats(b)
    cells = [b[h*i//3:h*(i+1)//3, w*j//3:w*(j+1)//3].mean() / max(.5, a[h*i//3:h*(i+1)//3, w*j//3:w*(j+1)//3].mean()) for i in range(3) for j in range(3)]
    rows.append('%-15s %6.1f %6.1f %6.2f  %6.1f %6.1f %6.2f  %6.1f %6.1f  %s' % (n, p[0], q[0], q[0] / p[0], p[1], q[1], q[1] / p[1], p[2], q[2], ' '.join('%.2f' % x for x in cells)))
print('\n'.join(rows))
if not sys.argv[1:]: open(out + '/look.txt', 'w').write('\n'.join(rows) + '\n')
