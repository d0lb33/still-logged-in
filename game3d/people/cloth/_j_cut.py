"""(Frozen copy of the "wardrobe" helper's work in things/, fitted to Jules. Improve it there, not here.) The paper patterns for Sam's clothes: each piece as it lies flat on the cutting table, which edges are sewn together, and where each piece hangs round him before it falls.
A piece's own axes: u to the right and v up as you look at the OUTSIDE of the cloth, metres. Any fineness can be cut from the same paper, so a coarse fall, a fine fall and the game's mesh all share one map."""
import numpy as np
from scipy.optimize import brentq
from scipy.spatial import Delaunay

from _j_rig import B_, REST, V, body, ramp, unit

HPS = 1.527 * 1.04 / 1.065                                                # height of the point where the shoulder seam meets the neck, on him


def bez(*p, n=60):
    t = np.linspace(0, 1, n)[:, None]; p = [np.array(q, float) for q in p]
    while len(p) > 1: p = [a * (1 - t) + b * t for a, b in zip(p, p[1:])]
    return p[0]


def join(*c): return np.vstack([c[0]] + [x[1:] for x in c[1:]])
def cr(a, b): return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
def long(c): return float(np.linalg.norm(np.diff(c, axis=0), axis=1).sum())
def even(c, n): s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; t = np.linspace(0, s[-1], n + 1); return np.stack([np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])], 1)
def flip(e): return {k: c * [-1, 1] for k, c in e.items()}


# each piece: its edges in order round it (either way; it is turned to run anticlockwise)
def jacket():
    nb, nf = (0.086, -0.0), (0.084, 0.0); sb, sf = (0.236, -0.050), (0.234, -0.056); ua, hem = -0.290, -0.690; EXT = 0.024
    fh = lambda s: bez(sf, (0.196, -0.125), (0.193, -0.262), (0.290, ua)); bh = lambda s: bez(sb, (0.212, -0.120), (0.208, -0.255), (0.288, ua))
    front = dict(open=np.array([(-EXT, hem), (-EXT, -0.088)]), lap=np.array([(-EXT, -0.088), (0, -0.086)]), neck=bez((0, -0.086), (0.040, -0.086), (0.076, -0.056), nf), shoulder=np.array([nf, sf]), hole=fh(0), side=bez((0.290, ua), (0.282, -0.48), (0.280, hem)), hem=bez((0.280, hem), (0.12, hem - 0.006), (-EXT, hem)))
    back = dict(neckL=bez((0, -0.020), (0.045, -0.020), (0.074, -0.014), nb), shoulderL=np.array([nb, sb]), holeL=bh(0), sideL=bez((0.288, ua), (0.280, -0.48), (0.278, hem)), hem=bez((0.278, hem), (0, hem - 0.010), (-0.278, hem)))
    for k in ("side", "hole", "shoulder", "neck"): back[k + "R"] = back[k + "L"][::-1] * [-1, 1]
    order = ["hem", "sideR", "holeR", "shoulderR", "neckR", "neckL", "shoulderL", "holeL", "sideL"]
    # the sleeve's head is drawn to fit the hole it goes into
    deep = 0.135; cap = lambda w, a, b: bez((0, 0), (w * a, 0.004), (w * b, -deep), (w, -deep)); half = lambda L, a, b: brentq(lambda w: long(cap(w, a, b)) - L * 1.012, 0.10, 0.40)
    wf, wb = half(long(front["hole"]), 0.62, 0.46), half(long(back["holeL"]), 0.68, 0.50); end = -0.618; cw = 0.128
    # left sleeve: u+ is toward his back
    capb, capf = cap(wb, 0.68, 0.50), cap(wf, 0.62, 0.46) * [-1, 1]
    sleeve = dict(capB=capb, underB=bez((wb, -deep), (wb * 0.92, -0.33), (cw, end)), cuff=np.array([(cw, end), (-cw, end)]), underF=bez((-cw, end), (-wf * 0.92, -0.33), (-wf, -deep)), capF=capf[::-1])
    cuff = dict(top=np.array([(0.098, 0), (-0.098, 0)]), sideF=np.array([(-0.098, 0), (-0.098, -0.046)]), low=np.array([(-0.098, -0.046), (0.098, -0.046)]), sideB=np.array([(0.098, -0.046), (0.098, 0)]))
    nl, bl = long(front["neck"]), long(back["neckL"]); L = nl + bl; H = 0.088
    collar = dict(seamR2=bez((-L, 0.010), (-L + 0.03, 0.004), (-bl, 0)), seamR1=np.array([(-bl, 0), (0, 0)]), seamL1=np.array([(0, 0), (bl, 0)]), seamL2=bez((bl, 0), (L - 0.03, 0.004), (L, 0.010)), endL=np.array([(L, 0.010), (L + 0.010, 0.045), (L + 0.024, 0.102)]), top=bez((L + 0.024, 0.102), (0.10, H - 0.002), (-0.10, H - 0.002), (-L - 0.024, 0.102)), endR=np.array([(-L - 0.024, 0.102), (-L - 0.010, 0.045), (-L, 0.010)]))
    # u of the collar runs to HIS left as seen from outside-behind... it is worn wrong side out below the roll: its outside, once turned down, is the side toward the neck here
    P = dict(frontL=front, frontR=flip(front), back={k: back[k] for k in order}, sleeveL=sleeve, sleeveR=flip(sleeve), cuffL=cuff, cuffR=flip(cuff), collar=collar)
    S = [("frontL.shoulder", "back.shoulderR"), ("frontR.shoulder", "back.shoulderL"), ("frontL.side", "back.sideR"), ("frontR.side", "back.sideL"), ("sleeveL.capF", "frontL.hole"), ("sleeveL.capB", "back.holeR"), ("sleeveR.capF", "frontR.hole"), ("sleeveR.capB", "back.holeL"),
         ("sleeveL.underF", "sleeveL.underB"), ("sleeveR.underF", "sleeveR.underB"), ("sleeveL.cuff", "cuffL.top"), ("sleeveR.cuff", "cuffR.top"), ("cuffL.sideF", "cuffL.sideB"), ("cuffR.sideF", "cuffR.sideB"),
         ("collar.seamL2", "frontR.neck"), ("collar.seamR2", "frontL.neck"), ("collar.seamL1", "back.neckL"), ("collar.seamR1", "back.neckR")]
    return P, S


HOODL = 0.0; HANG = (0.075, 0.055)          # the hood starts this far behind and above the back, clear of it
def parka():
    """A fishtail parka: long, roomy, drawn in at the waist by a cord, a two-piece hood."""
    global HOODL
    nb, nf = (0.090, 0.0), (0.088, 0.0); sb, sf = (0.232, -0.048), (0.230, -0.054); ua, hem = -0.300, -0.800; EXT = 0.030
    fh = bez(sf, (0.196, -0.130), (0.194, -0.270), (0.300, ua)); bh = bez(sb, (0.212, -0.125), (0.208, -0.262), (0.298, ua))
    front = dict(open=np.array([(-EXT, hem), (-EXT, -0.092)]), lap=np.array([(-EXT, -0.092), (0, -0.090)]), neck=bez((0, -0.090), (0.042, -0.090), (0.080, -0.058), nf), shoulder=np.array([nf, sf]), hole=fh, side=bez((0.300, ua), (0.284, -0.50), (0.304, hem)), hem=bez((0.304, hem), (0.14, hem - 0.004), (-EXT, hem)))
    back = dict(neckL=bez((0, -0.020), (0.047, -0.020), (0.078, -0.014), nb), shoulderL=np.array([nb, sb]), holeL=bh, sideL=bez((0.298, ua), (0.284, -0.50), (0.302, hem)), hem=join(bez((0.302, hem), (0.22, hem - 0.046), (0.120, hem - 0.066)), bez((0.120, hem - 0.066), (0.012, hem - 0.086), (0.0, hem + 0.030)), bez((0.0, hem + 0.030), (-0.012, hem - 0.086), (-0.120, hem - 0.066)), bez((-0.120, hem - 0.066), (-0.22, hem - 0.046), (-0.302, hem))))
    for k in ("side", "hole", "shoulder", "neck"): back[k + "R"] = back[k + "L"][::-1] * [-1, 1]
    order = ["hem", "sideR", "holeR", "shoulderR", "neckR", "neckL", "shoulderL", "holeL", "sideL"]; deep = 0.128; cap = lambda w, a, b: bez((0, 0), (w * a, 0.004), (w * b, -deep), (w, -deep)); half = lambda L, a, b: brentq(lambda w: long(cap(w, a, b)) - L * 1.010, 0.10, 0.45)
    wf, wb = half(long(fh), 0.62, 0.46), half(long(bh), 0.68, 0.50); end = -0.618; cw = 0.140; capb, capf = cap(wb, 0.68, 0.50), cap(wf, 0.62, 0.46) * [-1, 1]
    sleeve = dict(capB=capb, underB=bez((wb, -deep), (wb * 0.92, -0.33), (cw, end)), cuff=np.array([(cw, end), (-cw, end)]), underF=bez((-cw, end), (-wf * 0.92, -0.33), (-wf, -deep)), capF=capf[::-1])
    cuff = dict(top=np.array([(0.118, 0), (-0.118, 0)]), sideF=np.array([(-0.118, 0), (-0.118, -0.040)]), low=np.array([(-0.118, -0.040), (0.118, -0.040)]), sideB=np.array([(0.118, -0.040), (0.118, 0)]))
    nl, bl = long(front["neck"]), long(back["neckL"]); L = HOODL = nl + bl
    top = join(bez((L + 0.026, 0.300), (0.19, 0.330), (0.085, 0.322)), bez((0.085, 0.322), (-0.040, 0.310), (-0.040, 0.15), (0, 0)))
    hood = dict(nb=bez((0, 0), (bl * 0.5, -0.006), (bl, -0.004)), nf=bez((bl, -0.004), (L - 0.05, 0.004), (L, 0.016)), face=bez((L, 0.016), (L + 0.030, 0.14), (L + 0.026, 0.300)), top=top)      # u toward the face, for his right side
    T = long(top); st = bez((0, 0), (0.030, T * 0.10), (0.052, T * 0.30), (0.054, T * 0.62), (0.050, T)); k = T / long(st); st = st * [1, 1]; st[:, 1] *= 1 - (long(st) - T) / T          # the strip over the crown
    strip = dict(sideR=st, face=np.array([st[-1], st[-1] * [-1, 1]]), sideL=st[::-1] * [-1, 1])
    P = dict(frontL=front, frontR=flip(front), back={k: back[k] for k in order}, sleeveL=sleeve, sleeveR=flip(sleeve), cuffL=cuff, cuffR=flip(cuff), hoodL=flip(hood), hoodR=hood, hoodM=strip)
    S = [("frontL.shoulder", "back.shoulderR"), ("frontR.shoulder", "back.shoulderL"), ("frontL.side", "back.sideR"), ("frontR.side", "back.sideL"), ("sleeveL.capF", "frontL.hole"), ("sleeveL.capB", "back.holeR"), ("sleeveR.capF", "frontR.hole"), ("sleeveR.capB", "back.holeL"),
         ("sleeveL.underF", "sleeveL.underB"), ("sleeveR.underF", "sleeveR.underB"), ("sleeveL.cuff", "cuffL.top"), ("sleeveR.cuff", "cuffR.top"), ("cuffL.sideF", "cuffL.sideB"), ("cuffR.sideF", "cuffR.sideB"),
         ("hoodL.nb", "back.neckR"), ("hoodR.nb", "back.neckL"), ("hoodL.nf", "frontL.neck"), ("hoodR.nf", "frontR.neck"), ("hoodL.top", "hoodM.sideL"), ("hoodR.top", "hoodM.sideR")]
    return P, S


def shell(ua, wide, hem, flare, EXT, wrist, cuff, top, tuck=0.0, vent=0.0, deepneck=-0.090):
    """Any other coat: two fronts, a back, sleeves with cuffs, and a hood or a collar that stands. ua, wide: how deep and wide under the arm; flare: how much wider at the hem; wrist: half the sleeve's end; cuff: half its width, how long; top: "hood" or the collar's height behind and in front; tuck: how much a waist is drawn in by its cut; vent: how far up the back is slit."""
    global HOODL
    nb, nf = (0.090, 0.0), (0.088, 0.0); sb, sf = (0.230, -0.048), (0.228, -0.054); w2 = wide + flare; waist = (wide - tuck + (hem + 0.45) * 0.0, -0.46)
    fh = bez(sf, (0.196, -0.130), (0.194, ua + 0.030), (wide, ua)); bh = bez(sb, (0.212, -0.125), (0.208, ua + 0.038), (wide - 0.002, ua)); side = lambda d: bez((wide - d, ua), (waist[0] - d - tuck, waist[1]), (w2 - d, hem))
    front = dict(open=np.array([(-EXT, hem), (-EXT, deepneck - 0.002)]), lap=np.array([(-EXT, deepneck - 0.002), (0, deepneck)]), neck=bez((0, deepneck), (0.042, deepneck), (0.080, deepneck * 0.64), nf), shoulder=np.array([nf, sf]), hole=fh, side=side(0), hem=bez((w2, hem), (0.14, hem - 0.004), (-EXT, hem)))
    low = bez((w2 - 0.002, hem), (0.14, hem - 0.006), (0.006, hem - 0.007)); hemb = join(low, np.array([low[-1], (0, hem + vent), (-0.006, hem - 0.007)]), low[::-1] * [-1, 1]) if vent else join(low[:-1], low[:-1][::-1] * [-1, 1])
    back = dict(neckL=bez((0, -0.020), (0.047, -0.020), (0.078, -0.014), nb), shoulderL=np.array([nb, sb]), holeL=bh, sideL=side(0.002), hem=hemb)
    for k in ("side", "hole", "shoulder", "neck"): back[k + "R"] = back[k + "L"][::-1] * [-1, 1]
    order = ["hem", "sideR", "holeR", "shoulderR", "neckR", "neckL", "shoulderL", "holeL", "sideL"]; deep = 0.128; cap = lambda w, a, b: bez((0, 0), (w * a, 0.004), (w * b, -deep), (w, -deep)); half = lambda L, a, b: brentq(lambda w: long(cap(w, a, b)) - L * 1.010, 0.10, 0.45)
    wf, wb = half(long(fh), 0.62, 0.46), half(long(bh), 0.68, 0.50); end = -0.618; capb, capf = cap(wb, 0.68, 0.50), cap(wf, 0.62, 0.46) * [-1, 1]; cw, ch = cuff
    sleeve = dict(capB=capb, underB=bez((wb, -deep), (wb * 0.92, -0.33), (wrist, end)), cuff=np.array([(wrist, end), (-wrist, end)]), underF=bez((-wrist, end), (-wf * 0.92, -0.33), (-wf, -deep)), capF=capf[::-1])
    cuff = dict(top=np.array([(cw, 0), (-cw, 0)]), sideF=np.array([(-cw, 0), (-cw, -ch)]), low=np.array([(-cw, -ch), (cw, -ch)]), sideB=np.array([(cw, -ch), (cw, 0)]))
    nl, bl = long(front["neck"]), long(back["neckL"]); L = HOODL = nl + bl; P = dict(frontL=front, frontR=flip(front), back={k: back[k] for k in order}, sleeveL=sleeve, sleeveR=flip(sleeve), cuffL=cuff, cuffR=flip(cuff))
    S = [("frontL.shoulder", "back.shoulderR"), ("frontR.shoulder", "back.shoulderL"), ("frontL.side", "back.sideR"), ("frontR.side", "back.sideL"), ("sleeveL.capF", "frontL.hole"), ("sleeveL.capB", "back.holeR"), ("sleeveR.capF", "frontR.hole"), ("sleeveR.capB", "back.holeL"),
         ("sleeveL.underF", "sleeveL.underB"), ("sleeveR.underF", "sleeveR.underB"), ("sleeveL.cuff", "cuffL.top"), ("sleeveR.cuff", "cuffR.top"), ("cuffL.sideF", "cuffL.sideB"), ("cuffR.sideF", "cuffR.sideB")]
    if top == "hood": Q, _ = parka(); HOODL = long(Q["frontL"]["neck"]) + long(Q["back"]["neckL"]); P.update({k: Q[k] for k in ("hoodL", "hoodR", "hoodM")}); S += [s for s in _ if s[0][:4] == "hood"]
    else:                                                    # it stands; u runs from his left front round behind to his right front
        hb, hf = top; e = L + 0.35 * hf
        P["collar"] = dict(seamR2=np.array([(-L, 0.010), (-bl, 0)]), seamR1=np.array([(-bl, 0), (0, 0)]), seamL1=np.array([(0, 0), (bl, 0)]), seamL2=np.array([(bl, 0), (L, 0.010)]), endL=np.array([(L, 0.010), (e, 0.010 + hf)]), top=bez((e, 0.010 + hf), (0.10, hb + 0.002), (-0.10, hb + 0.002), (-e, 0.010 + hf)), endR=np.array([(-e, 0.010 + hf), (-L, 0.010)]))
        S += [("collar.seamL2", "frontR.neck"), ("collar.seamR2", "frontL.neck"), ("collar.seamL1", "back.neckL"), ("collar.seamR1", "back.neckR")]
    return P, S


def blouson(): return shell(-0.295, 0.302, -0.660, -0.006, 0.010, 0.128, (0.094, 0.060), (0.056, 0.050))                  # short, zipped, ribbed at the hem and wrists, a small collar
def wool(): return shell(-0.305, 0.302, -1.010, 0.030, 0.052, 0.138, (0.136, 0.040), (0.092, 0.078), tuck=0.004, vent=0.330)          # to the knee, single-breasted, its collar turned up against the rain
def hoodie(): return shell(-0.290, 0.296, -0.690, -0.010, 0.010, 0.120, (0.086, 0.064), "hood")
def overshirt(): return shell(-0.295, 0.292, -0.705, -0.004, 0.016, 0.122, (0.112, 0.056), (0.074, 0.070))          # a shirt cut as a jacket: straight, poppers down the front, its collar folded down and open at the throat
ROLL = dict(overshirt=0.026)          # how high a collar stands before it folds over
COATS = dict(parka=parka, blouson=blouson, wool=wool, hoodie=hoodie, overshirt=overshirt); HEM = dict(parka=-0.800, blouson=-0.660, wool=-1.010, hoodie=-0.690, overshirt=-0.705)
SHUT = dict(parka=(-0.180, -0.690), blouson=(-0.105, -0.655), wool=(-0.120, -0.660), hoodie=(-0.125, -0.688), overshirt=(-0.375, -0.640))          # from where to where it is done up. The overshirt: its two upper poppers hang open, as on Sam in the seat (things/_sam_drape.py)


def trousers(knee=0.0, hem=0.0):
    """knee, hem: how much wider there, each side of each half."""
    def leg(c):
        o = np.interp(c[:, 1], [-1.010, -0.60, -0.36], [hem, knee, 0.0]); mid = 0.085; return np.stack([c[:, 0] + np.where(c[:, 0] > mid, 1, -1) * o, c[:, 1]], 1)
    f = dict(waist=np.array([(0.207, 0.0), (0.004, -0.004)]), fly=join(bez((0.004, -0.004), (0.0, -0.10), (0.0, -0.165)), bez((0.0, -0.165), (-0.004, -0.222), (-0.046, -0.238))), inseam=join(bez((-0.046, -0.238), (-0.008, -0.36), (-0.002, -0.60)), np.array([(-0.002, -0.60), (0.014, -1.010)])), hem=np.array([(0.014, -1.010), (0.166, -1.010)]), out=join(np.array([(0.166, -1.010), (0.195, -0.60)]), bez((0.195, -0.60), (0.232, -0.36), (0.246, -0.15), (0.207, 0.0))))
    b = dict(waist=np.array([(0.232, 0.002), (0.026, 0.022)]), seat=join(bez((0.026, 0.022), (0.006, -0.08), (-0.004, -0.150)), bez((-0.004, -0.150), (-0.014, -0.235), (-0.098, -0.250))), inseam=join(bez((-0.098, -0.250), (-0.032, -0.34), (-0.014, -0.60)), np.array([(-0.014, -0.60), (0.004, -1.010)])), hem=np.array([(0.004, -1.010), (0.176, -1.010)]), out=join(np.array([(0.176, -1.010), (0.207, -0.60)]), bez((0.207, -0.60), (0.242, -0.36), (0.262, -0.15), (0.232, 0.002))))
    f, b = ({k: leg(c) for k, c in e.items()} for e in (f, b)); P = dict(frontL=f, frontR=flip(f), backL=flip(b), backR=b); S = [("frontL.fly", "frontR.fly"), ("backL.seat", "backR.seat")]
    for n in "LR": S += [(f"front{n}.inseam", f"back{n}.inseam"), (f"front{n}.out", f"back{n}.out")]
    return P, S


LEGS = dict(jeans=trousers, chinos=lambda: trousers(-0.010, -0.010), suit=lambda: trousers(0.008, 0.020))


def shirt():
    ch, ua, hem = 0.246, -0.235, -0.50
    f = dict(neckL=bez((0, -0.082), (0.048, -0.082), (0.086, -0.050), (0.089, 0)), shoulderL=np.array([(0.089, 0), (0.200, -0.040)]), holeL=bez((0.200, -0.040), (0.168, -0.12), (0.170, -0.21), (ch, ua)), sideL=np.array([(ch, ua), (ch - 0.006, hem)]), hem=np.array([(ch - 0.006, hem), (-ch + 0.006, hem)]))
    b = dict(neckL=bez((0, -0.018), (0.050, -0.018), (0.080, -0.012), (0.089, 0)), shoulderL=np.array([(0.089, 0), (0.200, -0.040)]), holeL=bez((0.200, -0.040), (0.180, -0.12), (0.182, -0.21), (ch, ua)), sideL=np.array([(ch, ua), (ch - 0.006, hem)]), hem=np.array([(ch - 0.006, hem), (-ch + 0.006, hem)]))
    for e in (f, b):
        for k in ("side", "hole", "shoulder", "neck"): e[k + "R"] = e[k + "L"][::-1] * [-1, 1]
    o = ["hem", "sideR", "holeR", "shoulderR", "neckR", "neckL", "shoulderL", "holeL", "sideL"]; f, b = {k: f[k] for k in o}, {k: b[k] for k in o}; lf, lb = long(f["neckL"]), long(b["neckL"]); k = 0.90; w = 0.021; a, c = lb * k, (lb + 2 * lf) * k
    band = dict(b1=np.array([(-a, 0), (0, 0)]), b2=np.array([(0, 0), (a, 0)]), f1=np.array([(a, 0), (a + lf * k, 0)]), f2=np.array([(a + lf * k, 0), (c, 0)]), end1=np.array([(c, 0), (c, w)]), top=np.array([(c, w), (-a, w)]), end2=np.array([(-a, w), (-a, 0)]))
    # the band seen from outside: u runs from behind him toward his right... back centre at 0
    S = [("front.shoulderL", "back.shoulderR"), ("front.shoulderR", "back.shoulderL"), ("front.sideL", "back.sideR"), ("front.sideR", "back.sideL"), ("band.b1", "back.neckR"), ("band.b2", "back.neckL"), ("band.f1", "front.neckR"), ("band.f2", "front.neckL"), ("band.end1", "band.end2")]
    return dict(front=f, back=b, band=band), S


class Cut:
    """One garment cut at a fineness h. uv, piece (per cloth corner); weld -> sewn point; tri (corners), T (sewn points)."""
    def __init__(self, name, h, fine=None, kind=None):
        """name: jacket (whatever they wear outside), trousers or shirt. kind: another cut than the one in their description."""
        w = body(); self.kind = kind = kind or dict(jacket=w["coat"], trousers=w["trousers"]).get(name, name); self.up = name == "jacket" and w["hood"] == "up"
        self.name, self.h = name, h; P, S = {**COATS, **LEGS, "shirt": shirt}[kind](); self.P, self.S = P, S; self.names = list(P); fine = fine or {}
        count = {}
        for p in P:
            for e, c in P[p].items(): count[f"{p}.{e}"] = max(2, round(long(c) / (h * fine.get(p, 1))))
        for a, b in S: count[a] = count[b] = max(count[a], count[b])
        uv, pc, tri, self.edge, base = [], [], [], {}, 0
        for i, p in enumerate(P):
            hh = h * fine.get(p, 1); E = P[p]; ring, at = [], {}
            for e, c in E.items(): q = even(c, count[f"{p}.{e}"]); at[e] = (len(ring), count[f"{p}.{e}"]); ring += list(q[:-1])
            ring = np.array(ring); n = len(ring)
            for e, (s, k) in at.items(): self.edge[f"{p}.{e}"] = base + (np.arange(s, s + k + 1) % n)
            nxt = np.roll(ring, -1, 0); area = np.sum(ring[:, 0] * nxt[:, 1] - nxt[:, 0] * ring[:, 1]) / 2; lo, hi = ring.min(0), ring.max(0); r = np.random.default_rng(i + 7)
            gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + hh, hh), np.arange(lo[1], hi[1] + hh, hh * 0.866)); gx = gx + (np.arange(len(gx)) % 2)[:, None] * hh / 2; I = np.stack([gx.ravel(), gy.ravel()], 1) + r.normal(0, hh * 0.07, (gx.size, 2)); I = I[inside(I, ring)]
            seg = np.sqrt(np.min([np.sum((I - (ring + t * (nxt - ring))[:, None]) ** 2, -1).min(0) for t in (0, 0.5)], 0)) if len(I) else np.zeros(0); I = I[seg > hh * 0.62]; Q = np.vstack([ring, I])
            for it in range(5):                              # even it out
                D = Delaunay(Q).simplices; D = D[inside(Q[D].mean(1), ring)]
                if it == 4: break
                s, m = np.zeros_like(Q), np.zeros(len(Q))
                for a, b in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)): np.add.at(s, D[:, a], Q[D[:, b]]); np.add.at(m, D[:, a], 1)
                Q[n:] += 0.6 * (s[n:] / np.maximum(m[n:], 1)[:, None] - Q[n:])
            a = cr(Q[D[:, 1]] - Q[D[:, 0]], Q[D[:, 2]] - Q[D[:, 0]]); D[a < 0] = D[a < 0][:, ::-1]; D = D[np.abs(a) > hh * hh * 0.03]
            uv.append(Q); pc.append(np.full(len(Q), i)); tri.append(D + base); base += len(Q)
        self.uv, self.piece, self.tri = np.vstack(uv), np.concatenate(pc), np.vstack(tri); X = hang(self)
        w = np.arange(base)
        def top(i):
            while w[i] != i: i = w[i]
            return i
        for a, b in S:
            A, B = self.edge[a], self.edge[b]; B = B if np.linalg.norm(X[A[[0, -1]]] - X[B[[0, -1]]]) < np.linalg.norm(X[A[[0, -1]]] - X[B[[-1, 0]]]) else B[::-1]
            for i, j in zip(A, B): i, j = top(i), top(j); w[max(i, j)] = min(i, j)
        w = np.array([top(i) for i in range(base)]); u, self.weld = np.unique(w, return_inverse=True); self.n = len(u); self.T = self.weld[self.tri]; ok = (self.T[:, 0] != self.T[:, 1]) & (self.T[:, 1] != self.T[:, 2]) & (self.T[:, 0] != self.T[:, 2]); self.T, self.tri = self.T[ok], self.tri[ok]

        self.paper = self.uv.copy(); self.uv = self.uv * np.where([p[:4] in ("hood", "band") for p in self.names], 1.0, B_["roomy"])[self.piece][:, None] ** [1, 0]          # paper: as drawn, for places and pictures; uv: as cut for this person

    def on(self, what): return np.unique(self.weld[self.edge[what]])
    def of(self, *pieces): return np.isin(self.piece, [self.names.index(p) for p in pieces])
    def sew(self, x): o = np.zeros((self.n, x.shape[1])); np.add.at(o, self.weld, x); return o / np.bincount(self.weld, minlength=self.n)[:, None]
    def flat(self):
        """A place for each sewn point in which only true neighbours in the cloth are close: used to tell a fold from a neighbour."""
        return self.sew(np.c_[self.uv + np.c_[self.piece * 3.0, self.piece * 0.0], np.zeros(len(self.uv))])

    def take(self, other, X):
        """Positions X of another cutting of the same paper, read at this one's points."""
        o = np.zeros((len(self.uv), X.shape[1])); from_ = other.weld[other.tri]
        for i in range(len(self.names)):
            m = np.where(self.piece == i)[0]; t = np.where(other.piece[other.tri[:, 0]] == i)[0]; A = other.uv[other.tri[t]]; c = A.mean(1)
            from scipy.spatial import cKDTree
            tr = cKDTree(c); _, near = tr.query(self.uv[m], k=min(24, len(t))); q = self.uv[m][:, None]; a, b, d = A[near][:, :, 0], A[near][:, :, 1], A[near][:, :, 2]; D = cr(b - a, d - a); u = cr(q - a, d - a) / D; v = cr(b - a, q - a) / D; bad = -np.minimum(np.minimum(u, v), 1 - u - v); k = bad.argmin(1); r = np.arange(len(m)); u, v = u[r, k], v[r, k]; w = np.stack([1 - u - v, u, v], 1); w = np.clip(w, -0.6, 1.6); w /= w.sum(1, keepdims=True); o[m] = (X[from_[t[near[r, k]]]] * w[..., None]).sum(1)
        return self.sew(o)


def inside(P, ring):
    r = np.zeros(len(P), bool); x, y = P.T; b = np.roll(ring, -1, 0)
    for (x0, y0), (x1, y1) in zip(ring, b):
        k = (y0 > y) != (y1 > y)
        if k.any(): r[k] ^= x[k] < (x1 - x0) * (y[k] - y0) / (y1 - y0) + x0
    return r


# ---------------------------------------------------------------- hung round him, near enough for the thread to pull the rest
def oval(s, a, b):
    """Where you are after going s round an oval from the front, toward his left."""
    t = np.linspace(0, 2 * np.pi, 721); p = np.stack([a * np.sin(t), -b * np.cos(t)], 1); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = np.mod(s / l[-1], 1) * l[-1]; return np.interp(q, l, p[:, 0]), np.interp(q, l, p[:, 1])


def fold(c, X, m, a, v):
    """A collar that is worn turned down: up as far as the roll, round it, and down on the outside."""
    if c.kind not in ROLL: return X
    h, r = ROLL[c.kind], 0.007; t = np.clip((v - h) / r, 0, np.pi); past = np.maximum(v - h - r * np.pi, 0); rr = 0.088 + r * (1 - np.cos(t)) + 0.55 * past; z = np.minimum(v, h) + r * np.sin(t) - 0.83 * past
    X[m] = np.stack([-rr * np.sin(a), 0.010 + rr * 0.95 * np.cos(a), HPS - 0.004 - 0.028 * (1 - np.cos(a)) + z], 1); return X


def hang(c):
    u, v = c.uv.T; X = np.zeros((len(u), 3)); J = REST
    def trunk(p, back, a, b, top, y0):
        m = c.of(p); x = -u[m] if back else u[m]; vv = v[m]; s = x if not back else None; per = np.pi * (3 * (a + b) - np.sqrt((3 * a + b) * (a + 3 * b)))
        X_, Y_ = oval(x, a, b) if not back else oval(per / 2 - x, a, b); k = ramp(vv, -0.30, -0.06); d = b * np.sqrt(np.clip(1 - np.clip((vv + 0.24) / 0.27, 0, 1) ** 2, 0, 1)); flat_y = d * (1 if back else -1); X[m] = np.stack([X_ * (1 - k) + x * k, y0 + Y_ * (1 - k) + flat_y * k, top + vv], 1)
    if c.name == "jacket":
        per = 1.14
        trunk("frontL", False, 0.225, 0.165, HPS + 0.012, 0.016); trunk("frontR", False, 0.225, 0.165, HPS + 0.012, 0.016); trunk("back", True, 0.225, 0.165, HPS + 0.012, 0.016)
        m = c.of("frontL"); X[m, 1] -= 0.012 * ramp(0.10 - np.abs(u[m]), 0, 0.05)
        for n, s in (("L", 1), ("R", -1)):
            sh = V(s * 0.225, 0.012, HPS - 0.045); el, wr = J["elbow" + n], J["wrist" + n]; le = np.linalg.norm(el - sh)
            for p, v0 in (("sleeve" + n, 0.0), ("cuff" + n, -0.618)):
                m = c.of(p); t = -(v[m] + v0); uu = -u[m] * s                                  # + toward his front
                wide = np.interp(t, [0, 0.135, 0.618, 0.622, 0.67], [0.44, 0.44, 0.256, 0.21, 0.20]) if p[0] == "s" else np.full(m.sum(), 0.20); r = wide / (2 * np.pi); a = uu / r; a = np.clip(a, -np.pi, np.pi); k = ramp(t, le - 0.06, le + 0.06)[:, None]; d = unit(el - sh) * (1 - k) + unit(wr - el) * k; side = V(s, 0, 0.45); out = unit(side - d * (d @ side)[:, None]); fwd = unit(np.cross(d, out)); fwd = fwd * np.where(fwd[:, 1:2] < 0, 1, -1); at = np.where((t < le)[:, None], sh + t[:, None] * unit(el - sh), el + (t - le)[:, None] * unit(wr - el))
                X[m] = at + (r * np.cos(a) - 0.03 * ramp(t, 0.14, 0))[:, None] * out + (r * np.sin(a))[:, None] * fwd
        up = c.up
        def hood(q, vv, s, x0):                            # stood up round the head and then thrown back
            L = HOODL; a = np.clip(q, 0, L) / L * np.pi * 0.93; over = ramp(vv, 0.20, 0.33); rr = 0.090 + 0.035 * np.sin(np.pi * np.clip(vv / 0.34, 0, 1)); x = s * (rr * np.sin(a) * (1 - over) + x0 * ramp(vv + np.maximum(-q, 0), 0.02, 0.10)); y = 0.010 + rr * 0.95 * np.cos(a) + np.maximum(-q, 0); z = np.minimum(vv, 0.28 + 0.3 * (vv - 0.28)); base = HPS - 0.004 - 0.028 * (1 - np.cos(a)); th = 0 * vv if up else 2.65 * ramp(vv, 0.0, 0.09); dy = y - 0.085
            if up: return np.stack([x, y - 0.034 * ramp(vv, 0.02, 0.16), base + z], 1)          # worn: round the head
            return np.stack([x, 0.085 + dy * np.cos(th) + z * np.sin(th) + HANG[0] * ramp(vv, 0, 0.09), base + HANG[1] * ramp(vv, 0, 0.09) - dy * np.sin(th) + z * np.cos(th)], 1)
        if "collar" in c.names: m = c.of("collar"); a = u[m] / HOODL * np.pi * 0.93; rr = 0.086 + 0.10 * v[m]; X[m] = np.stack([-rr * np.sin(a), 0.010 + rr * 0.95 * np.cos(a), HPS - 0.004 - 0.028 * (1 - np.cos(a)) + v[m]], 1); return fold(c, X, m, a, v[m])
        for n, s in (("L", 1), ("R", -1)): m = c.of("hood" + n); X[m] = hood(-u[m] * s, v[m], s, 0.062)
        m = c.of("hoodM"); top = c.P["hoodR"]["top"][::-1]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(top, axis=0), axis=1))]; q, vv = (np.interp(v[m], l, top[:, k]) for k in (0, 1)); Y = hood(q, vv, 1, 0.062); X[m] = np.c_[-u[m] * 0.9, Y[:, 1:]]
    elif c.name == "shirt":
        for p, b in (("front", False), ("back", True)): trunk(p, b, 0.182, 0.128, HPS + 0.002, 0.016)
        m = c.of("band"); L = np.ptp(u[m]); a = u[m] / L * 2 * np.pi; X[m] = np.stack([-0.084 * np.sin(a), 0.004 + 0.070 * np.cos(a), HPS - 0.018 - 0.020 * (1 - np.cos(a)) + v[m]], 1)
    else:
        W = 1.045 * 1.04 / 1.065 + 0.0
        for n, s in (("L", 1), ("R", -1)):
            H, K, A = J["hip" + n], J["knee" + n], J["ankle" + n]
            for p, back in (("front" + n, False), ("back" + n, True)):
                m = c.of(p); q = (u[m] if not back else -u[m]) * s; vv = v[m]; per = 0.96; X_, Y_ = oval(q, 0.172, 0.130) if not back else oval(per / 2 - q, 0.172, 0.130)
                E = c.P[p]; io = {}
                for e in ("inseam", "out"): l = E[e] * [1, 1]; o = np.argsort(l[:, 1]); io[e] = np.interp(vv, l[o, 1], np.abs(l[o, 0]) * 0 + (l[o, 0] if not back else -l[o, 0]) * s)
                wid = io["out"] - io["inseam"]; f = np.clip((q - io["inseam"]) / wid, 0, 1); ph = np.pi * f; r = wid * 1.06 / np.pi; z = W + vv; cx = np.interp(z, [A[2], K[2], H[2]], [A[0], K[0], H[0]]); cy = np.interp(z, [A[2], K[2], H[2]], [A[1], K[1], H[1] + 0.005]); leg = np.stack([cx - s * r * np.cos(ph), cy + r * np.sin(ph) * (1 if back else -1), z], 1); hip = np.stack([X_ * s, Y_ + 0.012, z], 1); k = ramp(vv, -0.13, -0.27)[:, None]; X[m] = hip * (1 - k) + leg * k
    return X


if __name__ == "__main__":
    for g in ("jacket", "trousers", "shirt"):
        c = Cut(g, 0.007)
        for a, b in c.S:
            A, B = c.P[a.split(".")[0]][a.split(".")[1]], c.P[b.split(".")[0]][b.split(".")[1]]; print(g, a, b, round(long(A), 3), round(long(B), 3))
        x = c.sew(hang(c)); l = np.linalg.norm(x[c.T[:, 0]] - x[c.T[:, 1]], axis=1) / np.linalg.norm(c.uv[c.tri[:, 0]] - c.uv[c.tri[:, 1]], axis=1); print(g, c.n, len(c.T), "stretched", np.percentile(l, [1, 50, 99, 100]).round(2)); np.savez(f"build/people/coat/hang_{g}.npz", **{"g|V": x, "g|F": c.T, "g|C": np.array([.3, .35, .5])})
