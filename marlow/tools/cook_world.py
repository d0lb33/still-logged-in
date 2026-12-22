"""Compact road graph, traffic splines and environment fields from the original city."""
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
city = Path(sys.argv[1]) if len(sys.argv) > 1 else root.parents[1] / "Still Logged In/game3d/packs/city"
out = root / "build/content"
out.mkdir(exist_ok=True, parents=True)
plan = json.loads((city / "city.json").read_text())
roads = list(plan["roads"])


def field(name, dtype, channels):
    data = (city / (name + ".bin")).read_bytes()
    w, h = struct.unpack_from("<II", data)
    return np.frombuffer(data, dtype=dtype, offset=8).reshape(h, w, channels)


# Rain uses the same roofs and ground-height maps as driving.
hill = field("hill", "<f2", 1)[:, :, 0].astype(float)
roof = field("roof", "<f2", 1)[:, :, 0].astype(float)
edge = field("ground", "u1", 3)[::2, ::2, 1].astype(float)
weather = np.stack([hill + .16*(edge > 128), roof, (edge-128)*.02, hill], axis=-1)
with (out/"weather.bin").open("wb") as f:
    f.write(struct.pack("<II",hill.shape[1],hill.shape[0]))
    f.write(weather.astype("<f2").tobytes())

# A route is a closed drive through real road nodes. Smooth the junctions and
# offset each path to the right of the centre line, even on the winding hill.
def loop(nodes):
    paths = []
    for a, b in zip(nodes, nodes[1:]+nodes[:1]):
        e = next(e for e in plan['edges'] if {e['a'],e['b']} == {a,b})
        path = np.array(e["points"])[::1 if e["a"] == a else -1,:2]
        ds = np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
        dist = np.linspace(min(8,ds[-1]*.29),ds[-1]-min(8,ds[-1]*.29),max(3,int(ds[-1]/2)))
        p = np.stack([np.interp(dist,ds,c) for c in path.T],axis=-1)
        d = np.gradient(p,axis=0)
        d /= np.linalg.norm(d,axis=1)[:, None]
        lean = 1.8 if e['lanes'] >= 2 else min(e['width']*.20,1.75)
        p += np.stack([d[:,1],-d[:,0]],axis=-1)*lean
        paths.append((p,d,roads.index(e['road']), b, e['speed']/3.6))
    points = []
    for i,(p,d,road,b,speed) in enumerate(paths):
        q,t,*_ = paths[(i+1)%len(paths)]
        sig = b if plan["nodes"][b]["signals"] else -1
        bound = min(6.3,speed) if d[-1]@t[0] < .85 else speed
        for k,v in enumerate(p):
            left = np.linalg.norm(v-p[-1])
            points.append((*v, min(speed,bound+left*.22), sig if left<32 else -1, road, left))
        for a in np.linspace(0,1,12,endpoint=False)[1:]:
            r = 1-a
            v = r**3*p[-1]+3*r*r*a*(p[-1]+5*d[-1])+3*r*a*a*(q[0]-5*t[0])+a**3*q[0]
            points.append((*v,bound,-1,road,0))
    return np.array(points,dtype='<f4')


paths = [[8,7,6,2,9,4,5,0,1,17,16,18,19,20],
         [7,6,2,9,4,11,15,10,13,14], [6,13,18,16,17,12,5,4,9,2],
         [19,18,16,17,1,3,23,22,18,13,14],
         [5,0,1,3,17,12], [23,19,14,7,8,20,19,18,22]]
paths = [loop(nodes) for path in paths for nodes in [path, path[::-1]]]
posts = [(*p['at'][:2],p['at'][2]+(6.6 if p['kind']=='tall' else 3.45),int(p['kind']=='tall'))
         for p in plan['posts']]
posts += [(6.1,-4.45,3.61,0),(-10.6,-4.45,3.61,0),(17.6,-4.45,3.61,0),(14.7,7.6,3.61,0)]
with (out/'roads.dat').open('w') as f:
    def line(*args):
        print(*args,file=f)
    line(len(roads),len(plan['edges']),len(posts),len(paths),len(plan['signals']))
    for key,road in plan['roads'].items():
        line(road['label'].replace(' ','_'))
    for e in plan['edges']:
        line(roads.index(e['road']),e['width'],len(e["points"]))
        for p in e["points"]:
            line(*p[:2])
    for p in posts:
        line(*p)
    for signal in plan['signals']:
        node=plan['nodes'][signal['node']]
        line(*signal['at'],*signal['face'],signal['step'],signal['node'],
             int(node['roads'][0]!=signal['road']))
    for path in paths:
        line(len(path))
        for x,y,v,node,road,d in path:
            branch = int(node>=0 and plan['nodes'][int(node)]['roads'][0]!=roads[int(road)])
            line(f'{x:.3f} {y:.3f} {v:.2f} {int(node)} {branch} {d:.2f}')

# Font masks and metrics used by the cross-platform overlay.
import matplotlib
fontpath = Path(matplotlib.get_data_path())/'fonts/ttf/DejaVuSans-Bold.ttf'
font = ImageFont.truetype(str(fontpath),40)
atlas = Image.new('L',(1024,384))
draw = ImageDraw.Draw(atlas)
widths = []
for k in range(96):
    ch=chr(k+32)
    draw.text(((k%16)*64+6, (k//16)*64+46),ch,font=font,fill=255,anchor='ls')
    widths.append(font.getlength(ch))
draw.rectangle((1018,378,1023,383),fill=255)
(out/'hud.font').write_bytes(struct.pack('<96f',*widths)+atlas.tobytes())
print(len(paths),'traffic routes,',len(posts),'lamps,',len(plan['signals']),'traffic lights')


# Original illustrated overview and unlabelled, rotating navigator. Use their
# authored world bounds in hud.cpp. Bake mip chains, keeping runtime PNG-free.
for name,scale in [('city_map',1),('city_map_clean',2)]:
    artwork=Image.open(root.parent/'game3d/art'/(name+'.png')).convert('RGBA')
    w,h=artwork.size
    w,h=w//scale,h//scale
    with (out/(name+'.tex')).open('wb') as f:
        f.write(struct.pack('<III',w,h,4))
        for i in range(4):
            f.write(artwork.resize((w>>i,h>>i),Image.Resampling.LANCZOS).tobytes())
