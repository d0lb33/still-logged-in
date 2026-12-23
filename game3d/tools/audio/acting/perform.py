"""Records the runs and keeps the best take of each.   perform.py [run name ...]      results in chosen.json; every take stays in takes/
A take is passed over when a word is missing, added or said twice (both recognisers and the sound agree), when the voice leaves the person's own, when there is no silence to cut in, or when it hangs.
Among those left, the liveliest wins: pitch that moves, loudness that moves, pauses that differ. Never the most correct one."""
import studio, voices as V, concurrent.futures as cf, collections, json, sys, runpy, numpy as np, studio as S, ear as E, cut as C, two, drift as D, re
from pathlib import Path
R = runpy.run_path(str(S.G / "Slice/lines.py")); RUNS, L = R["RUNS"], R["L"]
VOICE = V.VOICE; REF = {w: S.RUNS / f for w, f in dict(Sam="cast/Sam_a2.wav", Jules="cast/Jules_f2.wav", Maya="cast/ref_Maya.wav", Officer="cast/ref_Officer.wav", Dispatch="cast/ref_Dispatch.wav").items()}
REACH = dict(Sam=(-5, 8.5), Jules=(-4.5, 7), Maya=(-5, 9), Officer=(-5, 6), Dispatch=(-5, 6)); FIXED = {"message go": 3, "road 1": 2, "road 2": 5, "lookout": 3}                  # the user heard these and marked them good: never record or cut them again
LIMIT = {"m.kit": 1.75, "m.stayed": 1.7, "m.spare": 3.95, "m.animal": 3.3, "m.push": 4.7, "m.pages": 5.6, "r.1": 2.1, "r.2": 1.8, "r.3": 3.45, "r.4": 1.7, "r.5": 3.1}                                       # the recording's own times
BOOK = S.RUNS / "chosen.json"; book = json.loads(BOOK.read_text()) if BOOK.exists() else {}
NODS = ["[quiet] Mm-hm.", "[quiet, warm] Yeah.", "[soft] Right.", "[quiet] Okay."]
def script(name, n=0):
    """Lines that stand alone run on for ever when they are only put one after the other. They end when every line is somebody's turn, or when somebody listens: takes go to and fro between the two."""
    who, where, T = RUNS[name]; t = [("" if i in "=>" else i.partition("@")[0], 1 if i == ">" else 0, p) for i, p in T]
    if len(t) > 1 and (n % 2 if who != "Jules" else n % 4 != 3) and not any(s for _, s, _ in t): t = [q for k, l in enumerate(t) for q in (l, ("", 1, NODS[k % 4]))]
    return who, t, t[0][2] if len(t) == 1 else C.script(t) if any(s for _, s, _ in t) else "".join(f"<|speaker:0|>{p}\n" for _, _, p in t).strip()
def look(name, n):
    """-> (score or None, why not, details)"""
    who, t, text = script(name, n); f = S.take(VOICE.get(who, who), text, n); x = E.V.load(f); sec = len(x) / 48000; words = sum(len(E.V.bare(E.V.plain(p)).split()) for _, _, p in t); why = []
    if name == "breath": m = E.measure(x); return (1 if .8 < sec < 4 else None), ["length"] if not .8 < sec < 4 else [], dict(f=f.name, sec=sec, o=[["s.breath", 0, 0, sec, 0, sec]])
    if sec > 5 + words * .75 + len(t) * 1.6: return None, [f"hangs, {sec:.0f} s"], dict(f=f.name, sec=sec)
    whole = " ".join(p for _, _, p in t); k = f"{f.name}|{f.stat().st_size}"; h = two.book.get(k)
    if h is None:
        a = E.V.heard([f]).get(str(f), {}); bad, extra = two.missed(two.norm(E.V.plain(whole)), a)
        if not bad and len(extra) == 0: h = dict(apple=a, whisper=a)                                       # one of the two heard every word: nothing to ask
        else: h = two.both([f])[0]                                                                          # (a partner's words are looked at too here, but do not count)
    ours = [not q and bool(i) for i, q, p in t for _ in two.norm(E.V.plain(p))]; j = two.judge(f, whole, h, ours)
    x, o, ok, lost, gap = C.cuts(f, t, who, h)
    if any(q[2] is None for q in o) or {i for i, s, _ in t if i and not s} - {q[0] for q in o if not q[1]}: return None, ["a line was not found"], dict(f=f.name)
    if not j["ok"]: why.append(f"words {j['bad'] or 'extra'}")
    if gap < .06 and len(o) > 1: why.append(f"no silence to cut in ({gap:.2f})")
    # A run can have the right length and all its words and still be wrong: a line said twice, or something said between two lines. Every stretch of voice has to belong to a line,
    # and every line has to take about as long as its words need. (0.13 s a word is faster than anybody speaks, 1.1 s a word is something else than these words.)
    loud = E.level(x, 960); on = loud > np.percentile(loud, 95) - 26; own = np.zeros(len(on), bool)
    for i, s, a, b, u, v in o: own[max(0, int(a * 100) - 25):int(b * 100) + 30] = True
    stray = on & ~own; k = most = 0
    for q in stray: k = k + 1 if q else 0; most = max(most, k)
    if most > 40: why.append(f"{most / 100:.1f} s of voice that belongs to no line")
    for i, s, a, b, u, v in o:
        if s: continue
        p = next((q for j, w, q in t if j == i and not w), "")
        n = len(E.V.bare(E.V.plain(p)).split()); said = float(on[int(a * 100):max(int(b * 100), int(a * 100) + 1)].sum()) / 100
        if n and not .1 * n < said + .12 < .75 * n + .9: why.append(f"{i or 'lead-in'}: {said:.1f} s of voice for {n} words")
    per = {}; lo, hi = REACH[who]
    for i, s, a, b, u, v in o:
        if s or not i: continue
        y = x[int(u * 48000):int(v * 48000)]; m = E.measure(y); d = D.drift(y, who, REF[who]); per[i] = dict(hz=m["hz"], st=d["st"], colour=d["colour"], range=m["range"], sec=b - a)
        if b - a > .5 and m["hz"] and not lo <= d["st"] <= hi: why.append(f"{i}: voice {d['st']:+.0f} st")
        P = E.pauses(y, 30, .2); long = max((q - p for p, q in P if p > .1 and q < len(y) / 48000 - .1), default=0)
        if long > 2.8: why.append(f"{i}: {long:.1f} s of nothing")
        if i in LIMIT and b - a > LIMIT[i]: why.append(f"{i}: {b - a:.2f} s, too long for its place")
    y = np.concatenate([x[int(u * 48000):int(v * 48000)] for i, s, a, b, u, v in o if i and not s]); m = E.measure(y); d = D.drift(y, who, REF[who]); med = float(np.median([p["st"] for p in per.values()]))
    pa = [q - p for p, q in E.pauses(y, 30, .15)]; score = min(m["range"], 13) / 13 + min(m["move"], 4) / 5 + min(m["loud"], 26) / 26 + min(np.std(pa) if len(pa) > 1 else 0, .5) - .12 * max(0, abs(med) - 1.5) - .1 * max(0, d["colour"] - 3) - .02 * max(0, m["floor"] + 40)
    return (None if why else float(score)), why, dict(f=f.name, sec=sec, o=o, per=per, range=m["range"], move=m["move"], loud=m["loud"], colour=d["colour"], st=med, gap=gap, saved=j["saved"], fault=float(sum(3 if "words" in w else 2 for w in why) - score))
def alone(name, d, T=None):
    """Each line cut out and listened to by itself, as the player hears it. -> what neither recogniser gets: [(line, word, heard)]"""
    if name == "breath": return []
    f = S.TAKES / d["f"]; x = E.V.load(f); o = []; T = T or {i.partition("@")[0]: p for i, p in RUNS[name][2] if i not in ("=", ">")}; tmp = S.TAKES.parent / "alone"; tmp.mkdir(exist_ok=True)
    for i, s, a, b, u, v in d["o"]:
        if s or not i: continue
        g = tmp / f"{f.stem}_{i}.wav"; E.V.write(g, x[int(max(u, a - .3) * 48000):int(min(v, b + .4) * 48000)], "-c:a", "pcm_f32le"); k = f"{g.name}|{g.stat().st_size}|alone"; h = two.book.get(k); want = two.norm(E.V.plain(T[i]))
        if h is None:
            h = dict(apple=E.V.heard([g]).get(str(g), {})); h["whisper"] = two.whisper(g) if two.missed(want, h["apple"])[0] else h["apple"]; two.book[k] = h; name and two.BOOK.write_text(json.dumps(two.book))
        bad = two.missed(want, h["apple"])[0] & two.missed(want, h["whisper"])[0]
        if bad: o.append((i, [want[q] for q in sorted(bad)], " ".join(q["w"].strip() for q in h["whisper"].get("words", []))))
        g.unlink()
    return o
def same(name):
    """Is the chosen take still a take of these words by this voice?"""
    if "pieces" in book[name]: return book[name]["say"] == {i.partition("@")[0]: p for i, p in RUNS[name][2] if i not in ("=", ">")}
    who, _, text = script(name, book[name]["n"]); return book[name]["f"] == f"{S.hashlib.sha1(f'{VOICE.get(who, who)}|{text}'.encode()).hexdigest()[:14]}_{book[name]['n']}.wav"
def best(name, good=3, most=14):
    who = RUNS[name][0]; seen = []; order = [FIXED[name]] if name in FIXED else range(most)
    ahead = cf.ThreadPoolExecutor(2); jobs = {n: ahead.submit(lambda n=n: S.take(VOICE.get(who, who), script(name, n)[2], n)) for n in list(order)[:good]}
    for n in order:
        if n not in jobs: jobs[n] = ahead.submit(lambda n=n: S.take(VOICE.get(who, who), script(name, n)[2], n))
        if n + 1 in order and n + 1 not in jobs: jobs[n + 1] = ahead.submit(lambda n=n + 1: S.take(VOICE.get(who, who), script(name, n)[2], n))
        try: jobs[n].result()
        except RuntimeError: pass
        try: s, why, d = look(name, n)
        except RuntimeError as e: print("  ", name, n, "studio:", str(e)[:80], flush=True); continue
        seen.append((s, n, why, d))
        if sum(q[0] is not None for q in seen) >= good: break
    ok = sorted((q for q in seen if q[0] is not None), key=lambda q: -q[0])
    if ok:
        for q in ok:                                             # the liveliest take whose lines are all clear when they are heard alone; else the clearest
            q[3]["unclear"] = alone(name, q[3])
            if not q[3]["unclear"]: break
        s, n, _, d = min((q for q in ok if "unclear" in q[3]), key=lambda q: (sum(len(w) for _, w, _ in q[3]["unclear"]), -q[0]))
    else:
        c = [q for q in seen if "fault" in q[3]]
        if not c: print(f"!! {name}: nothing usable in {len(seen)}", {w for q in seen for w in q[2]}, flush=True); return
        s, n, why, d = min(c, key=lambda q: q[3]["fault"]); d["weak"] = why
    d["over"] = 1; d["n"] = n; d["tried"] = len(seen); d["good"] = len(ok); book[name] = d; BOOK.write_text(json.dumps(book, indent=1, default=float))
    print(f"{'WEAK' if 'weak' in d else 'ok  '} {name:20} take {n} of {len(seen)} ({len(ok)} good) {d['sec']:.1f}s" + (f" st {d['st']:+.1f} range {d['range']:.1f} loud {d['loud']:.1f}" if "st" in d else "") + (f"  {d.get('weak') or ''} {d.get('saved') or ''} {('UNCLEAR alone: ' + str(d['unclear'])) if d.get('unclear') else ''}"), flush=True)
    no = collections.Counter(re.sub(r'[-+]?[0-9.]+', '#', w) if 'words' not in w else w[:110] for q in seen if q[0] is None for w in q[2])
    if len(seen) > good + 1: print('      passed over:', dict(no.most_common(6)), flush=True)
if __name__ == "__main__":
    want = sys.argv[1:]; names = want or sorted(RUNS, key=lambda n: RUNS[n][0] == "Jules")
    if want and want[0].startswith("+"): names = [n for n in RUNS if RUNS[n][0] in want[0][1:].split(",")]
    for n in names:
        if n in book and not want:
            if "over" in book[n] and same(n): continue                                                              # the user has heard this one, or it was looked at by the newest rules
            s, why, d = look(n, book[n]["n"]) if len(RUNS[n][2]) > 1 or n == "breath" else (None, ["alone"], {})
            if s is not None and d["f"] == book[n]["f"] or n in FIXED or why == ["alone"]: book[n]["over"] = 1; print("kept", n, "" if s else why, flush=True); continue
            print("again", n, why, flush=True)
        best(n)
    print("END", flush=True)
