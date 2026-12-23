"""Compile street people from people/send.py and people/sit.py.

Usage: tools/cook_crowd.py /path/to/game3d/packs/people/walkers
Every one of them is written twice: actor_pNN_far.bin, what is seen from some metres
away, and actor_pNN_near.bin, all there is. Close by, on devices that read ASTC,
they wear the original pictures (actor_wear_*.astc); everywhere else the shared
array actor_crowd_maps.bin. Jules and Sam (actor_jules_body.bin, actor_sam_body.bin)
come whole, with what else they can do: a run, hands in the pockets, and where their
joints are, for hands and boots that are put somewhere. Their cloth is moved by the
processor. Where ASTC is not read they wear actor_worn_*.bin. src/crowd.inl reads all of it."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import numpy as np
from PIL import Image
from cook_characters import maps, CACHE, OUT

STIFF = [('p','<i2',3),('n','<i2',2),('b','u1',4),('w','u1',4),('_','<u2')]
KINDS = {'hand':2,'skin':2,'neck':2,'eye':4,'tint':3}
BUST = ('skin','neck','eye')
FRIENDS = ('jules','sam')
HAIR = {'hair':0,'brow':1,'lash':2,'beard':3}


def bust(part): return part['material'] in BUST or part['name']=='hat'


def native(source,name=None):
    # The original blocks with a short header: width, height, mips, GL format.
    # Cloth stays 6x6. Skin and eyes are 5x5, which sokol has no name for, and the folds
    # of the seated clothes are written for light of any strength: 4x4.
    def fields(ktx): return struct.unpack_from('<13I',ktx,12)
    ktx=source.read_bytes()
    dst=OUT/f'actor_wear_{name or source.stem}.astc'
    if dst.is_file() and dst.stat().st_mtime>source.stat().st_mtime: return
    if fields(ktx)[4] in (0x93b2,0x93d2) or source.stem=='light':
        size,srgb=fields(ktx)[6],fields(ktx)[4]==0x93d2
        maps('wear',[source],size,single=True,srgb=srgb)
        plate=OUT/'actor_wear.bin'
        pixels=np.frombuffer(plate.read_bytes(),'u1',size*size*4,12).reshape(size,size,4)
        plate.unlink()
        Image.fromarray(pixels[:,:,:3]).save(CACHE/'wear.png')
        gamma=['--srgb_format','--gamma_in=sRGB','--gamma_out=sRGB'] if srgb else []
        subprocess.run(['xcrun','TextureConverter','--compression_format=ASTC4x4','--compression_quality=Normal',
                        f'--max_mipmaps={size.bit_length()}','--mipmap_filter=Box','--wrap_mode=Clamp',*gamma,
                        f"--output={CACHE/'wear.ktx'}",CACHE/'wear.png'],check=True,stdout=subprocess.DEVNULL)
        ktx=(CACHE/'wear.ktx').read_bytes()
    h=fields(ktx)
    kind,width,height,levels,skip=h[4],h[6],h[7],h[11],h[12]
    side={0x93b0:4,0x93d0:4,0x93b4:6,0x93d4:6}[kind]
    out,at=bytearray(struct.pack('<4I',width,height,levels,kind)),64+skip
    for level in range(levels):
        size=struct.unpack_from('<I',ktx,at)[0]
        w,hh=max(1,width>>level),max(1,height>>level)
        assert size==16*((w+side-1)//side)*((hh+side-1)//side),source
        out+=ktx[at+4:at+4+size]
        at+=4+size
    assert at==len(ktx),source
    (CACHE/'wear.tmp').write_bytes(out)
    (CACHE/'wear.tmp').replace(dst)


def plain(source,name=None):
    # The same picture for everybody else's devices. Heads are seen from behind or
    # some metres off like this: close by the finished one takes their place.
    size={'skin':512,'neck':512,'eye':256}.get(source.stem.split('_')[-1].split('-')[0],256 if source.stem.startswith('eye') else 1024)
    dst=OUT/f'actor_worn_{name or source.stem}.bin'
    if dst.is_file() and dst.stat().st_mtime>source.with_suffix('.ktx').stat().st_mtime: return
    maps(f'worn_{name or source.stem}',[source.with_suffix('.ktx')],size,single=True,srgb=source.stem.endswith('-c'))


def planes(frames):
    """Every number of the cloth, picture after picture, as the difference from the
    picture before, low bytes and high bytes apart: the same, but it packs well."""
    x=np.ascontiguousarray(frames[:,:,:5].transpose(2,0,1))      # channel, picture, point
    d=np.diff(x,axis=1,prepend=np.zeros_like(x[:,:1])).astype('<i2')
    d[:,0]=np.diff(x[:,0],axis=1,prepend=np.zeros_like(x[:,0,:1]))
    b=d.view('u1').reshape(*d.shape,2)
    return b[...,0].tobytes()+b[...,1].tobytes()


def fibres(raw,n,k,skull):
    """Both edges of n ribbons: where they are as they walk and as they stand,
    which way they run there, and how open the sky is to them."""
    s=np.frombuffer(raw,[('a','<i2',3),('b','<i2',3),('sh','i1',4)],n*k).reshape(n,k)
    out=np.zeros((n,k,2),[('a','<i2',4),('b','<i2',4),('sh','i1',4),('ta','i1',4),('tb','i1',4)])
    rnd=np.random.default_rng(n*k).random(n)
    for key,run in (('a','ta'),('b','tb')):
        p=s[key].astype('f8')
        t=np.gradient(p,axis=1)
        t/=np.maximum(1e-7,np.linalg.norm(t,axis=-1,keepdims=True))
        out[key][...,:3]=s[key][:,:,None,:]
        out[run][...,:3]=np.rint(t*127)[:,:,None,:]
    out['a'][...,3]=np.array([-32767,32767])
    out['b'][...,3]=np.rint(rnd*32767)[:,None,None]
    out['ta'][...,3]=np.rint(np.linspace(0,1,k)*127)[None,:,None]
    out['sh']=np.maximum(s['sh'],-127)[:,:,None,:]
    return out.tobytes()


def person(folder,spec,layers,coats,near,friend=False):
    data=(folder/(spec['name']+'.bin')).read_bytes()
    riders=folder.parent/'riders'
    seats=json.loads((riders/(spec['name']+'.json')).read_text())['ways']
    carbytes=(riders/(spec['name']+'.bin')).read_bytes()
    more={m['name']:m for m in spec.get('more') or []} if friend else {}
    count=spec['walk']+spec['stand']+sum(m['count'] for m in more.values())
    finest=0 if near else 1
    assert spec['scale']==16000 and len(spec['rest'])==9
    names=[*spec['pictures'],'tint']
    out=bytearray(struct.pack('<4s2I3f',b'PPL4',spec['walk'],spec['stand'],spec['loop'],spec['standSeconds'],spec['size']))
    out+=struct.pack('<If',friend,spec.get('pace') or 1.3)
    for name in ('run','pocket'):
        m=more.get(name,dict(first=0,count=0,seconds=1,loop=1))
        out+=struct.pack('<2I2f',m['first'],m['count'],m['seconds'],m['loop'])
    for value,n in ((spec['skull'],3),(spec['eyes'],3),(spec['floor'],9),(spec['rest'],27),(coats,12)):
        a=np.asarray(value,'<f4').ravel()
        assert a.size==n
        out+=a.tobytes()
    out+=data[spec['track']:spec['track']+count*9*8*4]
    out+=struct.pack('<I',len(names))
    for mat in names:
        pair=(spec['pictures'].get(mat,[])+['',''])[:2]
        for name in pair: out+=Path(name).stem.encode().ljust(32,b'\0')
    coat=next(p for p in spec['parts'] if 'cloth' in p)
    for mode in ('cloth','stiff','wheel','lap'):
        source,joint,key=data,0,'cloth' if mode=='cloth' else 'stiff'
        if mode in seats:
            # The seated clothes hang on joints 4..7; head and neck are the walker's own.
            way,source,joint=seats[mode],carbytes,4
            parts=way['parts']
            for value,n in ((way['crown'],1),(way['joints'],9),(way['bones'],36)):
                a=np.asarray(value,'<f4').ravel()
                assert a.size==n
                out+=a.tobytes()
        else: parts=[p for p in spec['parts'] if key in p]
        # Head and hat first: in a car nothing else of this list is drawn.
        parts=sorted(parts,key=lambda p:(not bust(p),names.index(p['material'])))
        groups,verts,frames,levels,arms,base=[],[],[],[[] for _ in range(4)],[],0
        for part in parts:
            n,mat=part['points'],part['material']
            lists=[np.frombuffer(source,'<u4',size,offset) for offset,size in part['index']]
            lists=[lists[min(max(i,finest),len(lists)-1)] for i in range(4)]
            wet=np.frombuffer(data,'<u4',spec['drips'][1],spec['drips'][0]) if friend and part is coat else np.zeros(0,'<u4')
            used=np.unique(np.concatenate([*lists,wet])).astype(int)
            if not len(used): continue
            place=np.zeros(n,'<u4');place[used]=np.arange(len(used))
            group=(names.index(mat),bust(part))
            if not groups or groups[-1]!=group:
                groups.append(group)
                for level in levels: level.append([])
            look=np.frombuffer(source,[('uv','<u2',2),('c','u1',4),('g','u1',4)],n,part['look'])[used]
            a=np.zeros((len(used),16),'<f4')
            a[:,0:2]=look['uv']/65535.
            # Below zero: no picture, and how rough it is.
            a[:,2]=(0 if friend else layers.index(spec['pictures'][mat][0])) if mat!='tint' else -1-look['c'][:,3]/255.
            # The kind of stuff, and how many metres its picture is across.
            a[:,3]=spec['kinds'].get(mat,KINDS.get(mat,0))+spec['metres'].get(mat,1)/4
            a[:,4:7]=part.get('dye') or [1]*3
            if mat in ('tint','skin','neck','hand'): a[:,4:7]*=(look['c'][:,:3]/255.)**2
            if mat=='hand': a[:,4:7]*=.72  # cold and wet
            if part['name']=='jacket': a[:,4:7]=-1
            a[:,7]=look['g'][:,0]/255.
            arms.append(look['g'][:,1:4])
            if len(wet): hem=place[wet]+base
            if mode=='cloth':
                a[:,12:14]=look['g'][:,1:3]/255.  # how much it goes with the left and the right boot
                packed=np.zeros((count,len(used),6),'<i2')
                packed[:,:,:5]=np.frombuffer(data,'<i2',count*n*5,part[key]).reshape(count,n,5)[:,used]
            else:
                v=np.frombuffer(source,STIFF,n,part[key])[used]
                a[:,8:12]=np.where(v['w']>0,v['b']+joint,0)
                a[:,12:]=v['w']/255.
                assert a[:,8:12].max()<9
                # Jules's and Sam's hands come twice: hanging, and closed round something.
                packed=np.zeros((2 if friend and mode=='stiff' else 1,len(used),6),'<i2')
                for i,at in enumerate((part[key],part.get('grip',part[key]))[:len(packed)]):
                    v=np.frombuffer(source,STIFF,n,at)[used]
                    packed[i,:,:3]=v['p'];packed[i,:,3:5]=v['n']
            verts.append(a);frames.append(packed)
            for level,ids in zip(levels,lists): level[-1].append(place[ids]+base)
            base+=len(used)
        out+=struct.pack('<2I',base,len(groups))
        for i,(mat,head) in enumerate(groups):
            out+=struct.pack('<6I',mat,head,*(sum(map(len,level[i])) for level in levels))
        verts,frames=np.concatenate(verts),np.concatenate(frames,axis=1)
        lists=[np.concatenate(sum(level,[])).astype('<u4') for level in levels]
        if friend and mode=='cloth':
            # What is seen from far off comes first, so that from there only that much is moved.
            rank=np.zeros(base,int)
            for i,ids in enumerate(lists): rank[ids]=np.maximum(rank[ids],i)
            rank[hem]=3
            order=np.argsort(-rank,kind='stable');place=np.empty(base,'<u4');place[order]=np.arange(base)
            verts,frames,lists,hem=verts[order],frames[:,order],[place[ids] for ids in lists],place[hem]
            verts[:,12:14]=0  # the boots have been seen to
            limbs=np.frombuffer(data,'<f4',count*48,spec['limbs']).reshape(count,12,4)[:,:,:3]
            palms=np.asarray(spec['palms'],'<f4')
            assert palms.shape==(2,9)
            out+=struct.pack('<4I',*((rank>=i).sum() for i in range(4)))+limbs.tobytes()+palms.tobytes()
            out+=np.concatenate(arms)[order].tobytes()+struct.pack('<I',len(hem))+hem.astype('<u4').tobytes()
        out+=verts.tobytes()+(planes(frames) if friend and mode=='cloth' else frames.tobytes())
        out+=b''.join(ids.tobytes() for ids in lists)
    # Hairs: those that show most come first, so any number of them is a prefix.
    locks=[(HAIR[h['kind']],h,data,spec['strands']+h['first']*16) for h in spec['hair']]
    for i,mode in enumerate(('wheel','lap')):
        if seats[mode].get('strands'):  # the same hairs as they lie under a hood in a car
            offset,n=seats[mode]['strands']
            locks.append((4+i,{**next(h for h in spec['hair'] if h['kind']=='hair'),'all':spec['hair'][0]['strands'],'strands':n},carbytes,offset))
    out+=struct.pack('<I',len(locks))
    for kind,h,source,offset in locks:
        n=h['strands']
        if not near: n=min(n,(int(n*(.12 if kind==0 else .5))+15)//16*16) if kind<4 else min(n,640)
        n=n//16*16
        grey=-1. if h.get('grey') is None else h['grey']
        out+=struct.pack('<4I7f',kind,h['points'],n,h.get('all',h['strands']),*h['r'],*h.get('colour',[.03,.0125,.0062]),grey,h.get('even') or 0)
        out+=fibres(source[offset:offset+n*h['points']*16],n,h['points'],spec['skull'])
    # Where water leaves the hem, in every picture.
    if friend: return save(out,f"actor_{spec['name']}_body.bin")
    offset,n=spec['drips']
    ids=np.frombuffer(data,'<u4',n,offset)
    p=np.frombuffer(data,'<i2',count*coat['points']*5,coat['cloth']).reshape(count,-1,5)[:,ids,:3]
    out+=struct.pack('<I',n)+p.astype('<i2').tobytes()
    return save(out,f"actor_{spec['name']}_{'near' if near else 'far'}.bin")


def save(out,name):
    tmp=CACHE/(name+'.tmp')
    tmp.write_bytes(out)
    tmp.replace(OUT/name)
    return len(out)


def friends(folder):
    for name in FRIENDS:
        who=json.loads((folder/f'{name}.json').read_text())
        for pair in who['pictures'].values():
            for picture in pair:
                native(folder/picture);plain(folder/picture)
        dye=next(p for p in who['parts'] if p['name']=='jacket').get('dye') or [1]*3
        print(name,f"{person(folder,who,[],[dye]*4,True,True)/1e6:.1f} MB")
    # What Sam wears in the car is another cut of it, with pictures of its own.
    seat=folder.parents[1]/'city/things/sam_seat'
    for stem in [f'{part}-{side}' for part in ('jacket','trousers','bits','hands') for side in 'cs']+['light']:
        native(seat/f'{stem}.ktx',f'seat_{stem}');plain(seat/f'{stem}.ktx',f'seat_{stem}')


def cook(folder):
    CACHE.mkdir(parents=True,exist_ok=True)
    cast=[json.loads((folder/f'p{i:02}.json').read_text()) for i in range(1,11)]
    layers=list(dict.fromkeys(name for who in cast for pair in who['pictures'].values() for name in pair))
    maps('crowd',[folder/n for n in layers],512)
    for name in layers: native((folder/name).with_suffix('.ktx'))
    coats=[next(p for p in who['parts'] if p['name']=='jacket') for who in cast]
    friends(folder)
    with (CACHE/'crowd.tmp').open('w') as meta:
        print(len(cast),len(layers),file=meta)
        for i,who in enumerate(cast):
            dyes=[]
            for change in range(4):
                donor=coats[(i+change*3)%len(cast)]
                dyes.append(np.array(donor['dye'])*donor['base']/coats[i]['base'] if change else coats[i]['dye'])
            sizes=[person(folder,who,layers,dyes,near) for near in (False,True)]
            print(who['name'],*(f'{n/1e6:.1f} MB' for n in sizes))
            e=who['eyes']
            print(who['name'],who['pace'],e[2]-.068*who['size'],.03*who['size']-e[1],file=meta)
    (CACHE/'crowd.tmp').replace(OUT/'crowd.dat')
    print(f'{len(cast)} street people, {len(layers)} shared texture layers')


if __name__=='__main__':
    cook(Path(sys.argv[1]))
