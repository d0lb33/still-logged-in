"""The movements of somebody who stands with a phone. The hands are where the coat's sleeves end (hands/standing_AT.json, agreed with whoever makes the body), so the wrist is still and only the hand lives.
The place for these is the body's own, turned half round (x to the right, y ahead, z up, 0 on the ground between the feet)."""
from anim import *
HALF = rot(Z, 180)


def elbow(me, n, w):
    """Where the elbow comes to lie, as the coat has it."""
    LONG = me["arm"]; s = A(me["shoulder"][n]); d = w - s; far = min(np.linalg.norm(d), sum(LONG) * 0.998); u_ = unit(d); x = (LONG[0] ** 2 - LONG[1] ** 2 + far ** 2) / (2 * far); y = np.sqrt(max(LONG[0] ** 2 - x * x, 0)); p = A(me["pole"][n]); p = unit(p - u_ * (p @ u_)); return s + u_ * x + p * y


def all_stand(c):
    me = PEOPLE[c.who]["stand"]; W = json.load(open(Path(__file__).with_name(f"standing_{me['at']}.json"))); put = lambda n, h, **k: c.out.__setitem__(n, dict(hands=h, **k)); S = c.pose
    for name, pose, grip in (("ear_talk", "stand", "ear"), ("phone_read", "look", "phone")):
        M = A(W[pose]["hand_R"]); root = (HALF @ M[:3, :3], HALF @ M[:3, 3]); e = elbow(me, pose, M[:3, 3]); print(name, "elbow", e.round(3), "wrist bent", np.degrees(np.arccos(unit(M[:3, 3] - e) @ M[:3, 2])).round(), "degrees"); base = S(grip); h = Hand(12.0); h.root["eye"] = [(0, *root)]; h.w[0] = [(0, 1)]; h.own = [(0, 1)]; h.still = [(0, 0.12)]
        if grip == "ear":                                                         # cold and tense: the grip tightens on a word, the first finger lets go a moment and comes back, the thumb shifts along the edge
            def up(k): v = base.copy(); v[0] -= 9 * k; v[1] -= 8 * k; v[2] -= 5 * k; return v
            def firm(k): v = base.copy(); v[[1, 5, 9, 13]] += A([2.0, 2.4, 2.4, 2.0]) * k; v[[0, 4, 8, 12]] -= 1.2 * k; v[17] -= 1.5 * k; return v
            def slip(k): v = base.copy(); v[16] += 2.5 * k; v[19] -= 6 * k; v[20] += 5 * k; return v
            h.f = [(0, base), (1.3, base), (1.55, firm(1)), (2.3, firm(0.7)), (2.9, base), (4.0, base), (4.22, up(1)), (4.42, up(0.9)), (4.60, base), (6.1, base), (6.5, slip(1)), (7.2, slip(0.8)), (7.6, base), (8.7, base), (8.9, firm(1.2)), (9.3, firm(0.8)), (9.9, base), (12.0, base)]
        else:                                                                       # reading: the thumb waits over the glass, pushes the page up twice, and waits again
            q = c.grip["phone"]; t = lambda x, y, k: vec(thumb.touch(c.g, q, (x, y), k), q["cup"]); wait = t(17, 8, 7.0); h.f = [(0, wait), (1.4, wait)]
            for at, y0, y1 in ((1.4, -4, 20), (2.5, -6, 22), (7.6, -2, 18)): h.f += [(at + 0.22, t(17, y0, 5.0), 0), (at + 0.30, t(17, y0, 0), 0)] + [(at + 0.30 + 0.05 * k, t(17, y0 + (y1 - y0) * (k / 6) ** 1.3, 0), 0) for k in range(1, 7)] + [(at + 0.72, t(18, y1 + 3, 5.0), 0), (at + 1.02, wait, 0)]
            h.f += [(12.0, wait)]
        o = finish(c, h, 21 if grip == "ear" else 22, loop=True)
        for j in range(15, 37): d = o[-1, j] - o[0, j]; o[-30:, j] -= d * ease(np.linspace(0, 1, 30))       # the end runs into the beginning
        put(name, [o], a=grip, loop=True, elbow=(HALF @ e).round(4).tolist())
