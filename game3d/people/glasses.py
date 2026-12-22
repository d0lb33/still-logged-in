"""Thin round wire glasses fitted to a FaceKit head, millimetres (x left, f forward, z up). fit(K) -> parts name: (V, F)."""
import numpy as np
A = np.array


def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def spline(P, n):
    P = A(P, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; m = np.gradient(P, t, axis=0); q = np.linspace(0, t[-1], n); i = np.clip(np.searchsorted(t, q) - 1, 0, len(t) - 2); h = (t[i + 1] - t[i])[:, None]; s = (q - t[i])[:, None] / h; return P[i] * (2 * s**3 - 3 * s**2 + 1) + m[i] * h * (s**3 - 2 * s**2 + s) + P[i + 1] * (3 * s**2 - 2 * s**3) + m[i + 1] * h * (s**3 - s**2)
def tube(P, r, n=12, closed=False):
    P = A(P, float); m = len(P); T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0)); u = np.zeros_like(P); a = np.cross(T[0], [0.1, 0.2, 1.0]); u[0] = unit(a)
    for i in range(1, m): u[i] = unit(u[i - 1] - T[i] * (u[i - 1] @ T[i]))
    w = np.cross(T, u); th = np.arange(n) * 2 * np.pi / n; r = np.broadcast_to(A(r, float), (m,)); V = (P[:, None] + r[:, None, None] * (np.cos(th)[None, :, None] * u[:, None] + np.sin(th)[None, :, None] * w[:, None])).reshape(-1, 3); I = np.arange(m * n).reshape(m, n); J = np.roll(I, -1, 0) if closed else I[1:]; I = I if closed else I[:-1]; return V, np.stack([I, np.roll(I, -1, 1), np.roll(J, -1, 1), J], -1).reshape(-1, 4)


def fit(K, r=(23.6, 22.4)):
    """K: the head's own points. Rests on the nose, hooks over the ears."""
    o = {}; add = lambda n, p: o.setdefault(n, []).append(p); face = K[:11248]; br = face[(np.abs(face[:, 0]) < 1.5) & (np.abs(face[:, 2] - 1) < 3)][:, 1].max(); F0 = max(br - 0.5, 9.0) + 5.5; cx, cz = 34.2, -4.2; tilt = np.radians(7); wrap = np.radians(5)
    def on(x, z, q): return A([x, F0 + np.sin(tilt) * (z - cz) * 1.0 - np.tan(wrap) * np.maximum(np.abs(x) - 10, 0), z]) + A([0, q, 0])
    for q in (1, -1):
        th = np.linspace(0, 2 * np.pi, 97)[:-1]; rim = A([on(q * (cx + r[0] * np.cos(a) * (1 + 0.012 * np.cos(2 * a))), cz + r[1] * np.sin(a), 0) for a in th]); add("wire", tube(rim, 0.55, 10, True))
        n, m = 15, 97; g = [on(q * cx, cz, 0.9)] + [rim[i] * (k / n) + on(q * cx, cz, 0) * (1 - k / n) + A([0, 0.9 * (1 - (k / n) ** 2), 0]) for k in range(1, n + 1) for i in range(96)]; I = 1 + np.arange(n * 96).reshape(n, 96); L = np.concatenate([np.stack([np.zeros(48, int), I[0, ::2], I[0, 1::2], np.roll(I[0], -2)[::2]], 1), np.stack([I[:-1], I[1:], np.roll(I, -1, 1)[1:], np.roll(I, -1, 1)[:-1]], -1).reshape(-1, 4)]); add("lens", (A(g), L))
        hx = cx + r[0] + 1.0; hz = cz + 8.5; h0 = on(q * (cx + r[0] * 0.94), hz - 0.4, 0); h1 = on(q * (hx + 3.0), hz, -0.8); add("wire", tube(spline([h0, on(q * (hx + 0.8), hz, 0.6), h1, h1 + [q * 1.0, -4, 0]], 14), 0.72, 10))
        for s in (-1, 0, 1): add("wire", tube([h1 + [q * 1.0, -4, s * 1.5 - 0.55], h1 + [q * 1.0, -4, s * 1.5 + 0.55]], 1.15, 14))
        ear = face[(face[:, 0] * q > 60) & (face[:, 1] > -110) & (face[:, 1] < -70)]; side = lambda f, z: np.max(face[(face[:, 0] * q > 40) & (np.abs(face[:, 1] - f) < 5) & (np.abs(face[:, 2] - z) < 5)][:, 0] * q); top = 9.0; w = [h1 + [q * 1.0, -4.4, 0]] + [A([q * (side(f, z) + 1.0), f, z]) for f, z in ((-32, 5.5), (-52, 6.5), (-68, 7.5))] + [A([q * (side(-70, 9) + 2.0), -84, 9.0]), A([q * (side(-70, 9) + 2.0), -95, 5.0]), A([q * (side(-70, 9) + 1.0), -103, -6.0]), A([q * (side(-70, 9) - 1.0), -106, -18.0])]; c = spline(w, 90); t = np.linspace(0, 1, 90); add("wire", tube(c[:66], 0.62, 10)); add("tip", tube(c[62:], np.interp(t[62:], [0.68, 0.72, 0.95, 1], [0.7, 1.25, 1.45, 0.5]), 12))
        p0 = on(q * (cx - r[0] * 0.90), cz - 2.5, -0.3); nose = face[(face[:, 0] * q > 4) & (face[:, 0] * q < 12) & (np.abs(face[:, 2] + 9) < 3)]; pad = A([q * 9.6, F0 - 6.5, -9.0]); add("wire", tube(spline([p0, p0 + [-q * 1.6, -3.4, 1.0], pad + [q * 1.8, 0.8, 1.6], pad + [q * 0.8, 0.2, 0]], 18), 0.42, 8)); N = unit(A([q * 0.80, 0.55, 0.12])); u = unit(np.cross(N, [0, 0, 1.0])); v = np.cross(N, u); rr = [(0.01, 0.9), (0.5, 0.85), (0.85, 0.55), (1, 0), (0.85, -0.55), (0.01, -0.8)]; V = np.concatenate([pad + (u * 2.6 * a * np.cos(th)[:, None] + v * 4.6 * a * np.sin(th)[:, None]) + N * b for a, b in rr]); I = np.arange(len(rr) * 96).reshape(-1, 96); add("pad", (V, np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4)))
    a = cx - r[0] * 0.93; add("wire", tube(spline([on(-a, cz + 6.5, 0), on(-7.5, cz + 9.6, 0.9), on(0, cz + 10.6, 1.4), on(7.5, cz + 9.6, 0.9), on(a, cz + 6.5, 0)], 30), 0.62, 10)); out = {}
    for n, ps in o.items(): b = np.cumsum([0] + [len(p[0]) for p in ps]); out[n] = (np.concatenate([p[0] for p in ps]), np.concatenate([p[1] + k for p, k in zip(ps, b)]))
    return out
