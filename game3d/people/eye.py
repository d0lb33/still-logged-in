"""Eyes: a picture seen from the front (sclera, vessels, limbus, iris, pupil), and the shapes. python3 people/eye.py makes art/people/eye_COLOR.png."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); from head import A, ease, unit
ART = Path(__file__).resolve().parents[1] / "art/people"
R, IRIS, PUPIL, SPAN = 12.0, 5.75, 2.35, 13.0                                    # mm; SPAN is half the picture's width
KINDS = dict(grey=((0.115, 0.135, 0.135), (0.30, 0.245, 0.14)), brown=((0.060, 0.026, 0.012), (0.13, 0.058, 0.022)), hazel=((0.068, 0.062, 0.040), (0.130, 0.082, 0.040)), dark=((0.018, 0.009, 0.006), (0.035, 0.016, 0.009)))


def wave(t, seed, n0, n1):                      # smooth noise round a circle
    g = np.random.default_rng(seed); o = 0
    for k in range(n0, n1): o = o + g.normal() * np.cos(k * t + g.uniform(0, 6.3))
    return o / np.sqrt((n1 - n0) / 2)


def picture(kind, size=1024, seed=4):
    outer, inner = map(A, KINDS[kind]); y, x = np.mgrid[0:size, 0:size]; X, Y = (x + 0.5) / size * 2 * SPAN - SPAN, SPAN - (y + 0.5) / size * 2 * SPAN; r = np.hypot(X, Y); t = np.arctan2(Y, X); rng = np.random.default_rng(seed)
    q = (r - PUPIL) / (IRIS - PUPIL); bend = t + 0.05 * np.sin(q * 5 + wave(t, seed, 3, 9))
    fib = 0.55 * wave(bend, seed + 1, 40, 90) + 0.6 * wave(bend + 0.03 * q, seed + 2, 90, 190); fib2 = wave(bend - 0.05 * q, seed + 3, 24, 60); coll = 0.30 + 0.035 * wave(t, seed + 4, 6, 26)
    I = outer * (1 + 0.42 * fib + 0.22 * fib2)[..., None]; k = 1 - ease((q - coll) / 0.16); I = I * (1 - 0.75 * k[..., None]) + inner * (1 + 0.45 * fib)[..., None] * 0.75 * k[..., None]
    I *= (0.62 + 0.55 * ease((q - 0.02) / 0.25))[..., None]; I *= (1 + 0.5 * np.exp(-((q - coll - 0.03) / 0.05) ** 2))[..., None]                   # the ruff, then the ring of the collarette
    for _ in range(9):                                                                                     # crypts
        a, b = rng.uniform(0, 6.28), rng.uniform(0.32, 0.62); d = np.hypot((np.angle(np.exp(1j * (t - a)))) * r / 0.30, (q - b) * 3.7 / 0.42); I *= (1 - 0.45 * np.exp(-d**2))[..., None]
    I *= (1 - 0.80 * ease((q - 0.70) / 0.32))[..., None]; I = np.maximum(I, 0.004)
    S = np.tile(A([0.47, 0.385, 0.335]), (size, size, 1)); far = ease((np.abs(X) - 5.5) / 7); S *= 1 - far[..., None] * A([0.10, 0.30, 0.34])
    from scipy.ndimage import gaussian_filter
    v = np.zeros((size, size), np.float32)
    for _ in range(80):                                                                                    # vessels wander in from the corners
        side = rng.choice([-1, 1]); px, py = side * rng.uniform(10.5, 12.6), rng.uniform(-4, 4); a = np.pi * (side > 0) + rng.normal(0, 0.4); w = rng.uniform(0.25, 1)
        for _ in range(rng.integers(60, 170)):
            a += rng.normal(0, 0.22); px += 0.045 * np.cos(a); py += 0.045 * np.sin(a)
            if np.hypot(px, py) < IRIS + 1.0 or max(abs(px), abs(py)) > SPAN - 0.1: break
            i, j = int((SPAN - py) / (2 * SPAN) * size), int((px + SPAN) / (2 * SPAN) * size); v[i:i + 1, j:j + 1] = max(v[i, j], w)
    v = np.clip(gaussian_filter(v, 0.7) * 2.2 + gaussian_filter(v, 2.5) * 1.5, 0, 1); S = S * (1 - v[..., None] * A([0.12, 0.55, 0.55]))
    lim = ease((r - IRIS + 0.55) / 0.95)[..., None]; S = S * (1 - 0.55 * np.exp(-((r - IRIS) / 1.0) ** 2)[..., None]); C = I * (1 - lim) + S * lim; pup = ease((r - PUPIL + 0.10) / 0.22)[..., None]; C = C * pup + 0.0015 * (1 - pup)
    c = np.clip(C, 0, 1); return (np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255 + 0.5).astype(np.uint8)


def ring_surface(prof, n):
    """Turned about the forward axis. prof: (radius, forward) from the front middle back."""
    t = np.arange(n) * 2 * np.pi / n; V = [np.stack([r * np.cos(t), np.full(n, f), r * np.sin(t)], 1) for r, f in prof]; V = np.vstack(V); F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n)]
    return V, A(F)


def shapes(n=64, fine=True):
    """In mm about the ball's middle, x to the left, f forward: the inner ball with a sunken iris, and the clear skin over it with the cornea's bulge."""
    m = 14 if fine else 6; edge = np.sqrt(R * R - 6.0**2); a = np.linspace(np.arcsin(6.0 / R), np.pi * 0.62, m)
    iris = [(max(r, 0.01), edge - 0.75 - 0.55 * (1 - (r / 5.8) ** 2)) for r in np.linspace(0, 5.7, 7)]; inner = iris + [(5.85, edge - 0.35)] + [(R * np.sin(x), R * np.cos(x)) for x in a]
    rc = 7.8; c0 = edge - np.sqrt(rc**2 - 6.0**2); dome = [(max(r, 0.01), c0 + np.sqrt(rc**2 - r * r)) for r in np.linspace(0, 5.4, 9)]; g = 0.06; over = dome + [((R + g) * np.sin(x), (R + g) * np.cos(x)) for x in np.linspace(np.arcsin(6.5 / R), np.pi * 0.62, m)]
    return ring_surface(inner, n), ring_surface(over, n)


if __name__ == "__main__":
    from PIL import Image
    for k in KINDS: Image.fromarray(picture(k)).save(ART / f"eye_{k}.png")
