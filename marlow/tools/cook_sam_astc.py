"""Pass the original Apple ASTC blocks straight through, including the entire mip chain."""
import os
from pathlib import Path
import struct
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
game = root.parents[1] / 'Still Logged In/game3d'
folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('STORY_ROOT',game))/'packs/people/sam'
out = root/'build/content'
out.mkdir(parents=True,exist_ok=True)


def convert(stem, size):
    source = folder/(stem+'.ktx')
    target = out/f'actor_{folder.name}_{stem}.astc'
    data = source.read_bytes()
    header = struct.unpack_from('<13I',data,12)
    typ = 0x93d0 if stem.endswith('-c') or stem=='eye' else 0x93b0
    if (data[:12]!=bytes.fromhex('ab4b5458203131bb0d0a1a0a') or
            header[:12]!=(0x04030201,0,1,0,typ,0x1908,size,size,0,0,1,size.bit_length())):
        raise ValueError(f'Unexpected KTX1 format or resolution in {source}')
    offset = 64+header[12]
    payload = bytearray(struct.pack('<4I',size,size,header[11],typ))
    for i in range(header[11]):
        n, = struct.unpack_from('<I',data,offset)
        offset += 4
        if n != 16*(((size>>i)+3)//4)**2 or offset+n>len(data):
            raise ValueError(f'Invalid mip {i} in {source}')
        payload.extend(data[offset:offset+n])
        offset += n
    if offset!=len(data):
        raise ValueError(f'Trailing texture bytes in {source}')
    if not target.is_file() or target.read_bytes()!=payload:
        with tempfile.NamedTemporaryFile(dir=out,prefix='.sam-',delete=False) as temp:
            temp.write(payload)
        os.chmod(temp.name,0o644)
        os.replace(temp.name,target)
    print(f'{target.name}: {size} x {size}, {header[11]} levels, {len(payload)-16:,} original ASTC bytes')


for name in ('skin-c','skin-s','neck-c','neck-s','eye','crease0','crease1'):
    convert(name,4096 if name.startswith('skin') else 1024 if name=='eye' else 2048)
