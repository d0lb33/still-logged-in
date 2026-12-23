import Foundation
import Metal
import simd

/// What stands on the pavements and gives way: lamp posts, signals, signs, meters, bins, hydrants. Until something hits it hard, each is a part of its block and costs nothing.
/// The index is made by city/uproot.py.
final class Posts {
    typealias V2 = SIMD2<Float>
    typealias V3 = SIMD3<Float>
    typealias V4 = SIMD4<Float>
    enum Kind: String, Decodable { case tall, old, signal, mast, sign, meter, box, bin, papers, hydrant, phone, chair, table }
    struct Entry: Decodable { var block: String, kind: Kind, at: V3, r: Float, high: Float, lamp: Int, signals: [Int], first: Int, count: Int, look: String?; var name: String { kind.rawValue + (look.map { ".\($0)" } ?? "") } }
    /// hold: newtons its foot takes; way: metres it is pushed before that; cut: where it breaks; mass: of what falls.
    struct Make { var hold: Float, way: Float, cut: Float, open: Float = -1, ragged: Float = 0, kink: Float = 0, mass: Float, bounce: Float = 0.12, sound: String, lands: String? = nil, rate: Float }
    static func make(_ k: Kind) -> Make {
        switch k {
        case .tall: return Make(hold: 105_000, way: 0.3, cut: 0.021, open: 0.16, kink: 0.10, mass: 118, sound: "post_hit", lands: "post_fall", rate: 1.0)
        case .old: return Make(hold: 135_000, way: 0.1, cut: 0.205, open: 0.315, mass: 125, bounce: 0.06, sound: "post_iron", rate: 0.95)
        case .signal: return Make(hold: 62_000, way: 0.2, cut: 0.215, open: 0.335, kink: 0.08, mass: 95, sound: "post_hit", lands: "post_fall", rate: 1.15)
        case .mast: return Make(hold: 130_000, way: 0.3, cut: 0.04, kink: 0.10, mass: 210, sound: "post_hit", lands: "post_fall", rate: 0.85)
        case .sign: return Make(hold: 6_500, way: 0.20, cut: 0.015, open: 0.24, kink: 0.14, mass: 14, bounce: 0.2, sound: "post_hit", lands: "knock_sign", rate: 1.6)
        case .meter: return Make(hold: 22_000, way: 0.12, cut: 0.045, open: 0.24, kink: 0.07, mass: 34, sound: "post_hit", lands: "post_fall", rate: 1.45)
        case .box: return Make(hold: 24_000, way: 0.06, cut: 0.01, open: 0.1, mass: 85, sound: "car_crash_light", rate: 0.9)
        case .bin: return Make(hold: 7_000, way: 0.05, cut: -1, mass: 48, sound: "knock_bin", rate: 0.8)
        case .papers: return Make(hold: 5_000, way: 0.05, cut: -1, mass: 90, sound: "car_crash_light", rate: 1.15)
        case .hydrant: return Make(hold: 85_000, way: 0.05, cut: 0.0335, open: 0.115, mass: 68, bounce: 0.1, sound: "post_iron", rate: 1.2)
        case .phone: return Make(hold: 40_000, way: 0.12, cut: 0.04, mass: 210, sound: "car_crash_light", rate: 0.8)
        case .chair: return Make(hold: 400, way: 0.01, cut: -1, mass: 6, bounce: 0.25, sound: "knock_sign", rate: 1.25)
        case .table: return Make(hold: 700, way: 0.01, cut: -1, mass: 14, bounce: 0.2, sound: "knock_sign", rate: 1.0)
        }
    }
    /// Something that is off the ground, or leans.
    struct Down {
        let post: Int, kind: Kind, foot: V3
        var room: Room, touch: [V3], middle: V3, turnIn: simd_float3x3                 // the inverse of how it resists turning, whole
        var mass: Float
        var at: V3, q = simd_quatf(angle: 0, axis: V3(0, 0, 1)), v = V3(), w = V3()       // of its middle
        var loose = false, moving = false, calm: Float = 0, quiet: Float = 0, age: Float = 0
        var lamp: Float = 1, dying: Float = -1
        var matrix: float4x4 { var m = float4x4(q); m.columns.3 = SIMD4(at - foot - q.act(middle), 1); return m }
    }
    /// A box that pushes: the hull and the roof of a car.
    struct Pusher { var m: float4x4, inverse: float4x4, lo: V3, hi: V3, v: V3, w: V3 }
    enum Event: Equatable { case down(Kind, V3), lampOut(V3) }

    let entries: [Entry]
    private let list: Data
    private(set) var downs: [Int: Down] = [:]
    private unowned let city: City
    private let ground: CityGround, smash: Smash
    var onEvent: ((Event) -> Void)?
    var onKnock: ((String, V3, Float, Float) -> Void)?          // which sound, where, how loud, how fast
    /// Sparks: where, how it flies, when it was struck, how long it lasts.
    private(set) var sparks: [(at: V3, v: V3, left: Float, life: Float)] = []
    private var jets: [(at: V3, age: Float)] = []
    private var clock: Float = 0, bank: Float = 0
    private var random = SystemRandomNumberGenerator()

    init?(_ city: City, folder: URL, ground: CityGround, smash: Smash) {
        guard let j = try? Data(contentsOf: folder.appendingPathComponent("uproot.json")), let e = try? JSONDecoder().decode([Entry].self, from: j),
              let l = try? Data(contentsOf: folder.appendingPathComponent("uproot.bin"), options: .mappedIfSafe), e.allSatisfy({ ($0.first + $0.count) * 4 <= l.count }) else { return nil }
        (entries, list, self.city, self.ground, self.smash) = (e, l, city, ground, smash)
        smash.posts = e.map { e in let m = Self.make(e.kind); return Smash.Post(at: V2(e.at.x, e.at.y), r: e.r, low: e.at.z - 0.2, high: e.at.z + e.high, hold: m.hold, way: m.way) }
        smash.onTouch = { [weak self] k in self?.lean(k) }
        smash.onBreak = { [weak self] k, v in self?.snap(k, v) }
        if let r = city.things["stubs"] {
            for k in Set(e.map(\.name)) {
                let mine = r.pieces.filter { ["stub.\(k)", "cap.\(k)"].contains(r.nodeNames[$0.node]) }
                if !mine.isEmpty { stumps[k] = Room(r, mesh: r.mesh, vertices: r.vertices, pieces: mine) }
            }
        }
        city.onBlock = { [weak self] n, r in guard let self else { return }; for (k, _) in self.downs where self.entries[k].block == n { r.erase(self.triangles(k)) } }
    }
    private func triangles(_ k: Int) -> [UInt32] { let e = entries[k]; return list.withUnsafeBytes { b in (0..<e.count).map { b.loadUnaligned(fromByteOffset: (e.first + $0) * 4, as: UInt32.self) } } }
    private func number(_ a: ClosedRange<Float>) -> Float { .random(in: a, using: &random) }

    private let bench = DispatchQueue(label: "posts", qos: .userInitiated)
    private var asked: Set<Int> = [], waiting: [Int: V2] = [:]
    /// Out of the block it goes, whole, at the first hard touch. The cutting is done aside: a picture or two later it is there, and until then it stands.
    private func lean(_ k: Int) {
        guard downs[k] == nil, !asked.contains(k), let tile = city.tiles[entries[k].block] else { return }
        asked.insert(k)
        let e = entries[k], white = city.shelf.white
        bench.async { [weak self] in
            guard let self else { return }
            let t = self.triangles(k), l = tile.lift(t, foot: e.at, Room.Break(), white: white)
            DispatchQueue.main.async {
                self.asked.remove(k)
                guard let l, self.downs[k] == nil else { return }
                (self.city.tiles[e.block] ?? tile).erase(t)
                self.downs[k] = Down(post: k, kind: e.kind, foot: e.at, room: l.room, touch: l.touch, middle: l.middle, turnIn: (l.turn * Self.make(e.kind).mass).inverse, mass: Self.make(e.kind).mass, at: e.at + l.middle)
                if let v = self.waiting.removeValue(forKey: k) { self.snap(k, v) }
            }
        }
    }

    /// The foot has let go. v: how fast the metal went that broke it.
    private func snap(_ k: Int, _ v: V2) {
        guard var d = downs[k] else { waiting[k] = v; lean(k); return }
        guard !d.loose else { return }
        let e = entries[k], m = Self.make(e.kind), fast = simd_length(v), way = fast > 0.1 ? v / fast : V2(0, 1)
        pose(&d)
        d.loose = true; d.moving = true; d.age = 0
        // Cut and folded, out of what was lifted whole; it flies whole for a picture or two.
        if m.cut >= 0 || m.kink > 0 {
            let whole = d.room, white = city.shelf.white
            d.touch.removeAll { $0.z < m.cut }
            bench.async { [weak self] in
                let l = whole.relift(Room.Break(cut: m.cut, open: m.open, ragged: m.ragged, kink: m.kink * min(1.4, 0.5 + fast / 14), way: way), white: white)
                DispatchQueue.main.async {
                    guard let self, let l, var d = self.downs[k] else { return }
                    d.at += d.q.act(l.middle - d.middle)
                    (d.room, d.touch, d.middle, d.turnIn) = (l.room, l.touch, l.middle, (l.turn * m.mass).inverse)
                    self.downs[k] = d
                }
            }
        }
        // Struck low: the foot flies ahead with the bumper and the head stays behind.
        let hit = V3(e.at.x, e.at.y, e.at.z + min(0.55, e.high * 0.6)) + V3(smash.posts[k].gone.x, smash.posts[k].gone.y, 0), r = hit - d.at, n = V3(way.x, way.y, 0)
        let i = inertia(d), rn = simd_cross(r, n), j = fast * (d.mass > 60 ? 0.62 : 1.0) / (1 / d.mass + simd_dot(rn, i * rn))
        d.v += n * (j / d.mass); d.w += i * (rn * j)
        if d.mass < 60 { d.v.z += min(2.5, fast * number(0.05...0.16)); d.w += V3(number(-1...1), number(-1...1), number(-2...2)) * min(1, fast / 8) }
        if e.lamp >= 0 { d.dying = 0 }
        for s in e.signals { city.blindSignals.insert(s) }
        downs[k] = d
        onEvent?(.down(e.kind, e.at))
        onKnock?(m.sound, hit, min(1, 0.45 + fast / 25), m.rate)
        if e.lamp >= 0 || !e.signals.isEmpty { spark(e.at + V3(0, 0, max(0.1, m.cut)), 26, 3.4) }
        if e.kind == .hydrant { jets.append((e.at + V3(0, 0, 0.02), 0)) }
        ground.forget(V2(e.at.x, e.at.y), e.r)
    }
    private func spark(_ p: V3, _ n: Int, _ v: Float) {
        for _ in 0..<n { sparks.append((p, V3(number(-1...1) * v, number(-1...1) * v, number(0...1) * v * 1.1), 0, number(0.25...0.9))) }
        if sparks.count > 160 { sparks.removeFirst(sparks.count - 160) }
    }
    /// Is this where people sit? The doors and the glass keep sparks out.
    private static func cabin(_ c: Crush, _ p: V3) -> Bool {
        let s = c.bones.shape, q = c.pose.inverse.act(p - c.place) + s.middle, long = s.rows.last! - s.rows[0], y = q.y - (s.rows[0] + s.rows.last!) / 2
        return abs(q.x) < s.half.max()! + 0.03 && y > -0.24 * long && y < 0.4 * long && q.z > 0.12 && q.z < 1.6
    }
    /// Metal along the road or along a wall, at so many m/s.
    private func drag(_ p: V3, _ way: V3, _ fast: Float) {
        for _ in 0..<min(9, 2 + Int(fast * 0.6)) { let k = number(0.3...0.9), s = min(2.2, 0.5 + fast * 0.12); sparks.append((p + V3(0, 0, 0.02), way * k + V3(number(-1...1) * s, number(-1...1) * s, number(0.1...1) * s), 0, number(0.12...0.42))) }
        if sparks.count > 160 { sparks.removeFirst(sparks.count - 160) }
    }
    private func inertia(_ d: Down) -> simd_float3x3 { let r = simd_float3x3(d.q); return r * d.turnIn * r.transpose }

    /// Still held by its foot: it leans as far as it was pushed.
    private func pose(_ d: inout Down) {
        let g = smash.posts[d.post].gone, l = simd_length(g)
        d.q = l > 1e-4 ? simd_quatf(angle: min(0.5, atan(l / 0.55)), axis: simd_normalize(V3(-g.y, g.x, 0))) : simd_quatf(angle: 0, axis: V3(0, 0, 1))
        d.at = d.foot + d.q.act(d.middle)
    }

    // MARK: each picture

    /// push: the cars that are near.
    func step(_ dt: Float, eye: V3, push: [Pusher]) {
        clock += dt
        for c in smash.cars { if c.awake, let g = c.grind { drag(g.at, g.way, g.fast) }; c.grind = nil }
        for i in sparks.indices.reversed() {
            sparks[i].left += dt; sparks[i].v.z -= 9.8 * dt; sparks[i].at += sparks[i].v * dt
            let z = ground.height(V2(sparks[i].at.x, sparks[i].at.y)) + 0.01
            if sparks[i].at.z < z { sparks[i].at.z = z; sparks[i].v = V3(sparks[i].v.x * 0.6, sparks[i].v.y * 0.6, -sparks[i].v.z * 0.35) }
            if sparks[i].left > sparks[i].life { sparks.remove(at: i) }
        }
        for i in jets.indices { jets[i].age += dt }
        guard !downs.isEmpty else { return }
        for k in downs.keys {
            if !downs[k]!.loose { pose(&downs[k]!) }
            die(k, dt, eye)
            // Somebody drives into it, or over it.
            if downs[k]!.loose, !downs[k]!.moving, push.contains(where: { near($0, downs[k]!) }) { downs[k]!.moving = true; downs[k]!.calm = 0 }
        }
        bank = min(bank + dt, 0.1)
        let h: Float = 1 / 240
        while bank >= h { bank -= h; for k in downs.keys where downs[k]!.moving { tick(&downs[k]!, h, push) } }
    }
    private func near(_ p: Pusher, _ d: Down) -> Bool {
        guard simd_length_squared(p.v) > 0.04, simd_distance_squared(p.m.columns.3.xyz, d.at) < 80 else { return false }
        return d.touch.contains { t in let l = (p.inverse * SIMD4(d.at + d.q.act(t - d.middle), 1)).xyz; return all(l .> p.lo - 0.12) && all(l .< p.hi + 0.12) }
    }

    /// The lamp stutters, burns up once and is out; its light goes from the street with it.
    private func die(_ k: Int, _ dt: Float, _ eye: V3) {
        guard var d = downs[k], d.dying >= 0, d.lamp > 0 else { return }
        d.dying += dt
        let t = d.dying, life: Float = d.kind == .old ? 0.16 : 0.42, beat = sin(t * 71) + sin(t * 43 + 1) * 0.8
        d.lamp = t > life ? 0 : beat > -0.3 ? 1 : 0.02
        city.lamp(entries[k].lamp, gone: d.lamp > 0.5 ? 0 : 1, eye: eye)
        if d.lamp == 0 { onEvent?(.lampOut(d.foot)) }
        downs[k] = d
    }

    private func tick(_ d: inout Down, _ h: Float, _ push: [Pusher]) {
        let m = Self.make(d.kind), one = 1 / d.mass
        d.age += h; d.quiet -= h
        d.v.z -= 9.81 * h
        d.v *= 1 - 0.03 * h; d.w *= 1 - 0.15 * h
        d.at += d.v * h
        let s = simd_length(d.w)
        if s > 30 { d.w *= 30 / s }
        if s > 1e-4 { d.q = simd_normalize(simd_quatf(angle: s * h, axis: d.w / s) * d.q) }
        let i = inertia(d), top = entries[d.post].high - 1.2
        var lift: Float = 0, loud: Float = 0, place = d.at, resting = 0, head = false
        func blow(_ r: V3, _ n: V3, _ into: Float, _ bounce: Float, _ rub: Float, _ u: V3) {
            let rn = simd_cross(r, n), j = -(1 + bounce) * into / (one + simd_dot(rn, i * rn))
            d.v += n * (j * one); d.w += i * (rn * j)
            let flat = u - n * simd_dot(u, n), l = simd_length(flat)
            if l > 1e-3 { let t = flat / l, rt = simd_cross(r, t), f = min(rub * j, l / (one + simd_dot(rt, i * rt))); d.v -= t * (f * one); d.w -= i * (rt * f) }
        }
        for t in d.touch {
            let r = d.q.act(t - d.middle), p = d.at + r, g = V2(p.x, p.y)
            if p.z < d.foot.z + 1.5 {
                let deep = ground.height(g) - p.z
                if deep > -0.004 {
                    resting += 1
                    let n = ground.normal(g), u = d.v + simd_cross(d.w, r), into = simd_dot(u, n)
                    if into < 0 { if -into > loud { loud = -into; place = p; head = t.z > top }; blow(r, n, into, into < -0.6 ? m.bounce : 0, 0.55, u) }
                    lift = max(lift, deep - 0.004)
                }
            }
            if d.age > 0.02, p.z < d.foot.z + 9 {
                let c = ground.clear(g)
                if c.distance < 0.03, simd_length_squared(c.away) > 0.25, simd_distance_squared(g, V2(d.foot.x, d.foot.y)) > 0.4 {
                    let n = V3(c.away.x, c.away.y, 0), u = d.v + simd_cross(d.w, r), into = simd_dot(u, n)
                    if into < 0 { if -into > loud { loud = -into; place = p; head = t.z > top }; blow(r, n, into, 0.05, 0.4, u) }
                }
            }
            for c in push {
                let l = (c.inverse * SIMD4(p, 1)).xyz
                guard all(l .> c.lo), all(l .< c.hi) else { continue }
                // the nearest way out, never downward
                let a = l - c.lo, b = c.hi - l
                var best = b.z, n = V3(0, 0, 1)
                if a.x < best { best = a.x; n = V3(-1, 0, 0) }; if b.x < best { best = b.x; n = V3(1, 0, 0) }
                if a.y < best { best = a.y; n = V3(0, -1, 0) }; if b.y < best { best = b.y; n = V3(0, 1, 0) }
                let w = (c.m * SIMD4(n, 0)).xyz, u = d.v + simd_cross(d.w, r) - c.v - simd_cross(c.w, p - c.m.columns.3.xyz), into = simd_dot(u, w) - min(1.5, best * 4)
                if into < 0 { if -into > loud { loud = -into; place = p }; blow(r, w, into, 0, 0.35, u) }
            }
        }
        d.at.z += lift * 0.35
        if resting > 0 { d.w *= 1 - 1.2 * h; d.v *= 1 - 0.4 * h }
        if loud > 1.2, d.quiet <= 0 {
            d.quiet = 0.14
            let k = min(1, loud / 9)
            onKnock?(m.lands ?? m.sound, place, k * (d.mass > 60 ? 0.9 : 0.6), m.rate * number(0.94...1.08))
            if head, loud > 2.5, entries[d.post].lamp >= 0, bare.insert(d.post).inserted { onKnock?("car_glass", place, 0.9, 1.05) }
            if loud > 2.5, d.mass > 60 { spark(place, 7, 1.8) }
        }
        let going = simd_length(d.v) + simd_length(d.w) * 0.5
        d.calm = going < 0.12 ? d.calm + h : going > 0.35 ? 0 : d.calm
        if d.calm > 0.4 || d.at.z < -30 { d.moving = false; d.v = .zero; d.w = .zero }
        if !(simd_length_squared(d.at) < 1e12) { d.at = d.foot; d.moving = false; d.v = .zero; d.w = .zero; d.q = simd_quatf(angle: 0, axis: V3(0, 0, 1)) }
    }
    private var bare: Set<Int> = []                             // lanterns whose glass is gone

    // MARK: what is drawn

    /// What is left in the ground, and what hangs under the part that fell: a broken end that both share.
    private var stumps: [String: Room] = [:]
    /// Half the width of the broken paving.
    private static func hole(_ k: Kind) -> Float? { [.old, .tall, .signal, .hydrant].contains(k) ? 0.5 : [.sign, .meter].contains(k) ? 0.2 : nil }

    func show(_ eye: V3, bodies: inout [Body], marks: inout [RoadMark], flares: inout [Flare]) {
        for d in downs.values where simd_distance_squared(d.foot, eye) < 110 * 110 {
            let m = float4x4(columns: (SIMD4(1, 0, 0, 0), SIMD4(0, 1, 0, 0), SIMD4(0, 0, 1, 0), SIMD4(d.foot, 1)))
            bodies.append(Body(thing: "", m: m, pose: ["fall": d.matrix], lamps: d.lamp, rain: 0, own: d.room))
            if d.loose, let s = stumps[entries[d.post].name], simd_distance_squared(d.foot, eye) < 60 * 60 { bodies.append(Body(thing: "", m: m, pose: ["cap.\(entries[d.post].name)": d.matrix], casts: false, own: s)) }
            if d.loose, let size = Self.hole(d.kind), simd_distance_squared(d.foot, eye) < 40 * 40 {
                let n = ground.normal(V2(d.foot.x, d.foot.y)), a = Float(d.post) * 2.4, x = simd_normalize(simd_cross(V3(-sin(a), cos(a), 0), n)), y = simd_cross(n, x)
                marks.append(RoadMark(m: float4x4(V4(x * size, 0), V4(y * size, 0), V4(n, 0), V4(d.foot + V3(0, 0, 0.008), 1)), color: V4(1, 0, size, 12)))
            }
        }
        let near = sparks.isEmpty ? [] : smash.cars.filter { simd_distance_squared($0.place, eye) < 25 * 25 }
        for s in sparks {          // each with a short tail, as the eye sees them
            let k = 1 - s.left / s.life
            for t in 0..<3 { let f = 1 - 0.3 * Float(t), p = s.at - s.v * (0.018 * Float(t)); if near.contains(where: { Self.cabin($0, p) }) { break }; flares.append(Flare(at: SIMD4(p, (0.007 + 0.003 * k) * f), color: SIMD4(V3(1.0, 0.62 * (0.5 + 0.5 * k), 0.22 * k) * (3.4 * k * f), t == 0 ? 0.22 : 0.07))) }
        }
    }
    /// What lies across the road and cannot be driven over: a post, as a box on the ground.
    var litter: [(at: V2, along: V2, half: V2)] {
        downs.values.compactMap { d in
            guard d.loose, !d.moving, d.mass > 60, d.touch.count > 1 else { return nil }
            let p = d.touch.map { t -> V2 in let w = d.at + d.q.act(t - d.middle); return V2(w.x, w.y) }, c = V2(d.at.x, d.at.y)
            let u = simd_normalize(p.max { simd_distance_squared($0, c) < simd_distance_squared($1, c) }! - c + V2(1e-5, 0)), a = p.map { simd_dot($0 - c, u) }, lo = a.min()!, hi = a.max()!
            return hi - lo > 1.2 ? (c + u * (lo + hi) / 2, u, V2(0.2, (hi - lo) / 2)) : nil
        }
    }
    /// Broken hydrants: where the water comes out, how hard it still comes.
    var water: [(at: V3, hard: Float, age: Float)] { jets.map { ($0.at, min(1, $0.age * 5) * max(0, min(1, (75 - $0.age) / 12)), $0.age) }.filter { $0.hard > 0 } }
}
extension Room {
    /// The same again, cut another way: for something that was lifted out whole.
    func relift(_ how: Break, white: MTLTexture) -> Lifted? {
        let n = pieces.reduce(0) { max($0, $1.first + $1.count) } / 3
        return lift((0..<UInt32(n)).map { $0 }, foot: .zero, how, white: white)
    }
}
