"""Build the rain field's fixed sources and tiling cloud/slope texture."""
from pathlib import Path
import json
import re
import struct
import subprocess
import sys

import numpy as np

root = Path(__file__).resolve().parents[1]
out = root / "build/content"
only = '--light' in sys.argv   # just airlight.bin and the w_ sheets
args = [a for a in sys.argv[1:] if a!='--light']
city = Path(args[0]) if args else root.parents[1]/"Still Logged In/game3d/packs/city"
rng = np.random.default_rng(7321)

# Quintic periodic value noise, five octaves like Rain.metal. The first two
# channels carry derivatives so glassy water and steam share the same wind.
def clouds():
    n = 256
    y, x = np.indices((n,n))
    v = np.zeros((n,n))
    for layer, repeat in enumerate([5,10,20,40,80]):
        grid = rng.random((repeat,repeat))
        a = (x+.5)*repeat/n
        b = (y+.5)*repeat/n
        i, j = a.astype(int), b.astype(int)
        def ease(k): return k*k*k*(k*(k*6-15)+10)
        u, w = ease(a-i), ease(b-j)
        def row(j): return grid[j,i]*(1-u)+grid[j,(i+1)%repeat]*u
        v += .5*.55**layer*(row(j)*(1-w)+row((j+1)%repeat)*w)
    v /= 1.05
    def slope(axis): return (np.roll(v,-1,axis)-np.roll(v,1,axis))*(n*.025)
    tex = np.stack([.5+.5*slope(1), .5+.5*slope(0), v, np.ones_like(v)],axis=-1)
    with (out/'wind.tex').open('wb') as f:
        f.write(struct.pack('<III',n,n,9))
        while n:
            f.write(np.clip(tex*255+.5,0,255).astype('u1').tobytes())
            n //= 2
            if n: tex = tex.reshape(n,2,n,2,4).mean(axis=(1,3))

def sources():
    # Roof elevations are static. Bake lips at transitions into open air,
    # grouped by 16 m square, instead of rescanning every visible mesh.
    width,height = struct.unpack('<II',(city/'roof.bin').read_bytes()[:8])
    assert (width,height)==(1408,1040)
    roof = np.fromfile(city/'roof.bin',dtype='<f2',offset=8).reshape(height,width).astype(float)
    hill = np.fromfile(city/'hill.bin',dtype='<f2',offset=8).reshape(height,width).astype(float)
    np.packbits((roof-hill)>1.6,bitorder='little').tofile(out/'shelter.bin')
    rows = []
    for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
        lower = np.roll(roof,(-dy,-dx),axis=(0,1))
        high = np.roll(roof,(dy,dx),axis=(0,1))
        use = (roof>hill+1.9)&(roof<hill+9.5)&(lower<hill+.65)
        y,x = np.nonzero(use)
        for i,j in zip(x,y):
            z = roof[j,i]
            busy = high[j,i] > z+.035
            if rng.random() > (.75 if busy else .35): continue
            px = -352+(i+.5)*.5+.29*dx+rng.uniform(-.22,.22)*dy
            py = -80+(j+.5)*.5+.29*dy+rng.uniform(-.22,.22)*dx
            if abs(px)<5.1 and -4<py<1: continue
            rows.append([px,py,z,(1.2+11*rng.random()**3) if busy else .35+1.6*rng.random()])
    # The hero frontage isn't part of the roof atlas. Follow its rounded corners.
    for side in [-1,1]:
        for d in np.arange(.06,8.25,.115):
            a = np.clip((d-3.8)/1.33,0,np.pi/2)
            x = min(d,3.8)+1.33*np.sin(a)
            y = -2.51-1.33*np.cos(a)+max(0,d-3.8-1.33*np.pi/2)
            rows.append([side*x,y,3.69,1.5+17*rng.random()**3])
    # Use the exact ironwork coordinates authored for the Swift build.
    swift = (root.parent/'game3d/Engine/Rain.swift').read_text()
    for name, rate in [('drains',-1),('covers',-2)]:
        coords = re.search(r'let '+name+r': \[Int16\] = \[([^\]]+)\]', swift)
        points = np.fromstring(coords[1],sep=',').reshape(-1,2)/50
        rows.extend([x,y,0,rate] for x,y in points)
    rows.sort(key=lambda a:(int(a[0]//16),int(a[1]//16)))
    np.array(rows,dtype='<f4').tofile(out/'runoff.bin')
    print(f'Weather: {len(rows)} drip and steam sources')

def airlight():
    # Light in the air every 6 m, six ways at two heights: twelve pictures in
    # one sheet with a texel of margin each. Behind it the lamps that blink or
    # turn over the roofs.
    raw = (city/'air.bin').read_bytes()
    nx,ny,ix,iy = struct.unpack('<4i',raw[:16])
    a = np.frombuffer(raw,'<f2',offset=16).reshape(ny,nx,12,3)
    sheet = np.ones((2*(ny+2),6*(nx+2),4),'<f2')
    for k in range(12):
        y,x = (k//6)*(ny+2),(k%6)*(nx+2)
        sheet[y:y+ny+2,x:x+nx+2,:3] = np.pad(a[:,:,k],((1,1),(1,1),(0,0)),mode='edge')
    plan = json.loads((city/'city.json').read_bytes())
    beacons = plan.get('beacons',[])
    # Where each street lamp burns, out at the end of its arm, as in City.swift.
    lamps = [(6.1,-4.45,3.61,0),(14.7,7.6,3.61,0),(14.7,20,3.61,0),(8.8,14.5,3.61,0)]
    for p in plan['posts']:
        (x,y,z),a = p['at'],np.radians(p['yaw'])
        lamps.append((x,y,z+3.45,0) if p['kind']=='old' else (x+1.7*np.sin(a),y-1.7*np.cos(a),z+7.35,1))
    rows = [[*b['at'],*b['color'],b['size'],b['every'],b['phase'],float(b['kind']=='turn')] for b in beacons]
    with (out/'airlight.bin').open('wb') as f:
        f.write(struct.pack('<4s3I3fI',b'AIR1',nx,ny,len(rows),ix*6.,iy*6.,6.,len(lamps)))
        f.write(sheet.tobytes())
        f.write(np.array(rows,'<f4').tobytes())
        f.write(np.array(lamps,'<f4').tobytes())
    print(f'Air light: {nx} x {ny} places, {len(rows)} beacons, {len(lamps)} lamps')

def ways():
    # Which way each tile's baked light leans, for relief on brick and setts.
    # Needs the converter that cook_city.py builds.
    tool = root/'build/cook_city'
    if not tool.is_file():
        source = root/'tools/cook_city.swift'
        subprocess.run(['swiftc','-module-cache-path',root/'build/swift-modules',source,'-o',tool],check=True)
    jobs = root/'build/ways.tsv'
    tiles = json.loads((city/'city.json').read_bytes())['tiles']
    jobs.write_text(''.join(f"{city/'tiles'/t/'way.ktx'}\t{out/f'w_{t}.tex'}\t512\tmaterial\n" for t in tiles))
    subprocess.run([tool,jobs],check=True)
    # Alpha carries the age picture's shade. cook_city.py has it in the light of
    # everything in the block, but only the walls want it: the road takes it out again.
    age = root/'build/age.tex'
    for t in tiles:
        jobs.write_text(f"{city/'tiles'/t/'vary.ktx'}\t{age}\t512\tmaterial\n")
        subprocess.run([tool,jobs],check=True,stdout=subprocess.DEVNULL)
        sheet = out/f'w_{t}.tex'
        lean = np.frombuffer(sheet.read_bytes(),'u1').copy()
        shade = np.frombuffer(age.read_bytes(),'u1')
        if len(lean) != len(shade) or bytes(lean[:12]) != bytes(shade[:12]):
            raise ValueError(f'{t}: way.ktx and vary.ktx differ in size')
        lean[15::4] = shade[12::4]
        sheet.write_bytes(lean.tobytes())
    age.unlink()

if not only:
    clouds()
    sources()
airlight()
ways()
