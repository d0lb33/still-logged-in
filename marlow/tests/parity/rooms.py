"""The rooms beside the native game, in numbers: after swift.sh and cpp.sh with VIEWS=rooms.txt,
or any other list (VIEWS=close.txt rooms.py ...).
rooms.py [WORK [NAME=FOLDER ...]]   without folders: ours is WORK/cpp. Mean difference and mean red, green and blue of 255."""
import os, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
work = sys.argv[1] if len(sys.argv) > 1 else f'{here}/../../build/work/picture'
sides = [a.split('=', 1) for a in sys.argv[2:]] or [('ours', f'{work}/cpp')]
load = lambda path: np.asarray(Image.open(path).convert('RGB')).astype(float)
rgb = lambda a: ' '.join(f'{x:5.1f}' for x in a.mean((0, 1)))
print(f"{'view':15} {'Swift':17}", *(f'  {n:>10} diff and colour' for n, _ in sides))
for line in open(f"{here}/{os.environ.get('VIEWS', 'rooms.txt')}"):
    name = line.split()[0]
    if name[0] == '#' or not all(os.path.exists(f'{d}/{name}.png') for d in [f'{work}/swift'] + [d for _, d in sides]):
        continue
    swift = load(f'{work}/swift/{name}.png')
    ours = [load(f'{d}/{name}.png') for _, d in sides]
    print(f'{name:15} {rgb(swift)}', *(f'  {abs(o - swift).mean():9.2f}  {rgb(o)}' for o in ours))
