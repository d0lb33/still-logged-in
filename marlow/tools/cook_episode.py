"""Cook Voicemail's actual recording, score, dialogue and handset art."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json, os, struct, subprocess, tempfile

ROOT = Path(__file__).resolve().parents[1]
SIBLING = ROOT.parents[1]/'Still Logged In/game3d'
GAME = Path(os.environ.get('STORY_ROOT', SIBLING if SIBLING.exists() else ROOT.parent/'game3d'))
out = ROOT/'build/content'
out.mkdir(parents=True,exist_ok=True)
cache = ROOT/'build/episode-cook'
cache.mkdir(exist_ok=True)
sound = GAME/'listen/sound'
audio = GAME/'audio'


def current(dest, sources):
    return dest.is_file() and dest.stat().st_size and dest.stat().st_mtime >= max(f.stat().st_mtime for f in sources+[Path(__file__)])


def bank():
    # Short clips are random-access signed PCM. Each clip retains its Swift ID.
    files = sorted((audio/'voice').glob('*.m4a')) + sorted(sound.glob('*.caf')) + sorted((audio/'score').glob('*.*'))
    for pattern in ('door_front_*', 'door_swing_*', 'door_fire_*', 'step_terrazzo_*', 'step_boards_*',
                    'phone_*', 'keys_*', 'car_door_*', 'torch_*', 'bed_lobby', 'bed_booth', 'bed_stairs'):
        files += sorted(audio.glob(pattern+'.*'))
    from things import load
    for fileset,*_ in load(GAME).values():
        files.extend(audio / path for path in fileset)
    files=list(dict.fromkeys(files))
    files=[f for f in files if f.suffix in {'.caf','.m4a'}]
    dest=out/'episode.pcm'
    if current(dest,files):return
    def rate(f):
        return 48000 if f.parent == audio/'voice' or f.stem == 'take_spoken' else 22050
    def convert(f):
        return subprocess.check_output(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(rate(f)),'-f','s16le','-'])
    assert len({p.stem for p in files})==len(files)
    with ThreadPoolExecutor(max_workers=6) as pool, tempfile.NamedTemporaryFile(dir=cache,delete=False) as tmp:
        tmp.write(struct.pack('<4sII',b'MRV2',len(files),32000))
        for f, data in zip(files,pool.map(convert,files)):
            assert len(f.stem)<48 and len(data)>0
            tmp.write(struct.pack('<48sII',f.stem.encode(),len(data)//2,rate(f)))
            tmp.write(data)
    Path(tmp.name).replace(dest)
    print(f'{len(files)} voices, effects, score and beds, {dest.stat().st_size/2**20:.1f} MiB')


def reel():
    # Independent IMA blocks make a two-hour file cheap to seek even on the web.
    f=sound/'recording.m4a'
    dest=out/'episode.ima'
    if current(dest,[f]):return
    wav=cache/'recording.wav'
    subprocess.run(['ffmpeg','-y','-v','error','-i',f,'-ac','1','-ar','32000','-c:a','adpcm_ima_wav','-block_size','1024',wav],check=True)
    data=wav.read_bytes()
    assert struct.unpack_from('<HHI',data,20)==(17,1,32000) and struct.unpack_from('<H',data,32)[0]==1024
    i=12
    while data[i:i+4]!=b'data':
        size=struct.unpack_from('<I',data,i+4)[0]
        i+=8+size+size%2
    n=struct.unpack_from('<I',data,i+4)[0]
    assert n%1024==0 and 7091<=n//1024*2041/32000<7092
    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as tmp:
        tmp.write(data[i+8:i+8+n])
    Path(tmp.name).replace(dest)
    print('The last reel',n//1024,'independently seekable audio blocks')


def art():
    import matplotlib
    from PIL import Image,ImageFont,ImageDraw,ImageOps
    faces=Path(matplotlib.get_data_path())/'fonts/ttf'
    fonts=[faces/'DejaVuSans.ttf',faces/'DejaVuSans-Bold.ttf',GAME/'Phone/PhoneAssets/InstrumentSerif-Regular.ttf',faces/'DejaVuSansMono.ttf']
    photo=GAME/'packs/marlow/phone'
    pics=[photo/(who+'.heic') for who in ['birthday','maya','sam']]
    data=sound/'recording.json'
    dst=out/'episode.ui'
    if current(dst,fonts+pics+[data]):return
    atlas=Image.new('L',(2048,2048))
    ink=ImageDraw.Draw(atlas)
    widths=[]
    # 32..126, followed by punctuation retained in the spoken transcripts.
    chars=''.join(chr(i) for i in range(32,127))+'’‘“”–—…·•éÉàñ'
    for f,font in enumerate(fonts):
        face=ImageFont.truetype(str(font),52)
        for n,c in enumerate(chars):
            idx=f*128+n
            ink.text((idx%32*64+5,idx//32*80+55),c,fill=255,font=face,anchor='ls')
        widths.extend([face.getlength(c) for c in chars]+[0]*(128-len(chars)))
    # Cover uses the original photo without stretching. Two portraits share its right edge.
    photos=Image.new('RGBA',(1536,1536))
    for i,f in enumerate(pics):
        path=cache/(f.stem+'.png')
        subprocess.run(['sips','-s','format','png',f,'--out',path],stdout=subprocess.DEVNULL,check=True)
        im=ImageOps.exif_transpose(Image.open(path)).convert('RGBA')
        im=ImageOps.fit(im,(1024,1536) if i==0 else (512,512),method=Image.Resampling.LANCZOS,centering=(.5,.3))
        photos.paste(im,(1024,(i-1)*512) if i else (0,0))
    record=json.loads(data.read_bytes())
    wave=bytes(round(min(1,max(0,x))*255) for x in record['wave'])
    dst.write_bytes(struct.pack('<512f',*widths)+atlas.tobytes()+photos.tobytes()+wave)
    photos.save(cache/'pictures.png')
    print('Handset atlas and',len(wave),'half-second waveform samples')


if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:
        for job in [pool.submit(task) for task in (art,reel,bank)]:job.result()
