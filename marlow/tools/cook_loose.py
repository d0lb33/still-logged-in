"""Cook what can be knocked over in the street: cones, bins, crates, chairs, barrels, bags, signs and paper boxes.

build/content/loose.bin holds the meshes as the cars' are, then the two arrays
of their materials and the sheet with everything that is printed on them.
"""
import struct
import subprocess

import cook_cars as cars
from cook_cars import BUILD, CITY, OUT, TMP

NAMES = 'bag barrel bin chair cone crate paperbox sign'.split()     # the order of src/loose.inl
SHEET = 'street_sheet'
SCANS = ['own_street_paint', 'rusty_metal_sheet', 'street_leaves', 'weathered_planks']


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = []

    def job(src, dst, width, levels, mode='linear'):
        jobs.append(f'{src}\t{dst}\t{width}\t{levels}\t{mode}\n')
        return dst

    for name in NAMES:
        job(CITY/'things'/name/'light.ktx', TMP/f'{name}.tex', 256, 1)
        job(CITY/'things'/name/'vary.ktx', TMP/f'{name}-worn.tex', 256, 1)
    sheet = job(CITY/'materials'/f'{SHEET}-c.ktx', TMP/'loose-sheet.tex', 1024, 11)
    colors = [job(CITY/'materials'/f'{s}-c.ktx', TMP/f'loose-{s}.tex', 256, 9) for s in SCANS]
    plain = TMP/'loose-plain.tex'                                   # leaves have no relief of their own
    shapes = []
    for s in SCANS:
        src = CITY/'materials'/f'{s}-s.ktx'
        shapes.append(job(src, TMP/f'loose-{s}-shape.tex', 256, 9) if src.exists() else plain)
    plan = TMP/'loose.tsv'
    plan.write_text(''.join(jobs))
    binary = BUILD/'cook_vehicle_textures'
    source = cars.ROOT/'tools/cook_vehicle_textures.swift'
    if not binary.exists() or binary.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(['swiftc', '-module-cache-path', BUILD/'vmodules', source, '-o', binary], check=True)
    subprocess.run([binary, plan], check=True)
    levels = b''.join(b'\x80\x80\x80\xff' * (max(1, 256 >> i) ** 2) for i in range(9))
    plain.write_bytes(struct.pack('<3I', 256, 256, 9) + levels)

    def array(paths):
        sources = [p.read_bytes() for p in paths]
        w, h, count = struct.unpack_from('<3I', sources[0])
        out, base = bytearray(struct.pack('<4I', w, h, count, len(paths))), 12
        for i in range(count):
            end = base + max(1, w >> i) * max(1, h >> i) * 4
            for blob in sources:
                if blob[:12] != sources[0][:12] or len(blob) < end:
                    raise ValueError('The loose materials differ in size')
                out += blob[base:end]
            base = end
        return bytes(out)

    vertices, indices = bytearray(), bytearray()
    names = ['-', '-', SHEET] + SCANS
    records = b''
    for name in NAMES:
        records += cars.vertices_for(name, names, vertices, indices)[:28]
    parts = [array(colors), array(shapes), sheet.read_bytes()]
    with (TMP/'loose.bin').open('wb') as f:
        f.write(struct.pack('<4s3I', b'LOO2', len(NAMES), len(vertices)//cars.VERT.size, len(indices)//4))
        f.write(records + vertices + indices)
        for blob in parts:
            f.write(struct.pack('<I', len(blob)) + blob)
    (TMP/'loose.bin').replace(OUT/'loose.bin')
    print(f"loose.bin: {(OUT/'loose.bin').stat().st_size // 1024} KB")


if __name__ == '__main__':
    main()
