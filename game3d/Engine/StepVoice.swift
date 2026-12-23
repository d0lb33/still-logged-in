import Foundation

/// Steps, each one made when the foot comes down. Heel, the roll over the sole, the ball, what the floor says, the water, the cloth: every part is new every time, so there is no set of takes to recognise.
final class StepVoice {
    enum Floor: String, CaseIterable { case asphalt, stone, setts, concrete, terrazzo, tile, boards, carpet, metal, gravel, grass, mud, sand, puddle }
    /// Who walks. hard: rubber 0, leather heel 1. mass 1 is Jules.
    struct Shoe { var hard: Float = 0.30, mass: Float = 1, squeak: Float = 0.07, cloth: Float = 0.6
        static let jules = Shoe(), sam = Shoe(hard: 0.62, mass: 1.22, squeak: 0.04, cloth: 0.85)
        /// Somebody in the street: always the same shoes for the same number.
        static func stranger(_ n: Int) -> Shoe { var d = Chance(UInt32(truncatingIfNeeded: n &* 7919) | 1); _ = d.bits(); return Shoe(hard: d.from(0.05, 1), mass: d.from(0.8, 1.25), squeak: d.from(0, 0.14), cloth: d.from(0.3, 1)) }
    }
    struct Parts: OptionSet { let rawValue: Int; static let heel = Parts(rawValue: 1), ball = Parts(rawValue: 2), lift = Parts(rawValue: 4), water = Parts(rawValue: 8), all: Parts = [.heel, .ball, .lift] }
    /// `parts` all: one call a step, the times between heel, ball and lift are worked out from the speed. One part alone: it sounds at once, for feet that report each touch.
    struct Contact {
        var floor = Floor.asphalt, wet: Float = 1, force: Float = 0.5, slide: Float = 0      // force 0...1: strolling 0.4, brisk 0.55, running 0.9; slide in metres a second
        var speed: Float = 1.4, shoe = Shoe.jules
        var side: Float = 0, ahead: Float = 0.2, away: Float = 0                               // where it is from the listener's ears, metres to the right and in front
        var parts: Parts = .all, level: Float = 1
    }

    // MARK: Making one

    private struct Ground { var notes: [(Float, Float, Float)], thud: Float, tap: Float, tapLo: Float, tapHi: Float, grit: Float, gritLo: Float, gritHi: Float, soft: Float, film: Float }
    private static func ground(_ f: Floor, _ d: inout Chance) -> Ground {
        func modes(_ f0: Float, _ n: Int, _ up: Float, _ life: Float, _ dull: Float, _ fall: Float, _ d: inout Chance) -> [(Float, Float, Float)] {
            var out: [(Float, Float, Float)] = [], f = f0
            for i in 0..<n { let g = f * d.from(0.95, 1.05); out.append((g, life / (1 + g / dull) * d.from(0.8, 1.2), d.from(0.35, 1) / pow(1 + Float(i), fall) * (d.unit() < 0.5 ? -1 : 1))); f *= up }
            return out
        }
        switch f {
        case .asphalt:  return Ground(notes: modes(86, 7, 1.7, 0.045, 300, 0.5, &d), thud: 0.55, tap: 0.42, tapLo: 520, tapHi: 3600, grit: 0.62, gritLo: 1300, gritHi: 7600, soft: 1.3, film: 1)
        case .stone:    return Ground(notes: modes(128, 9, 1.55, 0.055, 480, 0.4, &d), thud: 0.48, tap: 0.68, tapLo: 700, tapHi: 4800, grit: 0.32, gritLo: 1800, gritHi: 8200, soft: 1, film: 0.85)
        case .setts:    return Ground(notes: modes(104, 9, 1.6, 0.050, 420, 0.4, &d), thud: 0.55, tap: 0.62, tapLo: 600, tapHi: 4300, grit: 0.45, gritLo: 1300, gritHi: 7200, soft: 1.05, film: 1.1)
        case .concrete: return Ground(notes: modes(112, 8, 1.6, 0.050, 420, 0.45, &d), thud: 0.50, tap: 0.58, tapLo: 640, tapHi: 4300, grit: 0.42, gritLo: 1500, gritHi: 7600, soft: 1.1, film: 0.8)
        case .terrazzo: return Ground(notes: modes(168, 12, 1.42, 0.085, 900, 0.3, &d), thud: 0.36, tap: 1.0, tapLo: 900, tapHi: 5600, grit: 0.10, gritLo: 2600, gritHi: 9000, soft: 0.85, film: 0.45)
        case .tile:     return Ground(notes: modes(215, 12, 1.40, 0.050, 1000, 0.3, &d), thud: 0.32, tap: 1.0, tapLo: 1100, tapHi: 6200, grit: 0.08, gritLo: 2800, gritHi: 9000, soft: 0.8, film: 0.45)
        case .boards:   return Ground(notes: modes(96, 14, 1.33, 0.10, 420, 0.15, &d), thud: 0.62, tap: 0.55, tapLo: 420, tapHi: 2600, grit: 0.12, gritLo: 1000, gritHi: 5000, soft: 1.1, film: 0.3)
        case .carpet:   return Ground(notes: modes(64, 5, 1.7, 0.060, 140, 0.8, &d), thud: 0.95, tap: 0.07, tapLo: 260, tapHi: 1100, grit: 0.34, gritLo: 420, gritHi: 2700, soft: 2.8, film: 0.12)
        case .metal:    return Ground(notes: modes(152, 20, 1.23, 0.17, 1500, -0.05, &d), thud: 0.42, tap: 0.75, tapLo: 800, tapHi: 5200, grit: 0.12, gritLo: 2200, gritHi: 8000, soft: 0.85, film: 0.5)
        case .gravel:   return Ground(notes: modes(92, 4, 1.8, 0.030, 240, 0.8, &d), thud: 0.42, tap: 0.05, tapLo: 600, tapHi: 2500, grit: 1.5, gritLo: 900, gritHi: 6400, soft: 2, film: 0.35)
        case .grass:    return Ground(notes: modes(70, 3, 1.8, 0.030, 200, 0.9, &d), thud: 0.62, tap: 0.02, tapLo: 300, tapHi: 900, grit: 0.95, gritLo: 1500, gritHi: 6800, soft: 3, film: 0.7)
        case .mud:      return Ground(notes: modes(66, 3, 1.8, 0.035, 200, 0.9, &d), thud: 0.75, tap: 0.02, tapLo: 300, tapHi: 900, grit: 0.12, gritLo: 500, gritHi: 2500, soft: 3, film: 2.0)
        case .sand:     return Ground(notes: modes(70, 3, 1.8, 0.030, 200, 0.9, &d), thud: 0.55, tap: 0.02, tapLo: 300, tapHi: 900, grit: 1.1, gritLo: 1800, gritHi: 7000, soft: 3, film: 0.2)
        case .puddle:   return Ground(notes: modes(86, 6, 1.7, 0.040, 300, 0.5, &d), thud: 0.42, tap: 0.22, tapLo: 520, tapHi: 3000, grit: 0.15, gritLo: 1300, gritHi: 7000, soft: 1.4, film: 3.4)
        }
    }

    /// Fills x, which must be zero; returns how much of it was used. Not for the audio thread.
    static func make(_ c: Contact, _ d: inout Chance, into x: UnsafeMutablePointer<Float>, _ most: Int) -> Int {
        let sr: Float = 44100, G = ground(c.floor, &d), F = max(0.05, min(1, c.force)), run = min(1, max(0, (c.speed - 2.4) / 1.4))
        let heel = c.parts.contains(.heel), ball = c.parts.contains(.ball), whole = c.parts == .all
        let wet = c.wet * G.film, gap = whole ? (0.155 - 0.030 * min(2, c.speed)) * d.from(0.88, 1.14) * (1 - 0.72 * run) : 0
        func at(_ s: Float) -> Int { max(0, Int(s * sr)) }
        var end = 0
        func burst(_ t: Float, _ lo: Float, _ hi: Float, _ rise: Float, _ tau: Float, _ g: Float) {
            var a = Two.high(lo, 0.6), b = Two.low(hi, 0.6), i = at(t), s: Float = 0
            while i < most, s < tau * 7 + rise { x[i] += g * b.run(a.run(d.both())) * (s < rise ? s / rise : exp(-(s - rise) / tau)); i += 1; s += 1 / sr }
            end = max(end, i)
        }
        func bubble(_ t: Float, _ f: Float, _ g: Float) {
            let tau = 1 / (.pi * f * d.from(0.05, 0.12)); var i = at(t), s: Float = 0, p: Float = 0
            while i < most, s < tau * 6 { p += f * (1 + 0.2 * s / tau) / sr; x[i] += g * sin(p * 2 * .pi) * exp(-s / tau) * (1 - exp(-s * 3000)); i += 1; s += 1 / sr }
            end = max(end, i)
        }
        /// One blow: the soft mass of a person, then the floor answering, then the sole itself.
        func blow(_ t: Float, _ g: Float, _ wide: Float, _ hard: Float) {
            let floor = Ringing(G.notes); defer { floor.free() }
            // The same shoe keeps its own voice from step to step; how it lands changes only the shares.
            var own = Chance(UInt32(1 + 9973 * c.shoe.hard + 7717 * c.shoe.mass) &* 2_654_435_761 | 1)
            let sole = Ringing((0..<12).map { i in (exp(log(G.tapLo) + (log(G.tapHi) - log(G.tapLo)) * (Float(i) + own.unit()) / 12) * d.from(0.95, 1.05), own.from(0.005, 0.012), own.from(0.4, 1) * d.from(0.55, 1.35) * (own.unit() < 0.5 ? -1 : 1)) }); defer { sole.free() }
            let w = max(4, Int(wide * G.soft * 0.001 * sr)), ws = max(3, Int(wide * 0.30 * (1.35 - 0.8 * hard) * 0.001 * sr)), late = at(d.from(0, 0.0012)), long = at(c.floor == .metal ? 0.35 : c.floor == .boards ? 0.24 : 0.12), from = at(t)
            var p: Float = 0; let bf = d.from(58, 78) / c.shoe.mass.squareRoot(), k = 2.0 / Float(w)
            for i in 0..<long where from + i < most {
                let s = Float(i) / sr, u = Float(i) / Float(w), push = i < w ? sin(.pi * u) * sin(.pi * u) * (1 + 0.45 * d.both()) : 0, v = i - late, tick = v >= 0 && v < ws ? sin(.pi * Float(v) / Float(ws)) * (1 + 0.8 * d.both()) : 0
                p += bf * (1 + 0.7 * exp(-s * 60)) / sr; let body = sin(p * 2 * .pi) * exp(-s * 34) * (1 - exp(-s * 900))
                x[from + i] += g * (G.thud * (0.20 * c.shoe.mass * body + k * floor.run(push)) + G.tap * (0.40 + 0.85 * hard) * 5 / Float(ws) * sole.run(tick) * 0.95)
            }
            end = max(end, min(most, from + long))
        }
        // Sand, stones, blades of grass: a crowd of little breaks, most of them while the weight goes over.
        func crumbs(_ from: Float, _ to: Float, _ g: Float) {
            let big = c.floor == .gravel, many = Int((big ? 150 : 90) * (0.4 + G.grit) * (0.6 + 0.6 * F) * (to - from) / 0.12)
            for _ in 0..<min(420, many) {
                let u = (d.unit() + d.unit()) * 0.5, t = from + (to - from) * u, h = d.unit(), lo = G.gritLo * d.from(0.6, 1.5)
                burst(t, lo, min(13000, lo * d.from(2, 4.5)), 0.00012, big ? d.from(0.0006, 0.0032) : d.from(0.0003, 0.0013), g * (0.10 + h * h * h) * (big ? 0.62 : 0.50))
            }
            if G.soft > 2 || big { burst(from, G.gritLo * 0.7, G.gritHi, (to - from) * 0.4, (to - from) * 0.22, g * 0.16) }
        }
        func creak(_ t: Float, _ long: Float, _ g: Float) {
            let wood = Ringing((0..<8).map { i in (d.from(230, 300) * pow(1.4, Float(i)), 0.030, d.from(0.3, 1)) }); defer { wood.free() }
            var next: Float = 0, i = at(t), s: Float = 0; let rate = d.from(26, 60)
            while i < most, s < long { next -= 1 / sr; var hit: Float = 0; if next < 0 { next = d.from(0.7, 1.3) / (rate * (1 + 1.2 * s / long)); hit = d.from(0.4, 1) }; x[i] += g * wood.run(hit) * sin(.pi * s / long); i += 1; s += 1 / sr }
            end = max(end, i)
        }
        func squeak(_ t: Float, _ long: Float, _ g: Float) {
            var i = at(t), s: Float = 0, p: Float = 0; let f = d.from(900, 1500), up = d.from(-0.1, 0.3)
            while i < most, s < long { p += f * (1 + up * s / long + 0.02 * d.both()) / sr; let q = p * 2 * .pi; x[i] += g * sin(.pi * s / long) * (sin(q) + 0.5 * sin(2 * q) + 0.35 * sin(3 * q)); i += 1; s += 1 / sr }
            end = max(end, i)
        }
        let start: Float = 0.002
        if heel, run < 0.8 {
            blow(start, (0.35 + 0.65 * F) * d.from(0.88, 1.1), 3.0 - 1.3 * F, c.shoe.hard)
            if c.floor == .setts || c.floor == .stone, d.unit() < 0.35 { blow(start + d.from(0.012, 0.03), 0.22 * F, 1.8, c.shoe.hard) }     // the edge of one, then the flat
        }
        if ball {
            blow(start + gap, (0.24 + 0.50 * F + 0.35 * run) * d.from(0.8, 1.15), 5.2 - 1.8 * F, c.shoe.hard * 0.45)
            crumbs(start, start + gap + 0.07, G.grit * (0.30 + 0.45 * F) * d.from(0.7, 1.25))
        }
        if wet > 0.03, heel || ball || c.parts.contains(.water) {
            // Water leaves from under the sole in a flat sheet, and what went up comes down again.
            let w = min(1.8, wet) * (0.35 + 0.75 * F)
            burst(start + 0.001, 900, 7500, 0.0035, 0.018 + 0.010 * min(2, wet), 0.30 * w); if whole { burst(start + gap, 1100, 6800, 0.005, 0.022, 0.18 * w) }
            for _ in 0..<Int(10 + 26 * w) { let t = start + 0.015 + 0.24 * d.unit() * d.unit(); burst(t, 2400, 10000, 0.0001, d.from(0.0003, 0.0011), d.from(0.02, 0.15) * w) }
            for _ in 0..<Int(2 + 7 * w) { bubble(start + d.from(0.01, 0.20), exp(d.from(log(520), log(2800))), d.from(0.015, 0.09) * w) }
            if wet > 1.8 { burst(start + 0.004, 350, 3800, 0.012, 0.060, 0.50 * w); burst(start + 0.10, 1500, 7000, 0.06, 0.07, 0.16 * w); for _ in 0..<22 { bubble(start + 0.03 + 0.35 * d.unit(), exp(d.from(log(300), log(1700))), d.from(0.02, 0.13) * w) } }
        }
        if heel || ball, c.slide > 0.15 || d.unit() < 0.16 {      // a sole that drags, now and then
            let s = max(min(1.5, c.slide / 2), 0.18 * d.unit()); burst(start + gap * 0.3, G.gritLo * 0.8, G.gritHi * 0.8, 0.03 + 0.04 * s, 0.035 + 0.05 * s, 0.16 * s * (0.4 + G.grit) * F)
        }
        if c.parts.contains(.lift), run < 0.9 {
            let off = whole ? start + min(0.62, 0.80 / max(0.8, c.speed)) * d.from(0.92, 1.06) : start
            if wet > 0.2 { burst(off, 1400, 7800, 0.012, 0.014, 0.075 * min(1.5, wet)); for _ in 0..<4 { bubble(off + 0.03 * d.unit(), d.from(900, 3400), 0.02 * min(1.5, wet)) } } else { burst(off, G.gritLo, G.gritHi, 0.012, 0.010, 0.035 * (0.3 + G.grit)) }
            if c.floor == .boards, d.unit() < 0.22 { creak(off - (whole ? d.from(0.05, 0.2) : 0), d.from(0.12, 0.3), 0.10) }
            if c.floor == .terrazzo || c.floor == .tile, c.wet > 0.4, d.unit() < c.shoe.squeak { squeak(off, d.from(0.03, 0.07), 0.020) }
        }
        // Coat and trousers, half a step later.
        if heel || (ball && run > 0) {
            let cl = c.shoe.cloth * (0.5 + 0.7 * F) * 0.060
            burst(start + 0.16 / max(0.7, c.speed), 330, 3000, 0.07, 0.045, cl); if d.unit() < 0.3 { burst(start + d.from(0.05, 0.3), 1200, 5200, 0.015, 0.02, cl * 0.6) }
        }
        let n = min(end, most), tail = min(n / 4, 400); if n > 8 { for i in 0..<tail { x[n - 1 - i] *= Float(i) / Float(tail) } }
        return n
    }

    // MARK: Playing

    private static let many = 14, long = 46000, block = 64
    private struct Slot { var n = 0, at = 0, g: Float = 0, gl: Float = 0, gr: Float = 0, late = (0, 0), air: Float = 1, low: Float = 0, on = false }
    private let desk = UnsafeMutablePointer<Slot>.allocate(capacity: many), live = UnsafeMutablePointer<Slot>.allocate(capacity: many)       // desk is written under the lock; live belongs to the audio thread
    private let busy = UnsafeMutablePointer<Bool>.allocate(capacity: many), over = UnsafeMutablePointer<Bool>.allocate(capacity: many)
    private let store = UnsafeMutablePointer<Float>.allocate(capacity: many * long), lock = UnsafeMutablePointer<os_unfair_lock>.allocate(capacity: 1)
    private let mono = UnsafeMutablePointer<Float>.allocate(capacity: block), queue = DispatchQueue(label: "sound.steps", qos: .userInteractive)
    private var dice = Chance(UInt32.random(in: 1...UInt32.max))
    let space = Space()
    private var rest = 1_000_000
    var level: Float = 1
    init(seed: UInt32? = nil) {
        if let seed { dice = Chance(seed) }
        let k = Self.many; desk.initialize(repeating: Slot(), count: k); live.initialize(repeating: Slot(), count: k); busy.initialize(repeating: false, count: k); over.initialize(repeating: false, count: k)
        store.initialize(repeating: 0, count: k * Self.long); lock.initialize(to: os_unfair_lock())
    }
    deinit { desk.deallocate(); live.deallocate(); busy.deallocate(); over.deallocate(); store.deallocate(); lock.deallocate(); mono.deallocate() }

    /// A foot comes down. From any thread but the audio thread; it returns at once. `now` is for tests only.
    func step(_ c: Contact, now: Bool = false) { if now { put(c) } else { queue.async { [weak self] in self?.put(c) } } }
    private func put(_ c: Contact) {
        let far = (c.side * c.side + c.ahead * c.ahead + c.away * c.away).squareRoot()
        guard far < 28 else { return }
        os_unfair_lock_lock(lock); let free = (0..<Self.many).first { !busy[$0] }; if let free { busy[free] = true }; os_unfair_lock_unlock(lock)
        guard let k = free else { return }      // fourteen feet at once is a crowd already
        let x = store + k * Self.long
        for i in 0..<desk[k].n { x[i] = 0 }
        let n = Self.make(c, &dice, into: x, Self.long)
        let r = max(1.3, far), s = far > 0.25 ? c.side / r : 0, a = (s * 0.7 + 1) * .pi / 4, g = c.level * level * 0.30 * 1.3 / r
        var e = Slot(); e.n = n; e.gl = g * cos(a) * 1.41; e.gr = g * sin(a) * 1.41; e.g = c.level * level * 0.30 * min(1, 2.1 / r); e.late = (Int(max(0, s) * 26), Int(max(0, -s) * 26)); e.air = 1 - exp(-2 * .pi * (15000 / (1 + max(0, far - 2) / 6)) / 44100); e.on = true
        os_unfair_lock_lock(lock); desk[k] = e; os_unfair_lock_unlock(lock)
    }
    func run(_ l: UnsafeMutablePointer<Float>, _ r: UnsafeMutablePointer<Float>, _ frames: Int) {
        if os_unfair_lock_trylock(lock) {      // no luck: what plays goes on, the new foot waits one buffer
            for k in 0..<Self.many { if over[k] { over[k] = false; busy[k] = false } else if desk[k].on { live[k] = desk[k]; desk[k].on = false } }
            os_unfair_lock_unlock(lock)
        }
        for i in 0..<frames { l[i] = 0; r[i] = 0 }
        var any = false; for k in 0..<Self.many where live[k].on { any = true }
        rest = any ? 0 : rest + frames
        if rest > 150_000 { return }            // nobody has walked for longer than any room rings
        var i0 = 0
        while i0 < frames {
            let m = min(Self.block, frames - i0); for i in 0..<m { mono[i] = 0 }
            for k in 0..<Self.many where live[k].on {
                var e = live[k]; let x = store + k * Self.long
                for i in 0..<m {
                    let p = e.at - e.late.0, q = e.at - e.late.1, v = e.at < e.n ? x[e.at] : 0
                    let was = e.low; e.low += (v - e.low) * e.air; mono[i] += e.low * e.g
                    let dull = was * (1 - e.air)      // the same air for both ears, near enough
                    if p >= 0, p < e.n { l[i0 + i] += (x[p] * e.air + dull) * e.gl }; if q >= 0, q < e.n { r[i0 + i] += (x[q] * e.air + dull) * e.gr }
                    e.at += 1
                }
                if e.at > e.n + 30 { e.on = false; over[k] = true }
                live[k] = e
            }
            space.run(mono, l + i0, r + i0, m)
            i0 += m
        }
    }
}
