"""Records every line in Slice/lines.py and puts each voice in its place.   python3 tools/audio/voices.py [again ID...] [mix]
Takes: build/voice/takes (kept; only new or changed phrases are recorded). Clean lines: build/voice/clean/ID.wav
The game's: audio/voice/ID.m4a and Slice/voices.json (words with their times, and how the mouth moves).
The studio's address is in build/voice/server. Voices are original, made for this game with Fish Audio Drama 3 (credit: "Built with Fish Audio")."""
import concurrent.futures as cf, difflib, hashlib, json, re, runpy, subprocess, sys, urllib.request
from pathlib import Path
import numpy as np
from scipy import signal
HERE = Path(__file__).resolve().parent; G = HERE.parents[1]; W = G / "build/voice"; TAKES = W / "takes"; CLEAN = W / "clean"; OUT = G / "audio/voice"
sys.path[:0] = [str(HERE), str(G.parent / "tools/audio")]
import synth as S
S.SR = SR = 48000
LINES = runpy.run_path(str(G / "Slice/lines.py"))["L"]
db = lambda x: 10 ** (x / 20)
plain = lambda s: re.sub(r"\s+", " ", re.sub(r"\[.*?\]|<[^>]*>", "", s)).strip()


def load(p):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True); return np.frombuffer(r.stdout, np.float32).copy()


def write(p, x, *codec):
    p.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0", *codec, str(p)], input=np.asarray(x, np.float32).tobytes(), check=True)


# ---------------------------------------------------------------- the booth
def key(who, text): return hashlib.sha1(f"{who}|{text}".encode()).hexdigest()[:14]


def record(who, text, n):
    p = TAKES / f"{key(who, text)}_{n}.wav"
    if not p.exists():
        q = urllib.request.Request((W / "server").read_text().strip() + "/api/v1/speech", json.dumps(dict(text=text, voice=who)).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(q, timeout=300) as f: p.write_bytes(f.read())
    return p


NUM = {"912": "nine twelve", "9:12": "nine twelve", "917": "nine seventeen", "7": "seven", "4": "four", "5": "five", "3": "three", "2": "two", "42": "four two", "4-2": "four two", "2:00": "two"}
def bare(s):
    s = " ".join(NUM.get(w.strip(".,?!"), w) for w in s.replace("’", "'").split()); return re.sub(r"[^a-z ]", "", s.lower().replace("-", " ").replace("alright", "all right").replace("okay", "ok")).strip()


def heard(paths):
    out = {}
    for i in range(0, len(paths), 60):
        r = subprocess.run([str(W / "hear"), *map(str, paths[i:i + 60])], capture_output=True, text=True)
        for l in r.stdout.splitlines():
            if l.startswith("{"): d = json.loads(l); out[d["file"]] = d
    return out


def envelope(x, hop=0.01):
    n = int(hop * SR); m = len(x) // n; return np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1) + 1e-12)


def trim(x):
    """From the breath before the first sound to the end of the last one."""
    e = 20 * np.log10(envelope(S.high(x, 90, 2))); top = np.percentile(e, 97); on = np.where(e > max(top - 34, -58))[0]
    if len(on) == 0: return x
    a, b = max(0, on[0] - 4), min(len(e), on[-1] + 9); y = x[a * 480:b * 480].astype(np.float32).copy(); k = min(480, len(y) // 4); y[:k] *= np.linspace(0, 1, k); k = min(1900, len(y) // 3); y[-k:] *= np.linspace(1, 0, k) ** 1.5
    return y


def judge(path, text, d):
    """0 is perfect. Wrong words, dead air, a rushed or a dragging read, and clipping all cost."""
    x = trim(load(path)); want = bare(plain(text)); got = bare(d.get("text", "")) if d else ""; sec = len(x) / SR; words = len(want.split())
    if not want: return abs(sec - 1.6) + (3 if got else 0), sec, got
    c = (1 - difflib.SequenceMatcher(None, want.replace(" ", ""), got.replace(" ", "")).ratio()) * 6
    c += max(0, sec - (0.75 + words * 0.52)) * 2 + max(0, 0.12 * words + 0.1 - sec) * 4
    e = 20 * np.log10(envelope(x)); quiet = e < np.percentile(e, 95) - 32; run = best = 0
    for q in quiet: run = run + 1 if q else 0; best = max(best, run)
    return c + max(0, best * 0.01 - 0.55) * 2 + (1 if np.abs(x).max() > 0.995 else 0), sec, got


def choose(first=3, most=8):
    todo = {key(w, t): (w, t) for w, _, p in LINES.values() for t in p if isinstance(t, str)}; score = {k: {} for k in todo}
    for n in range(0, most):
        need = [k for k, v in score.items() if n < first or min(v.values(), default=(9,))[0] > 0.35]
        if not need: break
        with cf.ThreadPoolExecutor(2) as ex: paths = list(ex.map(lambda k: record(*todo[k], n), need))
        ears = heard(paths)
        for k, p in zip(need, paths): score[k][p] = judge(p, todo[k][1], ears.get(str(p)))
        print(f"take {n + 1}: {len(need)} phrases", flush=True)
    best = {}
    for k, v in score.items():
        p = min(v, key=lambda q: v[q][0]); best[k] = p
        if v[p][0] > 0.6: print(f"  weak {v[p][0]:.1f}  {todo[k][0]}: “{plain(todo[k][1])}”  heard “{v[p][2]}” {v[p][1]:.1f}s")
    return best


# ---------------------------------------------------------------- where the voice is
rng = np.random.default_rng(23)
def peak(x, f, g, q=1.0):
    a = 10 ** (g / 40); w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); b = [1 + al * a, -2 * np.cos(w), 1 - al * a]; c = [1 + al / a, -2 * np.cos(w), 1 - al / a]; return signal.lfilter(np.array(b) / c[0], np.array(c) / c[0], x)


def squeeze(x, at=-24, ratio=2.6):
    e = np.sqrt(signal.lfilter([0.0012], [1, -0.9988], x ** 2) + 1e-10); l = 20 * np.log10(e); return x * db(-np.maximum(0, l - at) * (1 - 1 / ratio))


def taps(x, *echo):
    y = np.pad(x, (0, int(0.4 * SR))).astype(np.float64); o = y.copy()
    for ms, g, cut in echo: d = int(ms * SR / 1000); o[d:] += g * S.low(y, cut, 1)[:-d]
    return o


def wet(x, kind, k, tail=1.2): y = np.pad(x, (0, int(tail * SR))); return y * (1 - k) + k * signal.fftconvolve(y, S.room(kind)[0])[:len(y)]


OPUS = next((f for f in ("/opt/homebrew/bin/ffmpeg", "ffmpeg") if Path(f).exists() or f == "ffmpeg"))      # the other one here cannot write opus


def codec(x, rate="8k"):
    """Through a real speech codec and back, the way a phone does it."""
    e = subprocess.run([OPUS, "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0", "-ar", "8000", "-c:a", "libopus", "-b:a", rate, "-application", "voip", "-f", "ogg", "pipe:1"], input=np.asarray(x, np.float32).tobytes(), capture_output=True, check=True).stdout
    y = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "pipe:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], input=e, capture_output=True, check=True).stdout, np.float32); return np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]


def place(x, where):
    x = squeeze(S.high(x, 75, 2))
    if where in ("dry", "tape", "tape_far"): return x
    if where == "close": return wet(peak(x, 180, 1.5), "booth", 0.05, 0.3)
    if where == "lobby": return wet(peak(x, 230, 0.8), "hall", 0.085, 1.7)          # close to, in a tall room with a hard floor
    if where == "stairs": return wet(peak(x, 260, -1), "cinema", 0.12, 1.6)
    if where == "booth": return wet(peak(x, 200, 1), "booth", 0.11, 0.4)             # brick, and shelves of tins
    if where == "room": return wet(peak(x, 250, -1.5), "hall", 0.16, 2.2)
    if where in ("car", "car_near"):                      # a small padded box: glass close by, cloth everywhere, no tail
        near = where == "car_near"; y = peak(peak(S.low(x, 9500, 1), 210, 2.6, 1.2), 2600, -1.5); return taps(y, (2.1, 0.20, 5200), (3.7, -0.15, 4200), (5.9, 0.12, 3200), (9.3, -0.08, 2400), (14.5, 0.05, 1700)) * (0.86 if near else 1)
    if where in ("street", "street_near"):                # wet front walls on both sides
        far = where == "street"; y = S.low(S.high(x, 130 if far else 90, 1), 7000 if far else 11000, 1); return taps(y, (31, 0.10, 2600), (74, 0.13 if far else 0.07, 2000), (139, 0.08 if far else 0.04, 1500), (228, 0.05 if far else 0.02, 1100))
    if where == "kitchen": return S.band(wet(x, "kitchen", 0.18, 0.7), 140, 9000, 1)
    if where in ("phone", "line"): y = S.band(x, 290, 3300, 2); y = np.tanh(y * 2.4) / 2.2; return codec(y + 0.0009 * rng.standard_normal(len(y)), "9k")
    if where == "line_near": return wet(x, "booth", 0.05, 0.3)
    if where == "radio":
        y = S.band(x, 420, 2700, 3); y = np.tanh(y * 7) * 0.22; n = len(y); h = S.band(rng.standard_normal(n + int(0.42 * SR)), 500, 2900, 2) * 0.05; o = h; a = int(0.12 * SR); o[a:a + n] += y; o[:int(0.05 * SR)] *= 3; o[-int(0.13 * SR):] *= 3.4; return codec(o, "7k")
    raise KeyError(where)


def level(x, lufs): return x * db(lufs - S.loudness(np.stack([x, x])))


LOUD = dict(lobby=-22, stairs=-22, booth=-21, close=-21, room=-24, car=-19, car_near=-20, street=-22, street_near=-20, phone=-20, line=-27, line_near=-20, radio=-24, dry=-20, tape=-20, tape_far=-20, kitchen=-20)
QUIET = r"whisper|barely|very quiet|under the breath|inaudible|very soft|breath\]"


def mouth(x):
    """Thirty times a second: how far open, and how round. Good enough for a lamp-lit face."""
    n = SR // 30; m = len(x) // n; y = S.band(x, 120, 4200, 1); e = np.sqrt((y[:m * n].reshape(m, n) ** 2).mean(1)); e = np.clip(e / (np.percentile(e, 96) + 1e-6), 0, 1) ** 0.7; o = []
    for i in range(m):
        w = y[max(0, i * n - n // 2):i * n + n + n // 2] * 1.0; f = np.abs(np.fft.rfft(w * np.hanning(len(w)), 4096)); hz = np.fft.rfftfreq(4096, 1 / SR); lo, mid = f[(hz > 250) & (hz < 900)].sum(), f[(hz > 1100) & (hz < 3000)].sum(); o.append(float(np.clip((lo / (lo + mid + 1e-6) - 0.55) * 2.4, 0, 1)))
    k = np.array([0.25, 0.5, 0.25]); e = np.convolve(e, k, "same"); o = np.convolve(o, k, "same") * (e > 0.08); return [[round(float(a), 2), round(float(b), 2)] for a, b in zip(e, o)]


def mix():
    best = choose(); book = {}
    for name, (who, where, parts) in LINES.items():
        t, bits, words = 0.0, [], []
        for p in parts:
            if not isinstance(p, str): t += p; continue
            x = trim(load(best[key(who, p)])); d = " ".join(re.findall(r"\[.*?\]", p)); x = level(x, -20 - (5 if re.search(QUIET, d) else 0) + (3 if "shout" in d else 0)); bits.append((t, x))
            if plain(p): words.append(dict(text=plain(p), at=round(t, 2), to=round(t + len(x) / SR, 2)))
            t += len(x) / SR
        y = np.zeros(int(t * SR) + 480, np.float32)
        for a, x in bits: i = int(a * SR); y[i:i + len(x)] += x[:len(y) - i]
        write(CLEAN / f"{name}.wav", y, "-c:a", "pcm_f32le")
        z = level(place(y, where), LOUD[where]); m = np.abs(z).max(); z = z * min(1, 0.93 / m)
        write(OUT / f"{name}.m4a", z, "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart")
        lead = 0.12 if where == "radio" else 0
        for w in words: w["at"] = round(w["at"] + lead, 2); w["to"] = round(w["to"] + lead, 2)
        book[name] = dict(who=who, where=where, seconds=round(len(z) / SR, 2), spoken=round(t + lead, 2), words=words, mouth=[v for p in mouth(y) for v in p] if who == "Sam" else [])
    (G / "Slice/voices.json").write_text(json.dumps(book, ensure_ascii=False, separators=(",", ":"))); print(len(book), "lines,", round(sum(b["spoken"] for b in book.values())), "seconds of speech")


if __name__ == "__main__":
    TAKES.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[1] == "again":
        for i in sys.argv[2:]:
            for p in LINES[i][2]:
                if isinstance(p, str): [q.unlink() for q in TAKES.glob(key(LINES[i][0], p) + "_*.wav")]
    mix()
