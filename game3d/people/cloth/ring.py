"""Where a T-shirt's band lies on somebody's neck, for the head to be made to it: /opt/miniconda3/bin/python3 people/cloth/ring.py NAME -> build/people/NAME_body_contract.json (64 points, metres, from the middle between the eyes). About 5 s."""
import json, os, sys
os.environ["PERSON"] = sys.argv[1]
import numpy as np
import _j_drape as D, _j_rig as S
man = D.Man(); rest = man.at(S.place("rest")); o = D.make("shirt", 0.0081); h = D.Hull(rest, man.part["trunk"], thick=0.0012, mu=0.40, stick=60.0)
o.gravity, o.selfhit, o.damp, o.push, o.vmax = 0, 0, 30, 0.0015, 1.5; o.step([h], 25, sub=24, fresh=6); o.gravity, o.damp, o.push = 9.81, 8, 0.0008; o.step([h], 25, sub=24, fresh=6); o.selfhit = 1; o.step([h], 30, sub=24, fresh=6)
P = o.x[np.unique(np.concatenate([o.cut.on("band." + e) for e in ("b1", "b2", "f1", "f2")]))] - S.EYES; c = P[:, :2].mean(0); a = np.arctan2(P[:, 0] - c[0], P[:, 1] - c[1]); i = np.argsort(a); a, P = a[i], P[i]; t = np.linspace(-np.pi, np.pi, 65)[:-1]
ring = np.stack([np.interp(t, np.r_[a[-1] - 2 * np.pi, a, a[0] + 2 * np.pi], np.r_[P[-1, k], P[:, k], P[0, k]]) for k in range(3)], 1); f = S.ROOT / f"build/people/{sys.argv[1]}_body_contract.json"
if f.exists() and "again" not in sys.argv: old = np.array(json.loads(f.read_text())["neck_ring"]); print("already there; a new one would lie", np.round(np.linalg.norm(old[:, None] - ring[None], axis=2).min(1).max() * 1000, 1), "mm away at most"); raise SystemExit
f.write_text(json.dumps({"READ_ME": "Where the T-shirt's band lies on the neck at rest, head space, metres. Written by people/cloth/ring.py.", "neck_ring": np.round(ring, 5).tolist()})); print("ring", np.ptp(ring, axis=0).round(3), "m across")
