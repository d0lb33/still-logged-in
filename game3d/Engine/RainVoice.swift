import Foundation

/// Rain as it falls: drop by drop near the ear, one wide wash further off. No recording and no loop.
///
/// A drop has a size, a place and a thing it lands on. Sizes follow the rain: drizzle is all small ones, a downpour has big ones among them.
/// Loudness falls with distance, so a few near ones stand out and the thousands behind them run together, which is what rain is.
final class RainVoice {
    enum Kind: Int, CaseIterable { case film, puddle, water, leaves, canvas, tin, umbrella, roof, glass, gulp }
    struct Aim {
        var rain: Float = 1, drop: Float = 1, gust: Float = 0          // as in Weather
        /// What lies on the ground round the ear, together about 1: wet stone, puddles, open water, leaves, iron.
        var film: Float = 0.88, puddle: Float = 0.12, water: Float = 0, leaves: Float = 0, tin: Float = 0
        /// What is over the ear, 0...1 each.
        var umbrella: Float = 0, awning: Float = 0, car: Float = 0
        /// 0 out in it, 1 under something wide: nothing falls close by, the rain is all round but not here.
        var cover: Float = 0
        /// 0 nothing between, 1 shut windows and doors. `open` is the way to the gap, when there is one, in the world's radians clockwise from +Y.
        var shut: Float = 0, open: Float = 0, narrow: Float = 0
        var run: Float = 0.25                                           // water in pipes and gutters
        var speed: Float = 0                                            // the car's, for the windscreen
        var yaw: Float = 0
        var level: Float = 1
    }
    var aim = Aim()
    /// Near drops a second at the most. 900 for a cool phone, 400, 150.
    var most: Float = 900

    private static let sr: Float = 44100, sizes = 3, takes = 18, pool = 320, block = 32
    private struct Grain { var p: UnsafeMutablePointer<Int16>, n: Int }
    private var grains: [Grain] = []
    private struct Heard { var p: UnsafeMutablePointer<Int16>?, n: Float = 0, at: Float = 0, step: Float = 1, g: Float = 0, right = false, far = false }
    private let heard = UnsafeMutablePointer<Heard>.allocate(capacity: pool)
    private var busy = 0
    private var dice = Chance(1977), now = Aim(), wait: Float = 0, gulpWait: Float = 0
    private struct Drip { var az: Float, r: Float, every: Float, next: Float, kind: Kind, size: Float }
    private var drips: [Drip] = []
    private let out = (UnsafeMutablePointer<Float>.allocate(capacity: block), UnsafeMutablePointer<Float>.allocate(capacity: block)), near = (UnsafeMutablePointer<Float>.allocate(capacity: block), UnsafeMutablePointer<Float>.allocate(capacity: block))
    private struct Side {
        var low = Two.band(330, 0.45), mid = Two.band(1500, 0.42), high = Two.band(5200, 0.42), top = Two.high(120)
        var a = Drift(0.35), b = Drift(0.8), c = Drift(1.9), g: (Float, Float, Float) = (0, 0, 0), wall = Two.low(18000), wall2 = Two.low(18000)
        var pipe = (Two.band(196, 7), Two.band(388, 7), Two.band(577, 6), Two.band(966, 5)), rush = Drift(0.12), rushG: Float = 0, drum = (Two.band(300, 0.7), Two.band(980, 0.7))
    }
    private var middle = (Centre(), Centre())
    private var sides = (Side(), Side()), swell = Drift(4.5), cut: Float = 18000, echo = (Late(3200), Late(3200)), dull = (Float(0), Float(0))

    init() {
        heard.initialize(repeating: Heard(), count: Self.pool)
        var d = Chance(20261223)
        for k in Kind.allCases { for s in 0..<Self.sizes { for _ in 0..<Self.takes { grains.append(Self.keep(Self.make(k, s, &d))) } } }
        // Places that drip whether anybody looks or not: a sill, a wire, the end of an awning. Each has its own beat.
        for i in 0..<6 { drips.append(Drip(az: d.from(0, 6.28), r: d.from(1.3, 5), every: [0.42, 0.67, 1.13, 1.71, 2.3, 0.88][i], next: d.unit(), kind: i == 3 ? .tin : i % 2 == 0 ? .puddle : .film, size: d.from(3.4, 4.6))) }
    }
    deinit { grains.forEach { $0.p.deallocate() }; heard.deallocate(); echo.0.free(); echo.1.free(); for p in [out.0, out.1, near.0, near.1] { p.deallocate() } }

    // MARK: One drop, worked out before anything plays

    private static func keep(_ x: [Float]) -> Grain {
        let top = max(1e-6, x.map(abs).max()!), p = UnsafeMutablePointer<Int16>.allocate(capacity: x.count + 2)
        for i in x.indices { p[i] = Int16(x[i] / top * 32000) }
        p[x.count] = 0; p[x.count + 1] = 0
        return Grain(p: p, n: x.count)
    }
    private static func make(_ k: Kind, _ size: Int, _ d: inout Chance) -> [Float] {
        let big = Float(size) / 2                                   // 0 small, 1 large
        func count(_ s: Float) -> Int { Int(s * sr) }
        func burst(_ x: inout [Float], _ at: Float, _ lo: Float, _ hi: Float, _ tau: Float, _ g: Float, _ rise: Float = 0.00006) {
            var a = Two.high(lo), b = Two.low(hi), t: Float = 0, i = count(at)
            while i < x.count, t < tau * 8 { x[i] += g * b.run(a.run(d.both())) * exp(-t / tau) * (1 - exp(-t / rise)); t += 1 / sr; i += 1 }
        }
        /// A bubble shut in by the water, which is the plink of a drop.
        func bubble(_ x: inout [Float], _ at: Float, _ f: Float, _ damp: Float, _ rise: Float, _ g: Float) {
            let tau = 1 / (.pi * f * damp); var t: Float = 0, p: Float = 0, i = count(at)
            while i < x.count, t < tau * 7 { p += f * (1 + rise * min(1.5, t / tau)) / sr; x[i] += g * sin(p * 2 * .pi) * exp(-t / tau) * (1 - exp(-t * 3500)); t += 1 / sr; i += 1 }
        }
        func ring(_ x: inout [Float], _ notes: [(Float, Float, Float)], _ width: Float, _ g: Float) {
            let r = Ringing(notes); defer { r.free() }
            let w = max(3, Int(width * sr))
            for i in x.indices { let s = i < w ? sin(.pi * Float(i) / Float(w)) : 0; x[i] += g * r.run(s * s * (1 + 0.5 * d.both())) / Float(w) * 8 }
        }
        var x: [Float]
        switch k {
        case .film:      // a hard thing under a skin of water: a tick, then the crown comes down in crumbs
            x = [Float](repeating: 0, count: count(0.016 + 0.030 * big))
            burst(&x, 0, 2600 - 1700 * big, d.from(8500, 12500) - 4200 * big, d.from(0.0004, 0.0009) * (1 + 2.2 * big), 1)
            if big > 0.4 { burst(&x, 0, 420, 1500, 0.0022, 0.8 * big, 0.0003) }
            for _ in 0..<Int(d.from(2, 5) + 9 * big) { burst(&x, 0.0025 + 0.030 * big * d.unit() + 0.006 * d.unit(), 4200, 11000, d.from(0.00015, 0.0005), d.from(0.03, 0.22)) }
            if d.unit() < 0.18 { bubble(&x, d.from(0.002, 0.007), d.from(2200, 6500) * (1 - 0.5 * big), 0.10, 0.1, 0.35) }
        case .puddle, .water:
            x = [Float](repeating: 0, count: count(0.022 + 0.045 * big))
            if k == .puddle { burst(&x, 0, 1500, 7500, 0.0007 + 0.0012 * big, 0.55) } else { burst(&x, 0, 2200, 6000, 0.0010, 0.25) }
            let f = big < 0.3 ? d.from(4200, 9500) : big < 0.8 ? d.from(1900, 5600) : d.from(780, 2700)
            bubble(&x, d.from(0.001, 0.004 + 0.010 * big), f, d.from(0.035, 0.085), d.from(0.02, 0.22), d.from(0.5, 1.1))
            if d.unit() < 0.35 + 0.4 * big { bubble(&x, d.from(0.004, 0.012 + 0.018 * big), f * d.from(1.2, 2.2), 0.07, 0.1, d.from(0.12, 0.5)) }
        case .leaves:
            x = [Float](repeating: 0, count: count(0.035 + 0.030 * big))
            burst(&x, 0, 260, d.from(1700, 4200) - 700 * big, d.from(0.0022, 0.0055), 1, 0.0005)
            ring(&x, [(d.from(230, 520), 0.030, 0.6), (d.from(600, 1300), 0.018, 0.4)], 0.0016, 0.35 + 0.5 * big)
            if d.unit() < 0.5 { burst(&x, d.from(0.008, 0.02), 900, 3800, 0.002, d.from(0.1, 0.35), 0.0004) }      // it springs back
        case .canvas:
            x = [Float](repeating: 0, count: count(0.09))
            let f = d.from(120, 250)
            ring(&x, [(f, 0.075, 1), (f * 1.59, 0.06, 0.8), (f * 2.14, 0.05, 0.7), (f * 2.65, 0.042, 0.55), (f * 3.6, 0.032, 0.45), (f * 4.9, 0.024, 0.35)], 0.0011 + 0.0012 * big, 1)
            burst(&x, 0, 700, 4200, 0.0020, 0.40 - 0.15 * big, 0.0002)
        case .umbrella:
            x = [Float](repeating: 0, count: count(0.05))
            let f = d.from(270, 520)
            ring(&x, [(f, 0.030, 1), (f * 1.6, 0.024, 0.9), (f * 2.2, 0.02, 0.7), (f * 3.1, 0.015, 0.6), (f * 4.4, 0.011, 0.4)], 0.0006 + 0.0007 * big, 0.9)
            burst(&x, 0, 1100, 6500, 0.0013, 0.55, 0.0001)
        case .tin:
            x = [Float](repeating: 0, count: count(0.16))
            ring(&x, (0..<14).map { i in let f = 230 * pow(1.23, Float(i)) * d.from(0.93, 1.07); return (f, 0.16 / (1 + f / 1500), d.from(0.3, 1)) }, 0.0003 + 0.0005 * big, 1)
            burst(&x, 0, 1800, 8000, 0.0006, 0.35)
        case .roof:       // pressed steel with a lining under it, half a metre over the head
            x = [Float](repeating: 0, count: count(0.075))
            ring(&x, (0..<12).map { i in let f = 165 * pow(1.24, Float(i)) * d.from(0.92, 1.08); return (f, 0.085 / (1 + f / 900), d.from(0.35, 1) * min(1, pow(f / 420, 1.2)) / (1 + f / 4200)) }, 0.0003 + 0.0004 * big, 1)
            burst(&x, 0, 900, 5200, 0.0008, 0.30 + 0.35 * big, 0.0001)
        case .glass:
            x = [Float](repeating: 0, count: count(0.030))
            ring(&x, (0..<9).map { i in let f = 760 * pow(1.27, Float(i)) * d.from(0.93, 1.07); return (f, 0.026 / (1 + f / 4500), d.from(0.35, 1)) }, 0.0003 + 0.0003 * big, 0.8)
            burst(&x, 0, 2200, 8000, 0.0006, 0.4)
        case .gulp:       // a pipe swallowing
            x = [Float](repeating: 0, count: count(0.13))
            bubble(&x, 0, exp(d.from(log(230), log(1300))) * (1.3 - 0.5 * big), d.from(0.03, 0.07), d.from(0.05, 0.45), 1)
        }
        let n = x.count, tail = min(n / 3, 260)
        for i in 0..<tail { x[n - 1 - i] *= Float(i) / Float(tail) }
        return x
    }

    // MARK: Playing

    /// One drop. az in the world, metres along and up, size in millimetres.
    private func fall(_ k: Kind, _ az: Float, _ r: Float, _ h: Float, _ mm: Float, _ g: Float, _ at: Float, far: Bool) {
        guard busy + 2 <= Self.pool else { return }
        let size = mm < 1.35 ? 0 : mm < 2.7 ? 1 : 2, e = grains[(k.rawValue * Self.sizes + size) * Self.takes + Int(dice.unit() * Float(Self.takes) * 0.9999)]
        let away = sqrt(r * r + h * h), side = away > 0.05 ? sin(az - now.yaw) * r / away : 0, back: Float = cos(az - now.yaw) < 0 ? 0.88 : 1
        let loud = g / max(0.3, away) * back, x = (side * 0.72 + 1) * .pi / 4, step = dice.from(0.88, 1.14)
        // It reaches the far ear up to 0.6 ms later.
        heard[busy] = Heard(p: e.p, n: Float(e.n - 1), at: -at - max(0, side) * 26, step: step, g: loud * cos(x), right: false, far: far)
        heard[busy + 1] = Heard(p: e.p, n: Float(e.n - 1), at: -at - max(0, -side) * 26, step: step, g: loud * sin(x), right: true, far: far)
        busy += 2
    }
    /// Millimetres. Marshall and Palmer counted them on dyed paper in 1948.
    private func size() -> Float {
        let narrow = 4.1 * pow(8 * max(0.04, now.rain), -0.21) / (0.72 + 0.28 * now.drop)
        let a = -log(max(1e-6, dice.unit())), b = -log(max(1e-6, dice.unit()))
        return min(5, (a + 0.67 * b) / narrow)
    }

    func run(_ l: UnsafeMutablePointer<Float>, _ r: UnsafeMutablePointer<Float>, _ frames: Int) {
        var i = 0
        while i < frames { let m = min(Self.block, frames - i); step(l + i, r + i, m); i += m }
    }

    private func step(_ l: UnsafeMutablePointer<Float>, _ r: UnsafeMutablePointer<Float>, _ m: Int) {
        let dt = Float(m) / Self.sr, q = 1 - exp(-dt / 0.18), quick = 1 - exp(-dt / 0.05)
        func go(_ a: inout Float, _ b: Float, _ q: Float) { a += (b - a) * q }          // no lists here: this is the audio thread
        go(&now.rain, aim.rain, q); go(&now.drop, aim.drop, q); go(&now.gust, aim.gust, q); go(&now.film, aim.film, q); go(&now.puddle, aim.puddle, q); go(&now.water, aim.water, q); go(&now.leaves, aim.leaves, q); go(&now.tin, aim.tin, q); go(&now.umbrella, aim.umbrella, q); go(&now.awning, aim.awning, q); go(&now.car, aim.car, q); go(&now.cover, aim.cover, q); go(&now.shut, aim.shut, q); go(&now.narrow, aim.narrow, q); go(&now.run, aim.run, q); go(&now.speed, aim.speed, q)
        go(&now.level, aim.level, quick); now.open = aim.open
        var turn = aim.yaw - now.yaw; turn -= (turn / (2 * .pi)).rounded() * 2 * .pi; now.yaw += turn * quick
        for i in 0..<m { out.0[i] = 0; out.1[i] = 0; near.0[i] = 0; near.1[i] = 0 }

        // Veils: the rain leans on a street and lets go again.
        let veil = 1 + (0.16 + 0.35 * now.gust) * swell.go(dt, &dice), wet = max(0, now.rain * veil)
        if wet > 0.01 {
            let ground = now.film + now.puddle + now.water + now.leaves + now.tin + 1e-6
            // How many of the near ones there are, whatever they land on.
            let open = (1 - now.cover) * (1 - now.shut * 0.92), falls = min(most, 620 * pow(wet, 0.72)), wide = 1 + now.speed * 0.10
            let share = (falls * open, falls * 0.55 * max(now.umbrella, now.awning), falls * 0.62 * now.car * min(2.0, wide))
            let all = share.0 + share.1 + share.2
            wait -= dt
            var guarded = 0
            while wait < 0, all > 0.5, guarded < 24 {
                guarded += 1
                let at = dice.unit() * Float(m), mm = size(), punch = pow(mm / 1.6, 1.9), u = dice.unit() * all
                wait += dice.wait(all)
                if punch < 0.05 { continue }
                let az = dice.unit() * 2 * .pi
                if u < share.0 {
                    var w = dice.unit() * ground
                    let k: Kind = { w -= now.film; if w < 0 { return .film }; w -= now.puddle; if w < 0 { return .puddle }; w -= now.water; if w < 0 { return .water }; w -= now.leaves; return w < 0 ? .leaves : .tin }()
                    fall(k, az, 6.5 * sqrt(dice.unit()), k == .leaves ? 0.9 : 1.6, mm, 0.22 * punch, at, far: true)
                } else if u < share.0 + share.1 {
                    if now.umbrella > now.awning { fall(.umbrella, az, 0.55 * sqrt(dice.unit()), 0.42, mm, 0.048 * min(3, punch), at, far: false) }
                    else { fall(.canvas, az, 2.6 * sqrt(dice.unit()), 1.3, mm, 0.15 * punch, at, far: false) }
                } else if dice.unit() < 0.66 / wide {
                    fall(.roof, az, 0.7 * sqrt(dice.unit()), 0.42, mm, 0.064 * min(4.6, punch), at, far: false)
                } else { fall(.glass, now.yaw + dice.from(-0.9, 0.9), dice.from(0.6, 1), 0.2, mm, 0.062 * min(4, punch), at, far: false) }
            }
            if wait < -1 { wait = 0 }
            for i in drips.indices {
                drips[i].next -= dt * (0.6 + 0.4 * min(1.6, wet))
                if drips[i].next < 0 {
                    drips[i].next += drips[i].every * dice.from(0.94, 1.07); if drips[i].next < 0 { drips[i].next = drips[i].every }
                    fall(drips[i].kind, drips[i].az, drips[i].r + 1.2 * now.cover, 1.5, drips[i].size, 0.8 * dice.from(0.5, 1) * (1 - 0.95 * now.shut), 0, far: true)
                }
            }
        }
        if now.run > 0.02 {
            gulpWait -= dt
            while gulpWait < 0 { gulpWait += dice.wait(26 + 60 * now.run); let u = dice.unit(); fall(.gulp, 4.1, 3.5, 1, dice.from(0.8, 4), 0.34 * now.run * u * u, dice.unit() * Float(m), far: true) }
        }

        // The drops that are sounding.
        var j = 0
        while j < busy {
            var e = heard[j]; let p = e.p!, to = e.far ? (e.right ? out.1 : out.0) : (e.right ? near.1 : near.0), g = e.g * (1 / 32000)
            var i = 0
            if e.at < 0 { let skip = min(m, Int((-e.at).rounded(.up))); i = skip; e.at += Float(skip); }
            while i < m, e.at < e.n { let k = Int(e.at), f = e.at - Float(k); to[i] += g * (Float(p[k]) * (1 - f) + Float(p[k + 1]) * f); e.at += e.step; i += 1 }
            if e.at >= e.n { busy -= 1; heard[j] = heard[busy] } else { heard[j] = e; j += 1 }
        }

        // Everything further off, and what lies between it and the ear.
        let ground = now.film + now.puddle + now.water + now.leaves + now.tin + 1e-6, thick = pow(wet, 0.80), heavy = max(0, wet - 1)
        func mix(_ a: Float, _ b: Float, _ c: Float, _ d: Float, _ e: Float) -> Float { (now.film * a + now.puddle * b + now.water * c + now.leaves * d + now.tin * e) / ground }
        let bands = (thick * mix(0.075, 0.060, 0.045, 0.070, 0.10) * (1 + 0.9 * heavy) * (1 - 0.65 * now.car), thick * mix(0.062, 0.064, 0.052, 0.080, 0.085) * (1 + 0.3 * heavy), thick * mix(0.027, 0.026, 0.034, 0.013, 0.014))
        let hold = now.shut, want = 17000 * pow(650 / 17000, hold) * (1 - 0.35 * now.cover)
        if abs(want - cut) > cut * 0.01 { cut = want; for k in 0..<2 { let f = Two.low(cut, 0.6); if k == 0 { sides.0.wall.take(f); sides.0.wall2.take(f) } else { sides.1.wall.take(f); sides.1.wall2.take(f) } } }
        let pass = 1 - 0.80 * hold, way = sin(now.open - now.yaw) * now.narrow * 0.55
        let overhead = thick * (0.026 * now.car + 0.020 * now.awning + 0.012 * now.umbrella)
        side(&sides.0, m, dt, bands, out.0, near.0, overhead, pass * (1 - way))
        side(&sides.1, m, dt, bands, out.1, near.1, overhead, pass * (1 + way))
        // A little of it comes back off the walls, or off the glass when one sits in the car.
        let box = now.car, d = (Int(1450 - 1200 * box), Int(2030 - 1680 * box)), give: Float = 0.17 + 0.05 * box, lv = now.level
        for i in 0..<m {
            let a = out.0[i] + near.0[i], b = out.1[i] + near.1[i], x = echo.1.at(d.0), y = echo.0.at(d.1)
            dull.0 += (x - dull.0) * 0.30; dull.1 += (y - dull.1) * 0.30
            echo.0.put(a + 0.25 * dull.0); echo.1.put(b + 0.25 * dull.1)
            l[i] = lv * middle.0.run(a + give * dull.0); r[i] = lv * middle.1.run(b + give * dull.1)
        }
    }
    private func side(_ s: inout Side, _ m: Int, _ dt: Float, _ bands: (Float, Float, Float), _ x: UnsafeMutablePointer<Float>, _ y: UnsafeMutablePointer<Float>, _ over: Float, _ pass: Float) {
        let k = 1 / Float(m), a = s.a.go(dt, &dice), b = s.b.go(dt, &dice), c = s.c.go(dt, &dice), from = s.g
        s.g = (bands.0 * (1 + 0.30 * c), bands.1 * (1 + 0.16 * b + 0.14 * c), bands.2 * (1 + 0.12 * a + 0.16 * b))
        let d = ((s.g.0 - from.0) * k, (s.g.1 - from.1) * k, (s.g.2 - from.2) * k), rush0 = s.rushG
        s.rushG = 0.05 * now.run * (0.75 + 0.35 * s.rush.go(dt, &dice)); let rd = (s.rushG - rush0) * k
        for i in 0..<m {
            // Half of it is grain: drops too far to place, not too far to tell apart.
            let u = dice.unit(), n = 0.62 * dice.both() + (u < 0.030 ? (u < 0.015 ? 1 : -1) * dice.from(0.5, 3.6) : 0), f = Float(i)
            let w = 0.72 * (s.low.run(n) * (from.0 + d.0 * f) + s.mid.run(n) * (from.1 + d.1 * f) + s.high.run(n) * (from.2 + d.2 * f))
            let g = rush0 + rd * f, t = n * g, water = g > 1e-4 ? 1.7 * s.pipe.0.run(t) + 1.9 * s.pipe.1.run(t) + 1.7 * s.pipe.2.run(t) + 1.4 * s.pipe.3.run(t) : 0
            if over > 1e-4 { y[i] += over * (s.drum.0.run(n) + 0.7 * s.drum.1.run(n)) }
            x[i] = s.wall2.run(s.wall.run(x[i] + w + water)) * pass
        }
    }
}
