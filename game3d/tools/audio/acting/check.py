"""Listens once more to every finished line, one by one, after the cut: words missing, added or said twice, a sound cut off at either end.   check.py"""
import json, sys, numpy as np, ear as E, two, perform as P, studio as S
from pathlib import Path
def main():
    out = P.V.CLEAN; book = json.loads((S.G / "Slice/voices.json").read_text()); bad = []
    for i in book:
        if i == "s.breath": continue
        f = out / f"{i}.wav"; text = " ".join(P.L[i][2]); want = two.norm(E.V.plain(text)); why = []
        k = f"{f.name}|{f.stat().st_size}|{out.name}"; h = two.book.get(k)
        if h is None: h = dict(apple=E.V.heard([f]).get(str(f), {}), whisper=two.whisper(f)); two.book[k] = h; two.BOOK.write_text(json.dumps(two.book))
        (a, xa), (w, xw) = two.missed(want, h["apple"]), two.missed(want, h["whisper"]); both = a & w
        if both: why.append(f"neither hears {[want[q] for q in sorted(both)]}; whisper: {' '.join(q['w'].strip() for q in h['whisper']['words'])}")
        ea, ew = sum(len(q.split()) for _, q in xa) - len(a), sum(len(q.split()) for _, q in xw) - len(w)
        if min(ea, ew) > 0: why.append(f"said twice or added: {xw}")
        x = E.V.load(f); e = E.level(x, 960); top = np.percentile(e, 97)
        if len(e) > 20 and e[-9:-6].max() > top - 16: why.append(f"ends on a sound ({e[-9:-6].max() - top:.0f} dB)")
        if np.abs(x).max() > .98: why.append("too loud")
        if why: bad.append(i); print(i, "|", "; ".join(why), flush=True)
    print("END", len(book), "lines,", len(bad), "to look at", flush=True)
if __name__ == "__main__": main()
