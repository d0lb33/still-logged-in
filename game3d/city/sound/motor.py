"""Piston engines, worked out from how one makes its noise.

Every firing sends a pulse of hot gas out of a valve, along its own runner, through the front pipe, two
silencer boxes and a tailpipe; the carburettor gulps; the block knocks; the valve gear chatters; the fan
beats the air. A loop is a whole number of engine cycles and every filter is a circular one, so there is
no seam to hide. Sample 0 is the start of a cycle in every loop, which lets the game keep them in step."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "audio"))

import numpy as np  # noqa: E402
import lab as L  # noqa: E402
from lab import N, SR, TAU, U  # noqa: E402


def through(x, H, wrap=True):
    """Filter by a complex response. Not wrapped, the tail falls off the end."""
    n = x.shape[-1]
    m = n if wrap else n + SR
    f = np.fft.rfftfreq(m, 1 / SR)
    h = H(np.maximum(f, 0.5))
    h[0] = 0
    return np.fft.irfft(np.fft.rfft(x, m) * h, m)[..., :n]


def loss(f, metres, c):
    """What the walls of a pipe take, there and back."""
    return np.exp(-0.0022 * metres * np.sqrt(f)) * np.exp(-2j * TAU * f * metres / c)


def runner(metres, c=560.0, r=0.55):
    return lambda f: np.exp(-1j * TAU * f * metres / c) / (1 + r * loss(f, metres, c))


def pipe(metres, c, r):
    return lambda f: np.exp(-1j * TAU * f * metres / c) / (1 - r * loss(f, metres, c))


def box(metres, swell, c=440.0):
    """An expansion chamber: it stops everything but its own passbands."""
    m = (swell + 1 / swell) / 2
    # Wadding soaks up the high notes, so the wave number has a loss in it and no passband can whistle.
    k = lambda f: TAU * f * metres / c - 1j * (0.05 + 0.00055 * f)
    return lambda f: 1 / (np.cos(k(f)) + 1j * m * np.sin(k(f)))


def helm(f0, q):
    return lambda f: 1 / (1 - (f / f0) ** 2 + 1j * f / f0 / q)


def mouth(f0=900.0, power=0.75):
    """A pipe end is a poor loudspeaker for low notes."""
    return lambda f: ((1j * f / f0) / (1 + 1j * f / f0)) ** power


SALOON = dict(
    cylinders=4, order=(0, 2, 3, 1), runners=(0.42, 0.33, 0.36, 0.47), strength=(1.0, 0.88, 1.12, 0.70), late=(0.0, 0.006, -0.005, 0.010),
    front=2.15, boxes=((0.47, 3.6), (0.29, 2.8)), leak=0.10, tail=0.98, tick=0.5, intake=1.0, block=1.0, valves=1.0, fan=1.0, knock=0.0, blades=6, ratio=1.08)


class Turn:
    """The crank, over time. rpm is a number for a loop, or one value a sample for a run."""

    def __init__(self, rpm, cycles=None, wander=0.0):
        self.wrap = cycles is not None
        if self.wrap:
            self.n = int(round(cycles * 120 / rpm * SR))
            self.cycles = cycles
            sec = self.n / SR
            speed = 1 + wander * (L.drift(sec, 0.9, -1, 1)[: self.n] + 0.5 * L.drift(sec, 3.1, -1, 1)[: self.n])
            speed = np.resize(speed, self.n)
            p = np.concatenate([[0], np.cumsum(speed)])
            self.phase = p / p[-1] * cycles
            self.rpm = np.diff(self.phase) * SR * 120
        else:
            self.rpm = np.asarray(rpm, float)
            self.n = len(self.rpm)
            self.phase = np.concatenate([[0], np.cumsum(self.rpm / 120 / SR)])
            self.cycles = self.phase[-1]
        self.at = np.arange(self.n + 1)

    def when(self, phase):
        """Sample at which the crank gets to a phase."""
        if self.wrap:
            k = np.floor(phase / self.cycles)
            return np.interp(phase - k * self.cycles, self.phase, self.at) + k * self.n
        return np.interp(phase, self.phase, self.at)

    def spin(self, per_cycle):
        """An angle that turns so many times a cycle, rounded so that it closes."""
        k = round(per_cycle * self.cycles) / self.cycles if self.wrap else per_cycle
        return TAU * k * self.phase[:-1]

    def drop(self, out, at, shape_, length):
        """Add shape_(seconds since at) from a fractional sample on."""
        i = int(np.ceil(at))
        k = np.arange(i, i + length)
        y = shape_((k - at) / SR)
        if self.wrap:
            np.add.at(out, k % self.n, y)
        else:
            ok = (k >= 0) & (k < self.n)
            out[k[ok]] += y[ok]


def noise(n, H, wrap=True):
    x = through(L.rng.standard_normal(n), H, wrap)
    return x / (x.std() + 1e-12)


def modes_ir(modes, sec=0.08):
    x = np.zeros(N(sec))
    x[0] = 1
    return L.modal(x, modes)


def convolve(x, ir, wrap):
    m = len(x) if wrap else len(x) + len(ir)
    return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(np.resize(np.pad(ir, (0, max(0, m - len(ir)))), m), m), m)[: len(x)]


def engine(turn, load, spec=SALOON, rough=1.0, pops=0.0, parts=False):
    """load 0 is a shut throttle, 1 is a foot on the floor. A number, or one value a sample."""
    s = dict(SALOON, **spec)
    n, wrap = turn.n, turn.wrap
    load = np.broadcast_to(np.asarray(load, float), (n,))
    look = lambda a, at: a[int(at) % n] if wrap else a[min(n - 1, max(0, int(at)))]
    cyl = s["cylinders"]
    gas = np.zeros((cyl, n))      # out of each exhaust valve
    gulp = np.zeros(n)            # into the carburettor
    hits = np.zeros(n)            # combustion against the block
    ticks = np.zeros((3, n))      # valve gear, three different covers and brackets
    bangs = np.zeros(n)           # fuel that lights late, in the pipe
    whole = int(np.ceil(turn.cycles)) if not wrap else int(turn.cycles)
    lash = np.exp(L.rng.normal(0, 0.45, cyl * 2))
    lash[2 % (cyl * 2)] *= 2.0    # one loose tappet, always the same one
    walk = 1.0
    for c in range(whole):
        for k in range(cyl):
            who = s["order"][k] if cyl == 4 else k
            fire = c + k / cyl + s["late"][who % len(s["late"])]
            at = turn.when(fire + L.rng.normal(0, 0.0013) * rough)
            rpm, w = look(turn.rpm, at), look(load, at)
            rps = rpm / 60
            quiet = 1 - w
            # No two burns are alike, and less so with the throttle shut.
            walk = 0.75 * walk + 0.25 + L.rng.normal(0, 0.05) * rough
            a = walk * s["strength"][who % len(s["strength"])] * (1 + L.rng.normal(0, 0.05 + 0.20 * quiet) * rough)
            if L.rng.random() < 0.045 * quiet * rough:
                a *= U(0.2, 0.5)
            a = max(0.05, a) * (0.30 + 0.70 * w)
            # Exhaust valve opens 130 degrees after the burn: the blow-down, then the piston pushing.
            out = turn.when(fire + 130 / 720 + L.rng.normal(0, 0.0008) * rough)
            rise = np.clip((0.036 - 0.014 * w) / rps, 0.00022, 0.0026)
            push = 0.5 / rps
            length = int(1.15 * push * SR) + 8

            def pulse(t, a=a, rise=rise, push=push, w=w):
                x = np.maximum(t, 0) / rise
                u = np.clip((t - 0.1 * push) / push, 0, 1)
                return a * (x**1.3 * np.exp(1.3 * (1 - np.minimum(x, 60))) + (0.20 + 0.1 * (1 - w)) * np.sin(np.pi * u) ** 2 - 0.10 * np.sin(np.pi * np.clip((t - 0.72 * push) / (0.4 * push), 0, 1)) ** 2)

            turn.drop(gas[k], out, pulse, length)
            if L.rng.random() < pops * quiet:
                g = U(0.7, 1.9)
                turn.drop(bangs, out + U(0, 0.004) * SR, lambda t, g=g: g * (np.maximum(t, 0) / 0.0004) * np.exp(1 - np.maximum(t, 0) / 0.0004), 500)
            # Intake stroke, half a cycle on from the burn.
            suck = turn.when(fire + 0.5)
            long = 0.55 / rps
            turn.drop(gulp, suck, lambda t, long=long, w=w, a=a: (0.12 + 0.88 * w) * np.sin(np.pi * np.clip(t / long, 0, 1)) ** 1.5 * (0.55 + 0.45 * a), int(long * SR))
            # The burn itself, felt through the iron.
            width = 0.00075 - 0.0003 * w
            g = (0.25 + 0.75 * w) * a * (1 + s["knock"] * U(0.6, 1.6))
            turn.drop(hits, at + 14 / 360 / rps * SR, lambda t, g=g, width=width: g * np.sin(np.pi * np.clip(t / width, 0, 1)) ** 2, 80)
            for v, where in ((0, 0.33), (1, 0.86)):
                g = lash[(who * 2 + v) % len(lash)] * U(0.6, 1.3) * (rps / 25) ** 0.6
                j = turn.when(fire + where + L.rng.normal(0, 0.0012))
                turn.drop(ticks[(who + v) % 3], j, lambda t, g=g: g * np.sin(np.pi * np.clip(t / 0.00016, 0, 1)) ** 2, 12)
                turn.drop(ticks[(who + v + 1) % 3], j + U(0.0009, 0.0022) * SR, lambda t, g=g: 0.5 * g * np.sin(np.pi * np.clip(t / 0.0002, 0, 1)) ** 2, 12)

    F = lambda x, H: through(x, H, wrap)
    joined = sum(F(gas[k], runner(s["runners"][k % len(s["runners"])])) for k in range(cyl)) + 0.8 * bangs
    # Hot gas moving is noise, and it moves when the pulses do.
    flow = np.maximum(0, F(joined, lambda f: 1 / (1 + 1j * f / 900)) + 0.25)
    hiss = noise(n, lambda f: L.hp(500, 1)(f) * L.lp(4200, 1.6)(f), wrap) * flow**1.4
    down = pipe(s["front"], 480.0, 0.30)
    a, b = (box(*q) for q in s["boxes"])
    silencer = lambda f: a(f) * b(f) * L.lp(900, 1)(f) + s["leak"] * L.lp(2600, 1)(f)
    end = pipe(s["tail"], 400.0, 0.36)
    exhaust = F(joined + 0.10 * hiss, lambda f: down(f) * silencer(f) * end(f) * mouth()(f))
    exhaust = np.tanh(exhaust / (3.2 * exhaust.std() + 1e-9)) * 3.2 * exhaust.std()
    breath = noise(n, lambda f: L.hp(600, 1)(f) * L.lp(3800, 1.6)(f) * end(f), wrap) * flow**1.2
    # A blown gasket at one runner. This is what tired sounds like.
    third = F(gas[min(2, cyl - 1)], lambda f: L.bp(420, 3800, 1)(f) * runner(0.36)(f))
    chuff = noise(n, L.bp(900, 6500, 1), wrap) * np.maximum(0, F(gas[min(2, cyl - 1)], lambda f: 1 / (1 + 1j * f / 1500))) ** 1.2
    # Under the bonnet.
    cleaner = lambda f: helm(118, 2.6)(f) + 0.6 * helm(262, 5)(f) + 0.25 * helm(790, 6)(f)
    gulps = F(np.diff(gulp, append=gulp[:1]) * SR / 900, cleaner)
    roar = noise(n, lambda f: L.hp(420, 1)(f) * L.lp(2600, 1.5)(f) * (1 + 1.5 * np.abs(helm(1150, 5)(f)) / 5), wrap) * gulp**1.6
    iron = modes_ir(L.loose_modes(380, 3100, 34, 0.014, 0.8, 2500))
    knocks = convolve(hits, iron, wrap)
    clatter = sum(convolve(t, modes_ir(L.loose_modes(lo, 8200, 22, 0.006, 0.4, 6000)), wrap) for t, lo in zip(ticks, (1500, 1900, 2500)))
    beat = turn.spin(2 * s["ratio"] * s["blades"])
    fan = noise(n, lambda f: L.hump(380, 1.1)(f), wrap) * (1 + 0.45 * np.sin(beat) + 0.15 * np.sin(2 * beat + 1))
    chain = noise(n, L.hump(2900, 0.5), wrap) * (0.5 + 0.5 * np.sin(turn.spin(2 * 19))) ** 2 + 0.25 * np.sin(turn.spin(2 * 19) + 0.6 * np.sin(turn.spin(2)))

    # Loudness of each part by speed and load, against an exhaust of 1.
    quick = turn.rpm / 2500
    ref = exhaust.std() if wrap else np.sqrt((exhaust**2).sum() / max(1, (np.abs(exhaust) > 1e-6).sum()))
    unit = lambda x: x / (x.std() + 1e-12) * ref
    layers = dict(
        exhaust=exhaust,
        breath=unit(breath) * (0.10 + 0.10 * load),
        tick=s["tick"] * (unit(third) * 0.13 + unit(chuff) * 0.11) * (0.6 + 0.4 * load),
        gulps=s["intake"] * unit(gulps) * (0.10 + 0.42 * load),
        roar=s["intake"] * unit(roar) * (0.03 + 0.24 * load) * np.minimum(1.4, quick**0.3),
        knocks=s["block"] * unit(knocks) * (0.17 + 0.17 * load + 0.25 * s["knock"]),
        clatter=s["valves"] * unit(clatter) * 0.085 * np.clip(quick, 0.7, 1.6) ** 0.3,
        fan=s["fan"] * unit(fan) * 0.13 * np.clip(quick, 0.45, 1.6) ** 0.8,
        chain=s["valves"] * unit(chain) * 0.022 * np.clip(quick, 0.4, 1.6) ** 0.7)
    if parts:
        return layers
    y = sum(layers.values())
    return near(y, wrap)


def near(y, wrap=True):
    """A microphone a couple of metres off, over wet asphalt, with a wall somewhere behind."""
    r = np.random.default_rng(77)
    ir = np.zeros(N(0.09))
    ir[0] = 1
    for at, g in ((0.0021, -0.34), (0.0047, 0.22), (0.0093, 0.16), (0.0151, -0.12)):
        ir[N(at)] += g
    t = np.arange(len(ir)) / SR
    ir += L.low(r.standard_normal(len(ir)), 2600) * np.exp(-t * 62) * (t > 0.006) * 0.030
    return convolve(y, ir, wrap)
