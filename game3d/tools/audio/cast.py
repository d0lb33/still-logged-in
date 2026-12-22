"""Finds a voice for somebody new.
python3 tools/audio/cast.py try NAME "what the voice is like" ["a sentence to say"]     three invented voices, in build/voice/cast/NAME_1.wav and so on
python3 tools/audio/cast.py keep NAME 2                                                 the second one is that person's voice from now on
python3 tools/audio/cast.py list                                                        who has a voice
Voices are made from words alone: never from a recording, and never described as like anybody real."""
import json, sys, urllib.request
from pathlib import Path
W = Path(__file__).resolve().parents[2] / "build/voice"; OUT = W / "cast"


def ask(path, body=None):
    q = urllib.request.Request((W / "server").read_text().strip() + path, json.dumps(body).encode() if body else None, {"Content-Type": "application/json"})
    with urllib.request.urlopen(q, timeout=600) as f: return f.read()


def names():
    v = json.loads(ask("/api/v1/voices")); v = v if isinstance(v, list) else v.get("voices", [])
    return sorted({x.get("character") or x.get("name") for x in v if isinstance(x, dict)} - {None})


def main(what="list", who="", a="", say=""):
    if what == "list": print("\n".join(names())); return
    if not who: raise SystemExit(__doc__)
    OUT.mkdir(parents=True, exist_ok=True); note = OUT / f"{who}.json"
    if what == "try":
        if not a or len(a) > 350: raise SystemExit("Describe the voice in 1 to 350 letters.")
        old = json.loads(note.read_text()) if note.exists() else []; first = len(old)
        for n in range(first + 1, first + 4):
            c = json.loads(ask("/api/v1/voice-previews", dict(description=a, **({"preview_text": say} if say else {}))))
            i = c.get("candidate_id") or c.get("id"); f = OUT / f"{who}_{n}.wav"; f.write_bytes(ask(f"/api/v1/voice-previews/{i}/audio")); old.append(dict(id=i, about=a)); note.write_text(json.dumps(old, indent=1)); print(f, flush=True)
    elif what == "keep":
        if who in names(): raise SystemExit(f"{who} has a voice already; the lines recorded with it would no longer match.")
        c = json.loads(note.read_text())[int(a) - 1]; ask("/api/v1/voices", dict(character=who, candidate_id=c["id"], description=c["about"])); print(f"{who} speaks with voice {a}")
    else: raise SystemExit(__doc__)


if __name__ == "__main__":
    try: main(*sys.argv[1:])
    except OSError as e: raise SystemExit(f"The voice studio does not answer ({type(e).__name__}).")
