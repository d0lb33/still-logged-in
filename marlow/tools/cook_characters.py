#!/usr/bin/env python3
"""Bake Voicemail's original wardrobe, face rig and hands to portable vertex buffers.

Usage: tools/cook_characters.py /path/to/game3d/packs/city
Uses numpy, scipy, and the same Metal texture decoder as cook_cars.py.
The wardrobe and hands come from CITY_PACK/things. The head and performances
come from the same game3d tree, or point STORY_ROOT at that directory.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import struct
import subprocess
import zlib

import numpy as np
from scipy.sparse import csr_matrix
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'build/actor'
OUT = ROOT / 'build/content'


def maps(name, images, size=1024, single=False, srgb=False):
    helper = ROOT / 'build/cook_vehicle_textures'
    source = ROOT / 'tools/cook_vehicle_textures.swift'
    if not helper.is_file() or helper.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(['swiftc', '-module-cache-path', ROOT / 'build/vmodules', source, '-o', helper], check=True)
    files, jobs = [], []
    levels = size.bit_length()
    mode = 'srgb' if srgb else 'linear'
    suffix = '-srgb' if srgb else ''
    # Distinct cache keys keep the old linear plates usable for unmarked packs.
    header = struct.pack('<3I', size, size, levels | (0x80000000 if srgb else 0))
    expected = len(header) + sum(4 * (size >> i) ** 2 for i in range(levels))

    def valid(plate):
        if not plate.is_file() or plate.stat().st_size != expected:
            return False
        with plate.open('rb') as stream:
            return stream.read(len(header)) == header

    for src in images:
        src = src.with_suffix('.ktx')
        dst = CACHE / f'{src.parent.name}-{src.stem}-{size}{suffix}.tex'
        files.append(dst)
        if not valid(dst) or dst.stat().st_mtime < max(src.stat().st_mtime, helper.stat().st_mtime):
            jobs.append(f'{src}\t{dst}\t{size}\t{levels}\t{mode}\n')
    if jobs:
        spec = CACHE / 'textures.tsv'
        spec.write_text(''.join(jobs))
        subprocess.run([helper, spec], check=True)
    for plate in files:
        if not valid(plate):
            raise ValueError(f'Invalid {mode} texture plate: {plate}')
    if single:
        assert len(files) == 1
        from shutil import copyfile
        copyfile(files[0], CACHE / f'{name}.tmp')
        (CACHE / f'{name}.tmp').replace(OUT / f'actor_{name}.bin')
        return
    scratch = CACHE / f'{name}_maps.tmp'
    with scratch.open('wb') as out:
        out.write(struct.pack('<4I', size, size, levels, len(files)))
        offset = 12
        for level in range(levels):
            length = 4 * (size >> level) ** 2
            for f in files:
                with f.open('rb') as src:
                    src.seek(offset)
                    data = src.read(length)
                    assert len(data) == length
                    out.write(data)
            offset += length
    scratch.replace(OUT / f'actor_{name}_maps.bin')


def face_maps(source):
    for stem, resolution in [('skin-c', 4096), ('neck-c', 2048), ('eye', 1024)]:
        maps(source.name+'_'+stem, [source / stem], resolution, single=True, srgb=True)
    for stem in ['skin-s', 'neck-s', 'crease0', 'crease1']:
        maps(source.name+'_'+stem, [source / stem], 4096 if stem=='skin-s' else 2048, single=True)


def textures():
    maps('jules', [THINGS / 'hands_jules' / n for n in ['color', 'shape']])
    face_maps(SAM)
    face_maps(JULES)
    walkers=JULES.parent / 'walkers'
    pictures=json.loads((walkers / 'jules.json').read_text())['pictures']
    maps('walker', [walkers / name for part in ('parka','jeans','hand') for name in pictures[part]])
    images = []
    for pose in ['stand', 'look', 'seat']:
        images += [THINGS / f'sam_{pose}' / f'{s}-c' for s in ['jacket', 'trousers', 'bits']]
    images += [THINGS / 'sam_seat/hands-c', THINGS / 'hands_sam/color']
    maps('sam', images)


def packed(path):
    info = json.loads(path.with_suffix('.json').read_text())
    blob = path.with_suffix('.bin').read_bytes()

    def array(name, dtype):
        spec = info['arrays'][name]
        return np.frombuffer(blob, dtype, spec['count'], offset=spec['at'])
    return info, array


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-10)


class Mesh:
    def __init__(self):
        self.vertices, self.triangles, self.count = [], [], 0

    def part(self, p, n, uv, mat, indices, turn=0., sky=1., more=0.):
        data = np.empty((len(p), 12), np.float32)
        data[:, :3], data[:, 3:6], data[:, 6:8] = p, n, uv
        data[:, 8], data[:, 9], data[:, 10], data[:, 11] = mat, turn, sky, more
        self.vertices.append(data)
        self.triangles.append(np.asarray(indices, np.uint32).ravel() + self.count)
        self.count += len(p)

    def write(self, out):
        v, i = np.concatenate(self.vertices), np.concatenate(self.triangles)
        assert i.max() < len(v) and np.isfinite(v).all()
        out.write(struct.pack('<II', len(v), len(i)))
        out.write(v.astype('<f4', copy=False).tobytes())
        out.write(i.astype('<u4', copy=False).tobytes())


def face(out, source):
    """Factor subdivision out of the runtime. Keep independent sparse position
    and normal changes, so any pair of performances can be blended on the fly."""
    info, read = packed(source / 'face')
    stencil = read('stencil', [('i', '<u2'), ('w', '<f2', 3)])
    starts = read('starts', '<u4')
    cage = read('cage', '4<f4')
    ops = []
    for k in range(3):
        w = stencil['w'][:, k].astype(np.float32)
        w[starts[:-1]] += (1 if not k else 0) - np.add.reduceat(w, starts[:-1])
        ops.append(csr_matrix((w, stencil['i'], starts), shape=(info['points'], len(cage))))
    pos, u, v = ops
    p, t, b = [op @ cage[:, :3] for op in ops]
    n = unit(np.cross(b, t))
    turn = np.clip(pos @ cage[:, 3], 0, 1)
    fixed = read('fixed', [('uv', '<f4', 2), ('sh', '<f2', 9), ('more', 'u1', 4), ('hand', 'i1', 2)])
    ids = read('index', '3<u4').ravel()
    mat = np.zeros(len(p))
    for k, (start, count) in info['draws'].items():
        # The tear meniscus uses a separate transparent pass in Metal.
        if k != 'tear':
            mat[ids[start:start+count]] = {'skin': 0, 'neck': 2, 'mouth': 16, 'socket': 16,
                                           'gum': 17, 'tongue': 17, 'teeth': 18}[k]
    mesh = Mesh()
    sky = np.clip(fixed['sh'][:, 0].astype(float) / .282095, .14, 1.)
    sky *= 1. - .9 * np.clip(fixed['hand'][:, 0] / 127., 0., 1.)
    # Face-only: keep translucency and the wet lip/eyelid mask together.
    wet_thin = fixed['more'][:, 1].astype(int) * 256 + fixed['more'][:, 0]
    mesh.part(p, n, fixed['uv'], mat, ids[:info['draws']['tear'][0]], turn, sky, wet_thin / 65535.)
    # Preserve the separate material ID for the transparent eyelid margin.
    start, count = info['ranges']['tear']
    mesh.vertices[0][start:start + count, 8] = 48
    # Teeth have no UVs or skin masks. Use these slots for linear enamel
    # colours and the eight animated lip landmarks, without changing SAM1.
    teeth = np.flatnonzero(mat == 18)
    enamel = (fixed['more'][teeth, :3].astype(np.float32) / 255.) ** 2
    mesh.vertices[0][teeth, 6:8] = enamel[:, :2]
    mesh.vertices[0][teeth, 10] = enamel[:, 2]
    mesh.vertices[0][teeth, 11] = 0.
    landmarks = read('lips', '<u4').astype(np.float32)
    assert landmarks.size == 8 and max(landmarks) < len(p)
    mesh.vertices[0][teeth[:8], 11] = -1. - landmarks
    balls = read('ball', '4<f4')[:, :3]
    centers = np.repeat([b['at'] for b in info['balls']], [b['count'] for b in info['balls']], axis=0)
    mesh.part(balls + centers, unit(balls), balls[:, (0, 2)], 4, read('ballindex', '3<u4'), 1.)
    mesh.write(out)
    out.write(centers[[0, -1]].astype('<f4').tobytes())

    shapes = read('shapes', '<u4')
    changes = read('shape', [('d', '<i2', 3), ('s', '<u2')])
    affected = np.repeat(np.arange(len(cage)), np.diff(shapes).astype(int))
    assert len(info['shapes']) == 60 and info['shapes'][20] == 'eyeLookOut_L'
    for k in range(len(info['shapes'])):
        which = changes['s'] == k
        d = np.zeros((len(cage), 3), np.float32)
        d[affected[which]] = changes['d'][which] * (.05 / 32767.)
        dp = pos @ d
        dn = unit(np.cross(b + v @ d, t + u @ d)) - n
        i = np.flatnonzero((np.abs(dp).max(1) > 2.e-6) | (np.abs(dn).max(1) > .008))
        delta = np.zeros(len(i), [('i', '<u4'), ('d', '<i2', 3), ('n', '<i2', 3)])
        delta['i'], delta['d'], delta['n'] = i, np.rint(dp[i] * 500000).clip(-32767, 32767), np.rint(dn[i] * 16000)
        out.write(struct.pack('<I', len(delta)))
        out.write(delta.tobytes())

    details = Mesh()
    stiff = read('stiff', [('p', '<f4', 3), ('n', 'i1', 4), ('uv', '<f2', 2)])
    tee = stiff['n'][:,3] == 4
    details.part(stiff['p'], stiff['n'][:, :3]/127., stiff['uv'], np.where(tee, 46, 19 + stiff['n'][:, 3]),
                 read('stiffindex', '3<u4'), np.where(tee, 0., 1.))
    groom(info, read, unit(t), source.name)
    details.write(out)
    # Light transport, authored tangent and rest area (square millimetres).
    # Retain the bind position so stretch can follow a blend of expressions.
    first, count = info['ranges']['skin']
    assert first == 0
    transfer = np.zeros((count, 20), '<f2')
    transfer[:, :9] = fixed['sh'][:count]
    transfer[:, 9] = fixed['hand'][:count, 0] / 127.
    transfer[:, 10:12] = fixed['more'][:count, 2:] / 255.
    transfer[:, 12:15] = unit(t[:count])
    transfer[:, 15] = np.clip(np.linalg.norm(np.cross(b[:count], t[:count]), axis=1) * 1e6, .25, 4.)
    transfer[:, 16:19] = p[:count]
    return info['shapes'], transfer


def groom(info, read, tangent, name):
    """Keep every knot and all four visibility coefficients from the groom.
    Bind roots follow the subdivided face. Draw order is progressive so an
    older phone can use a shorter prefix of each clump at a distance."""
    roots = read('root', [('i', '<u4'), ('rnd', '<u4')])
    strands = read('strand', [('p', '<i2', 3), ('t', '<u2'), ('sh', 'i1', 4)])
    ids, lookup = np.unique(roots['i'], return_inverse=True)
    lookup = lookup.reshape(-1)
    rng = np.random.default_rng(24)
    dtype = [('offset', '<i2', 4), ('tangent', 'i1', 4), ('shade','i1',4),
             ('along', 'u1', 4), ('root', '<f4')]
    batches, npoints = [], 0
    compact = name == 'jules'
    with (CACHE / (name+'_groom.tmp')).open('wb') as out:
        out.write(struct.pack('<4sIII', b'GRM2' if compact else b'GRM1', len(ids), len(strands)*2, (len(strands)-len(roots))*6))
        out.write(ids.astype('<u4').tobytes())
        out.write(tangent[ids].astype('<f4').tobytes())
        for kind,h in info["hair"].items():
            k = ("hair","beard","stub","brow","lash","loose").index(kind)
            groups = [g for g in info['groups'] if g['kind'] == k]
            idx = np.concatenate([np.arange(g['count']) + g['first'] for g in groups])
            starts = np.concatenate([np.arange(g['count'])*h['points'] + g['points'] for g in groups])
            order = rng.permutation(len(idx))
            idx, starts = idx[order], starts[order]
            m, n = len(idx), h['points']
            assert m == h['strands']
            s = strands[starts[:,None]+np.arange(n)]
            v = np.empty((m,n,2),dtype)
            v['offset'][...,:3] = s['p'][:,:,None,:]
            v['offset'][...,3] = [-32767,32767]
            v['tangent'][...,:3] = np.rint(unit(np.gradient(s['p'].astype(np.float32),axis=1))*127)[:,:,None,:]
            # Codes 5 and 6 retain the 25 cm and 9 cm strand frames.
            v['tangent'][...,3] = {'hair':5,'loose':6,'lash':4,'brow':3}[kind] if compact else k
            v['shade'] = s['sh'][:,:,None,:]
            v['along'][...,0] = (s['t'] >> 8)[:,:,None]
            v['along'][...,1] = ((roots['rnd'][idx] >> 8) & 255)[:,None,None]
            v['along'][...,2:] = np.rint(np.array(h['r'])*4.e6).astype(np.uint8)
            v['root'] = lookup[idx,None,None]
            if compact:
                # Expand ribbon sides and triangle strips at load time.
                out.write(v[:,:,0].tobytes())
                starts = npoints + np.arange(m,dtype='<u4') * n
                batches.append(np.stack((starts, np.full_like(starts,n)),axis=1))
            else:
                out.write(v.tobytes())
                path = npoints + np.arange(m*n,dtype=np.uint32).reshape((m,n))
                batches.append((2 * path[:,:-1,None] + np.array([0,1,2,2,1,3],'<u4')).reshape(m,-1))
            npoints += m*n
        assert npoints == len(strands)
        # Interleave 128 small batches of each type; a cut never removes
        # one eyebrow or a whole side of the beard.
        counts=[]
        for i in range(128):
            for batch in batches:
                section = batch[len(batch)*i//128:len(batch)*(i+1)//128]
                out.write(section.tobytes())
                counts.append(int((section[:,1]-1).sum())*6 if compact else section.size)
        out.write(np.cumsum(np.array(counts).reshape(128,-1).sum(1)).astype('<u4').tobytes())
        out.write(read('lids', '<u4').tobytes())
        drops = read('drop', [('v','<u4'),('p','<f4',3),('r','<f4',3),('up','<f4',3)])
        out.write(struct.pack('<I', len(drops)))
        out.write(drops.tobytes())
        out.write(tangent[drops['v']].astype('<f4').tobytes())
        # Clear surfaces are drawn after the opaque skin. The waterline
        # already has expression deltas in the shared face vertex stream.
        first, count = info['draws']['tear']
        waterline = read('index', '3<u4').ravel()[first:first + count]
        tracks = read('run', [('v', '<u4'), ('p', '<f4', 3), ('n', '<f4', 3)])
        triangles = read('runindex', '3<u4').ravel()
        assert count and count % 3 == 0 and triangles.max() < len(tracks)
        out.write(struct.pack('<4sIII', b'WET1', count, len(tracks), len(triangles)))
        out.write(waterline.tobytes())
        out.write(tracks.tobytes())
        out.write(tangent[tracks['v']].astype('<f4').tobytes())
        out.write(triangles.tobytes())


def lips(out, names, actor='s.'):
    src = json.loads((STORY / 'Slice/lips.json').read_text())
    tracks = {'idle': src['idle'], **{k:v for k,v in src['lines'].items() if k.startswith(actor)}}
    channels = names + ['headYaw', 'headPitch', 'headRoll', 'meet', 'breath']
    out.write(struct.pack('<Iff', len(tracks), src['fps'], src['lead']))
    for name, line in tracks.items():
        raw = zlib.decompress(base64.b64decode(line['d']), -15)
        seq = np.frombuffer(raw, '<i2').reshape((-1, line['n'])).cumsum(1)
        values = np.zeros((line['n'], len(channels)), '<f4')
        for key, scale, column in zip(src['channels'], src['top'], seq):
            if key in channels:
                values[:, channels.index(key)] = column * scale / src['unit']
        assert np.max(abs(values[:, :60])) <= 2
        out.write(struct.pack('<32sI', name.encode(), len(values)))
        out.write(values.tobytes())


def body(out, pose, layer):
    path = THINGS / f'sam_{pose}' / 'room'
    parts = json.loads(path.with_suffix('.json').read_text())['parts']
    raw = path.with_suffix('.mesh').read_bytes()
    nv, ni = struct.unpack_from('<II', raw)
    v = np.frombuffer(raw, [('p','<f4',3),('n','i1',4),('uv','<f4',2),('light','<u2',2)], nv, 8)
    indices = np.frombuffer(raw, '<u4', ni, 8 + nv * 28)
    mat = np.zeros(nv)
    for part in parts:
        i = part['first']
        mat[indices[i:i+part['count']]] = layer + ['Sam jacket','Sam trousers','Sam bits','Sam hands'].index(part['mat'])
    mesh = Mesh()
    mesh.part(v['p'], v['n'][:,:3]/127., v['uv'] * [1,-1] + [0,1], mat, indices)
    if pose != 'seat':
        hand(mesh, 'sam', 'ear_talk' if pose == 'stand' else 'phone_read')
    mesh.write(out)


def about(axis, degrees):
    return Rotation.from_rotvec(unit(np.array(axis)) * np.deg2rad(degrees)).as_matrix()


def hand(mesh, who, clip, target=None, pressed=False):
    """Hands.swift's joint hierarchy and two corrective shapes per knuckle.
    Bake each hold in its own coordinates (head, steering column or street)."""
    rig, read = packed(THINGS / f'hands_{who}/hands')
    product = next(c for c in rig['clips'] if c['name'] == clip)
    frames = read('frames', '41<f4')
    base = read('base', [('p', '<f4', 3), ('sky','<f4'), ('bone','u1',4), ('weight','u1',4),
                         ('ring','<u4',6), ('feel','u1',4)])
    fix = read('fix', [('id','u1',8), ('delta','<f2',(8,2,3))])
    draws = read('drawn', [('base','<u4'), ('uv','<u2',2), ('way','<f2',4)])
    grip = read('left', np.dtype(('<f2', (len(base),4))))
    stuff = read('stuff', [('p','<f4',3), ('n','i1',3), ('kind','i1'), ('uv','<f4',2), ('more','u1',4)])
    joints, ax = np.array(rig['joints']), np.array(rig['axes'])
    x, y = np.eye(3)[:2]
    for h in range(product['hands']):
        count = product['count']
        frame = frames[product['first'] + h * count + count//2]
        flip = 1 if h == 0 else -1
        mirror = np.diag([flip, 1, 1])
        if clip == 'steer':
            wheel = np.array([[-1.,0,0], [0,-.40674,.91355], [0,.91355,.40674]])
            at = [.36,-.262,.878] + wheel @ mirror @ frame[7:10]
            H = wheel @ mirror @ Rotation.from_quat(frame[10:14]).as_matrix() @ mirror
            shoulder = np.array([.36 - flip*.19, .29, .91])
            right, ahead = -x, -y
        else:
            axis = np.diag([-1,-1,1]) if who == 'sam' else np.eye(3)
            at = axis @ frame[:3]
            H = axis @ Rotation.from_quat(frame[3:7]).as_matrix()
            shoulder = np.array([flip*.19,-.11,-.27])
            right, ahead = x, y
        f = frame[15:37]
        if target is not None:
            # Hands.press: slide the palm around a stationary phone. Solve in
            # the artist's right-hand space before reflecting the left grip.
            anchor = np.asarray(rig['holds']['side' if clip=='wide_hold' else 'phone']['at'])
            old = H
            H = old @ Rotation.from_rotvec(-target[22:25]).as_matrix()
            at += (old @ anchor - H @ (anchor + target[25:28])) * .001
            f = target[:22]
        if h and clip == 'wide_hold':
            at, H = mirror @ at, mirror @ H @ mirror
        M = np.tile(np.eye(3), (19,1,1))
        t = np.zeros((19,3))
        angle = np.zeros(27)
        for digit in range(4):
            b, offset = 7 + digit * 3, digit * 4
            rest = rig['rest'][digit + 1]
            M[b] = (about(x, f[offset]) @ about(y, f[offset+3]) @ about(y, -rest[3]) @ about(x, -rest[0]))
            for k in (1,2):
                M[b+k] = about(ax[b+k,0], f[offset+k] - rest[k])
            angle[b:b+3] = f[offset:offset+3]
        M[4] = about(ax[4,0], f[16]) @ about(ax[4,1], f[17]) @ about(ax[4,2], f[18])
        for k in (5,6):
            M[k] = about(ax[k,0], f[k+14] - rig['rest'][0][k-2])
            angle[k] = f[k+14]
        angle[21::2], angle[22::2] = np.maximum(f[16:19],0), np.maximum(-f[16:19],0)
        M[3], M[2] = about(x, f[21]), about(x, f[21]*.45)
        w = unit(at - shoulder)
        shoulder += w * np.clip(np.linalg.norm(at - shoulder) - .545*.93, 0, .12)
        reach = np.clip(np.linalg.norm(at - shoulder), .05, .545*.995)
        a = (.29**2 - .255**2 + reach**2) / (2 * reach)
        pole = [0,0,-1] + right * flip * product['out'] - ahead * .85
        elbow = at - w * (reach - a) + unit(pole - w * (w @ pole)) * np.sqrt(max(0,.29**2 - a*a))
        if product['elbow']:
            elbow = axis @ product['elbow']
        K = H @ mirror
        A, B = ax[0,2], K.T @ unit(at-elbow)
        M[0] = about(np.cross(A,B), min(62, np.degrees(np.arccos(np.clip(A @ B,-1,1)))))
        M[1] = M[0].T
        flex = np.degrees(np.arctan2(M[1,2,1],M[1,2,2]))
        angle[19:21] = [max(0,flex), max(0,-flex)]
        for k, parent in enumerate(rig['parent']):
            if parent >= 0:
                M[k] = M[parent] @ M[k]
                t[k] = (M[parent]-M[k]) @ joints[k] + t[parent]
        M, t = K @ M, at + (t @ K.T) * .001
        half, full = np.maximum(rig['half'],1e-5), np.array(rig['full'])
        hi = np.clip((angle - half) / np.maximum(1e-5,full - half),0,1.15)
        weights = np.stack([np.where(angle <= half, np.maximum(0,angle/half), 1-hi),hi],1)
        delta = np.einsum('ijk,ijkl->il', weights[fix['id']], fix['delta'])
        sky = base['sky'].copy()
        for g, strength in zip([product['a'],product['b']], frame[37:39]):
            if g >= 0 and strength > 0:
                delta += grip[g,:,:3] * strength
                sky += (grip[g,:,3] - base['sky']) * strength
        if pressed:
            delta += grip[rig['grips'].index('press'),:,:3]
        skin = base['p'] + delta * .001
        points = np.zeros_like(skin)
        for k in range(4):
            bone = base['bone'][:,k]
            points += (np.einsum('ijk,ik->ij', M[bone], skin) + t[bone]) * (base['weight'][:,k,None]/255.)
        ring = points[base['ring']] - points[:,None]
        normals = flip * unit(np.cross(ring, np.roll(ring,-1,axis=1)).sum(1))
        ids = draws['base']
        mat = 15 if who == 'sam' else 0
        mesh.part(points[ids], normals[ids], draws['uv']/65535., mat, read('list','<u4'), sky=sky[ids])

        def item(name, rot, offset, sleeve=False):
            first, length = rig['stuff'][name]
            select, remap = np.unique(read('stufflist','<u4')[first:first+length], return_inverse=True)
            thing = stuff[select]
            p, n = thing['p'] @ rot.T + offset, (thing['n']/127.) @ rot.T
            if sleeve:
                direction = unit(M[0] @ ax[0,2])
                joint = at - direction * .255
                lift = unit(joint - shoulder)
                spin = unit(np.cross(direction,lift)) * np.arccos(np.clip(direction @ lift,-1,1))
                bend = Rotation.from_rotvec(spin * (thing['more'][:,1,None]/255.))
                p, n = joint + bend.apply(p - joint), bend.apply(n)
            mesh.part(p, n, thing['uv'], thing['kind'] + 30, remap,
                      np.clip(1. - np.linalg.norm(p - at,axis=1)*2.5,0,1) if sleeve else 0.,
                      thing['more'][:,0]/255., thing['more'][:,2]/255.)
        if who == 'jules':
            item('sleeve', M[0], t[0], True)
        elif 'plaster' in rig['stuff']:
            item('plaster', M[11], t[11])
        if clip != 'steer' and not (clip=='wide_hold' and h):
            hold = rig['holds']['side' if clip=='wide_hold' else rig['grips'][product['a']]]
            item('key' if clip == 'key_turn' else 'phone', H @ np.array(hold['R']).T, at + H @ hold['at'] * .001)


def phone_mesh(mesh, wide=False, dash=False):
    """Place the grip in glass coordinates. UVs on the artist's screen are
    the reference for both the camera transform and the portable touch UI."""
    screen=next(v[v[:,8]==36] for v in mesh.vertices if np.any(v[:,8]==36))
    u,v,center=np.linalg.lstsq(np.c_[screen[:,6:8]-.5,np.ones(len(screen))],screen[:,:3],rcond=None)[0]
    assert abs(np.linalg.norm(u)-.0643)<.004 and abs(np.linalg.norm(v)-.1396)<.005
    right,up=unit(u),unit(-v)
    if wide:
        right,up=(up,-right) if up[0]>0 else (-up,right)
    basis=np.stack([right,np.cross(up,right),up]).T
    result=Mesh()
    base=0
    for a,indices in zip(mesh.vertices,mesh.triangles):
        start=base
        base+=len(a)
        if dash and not np.any(a[:,8]==36): continue
        p=(a[:,:3]-center)@basis
        n=a[:,3:6]@basis
        result.part(p,n,a[:,6:8],a[:,8],indices-start,a[:,9],a[:,10],a[:,11])
    if dash:
        # The rubber jaws sit just outside the glass. The stem reaches the dash.
        def block(at,half):
            for axis in range(3):
                for side in (-1,1):
                    normal=np.eye(3)[axis]*side
                    q=np.array([normal+np.eye(3)[(axis+1)%3]*i+np.eye(3)[(axis+2)%3]*j
                                for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]])
                    result.part(at+q*half,normal,np.zeros((4,2)),35,[0,1,2,0,2,3])
        block([0,.017,0],[.027,.007,.04])
        block([0,.045,-.044],[.006,.029,.05])
        block([0,.047,-.095],[.026,.024,.006])
        for side in (-1,1):
            block([side*.033,.015,0],[.009,.004,.017])
            block([side*.039,.005,0],[.003,.01,.016])
            block([side*.016,.007,-.075],[.006,.012,.003])
    return result


def phone_reaches(out, grip, wide):
    """Sample the original joint + corrective solver in fixed glass space.
    The two sideways grips have the same reach with opposite handedness.
    Store only one displacement field and reflect it at runtime."""
    rig, read = packed(THINGS / 'hands_jules/hands')
    x0,x1,nx = rig['thumbX']
    y0,y1,ny = rig['wideY' if wide else 'thumbY']
    assert (nx,ny)==(5,6)
    poses = read('thumb2' if wide else 'thumb', np.dtype(('<f4',(ny,nx,28))))
    ref = phone_mesh(grip,wide)
    rest = np.concatenate(ref.vertices[:2])[:,:6]
    left = sum(map(len,ref.vertices[:3])) if wide else 0
    out.write(struct.pack('<II4f',len(rest),left,x0,x1,y0,y1))
    for down,layer in enumerate(poses):
        for pose in layer.reshape(-1,28):
            m = Mesh()
            hand(m,'jules','wide_hold' if wide else 'phone_hold',pose,down)
            m.vertices[2] = grip.vertices[2]  # glass always defines the same basis
            moved = np.concatenate(phone_mesh(m,wide).vertices[:2])[:,:6]
            delta = moved-rest
            delta[:,:3] *= 100000
            delta[:,3:] *= 15000
            assert np.isfinite(delta).all() and abs(delta).max()<32767
            out.write(np.rint(delta).astype('<i2').tobytes())


def actors():
    with (CACHE / 'sam.tmp').open('wb') as out:
        out.write(b'SAM1')
        names, transfer = face(out, SAM)
        lips(out, names)
        for pose, layer in [('stand', 5), ('look', 8), ('seat', 11)]:
            body(out, pose, layer)
        out.write(struct.pack('<4sI', b'SHT2', len(transfer)))
        out.write(transfer.tobytes())
    with (CACHE / 'jules.tmp').open('wb') as out:
        out.write(b'JUL3')
        for clip in ['phone_hold','torch_hold','ear_hold','key_turn','steer']:
            mesh = Mesh()
            hand(mesh, 'jules', clip)
            mesh.write(out)
            if clip=='phone_hold': portrait=mesh
        wide=Mesh()
        hand(wide,'jules','wide_hold')
        phone_mesh(portrait).write(out)
        phone_mesh(wide,wide=True).write(out)
        phone_mesh(portrait,dash=True).write(out)
        phone_reaches(out,portrait,False)
        phone_reaches(out,wide,True)
    with (CACHE / 'jules_face.tmp').open('wb') as out:
        out.write(b'JFC1')
        info = json.loads((JULES / 'face.json').read_text())
        out.write(struct.pack('<5f', *info['dye'],info['iris']['R']*1000))
        out.write(np.array([info['rest'].get(k,0) for k in info['shapes']],'<f4').tobytes())
        names, transfer = face(out, JULES)
        lips(out, names, ('j.','x.'))
        out.write(struct.pack('<4sI', b'SHT2', len(transfer)))
        out.write(transfer.tobytes())
    from cook_walker import walker
    walker(JULES.parent/'walkers',CACHE/'walker.tmp')
    for name in ['sam', 'jules', 'sam_groom','jules_groom','jules_face','walker']:
        target = name
        (CACHE / f'{name}.tmp').replace(OUT / f'actor_{target}.bin')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('city', nargs='?', type=Path, default=os.environ.get('CITY_PACK'))
    part = parser.add_mutually_exclusive_group()
    part.add_argument('--mesh-only', action='store_true')
    part.add_argument('--maps-only', action='store_true')
    args = parser.parse_args()
    if args.city:
        city = args.city.resolve()
    elif 'STORY_ROOT' in os.environ:
        city = Path(os.environ['STORY_ROOT']).resolve() / 'packs/city'
    else:
        parser.error('Pass game3d/packs/city, or set CITY_PACK or STORY_ROOT.')
    STORY = Path(os.environ.get('STORY_ROOT', city.parents[1])).resolve()
    THINGS = city / 'things'
    SAM = STORY / 'packs/people/sam'
    JULES = SAM.parent / "jules"
    for source in [THINGS, SAM, JULES, STORY / 'Slice/lips.json']:
        if not source.exists():
            parser.error(f'Missing {source}. Check CITY_PACK and STORY_ROOT.')
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    if not args.mesh_only:
        textures()
    if not args.maps_only:
        actors()
    for p in sorted(OUT.glob('actor_*.bin')):
        assert p.stat().st_size < 128*1024**2
        print(p.name, round(p.stat().st_size/1e6, 2), 'MB')
