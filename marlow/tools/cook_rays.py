"""Bake wall distances and visible probe pairs for local reflections.

The world XY grid has one cell every 0.5 m. It stores the signed horizontal
distance to a wall, its vertical extent, and the terrain elevation here. A
second, coarser grid selects two panorama layers for each street location.
"""
import json
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT.parents[1] / 'Still Logged In/game3d/packs/city'
W, H = 704, 520
X0, Y0 = -352, -80


def field(path, dtype, shape):
    with path.open('rb') as f:
        if struct.unpack('<II', f.read(8)) != (shape[1], shape[0]):
            raise ValueError(f'Bad map dimensions for {path}')
        return np.fromfile(f, dtype=dtype).reshape(shape)


def nearest(mask):
    """Exact nearest occupied cell within 24 m, in NumPy alone.

    First find the closest column to either side on each row. Compare row
    distances in order, so even the most open waterfront has bounded cost.
    """
    h, w = mask.shape
    x = np.arange(w, dtype=np.int32)
    y = np.arange(h, dtype=np.int32)[:, None]
    left = np.maximum.accumulate(np.where(mask, x, -w), axis=1)
    right = np.minimum.accumulate(np.where(mask, x, w*2)[:, ::-1], axis=1)[:, ::-1]
    col = np.where(x-left < right-x, left, right)
    dx2 = (x-col)**2
    row = np.broadcast_to(y, mask.shape).copy()
    best = np.minimum(dx2, 48**2)
    for k in range(1, 48):
        a, b = slice(None, -k), slice(k, None)
        for here, there, offset in [(a,b,k), (b,a,-k)]:
            cost = dx2[there] + k*k
            np.copyto(row[here], y[here]+offset, where=cost < best[here])
            np.minimum(best[here], cost, out=best[here])
    return row, np.clip(col[row, x], 0, w-1), best


def city_field(city):
    hill = field(city/'hill.bin', '<f2', (H*2,W*2)).astype(np.float32)
    roof = field(city/'roof.bin', '<f2', hill.shape).astype(np.float32)
    cells = field(city/'ground.bin', 'u1', (H*4,W*4,3))
    ground = hill + np.where(cells[::2,::2,1]>128, .16, 0)
    # Exclude wires, awnings, overhangs and tree canopies from the solid
    # buildings. A roof with clear floor space should not block a headlamp.
    closed = cells[:,:,0].reshape(H*2,2,W*2,2).min(axis=(1,3)) < 9
    wall = (roof > hill+2.2) & closed
    # The marquee and foyer are in the standalone theatre mesh. Model the
    # suspended canopy separately, leaving a clear entrance below it.
    x = X0 + (np.arange(W*2)+.5)*.5
    y = Y0 + (np.arange(H*2)[:,None]+.5)*.5
    canopy = ((np.maximum(abs(x)-3.80, 0)**2 + np.maximum(-2.51-y, 0)**2) < 1.25**2) & (y < .5)
    theatre = (abs(x) < 8.2) & (y >= .5) & (y < 12)
    wall |= canopy | theatre
    roof[canopy] = 5.7
    bottom = np.where(canopy, 3.62, hill-.3)
    j, i, d2 = nearest(wall)
    signed = .5 * (np.sqrt(d2)-.5)
    # Empty cells farther than 24 m from any facade use open vertical bounds.
    distant = d2 == 48**2
    layers = np.stack([signed, np.where(distant, -1, bottom[j,i]),
                       np.where(distant, 70, roof[j,i]), ground], axis=-1)
    return layers.astype(np.float32)


def probe_table(city, plan, walls):
    # Keep the exact same array ordering as tools/cook_cars.py.
    positions, boxes, first = [], [], []
    for tile in plan['tiles']:
        first.append(len(positions))
        folder = city/'tiles'/tile
        probes = json.loads((folder/'room.json').read_bytes())['meta']['probes']
        found = [p for i,p in enumerate(probes) if (folder/f'probe-{i}.ktx').is_file()]
        if len(found) != len(probes):
            raise ValueError(f'A capture of {tile} is missing')     # the meshes name them by number
        positions += [p['at'] for p in found]
        boxes += [(p['lo'],p['hi']) for p in found]
    at = np.asarray(positions, dtype=np.float32)
    if not 2 <= len(at) <= 176 or len(first) > 176 or at.shape[1:] != (3,):
        raise ValueError('Invalid panorama positions')
    # The final row is a lookup table for the capture position of each layer.
    table = np.zeros((H+1,W,4), dtype=np.float32)
    # After them the box each was taken in, and the first capture of each block.
    table[-1,:len(at),:3] = at
    table[-1,176:176+len(at),:3] = [b[0] for b in boxes]
    table[-1,352:352+len(at),:3] = [b[1] for b in boxes]
    table[-1,528:528+len(first),0] = first
    for start in range(0,H,16):
        end = min(H,start+16)
        y, x = np.mgrid[start:end, :W]
        p = np.stack([x+X0+.5, y+Y0+.5, walls[2*y,2*x,3]+1.5], axis=-1).astype(np.float32)
        dist2 = sum((p[...,k,None]-at[:,k])**2 for k in range(3))
        n = min(len(at), 6)
        ids = np.argpartition(dist2, n-1, axis=2)[...,:n]
        delta = at[ids] - p[...,None,:]
        dist = np.linalg.norm(delta, axis=-1)
        # Avoid sampling the view inside an adjacent block. Penalise probes
        # occluded by a wall or a rise between the capture and this street.
        blocked = np.zeros_like(dist)
        for t in np.linspace(.08,.92,12,dtype=np.float32):
            point = p[...,None,:] + delta*t
            iy = np.clip(((point[...,1]-Y0)*2).astype(np.int32),0,H*2-1)
            ix = np.clip(((point[...,0]-X0)*2).astype(np.int32),0,W*2-1)
            depth, low, high, height = np.moveaxis(walls[iy,ix],-1,0)
            z = point[...,2]
            blocked += ((depth < 0) & (z > low) & (z < high)) | (z < height)
        penalty = np.minimum(42, blocked*10)
        order = np.argsort(dist + penalty, axis=2)[...,:2]
        table[start:end,:,:2] = np.take_along_axis(ids, order, axis=2)
        table[start:end,:,2:] = np.take_along_axis(penalty, order, axis=2)
    return table, len(at)


def main(city):
    plan = json.loads((city/'city.json').read_bytes())
    if plan['bounds'] != [X0,Y0,X0+W,Y0+H]:
        raise ValueError('Ray grid must cover the full harbour')
    walls = city_field(city)
    table, count = probe_table(city, plan, walls)
    if not np.isfinite(walls).all() or not np.isfinite(table).all():
        raise ValueError('Non-finite ray field')
    out = ROOT/'build/content/rays.bin'
    out.parent.mkdir(exist_ok=True, parents=True)
    with out.open('wb') as f:
        f.write(struct.pack('<4s3I', b'RAY1', W, H, count))
        walls.astype('<f2').tofile(f)
        table.astype('<f2').tofile(f)
    print(f'Local reflections: {count} panoramas, {W*2} × {H*2} facade field, {out.stat().st_size/1048576:.1f} MiB')


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT)
