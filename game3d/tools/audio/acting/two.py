"""Two recognisers and the sound itself. A mismatch is a question. Words are fine when either recogniser hears them, or when contractions are only softened;
where both miss the same word, the aligner says whether the sound fits the written words as well as what was heard."""
import os; os.environ["HF_HUB_OFFLINE"] = "1"
import difflib, json, numpy as np, ear as E, ask as Q, lips as Lp, studio as S
MODEL = S.W / "whisper-large-v3"; BOOK = S.RUNS / "heard.json"; book = json.loads(BOOK.read_text()) if BOOK.exists() else {}; _m = None
WHISPER = False
def whisper(f):
    if not WHISPER: return E.V.heard([f]).get(str(f), {})          # the user judges by ear: no Whisper until he asks for it
    global _m
    if _m is None:
        from faster_whisper import WhisperModel; _m = WhisperModel(str(MODEL), device="cpu", compute_type="int8", cpu_threads=12, local_files_only=True)
    seg, _ = _m.transcribe(str(f), language="en", condition_on_previous_text=False, beam_size=5, word_timestamps=True); return dict(words=[dict(w=w.word, a=float(w.start), b=float(w.end), p=round(float(w.probability), 2)) for s in seg for w in s.words])
def both(files):
    k = lambda f: f"{f.name}|{f.stat().st_size}"; new = [f for f in files if k(f) not in book]
    if new:
        A = E.V.heard(new)
        for f in new: book[k(f)] = dict(apple=A.get(str(f), {}), whisper=whisper(f)); BOOK.write_text(json.dumps(book))
    return [book[k(f)] for f in files]
CON = {"she'd": "she", "she's": "she", "you'd": "you", "i'd": "i", "i've": "i", "we'd": "we", "they'd": "they", "they've": "they", "they're": "they", "that's": "that", "it's": "it", "he'd": "he", "clock's": "clock", "standing": "stand", "there's": "there", "somebody's": "somebody", "you're": "you", "ok": "okay", "goodnight": "good night"}
def norm(t): return " ".join(CON.get(w, w) for w in Lp.words(t)).split()
def missed(want, H):
    got = [w for q in H.get("words", []) for w in norm(q["w"])]; o = []; bad = set(); extra = []
    for op, a, b, c, d in difflib.SequenceMatcher(None, want, got, False).get_opcodes():
        if op != "equal": bad |= set(range(a, b)); extra += [(a, " ".join(got[c:d]))] if d > c else []
    return bad, extra
def judge(f, text, h=None, ours=None):
    """ours: which of the words matter (a partner's do not). -> dict(ok, soft: words only one of them missed, bad: [(word, heard, fit)])"""
    h = h or both([f])[0]; want = norm(E.V.plain(text)); (a, xa), (w, xw) = missed(want, h["apple"]), missed(want, h["whisper"]); both_ = sorted(q for q in a & w if ours is None or ours[q]); bad, saved = [], []
    if both_:
        x = E.V.load(f); D = Q.doubts(x, h["whisper"], text)
        for i in both_:
            hit = [d for d in D if want[i] in norm(d[0])]; g = max((d[4] for d in hit), default=0.0); (bad if g < -0.8 else saved).append((want[i], hit[0][1] if hit else "", float(g)))
    k = 0
    for i in both_: k = k + 1 if i - 1 in both_ else 1; gone = k >= 3 or (locals().get('gone') or False)          # three words running that neither hears: they are not there
    if both_ and gone: bad.append((" ".join(want[i] for i in both_), "nothing", -9.0))
    n1 = sum(len(e.split()) for _, e in xa); n2 = sum(len(e.split()) for _, e in xw); extra = min(n1 - len(a), n2 - len(w))                    # both hear more words than were written: something is said twice
    return dict(ok=not bad and extra <= 1, bad=bad, saved=saved, extra=extra, apple=len(a), whisper=len(w), n=len(want))
