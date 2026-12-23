"""Cook the sound of the city, the car, the radio and the Voicemail rooms for src/stage_sound.inl.

  sounds.bank   every short sound: IMA blocks, or plain 16-bit for what is read at any speed
  sounds.dat    the sound designer's catalogue, zones, districts, emitters and the radio's words
  long_*.ima    beds, score and radio, cut to their exact loops and read one at a time

Run on a Mac (afconvert) with ffmpeg on the path. STORY_ROOT overrides where the game's assets are."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import array, json, os, re, struct, subprocess, sys, tempfile, wave

ROOT = Path(__file__).resolve().parents[1]
SIBLING = ROOT.parents[1]/'Still Logged In/game3d'
GAME = Path(os.environ.get('STORY_ROOT', SIBLING if SIBLING.exists() else ROOT.parent/'game3d'))
SOURCES = ROOT.parent/'game3d'
OUT = ROOT/'build/content'
RATE, BLOCK, SPAN = 44100, 1024, 2041       # bytes and samples in one channel's IMA block

# Roam.beds: what each block of the city sounds like.
BEDS = {}
swift = (SOURCES/'city/Roam.swift').read_text()
for a, b in re.findall(r'"([a-z_]+)": "([a-z_]+)"', swift[swift.index('beds: [String: String]'):].split(']\n', 1)[0]): BEDS[a] = b
assert len(BEDS) > 20 and BEDS['quay'] == 'night_quay'

catalog = json.loads((SOURCES/'Engine/sounds.json').read_text())
sounds, zones = catalog['sounds'], catalog['zones']


def decode(name, start=0, frames=None):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'x.wav'
        subprocess.run(['afconvert', '-f', 'WAVE', '-d', f'LEI16@{RATE}', GAME/'audio'/name, path], check=True)
        with wave.open(str(path), 'rb') as w:
            assert (w.getframerate(), w.getsampwidth()) == (RATE, 2) and w.getnchannels() in (1, 2), name
            w.setpos(start)
            wide, data = w.getnchannels(), w.readframes(frames or w.getnframes()-start)
    got = len(data)//(2*wide)
    # A programme's length is rounded to the millisecond; a loop's is exact.
    assert got > 4 and (frames is None or got == frames or name.startswith('radio/')), f'{name}: {got} frames of {frames}'
    return wide, data


def ima(data):
    """One mono channel. A deep trellis buys a few decibels over the plain encoder."""
    n = len(data)//2
    fill = (SPAN - n % SPAN) % SPAN
    wav = subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-c:a', 'adpcm_ima_wav',
                          '-block_size', str(BLOCK), '-trellis', '5', '-f', 'wav', '-fflags', '+bitexact', '-'], input=data+data[-2:]*fill, stdout=subprocess.PIPE, check=True).stdout
    at = wav.index(b'data')+8
    blocks = -(-n//SPAN)
    body = wav[at:at+blocks*BLOCK]
    assert len(body) == blocks*BLOCK, (len(body), blocks)
    return body


def split(wide, data):
    if wide == 1: return [data]
    a = array.array('h', data)
    return [a[k::2].tobytes() for k in range(2)]


def packed(wide, data):
    sides = [ima(s) for s in split(wide, data)]
    if wide == 1: return sides[0]
    return b''.join(s[i:i+BLOCK] for i in range(0, len(sides[0]), BLOCK) for s in sides)


def wanted():
    # Whatever the Voicemail story and its rooms name, and whatever the city plays.
    said = ''.join(f.read_text() for f in [*(SOURCES/'Slice').glob('*.swift'), *(SOURCES/'city').glob('*.swift'), SOURCES/'Slice/Things.swift'])
    keep = {k for k in sounds if f'"{k}"' in said and not k.startswith(('music_', 'bed_', 'talk_', 'react_', 'say_'))}
    keep |= {k for k in sounds if k.startswith(('car_', 'touch_', 'torch_', 'score_', 'horn_small', 'horn_truck', 'traffic_', 'door_front', 'door_swing', 'door_office', 'door_balcony', 'phone_up', 'phone_down', 'phone_buzz'))}
    for s in ('asphalt', 'pavement', 'boards', 'metal', 'carpet', 'terrazzo', 'tile'): keep |= {f'step_{s}', f'step_{s}_wet'}
    return keep - {'car_radio', 'car_outside'}


def write(path, data):
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=OUT, delete=False) as f: f.write(data)
    os.chmod(f.name, 0o644)
    Path(f.name).replace(path)


def main():
    keep = wanted()
    text, places = [], []
    packs = GAME/'packs'
    hums = json.loads((packs/'marlow/pack.json').read_text())['hums']
    def loop(name):
        k = hums.get(name, name.replace('.', '_'))
        return next(x for x in ('loop_'+k, k) if x in sounds)
    for tile in sorted((packs/'city/tiles').glob('*/room.json')):
        for s in json.loads(tile.read_text())['meta']['sounds']: places.append(('city', loop(s['sound']), s['at'], s['volume']))
    for room in ('lobby', 'upstairs'):
        for s in json.loads((packs/f'marlow/rooms/{room}/room.json').read_text())['meta']['sounds']: places.append((room, loop(s['sound']), s['at'], s['volume']))
    # The waterfront and the sign belong to the theatre's own street, which this city shows all the time.
    for s in json.loads((packs/'marlow/rooms/quay/room.json').read_text())['meta']['sounds']: places.append(('city', loop(s['sound']), s['at'], s['volume']))
    places += [('city', 'loop_neon', (0, -3.7, 4.6), .8), ('city', 'loop_gutter', (-6, -3.8, .3), .5)]
    keep |= {p[1] for p in places} | {'loop_rain_door'}

    used = {'oldtown', 'lobby', 'stairs', *BEDS.values()}
    keep |= {zones[z]['bed'] for z in used}
    short = sorted(k for k in keep if not sounds[k]['stream'])
    long = sorted(k for k in keep if sounds[k]['stream'])

    files = sorted({f for k in short for f in sounds[k]['files']})
    exact = {f for k in short if k.startswith(('car_', 'traffic_')) for f in sounds[k]['files']}
    def cook(f):
        wide, data = decode(f)
        if wide == 2:       # everything with a place is one source
            a = array.array('h', data)
            data = array.array('h', [(a[i]+a[i+1])//2 for i in range(0, len(a), 2)]).tobytes()
        return (0, len(data)//2, data) if f in exact else (1, len(data)//2, packed(1, data))
    with ThreadPoolExecutor(max_workers=4) as pool: made = list(pool.map(cook, files))
    index, body, at = b'', [], 16+16*len(files)
    for kind, n, data in made:
        index += struct.pack('<IIII', at, n, kind, len(data))
        body.append(data); at += len(data)
    write(OUT/'sounds.bank', struct.pack('<4sIII', b'MSB1', len(files), RATE, at)+index+b''.join(body))
    where = {f: i for i, f in enumerate(files)}

    dial = json.loads((GAME/'audio/radio/radio.json').read_text())['stations']
    streams = [(k, sounds[k]['files'][0], sounds[k].get('start') or 0, sounds[k].get('frames')) for k in long]
    streams += [(s['id'], 'radio/'+s['file'], 0, int(s['seconds']*RATE)) for s in dial]
    total = 0
    def stream(job):
        name, f, start, frames = job
        wide, data = decode(f, start, frames)
        out = struct.pack('<4sIII', b'MSL1', len(data)//(2*wide), wide, RATE)+packed(wide, data)
        write(OUT/f'long_{name}.ima', out)
        return len(out)
    with ThreadPoolExecutor(max_workers=4) as pool: total = sum(pool.map(stream, streams))
    for f in OUT.glob('long_*.ima'):
        if f.name[5:-4] not in {s[0] for s in streams}: f.unlink()

    def row(*c): text.append('\t'.join(str(x).replace('\t', ' ') for x in c))
    for k in short+long:
        s = sounds[k]
        row('sound', k, s['gain'], int(s['loop']), s['near'], int(s['stream']), s.get('caption') or '-', ','.join(str(where[f]) for f in s['files']) if not s['stream'] else '-')
    for z in sorted(used): row('zone', z, *(zones[z][k] for k in ('bed', 'reverb', 'wet', 'blend')))
    for b in json.loads((packs/'city/city.json').read_text())['blocks']: row('block', BEDS.get(b['name'], 'oldtown'), *b['box'])
    for room, name, p, v in places: row('emitter', room, name, *(round(x, 3) for x in p), v)
    for s in dial:
        row('station', s['id'], s['name'], s['dial'], s['seconds'])
        for l in s['lines']: row('line', l['at'], l['to'], l['who'], l['text'])
        for m in s['music']: row('record', m['at'], m['to'], m['title'])
    write(OUT/'sounds.dat', ('\n'.join(text)+'\n').encode())
    print(f'{len(short)} sounds in {len(files)} takes, {at/2**20:.1f} MiB. {len(streams)} long pieces, {total/2**20:.1f} MiB. {len(places)} places that make a sound.')


if __name__ == '__main__': main()
