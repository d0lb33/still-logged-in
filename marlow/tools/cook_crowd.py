"""Compile street people from people/send.py. Share material layers, retain four
index sets, and keep cloth frames separate from the nine rigid bone tracks."""
import json
from pathlib import Path
import struct
import sys
import numpy as np
from scipy.spatial.transform import Rotation
from cook_characters import maps, CACHE, OUT


def groom(data, spec, group):
    # Ribbons are expanded towards the eye at draw time. Keep every authored
    # guide near the camera, then thin both strands and segments per index set.
    n,k = group['strands'],group['points']
    strand=np.frombuffer(data,'<i2',n*k*8,spec['strands']+group['first']*16).reshape(n,k,8)
    p=strand[:,:,:3]/60000.+spec['skull']
    tangent=np.gradient(p,axis=1)
    tangent/=np.maximum(1e-7,np.linalg.norm(tangent,axis=-1,keepdims=True))
    rand=np.random.default_rng(group['first']).random((n,1))
    tint=np.array(group.get('colour',[.03,.0125,.0062]))
    tint*=min(1.,.72/max(.01,tint[0]))
    even=.75+.25*rand
    own=.16+.75*rand**3
    grey=group.get('grey',-1)
    if grey<0:
        colour=tint*(own+(even-own)*group.get('even',0))
    else:
        share=np.clip((grey-(rand*57.31)%1)*5+.5,0,1)
        colour=(1-share)*[.02,.012,.008]*own+share*tint*even
    sky=np.maximum(0,(strand[:,:,6].astype('i1')/127.))
    # One sample at every second guide point plus the tip.
    take=np.unique(np.r_[0:k:2,k-1])
    p=p[:,take]
    t=tangent[:,take]
    g=np.zeros((n,len(take),2,12),'<f4')
    g[:,:,:,0:3]=p[:,:,None,:]
    g[:,:,:,3:6]=t[:,:,None,:]
    g[:,:,:,6:9]=colour[:,None,None,:]
    g[:,:,:,9]=sky[:,take,None]
    g[:,:,:,10]=np.interp(take,[0,k-1],group['r'])[None,:,None]*[-1,1]
    g[:,:,:,11]=rand[:,None,:]
    a=np.arange(n*len(take)*2).reshape(n,-1,2)[:,:-1,0]
    return g.reshape(-1,12), [(a[::stride,:,None]+[0,1,2,2,1,3]).ravel() for stride in (1,3,9,25)]


def person(folder, spec, layers, coats):
    data=(folder/(spec['name']+'.bin')).read_bytes()
    riders=folder.parent/'riders'
    seats=json.loads((riders/(spec['name']+'.json')).read_text())['ways']
    carbytes=(riders/(spec['name']+'.bin')).read_bytes()
    count=spec['walk']+spec['stand']
    track=np.frombuffer(data,'<f4',count*9*8,spec['track']).reshape(count,9,8)
    rot=Rotation.from_quat(track[:,:,:4].reshape(-1,4)).as_matrix().reshape(count,9,3,3)
    shift=track[:,:,4:7]-np.einsum('fbij,bj->fbi',rot,spec['rest'])
    bone=np.concatenate([rot,shift[:,:,:,None]],axis=3).astype('<f4')
    assert np.isfinite(bone).all() and spec['scale']==16000
    tmp=CACHE/(spec['name']+'.tmp')
    with tmp.open('wb') as stream:
        stream.write(struct.pack('<4sIIff',b'PPL2',spec['walk'],spec['stand'],spec['loop'],spec['standSeconds']))
        stream.write(bone.tobytes())
        stream.write(np.asarray(coats,'<f4').tobytes())
        for mode in ('cloth','stiff','hair','wheel','lap'):
            verts,frames=[],[]
            levels=[[] for _ in range(4)]
            base=0
            key=mode
            parts=[(p,data,0) for p in spec['parts']]
            if mode in seats:
                key='stiff'
                way=seats[mode]
                for value in (way['crown'],way['joints'],way['bones']):
                    stream.write(np.asarray(value,'<f4').tobytes())
                # The seated garment rig occupies joints 4..7. Head and neck
                # keep their original bind pose, transformed by joints 0..2.
                parts=[(p,carbytes,4) for p in way['parts']]+[
                    (p,data,0) for p in spec['parts']
                    if p['material'] in ('skin','neck','eye') or p['name']=='hat']
            for part,source,joint in parts:
                if key not in part: continue
                n=part['points']
                mat=part['material']
                look=np.frombuffer(source,[('uv','<u2',2),('c','u1',4),('g','u1',4)],n,part['look'])
                a=np.zeros((n,16),'<f4')
                a[:,0:2]=look['uv']/65535.
                a[:,2]=layers.index(spec['pictures'][mat][0]) if mat!='tint' else -1
                a[:,3]=spec['kinds'].get(mat,{'hand':2,'skin':2,'neck':2,'eye':4,'tint':3}.get(mat,0))
                a[:,4:7]=part.get('dye',[1]*3)
                if mat in ('tint','skin','neck','hand'):
                    a[:,4:7]*=(look['c'][:,:3]/255.)**2
                if part['name']=='jacket': a[:,4:7]=-1
                a[:,7]=look['g'][:,0]/255.
                if mode=='cloth':
                    v=np.frombuffer(data,'<i2',count*n*5,part[mode]).reshape(count,n,5)
                    packed=np.zeros((count,n,6),'<i2')
                    packed[:,:,:5]=v
                    frames.append(packed)
                else:
                    v=np.frombuffer(source,[('p','<i2',3),('n','<i2',2),('b','u1',4),('w','u1',4),('_','<u2')],n,part[key])
                    a[:,8:12]=np.where(v['w']>0,v['b']+joint,0)
                    a[:,12:]=v['w']/255.
                    assert a[:,8:12].max()<9
                    packed=np.zeros((1,n,6),'<i2')
                    packed[0,:,:3]=v['p']
                    packed[0,:,3:5]=v['n']
                    frames.append(packed)
                verts.append(a)
                for i in range(4):
                    offset,size=part['index'][min(i,len(part['index'])-1)]
                    ids=np.frombuffer(source,'<u4',size,offset)
                    assert not size or ids.max()<n
                    levels[i].append(ids+base)
                base+=n
            if mode=='hair':
                for h in spec['hair']:
                    a,ids=groom(data,spec,h)
                    verts.append(a)
                    for level,idx in zip(levels,ids): level.append(idx+base)
                    base+=len(a)
            sizes=[sum(map(len,idx)) for idx in levels]
            stream.write(struct.pack('<5I',base,*sizes))
            if mode=='hair':
                # Store only one vertex per guide point. The shader picks
                # opposite ribbon edges by index parity from a doubled buffer.
                stream.write(np.concatenate(verts)[::2].tobytes())
            else:
                stream.write(np.concatenate(verts).tobytes())
                stream.write(np.concatenate(frames,axis=1).tobytes())
            for idx in levels: stream.write(np.concatenate(idx).astype('<u4').tobytes())
    tmp.replace(OUT/('actor_'+spec['name']+'.bin'))


def cook(folder):
    CACHE.mkdir(parents=True,exist_ok=True)
    cast=[json.loads((folder/f'p{i:02}.json').read_text()) for i in range(1,11)]
    layers=list(dict.fromkeys(name for who in cast for pair in who['pictures'].values() for name in pair))
    maps('crowd',[folder/n for n in layers],512)
    coats=[next(p for p in who['parts'] if p['name']=='jacket') for who in cast]
    with (CACHE/'crowd.tmp').open('w') as meta:
        print(len(cast),len(layers),file=meta)
        for i,who in enumerate(cast):
            dyes=[]
            for change in range(4):
                donor=coats[(i+change*3)%len(cast)]
                dyes.append(np.array(donor['dye'])*donor['base']/coats[i]['base'])
            person(folder,who,layers,dyes)
            e=who['eyes']
            print(who['name'],who['pace'],e[2]-.068*who['size'],.03*who['size']-e[1],file=meta)
    (CACHE/'crowd.tmp').replace(OUT/'crowd.dat')
    print(f'{len(cast)} street people, {len(layers)} shared texture layers')


if __name__=='__main__':
    cook(Path(sys.argv[1]))
