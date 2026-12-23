"""Animals out of nothing but numbers: bodies as distance fields (bones with flesh on them, melted together), skinned to a skeleton, painted point by point.
Used by life/cat.py and life/gull.py. Runs in Blender's own Python; metres, Z up, the animal faces -Y, its left is +X."""
import numpy as np


def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k): return -smin(-a, -b, k)


class Field:
    """Parts are added in order; each melts into what is there over k metres. Evaluated on a grid once, and at any points later (for shade and normals)."""
    def __init__(self): self.parts, self.bones, self.bone = [], [], None
    def add(self, f, k=0.01, cut=False, box=None): self.parts.append((f, k, cut, box)); self.bones.append(self.bone); return self
    def ball(self, c, r, k=0.01, turn=None, cut=False):
        c, r = np.array(c, float), np.array(r if np.ndim(r) else (r, r, r), float); T = np.eye(3) if turn is None else np.array(turn, float)
        def f(p):
            q = (p - c) @ T; a = np.linalg.norm(q / r, axis=-1); b = np.linalg.norm(q / (r * r), axis=-1)
            return np.where(a < 1e-6, -r.min(), a * (a - 1) / np.maximum(b, 1e-9))
        m = r.max(); return self.add(f, k, cut, (c - m, c + m))
    def cone(self, a, b, ra, rb, k=0.01, cut=False):
        a, b = np.array(a, float), np.array(b, float); ab = b - a
        def f(p):
            t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
        m = max(ra, rb); return self.add(f, k, cut, (np.minimum(a, b) - m, np.maximum(a, b) + m))
    def at(self, p):
        p = np.asarray(p, float); d = np.full(p.shape[:-1], 1.0)
        for f, k, cut, box in self.parts:
            m = np.all((p > box[0] - 0.03 - k) & (p < box[1] + 0.03 + k), axis=-1) if box is not None else np.ones(p.shape[:-1], bool)
            if m.any(): v = f(p[m]); d[m] = smax(d[m], -v, k) if cut else smin(d[m], v, k)
        return d
    def grid(self, xs, ys, zs):
        d = np.full((len(xs), len(ys), len(zs)), 1.0, np.float32)
        for f, k, cut, box in self.parts:
            lo, hi = box if box is not None else (np.full(3, -9.), np.full(3, 9.))
            s = tuple(slice(max(0, np.searchsorted(ax, l - 0.03 - k) - 1), np.searchsorted(ax, h + 0.03 + k) + 1) for ax, l, h in zip((xs, ys, zs), lo, hi))
            g = np.stack(np.meshgrid(xs[s[0]], ys[s[1]], zs[s[2]], indexing="ij"), -1); v = f(g); o = d[s]
            d[s] = smax(o, -v, k) if cut else smin(o, v, k)
        return d
    def posed(self, S, Q, P, size=None, more=()):
        """The same flesh with its bones held otherwise, melted together where it now lies: what a stretched skin cannot do in a fold.
        Q, P: every bone's turn and place. size: {bone: how much larger}. more: flesh that only shows in this pose, (bone, function, k, box)."""
        o = Field(); eye = np.eye(3)
        for (f, k, cut, box), b in list(zip(self.parts, self.bones)) + [((m[1], m[2], False, m[3]), m[0]) for m in more]:
            i = S[b]; R = np.stack([rot(Q[i], e) for e in eye], 1); s = (size or {}).get(b, 1.0); at = S.at[i]; to = P[i]
            c = np.array([[box[u][0], box[v][1], box[w][2]] for u in (0, 1) for v in (0, 1) for w in (0, 1)]); c = (c - at) @ R.T * s + to
            o.add(lambda p, f=f, R=R, s=s, at=at, to=to: f((p - to) @ R / s + at) * s, k * (s if s != 1 else 1), cut, (c.min(0), c.max(0)))
        return o
    def normal(self, p, e=0.0012):
        n = np.stack([self.at(p + np.eye(3)[i] * e) - self.at(p - np.eye(3)[i] * e) for i in range(3)], -1); return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    def open(self, p, n, far=0.09):
        """How much of the sky each point sees, 0 to 1, felt out along its normal."""
        o, w = np.zeros(len(p)), 0
        for i in range(1, 7): h = far * (i / 6) ** 1.6; o += np.clip(self.at(p + n * h) / h, 0, 1) / i ** 0.5; w += 1 / i ** 0.5
        return np.clip(o / w, 0, 1)


def nets(d, xs, ys, zs):
    """Surface nets: one point in every cell the skin goes through, four-sided faces, their outside outward."""
    X = [xs, ys, zs]; n = np.array(d.shape) - 1; pos = np.zeros((*n, 3)); cnt = np.zeros(n, np.int16)
    for ax in range(3):
        A = np.moveaxis(d, ax, 0); a, b = A[:-1], A[1:]; hit = (a < 0) != (b < 0); t = np.where(hit, a / np.where(hit, a - b, 1), 0)
        g = np.stack(np.meshgrid(*[X[k][:-1] if k == ax else X[k] for k in range(3)], indexing="ij"), -1); g = np.moveaxis(g, ax, 0).copy(); g[..., ax] += t * np.diff(X[ax])[:, None, None]
        P, N = np.moveaxis(pos, ax, 0), np.moveaxis(cnt, ax, 0)
        for i in (0, 1):
            for j in (0, 1):
                s = (slice(None), slice(i, g.shape[1] - 1 + i), slice(j, g.shape[2] - 1 + j)); h = hit[s]; P += np.where(h[..., None], g[s], 0); N += h
    on = cnt > 0; idx = np.full(n, -1, np.int64); idx[on] = np.arange(on.sum()); v = pos[on] / cnt[on][:, None]; faces = []
    for ax in range(3):
        a = np.moveaxis(d < 0, ax, 0); I = np.moveaxis(idx, ax, 0); c = (a[:-1] != a[1:])[:, 1:-1, 1:-1]; w = np.argwhere(c); fl = a[:-1][:, 1:-1, 1:-1][c]
        q = np.stack([I[w[:, 0], w[:, 1] + i, w[:, 2] + j] for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))], 1)
        if ax == 1: fl = ~fl
        q[~fl] = q[~fl][:, ::-1]; faces.append(q)
    f = np.concatenate(faces); return v, f[(f >= 0).all(1)]


def noise(p, f, seed=0):
    """Smooth noise -1..1 at points p, f lumps to the metre."""
    q = p * f + seed * 17.3; i = np.floor(q).astype(np.int64); t = q - i; t = t * t * (3 - 2 * t); r = 0
    for c in np.ndindex(2, 2, 2):
        j = i + c; h = (j[:, 0] * 73856093 ^ j[:, 1] * 19349663 ^ j[:, 2] * 83492791 ^ seed * 2654435) & 0xFFFFFF; h = (h * 1103515245 + 12345) >> 8 & 0xFFFF
        r = r + (h / 32767.5 - 1) * np.prod(np.where(c, t, 1 - t), axis=1)
    return r


def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def weights(p, bones, soft=0.012, power=3.0):
    """bones: (from, to, radius, optional share as a function of the point) or None: how deep the point lies in each bone's flesh."""
    W = np.zeros((len(p), len(bones)))
    for i, b in enumerate(bones):
        if b is None: continue
        a, e, r = np.array(b[0], float), np.array(b[1], float), b[2]; ab = e - a; t = np.clip(((p - a) @ ab) / max(ab @ ab, 1e-9), 0, 1); d = np.maximum(np.linalg.norm(p - a - t[:, None] * ab, axis=1) - r, 0)
        W[:, i] = 1 / (soft + d) ** power * (b[3](p) if len(b) > 3 else 1)
    return W


def four(W):
    o = np.argsort(-W, axis=1)[:, :4]; w = np.take_along_axis(W, o, 1); w = np.maximum(w - w[:, :1] * 0.02, 0); w /= w.sum(1, keepdims=True); q = np.round(w * 255).astype(int); q[:, 0] += 255 - q.sum(1); return o.astype(np.uint8), q.astype(np.uint8)


# ---- turning: quaternions x y z w
def quat(axis, a): x = np.array(axis, float); x /= np.linalg.norm(x); return np.array([*(x * np.sin(a / 2)), np.cos(a / 2)])
def mul(a, b): return np.array([*(a[3] * b[:3] + b[3] * a[:3] + np.cross(a[:3], b[:3])), a[3] * b[3] - a[:3] @ b[:3]])
def rot(q, v): v = np.asarray(v, float); return v + 2 * np.cross(q[:3], np.cross(q[:3], v) + q[3] * v)
def inv(q): return np.array([-q[0], -q[1], -q[2], q[3]])
def euler(x=0, y=0, z=0): return mul(quat((0, 0, 1), z), mul(quat((0, 1, 0), y), quat((1, 0, 0), x)))
def between(a, b):
    a, b = np.array(a, float) / np.linalg.norm(a), np.array(b, float) / np.linalg.norm(b); q = np.array([*np.cross(a, b), 1 + a @ b])
    return q / np.linalg.norm(q) if np.linalg.norm(q) > 1e-6 else quat((1, 0, 0), np.pi)


class Skeleton:
    def __init__(self): self.names, self.parent, self.at = [], [], []
    def bone(self, name, parent, at): self.names.append(name); self.parent.append(self.names.index(parent) if parent else -1); self.at.append(np.array(at, float)); return self
    def __getitem__(self, n): return self.names.index(n)
    def pose(self, turn, root=(0, 0, 0)):
        """turn: {name: quaternion in the parent's frame}. -> every bone's rotation and place in the animal's own space."""
        Q, P = [], []
        for n, p, a in zip(self.names, self.parent, self.at):
            q = turn.get(n, np.array([0, 0, 0, 1.0]))
            if p < 0: Q.append(q); P.append(a + root)
            else: Q.append(mul(Q[p], q)); P.append(P[p] + rot(Q[p], a - self.at[p]))
        return Q, P
