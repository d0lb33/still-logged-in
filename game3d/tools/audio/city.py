"""The city after eleven: people passing, people in doorways, and what each district sounds like while it sleeps.

    /opt/miniconda3/bin/python3 tools/audio/city.py cast | record | make [names]

Voices are recorded in the studio by the same rules as the radio's (see radio.py) and are original. Files go to
audio/city, entries to Engine/sounds.json (see `book` in foley.py)."""
import sys
import numpy as np
import lab as L
import radio as R
from lab import N, T, U, SR, TAU, db, hump, bp, lp, hp, norm, shape
sys.path.insert(0, str(L.GAME / "city/sound"))
import beds
import streets

ROLES = {
    "Street Ana": ("Young American woman, twenty six, lively, warm, quick, a little hoarse from talking over the rain.", "You said you had the umbrella. It is two more streets, come on.", 210),
    "Street Bo": ("American man, thirty, easygoing, slightly nasal, tired after work.", "You forgot your change. I am locking up in five minutes.", 125),
    "Street Old": ("Elderly American woman, seventy eight, thin, sharp, brisk, kind.", "Keep in under the awnings, dear. You will catch your death.", 205),
    "Street Gus": ("Heavy American man, fifty eight, drunk, cheerful, slurred, gravelly.", "Goodnight, everybody. I love this street, I really do.", 105),
    "Street Tilly": ("American teenage girl, sixteen, sulky, quick, high clear voice.", "My socks are wet and I am walking as fast as I can.", 240),
    "Street Vic": ("American man, forty five, low tired voice, patient, on the telephone.", "I know what time it is. No, I am nearly home.", 110),
    "Street Tannoy": ("American woman, fifty, flat bored station announcer, nasal.", "The night coach is delayed. Please stand behind the line.", 190),
}
A, B, O, G, Y, V, S, D = "Street Ana", "Street Bo", "Street Old", "Street Gus", "Street Tilly", "Street Vic", "Street Tannoy", "Radio Dot"
# id: (who, "[direction] line", how it is heard)
LINES = {
    "pass_umbrella": (A, "[walking, laughing] You said you had the umbrella.", "street"), "pass_an_umbrella": (B, "[defensive, walking] I said we had an umbrella.", "street"), "pass_inside_out": (O, "[grumbling] It's inside out again.", "street"),
    "pass_socks": (Y, "[complaining] My socks are wet.", "street"), "pass_two_more": (A, "[tired, encouraging] It's two more streets.", "street"), "pass_proper": (B, "[unconvinced] It's not even proper rain.", "street"),
    "pass_awnings": (O, "[brisk, kind] Keep in under the awnings.", "street"), "pass_every": (V, "[grumpy, to himself] Every single night.", "street"), "pass_marlow": (Y, "[hushed, eager] Did you hear about the Marlow?", "street"),
    "pass_dont": (A, "[hushed, upset] Don't, it's awful.", "street"), "pass_count": (O, "[muttering, counting] Eleven, twelve, thirteen.", "street"), "pass_dry": (V, "[dry] I was dry once.", "street"),
    "phone_nearly": (V, "[on the phone, low] No, I'm nearly home.", "street"), "phone_time": (V, "[on the phone, patient] I know what time it is.", "street"), "phone_key": (V, "[on the phone, soft] Leave the key under the thing.", "street"),
    "phone_raining": (B, "[on the phone, loud over the rain] I said, it's raining!", "street"), "phone_hang": (A, "[on the phone, laughing] No, you hang up.", "street"), "phone_eat": (A, "[on the phone, worried] Did you eat something?", "street"), "phone_walking": (Y, "[on the phone, sulking] I am walking.", "street"),
    "door_open": (D, "[calling, gruff] If you're coming in, come in.", "door"), "door_step": (O, "[calling out, kind] Mind the step, it's wet.", "door"), "door_shut": (V, "[tired, closing up] We're shut, sorry.", "door"), "door_change": (B, "[calling after somebody] You forgot your change!", "door"),
    "door_feet": (D, "[gruff] Wipe your feet.", "door"), "door_goodnight": (A, "[calling softly] Goodnight, then.", "door"), "door_same": (G, "[cheerful, slurred] Same again.", "door"), "door_locking": (B, "[yawning] Last one, and I'm locking up.", "door"), "door_soup": (D, "[calling, flat] Soup's hot.", "door"),
    "drunk_harbour": (G, "[drunk, happy, slurred] Goodnight, harbor.", "street"), "drunk_hill": (G, "[drunk, to himself] Which way's the hill?", "street"), "drunk_love": (G, "[drunk, earnest] I love this street.", "street"),
    "laugh_ana": (A, "[bursting out laughing] Ha ha ha!", "street"), "laugh_gus": (G, "[deep chuckling] Heh heh heh.", "street"), "laugh_tilly": (Y, "[giggling helplessly] Hee hee hee!", "street"),
    "close_hey": (B, "[shouting, startled] Hey!", "street"), "close_slow": (O, "[angry, shouting] Slow down!", "street"), "close_watch": (V, "[shouting] Watch it!", "street"), "close_god": (A, "[gasping, startled] Oh my God.", "street"),
    "close_soaked": (Y, "[shouting, indignant] You soaked me!", "street"), "close_lights": (G, "[drunk, shouting] Put your lights on!", "street"), "close_idiot": (O, "[muttering, shaken] Idiot.", "street"), "close_nice": (B, "[sarcastic, shouting after a car] Nice driving!", "street"),
    "horn_allright": (V, "[annoyed, shouting] All right, all right!", "street"), "horn_what": (A, "[shouting back] What?", "street"), "horn_sleeping": (O, "[scolding, loud] People are sleeping!", "street"), "horn_same": (G, "[drunk, cheerful, shouting] Same to you!", "street"), "horn_going": (B, "[irritated, loud] I'm going, I'm going.", "street"),
    "near_evening": (A, "[polite] Evening.", "street"), "near_evening_b": (B, "[tired, polite] Evening.", "street"), "near_death": (O, "[kind, concerned] You'll catch your death.", "street"), "bump_sorry": (V, "[bumped into, polite] Sorry.", "street"), "bump_excuse": (Y, "[bumped into, annoyed] Excuse you.", "street"),
}
TANNOY = [(S, "[flat, bored, public announcement] The night coach to Port Selby is delayed."), (S, "[flat, bored, public announcement] Please keep your bags with you at all times."), (S, "[flat, bored, public announcement] This is the last call for the forty-one.")]
SPOKEN = [(w, t) for w, t, _ in LINES.values()] + TANNOY


# ---------------------------------------------------------------- how they are heard
def taps(x, *echo):
    y = np.pad(x, (0, N(0.4))); o = y.copy()
    for ms, g, cut in echo: d = int(ms * SR / 1000); o[d:] += g * L.low(y, cut, 1)[:-d]
    return o


def placed(x, how):
    """Over rain, between wet walls, or from inside a doorway with the room behind them. Never close and dry."""
    if how == "street": y = taps(L.low(L.high(x, 140, 1), 5200, 1), (23, 0.16, 2600), (61, 0.15, 2000), (118, 0.11, 1500), (207, 0.07, 1100))
    else: z = np.pad(L.low(L.high(x, 120, 1), 2700, 1), (0, N(0.5))); y = 0.8 * z + 0.42 * L.S.signal.fftconvolve(z, L.S.room("kitchen")[0])[: len(z)]; y = taps(y, (44, 0.12, 1500), (129, 0.07, 1100))
    e = 10 * np.log10(np.convolve(y ** 2, np.ones(N(0.03)) / N(0.03), "same") + 1e-10); return y * db(-np.maximum(0, e + 26) * 0.6)


def hum_home(k):
    """The one with no words, from somebody who has been at it all evening. He runs out of breath in the wrong places."""
    q = 0.62; A = ((0, 52), (1.6, 55), (2.6, 60), (4.6, 59), (5.5, 57), (6.6, None), (7.3, 53), (8.8, 55), (10.6, None)) if k == 0 else ((0, 59), (1.7, 57), (2.5, None), (3.0, 61), (4.9, 57), (5.8, 60), (6.8, 58), (7.6, None), (8.3, 57), (9.2, 55), (11.0, None))
    v = [(0.12 + at * q * U(0.97, 1.05), n and n - 5, (0, 0, 1)[j % 3], U(0.5, 1)) for j, (at, n) in enumerate(A)]; x = R.croon(v, 11.4 * q, ("m", "oo"), 30, 0.94, 0.55, 0.12, 0.7); x = x / np.abs(x).max() * 0.5
    for at, n, *_ in v[:-1]:
        if n is None: L.put(x, L.unit(L.band(L.noise(0.3), 500, 3200, 1) * L.ease(0.3, (0, 0), (0.2, 1), (0.3, 0))), at + 0.1, 0.03)      # in, through the nose
    return x


WHO = {A: "w", O: "w", Y: "w", D: "w", B: "m", G: "m", V: "m"}
SETS = dict(talk_pass=("pass_", "Somebody walking past, talking"), talk_phone=("phone_", "Somebody walking past on the phone"), talk_door=("door_", "Somebody in a shop doorway"), talk_drunk=("drunk_", "Somebody on the way home from the bar"), talk_laugh=("laugh_", "A laugh, further off"),
            react_close=("close_", "A car has gone by too close"), react_horn=("horn_", "You leaned on the horn"), talk_near=("near_", "Said to Jules, in passing"), react_bump=("bump_", "Walked into"))
LOUD = dict(talk_pass=-13, talk_phone=-13, talk_door=-14, talk_drunk=-12, talk_laugh=-14, react_close=-5, react_horn=-6, talk_near=-12, react_bump=-10)


def line(name):
    L.seed("city/" + name); path = L.AUDIO / "city" / f"{name}.m4a"
    if name.startswith("hum_"): x = hum_home(int(name[-1]) - 1); how = "street"
    else: who, text, how = LINES[name]; x = R.best(who, text)
    x = L.master_shot(placed(x, how), -18, floor=90, trim=-56, fade=0.12); L.write(path, x, 64); return name, len(x) / SR


# ---------------------------------------------------------------- the districts, asleep
class Night(beds.Room):
    """What happens now and then has to be heard over the rain it happens in."""
    def one(self, x, at, level, *a, **k): return super().one(x, at, level + 5, *a, **k)


def gull():
    """Half awake on one leg: a short dry chuckle, with the beak shut."""
    x = np.zeros(N(1.6)); at, f0 = 0.05, U(520, 640)
    for q in range(int(U(2, 6))):
        d = U(0.09, 0.17); t = T(d); f = f0 * (1.1 - 0.35 * t / d) * U(0.95, 1.05); p = TAU * np.cumsum(f) / SR; y = np.tanh(2.2 * np.sin(p) + 0.8 * np.sin(2 * p + 0.6)) * np.sin(np.pi * t / d) ** 1.4 * (1 + 0.3 * np.sin(TAU * 43 * t)); L.put(x, L.S.ring(y, 1250, 3) + 0.3 * L.S.ring(y, 2700, 5), at, U(0.5, 1)); at += d + U(0.05, 0.13)
    return L.unit(x)


def shuffle(): return L.unit(L.cloth(0.5, [(0, 0), (0.08, 1), (0.2, 0.3), (0.3, 0.8), (0.5, 0)], 1.8))
def moan(sec, a, b, body): return L.unit(L.stick(sec, lambda t: a + (b - a) * np.sin(np.pi * t / sec), body, 0.09, 0.6, lambda t: max(0, np.sin(np.pi * t / sec)) ** 1.2, 0.35))
def sheet_iron(f): return L.unit(L.strike(1.6, L.plate(f, 0.35, 26, 0.5, 420, 0.5), 3.4, 0.5))


def tannoy(text, seed):
    """Three horns under a glass roof, each a different distance away, and a microphone that has been dropped. The words do not survive it."""
    x = R.best(S, text); x = np.interp(np.arange(0, len(x), 0.93), np.arange(len(x)), x); y = L.band(x, 520, 2100, 2); y = np.tanh(y / y.std() * 1.4) * 0.4; y = np.pad(y, (0, N(3.2))); o = np.zeros(len(y))
    for ms, g, cut in ((0, 0.7, 1500), (97, 0.9, 1150), (171, 0.8, 1300), (263, 0.8, 950), (388, 0.6, 800), (540, 0.45, 700)): d = int(ms * SR / 1000); o[d:] += g * L.low(y, cut, 1)[: len(y) - d]
    hall = L.S.signal.fftconvolve(o, L.S.room("hall")[0])[: len(o)]; return L.unit(L.low(0.25 * o + 1.5 * hall, 1500, 1))


def chime():
    m = np.zeros(N(3.5)); [L.put(m, L.S.vibes(n, 2.6, 0.01).mean(0), at) for n, at in ((72, 0), (67, 0.62))]; h = L.S.signal.fftconvolve(m, L.S.room("hall")[0])[: len(m)]; return L.unit(L.band(m * 0.3 + h, 350, 2600, 1))


def night_quay():
    r = Night(76); base = streets.harbour_front(); s = r.sec
    for at, p in ((6.0, -0.6), (19.4, 0.55), (31.2, -0.35), (33.0, -0.5), (52.4, 0.65), (66.8, -0.7)): r.one(gull(), at, U(-39, -34), p, 0.5, "pool")
    for at in (7.4, 34.2, 53.5): r.one(shuffle(), at, -42, U(-0.6, 0.6), 0.2, "pool")
    for at, lv in ((11.0, -37), (44.5, -35), (47.0, -39)): r.one(L.low(moan(1.6, 24, 38, L.loose_modes(120, 800, 14, 0.07, 0.6)), 1300), at, lv, -0.45, 0.3, "pool")      # a fender against the piles
    r.bed(L.scatter(s, 2.0, beds.bank(lambda: L.unit(L.strike(0.5, L.plate(U(70, 120), 0.5, 14, 0.08, 300, 0.7), 6, 0.4)), 14), beds.soft, lambda: U(-0.7, 0.3), L.drift(s, 0.4, -0.3, 1).clip(0)), -36, 0, 0.2, "pool")      # hulls
    return base + r.render()


def night_market():
    r = Night(66); base = streets.market(); s = r.sec
    for at, p in ((8.0, 0.4), (26.0, -0.5), (57.5, 0.2)): r.one(L.unit(L.strike(0.6, L.bar(U(300, 420), 6, 0.25, 2200, 0.5), 0.9, 0.4)), at, -39, p, 0.35, "pool")      # a hook on a rail
    r.one(L.lay(3.4, *[(k * 0.21 + U(0, 0.03), L.unit(L.strike(0.3, L.plate(150, 0.5, 18, 0.05, 700, 0.5), 1.6, 0.5)), U(0.5, 1)) for k in range(12)]), 36.5, -37, 0.7, 0.4, "pool")      # crates, two streets away, stacked by somebody paid by the hour
    r.one(L.unit(L.strike(1.2, [(1870, 0.9, 1), (1878, 0.8, 0.6), (4300, 0.4, 0.4)], 0.2, 0.2)), 17.2, -40, -0.6, 0.5, "pool")      # a shop bell
    r.bed(shape(L.scatter(s, 42, beds.bank(lambda: L.unit(L.strike(0.08, L.loose_modes(500, 2400, 8, 0.012, 0.4), 0.8, 0.5)), 30), beds.soft, lambda: U(0.1, 0.8), L.drift(s, 0.5, -0.2, 1).clip(0)), lp(3500)), -37, 0, 0.2, "pool")      # drips on boxes
    return base + r.render()


def night_gardens():
    r = Night(72); base = streets.gardens(); s = r.sec
    for at, p in ((5.0, 0.6), (15.6, -0.5), (27.0, 0.2), (41.0, -0.7), (55.5, 0.5), (68.2, -0.1)): r.one(L.lay(1.6, *[(U(0, 1.2), L.lay(0.2, (0, L.drop(0.6), 0.5), (0.002, L.bubble(U(420, 980), U(0.012, 0.03), 0.25), 0.8)), U(0.2, 1)) for _ in range(9)]), at, U(-33, -29), p, 0.25, "pool")
    r.one(L.unit(L.stick(2.2, lambda t: 9 + 7 * np.sin(np.pi * t / 2.2), L.bar(620, 6, 0.10, 3000, 0.4), 0.12, 0.35, lambda t: np.sin(np.pi * t / 2.2))), 35.0, -40, 0.7, 0.3, "pool")      # the gate
    for at in (22.0, 60.4): r.one(L.low(moan(1.3, 18, 30, L.plate(140, 0.3, 18, 0.06, 500, 0.5)), 1500), at, -39, -0.3, 0.2, "pool")      # a bough on a bough
    return base + r.render()


def night_hill():
    r = Night(84); base = streets.hill(); s = r.sec; gust = L.drift(s, 0.16, -0.35, 1).clip(0) ** 1.7
    r.bed(L.ring_noise(s, lambda f: hump(310, 0.55)(f) + 0.3 * hump(1500, 0.5)(f)) * gust, -20); r.bed(L.ring_noise(s, hump(645, 0.05)) * gust ** 2, -33, 0.3)      # the rail at the lookout, whistling at its bolt holes
    for at in (14.0, 39.0, 62.5): r.one(L.unit(L.strike(0.9, L.bar(U(230, 260), 6, 0.4, 1700, 0.5), 1.4, 0.4)), at, U(-39, -35), 0.4, 0.3, "valley")      # the coin telescope on its post
    return base + r.render()


def night_station():
    """Six bays and one bus. The roof is glass, so it is raining indoors, only later."""
    r = Night(80); s = r.sec; r.bed(beds.on_glass(s, 520), -30, 0, 0.5, "hall"); r.bed(beds.on_canvas(s, 420, 1.1), -25, 0, 0.4, "hall"); r.bed(beds.on_ground(s, 700, 0.8, 0.6), -27); r.bed(streets.city_wash(s), -30); r.bed(beds.hum(s, 120, 16, 0.7, 0.4), -36, -0.3, 0.2, "pool"); r.bed(beds.gutter(s, 55, 1.2), -34, 0.6, 0.2, "pool")
    t = T(s); idle = np.stack([L.ring_noise(s, lambda f: hump(74, 0.5)(f) + 0.35 * hump(210, 0.4)(f) + 0.06 * hump(900, 0.7)(f), 1)[0]] * 2) * (1 + 0.55 * np.sin(TAU * round(9.6 * s) / s * t) + 0.25 * np.sin(TAU * round(28.8 * s) / s * t)); r.bed(idle, -27, 0.35, 0.3, "hall")
    for at, k in ((9.5, 0), (41.0, 1), (66.0, 2)): r.one(chime(), at - 2.4, -33, 0.1, 0.3, "hall"); r.one(tannoy(TANNOY[k][1], k), at, -25, (-0.2, 0.25, 0.0)[k], 0.25, "hall")
    for at, p in ((27.0, 0.5), (56.0, 0.45)): r.one(L.unit(L.band(L.noise(1.1), 900, 7000, 1) * L.ease(1.1, (0, 0), (0.02, 1), (0.25, 0.5), (1.1, 0))), at, -32, p, 0.6, "hall")      # air brakes
    r.one(L.lay(2.6, (0, moan(0.8, 60, 110, L.loose_modes(300, 1600, 9, 0.04, 0.5)), 0.5), (0.9, L.unit(L.strike(0.4, L.plate(105, 0.6, 20, 0.09, 500, 0.6), 4, 0.4)), 1)), 29.0, -36, 0.5, 0.6, "hall")      # its doors
    at = 14.0
    for q in range(15): r.one(L.unit(L.strike(0.14, L.loose_modes(700, 2600, 8, 0.02, 0.4), 0.7, 0.4)), at, -40 - 0.5 * abs(q - 7), -0.7 + 0.09 * q, 0.7, "hall"); at += U(0.53, 0.6)      # one pair of heels, crossing
    return r.render()


def night_hospital():
    """Plant on the roof, and a pair of doors that open for the wind."""
    r = Night(72); s = r.sec; r.bed(beds.on_ground(s, 800, 0.9, 0.5), -23); r.bed(streets.on_leaves(s, 300), -31, -0.4); r.bed(streets.extractor(s, 14.5, 0.3), -28, 0.3, 0.2, "pool"); r.bed(beds.hum(s, 60, 8, 0.7, 0.05), -44, 0.2); r.bed(streets.city_wash(s), -30)
    for at in (12.0, 47.0): r.one(L.lay(5.2, (0, L.unit(L.band(L.noise(1.1), 220, 2600, 1) * L.ease(1.1, (0, 0), (0.2, 1), (0.9, 0.7), (1.1, 0))), 0.8), (1.0, L.unit(L.strike(0.2, L.plate(190, 0.5, 14, 0.04, 700, 0.5), 5, 0.3)), 0.4), (3.3, L.unit(L.band(L.noise(1.3), 220, 2300, 1) * L.ease(1.3, (0, 0), (0.2, 1), (1.1, 0.6), (1.3, 0))), 0.7), (4.6, L.unit(L.strike(0.2, L.plate(170, 0.5, 14, 0.05, 700, 0.5), 6, 0.3)), 0.6)), at, -29, 0.25, 0.3, "pool"); r.one(shape(np.pad(sum(np.sin(TAU * f * T(1.6)) for f in (523,)) * L.ease(1.6, (0, 0), (0.01, 1), (0.25, 0.1), (1.6, 0)), (0, 100))[None], lp(900))[0], at + 1.9, -43, 0.25, 0.6, "hall")      # and what gets out while they are open
    x = np.zeros(N(5)); t0 = 0.0
    while t0 < 4.6: L.put(x, L.unit(L.strike(0.15, L.loose_modes(600, 3000, 9, 0.02, 0.4), 0.5, 0.5)), t0, U(0.2, 1) * np.sin(np.pi * t0 / 4.8)); t0 += U(0.04, 0.12)
    r.one(L.low(x, 2400, 1), 27.5, -39, 0.35, 0.5, "hall"); [r.one(streets.rope(720), at, -40, -0.6, 0.2, "pool") for at in (6.1, 6.9, 33.0, 34.2, 34.7, 61.5, 63.0)]; r.m.add(L.unit(streets.car_by()) * db(-19), 52.0, 1); return r.render()


def night_fair():
    """Coast Row. Nothing moves but what the wind can move, and it can move most of it."""
    r = Night(78); s = r.sec; gust = L.drift(s, 0.2, 0.05, 1); r.bed(beds.on_ground(s, 800, 0.95, 0.45), -24); r.bed(beds.sea(s), -24, 0.4); r.bed(beds.wind(s, 260, 6, 0.24, 0.16), -25); r.bed(beds.on_canvas(s, 240, 1.0), -28, -0.4, 0.1, "pool"); r.bed(streets.wires(s, (146, 196, 262, 311, 415)), -32)
    axle = L.bar(118, 7, 0.55, 1500, 0.55, 0.05) + L.loose_modes(240, 1500, 10, 0.12, 0.5)
    for at, a, b, d, p, lv in ((3.0, 11, 21, 2.6, 0.3, -30), (13.5, 14, 26, 1.8, 0.45, -34), (24.0, 9, 17, 3.2, 0.25, -29), (38.6, 16, 30, 1.6, 0.5, -34), (49.0, 10, 19, 2.8, 0.35, -30), (64.0, 12, 24, 2.2, 0.3, -32)): r.one(L.low(moan(d, a, b, axle), 2600, 1), at, lv, p, 0.6, "valley")      # the wheel leans on its brake
    for at, p in ((8.5, -0.6), (19.0, -0.5), (20.1, -0.55), (45.0, -0.6), (71.0, -0.45)): r.one(sheet_iron(U(64, 90)), at, U(-37, -32), p, 0.5, "valley")
    r.bed(L.scatter(s, 3.2, beds.bank(lambda: L.unit(L.strike(0.3, L.bar(U(1200, 2100), 4, 0.12, 5000, 0.2), 0.3, 0.4)), 24), beds.soft, lambda: U(-0.2, 0.7), gust ** 2), -41, 0, 0.3, "pool")      # chains on the swing boats
    r.bed((L.ring_noise(s, hump(349, 0.012)) + 0.5 * L.ring_noise(s, hump(1047, 0.012))) * L.drift(s, 0.22, -0.9, 1).clip(0) ** 1.5, -34, -0.3, 0.6, "valley")      # wind across one pipe of the organ
    return r.render()


C_ = lambda make, lufs, about, caption, reverb="mediumRoom", wet=-20, blend=0.03: dict(make=make, lufs=lufs, about=about, caption=caption, zone=dict(reverb=reverb, wet=wet, blend=blend))
BEDS = {
    "night_quay": C_(night_quay, -24, "The quay asleep: rain on water, halyards, hulls, gulls talking in their sleep, a buoy", "[Rain on the harbour. A bell, far out. A gull mutters.]"),
    "night_market": C_(night_market, -24.5, "The market shut: awnings, fans, drips on boxes, somebody stacking crates", "[Rain on awnings. A kitchen fan.]", wet=-10, blend=0.09),
    "night_station": C_(night_station, -25, "The bus station: rain on a glass roof, one bus, an announcement nobody could follow", "[Rain on glass. An announcement echoes, too blurred to follow.]", "largeHall", -8, 0.16),
    "night_hospital": C_(night_hospital, -26, "St Brannoc's: plant on the roof, doors that open for nobody", "[Machinery hums. A pair of doors slides open.]"),
    "night_gardens": C_(night_gardens, -27, "The gardens: everything dripping, a gate, a bough", "[Rain in the trees. Everything drips.]", wet=-26, blend=0.02),
    "night_hill": C_(night_hill, -26, "The hill: gusts, wires, the rail whistling, the city below", "[Wind sings in the wires.]", wet=-30, blend=0.01),
    "night_fair": C_(night_fair, -25, "Coast Row: a big wheel leaning on its brake, canvas, chains, the sea", "[The big wheel creaks in the wind.]", wet=-16, blend=0.05),
}


def bed(name):
    L.seed("city/" + name); b = BEDS[name]; x = L.master_loop(b["make"](), b["lufs"]); n = x.shape[1]; pre = 22050; L.write(L.AUDIO / "city" / f"{name}.m4a", np.concatenate([x[:, -pre:], x, x[:, :pre]], 1), 112)
    return name, dict(file=f"city/{name}.m4a", files=[f"city/{name}.m4a"], kind="bed", gain=0, loop=True, stream=True, near=1.5, about=b["about"], caption=b["caption"], seconds=round(n / SR, 3), start=pre, frames=n)


def umbrella_open(k): return L.lay(0.8, (0, L.unit(L.cloth(0.25, [(0, 0), (0.12, 1), (0.25, 0)], 1.8)), 0.5), (0.18, L.unit(L.band(L.noise(0.14), 180, 2600, 1) * np.exp(-T(0.14) * 40)), 1), (0.2, L.click(0.05, 900, 4200, 8, 0.012), 0.5), (0.22, L.unit(L.strike(0.3, L.bar(1300, 5, 0.08, 5000, 0.3), 0.4, 0.4)), 0.16))
def umbrella_shake(k):
    x = np.zeros(N(1.3))
    for q in range(3 + k): at = 0.05 + q * U(0.2, 0.26); L.put(x, L.unit(L.cloth(0.2, [(0, 0), (0.04, 1), (0.2, 0)], 1.5)), at, 0.8); [L.put(x, L.drop(U(0.7, 1.1)), at + U(0.05, 0.4), U(0.05, 0.3)) for _ in range(14)]
    return x
def shop_bell(k): return L.lay(1.6, (0, L.unit(L.strike(1.4, [(2010 + 60 * k, 0.9, 1), (2022 + 60 * k, 0.8, 0.7), (5400, 0.35, 0.4)], 0.15, 0.2)), 0.8), (0.11, L.unit(L.strike(1.2, [(2010 + 60 * k, 0.8, 1), (5400, 0.3, 0.3)], 0.15, 0.2)), 0.45), (0.27, L.unit(L.strike(1.2, [(2016 + 60 * k, 0.8, 1)], 0.15, 0.2)), 0.2))


def make(asked):
    import fnmatch, multiprocessing as mp
    import foley
    (L.AUDIO / "city").mkdir(exist_ok=True); names = [n for n in [*LINES, "hum_1", "hum_2"] if any(fnmatch.fnmatch(n, a) for a in asked)]; made = {}
    R.heard([p for w, t in SPOKEN for p in sorted(R.TAKES.glob(R.key(w, t) + "_*.wav"))])
    with mp.Pool(12) as pool:
        for n, sec in pool.imap_unordered(line, names):
            group = next((g for g, (head, _) in SETS.items() if n.startswith(head)), "talk_drunk"); text = R.plain(LINES[n][1]) if n in LINES else None
            made["say_" + n] = dict(file=f"city/{n}.m4a", files=[f"city/{n}.m4a"], kind="voice", gain=LOUD[group] + 4, loop=False, stream=False, near=2.5, about=text or "A drunk, humming", seconds=round(max(1.25, sec), 3))
            if group.startswith("react"): made["say_" + n]["caption"] = f"“{text}”"
        made.update(dict(pool.imap_unordered(bed, [n for n in BEDS if any(fnmatch.fnmatch(n, a) for a in asked)])))
    if names:
        for g, (head, about) in SETS.items():
            for sex, label in (("w", "a woman's voice"), ("m", "a man's voice")):
                ids = [n for n in LINES if n.startswith(head) and WHO[LINES[n][0]] == sex] + (["hum_1", "hum_2"] if (g, sex) == ("talk_drunk", "m") else [])
                if ids and all((L.AUDIO / "city" / f"{n}.m4a").exists() for n in ids): made[f"{g}_{sex}"] = dict(file=f"city/{ids[0]}.m4a", files=[f"city/{n}.m4a" for n in ids], kind="voice", gain=LOUD[g] + 4, loop=False, stream=False, near=2.5, about=f"{about}, {label}", seconds=1.5)
    for n, e in ((n, dict(e)) for n, e in list(made.items()) if n in BEDS): made["zone " + n] = dict(bed=n, causes=[], **BEDS[n]["zone"])
    foley.book({n.removeprefix("zone "): e for n, e in made.items() if n.startswith("zone ")}); foley.book({n: e for n, e in made.items() if not n.startswith("zone ")})
    print(len(names), "lines,", sum(n in BEDS for n in made), "beds,", round(sum(f.stat().st_size for f in (L.AUDIO / "city").iterdir()) / 1e6, 1), "MB")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "make"
    if what == "cast": R.cast(ROLES)
    elif what == "record": R.session(SPOKEN)
    else: make(sys.argv[1:] if len(sys.argv) > 1 and what != "make" else sys.argv[2:] or ["*"])
