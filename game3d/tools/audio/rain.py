"""Rain by what it falls on: seven loops the game mixes round the player, by the ground, the awnings and the roofs near him (City/Patter.swift).

    /opt/miniconda3/bin/python3 tools/audio/rain.py AUDIO_FOLDER SOUNDS_JSON"""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import lab as L
import beds as B
sys.path.insert(0, str(L.GAME / "city/sound"))
import streets as S
from lab import U, norm

SEC = 11


def stone(): return norm(B.on_ground(SEC, 1500, 1.0, 0.35))
def water(): return norm(S.on_water(SEC, 1900))
def leaves(): return norm(S.on_leaves(SEC, 1000))
def canvas(): return norm(B.on_canvas(SEC, 520, 0.95)) + 0.35 * norm(B.on_tarp(SEC, 420))
def tin(): return norm(S.on_tin(SEC, 430))


def heavy():
    """A downpour in a street: no drop can be told from another, big ones slap, and the road itself runs."""
    big = L.scatter(SEC, 260, B.bank(lambda: L.unit(L.band(L.noise(0.04), U(260, 700), U(2600, 6000), 1) * np.exp(-L.T(0.04) * U(120, 260))) + 0.5 * L.lay(0.04, (0.002, L.bubble(U(380, 1500), U(0.004, 0.012), U(0.1, 0.4)), 1)), 90), lambda: U(0.1, 1) ** 1.8, B.wide)
    roar = L.ring_noise(SEC, lambda f: L.bp(160, 7000, 1)(f) / (f / 1000) ** 0.55) * L.drift(SEC, 0.7, 0.8, 1.08)
    run = B.gutter(SEC, 150, 1.0)
    return norm(roar) + 0.5 * norm(big) + 0.25 * norm(run)


def running():
    """Water going down a street in a sheet, over setts."""
    b = L.scatter(SEC, 170, B.bank(lambda: L.bubble(np.exp(U(np.log(420), np.log(3200))), U(0.004, 0.016), U(0.05, 0.4)), 90), lambda: U(0.1, 1) ** 2, B.wide, L.drift(SEC, 2.5, 0.4, 1))
    rush = L.ring_noise(SEC, lambda f: L.bp(500, 5200, 1)(f) / (f / 1000) ** 0.4) * L.drift(SEC, 6, 0.65, 1.1)
    return norm(b) + 0.7 * norm(rush)


MADE = dict(stone=(stone, -7, "Rain on stone, close by"), water=(water, -6, "Rain on open water, close by"), leaves=(leaves, -6, "Rain in leaves and grass, close by"), canvas=(canvas, -5, "Rain on an awning overhead"),
            tin=(tin, -6, "Rain on an iron roof"), heavy=(heavy, -3, "A downpour all round"), running=(running, -9, "Water running down the street"))


def one(name):
    L.seed("rain/" + name); x = B.mono(MADE[name][0]())
    x = L.shape(np.atleast_2d(x), lambda f: L.hp(60)(f) * L.lp(13000, 2)(f))[0]
    x = x * L.db(-20 - L.level50(np.concatenate([x, x[: L.SR]])))
    w = np.concatenate([x[-8192:], x, x[:8192]]); x = L.S.limit(np.stack([w, w]), -2.5)[0][8192:-8192]
    L.write(Path(sys.argv[1]) / f"rain_{name}.caf", x)
    c = np.abs(np.fft.rfft(x)) ** 2; q = np.fft.rfftfreq(len(x), 1 / L.SR)
    seam = abs(x[0] - x[-1]) / (np.abs(np.diff(x)).std() + 1e-9)
    return name, len(x) / L.SR, float(q[np.searchsorted(np.cumsum(c), c.sum() / 2)]), float(20 * np.log10(np.sqrt((x ** 2).mean()))), float(np.abs(x).max()), float(seam)


def wave(k):
    """A swell meets a stone wall: a thud underneath, the water goes up, and comes down again in pieces."""
    L.seed(f"wave/{k}"); n = 2.6; t = L.T(n)
    thud = L.shape(L.noise(n) * np.exp(-t * 9), L.bp(45, 190, 2)); rush = L.shape(L.noise(n) * L.ease(n, (0, 0), (0.03, 1), (0.35, 0.55), (0.9, 0.18), (n, 0)), L.bp(300, 4200, 1))
    rain = L.scatter(n, 420, B.bank(lambda: L.bubble(U(500, 3600), U(0.003, 0.011), U(0.1, 0.4)), 60), lambda: U(0.1, 1) ** 2)[0] * L.ease(n, (0, 0), (0.45, 0.1), (0.85, 1), (1.5, 0.4), (n, 0))
    return L.master_shot(L.unit(thud) * 0.9 + L.unit(rush) * 0.7 + L.unit(rain) * 0.35, -18)


if __name__ == "__main__":
    path = Path(sys.argv[2]); book = json.loads(path.read_text())
    with Pool(4) as pool:
        for name, sec, mid, rms, peak, seam in pool.imap(one, MADE):
            print(f"rain_{name}: {sec:.1f} s, middle note {mid:.0f} Hz, {rms:.1f} dB, peak {peak:.2f}, seam {seam:.1f} steps")
            book["sounds"]["rain_" + name] = dict(file=f"rain_{name}.caf", files=[f"rain_{name}.caf"], kind="emitter", gain=MADE[name][1], loop=True, stream=False, near=4.0, about=MADE[name][2], seconds=round(sec, 3))
    shots = []
    for k in range(4): x = wave(k); L.write(Path(sys.argv[1]) / f"wave_slap_{k + 1}.caf", x); shots.append(f"wave_slap_{k + 1}.caf"); print(shots[-1], round(len(x) / L.SR, 2), "s, peak", round(float(np.abs(x).max()), 2))
    book["sounds"]["wave_slap"] = dict(file=shots[0], files=shots, kind="emitter", gain=-4, loop=False, stream=False, near=4.0, about="A wave against the quay wall", caption="[Waves hit the wall.]", seconds=2.6)
    path.write_text(json.dumps(book, indent=1, ensure_ascii=False) + "\n")
