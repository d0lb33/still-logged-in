"""Protect close-up detail for Sam and Jules across portable and mobile cooks."""
from pathlib import Path
import filecmp
import struct

build = Path(__file__).resolve().parents[1] / 'build'
content = build / 'content'
mobile = build / 'mobile/content'


def asset(name):
    path = content / ('actor_' + name)
    if mobile.exists() and not filecmp.cmp(path, mobile / path.name, shallow=False):
        raise ValueError(f'Staged mobile {path.name} differs from the current cook')
    return path


def check_actor(actor):
    compact = actor == 'jules'
    face = asset('jules_face.bin' if compact else 'sam.bin')
    with face.open('rb') as f:
        if f.read(4) != (b'JFC1' if compact else b'SAM1'):
            raise ValueError(f'Invalid {actor} header')
        if compact:
            f.seek(260, 1)  # Jules pigment, eye radius and 60 neutral shape weights
        face_vertices, = struct.unpack('<I', f.read(4))
        # Five RGBA16F texels per skin vertex in the current face meshes.
        points = 45600
        f.seek(-(points * 40 + 8), 2)
        if struct.unpack('<4sI', f.read(8)) != (b'SHT2', points):
            raise ValueError('Missing skin transfer or bind tangents. Rebuild with tools/episode.sh --refresh')
        for record in struct.iter_unpack('<20e', f.read()):
            if not (.99 < sum(x*x for x in record[12:15]) < 1.01 and .25 <= record[15] <= 4):
                raise ValueError('Invalid skin tangent or surface area')

    for stem, edge in [('skin-c', 4096), ('skin-s', 4096), ('neck-c', 2048), ('neck-s', 2048),
                       ('crease0', 2048), ('crease1', 2048), ('eye', 1024)]:
        srgb = stem.endswith('-c') or stem == 'eye'
        levels = edge.bit_length()
        path = asset(actor + '_' + stem + '.bin')
        with path.open('rb') as f:
            meta = struct.unpack('<3I', f.read(12))
        if meta != (edge, edge, levels | (int(srgb) << 31)):
            raise ValueError(f'Wrong resolution, mip count or color space in {path.name}')
        if path.stat().st_size != 12 + 4 * sum((edge >> i)**2 for i in range(levels)):
            raise ValueError(f'Incomplete mip data for {stem}')
        with asset(actor + '_' + stem + '.astc').open('rb') as f:
            # ASTC 4x4 uses a 16-byte block even for the smallest mips.
            size = sum((((edge >> i) + 3) // 4)**2 * 16 for i in range(levels))
            if f.seek(0, 2) != 16 + size:
                raise ValueError(f'Incomplete ASTC mip data for {f.name}')
            f.seek(0)
            if struct.unpack('<4I', f.read(16)) != (edge, edge, levels, 0x93D0 if srgb else 0x93B0):
                raise ValueError(f'Incorrect native color space or dimensions for {stem}')

    with asset(actor + '_groom.bin').open('rb') as f:
        magic, roots, vertices, indices = struct.unpack('<4sIII', f.read(16))
        # Each strand uses a ribbon with two vertices per knot and two triangles
        # per segment, so subtract the number of segments from the knot count.
        strands = vertices // 2 - indices // 6
        # Jules stores each knot once and a start/count pair per strand.
        if compact:
            f.seek(16 + roots*16 + (vertices//2)*24 + strands*8)
        else:
            f.seek(16 + roots*16 + vertices*24 + indices*4)
        lod = struct.unpack('<128I', f.read(512))
        f.seek(192*4, 1)  # eyelid bindings
        beads, = struct.unpack('<I', f.read(4))
        expected = (b'GRM2', 103244, 1187) if compact else (b'GRM1', 112980, 1357)
        if (magic != expected[0] or strands < expected[1] or beads < expected[2] or
                lod[-1] != indices or list(lod) != sorted(lod)):
            raise ValueError(f'Reduced {actor} groom, omitted water geometry or incomplete LOD table')
        f.seek(beads * 52, 1)  # attachment records and tangent frames
        wet, margin, tracks, triangles = struct.unpack('<4sIII', f.read(16))
        if (wet != b'WET1' or margin < 7824 or margin % 3 or tracks < 5337 or
                triangles < 28032 or triangles % 3):
            raise ValueError('Missing or reduced tear film or rain trails')
        if max(struct.unpack(f'<{margin}I', f.read(margin * 4))) >= face_vertices:
            raise ValueError('Waterline extends outside the face mesh')
        f.seek(tracks * 40, 1)
        if max(struct.unpack(f'<{triangles}I', f.read(triangles * 4))) >= tracks or f.read(1):
            raise ValueError('Invalid rain surface or unexpected trailing data')
    print(f'{actor} full face maps, {strands:,} strands, {beads:,} drops, '
          f'{margin//3:,} tear film and {triangles//3:,} rain triangles passed.')


check_actor('sam')
check_actor('jules')
with asset('walker.bin').open('rb') as f:
    magic, vertices, indices, walk, idle, loop, rest = struct.unpack('<4sIIIIff', f.read(28))
    if magic != b'WLK2' or walk < 48 or idle < 24 or min(loop, rest) <= 0 or not vertices or not indices:
        raise ValueError('Missing or reduced walking or idle animation')
    # Each frame carries two 3x4 transforms and one packed pose per vertex.
    size = 28 + vertices*48 + indices*4 + (walk + idle)*(96 + vertices*12)
    # Then the soles, the bones, how each point goes with the boots, and the wet hem.
    size += 36 + 108 + (walk + idle)*9*32 + vertices*2
    f.seek(size)
    drips, = struct.unpack('<I', f.read(4))
    if f.seek(0, 2) != size + 4 + drips*(walk + idle)*6:
        raise ValueError('Incomplete walker geometry or pose stream')
    print(f'Jules passed with {walk} walking frames and {idle} idle frames.')
