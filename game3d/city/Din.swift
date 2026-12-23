import Foundation
import simd

/// The noise of a crash, made from what the metal does: every bite of energy that goes into folding is a crunch, as loud as it was big. Nothing is timed by hand.
/// It also tells the rest of the game what happened, once and in plain words, so that somebody can say something about it.
final class Din {
    typealias V3 = SIMD3<Float>
    enum Side { case front, back, left, right }
    enum News: Equatable {
        case hit(Side, Float)                        // our car; how many m/s the blow took or gave
        case headlight(left: Bool, both: Bool)       // ours; both: the street in front is dark now
        case lamp, windscreen, window                // ours: any other lamp, a crack in the windscreen, a pane that fell out
        case steam                                   // ours: the radiator is open
        case post(Posts.Kind, V3)                    // whoever knocked it down
        case other(Int, Float)                       // another car was hit that hard, by us or by somebody else
    }
    var onNews: ((News) -> Void)?

    /// One car as it is in this picture.
    struct One { var id: Int, metal: Crush, wreck: Wreck, at: V3, ahead: V3, velocity: V3, own = false }
    private struct Ear {
        var was = V3(), up = false, age: Float = 0, blow: Float = 0, told = true, big = false, side = Side.front
        var folded: Float = 0, torn = 0, bank: Float = 0, wait: Float = 0, boom: Float = 0, rub: Float = 0, rubbing = false
        var fall: [Float] = [], after: Float = 0, ticks = 0, hissing = false, horn: Float = 0, leaked = false, heard = false
    }
    private var ears: [Int: Ear] = [:], jets: Set<Int> = [], clock: Float = 0
    private weak var stage: SoundStage?
    private let mine: CarVoice?
    private var eye = V3(), lid: Float = 1, inside = true

    init(_ stage: SoundStage?, _ car: CarVoice?) {
        self.stage = stage; mine = car
        stage?.prepare(["car_crash_heavy", "car_crash_light", "car_crunch", "car_buckle", "car_tear", "car_lamp", "car_screen", "car_glass", "car_debris", "post_hit", "post_fall", "post_iron"])
    }

    private func say(_ n: String, _ o: One, _ at: V3? = nil, _ volume: Float, _ rate: Float = 1) {
        guard volume > 0.03 else { return }
        if o.own, inside { mine?.hit(n, volume: min(1.2, volume), rate: rate * .random(in: 0.93...1.07)); return }
        let p = at ?? o.at
        guard simd_distance_squared(p, eye) < 120 * 120 else { return }
        stage?.play(n, at: p, volume: min(1, volume) * lid, rate: rate * .random(in: 0.93...1.07))
    }

    /// Once a picture, after everything has moved. lid: what the closed cabin lets through of the street.
    func update(_ dt: Float, _ cars: [One], water: [(at: V3, hard: Float, age: Float)], eye: V3, inside: Bool, lid: Float) {
        guard dt > 0 else { return }
        clock += dt; self.eye = eye; self.lid = lid; self.inside = inside
        for (k, _) in ears where !cars.contains(where: { $0.id == k }) { quiet(k) }
        for c in cars { hear(c, dt) }
        for (i, w) in water.enumerated() {
            let d = simd_distance_squared(w.at, eye)
            if d < 70 * 70 { jets.insert(i); stage?.emit(id: "jet \(i)", sound: "loop_jet", at: w.at + V3(0, 0, 0.5), volume: w.hard * lid) }
            else if d > 80 * 80, jets.remove(i) != nil { stage?.stop(id: "jet \(i)", fade: 1) }
        }
        for i in jets where i >= water.count { jets.remove(i); stage?.stop(id: "jet \(i)", fade: 1.5) }
    }
    private func quiet(_ k: Int) {
        ears[k] = nil
        for n in ["rub", "hiss", "stuck"] { stage?.stop(id: "\(n) \(k)", fade: 0.6) }
    }
    /// While the game is paused. What goes on after it is started again by the next update().
    func rest() { for k in ears.keys { for n in ["rub", "hiss", "stuck"] { stage?.stop(id: "\(n) \(k)", fade: 0.2) } } }
    /// Out of the city.
    func close() { for k in ears.keys { quiet(k) }; for i in jets { stage?.stop(id: "jet \(i)") }; jets = [] }

    private func hear(_ c: One, _ dt: Float) {
        let m = c.metal, weight = m.bones.total / 1100, deep = simd_clamp(pow(weight, -0.22), 0.6, 1.1)        // a lorry folds an octave lower than a hatchback
        guard var e = ears[c.id] else { ears[c.id] = Ear(was: c.velocity, folded: m.folded, torn: m.torn, leaked: c.wreck.harm.leaks); return }
        defer { e.was = c.velocity; ears[c.id] = e }
        if m.folded < e.folded { e = Ear(was: c.velocity); quiet(c.id) }                                       // mended
        e.age += dt; e.wait -= dt

        // The blow itself.
        if m.awake, !e.up {
            if e.told { e.blow = 0 }
            e.age = 0; e.told = false; e.heard = false; e.big = false; e.boom = 0; e.side = .front
            // from where the first push came
            let f = m.struckAt - c.at, a = simd_dot(f, c.ahead), l = f.x * -c.ahead.y + f.y * c.ahead.x, s = m.bones.shape
            e.side = m.struck < 1 ? .front : abs(a) * s.half.max()! > abs(l) * (s.rows.last! - s.rows[0]) / 2 ? (a > 0 ? .front : .back) : (l > 0 ? .left : .right)
        }
        e.up = m.awake
        let change = simd_length(c.velocity - e.was)
        if !e.told {
            e.blow += change
            if !e.heard, e.blow > 0.8 || m.folded - e.folded > 1500 {
                e.heard = true
                // Our own is started by the car, which feels light knocks too.
                if !c.own { say("car_crash_light", c, m.struck > 1 ? m.struckAt : nil, 0.35 + e.blow * 0.08, deep) }
            }
            if !e.big, e.blow > 4.5 { e.big = true; say("car_crash_heavy", c, m.struck > 1 ? m.struckAt : nil, 0.45 + (e.blow + change * 2) * 0.05, deep) }
            if e.age > 0.14 {
                e.told = true
                if e.blow > 1.5 { c.wreck.felt(e.blow); onNews?(c.own ? .hit(e.side, e.blow) : .other(c.id, e.blow)) }
                if e.blow > 3.5 { e.fall = [0.10, 0.34, 0.75].prefix(e.blow > 9 ? 3 : e.blow > 6 ? 2 : 1).map { $0 * .random(in: 0.8...1.3) } }
                if e.blow > 2.5 { e.after = 1.6; e.ticks = min(9, 2 + Int(e.blow * 0.6)) }
                // Now and then somebody's horn sticks.
                if !c.own, e.blow > 7, e.side == .front, Int.random(in: 0..<4) == 0 { e.horn = .random(in: 3.5...8) }
            }
        }

        // Folding: crunch by crunch. What there is to hear of it goes with the cube root of the energy, as far as an ear can tell.
        e.bank += max(0, m.folded - e.folded); e.folded = m.folded
        if e.wait <= 0, e.bank > 260 * weight {
            let k = e.bank / weight, loud = simd_clamp(pow(k / 26000, 0.36), 0, 1.1)
            say("car_crunch", c, nil, loud, deep * (1.18 - 0.28 * min(1, loud)))
            e.boom += k
            if e.boom > 30000 { e.boom -= 42000; say("car_buckle", c, nil, 0.45 + 0.45 * loud, deep * .random(in: 0.85...1.15)) }
            e.bank = 0; e.wait = .random(in: 0.028...0.055)
        } else if !m.awake { e.bank = 0 }
        if m.torn > e.torn + 1 { if c.own || e.wait <= 0.03 { say("car_tear", c, nil, min(1, 0.35 + Float(m.torn - e.torn) * 0.10), deep) }; e.torn = m.torn }

        // Metal along metal, or along a wall.
        let fast = m.scraped; m.scraped = 0
        e.rub += ((fast > 0.4 ? min(1, fast / 7) : 0) - e.rub) * min(1, dt * (fast > 0.4 ? 24 : 7))
        if e.rub > 0.05, !c.own { e.rubbing = true; stage?.emit(id: "rub \(c.id)", sound: "car_scrape", at: c.at, volume: e.rub * lid) }
        else if e.rubbing { e.rubbing = false; stage?.stop(id: "rub \(c.id)", fade: 0.2) }

        // What was thrown up comes down, and then it creaks.
        for i in e.fall.indices.reversed() { e.fall[i] -= dt; if e.fall[i] < 0 { e.fall.remove(at: i); say("car_debris", c, nil, min(0.9, 0.25 + e.blow * 0.05)) } }
        if e.ticks > 0, !m.awake, simd_length(c.velocity) < 0.5 {
            e.after -= dt
            if e.after < 0 { e.ticks -= 1; say("car_settle", c, nil, .random(in: 0.4...0.9), deep); e.after = .random(in: 1.2...3.5) }
        }
        let nose = c.at + c.ahead * (m.bones.long * 0.75)
        if c.wreck.steam > 0.03 {
            stage?.emit(id: "hiss \(c.id)", sound: "car_hiss", at: nose, volume: c.wreck.steam * (c.own ? max(0.45, lid) : lid)); e.hissing = true
            if !e.leaked { e.leaked = true; if c.own { onNews?(.steam) } }
        } else if e.hissing { e.hissing = false; stage?.stop(id: "hiss \(c.id)", fade: 1) }
        if e.horn > 0 {
            e.horn -= dt
            if e.horn > 0 { stage?.emit(id: "stuck \(c.id)", sound: "car_horn_hold", at: nose, volume: 0.8 * lid) } else { stage?.stop(id: "stuck \(c.id)", fade: 0.08) }
        }
    }

    /// The rubbing of our own car, 0 to about 7 m/s, for CarVoice.
    func rub(_ id: Int) -> Float { (ears[id]?.rub ?? 0) * 7 }

    /// Lamps and glass, as the wreck reports them. at: where it was.
    func broke(_ w: Wreck.Event, _ c: One, _ at: V3?) {
        switch w {
        case .headlight(let left, let both): say("car_lamp", c, at, 0.85); if c.own { onNews?(.headlight(left: left, both: both)) }
        case .lampOut: say("car_lamp", c, at, 0.45, 1.25); if c.own { onNews?(.lamp) }
        case .glass(0): say("car_screen", c, at, 0.9); if c.own { onNews?(.windscreen) }
        case .glass: say("car_glass", c, at, 0.75); if c.own { onNews?(.window) }
        case .hard: break
        }
    }
}
