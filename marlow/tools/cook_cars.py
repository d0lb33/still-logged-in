"""Cook the original city's rigid vehicles, animated pivots and reflection probes."""
from pathlib import Path
import json
import math
import struct
import shutil
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CITY = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'build/input/game3d/packs/city').resolve()
BUILD = ROOT / 'build'
OUT = BUILD / 'content'
TMP = BUILD / 'car-cook'
NAMES = 'halden bus coupe estate hatch lorry pickup police sedan taxi van'.split()
JOINTS = ['','wheel.fl','wheel.fr','wheel.rl','wheel.rr','steering','needle.speed','needle.rev',
          'wiper.l','wiper.r','freshener','gear','handbrake','door.fl',
          'tuner','knob.l','knob.r','stalk.r','lamp.switch','lever.fl','door.fr']
PAINTED = {'Body paint', 'Traffic sheet'}
SHEETS = ['halden_sheet', 'halden_more', 'traffic_sheet']
RAW = struct.Struct('<3f4b2f2H')
VERT = struct.Struct('<3f4b2f4e8B2H4B')
INT = struct.Struct('<I')


def make_array(name, paths):
    # Sokol wants all slices of level zero, then all slices of level one, etc.
    sources = [path.read_bytes() for path in paths]
    w, h, count = struct.unpack_from('<3I', sources[0])
    with (TMP / name).open('wb') as out:
        out.write(struct.pack('<4I', w, h, count, len(paths)))
        base = 12
        for i in range(count):
            end = base + max(1, w >> i) * max(1, h >> i) * 4
            for blob in sources:
                if blob[:12] != sources[0][:12] or len(blob) < end:
                    raise ValueError(f'Inconsistent slices for {name}')
                out.write(blob[base:end])
            base = end
    (TMP / name).replace(OUT / name)


def textures(city):
    jobs = []
    probes = []
    def job(src, dst, width, levels=1, mode='linear'):
        if not dst.exists() or dst.stat().st_mtime < max(src.stat().st_mtime, cook.stat().st_mtime):
            jobs.append(f'{src}\t{dst}\t{width}\t{levels}\t{mode}\n')
        return dst

    cook = ROOT / 'tools/cook_vehicle_textures.swift'
    binary = BUILD / 'cook_vehicle_textures'
    if not binary.exists() or binary.stat().st_mtime < cook.stat().st_mtime:
        subprocess.run(['swiftc', '-module-cache-path', BUILD/'vmodules', cook, '-o', binary], check=True)
    mats = set()
    for name in NAMES:
        folder = CITY/'things'/name
        job(folder/'light.ktx', TMP/f'{name}.tex', 1024 if name=='halden' else 512)
        for data in json.loads((folder/'room.json').read_text())['mats'].values():
            if 'c' in data:
                mats.add(Path(data['c']).stem[:-2])
    scans = sorted(mats.difference(SHEETS))
    scanfiles = [job(CITY/'materials'/f'{s}-c.ktx', TMP/f'{s}.tex', 256, 9) for s in scans]
    normals = [job(CITY/'materials'/f'{s}-s.ktx', TMP/f'{s}-normal.tex', 256, 9) for s in scans]
    # RGB transfers for the four windows, the courtesy lamp and instrument cluster.
    # The third slice stores the wear mask shared by the cabin and exterior.
    halden = CITY/'things'/'halden'
    interior = [job(halden/f'{s}.ktx', TMP/f'light-{s}.tex', 1024, 4)
                for s in ('cabin-a', 'cabin-b', 'vary')]
    for i, name in enumerate(SHEETS):
        side = 2048 if i == 1 else 1024
        job(CITY/'materials'/f'{name}-c.ktx', OUT/f'v-{name}.tex', side, side.bit_length())
    panfiles = []
    for tile in city['tiles']:
        folder = CITY/'tiles'/tile
        for i, probe in enumerate(json.loads((folder/'room.json').read_text())['meta']['probes']):
            probe_file = folder/f'probe-{i}.ktx'
            if probe_file.is_file():
                panfiles.append(job(probe_file, TMP/f'l-{tile}-{i}.tex', 256, 6, 'light'))
                probes.append((*probe['at'], len(probes), *probe['lo'], *probe['hi']))
    if jobs:
        plan = TMP/'plates.tsv'
        plan.write_text(''.join(jobs))
        subprocess.run([binary, plan], check=True)
    make_array('v-trim.array', scanfiles)
    make_array('v-normal.array', normals)
    make_array('v-cabin.array', interior)
    shutil.copyfile(CITY/'air.bin', TMP/'v-air.bin')
    (TMP/'v-air.bin').replace(OUT/'v-air.bin')
    make_array('v-street.array', panfiles)     # RG11B10F
    return probes, SHEETS+scans


def signs(mesh, obj):
    """The painted sheets on a car: corner, two edges of each triangle."""
    out = []
    for part in obj['parts']:
        if part['mat'] == 'Traffic sheet' and not part['node']:
            count, = struct.unpack_from('<I', mesh)
            at = np.frombuffer(mesh, '<u4', part['count'], 8 + count*RAW.size + 4*part['first'])
            p = np.ndarray((count,3), '<f4', mesh, 8, (RAW.size,4))[at].reshape(-1,3,3).astype(float)
            out.append(np.stack([p[:,0], p[:,1]-p[:,0], p[:,2]-p[:,0]], 1))
    return np.concatenate(out) if out else None


def covered(p, n, sheets):
    """Which of these places lie right behind a sign: a ray 5 cm long, outward."""
    out = np.zeros(len(p), bool)
    a, e, f = sheets[:,0], sheets[:,1], sheets[:,2]
    # and a little past their edges, where only the dark of the crack lies
    eu, ev = (.02+np.minimum(.1, .015/np.linalg.norm(x, axis=1)) for x in (e, f))
    for i in range(0, len(p), 2000):
        d = n[i:i+2000, None]
        q = np.cross(d, f)
        det = (e*q).sum(-1)
        det = np.where(abs(det) < 1e-12, 1e-12, det)
        t = p[i:i+2000, None] - a
        u = (t*q).sum(-1)/det
        r = np.cross(t, e)
        v = (d*r).sum(-1)/det
        far = (f*r).sum(-1)/det
        out[i:i+2000] = ((u > -eu) & (v > -ev) & (u+v < 1+np.minimum(eu, ev)) & (far > .0004) & (far < .05)).any(1)
    return out


def shades(mesh, corners, light, w, h, sheets=None):
    """The baked shade at each point of a part, looked up a little inside the
    faces round it: right at the corner of a large panel lies only the dark of its seam."""
    points = {i: RAW.unpack_from(mesh,8+RAW.size*i) for i in set(corners)}
    sums = {i: [0.,0.] for i in points}
    hidden = None
    if sheets is not None:
        # The dark behind a sign ends at its edge. Told by the corners alone it would lie all around it.
        faces = np.array([[points[i][:3] for i in corners[k:k+3]] for k in range(0,len(corners),3)])
        normal = np.cross(faces[:,1]-faces[:,0], faces[:,2]-faces[:,0])
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)+1e-12
        inside = np.einsum('nm,fmc->fnc', np.eye(3)*.64+.12, faces)
        hidden = covered(inside.reshape(-1,3), np.repeat(normal,3,0), sheets)
    for k in range(0,len(corners),3):
        face = corners[k:k+3]
        p = [points[i] for i in face]
        a = [p[1][n]-p[0][n] for n in range(3)]
        b = [p[2][n]-p[0][n] for n in range(3)]
        area = math.hypot(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])+1e-9
        for n,i in enumerate(face):
            u,v = [sum(p[m][c]*(.76 if m==n else .12) for m in range(3)) for c in (9,10)]
            shine = light[12+4*(int((65535-v)*h)//65536*w + int(u*w)//65536)+1]
            if hidden is not None and hidden[k+n] and shine < 128:
                continue
            sums[i][0] += area*shine
            sums[i][1] += area
    known = {i: total/area for i,(total,area) in sums.items() if area}
    while len(known) < len(points):     # behind the sign: as it is beside it
        more = {}
        for k in range(0,len(corners),3):
            face = corners[k:k+3]
            near = [known[i] for i in face if i in known]
            for i in face:
                if near and i not in known:
                    more.setdefault(i,[]).extend(near)
        if not more:
            known.update({i: 200. for i in points if i not in known})
        known.update({i: sum(x)/len(x) for i,x in more.items()})
    return {i: round(x) for i,x in known.items()}


def vertices_for(name, textures, vertices, indices):
    folder = CITY/'things'/name
    obj = json.loads((folder/'room.json').read_text())
    mesh = (folder/'room.mesh').read_bytes()
    count, items = struct.unpack_from('<2I', mesh)
    begin = 8 + count*RAW.size
    if begin + items*4 != len(mesh):
        raise ValueError(f'Bad mesh for {name}')
    light = (TMP/f'{name}.tex').read_bytes()
    w,h,_ = struct.unpack_from('<3I', light)
    sheets = signs(mesh, obj)
    joints = obj['meta']['nodes']
    record = bytearray()
    for joint in JOINTS:
        node = joints.get(joint, {'axis':[1,0,0], 'pivot':[0,0,0]})
        record.extend(struct.pack('<6f', *node['pivot'], *node['axis']))
    # One joint and material per face, so only two draws per vehicle regardless of details.
    starts = []
    for glass in (False, True):
        starts.append(len(indices)//4)
        for part in obj['parts']:
            mat = obj['mats'][part['mat']]
            if part['node']=='driver' or (mat['kind']=='glass') != glass:
                continue
            node = part['node']
            if node in ['window.fl','winder.fl']:
                node='door.fl'
            if node in ['window.fr','winder.fr','lever.fr']:
                node='door.fr'
            bone = JOINTS.index(node) if node in JOINTS else 0
            color = mat.get('color',[1,1,1])
            layer = mat.get('layer')
            emit = 0
            if mat.get('emit'):
                emit, layer = mat['emit']
            if mat['kind']=='glow':
                emit = max(color)
                color = [v/emit for v in color]
            layer = {None:0,'lamps':1,'brake':2,'blink':3}.get(layer,0)
            tex = textures.index(Path(mat['c']).stem[:-2])+1 if mat.get('c') else 0
            role = {'Body paint':1, 'Car glass':2,'Lamp glass':3,'Mirror':4}.get(part['mat'],0)
            rough = sum(mat.get('rough',[.3,.3]))/2
            r,m,c = [round(255*value) for value in (rough,mat.get('metal',0),mat.get('coat',0))]
            cabin = int(mat.get('mirror',0))
            lo,hi = mat.get('rough',[.3,.3])
            grain = mat.get('normal',1) if mat.get('s') else 0
            first = begin + part['first']*4
            mapping = {}
            corners = [i for (i,) in INT.iter_unpack(mesh[first:first+4*part['count']])]
            shade = shades(mesh,corners,light,w,h,sheets if part['mat'] in PAINTED else None)
            for i in corners:
                if i not in mapping:
                    x,y,z,nx,ny,nz,_,u,v,lx,ly = RAW.unpack_from(mesh,8+RAW.size*i)
                    occlusion = shade[i]
                    mapping[i] = len(vertices)//VERT.size
                    vertices.extend(VERT.pack(x,y,z,nx,ny,nz,bone,u,1-v,*color,emit,
                                             r,m,c,occlusion,role,layer,tex,cabin,lx,65535-ly,
                                             round(255*lo),round(255*hi),round(127*grain),0))
                indices.extend(INT.pack(mapping[i]))
    starts.append(len(indices)//4)
    print(f'{name}: {(starts[2]-starts[0])//3:,} triangles')
    return struct.pack('<16s3I',name.encode(),*starts)+record


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    TMP.mkdir(parents=True,exist_ok=True)
    city = json.loads((CITY/'city.json').read_text())
    probes, names = textures(city)
    lamps = [(6.1,-4.45,3.61,0),(14.7,7.6,3.61,0),(14.7,20,3.61,0),(8.8,14.5,3.61,0)]
    for lamp in city['posts']:
        x,y,z = lamp['at']
        a = math.radians(lamp['yaw'])
        lamps.append((x,y,z+3.45,0) if lamp['kind']=='old' else
                     (x+1.7*math.sin(a),y-1.7*math.cos(a),z+7.35,1))
    vertices,indices = bytearray(),bytearray()
    records = b''.join(vertices_for(n,names,vertices,indices) for n in NAMES)
    with (TMP/'vehicles.bin').open('wb') as stream:
        stream.write(struct.pack('<4s5I',b'CAR3',len(NAMES),len(lamps),len(probes),
                                 len(vertices)//VERT.size,len(indices)//4))
        stream.write(records)
        for vec in lamps+probes:
            stream.write(struct.pack('<4f',*vec[:4]))
        for vec in probes:
            stream.write(struct.pack('<6f',*vec[4:]))
        stream.write(vertices)
        stream.write(indices)
    (TMP/'vehicles.bin').replace(OUT/'vehicles.bin')
    print(f'{len(lamps)} streetlights, {len(probes)} reflection probes')


if __name__=='__main__':
    main()
