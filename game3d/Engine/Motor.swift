import Foundation

/// A tired two litre four, worked out while it runs. No recording and no loop: a crank turns, valves open, gas goes down a pipe.
///
/// Every burn is a little different, two of the four cylinders are weak, and the notes of the pipes stay where they are while the speed
/// changes, as they do in a real car (a recording played faster takes them along, which is what sounds like a toy).
/// `run` gives two mono signals: the pipe at the back, and what comes out from under the bonnet. The car's own class places them.
final class Motor {
    /// How one start goes. Made on the game's side, so that it knows when the car may be driven; no two are alike.
    struct Start {
        var ticket = 0                      // a new number begins it
        var tries: (Float, Float) = (0, 0.8), pause: Float = 0      // seconds of turning over, first try and second; the first is 0 when one is enough
        var battery: Float = 1, stiff: Float = 1                     // strength; cold thick oil
        var spits: (Float, Float, Float) = (0.55, 0.7, 9)            // single burns that do not take, seconds into the last try
        var flare: Float = 1450, rich: Float = 1, loose: Float = 1   // the leap, how badly it burns at first, how much rattles
        var bright: Float = 1, growl: Float = 1                      // the sound of the starter itself
        var caught: Float { 0.10 + (tries.0 > 0 ? tries.0 + pause : 0) + tries.1 }
        enum Mood { case warm, cold, sulky }
        static func any(_ m: Mood, ticket: Int) -> Start {
            var s = Start(); s.ticket = ticket
            func u(_ a: Float, _ b: Float) -> Float { .random(in: a...b) }
            switch m {
            case .warm: s.tries = (0, u(0.62, 0.90)); s.battery = u(0.98, 1.06); s.stiff = u(0.92, 1); s.spits = (u(0.36, 0.5), 9, 9); s.flare = u(1380, 1560); s.rich = 0.7; s.loose = 0.7; s.bright = 1.15; s.growl = 0.8
            case .cold: s.tries = (0, u(1.5, 2.1)); s.battery = u(0.84, 0.92); s.stiff = u(1.15, 1.3); s.spits = (u(0.7, 0.9), u(1.05, 1.2), u(1.3, 1.45)); s.flare = u(1300, 1450); s.rich = 1.3; s.loose = 1; s.bright = 0.8; s.growl = 1.35
            case .sulky: s.tries = (u(1.1, 1.4), u(1.2, 1.7)); s.pause = u(0.45, 0.7); s.battery = u(0.86, 0.94); s.stiff = 1.1; s.spits = (u(0.3, 0.45), u(0.65, 0.8), u(0.95, 1.1)); s.flare = u(1250, 1600); s.rich = 1.8; s.loose = 1.7; s.bright = 1; s.growl = 1.1
            }
            return s
        }
    }
    /// What it is asked for. Set before `run`; it glides there.
    struct Aim {
        var rpm: Float = 820
        var pull: Float = 0          // 0 foot off, 1 foot on the floor
        var fire: Float = 1          // 0: turned over, or running down, without burning anything
        var start = Start()          // see there; it takes the crank until the engine has settled
        var harm: Float = 0          // 0 whole, 1 a cylinder is out, the pipe has come off and something is loose
    }
    var aim = Aim()
    /// How loud each part is.
    struct Mix { var pipe: Float = 2.6, rush: Float = 0.7, blown: Float = 1.6, box: Float = 1.4, air: Float = 0.45, iron: Float = 0.0065, cover: Float = 0.09, fan: Float = 2, belt: Float = 2 }
    var mix = Mix()

    private static let sr: Float = 44100
    private var dice = Chance(4711)
    private(set) var pull: Float = 0
    /// From the key until it has settled.
    var gettingGoing: Bool { turn != .none || since < 0.9 }
    private var rpm: Float = 820, fire: Float = 0, harm: Float = 0, cold: Float = 0
    private var hunt = Drift(0.9), hunt2 = Drift(0.23), breathe = Drift(3.1), sag: Float = 0

    // The crank: one cycle is two turns.
    private var phase = 0.0
    private struct Pot {
        var out: Float = -1, a: Float = 0, rise: Float = 0.001, push: Float = 0.01        // seconds since the valve opened
        var strong: Float = 1, late: Float = 0, walk: Float = 1
        var hit: Float = -1, hitA: Float = 0, wide: Float = 0.0006
    }
    private var pots: (Pot, Pot, Pot, Pot) = (Pot(), Pot(), Pot(), Pot())
    // Pipes, forward and back.
    private var go: [Late], back: [Late]
    private var down: (Late, Late), one: (Late, Late), mid: (Late, Late), two: (Late, Late), tail: (Late, Late)
    private var soak: (Float, Float, Float, Float, Float, Float) = (0, 0, 0, 0, 0, 0), lip: Float = 0, mouth: Float = 0, wall: (Float, Float, Float, Float) = (0, 0, 0, 0)
    private static let runners: [Int] = [33, 26, 28, 37]
    private var skin = Two.band(620, 0.45), hiss = Two.band(1900, 0.5), tear = Two.high(900), steam: Float = 0, chuff = Two.band(2600, 0.6)
    // In front.
    private var airbox = (Two.band(118, 2.2), Two.band(262, 3.4), Two.band(545, 3), Two.band(1150, 3.2)), suck: Float = 0, roar = Two.band(1050, 0.55)
    private let iron = Ringing([(212, 0.030, 0.5), (388, 0.030, 0.9), (517, 0.026, 0.8), (731, 0.024, 1), (946, 0.021, 0.9), (1180, 0.018, 0.9), (1420, 0.017, 0.7), (1764, 0.014, 0.7), (2130, 0.012, 0.6), (2680, 0.010, 0.5), (3260, 0.008, 0.4)])
    private let cover = Ringing([(1370, 0.012, 0.6), (1890, 0.011, 1), (2440, 0.010, 0.9), (3170, 0.009, 1), (3980, 0.007, 0.8), (4830, 0.006, 0.7), (6240, 0.005, 0.5)])
    private var fanAir = Two.band(420, 0.7), loose = Two.band(3300, 2.5), belt: Float = 0
    private var tickAt: Float = 0
    // The starter: a motor on a tired battery, a small wheel with nine teeth on a big one with 132, and a crank that pushes back at every compression.
    private enum Turn { case none, key, turning, resting, free }
    private var turn = Turn.none, turnT: Float = 0, total: Float = 0, second = false, seen = 0, plan = Start()
    private var crankR: Float = 0, volts: Float = 0, tooth: Float = 0, toothAt: Float = 1, toothN = 0, toothHit: Float = -1, toothA: Float = 0, spin: Float = 0, bars: Float = 0, thrown: Float = 0
    private var since: Float = 99, spat = 0, kick: Float = 0, knock: Float = -1, knockA: Float = 0, trimHit: Float = 0, rattle: Float = 0, squeal: Float = 0, squealP: Float = 0
    private static let worn: [Float] = [1, 0.62, 1.25, 0.8, 0.95, 1.5, 0.7, 1.1, 0.55], squeeze: [Float] = [1, 1.13, 0.68, 0.90]
    private let bell = Ringing([(286, 0.030, 0.7), (433, 0.028, 0.9), (612, 0.026, 1), (838, 0.022, 1), (1075, 0.020, 1), (1390, 0.017, 0.9), (1730, 0.015, 0.9), (2210, 0.012, 0.8), (2790, 0.010, 0.75), (3480, 0.008, 0.6), (4370, 0.007, 0.5), (5600, 0.005, 0.35)])
    private let latch = Ringing([(168, 0.07, 1), (342, 0.05, 1), (561, 0.045, 0.9), (905, 0.035, 0.7), (1480, 0.025, 0.6), (2350, 0.016, 0.5), (3900, 0.010, 0.35)])
    private let trim = Ringing([(640, 0.030, 0.7), (1120, 0.028, 1), (1610, 0.022, 0.9), (2380, 0.018, 0.8), (3520, 0.012, 0.6), (5100, 0.008, 0.4)])
    private let shell = Ringing([(34, 0.22, 1), (52, 0.18, 0.8), (83, 0.12, 0.6), (131, 0.09, 0.45), (207, 0.07, 0.35)])
    private var brush = Two.band(2500, 0.55), scrub = Two.band(900, 0.5), beltBand = Two.band(2150, 6), moan = Two.band(330, 1.2), whine = Two.band(640, 1.6)

    init() {
        go = Self.runners.map { Late($0 + 2) }; back = Self.runners.map { Late($0 + 2) }
        down = (Late(230), Late(230)); one = (Late(60), Late(60)); mid = (Late(110), Late(110)); two = (Late(40), Late(40)); tail = (Late(120), Late(120))
        pots.0.strong = 1.0; pots.1.strong = 0.94; pots.2.strong = 1.05; pots.3.strong = 0.84
        pots.1.late = 0.0050; pots.2.late = -0.0040; pots.3.late = 0.0085
    }
    deinit { (go + back).forEach { $0.free() }; for p in [down, one, mid, two, tail] { p.0.free(); p.1.free() }; iron.free(); cover.free(); bell.free(); latch.free(); trim.free(); shell.free() }

    /// Set it silently to a speed, so that nothing swoops.
    func jump() { rpm = aim.rpm; pull = aim.pull; fire = aim.fire; harm = aim.harm }

    private struct Now { var rps: Float = 14, load: Float = 0, fire: Float = 0, harm: Float = 0, raw: Float = 0 }

    /// One cylinder: what leaves its valve, and what it does to the iron.
    @inline(__always) private func pot(_ p: inout Pot, _ k: Int, _ order: Float, _ before: Float, _ step: Float, _ now: Now, _ gulp: inout Float, _ hit: inout Float, _ tick: inout Float) -> Float {
        let dt = 1 / Self.sr
        // Where this one is in its own cycle, 0 at the burn.
        var mine = before - order - p.late; if mine < 0 { mine += 1 }
        let next = mine + step
        if next >= 1 {      // it burns
            let weak = 1 - now.load
            p.walk = 0.7 * p.walk + 0.3 + 0.055 * dice.both() * (1 + weak)
            var a = p.walk * p.strong * (1 + (0.06 + 0.16 * weak) * dice.both())
            if dice.unit() < 0.035 * weak * (now.rps < 20 ? 1 : 0.25) { a *= dice.from(0.15, 0.5) }
            if k == 3, now.harm > 0.3, dice.unit() < now.harm { a *= 0.08 }
            if now.raw > 0.02 { a *= 1 + now.raw * 0.75 * dice.both(); if dice.unit() < 0.30 * now.raw { a *= 0.12 }; }
            p.a = max(0.04, a) * (0.27 + 0.73 * now.load) * now.fire + 0.10 * (1 - now.fire)
            p.hit = (next - 1) / step * dt; p.hitA = (0.22 + 0.78 * now.load) * a * now.fire + 0.10 * (1 - now.fire); p.wide = 0.00085 - 0.00035 * now.load
        }
        let open: Float = 0.1805
        if mine < open, next >= open {
            p.out = (next - open) / step * dt
            p.rise = min(0.0026, max(0.00026, (0.036 - 0.015 * now.load) / now.rps)); p.push = 0.5 / now.rps
        }
        for where_: Float in [0.33, 0.86] where mine < where_ && next >= where_ {
            tick += (k == 2 && where_ < 0.5 ? 1.9 : dice.from(0.45, 1.1)) * (0.7 + 0.02 * now.rps)     // one loose tappet, always the same
        }
        // Breathing in, half a cycle after the burn.
        if next > 0.5, next < 0.80 { let u = sin(.pi * (next - 0.5) / 0.30); gulp += u * sqrt(u) * (0.28 + 0.72 * now.load) * (0.75 + 0.25 * p.strong) }
        if p.hit >= 0 {
            if p.hit < p.wide { let s = sin(.pi * p.hit / p.wide); hit += p.hitA * s * s }
            p.hit = p.hit > p.wide ? -1 : p.hit + dt
        }
        guard p.out >= 0 else { return 0 }
        let t = p.out, x = t / p.rise, u = min(1, t / p.push)
        p.out = t > p.push * 1.05 ? -1 : t + dt
        let blow = x < 14 ? x * exp(1.25 * (1 - x)) * (0.75 + 0.25 * min(x, 1)) : 0, s = sin(.pi * u)
        return p.a * (blow + (0.20 + 0.10 * (1 - now.load)) * s * s)
    }

    func run(_ pipe: UnsafeMutablePointer<Float>, _ bonnet: UnsafeMutablePointer<Float>, _ n: Int) {
        let sr = Self.sr, chunk = Float(n) / sr
        // The foot goes down at once; the air behind it does not.
        pull += (aim.pull - pull) * (1 - exp(-chunk / (aim.pull > pull ? 0.045 : 0.09)))
        fire += (aim.fire - fire) * (1 - exp(-chunk / 0.03)); harm += (aim.harm - harm) * (1 - exp(-chunk / 0.3))
        // Left alone it hunts: slow, then it catches itself.
        let idle = max(0, 1 - max(0, aim.rpm - 900) / 500) * (1 - pull) * fire
        let wander = idle * (14 * hunt.go(chunk, &dice) + 9 * hunt2.go(chunk, &dice)) + 0.0022 * aim.rpm * breathe.go(chunk, &dice)
        let goal = max(20, aim.rpm + wander), from = rpm
        rpm += (goal - rpm) * (1 - exp(-chunk / 0.028))
        let load0 = pull, quick = rpm / 2500, bend = 5.5 * load0
        let fanLoud = 0.05 * min(1.3, max(0.3, quick)), leak = 0.34 + 0.5 * harm
        if aim.start.ticket != seen { seen = aim.start.ticket; plan = aim.start; turn = .key; turnT = 0; total = 0; second = false; since = 99; spat = 0; knock = 0; knockA = 0.35; crankR = 0; volts = 0.55; phase = Double(dice.unit()); rattle = 0 }
        let took = since < 2.2, raw = took ? plan.rich * exp(-since / 0.75) : 0
        let mix = mix
        var pots = pots, soak = soak, wall = wall
        for i in 0..<n {
            let r = from + (rpm - from) * Float(i) / Float(n)
            // Between one burn and the next the crank slows down and is kicked on again; at idle one can hear it.
            let beat = Float(phase) * 4 * 2 * .pi
            var speed = r * (1 - 0.055 * (1 - min(1, r / 2600)) * cos(beat - 0.6)), burn = fire, load0 = load0, extra: Float = 0
            if turn != .none || took {
                extra = 0.34 * starting(&speed, &burn, &load0)
            }
            let step = speed / 120 / sr, before = Float(phase)
            phase += Double(step); if phase >= 1 { phase -= 1 }
            let now = Now(rps: max(1.2, speed / 60), load: load0, fire: burn, harm: harm, raw: raw)
            var gulp: Float = 0, hit: Float = 0, tick: Float = 0
            let g = (pot(&pots.0, 0, 0, before, step, now, &gulp, &hit, &tick), pot(&pots.2, 2, 0.25, before, step, now, &gulp, &hit, &tick),
                     pot(&pots.3, 3, 0.5, before, step, now, &gulp, &hit, &tick), pot(&pots.1, 1, 0.75, before, step, now, &gulp, &hit, &tick))

            // Four short pipes into one. What comes back finds a shut valve and turns round again.
            let r0 = go[0].at(33), r1 = go[1].at(26), r2 = go[2].at(28), r3 = go[3].at(37), d = down.1.at(197)
            let p = (2 * (r0 + r1 + r2 + r3) + 2 * 1.7 * d) / 5.7
            let b0 = back[0].at(33), b1 = back[1].at(26), b2 = back[2].at(28), b3 = back[3].at(37)
            go[0].put(0.80 * g.0 + 0.66 * b0); go[1].put(0.80 * g.3 + 0.66 * b1); go[2].put(0.80 * g.1 + 0.66 * b2); go[3].put(0.80 * g.2 + 0.66 * b3)
            wall.0 += (p - r0 - wall.0) * 0.72; back[0].put(wall.0); wall.1 += (p - r1 - wall.1) * 0.72; back[1].put(wall.1)
            wall.2 += (p - r2 - wall.2) * 0.72; back[2].put(wall.2); wall.3 += (p - r3 - wall.3) * 0.72; back[3].put(wall.3)
            // A strong wave catches up with itself on the way and gets an edge. That is the bark of a foot on the floor.
            down.0.put(p - d + pops())
            let trial = down.0.at(197), x1 = down.0.at(max(188, min(208, 197 - bend * trial)))
            // First box: a wide place full of wool.
            let k1: Float = -0.56, back1 = one.1.at(47)
            soak.0 += (x1 - soak.0) * 0.55
            down.1.put(0.90 * (k1 * soak.0 + (1 - k1) * back1) * 0.9)
            one.0.put((1 + k1) * x1 - k1 * back1)
            soak.1 += (one.0.at(47) - soak.1) * 0.22
            let y1 = 0.86 * soak.1, back2 = mid.1.at(92)
            one.1.put(0.80 * (-k1 * y1 + (1 + k1) * back2))
            mid.0.put((1 - k1) * y1 + k1 * back2)
            soak.2 += (mid.0.at(92) - soak.2) * 0.6
            // Second box.
            let k2: Float = -0.47, back3 = two.1.at(29), x2 = soak.2
            mid.1.put(0.85 * (k2 * x2 + (1 - k2) * back3))
            two.0.put((1 + k2) * x2 - k2 * back3)
            soak.3 += (two.0.at(29) - soak.3) * 0.34
            let y2 = 0.9 * soak.3, back4 = tail.1.at(108)
            two.1.put(0.82 * (-k2 * y2 + (1 + k2) * back4))
            tail.0.put((1 - k2) * y2 + k2 * back4)
            let e = tail.0.at(108)
            lip += (e - lip) * 0.42
            tail.1.put(-0.80 * lip)
            // The end of the pipe: a small hole speaks poorly down low.
            let flow = e + 0.80 * lip * 0.4
            mouth += (flow - mouth) * 0.075
            let gas = max(0, flow + 0.10), noise = dice.both()
            let rush = hiss.run(noise) * gas * sqrt(gas) * (0.55 + 0.45 * load0)
            // The gasket that blows at one runner, and the thin skin of the boxes.
            steam += (g.1 - steam) * 0.3
            let blown = tear.run(steam) * 0.11 + chuff.run(dice.both()) * max(0, steam) * 0.20
            pipe[i] = mix.pipe * ((flow - 0.80 * mouth) + leak * skin.run(x1)) + mix.rush * rush * 0.62 + mix.blown * blown * (0.6 + 1.6 * harm)

            // Under the bonnet.
            let dg = (gulp - suck) * 30; suck = gulp
            let box = airbox.0.run(dg) * 1.5 + airbox.1.run(dg) * 0.95 + airbox.2.run(dg) * 0.5 + airbox.3.run(dg) * 0.35
            let air = roar.run(dice.both()) * gulp * sqrt(gulp) * (0.10 + 0.62 * load0) * min(1.5, 0.55 + 0.45 * quick)
            let turn = Float(phase) * 2 * .pi
            let vane = 1 + 0.5 * sin(turn * 13) + 0.2 * sin(turn * 26 + 1)
            let fan = fanAir.run(dice.both()) * vane * fanLoud
            belt += (sin(turn * 38 + 0.7 * sin(turn * 2)) - belt) * 0.5
            var o = mix.box * box * 0.30 + mix.air * air * 0.55 + mix.iron * iron.run(hit) * (0.42 + 0.20 * harm) + mix.cover * cover.run(tick) * 0.10 + mix.fan * fan + mix.belt * belt * 0.0035 * min(1.4, quick)
            if harm > 0.2 {     // a shield that has lost a bolt answers one beat in the cycle
                tickAt = tickAt * 0.996 + hit * 0.02
                o += loose.run(dice.both()) * tickAt * harm * 2.2
            }
            o += extra
            bonnet[i] = o
        }
        self.pots = pots; self.soak = soak; self.wall = wall
    }

    /// One sample of getting it going. Takes the crank over, says what burns, and gives the noise of it.
    private func starting(_ speed: inout Float, _ burn: inout Float, _ load: inout Float) -> Float {
        let dt = 1 / Self.sr
        var out: Float = 0, strike: Float = 0
        turnT += dt; total += dt; since += dt
        let four = Float(phase) * 4, k = min(3, Int(four)), x = four - Float(k)
        let long = second || plan.tries.0 == 0 ? plan.tries.1 : plan.tries.0, last = second || plan.tries.0 == 0
        switch turn {
        case .none: break
        case .key:      // the contacts, then the solenoid throws the small wheel in
            speed = 0; burn = 0
            if turnT > 0.075, knock < 0 || knock > 0.05 { knock = 0; knockA = 1.8 }
            if turnT > 0.10 { turn = .turning; turnT = 0; spat = 0 }
        case .turning:
            // The battery sags under the first turns, then gets a grip.
            let strong = plan.battery * (1 - 0.018 * turnT)
            volts += (strong - volts) * dt / 0.11
            let last3 = k == 0 ? 3 : k - 1
            let push = Self.squeeze[k] * x * x * (x < 0.93 ? 1 : (1 - x) / 0.07), back = x < 0.32 ? 0.50 * Self.squeeze[last3] * (1 - x / 0.32) : 0
            let torque = push - back
            crankR += dt * ((480 * volts - crankR) / 0.11 - 3000 * plan.stiff * torque - 430 * plan.stiff + kick)
            kick *= 0.9992; crankR = max(18, crankR)
            speed = crankR; burn = 0
            if last || spat < 2 {
                let at = [plan.spits.0, plan.spits.1, plan.spits.2]
                if spat < 3, turnT > at[spat], turnT < long - 0.05 { burn = 0.75; load = 0.55; if turnT > at[spat] + 0.075 { spat += 1; kick = 2600 } }
            }
            // Tooth on tooth. Every one is worn its own way.
            tooth += crankR / 60 * 132 * dt
            if tooth >= toothAt {
                tooth -= 1; toothAt = 1 + 0.13 * dice.both(); toothN = (toothN + 1) % 1188
                let hard = 0.42 + 0.75 * max(0, torque) + 0.25 * abs(torque), patch = 1 + 0.45 * sin(Float(toothN % 132) / 132 * 2 * .pi) + 0.2 * sin(Float(toothN % 132) / 132 * 6 * .pi + 1)
                toothHit = 0; toothA = hard * patch * Self.worn[toothN % 9] * (0.35 + 1.3 * dice.unit())
            }
            if toothHit >= 0 { let u = toothHit / 0.00055; if u < 1 { strike = toothA * sin(.pi * u) * sin(.pi * u); toothHit += dt } else { toothHit = -1 } }
            spin = crankR * 14.7
            let heavy = 0.5 + 0.8 * max(0, torque)
            out += plan.growl * 0.075 * whine.run(strike * 1.4 + dice.both() * 0.5) * heavy + plan.growl * 0.030 * moan.run(dice.both() * 1.5 + strike) * heavy
            rattle = max(rattle, 0.55 * plan.loose * heavy)
            if turnT > long {
                knock = 0; knockA = 0.55
                if last { turn = .free; since = 0; thrown = 1; spin *= 1.55 } else { turn = .resting; thrown = 0.8 }
                turnT = 0
            }
        case .resting:
            crankR = max(0, crankR - dt * 520); speed = crankR; burn = 0
            if turnT > plan.pause { second = true; turn = .key; turnT = 0; volts = 0.6 }
        case .free: break
        }
        // Thrown out: the little motor runs up with nothing to turn, and dies away.
        if thrown > 0.002 { thrown *= 1 - dt / 0.17; spin *= 1 - dt / 0.30 } else if turn == .free { turn = .none; thrown = 0 }
        let turning = turn == .turning
        if turning || thrown > 0.002 {
            bars += spin / 60 * 29 * dt; if bars > 1 { bars -= 1 }
            let arc = abs(sin(bars * .pi)), a: Float = turning ? 1 : thrown * 0.8
            let n = dice.both()
            out += a * plan.bright * (0.060 * brush.run(n * (0.35 + 0.9 * arc)) + 0.050 * scrub.run(n * arc))
            if !turning { strike += thrown * 0.20 * (arc > 0.96 ? dice.from(0.3, 1) : 0) }
        }
        out += bell.run(strike * (0.30 + 1.25 * dice.both())) * 0.034 * plan.bright
        // It has taken: it leaps, burns badly, comes down past its idle and finds it again.
        if since < 2.2 {
            let up = min(1, since / 0.24), leap = 230 + (plan.flare - 230) * up * up * (3 - 2 * up)
            let down = since > 0.30 ? exp(-(since - 0.30) / 0.42) : 1, dip = -75 * exp(-pow((since - 1.45) / 0.22, 2)), high = 90 * max(0, 1 - since / 2.2)
            let want = since < 0.30 ? leap : aim.rpm + high + dip + (plan.flare - aim.rpm - high) * down
            speed = max(want * (1 - 0.05 * plan.rich * exp(-since / 0.6) * cos(four * 2 * .pi)), aim.pull > 0.08 && since > 0.3 ? speed : 0)
            if since < 0.30 || speed == want { rpm = speed }
            burn = 1; load = max(load, 0.95 * exp(-max(0, since - 0.32) / 0.26)); burn = 1 + 1.0 * exp(-max(0, since - 0.35) / 0.35)
            rattle = max(rattle, plan.loose * exp(-since / 0.45))
            squeal = max(0, plan.loose - 0.6) * exp(-pow((since - 0.20) / 0.10, 2)) * 0.6
            if squeal > 0.003 { squealP += (1850 + 420 * min(1, since / 0.3)) * dt; if squealP > 1 { squealP -= 1 }; out += squeal * 0.030 * (sin(squealP * 2 * .pi + 1.4 * sin(squealP * 4 * .pi)) + beltBand.run(dice.both()) * 2) }
        }
        // What shakes, and what is loose on it.
        rattle *= 1 - dt / 0.35
        if rattle > 0.01, dice.unit() < rattle * rattle * 120 * dt * (0.3 + 1.4 * abs(cos(four * .pi))) { trimHit = rattle * dice.from(0.15, 1) * dice.unit() }
        out += trim.run(trimHit) * 0.050; trimHit *= 0.86
        var clack: Float = 0
        if knock >= 0 { if knock < 0.0011 { clack = knockA * sin(.pi * knock / 0.0011) }; knock += dt; if knock > 0.2 { knock = -1 } }
        out += latch.run(clack * (1 + 0.6 * dice.both())) * 0.050
        out += shell.run((turning ? x * x * x * 0.004 : 0) + clack * 0.15) * 0.10
        return out * 0.72
    }

    // Fuel that finds the pipe hot when the foot comes off.
    private var heat: Float = 0, bang: Float = -1, bangA: Float = 0, bangWait: Float = 0.3
    @inline(__always) private func pops() -> Float {
        let dt = 1 / Self.sr
        if pull > 0.35 { heat = min(1, heat + dt * 1.1) } else { heat = max(0, heat - dt * 0.5) }
        if rpm > 1900, pull < 0.10, heat > 0.02 {
            bangWait -= dt
            if bangWait < 0 { bangWait = dice.wait(1.5 + 8 * heat); bang = 0; let u = dice.unit(); bangA = heat * (0.12 + 0.75 * u * u * u) }
        }
        guard bang >= 0 else { return 0 }
        let x = bang / 0.00045; bang = x > 12 ? -1 : bang + dt
        return bangA * x * exp(1 - x)
    }
}
