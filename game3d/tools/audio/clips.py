"""After recordings in audio/voice were replaced: makes lips, looks and gestures again, for those lines only.   python3 tools/audio/clips.py [check] [ID ...]
       python3 tools/audio/clips.py accept       a set that came complete, with its own voices.json and lips.json: those stay as they are, only gestures are made
       python3 tools/audio/clips.py ID --phrases 0.0-1.1,1.4-2.9      one line, with the times of its phrases told: the way out for a line that was refused
Works from what was delivered: audio/voice/ID.m4a (the dry voice) and the words in Slice/lines.py. No studio, no recogniser. tools/audio/clips.json remembers the sound each line was made from.
check: says what would be done and changes nothing. ID ...: these lines, whether their sound changed or not (after new words or directions in lines.py).
Writes Slice/lips.json and Slice/acting.json, only the lines concerned, and of these lines "seconds", "spoken", "words" (if they don't fit the clip) and "mouth" in Slice/voices.json. A line whose phrases cannot be told apart is named and left as it was; it comes up again next time.
Sound files are never written. ID_air.m4a is the same voice in its room: if it is not the same recording as ID.m4a, the line is named, as two voices would be heard. How long the room goes on sounding does not matter."""
import hashlib, json, sys
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent; G = HERE.parents[1]; sys.path.insert(0, str(HERE))
import heard as H
import lips as L
import acting as A
BOOK, MADE, DRY = G / "Slice/voices.json", HERE / "clips.json", G / "audio/voice"
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()[:24]
both = lambda i: [sha(DRY / f"{i}.m4a"), sha(DRY / f"{i}_air.m4a") if (DRY / f"{i}_air.m4a").exists() else ""]
line = lambda d: json.dumps(d, separators=(",", ":"))


def settle(i, v, x, told=None):
    """-> (phrases for the lips, words for voices.json, what is wrong). The times that are there are kept when they fit."""
    who, _, parts = L.LINES[i]; P = [p for p in parts if isinstance(p, str)]; said = [L.VO.plain(p) for p in P]; T = [t for t in said if L.words(t)]
    old = [w for w in v["words"] if w["text"]]
    if not T: return [(p, 0, len(x) / H.SR) for p in P], v["words"], ""
    if told:
        if len(told) != len(T): return None, None, f"{len(told)} times were told for {len(T)} phrases: " + " | ".join(T)
        if any(b <= a for a, b in told) or any(q[0] < p[1] for p, q in zip(told, told[1:])) or told[0][0] < 0 or told[-1][1] > len(x) / H.SR + 0.02: return None, None, f"the times told are not in order, or outside the clip ({len(x) / H.SR:.2f} s)"
        q = told; got = [dict(text=t, at=a, to=b) for t, (a, b) in zip(T, q)]
    elif [w["text"] for w in old] == T and H.fits(x, old): got = v["words"]; q = [(w["at"], w["to"]) for w in old]
    else:
        q, why = H.phrases(x, T)
        if q is None: return None, None, why
        if len(T) > 1:                                                                      # a second opinion: every sound of the known words laid along the clip. Both must put the cuts in the same places
            o = L.sounds_of(DRY / f"{i}.m4a", " ".join(T), who)[2]; k = 0
            for n, t in enumerate(T):
                c = len(L.words(t)); own = [s for s in o if k <= s["w"] < k + c]; k += c
                if not own or n and abs(own[0]["a"] - q[n][0]) > 0.3 or n < len(T) - 1 and abs(own[-1]["b"] - q[n][1]) > 0.3: return None, None, f"the pauses found don't agree with the words, at: {t}"
        got = [dict(text=t, at=round(float(a), 2), to=round(float(b), 2)) for t, (a, b) in zip(T, q)]
    k = iter(q); return [(p, *(next(k) if L.words(t) else (0, len(x) / H.SR))) for p, t in zip(P, said)], got, ""


def same(x, y):
    """Is y the voice x in its room? The same recording gives one sharp peak where its direct sound lies, whatever the room adds; another take gives none. -> what is wrong, or "" """
    n = 1 << int(np.ceil(np.log2(len(x) + len(y)))); c = np.fft.rfft(y, n) * np.conj(np.fft.rfft(x, n)); f = np.fft.rfftfreq(n, 1 / H.SR); c = np.fft.irfft(c / (np.abs(c) + 1e-9) * ((f > 150) & (f < 5000)), n)
    k = H.SR // 2; w = np.abs(np.concatenate([c[-k:], c[:k]])); p = int(w.argmax()); at = (p - k) / H.SR
    if w[p] < 30 * np.sqrt((c ** 2).mean()) or not -0.01 < at < 0.08: return "is another recording"          # measured on 200 true pairs (34 and more, 0 to 0.043 s) and 196 false ones
    return "" if len(y) > len(x) - 0.02 * H.SR else f"ends before the voice does ({len(y) / H.SR:.2f} s, the voice {len(x) / H.SR:.2f} s)"


def accept(V, lips, todo, dry):
    """A set that came complete: words, times, lips and mouth stay as they were delivered. Only the gestures are made, on its times."""
    good, bad = [], []
    for i in todo:
        x = H.load(DRY / f"{i}.m4a"); v = V[i]; long = len(x) / H.SR; w = v["words"]; k = "spoken" if (DRY / f"{i}_air.m4a").exists() else "seconds"; n = lips["lines"].get(i, {}).get("n", 0) / lips["fps"]
        why = "it has no lips" if not n else f"its lips last {n:.2f} s, the voice {long:.2f} s" if n < long - 0.1 or n > long + 1.6 else f"voices.json says {v[k]} s, the clip has {long:.2f} s" if abs(v[k] - long) > 0.06 else "its words end after the voice" if w and w[-1]["to"] > long + 0.05 else ""
        bad.append((i, why)) if why else good.append(i)
    if good and not dry: A.make([i for i in good if V[i]["who"] in ("Sam", "Jules")])
    return good, bad


def main(a):
    told = None
    if "--phrases" in a:
        k = a.index("--phrases"); told = [tuple(float(z) for z in q.split("-")) for q in a[k + 1].split(",")]; a = a[:k] + a[k + 2:]
        if len([i for i in a if i != "check"]) != 1: print("--phrases is for one line: clips.py ID --phrases 0.0-1.1,1.4-2.9"); return 1
    dry = "check" in a; whole = "accept" in a; asked = [i for i in a if i not in ("check", "accept")]; text = BOOK.read_text(); V = json.loads(text); done = json.loads(MADE.read_text()); f = G / "Slice/lips.json"; lips = json.loads(f.read_text()); before = {i: line(d) for i, d in lips["lines"].items()}
    unknown = [i for i in asked if i not in V or i not in L.LINES]; gone = [i for i in V if not (DRY / f"{i}.m4a").exists()]; todo = [i for i in V if i not in gone and i in L.LINES and (i in asked if asked else both(i) != done.get(i, [])[:2])]
    if unknown: print("not a line of the game:", *unknown)
    if gone: print("no sound for:", *gone)
    owed = [(i, d[2][6:]) for i, d in done.items() if len(d) > 2 and i in V and i not in todo]; shout = lambda q: [print(f"  !!! ROOM SOUND {i}: {i}_air.m4a {why}. Replace it together with {i}.m4a, or two voices are heard") for i, why in q]
    if not todo: print("every line was made from the sound that is there: nothing to do"); shout(owed); return 1 if gone or unknown or owed else 0
    ref = json.loads((L.OUT / "ref.json").read_text()); named, made, moved, rooms = [], [], [], []
    for i in todo:
        why = "is missing" if done.get(i, ["", ""])[1] and not (DRY / f"{i}_air.m4a").exists() else same(H.load(DRY / f"{i}.m4a"), H.load(DRY / f"{i}_air.m4a")) if (DRY / f"{i}_air.m4a").exists() else ""
        if why: rooms.append((i, why))
    if whole:
        made, named = accept(V, lips, todo, dry)
        if made and not dry: done.update({i: both(i) + (["room: " + dict(rooms)[i]] if i in dict(rooms) else []) for i in made}); MADE.write_text(json.dumps(done, indent=0, sort_keys=True))
        print(f"{'would be taken' if dry else 'taken'} as delivered, lips and times untouched: {len(made)} lines")
        for i, why in named: print(f"  NOT TAKEN {i}: {why}")
        shout(rooms + owed); return 1 if named or gone or unknown or rooms or owed else 0
    for i in todo:
        x = H.load(DRY / f"{i}.m4a"); v = V[i]; who = L.LINES[i][0]; phr, words, why = settle(i, v, x, told)
        long = len(x) / H.SR; air = DRY / f"{i}_air.m4a"; ok = air.exists() and i not in dict(rooms); room = len(H.load(air)) / H.SR if ok else long + (max(0, v["seconds"] - v["spoken"]) if air.exists() else 0); own = max(0, v["seconds"] - v["spoken"]) if not air.exists() else 0          # telephone, tape: some silence is in the clip itself
        if why: named.append((i, why)); continue
        new = dict(spoken=round(long - own, 2), seconds=round(room, 2), words=words, mouth=[z for p in L.VO.mouth(x) for z in p] if v["mouth"] else v["mouth"]); own = {k: b for k, b in new.items() if (v[k] != b if k in ("words", "mouth") else abs(v[k] - b) > 0.05)}
        made.append(i)
        if own: moved.append((i, {k: v[k] for k in own}, own))
        if dry: continue
        v.update(own); L.REF.clear(); L.REF.update(ref); L.line = lambda _, r=(x, phr, True): r; _, p, o, _ = L.sounds(i)
        if o and abs((L.loud(L.tone(x)[0], o) or ref[who]) - ref[who]) > 9: L.REF.pop(who)                    # recorded at another level: measured by itself
        lips["lines"][i] = L.track(L.act(x, p, o, who, sum(map(ord, i)) * 7 + 3)[1])
    if not dry and made:
        assert all(line(lips["lines"][i]) == b for i, b in before.items() if i not in made)
        if moved: BOOK.write_text(line(V) + ("\n" if text.endswith("\n") else ""))
        f.write_text(line(lips)); A.make([i for i in made if V[i]["who"] in ("Sam", "Jules")]); done.update({i: both(i) for i in made if i not in dict(rooms)}); done.update({i: [*both(i), "room: " + why] for i, why in rooms if i in made}); MADE.write_text(json.dumps(done, indent=0, sort_keys=True))
    print(("would be made again: " if dry else "made again: ") + (", ".join(made) or "none"))
    for i, was, now in moved: print(f"  {i}: voices.json", "; ".join(f"{k} {was[k]} -> {now[k]}" if k in ("seconds", "spoken") else "mouth" if k == "mouth" else "words " + ", ".join(f"{w['at']}-{w['to']}" for w in was[k]) + " -> " + ", ".join(f"{w['at']}-{w['to']}" for w in now[k]) for k in now))
    for i, why in named: print(f"  NOT DONE {i}: {why}. It keeps its old lips and gestures. To tell its times: python3 tools/audio/clips.py {i} --phrases FROM-TO,FROM-TO")
    shout(rooms + owed)
    return 1 if named or gone or unknown or rooms or owed else 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
