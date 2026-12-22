"""The checks for a finished head: python3 people/face_check.py NAME [beside=OTHER]
Needs build/sandbox/People.app with NAME in it (tools/sandbox.sh). Writes three sheets to build/faces/check/NAME: views, moves, lids; and prints how the mouth does on every recorded line, against OTHER's."""
import base64, json, os, subprocess, sys, zlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent)); from describe import ROOT, names; from facekit import LM
args = [a for a in sys.argv[1:] if "=" not in a]; opt = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
if not args: raise SystemExit("whose? people/face_check.py NAME")
NAME = args[0]; APP = ROOT / "build/sandbox/People.app"; there = sorted(p.name for p in (APP / "Contents/Resources/people").glob("*") if (p / "face.bin").exists())
if NAME not in there: raise SystemExit(f"{NAME} is not in the sandbox, only {', '.join(there) or 'nobody'}. Run people/face.sh {NAME} and tools/sandbox.sh first.")
BY = opt.get("beside") or next((n for n in there if n != NAME), None); OUT = ROOT / "build/faces/check" / NAME; OUT.mkdir(parents=True, exist_ok=True)
VIEWS = [("front, studio", "studio", 0, 1), ("three-quarter, studio", "studio", -40, 1), ("side", "studio", -90, 1), ("back", "studio", 180, 1, "-lamp", "150,30"), ("car at night", "seat", -45, 1), ("daylight", "day", -20, 1), ("close, car", "seat", -25, 2.2), ("eyes", "studio", -10, 3)]
MOVES = dict(blink="eyeBlink=1", half="eyeBlink=0.5", squint="eyeSquint=1,cheekSquint=.7", smile="mouthSmile=.9,cheekSquint=.5", frown="mouthFrown=.9,browDown=.8", brows="browInnerUp=1,browOuterUp=.8", angry="browDown=1,noseSneer=.7", open="jawOpen=.8", oo="mouthPucker=1,jawOpen=.15", funnel="mouthFunnel=.9,jawOpen=.3", press="mouthPress=1", ee="mouthStretch=.8,jawOpen=.2,mouthSmile=.3", aside="eyeLookOut_L=1,eyeLookIn_R=1", down="eyeLookDown=1", tongue="tongueUp=1,jawOpen=.35")
LIDS = ["eyeBlink=0.2", "eyeBlink=0.4", "eyeBlink=0.6", "eyeBlink=0.8", "eyeBlink=1", "eyeLookDown=0.6", "eyeBlink=0.5,eyeLookOut_L=.8,eyeLookIn_R=.8", "eyeBlink=0.5,eyeLookUp=.7"]


def shot(*a, size):
    f = OUT / "one.png"; f.unlink(missing_ok=True); subprocess.run([APP / "Contents/MacOS/People", "-shot", f, "-who", NAME, "-still", "-size", "%dx%d" % size, *map(str, a)], capture_output=True)
    if not f.exists(): raise SystemExit(f"the sandbox gave no picture for {a}")
    i = Image.open(f).convert("RGB"); i.load(); f.unlink(); return i


def sheet(name, pics, wide):
    w, h = pics[0][1].size; o = Image.new("RGB", (w * wide, h * -(-len(pics) // wide)))
    for k, (t, i) in enumerate(pics): ImageDraw.Draw(i).text((8, 8), t, fill="white"); o.paste(i, (k % wide * w, k // wide * h))
    o.save(OUT / f"{name}.png"); print(OUT.relative_to(ROOT) / f"{name}.png")


def mouth(n):
    """How far the lips are apart (mm, negative where they press into each other) and how wide the mouth is, through every recorded line."""
    f = next(p for p in (ROOT / f"build/faces/try/{n}/in/{n}_kit.npz", ROOT / f"build/people/{n}_kit.npz") if p.exists() and (p.parent.name == "people" or n == NAME or not (ROOT / f"build/people/{n}_kit.npz").exists()))
    k = np.load(f); own = [str(x) for x in k["names"]]; ids = [LM[i] for i in range(68)]; V, E = k["V"][ids].astype(float), k["E"][:, ids].astype(float); M = np.zeros((len(ch), 68, 3)); U, D = [61, 62, 63], [67, 66, 65]
    for i, c in enumerate(ch):
        if c in own: M[i] = E[own.index(c)]
    g = {}
    for l, a in T.items(): P = V + np.einsum("tc,cij->tij", a, M); g[l] = np.stack([(P[:, U, 2] - P[:, D, 2]).mean(1), np.linalg.norm(P[:, 60] - P[:, 64], axis=1)], 1)
    a = np.concatenate(list(g.values())); print(f"{n}: lips apart at rest {(V[U, 2] - V[D, 2]).mean():.1f} mm; while talking 1 % of the time under {np.percentile(a[:, 0], 1):.1f}, half under {np.percentile(a[:, 0], 50):.1f}, 1 % over {np.percentile(a[:, 0], 99):.1f}"); return g


sheet("views", [(t, shot("-light", l, "-round", r, "-zoom", z, *more, size=(640, 760))) for t, l, r, z, *more in VIEWS], 4)
two = ["-beside", BY] if BY else []; sheet("moves", [(t, shot("-light", "seat", "-round", -15, "-zoom", 1.55, "-set", s, *two, size=(800, 496))) for t, s in MOVES.items()], 3)
sheet("lids", [(s, shot("-light", "seat", "-bare", "-round", -12, "-zoom", 2.4, "-set", s, *two, size=(1200, 675)).crop((0, 110, 1200, 360))) for s in LIDS], 2)
L = json.loads((ROOT / "Slice/lips.json").read_text()); ch = L["channels"]; top = np.array(L["top"]) / L["unit"]
T = {k: (np.cumsum(np.frombuffer(zlib.decompress(base64.b64decode(t["d"]), -15), "<i2").reshape(len(ch), t["n"]).astype(np.int32), 1) * top[:, None]).T for k, t in L["lines"].items()}
a = mouth(NAME); bad = []; low = min(x[:, 0].min() for x in a.values())
if low < -4: bad.append(f"the lips go {-low:.1f} mm through each other; thin lips rest too close: raise shape.measures upper_lip or lower_lip a little")
if not any(x[:, 0].min() < 0.6 for x in a.values()): bad.append("the lips never meet: m, b and p will look wrong; lower upper_lip or lower_lip")
if BY:
    b = mouth(BY); q = [np.corrcoef(a[l][:, 0], b[l][:, 0])[0, 1] for l in a]; print(f"opening and closing together with {BY}: worst line {min(q):.3f}, middle {np.median(q):.3f}")
    if np.median(q) < 0.95: bad.append(f"the mouth does not follow the lines as {BY}'s does")
for w in bad: print("NOT GOOD:", w)
print("the mouth passes" if not bad else "", "Now look at the three sheets: people/guide/face.md, part 6, says for what.")
