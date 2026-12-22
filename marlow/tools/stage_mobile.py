"""Stage the mobile asset pack without texture levels the mobile renderer skips."""
from pathlib import Path
import filecmp
import os
import shutil
import struct
import tempfile

build = Path(__file__).resolve().parents[1]/'build'
source = build/'content'
dest = build/'mobile/content'
dest.mkdir(parents=True,exist_ok=True)
total=0
for f in source.iterdir():
    if not f.is_file() or f.name.startswith('.') or f.name=='nav.bin':
        continue
    target=dest/f.name
    total+=f.stat().st_size
    limit=None
    if f.suffix=='.tex':
        if f.name.startswith('t_'): limit=1024
        if f.name.startswith('c_'): limit=768
        if f.stem in ('front','facade'): limit=2048
        if f.stem in ('slab-color','slab-shape','tar-color','tar-shape','water'): limit=1024
    if limit:
        with f.open('rb') as stream:
            w,h,n=struct.unpack('<III',stream.read(12))
            while n>1 and max(w,h)>limit:
                stream.seek(4*w*h,os.SEEK_CUR)
                w=max(1,w//2)
                h=max(1,h//2)
                n-=1
            if stream.tell()>12:
                with tempfile.NamedTemporaryFile(dir=dest,delete=False) as tmp:
                    tmp.write(struct.pack('<III',w,h,n))
                    shutil.copyfileobj(stream,tmp)
                if target.exists() and filecmp.cmp(tmp.name,target,shallow=False):
                    os.unlink(tmp.name)
                else:
                    os.chmod(tmp.name,0o644)
                    os.replace(tmp.name,target)
                continue
    if target.exists() and target.samefile(f):continue
    with tempfile.TemporaryDirectory(dir=dest) as staging:
        copy=Path(staging)/f.name
        os.link(f,copy)
        copy.replace(target)
# Only remove obsolete products from this script's generated staging directory.
for f in dest.iterdir():
    if f.is_file() and not (source/f.name).exists():f.unlink()
staged=sum(f.stat().st_size for f in dest.iterdir() if f.is_file())
print(f'Mobile assets {staged/1048576:.1f} MiB, trimmed {(total-staged)/1048576:.1f} MiB')
