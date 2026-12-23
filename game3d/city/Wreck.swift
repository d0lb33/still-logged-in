import Foundation
import simd

/// What a crash leaves of one car besides its shape: lamps, glass, wheels. Reads the metal; the driving, the picture, the sound and the story read this.
final class Wreck {
    typealias V3 = SIMD3<Float>
    typealias V4 = SIMD4<Float>
    enum Event: Equatable {
        case hard(Float)                     // a blow, m/s
        case headlight(left: Bool, both: Bool)
        case lampOut(Int)                    // any other one: its number
        case glass(Int)                      // 0 windscreen cracked, 1 left, 2 right, 3 back fell out
    }
    let metal: Crush
    /// Where its lamps are, left side: head, front indicator, tail, brake, rear indicator.
    let places: [V3]
    private(set) var harm = Harm()
    var onEvent: ((Event) -> Void)?
    /// Steam from the radiator, 0...1: it comes after a moment, blows, and in a minute and a half it has boiled dry.
    private(set) var steam: Float = 0
    private var leak: Float = -1
    private var dying = [Float](repeating: -1, count: 10), life = [Float](repeating: 0, count: 10)      // seconds since a lamp was hit; how long it still flickers
    private var clock: Float = 0

    init(_ metal: Crush, lamps: [V3], own: Bool = true) {
        self.metal = metal; places = lamps; self.own = own
        let s = metal.bones.shape, r = s.roof.keys.sorted()
        core = V3(s.half[1] * 0.4, s.rows[1] + 0.17, 0.55)
        guard !own, let a = r.first, let b = r.last, a > 0, b + 1 < s.rows.count else { return }
        // Any other car: its glass stands between the rows of its frame.
        func low(_ j: Int, _ x: Float) -> V3 { V3(x * s.half[j] * 0.9, s.rows[j], s.top[j]) }
        func high(_ j: Int, _ x: Float) -> V3 { V3(x * s.roof[j]!.z, s.rows[j], s.roof[j]!.y) }
        func pane(_ c: [V3]) -> (V3, [V3]) { (c.reduce(V3(), +) / 4, c) }
        panes = [pane([low(a - 1, -1), low(a - 1, 1), high(a, -1), high(a, 1)]), pane([low(a, 1), low(min(b, a + 2), 1), high(a, 1), high(min(b, a + 2), 1)]), pane([low(a, -1), low(min(b, a + 2), -1), high(a, -1), high(min(b, a + 2), -1)]),
                 pane([low(b + 1, -1), low(b + 1, 1), high(b, -1), high(b, 1)])]
    }
    private let core: V3, own: Bool
    /// While the story runs one headlamp always goes on burning, weakly: somebody has to find the way.
    var spare = false
    var untouched: Bool { metal.version == 0 }
    /// A blow, m/s, once it is known how hard it was.
    func felt(_ k: Float) { onEvent?(.hard(k)) }
    func mend() { metal.mend(); harm = Harm(); dying = dying.map { _ in -1 }; steam = 0; leak = -1 }

    /// Lamps sit in rubber and give a little; the bracket goes later.
    private func limit(_ i: Int) -> Float { i < 2 ? 0.16 : 0.12 }
    private func side(_ i: Int) -> V3 { places[i / 2] * V3(i % 2 == 0 ? 1 : -1, 1, 1) }
    /// Where a lamp is now, in the car's own space.
    func lamp(_ i: Int) -> V3 { put(side(i)) }
    /// The same for anything else screwed to its nose or tail.
    func put(_ at: V3) -> V3 {
        var p = at
        if !own { let r = metal.bones.shape.rows, m = metal.moved(V3(p.x, p.y < 0 ? r[0] : r[r.count - 1], p.z)); p += V3(m.x, m.y, m.z); return p }      // nose and tail go as one: Bent.h
        return p + V3(metal.moved(p).x, metal.moved(p).y, metal.moved(p).z)
    }

    var told: String { (0..<10).map { let m = metal.moved(side($0)); return String(format: "%.2f/%.2f/%.2f", simd_length(V3(m.x, m.y, m.z)), m.w, metal.rubbed(side($0))) }.joined(separator: "  ") }
    /// Once a picture.
    func update(_ dt: Float) {
        clock += dt
        guard !untouched else { return }
        if leak < 0, ([-1, 0, 1] as [Float]).contains(where: { (x: Float) -> Bool in let m = metal.moved(core * V3(x, 1, 1)); return simd_length(V3(m.x, m.y, m.z)) > 0.10 }) { leak = 0 }
        harm.leaks = leak >= 0
        if leak >= 0 { leak += dt; steam = min(1, max(0, leak - 0.25) / 1.6) * max(0, 1 - max(0, leak - 25) / 65) }
        if metal.version != harm.version {
            harm.version = metal.version; harm.joints = metal.rest; harm.rub = metal.rub
            for i in 0..<10 where dying[i] < 0 {
                // A lamp goes when its bracket is bent or something has hit it.
                let p = side(i), m = metal.moved(p), hurt = simd_length(V3(m.x, m.y, m.z)) / limit(i) + metal.rubbed(p) / 0.6
                if hurt > 1 {
                    dying[i] = 0
                    var g = SystemRandomNumberGenerator()
                    life[i] = i < 2 ? .random(in: 0.35...0.9, using: &g) : .random(in: 0.05...0.4, using: &g)
                    if i < 2 { onEvent?(.headlight(left: i == 0, both: !spare && dying[0] >= 0 && dying[1] >= 0)) } else { onEvent?(.lampOut(i)) }
                }
            }
            glass()
        }
        for i in 0..<10 where dying[i] >= 0 {
            dying[i] += dt
            let t = dying[i], k = max(0, 1 - t / life[i])
            // It stutters, with longer and longer gaps, burns up blue-white once and is gone.
            let beat = sin(t * 61 + Float(i) * 2) + sin(t * 37 + Float(i)) * 0.8
            if i < 2, spare, dying[1 - i] >= 0, dying[1 - i] > t || dying[1 - i] == t && i == 1 { harm.lamps[i] = max(0.55, k); continue }
            harm.lamps[i] = k <= 0 ? 0 : beat > 0.9 - k * 1.7 ? 0.35 + 0.65 * k : 0.04
        }
    }

    /// The frame of each pane: how far its corners have gone against each other, and what was hit near it.
    private var panes: [(V3, [V3])] = [(V3(0, -0.47, 1.14), [V3(-0.70, -0.71, 0.93), V3(0.70, -0.71, 0.93), V3(-0.55, -0.24, 1.34), V3(0.55, -0.24, 1.34)]),
            (V3(0.72, 0.2, 1.12), [V3(0.78, -0.45, 0.93), V3(0.78, 1.0, 0.94), V3(0.64, -0.1, 1.31), V3(0.64, 0.8, 1.31)]),
            (V3(-0.72, 0.2, 1.12), [V3(-0.78, -0.45, 0.93), V3(-0.78, 1.0, 0.94), V3(-0.64, -0.1, 1.31), V3(-0.64, 0.8, 1.31)]),
            (V3(0, 1.36, 1.15), [V3(-0.69, 1.54, 0.95), V3(0.69, 1.54, 0.95), V3(-0.55, 1.19, 1.34), V3(0.55, 1.19, 1.34)])]
    private func glass() {
        for (i, (mid, corners)) in panes.enumerated() {
            let go = corners.map { c -> V3 in let m = metal.moved(c); return V3(m.x, m.y, m.z) }, mean = go.reduce(V3(), +) / 4
            var twist = go.map { simd_length($0 - mean) }.max() ?? 0
            twist = twist / 0.012 / metal.tough + metal.peak / (metal.tough * metal.tough) / 9.81 / (i == 0 ? 26 : 80)      // stubborn metal stops harder, but it is still only a knock
            guard twist > (i == 0 ? 1 : 2.6), twist > harm.cracks[i].w * 1.15 else { continue }
            let worst = zip(corners, go).max { simd_length($0.1 - mean) < simd_length($1.1 - mean) }!.0
            if harm.cracks[i].w == 0 { harm.cracks[i] = V4(mid + (worst - mid) * 0.36, twist); onEvent?(.glass(i)) } else { harm.cracks[i].w = twist }
        }
    }
}
