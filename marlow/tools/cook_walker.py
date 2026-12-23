"""Bake the original walk and idle cloth samples, including rigid bone weights,
and what is needed to set the boots down where they were (see Gait in src/crowd.inl)."""
import json
import struct
import numpy as np
from scipy.spatial.transform import Rotation


def unfold(x):
    e=x.astype(float)/32767.
    z=1-np.abs(e).sum(-1,keepdims=True)
    xy=np.where(z<0,(1-np.abs(e[...,::-1]))*np.where(e<0,-1,1),e)
    n=np.concatenate([xy,z],axis=-1)
    return n/np.maximum(1e-7,np.linalg.norm(n,axis=-1,keepdims=True))


def walker(folder,target):
    spec=json.loads((folder/'jules.json').read_text())
    blob=(folder/'jules.bin').read_bytes()
    count=spec['walk']+spec['stand']
    track=np.frombuffer(blob,'<f4',count*9*8,spec['track']).reshape(count,9,8)
    rot=Rotation.from_quat(track[:,:,:4].reshape(-1,4)).as_matrix().reshape(count,9,3,3)
    shift=track[:,:,4:7]-np.einsum('fbij,bj->fbi',rot,spec['rest'])
    eyes=np.array(spec['eyes'])
    head=np.concatenate([rot[:,[0,2]].transpose(0,1,3,2),
                         (shift[:,[0,2]]+rot[:,[0,2]]@eyes)[:,:,None,:]],axis=2)
    meshes,ids,frames,boots=[],[],[],[]
    base=0
    for part in spec['parts']:
        mat=part['material']
        if mat in ('skin','eye','neck'):
            continue  # complete animated head replaces these surfaces
        size=part['points']
        at,length=part['index'][0]
        idx=np.frombuffer(blob,'<u4',length,at)
        assert idx.max()<size
        ids.append(idx+base)
        base+=size
        look=np.frombuffer(blob,[('uv','<u2',2),('c','u1',4),('g','u1',4)],size,part['look'])
        mesh=np.zeros((size,12),'<f4')
        mesh[:,6:8]=look['uv']/65535.
        mesh[:,8]={'parka':50,'jeans':51,'hand':52,'tint':53}[mat]
        mesh[:,10]=look['g'][:,0]/255.
        if mat=='tint':
            mesh[:,6:8]=(look['c'][:,:2]/255.)**2
            mesh[:,11]=(look['c'][:,2]/255.)**2
        meshes.append(mesh)
        if 'cloth' in part:
            data=np.frombuffer(blob,'<i2',count*size*5,part['cloth']).reshape(count,size,5)
            p=data[:,:,:3]/spec['scale']
            n=unfold(data[:,:,3:])
            boots.append(look['g'][:,1:3])
        else:
            data=np.frombuffer(blob,[('p','<i2',3),('n','<i2',2),('b','u1',4),('w','u1',4),('_','<u2')],size,part['stiff'])
            p=np.zeros((count,size,3))
            n=np.zeros_like(p)
            whole=lambda *bones: np.where(np.isin(data['b'],bones),data['w'],0).sum(1).clip(0,255).astype('u1')
            boots.append(np.stack([whole(5,7),whole(6,8)],1))
            for i in range(4):
                w=data['w'][:,i,None]/255.
                if not w.any(): continue
                b=np.where(w[:,0]>0,data['b'][:,i],0)
                r=rot[:,b]
                p+=w*(np.einsum('fvij,vj->fvi',r,data['p']/spec['scale'])+shift[:,b])
                n+=w*np.einsum('fvij,vj->fvi',r,unfold(data['n']))
        poses=np.concatenate((p*16000,n*32767),axis=2)
        assert np.isfinite(poses).all() and np.abs(p).max()<2.
        frames.append(np.rint(poses).clip(-32767,32767).astype('<i2'))
    with target.open('wb') as out:
        triangles=np.concatenate(ids)
        out.write(struct.pack('<4sIIIIff',b'WLK2',base,len(triangles),spec['walk'],spec['stand'],spec['loop'],spec['standSeconds']))
        out.write(np.concatenate(meshes).tobytes())
        out.write(triangles.astype('<u4').tobytes())
        out.write(head.astype('<f4').tobytes())
        out.write(np.concatenate(frames,axis=1).tobytes())
        out.write(np.asarray(spec['floor'],'<f4').tobytes()+np.asarray(spec['rest'],'<f4').tobytes())
        out.write(track.astype('<f4').tobytes())
        out.write(np.concatenate(boots).astype('u1').tobytes())
        # Where water leaves the hem, in every picture.
        offset,size=spec['drips']
        coat=next(part for part in spec['parts'] if 'cloth' in part)
        hem=np.frombuffer(blob,'<u4',size,offset)
        p=np.frombuffer(blob,'<i2',count*coat['points']*5,coat['cloth']).reshape(count,-1,5)[:,hem,:3]
        out.write(struct.pack('<I',size)+p.astype('<i2').tobytes())
