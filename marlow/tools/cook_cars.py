"""Cook the original city's rigid vehicles, animated pivots and reflection probes."""
from pathlib import Path
import json
import math
import struct
import shutil
import subprocess
import sys

import numpy as np

import originals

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
        job(folder/'vary.ktx', TMP/f'{name}-worn.tex', 512)
        for data in json.loads((folder/'room.json').read_text())['mats'].values():
            if 'c' in data:
                mats.add(Path(data['c']).stem[:-2])
    scans = sorted(mats.difference(SHEETS))
    scanfiles = [job(CITY/'materials'/f'{s}-c.ktx', TMP/f'{s}.tex', 256, 9) for s in scans]
    normals = [job(CITY/'materials'/f'{s}-s.ktx', TMP/f'{s}-normal.tex', 256, 9) for s in scans]
    # RGB transfers for the four windows, the courtesy lamp and instrument cluster.
    # The third slice stores the wear mask shared by the cabin and exterior, the
    # fourth how much of the street each place outside sees.
    halden = CITY/'things'/'halden'
    interior = [job(halden/f'{s}.ktx', TMP/f'light-{s}.tex', 1024, 4)
                for s in ('cabin-a', 'cabin-b', 'vary', 'light')]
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
    originals.keep({f'v-{name}.tex': CITY/'materials'/f'{name}-c.ktx' for name in SHEETS})
    make_array('v-trim.array', scanfiles)
    make_array('v-normal.array', normals)
    shade = np.fromfile(interior[3], np.uint8)
    shade[12::4] = shade[14::4] = shade[13::4]
    interior[3] = TMP/'light-shade.tex'
    shade.tofile(interior[3])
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


def tagged(role, layer, tex, cabin, worn):
    """Four bytes: shaders/bent_skin.glsl takes them apart. worn: how light and how rough wear leaves the point, 128 as new."""
    assert role < 8 and layer < 32 and tex < 64 and cabin < 4
    return role+8*layer, worn[0], tex*4+cabin, worn[1]


def worn_at(mesh, corners, name):
    vary = (TMP/f'{name}-worn.tex').read_bytes()
    w,h,_ = struct.unpack_from('<3I', vary)
    light, rough = (shades(mesh,corners,vary,w,h,None,c) for c in (0,1))
    return {i: (light[i],rough[i]) for i in light}


def shades(mesh, corners, light, w, h, sheets=None, channel=1):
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
            shine = light[12+4*(int((65535-v)*h)//65536*w + int(u*w)//65536)+channel]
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
            worn = worn_at(mesh,corners,name)
            for i in corners:
                if i not in mapping:
                    x,y,z,nx,ny,nz,_,u,v,lx,ly = RAW.unpack_from(mesh,8+RAW.size*i)
                    occlusion = shade[i]
                    mapping[i] = len(vertices)//VERT.size
                    vertices.extend(VERT.pack(x,y,z,nx,ny,nz,bone,u,1-v,*color,emit,
                                             r,m,c,occlusion,*tagged(role,layer,tex,cabin,worn[i]),lx,65535-ly,
                                             round(255*lo),round(255*hi),round(127*grain),0))
                indices.extend(INT.pack(mapping[i]))
    starts.append(len(indices)//4)
    print(f'{name}: {(starts[2]-starts[0])//3:,} triangles')
    return struct.pack('<16s3I',name.encode(),*starts)+record


def looked_round(name='halden', seat=(-.36,.19,1.18), side=128, kept=32):
    """The car as the passenger's head sees it, once: how much of each way is only
    glass, and what colour the rest is. Face.swift's sit(): six pictures round him,
    +x -x +y -y +z -z; across and down each are the two other axes in their order."""
    folder = CITY/'things'/name
    obj = json.loads((folder/'room.json').read_text())
    mesh = (folder/'room.mesh').read_bytes()
    count, items = struct.unpack_from('<2I', mesh)
    raw = np.frombuffer(mesh, [('p','<f4',3),('n','i1',4),('uv','<f4',2),('light','<u2',2)], count, 8)
    index = np.frombuffer(mesh, '<u4', items, 8+count*RAW.size)
    def plate(path):
        data = path.read_bytes()
        w,h,_ = struct.unpack_from('<3I', data)
        return np.frombuffer(data, 'u1', w*h*4, 12).reshape(h,w,4)
    light = plate(TMP/f'{name}.tex')[:,:,1]/255.
    near = .05
    deep = np.zeros((6,side,side))
    seen = np.zeros((6,side,side,4))
    seen[...,3] = 1
    dots = (np.arange(side)+.5)/side*2-1
    for part in obj['parts']:
        mat = obj['mats'][part['mat']]
        if mat['kind'] not in ('solid','cut') or part['node']=='driver':
            continue
        sheet = None
        if mat.get('c'):
            cloth = Path(mat['c']).stem[:-2]
            sheet = plate(OUT/f'v-{cloth}.tex' if cloth in SHEETS else TMP/f'{cloth}.tex')[:,:,:3]/255.
        ids = index[part['first']:part['first']+part['count']].reshape(-1,3)
        p = raw['p'][ids]-np.array(seat)
        uv = raw['uv'][ids]*[1,-1]+[0,1]
        lit = raw['light'][ids]/65535.*[1,-1]+[0,1]
        for way in range(6):
            axis, sign = way//2, 1-2*(way%2)
            a,b = [k for k in range(3) if k!=axis]
            w = p[:,:,axis]*sign
            front = (w>near).any(1)
            for t in np.flatnonzero(front):
                # Cut off what lies behind him, then a fan of what is left.
                corners = [np.array([p[t,k,a],p[t,k,b],w[t,k],*uv[t,k],*lit[t,k]]) for k in range(3)]
                shape = []
                for k in range(3):
                    one, two = corners[k], corners[(k+1)%3]
                    if one[2]>=near:
                        shape.append(one)
                    if (one[2]<near)!=(two[2]<near):
                        shape.append(one+(two-one)*(near-one[2])/(two[2]-one[2]))
                for k in range(1,len(shape)-1):
                    three = np.array([shape[0],shape[k],shape[k+1]])
                    xy = three[:,:2]/three[:,2:3]
                    lo = np.clip(np.ceil((xy.min(0)+1)*side/2-.5),0,side).astype(int)
                    hi = np.clip(np.floor((xy.max(0)+1)*side/2-.5)+1,0,side).astype(int)
                    if (hi<=lo).any():
                        continue
                    x,y = dots[lo[0]:hi[0]][None,:], dots[lo[1]:hi[1]][:,None]
                    e = xy[[1,2,0]]-xy
                    area = e[0,0]*-e[2,1]+e[0,1]*e[2,0]
                    if abs(area)<1e-12:
                        continue
                    share = [((xy[(j+2)%3,0]-xy[(j+1)%3,0])*(y-xy[(j+1)%3,1])-(xy[(j+2)%3,1]-xy[(j+1)%3,1])*(x-xy[(j+1)%3,0]))/area for j in range(3)]
                    over = 1/three[:,2]
                    z = sum(q*o for q,o in zip(share,over))
                    field = deep[way,lo[1]:hi[1],lo[0]:hi[0]]
                    hit = (np.minimum(np.minimum(share[0],share[1]),share[2])>=0)&(z>field)
                    if not hit.any():
                        continue
                    field[hit] = z[hit]
                    at = [sum(q*o*c for q,o,c in zip(share,over,three[:,n]))[hit]/z[hit] for n in range(3,7)]
                    color = np.array(mat.get('color',[1,1,1]))
                    if sheet is not None:
                        h,l = sheet.shape[:2]
                        color = color*sheet[(at[1]*h).astype(int)%h,(at[0]*l).astype(int)%l]
                    h,l = light.shape
                    shade = light[np.clip((at[3]*h).astype(int),0,h-1),np.clip((at[2]*l).astype(int),0,l-1)]
                    seen[way,lo[1]:hi[1],lo[0]:hi[0]][hit] = np.concatenate([np.broadcast_to(color,(len(shade),3))*np.minimum(1,shade*1.5)[:,None],np.zeros((len(shade),1))],1)
    step = side//kept
    seen = seen.reshape(6,kept,step,kept,step,4).mean((2,4))
    (TMP/'cabin-seen.bin').write_bytes(struct.pack('<4sI',b'SEE1',kept)+seen.astype('<f2').tobytes())
    (TMP/'cabin-seen.bin').replace(OUT/'cabin-seen.bin')
    print(f'cabin-seen.bin: {seen[...,3].mean()*100:.0f}% of what is round him is glass')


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
        stream.write(struct.pack('<4s5I',b'CAR4',len(NAMES),len(lamps),len(probes),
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
    looked_round()


if __name__=='__main__':
    main()
