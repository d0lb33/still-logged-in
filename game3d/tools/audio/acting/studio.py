"""The booth: whole takes, kept in build/voice/runs/takes. The address stays in build/voice/server: never print it or write it anywhere else."""
import hashlib, json, sys, urllib.request, urllib.error
from pathlib import Path
import concurrent.futures as cf
G = Path(__file__).resolve().parents[3]; W = G / "build/voice"; RUNS = W / "runs"; TAKES = RUNS / "takes"; sys.path.insert(0, str(G / "tools/audio"))
def ask(path, body=None, tries=2):
    q = urllib.request.Request((W / "server").read_text().strip() + path, json.dumps(body).encode() if body else None, {"Content-Type": "application/json"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(q, timeout=600) as f: return f.read()
        except urllib.error.HTTPError as e: raise RuntimeError(f"{e.code} {e.read()[:300]!r}")
        except OSError:
            if i == tries - 1: raise RuntimeError("the studio does not answer")
def take(voice, text, n=0):
    TAKES.mkdir(parents=True, exist_ok=True); p = TAKES / f"{hashlib.sha1(f'{voice}|{text}'.encode()).hexdigest()[:14]}_{n}.wav"
    if not p.exists(): p.write_bytes(ask("/api/v1/speech", dict(text=text, voice=voice)))
    return p
def takes(voice, text, n, at=2):
    with cf.ThreadPoolExecutor(at) as ex: return list(ex.map(lambda k: take(voice, text, k), range(n)))
