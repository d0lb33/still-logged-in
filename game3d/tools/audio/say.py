"""Somebody says a new sentence, with a face to go with it.   python3 tools/audio/say.py OUT "[direction] Text. More text." [Sam] [car|dry|street|phone]
Writes OUT.m4a (in its place), OUT.wav (clean) and OUT.json (the face, as Slice/lips.json with one line). Prints what goes on, one step a line."""
import re, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import voices as V, talk


def phrases(text):
    """One thought at a time, each with the direction that holds for it: long lines fall apart in the studio."""
    out, how = [], ""
    for bit in re.findall(r"\[[^\]]*\]|[^\[]+", text):
        if bit.startswith("["): how = bit; continue
        for s in re.findall(r"[^.!?…]+[.!?…]*[\"”']?", bit):
            if V.bare(s): out.append((how + " " + s.strip()).strip())
    return out


def main(out, text, who="Sam", where="car"):
    """The whole text is spoken in one go, and stays in one piece."""
    V.TAKES.mkdir(parents=True, exist_ok=True); out = Path(out); P = phrases(text); best = None
    if not P: raise SystemExit("Nothing to say.")
    for n in range(3):                                                                     # the take whose sound fits the written words; no recogniser
        print(f"Recording, take {n + 1}", flush=True); f = V.record(who, text, n); c = talk.unfit(V.load(f), text)
        if best is None or c < best[0]: best = (c, f)
        if best[0] < 12: break
    y = V.trim(V.load(best[1])); y = np.concatenate([V.level(y, -20), np.zeros(480, np.float32)])
    V.write(out.with_suffix(".wav"), y, "-c:a", "pcm_f32le"); z = V.level(V.place(y, where), V.LOUD[where]); z = z * min(1, 0.93 / np.abs(z).max()); V.write(out.with_suffix(".m4a"), z, "-c:a", "aac", "-b:a", "128k")
    print("Working out the face", flush=True)
    r = subprocess.run([sys.executable, str(V.HERE / "lips.py"), "one", str(out.with_suffix(".wav")), " ".join(P), str(out.with_suffix(".json")), who], capture_output=True, text=True)
    if r.returncode: raise SystemExit((r.stderr.strip().splitlines() or ["The face could not be made."])[-1])
    print("Done", flush=True)


if __name__ == "__main__":
    try: main(*sys.argv[1:])
    except OSError as e: raise SystemExit("The voice studio does not answer." if "urlopen" in str(e) or "refused" in str(e) else str(e))
