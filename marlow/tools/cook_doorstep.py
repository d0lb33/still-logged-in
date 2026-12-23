#!/usr/bin/env python3
"""The pavement before the doors of the Marlow, cut out of the street's own walking field without resampling.
Whoever steps up to the doors, or comes out by them, walks on it until the city has them again (src/rooms.cpp)."""
import json, os, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'build/input/game3d/packs/marlow'
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'build/content/doorstep.bin'
X, Y = (-6.5, 6.5), (-4.0, 0.75)      # further than anybody gets on it, and than the way round a door looks

src = PACK / 'rooms/street'
sheet = next(s for s in json.loads((src / 'place.json').read_text())['nav'] if s['name'] == 'pavement')
walk, cell = (src / 'nav.bin').read_bytes(), sheet['cell']
i, j = round((X[0] - sheet['x']) / cell), round((Y[0] - sheet['y']) / cell)
w, h = round((X[1] - X[0]) / cell), round((Y[1] - Y[0]) / cell)
assert i >= 0 and j >= 0 and i + w <= sheet['w'] and j + h <= sheet['h']
rows = b''.join(walk[sheet['at'] + (j + k) * sheet['w'] + i:][:w] for k in range(h))
made = OUT.with_name(OUT.name + '.new')
made.write_bytes(struct.pack('<3I7f', w, h, 0, sheet['x'] + i * cell, sheet['y'] + j * cell, cell, sheet['reach'], *sheet['plane']) + rows)
os.replace(made, OUT)
print(f'doorstep: {w} by {h} cells, {OUT.stat().st_size:,} bytes')
