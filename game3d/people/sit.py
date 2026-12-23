"""People in cars: somebody in a seat, hands on the wheel or in the lap, their own coat fallen on them there.
  /opt/miniconda3/bin/python3 people/sit.py NAME [wheel | lap ...] [pack]   -> build/people/coat/coarse_seat_NAME_HOW.npz, packs/people/riders/NAME.json and .bin   (pack: only the last step)
Metres from the place where a car's driver sits, facing -Y. Head, hat and hair are not sent again: Engine/Jules.swift takes them from NAME's own file in packs/people/walkers."""
import json, math, os, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H / "cloth")]; NAME = sys.argv[1]; os.environ["PERSON"] = NAME
import describe
_body = describe.body
def body(name=None): return {**_body(name), "carry": None, "walk_pockets": False, "cloth": "plain"}          # umbrella and bag lie on the seat beside them
describe.body = body
import _j_cut as K, _j_rig as S, _j_drape as D, coat_paint as CP, dress as DR, hand as HA, send as SE, worn as WO
from _j_rig import REST, V, hand, ramp, rx, ry, rz, unit
B = H.parent / "build/people"; OUT = Path(os.environ.get("PACKS", H.parent / "packs")) / "people/riders"; TALL = body(NAME)["tall"]; k = TALL / 1.75          # everybody is dressed at 1.75 m
WHEEL, RIM, LEAN = V(0, -0.61, 0.375), 0.19, 0.42          # of an ordinary car, from where its driver sits; Engine/Jules.swift moves them where another car has it elsewhere
O = V(0, 0.176, 0.538)                                      # where the pelvis is while the clothes fall: the drape's seat has its cushion and back there
SIT = V(0, 0.0, 0.094)                                      # and from the seat of the car
BENDS = dict(wheel=dict(index=(58, 78, 40), middle=(62, 82, 42), ring=(66, 84, 44), little=(70, 84, 44), thumb=(20, 30, 34)), lap=dict(index=(24, 30, 14), middle=(28, 34, 16), ring=(31, 36, 18), little=(34, 38, 18), thumb=(8, 16, 14)))


def pose(how):
    """-> joints, turns, and how far the seat stands forward and up from where the car has it, metres"""
    lean = body(NAME)["stoop"]; a = dict(wheel=(-20, -7, 9, 13, 5), lap=(-27, -11, 8, 20, 8))[how]; st = [0, 0.3 * lean["mid"], 0.4 * lean["chest"], 0.5 * lean["neck"], 0.5 * lean["head"]]; a = [x + y for x, y in zip(a, st)]
    J, R = S.skeleton_pose(O, rx(a[0]), rx(a[1]), rx(a[2]), rx(a[3]), rx(a[4])); up = max(0, (1.75 - TALL) * 0.30) - max(0, (TALL - 1.75) * 0.25); on = 0.0
    if how == "wheel":
        for _ in range(12):                                # the seat goes forward until the elbows are bent as they should be
            miss = 0; at = lambda p: (p - V(0, on, up)) / k - SIT + O
            for n, s in (("L", 1), ("R", -1)):
                an = math.radians(14 if n == "L" else 9); u = V(0, math.sin(LEAN), math.cos(LEAN)); rim = at(WHEEL + RIM * (s * V(math.cos(an), 0, 0) + math.sin(an) * u)); t = unit(-s * math.sin(an) * V(1, 0, 0) + math.cos(an) * V(0, 0.12, 1))          # along the rim, upward; between the lean it has and the lean a wheel should have
                out = V(0.85 * s, 0.50, 0.12); A = hand(n, out, np.cross(t, unit(out)) * s); g = WO.GRIP * V(1, 1, 1); A = np.stack([t, unit(out - t * (out @ t)), np.cross(t, unit(out - t * (out @ t)))], 1)
                if A[:, 2] @ V(-0.3 * s, -1, 0) < 0: A[:, 2] *= -1
                w = rim - A @ (g if np.linalg.det(A) > 0 else g); S.limb(J, R, n, "arm", w, (0.62 * s, 0.25, -1.0), A, 0.010, 0.024); r = np.linalg.norm(w - J["shoulder" + n]) / (S.UP + S.FORE); miss = max(miss, r)
            on -= (miss - 0.90) * (S.UP + S.FORE) * k * 0.8
        say(how, "arms", round(miss, 3), "of their length; seat forward", round(-on, 3), "up", round(up, 3), "wrists miss", [round(float(np.linalg.norm(J["wrist" + n] - J["elbow" + n]) - S.FORE), 4) for n in "LR"], "twist", [round(J["twist" + n]) for n in "LR"])
    else:                                                  # hands together in the lap
        lap = O + V(0, -0.236, 0.112); hR = hand("R", (-0.55, -0.35, 0.80), (0.70, -0.82, -0.18)); hL = hand("L", (0.55, -0.35, 0.80), (-0.78, -0.74, -0.16)); S.limb(J, R, "R", "arm", lap + V(-0.090, 0.066, 0.034), (-0.75, 0.55, -0.5), hR, 0.016, 0.026); S.limb(J, R, "L", "arm", lap + V(0.108, 0.060, 0.046), (0.70, 0.60, -0.5), hL, 0.018, 0.030)
    foot = V(0, -0.74, -0.215)
    for n, s in (("L", 1), ("R", -1)): S.limb(J, R, n, "leg", O + foot + V(s * (0.125 if how == "wheel" else 0.10), 0.05 if n == "L" else 0, 0), (0.10 * s, -0.25, 1), rz(8 * s) @ rx(-14))
    return J, R, V(0, on, up)
say = lambda *a: print(*a, flush=True)


def seat():
    """Cushion and back, turned toward whoever sits there."""
    def sheet(a, b, c, n, m): u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"); P = (a + u[..., None] * (b - a) + v[..., None] * (c - a)).reshape(-1, 3); i = np.arange(n * m).reshape(n, m); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); return P, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    z = O[2] - SIT[2]; a = sheet(V(-0.26, -0.24, z), V(0.26, -0.24, z), V(-0.26, 0.31, z), 30, 32); b = sheet(V(-0.25, 0.285, z - 0.04), V(0.25, 0.285, z - 0.04), V(-0.25, 0.385, z + 0.62), 30, 36); P = np.vstack([a[0], b[0]]); T = np.vstack([a[1], b[1] + len(a[0])]); return P, T


def fall(how):
    J, R, _ = pose(how); keep = S.place; S.place = lambda n, k=0.0: (J, R) if n.startswith("seat") else keep(n, k); D.seat_shape = seat; D.fall(f"seat_{NAME}_{how}", True); S.place = keep


# ---------------------------------------------------------------- what the engine gets
def pack(hows):
    import boots as BO
    OUT.mkdir(parents=True, exist_ok=True); blob, size = [], 0; about = body(NAME); dye = about["dye"]; th = np.load(B / f"thin_{NAME}.npz"); d0 = np.load(B / f"coat/dressed_{NAME}_00.npz"); whose = about["hands"]; hd = np.load(B / f"hand_{whose}.npz"); HA.use(whose)
    def put(a):
        nonlocal size
        b = np.ascontiguousarray(a).tobytes(); at = size; b += b"\0" * (-len(b) % 256); blob.append(b); size += len(b); return at
    walk = json.loads((OUT.parent / f"walkers/{NAME}.json").read_text()); over = {p["material"]: p["dye"] for p in walk["parts"] if "dye" in p}; meta = dict(name=NAME, ways={})
    for how in hows:
        J, R, on = pose(how); d = np.load(B / f"coat/coarse_seat_{NAME}_{how}.npz"); parts = []; to = lambda p: (p - O + SIT) * k + on
        sway = lambda X: ramp(X[:, 2], O[2] + 0.02, O[2] + 0.40)          # how much a point goes with the upper body when the car brakes
        def held(X, w):                                    # an arm hangs between a shoulder that sways and a hand that stays
            for n in "LR": a, b = J["shoulder" + n], J["wrist" + n]; e = J["elbow" + n]; f = lambda p, q, X: ((X - p) @ (q - p) / ((q - p) @ (q - p))).clip(0, 1); u1, u2 = f(a, e, X), f(e, b, X); d1, d2 = np.linalg.norm(X - (a + u1[:, None] * (e - a)), axis=1), np.linalg.norm(X - (e + u2[:, None] * (b - e)), axis=1); near = np.minimum(d1, d2); u = np.where(d1 < d2, 0.5 * u1, 0.5 + 0.5 * u2); arm = ramp(near, 0.13, 0.07) * ramp(u, 0.0, 0.25); w = w * (1 - arm) + (1 - S.ease(u)) * arm
            return w
        def cuffs(X, c):                                   # what slid past the wrist while the arm came up is gathered back round it
            X = X.copy(); pc = np.array(c.names)[c.piece]; most = 0.040 if c.kind in ("blouson", "hoodie") else 0.050
            for n in "LR":
                i = np.unique(c.weld[np.isin(pc, ["sleeve" + n, "cuff" + n])]); w = J["wrist" + n]; ax = unit(w - J["elbow" + n]); t = (X[i] - w) @ ax; r = X[i] - w - t[:, None] * ax; l = np.linalg.norm(r, axis=1) + 1e-9; a = ramp(t, -0.055, -0.010); r *= (l + a * (l.clip(0.031, most + 0.10 * (l - most).clip(0)) - l))[:, None] / l[:, None]; t = np.where(t > 0.004, 0.004 + 0.22 * (t - 0.004), t); X[i] = w + t[:, None] * ax + r
            return X
        def part(tag, mat, uv, lists, X, N, w, tint=None, rough=None, head=None): parts.append(dict(head=head, tag=tag, mat=mat, uv=uv, lists=lists, X=X, N=N, w=w, tint=np.ones((len(X), 3)) if tint is None else np.broadcast_to(tint, (len(X), 3)), rough=np.full(len(X), 0.5) if rough is None else np.broadcast_to(rough, len(X))))
        coat = None
        for g, h2, mat in (("jacket", 0.026, about["coat"]), ("trousers", 0.036, about["trousers"]), ("shirt", 0.022, "tint")):
            c1, c2 = K.Cut(g, float(d[g + "_h"])), K.Cut(g, h2); X1 = d[g + "_x"].astype(float); N1 = DR.normals(X1, c1.T)
            if g == "jacket": pc, u = np.zeros(c1.n, int), np.zeros(c1.n); pc[c1.weld] = c1.piece; u[c1.weld] = c1.uv[:, 0]; near = ramp(0.060 - np.abs(u), 0, 0.02); X1 = X1 + N1 * (near * np.where(pc == c1.names.index("frontL"), 0.0022, np.where(pc == c1.names.index("frontR"), -0.0016, 0)))[:, None]; X1 = cuffs(X1, c1); N1 = DR.normals(X1, c1.T); coat = (cKDTree(X1), X1, N1, c1)
            Y = c2.take(c1, np.hstack([X1, N1])); Y = Y if len(Y) == c2.n else c2.sew(Y); X, N = Y[:, :3], unit(Y[:, 3:]); T = c2.tri; w = c2.weld
            if g == "shirt":
                dd, ii = coat[0].query(X); s = ((X - coat[1][ii]) * coat[2][ii]).sum(1); X = X - coat[2][ii] * (np.maximum(s + 0.007, 0) * (dd < 0.03))[:, None]; top = c2.on("band.b1") if "band.b1" in c2.edge else np.arange(c2.n); z = X[top, 2].min(); m_ = X[c2.T].mean(1); T = T[(X[c2.T].max(1)[:, 2] > z - 0.045) & (np.hypot(m_[:, 0] - J["neck"][0], m_[:, 1] - J["neck"][1]) < 0.088)]          # no more of it than the open collar shows
            if g == "trousers": T = T[(X[c2.T].mean(1)[:, 1] > O[1] - 0.50) & (X[c2.T].mean(1)[:, 2] > O[2] - 0.12)]          # below the knee nobody can look in
            used, inv = np.unique(T, return_inverse=True); T = inv.reshape(-1, 3); PX, PN = X[w][used], N[w][used]; uv = CP.uvs(c2)[used] if mat != "tint" else np.zeros((len(used), 2)); sw = held(PX, sway(PX)) if g != "trousers" else 0 * PX[:, 0]
            up = None
            if g == "jacket" and c2.up: pc = np.array(["hood" in q for q in c2.names])[c2.piece][used]; up = ramp(PX[:, 2], J["neck"][2] + 0.010, J["skull"][2] + 0.030) * pc          # a hood that is up turns with the head
            part(g, mat, uv, [T, SE.lighter(PX, T, 0.050), SE.lighter(PX, T, 0.100)], PX, PN, sw, np.minimum(dye.get("shirt", [0.030, 0.030, 0.033]), 0.30) if mat == "tint" else None, 0.85, up)
        v, f, c, r = DR.trim(coat[3], coat[1], 12, 6); f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); part("trim", "tint", np.zeros((len(v), 2)), [f, f[:0], f[:0]], v, DR.normals(v, f), held(v, sway(v)), c, r)
        # hands: the light ones of the walk, closed round the wheel
        for n, s in (("L", 1), ("R", -1)):
            A = R["hand" + n] @ S.HANDREST[n]; fr0 = HA.frames0(); sp = {f: -0.85 * np.degrees(np.arctan2(fr0[1 + 3 * i][1][0, 2], fr0[1 + 3 * i][1][2, 2])) for i, f in enumerate(HA.NAMES) if f != "thumb"}; ax = unit(J["elbow" + n] - J["wrist" + n])
            for key, W_, tag in (("V", "W", "hand"), ("NV", "NW", "nail")):
                q = HA.pose(hd[key].astype(float), hd[W_].astype(float), BENDS[how], sp); q[:, :2] *= 1 - 0.42 * ramp(-q[:, 2:3], 22, 60); q = q * 0.001 @ A.T + J["wrist" + n]; P0 = d0[f"hand{n}_{key}"].astype(float); lv = []; base = 0; XX, UV = [], []
                for lab in (tag + n, tag + n + "2"):
                    if lab + "_V" not in th.files: continue
                    i = cKDTree(P0).query(th[lab + "_V"].astype(float))[1]; lv.append(th[lab + "_T"] + base); XX.append(q[i]); UV.append(th[lab + "_UV"]); base += len(i)
                X = np.concatenate(XX); hh = (X - J["wrist" + n]) @ ax; X = J["wrist" + n] + hh[:, None] * ax + (X - J["wrist" + n] - hh[:, None] * ax) * (1 - 0.35 * ramp(hh, 0.010, 0.034))[:, None]; full = np.concatenate([l for l in lv]); N = np.concatenate([DR.normals(X, l)[a:b] for l, a, b in zip(lv, np.r_[0, np.cumsum([len(x) for x in XX])[:-1]].astype(int), np.cumsum([len(x) for x in XX]))])
                part(tag + n, "hand", np.concatenate(UV), [lv[0], lv[1], lv[1]] if len(lv) > 1 else [lv[0], lv[0][:0], lv[0][:0]], X, N, 0 * X[:, 0], None, 0.5 if tag == "hand" else 0.32)
        # how open each point is, with the seat behind them
        sp_, st = d["seat1"], d["seatT"]; HV = np.vstack([p["X"] for p in parts] + [sp_]); off = np.r_[0, np.cumsum([len(p["X"]) for p in parts])]; HT = np.vstack([p["lists"][0] + o for p, o in zip(parts, off)] + [st + off[-1]])
        for p in parts: see = SE.seen(HV, HT, p["X"] + p["N"] * 0.002, p["N"], 0.0012); cs = np.maximum(p["N"] @ SE.DIRS.T, 0); p["open"] = (see * cs).sum(1) / np.maximum(cs.sum(1), 1e-6)
        # hair under a hood: the walker's own, pushed in where this hood lies closer
        strands = None
        if about["hood"] == "up":
            h = next(q for q in walk["hair"] if q["kind"] == "hair"); n = min(h["strands"], int(h["strands"] * 0.36) + 16); a = np.fromfile(OUT.parent / f"walkers/{NAME}.bin", np.dtype([("a", "<i2", 3), ("b", "<i2", 3), ("s", "i1", 4)]), n * h["points"], offset=walk["strands"] + h["first"] * 16); q = (a["b"] / 60000 + np.array(walk["skull"])) / k; q = (q - REST["skull"]) @ R["head"].T + J["skull"]; hood = next(p for p in parts if p["tag"] == "jacket"); X_, N_ = coat[1], coat[2]; near = cKDTree(X_)
            for _ in range(3): dd, ii = near.query(q, k=6); w_ = 1 / (dd + 1e-4); w_ = (w_ / w_.sum(1, keepdims=True))[..., None]; at_, n_ = (X_[ii] * w_).sum(1), unit((N_[ii] * w_).sum(1)); q = q - n_ * (np.maximum(((q - at_) * n_).sum(1) + 0.009, 0) * (dd[:, 0] < 0.10))[:, None]
            a["b"] = np.round((((q - J["skull"]) @ R["head"] + REST["skull"]) * k - np.array(walk["skull"])) * 60000).clip(-32767, 32767); a["a"] = a["b"]; strands = [put(a), n]
        out = []; tot = [0, 0, 0]
        for p in parts:
            n = len(p["X"]); L = np.zeros(n, np.dtype([("uv", "<u2", 2), ("c", "u1", 4), ("g", "u1", 4)])); L["uv"] = np.round(np.c_[p["uv"][:, 0], 1 - p["uv"][:, 1]].clip(0, 1) * 65535); L["c"] = np.round(np.c_[np.sqrt(p["tint"].clip(0, 1)), p["rough"]].clip(0, 1) * 255); L["g"][:, 0] = np.round(p["open"].clip(0, 1) * 255)
            st_ = np.zeros(n, np.dtype([("p", "<i2", 3), ("n", "<i2", 2), ("b", "u1", 4), ("w", "u1", 4), ("z", "<u2")])); a = SE.pack(to(p["X"]), p["N"]); w = np.round(p["w"].clip(0, 1) * 255); st_["p"], st_["n"] = a["p"], a["n"]; st_["b"] = [2, 3, 0, 1]; st_["w"][:, 0], st_["w"][:, 1] = w, 255 - w
            if p["head"] is not None: h_ = p["head"]; W4 = np.stack([1 - ramp(h_, 0, 0.35), 0 * h_, ramp(h_, 0.35, 1), 0 * h_], 1); W4[:, 3] = 1 - W4.sum(1); W4 = np.round(W4 * 255); W4[:, 0] += 255 - W4.sum(1); on_ = h_ > 0; st_["w"][on_] = W4[on_]
            q = dict(name=p["tag"], material=p["mat"], points=n, look=put(L), stiff=put(st_), index=[[put(l.astype(np.uint32)), int(l.size)] for l in p["lists"]])
            if p["mat"] in over: q["dye"] = over[p["mat"]]
            if p["tag"] == "jacket": q["base"] = SE.PAINTED[p["mat"]]
            out.append(q); tot = [t + len(l) for t, l in zip(tot, p["lists"])]
        # the head's three bones: from how they stand in the walkers' file to where they are here
        def place(b, j): Q = R[b]; t = to(J[j]) - Q @ (REST[j] * k); return np.round(np.c_[Q, t], 6).tolist()
        kit = np.load(B / f"{NAME}_rest.npz"); hd_ = [kit["face_V"] * DR.KM + S.EYES, *([] if about["hood"] == "up" else [kit["s_hair"].reshape(-1, 3).astype(float) + S.EYES])]
        if about["hat"]: from skull import Skull; hd_ = [hd_[0], WO.Hat(about["hat"], Skull(NAME, 0.005), (0.1, 0.1, 0.1)).P]
        if about["hood"] == "up": hd_.append((d["jacket_x"].astype(float) - J["skull"]) @ R["head"] + REST["skull"])
        crown = max(np.percentile(to((q - REST["skull"]) @ R["head"].T + J["skull"])[:, 2], 99.7) for q in hd_)          # hair, hat or hood: what must fit under the roof
        eye = to(S.eyes(J, R)); meta["ways"][how] = dict(parts=out, bones=[place("head", "skull"), place("neck", "neck"), place("chest", "chest")], joints=[np.round(to(J[j]), 4).tolist() for j in ("skull", "neck", "pelvis")], eyes=np.round(eye, 4).tolist(), crown=round(float(crown), 4), **({} if strands is None else dict(strands=strands))); say(NAME, how, "triangles without the head", tot, "eyes", eye.round(3), "crown", round(float(crown), 3))
        np.savez(B / f"coat/seated_{NAME}_{how}.npz", V=np.vstack([to(p["X"]) for p in parts]), T=np.vstack([p["lists"][0] + o for p, o in zip(parts, off)]))
    (OUT / f"{NAME}.bin").write_bytes(b"".join(blob)); (OUT / f"{NAME}.json").write_text(json.dumps(meta, separators=(",", ":"))); say(NAME, round(size / 1e6, 2), "MB")


if __name__ == "__main__":
    hows = [a for a in sys.argv[2:] if a in BENDS] or list(BENDS)
    if "pose" in sys.argv: [pose(h) for h in hows]; raise SystemExit
    if "pack" not in sys.argv: [fall(h) for h in hows]
    pack(hows)
