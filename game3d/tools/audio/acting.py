"""How a line is played, besides the mouth: what the face feels in each phrase, where the eyes go, what the hands do.   python3 tools/audio/acting.py [ID ...]
After a recording was replaced run tools/audio/clips.py, which calls this for the lines that need it.
Reads the actor's directions (Slice/lines.py) and the words' times (Slice/voices.json); writes Slice/acting.json, which Slice/Acting.swift plays. A new line gets its performance from this by itself.
MADE, below, is for moments made by hand: whatever is given there replaces what the rules would have done.
Rules used: eyes carry about 35 degrees at most, the head the rest of a larger turn; eye contact is held 2 to 5 seconds; people look away to find words and back when they are done; a hand is up before the word it belongs to, and its stroke falls on the stress."""
import json, re, subprocess, sys, zlib
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); import heard as H
G = Path(__file__).resolve().parents[2]
ns = {}; exec((G / "Slice/lines.py").read_text(), ns); RUNS = ns["RUNS"]; V = json.loads((G / "Slice/voices.json").read_text())
FEEL = dict(sad="grief sad hurt broken crying tears cracking raw shaking breaking ashamed guilty sorry pained wounded pleading begging small ache mourning heavy", fear="frightened afraid scared alarmed panicked panic startled horrified terrified shocked",
    hard="defensive stung cold bitter tense tight clipped firm closing short sick certain angry sharp", warm="warmer warm fond amused laugh smiling smile playful delighted dry wry kind gentle laughing pleased tender gently",
    still="flat level careful holding quiet low plain steady hollow stunned silence", tired="tired exhausted weary dazed exhale", think="thinking puzzled counting remembering listening hesitant slowly slow realising uneasy wary reluctant honest")
AWAY = r"window|away|not looking|ashamed|embarrassed|avoid|shame|remembering|counting|thinking|hollow|vague|lost|tired|raw|hesitant|trailing|flat"; DOWN = r"ashamed|sorry|guilty|shame|hollow|grief|raw|small"; AT = r"pleading|begging|stung|kind|gently|gentle|final|honest|firm|exposed|warm|dry|smile|certain|bitter"
# Moments made by hand. Nothing here is a time: everything hangs on a word of the line, and where that word falls is worked out from whichever recording is there.
# eyes: [a word of the phrase, where to at first, where to at its end]
# g: [the word the stroke falls on, which hand, what, how far 0..1, the word it stays until ("" is the end of the phrase), [words that get a beat]]
# A word that is said twice: "blackbird#2" is the second one. A word that is no longer in the line is named when this runs, and the rules do that phrase instead.
MADE = {
    "s.garden": dict(eyes=[("umbrella", "place", "far"), ("hours", "far", "jules"), ("blackbird", "jules", "jules")], g=[["umbrella", "L", "umbrella", 0.85, "hours", ["microphone"]], ["hours", "L", "open", 0.42, "blackbird", []]]),
    "s.gentle": dict(eyes=[("drive", "road", "jules"), ("everybody", "jules", "road")], g=[["better", "L", "wheel", 0.55, "", []]]),
}


bare, syllables = H.bare, H.syllables


def when(v, word):
    """-> number of the phrase, and the second at which a word is stressed: by its syllables' share of the phrase, moved to the nearest stress in this recording."""
    word, _, k = word.partition("#"); k = int(k or 1)
    for n, w in enumerate(q for q in v["words"] if q["text"]):
        ws = w["text"].split(); c = [syllables(x) for x in ws]
        for i, x in enumerate(ws):
            if bare(x) == bare(word):
                k -= 1
                if k == 0:
                    t = w["at"] + (w["to"] - w["at"]) * (sum(c[:i]) + c[i] * 0.4) / sum(c); near = [b for b in beats(v, w["at"], w["to"], 9) if abs(b - t) < 0.22]
                    return n, min(near, key=lambda b: abs(b - t)) if near else t
    return None


def made_of(i, v):
    """MADE for one line, in the seconds of the recording that is there. Words that are gone are left to the rules."""
    m = MADE.get(i); o = {}
    if not m: return o
    end = [w["to"] for w in v["words"] if w["text"]]; at = {w: when(v, w) for w in {e[0] for e in m.get("eyes", [])} | {x for g in m.get("g", []) for x in [g[0], *([g[4]] if g[4] else []), *g[5]]}}
    for w in at:
        if at[w] is None: print(f"{i}: '{w}' is not in the line any more; made by the rules there")
    if "eyes" in m: o["eyes"] = {at[w][0]: (a, b) for w, a, b in m["eyes"] if at[w]}
    if "g" in m and all(at[g[0]] for g in m["g"]):
        o["g"] = [[round(at[w][1], 2), side, act, size, round(max(0.35, (at[to][1] if to and at[to] else end[at[w][0]]) - at[w][1] - 0.05), 2), [round(at[x][1], 2) for x in b if at[x]]] for w, side, act, size, to, b in m["g"]]
    return o


def feel(d):
    w = set(re.findall(r"[a-z]+", d.lower())); return {k: round(min(1.0, 0.62 * len(w & set(v.split())) ** 0.6), 2) for k, v in FEEL.items() if w & set(v.split())}


def beats(v, a, b, most=3):
    """The strongest moments of a phrase, from how loud it is."""
    e = v["loud"]; k = np.convolve(np.clip((e - np.percentile(e, 95) + 30) / 30, 0, 1), np.hanning(15) / 7, "same"); t = (np.arange(len(k)) + 0.5) / 100; on = np.where((t > a + 0.08) & (t < b - 0.05))[0]; o = []
    for i in sorted(on, key=lambda i: -k[i]):
        if all(abs(t[i] - q) > (0.45 if most == 3 else 0.16) for q in o): o.append(float(t[i]))
        if len(o) == most: break
    return o


def score(i, who, text):
    v = V[i]; r = np.random.default_rng(zlib.crc32(i.encode())); q = re.findall(r"((?:\s*\[.*?\])*)([^\[]*)", text); said = []; d = ""
    for note, words in q:
        d = " ".join(re.findall(r"\[(.*?)\]", note)) or d
        if re.sub(r"<.*?>", "", words).strip(): said += [(d, re.sub(r"<.*?>", "", words).strip())]
    P, g, made = [], [], made_of(i, v); words = [w for w in v["words"] if w["text"]]; at = 0; whole = " ".join(t for _, t in said); pos = 0
    for n, w in enumerate(words):
        # which direction these words stand under
        k = whole.find(w["text"][:12], pos); k = pos if k < 0 else k; pos = k + 1; c = 0
        for dd, t in said:
            if k < c + len(t) + 1: break
            c += len(t) + 1
        a, b = w["at"], w["to"]; f = feel(dd); low = dd.lower(); ask = w["text"].endswith("?"); last = n == len(words) - 1
        first = "down" if re.search(DOWN, low) else "away" if re.search(AWAY, low) else "jules" if re.search(AT, low) or r.random() < 0.45 else ["think", "road", "down"][int(r.integers(3))]
        end = "jules" if ask or (last and not re.search(r"window|not looking|barely|shame", low)) else first if b - a < 1.6 else ("think" if first == "jules" else "jules")
        if re.search(r"window|not looking", low): first = "window"
        elif first == "away" or (first == "jules" and n == 0 and not ask and r.random() < 0.4): first = str(r.choice(["road", "window", "think", "far"], p=[0.4, 0.25, 0.2, 0.15]))
        if end == "away": end = first
        if n in made.get("eyes", {}): first, end = made["eyes"][n]
        P.append(dict(a=a, b=b, f=f, e=first, z=end, q=ask, s=[round(x, 2) for x in beats(v, a, b)]))
        if who == "Sam" and "g" not in made:
            hold = max(f.get("still", 0), f.get("tired", 0) * 0.8); want = 0.55 - 0.35 * hold + 0.15 * (f.get("hard", 0) + f.get("fear", 0)) + (0.2 if ask else 0); t = P[-1]["s"][:1]; txt = w["text"].lower()
            if b - a > 0.7 and t and r.random() < want and (not g or t[0] - g[-1][0] - g[-1][4] > 0.9):
                kind = "face" if f.get("sad", 0) > 0.7 and r.random() < 0.5 else "open" if ask or re.search(r"\b(no|not|never|nobody|nothing|don't|didn't|everybody|all|any)\b", txt) else "self" if re.search(r"\b(i|me|my)\b", txt) and r.random() < 0.35 else "talk"
                side = "L" if kind in ("face", "self") or r.random() < 0.62 else "B"; size = float(np.clip(0.50 + 0.25 * f.get("hard", 0) + 0.3 * f.get("fear", 0) - 0.18 * hold + r.normal(0, 0.06), 0.28, 0.85)); size = 1.0 if kind in ("face", "self") else size
                g.append([round(t[0], 2), side, kind, round(size, 2), round(float(np.clip(b - t[0] - 0.1, 0.35, 1.8)), 2), [x for x in P[-1]["s"][1:] if x > t[0] + 0.35]])
    return dict(p=P, g=made.get("g", g))


def make(ids=None):
    """All of them, or only these: the others stay as they are, to the letter."""
    V.clear(); V.update(json.loads((G / "Slice/voices.json").read_text())); f = G / "Slice/acting.json"; out = json.loads(f.read_text()) if ids is not None and f.exists() else {}
    for i, text in [(i.split("@")[0], t) for _, _, run in RUNS.values() for i, t in run] + [q for t in ns["TALKS"].values() for q in t]:
        if i in V and V[i]["who"] in ("Sam", "Jules") and (ids is None or i in ids): V[i]["loud"] = H.loud(H.load(G / f"audio/voice/{i}.m4a")); out[i] = score(i, V[i]["who"], text)
    f.write_text(json.dumps(out, separators=(",", ":"))); sam = [k for k in out if V[k]["who"] == "Sam"]; miss = [k for k in V if V[k]["who"] in ("Sam", "Jules") and k not in out]
    if miss: print("no score for", *miss)
    print(len(out), "lines;", len(sam), "of Sam's,", sum(bool(out[k]["g"]) for k in sam), "of them with something for the hands")


if __name__ == "__main__": make(sys.argv[1:] or None)
