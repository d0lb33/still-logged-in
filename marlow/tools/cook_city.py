"""Cook the city pack's tiles, lightmaps and shared PBR materials for the C++ sandbox.

Run with a Python 3 containing NumPy on an Apple silicon Mac. Only the original
pack path is read. All intermediate and final products go under marlow/build.
"""
import argparse
import json
from pathlib import Path
import struct
import subprocess

import numpy as np

MARLOW = Path(__file__).resolve().parents[1]
DEFAULT = MARLOW / 'build/input/game3d/packs/city'
BUILD = MARLOW / 'build'
CONTENT = BUILD / 'content'
STEP = BUILD / 'city'
VTX = np.dtype([('xyz','<f4',3), ('normal','i1',4), ('uv','<f4',2), ('lm','<u2',2)])
FAR = np.dtype([('xyz','<f4',3), ('lm','<u2',2)])
PART = struct.Struct('<4I12f')
STYLES = ['tar', 'white', 'yellow', 'setts', 'slab']
KINDS = ['solid', 'cut', 'road', 'glow', 'rooms', 'glass', 'far']


def material_limit(path):
    # Tiles share all these textures. Reserve extra detail for readable signs.
    name = Path(path).stem
    if name == 'street_leaves-c':        # teeth and twigs a few pixels wide: smaller they melt into blobs
        return 2048
    if name.startswith('city_rooms-'):
        return 1536
    if name.startswith(('city_', 'street_sheet', 'shops_', 'traffic_sheet')):
        return 1024 if name.endswith('-c') else 512
    if name.endswith('-s'):
        return 384
    return 512


def plan(city):
    c = json.loads((city / 'city.json').read_bytes())
    boxes = {b['name']:b['box'] for b in c['blocks']}
    index = [struct.pack('<I',len(c['tiles']))]
    rooms = {}
    paths = set()
    for tile in c['tiles']:
        if not tile.replace('_','').isalnum() or len(tile.encode('ascii'))>=24 or tile in rooms:
            raise ValueError(f'Invalid or duplicate city tile {tile!r}')
        index.append(struct.pack('<24s4f',tile.encode('ascii'),*boxes[tile]))
        rooms[tile] = json.loads((city / 'tiles' / tile / 'room.json').read_bytes())
        for m in rooms[tile]['mats'].values():
            for key in ('c','s'):
                if key in m:
                    paths.add(m[key])
    return rooms, {path:i+1 for i,path in enumerate(sorted(paths))}, b''.join(index)


def cook_textures(city, rooms, ids):
    jobs = []
    for path, i in ids.items():
        jobs.append((city / path, CONTENT / f'c_{i}.tex', material_limit(path), 'material'))
    for tile in rooms:
        folder = city / 'tiles' / tile
        jobs.append((folder / 'light.ktx', CONTENT / f't_{tile}.tex', 2048, 'light'))
        jobs.append((folder / 'far.ktx', STEP / f'{tile}.tex', 512, 'radiance'))
    jobs_file = STEP / 'jobs.tsv'
    jobs_file.write_text(''.join('\t'.join(map(str,job))+'\n' for job in jobs))
    source = MARLOW / 'tools/cook_city.swift'
    tool = BUILD / 'cook_city'
    if not tool.is_file() or source.stat().st_mtime > tool.stat().st_mtime:
        subprocess.run(['swiftc', '-module-cache-path', BUILD/'swift-modules', source, '-o',tool], check=True)
    subprocess.run([tool, jobs_file], check=True)


def load_mesh(path, attributes):
    raw=path.read_bytes()
    nv,ni=struct.unpack_from('<II', raw)
    end=8+nv*attributes.itemsize
    if not nv or not ni or ni%3 or len(raw)!=end+4*ni:
        raise ValueError(f'Invalid source mesh: {path}')
    v=np.frombuffer(raw,attributes,count=nv,offset=8)
    index=np.frombuffer(raw,'<u4',count=ni,offset=end)
    if index.max()>=nv or not np.isfinite(v['xyz']).all():
        raise ValueError(f'Invalid geometry in {path}')
    return v,index


def emit(path, vertices, index, parts):
    if len(vertices)==0 or len(index)==0 or int(index.max())>=len(vertices):
        raise ValueError(f'Bad mesh after conversion: {path}')
    # Bake tight bounds for each material cluster so the renderer can cull
    # behind the camera and honour distance limits within a large block.
    bounded=[]
    for part in parts:
        start,count=struct.unpack_from('<II',part)
        xyz=vertices['xyz'][index[start:start+count]]
        bounded.append(part + struct.pack('<6f',*xyz.min(0),*xyz.max(0)))
    with path.open('wb') as out:
        out.write(struct.pack('<III',len(vertices),len(index),len(parts)))
        out.writelines(bounded)
        out.write(vertices.astype(VTX,copy=False).tobytes())
        out.write(index.astype('<u4',copy=False).tobytes())


def make_part(first,count,m,ids,reach):
    # Same R/G roughness range, metallic fraction, normal scale and material tint
    # as the native renderer, carried once per draw rather than per vertex.
    kind=KINDS.index(m['kind'])
    rgb=m.get('color',[1.,1.,1.])
    rough=m.get('rough',[.5,.5])
    emission=m.get('emit') or [0]
    coat=m.get('coat',m.get('dirt',0))
    style=STYLES.index(m.get('style','tar'))
    return PART.pack(first,count,ids.get(m.get('c'),0),ids.get(m.get('s'),0),
                     *rgb,kind,*rough,m.get('metal',0),m.get('normal',1),
                     emission[0],style,coat,reach)


def make_near(tile,folder,room,ids):
    raw,index=load_mesh(folder/'room.mesh',VTX)
    v=raw.copy()
    v['uv'][:,1]=1-v['uv'][:,1]
    v['lm'][:,1]=65535-v['lm'][:,1]
    groups={}
    road={}
    coverage=np.zeros(len(index),dtype=np.bool_)
    for p in room['parts']:
        key=p['mat']
        m=room['mats'][key]
        first=p['first']
        end=first+p['count']
        if first<0 or end>len(index) or p['count']%3 or coverage[first:end].any():
            raise ValueError(f'Bad batch {p} in tile {tile}')
        coverage[first:end]=True
        indices=index[first:end]
        # Group by material and distance band so the nearby block costs tens
        # of draw calls, rather than a draw for each fire escape and window.
        reach=p.get('reach',0)
        band=0 if reach==0 else 45 if reach<=45 else 90 if reach<=90 else 200 if reach<=200 else reach
        # Keep low-poly batches together. Split the richer surfaces spatially.
        cluster=(tuple(int((a+b)//68) for a,b in zip(p['lo'][:2],p['hi'][:2]))
                 if band or end-first>=480 else (0,0))
        groups.setdefault((KINDS.index(m['kind']),key,band,cluster),[]).append(indices)
        if m['kind']=='road' or key=='Granite kerb':
            road.setdefault(m.get('style','slab'),[]).append(indices)

    if not coverage.all():
        raise ValueError(f'Unassigned triangles in {tile}')
    order=[]
    parts=[]
    offset=0
    for (_,key,reach,_),group in sorted(groups.items()):
        count=sum(len(g) for g in group)
        parts.append(make_part(offset,count,room['mats'][key],ids,reach))
        order.extend(group)
        offset+=count
    emit(CONTENT/f't_{tile}.bin',v,np.concatenate(order),parts)
    return v,road,len(index)//3,len(parts)


def tex_level(path,extent):
    data=path.read_bytes()
    width,height,levels=struct.unpack_from('<III',data)
    offset=12
    for _ in range(levels):
        if width==extent and height==extent:
            return np.frombuffer(data,dtype=np.uint8,offset=offset,count=width*height*4).reshape(height,width,4)
        offset+=width*height*4
        width=max(1,width//2)
        height=max(1,height//2)
    raise ValueError(f'Missing {extent} level in {path}')


# The source far meshes only represent the buildings. Fill the gap between
# them with actual road surfaces, using a small strip of dimmed lightmap at
# the bottom of their atlas. This keeps each distant tile to one draw call.
REGIONS={
    'tar':   (0,512,256,(.045,.045,.052)),
    'slab':  (256,512,128,(.098,.095,.088)),
    'setts': (384,512,128,(.072,.070,.070)),
    'white': (256,640,128,(.24,.23,.22)),
    'yellow':(384,640,128,(.25,.12,.022))
}


def far_texture(tile):
    atlas=np.empty((768,512,4),np.uint8)
    atlas[:512]=tex_level(STEP/f'{tile}.tex',512)
    light=tex_level(CONTENT/f't_{tile}.tex',256)
    rgb=np.exp2(light[:,:,:3].astype('f')*(16/255))-1
    small=rgb.reshape((128,2,128,2,3)).mean((1,3))
    for x,y,size,tint in REGIONS.values():
        source=rgb if size==256 else small
        patch=atlas[y:y+size,x:x+size]
        patch[:,:,:3]=np.rint(np.log2(1+source*np.array(tint,dtype='f'))*(255/16)).clip(0,255)
        patch[:,:,3]=255
    # Box filter the radiance atlas in linear light. The last level is 1x1.
    with (CONTENT/f'f_{tile}.tex').open('wb') as out:
        out.write(struct.pack('<III',512,768,10))
        out.write(atlas.tobytes())
        lum=np.exp2(atlas[:,:,:3].astype('f')*(16/255))
        for _ in range(9):
            h,w=lum.shape[:2]
            h//=2
            w//=2
            lum=lum[:h*2].reshape((h,2,w,2,3)).mean((1,3))
            encoded=np.empty((h,w,4),dtype=np.uint8)
            encoded[:,:,:3]=np.rint(np.log2(lum)*(255/16)).clip(0,255)
            encoded[:,:,3]=255
            out.write(encoded.tobytes())


def make_far(tile,folder,v,road):
    far,index=load_mesh(folder/'far.mesh',FAR)
    block=np.zeros(len(far),VTX)
    block['xyz']=far['xyz']
    block['normal'][:,2]=127
    block['lm'][:,0]=far['lm'][:,0]
    block['lm'][:,1]=np.rint((65535-far['lm'][:,1])*(512/768))
    chunks=[block]
    indices=[index]
    base=len(block)
    for style,groups in road.items():
        x,y,size,_=REGIONS[style]
        selection,remap=np.unique(np.concatenate(groups),return_inverse=True)
        patch=v[selection]
        uv=patch['lm'].astype('f')/65535
        # Keep a texel on each edge for mip filtering.
        patch['lm']=np.rint(((x+1,y+1)+uv*(size-2))*(65535/np.array([512,768])))
        chunks.append(patch)
        indices.append(remap.astype('<u4')+base)
        base+=len(patch)
    all_indices=np.concatenate(indices)
    emit(CONTENT/f'f_{tile}.bin',np.concatenate(chunks),all_indices,
         [make_part(0,len(all_indices),{'kind':'far'},{},0)])
    far_texture(tile)
    return len(all_indices)//3


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('city',type=Path,nargs='?',default=DEFAULT)
    parser.add_argument('--mesh-only',action='store_true',help='reuse previously decoded KTX files')
    args=parser.parse_args()
    city=args.city.resolve()
    CONTENT.mkdir(exist_ok=True,parents=True)
    STEP.mkdir(exist_ok=True,parents=True)
    rooms,ids,manifest=plan(city)
    if not args.mesh_only:
        cook_textures(city,rooms,ids)
    triangles=distant=0
    for tile,room in rooms.items():
        folder=city/'tiles'/tile
        v,road,count,draws=make_near(tile,folder,room,ids)
        far=make_far(tile,folder,v,road)
        triangles+=count
        distant+=far
        print(f'{tile:15s} {count:7,d} triangles in {draws:4d} batches, {far:6,d} far')
    (CONTENT/'tiles.bin').write_bytes(manifest)
    print(f'Cooked {len(rooms)} tiles, {len(ids)} materials, {triangles:,} triangles and {distant:,} far triangles')


if __name__=='__main__':
    main()
