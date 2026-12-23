import Foundation
import Metal
import simd

/// The metal of everybody else's cars. A car of the traffic is a stiff box until it is about to be hit hard; then it gets bones, folds like the player's, and keeps its shape.
final class Pileup {
    typealias V2 = SIMD2<Float>
    typealias V3 = SIMD3<Float>
    typealias V4 = SIMD4<Float>

    final class Guest {
        let auto: Traffic.Auto, metal: Crush, wreck: Wreck
        fileprivate(set) var bent: Bent?
        fileprivate var up = false, from = V3()
        var hurt: Bool { !wreck.untouched }
        fileprivate init(_ a: Traffic.Auto, _ m: Crush, _ w: Wreck) { auto = a; metal = m; wreck = w }
    }
    /// How many cars besides the player's may be bent at one time: each costs memory and a little of every picture. The phone decides: Means by its memory, the Governor by its heat.
    private(set) var most = 4
    /// How many kinds may lie ready for a crash that has not happened.
    private static let ready = 2

    private let city: City, traffic: Traffic, smash: Smash, me: Crush, ground: Ground, library: MTLLibrary, folder: URL
    private let shapes: [String: Bones.Shape], lamps: (String) -> [V3]
    private var bones: [String: Bones] = [:], cuts: [String: Bent.Cut] = [:], asked: Set<String> = [], idle: [String: Float] = [:]
    private(set) var guests: [Int: Guest] = [:]
    private let bench = DispatchQueue(label: "pileup", qos: .utility)
    var onEvent: ((Guest, Wreck.Event) -> Void)?
    var moving: Bool { guests.values.contains { $0.metal.awake } }

    init?(_ city: City, _ traffic: Traffic, _ smash: Smash, me: Crush, ground: Ground, library: MTLLibrary, folder: URL, lamps: @escaping (String) -> [V3]) {
        guard let j = try? Data(contentsOf: folder.appendingPathComponent("frames.json")) else { return nil }
        (self.city, self.traffic, self.smash, self.me, self.ground, self.library, self.folder, self.lamps) = (city, traffic, smash, me, ground, library, folder, lamps)
        shapes = Bones.Shape.traffic(j)
        smash.before = { [weak self] dt in self?.tick(dt) }
        traffic.metal = { [weak self] id in self?.guests[id] != nil }
    }
    func holds(_ id: Int) -> Bool { guests[id]?.metal.awake ?? false }
    subscript(_ id: Int) -> Guest? { guests[id] }

    /// Before the cars move: who could be hit hard within the next moments?
    func before(_ p: V2, _ v: V2) {
        guests = guests.filter { g in traffic.autos.contains { $0 === g.value.auto } }                 // one that is gone is gone, in the middle of folding too
        most = max(city.wrecks, shown)
        var soon: [String: Float] = [:]
        var list: [(Guest, Float)] = []
        let wild = traffic.autos.filter { $0.state == .sliding || $0.state == .folding }
        for a in traffic.autos {
            func near(_ q: V2, _ u: V2, _ long: Float) -> Float? {
                let d = a.at - q, far = simd_length(d), rel = u - a.going, s = simd_length(rel)
                return s > 1.2 && far < a.make.length / 2 + long + 1.5 + s * 0.35 ? far : nil
            }
            var far = simd_length_squared(v) > 0 || simd_length_squared(a.going) > 1.4 ? near(p, v, 2.5) : nil
            for b in wild where b !== a { if let d = near(b.at, b.going, b.make.length / 2) { far = min(far ?? d, d) } }
            if a.state == .sliding, simd_length(a.going) > 1.5 { far = min(far ?? 6, 6) }
            // Its finer mesh takes a while to cut, so that is asked for while there are still seconds to go.
            let gap = simd_distance(a.at, p) - a.make.length / 2 - 2.5, fast = simd_length(v - a.going)
            if gap < 45, fast > 4 || gap < 6 { let k = a.kind.rawValue; soon[k] = min(soon[k] ?? 99, gap / max(fast, 4)) }
            if let g = guests[a.id] { if far != nil || g.metal.awake { list.append((g, g.metal.awake ? -1 : far!)) } }
            else if let far, let g = guest(a) { list.append((g, far)) }
        }
        tend(soon)
        list.sort { $0.1 < $1.1 }
        for (g, _) in list where !g.metal.awake { stand(g) }
        smash.cars = [me] + list.prefix(7).map(\.0.metal)
        // Whoever was never touched and is out of reach, or one too many, needs no bones.
        for (id, g) in guests where !g.hurt && !g.metal.awake && !list.contains(where: { $0.0 === g }) { guests[id] = nil }
    }
    /// How many are drawn bent. The metal gives way whether or not there is room for the picture of it: otherwise a car that came too suddenly, or one too many, would be a block of stone.
    private var shown: Int { guests.values.reduce(0) { $0 + ($1.bent != nil ? 1 : 0) } }
    private func guest(_ a: Traffic.Auto) -> Guest? {
        let k = a.kind.rawValue
        guard let s = shapes[k], city.things[k] != nil else { return nil }
        let b = bones[k] ?? Bones(s, rate: Bones.rate); bones[k] = b
        let m = Crush(b), g = Guest(a, m, Wreck(m, lamps: lamps(k), own: false))
        g.wreck.onEvent = { [weak self, weak g] e in if let g { self?.onEvent?(g, e) } }
        guests[a.id] = g
        return g
    }
    private func cut(_ k: String) {
        guard !asked.contains(k), let s = shapes[k], let r = city.things[k] else { return }
        asked.insert(k)
        bench.async { [weak self] in
            let c = Bent.Cut(r, s, own: false)
            DispatchQueue.main.async { if let c { self?.cuts[k] = c } else { self?.asked.remove(k) } }
        }
    }
    /// soon: seconds until one of each kind could be reached. Two kinds lie ready at the most, and what nobody could hit any more goes after a while.
    private func tend(_ soon: [String: Float]) {
        let used = Set(guests.values.filter { $0.bent != nil }.map { $0.auto.kind.rawValue })
        var soon = soon
        for g in guests.values where g.bent == nil && (g.hurt || g.metal.awake) { soon[g.auto.kind.rawValue] = -1 }      // folded before its mesh was cut
        let next = most <= shown ? [] : soon.filter { $0.value < 2.5 && !used.contains($0.key) }.sorted { $0.value < $1.value }.prefix(max(0, min(Self.ready, most - shown))).map(\.key)
        for k in cuts.keys {
            idle[k] = used.contains(k) || next.contains(k) ? 0 : (idle[k] ?? 0) + 1
            let full = cuts.keys.filter { !used.contains($0) }.count > Self.ready
            guard idle[k]! > (full ? 0 : 600) else { continue }                      // ten seconds at sixty pictures
            if let r = city.things[k] { cuts[k]?.leave(r) }
            cuts[k] = nil; asked.remove(k); idle[k] = nil; for (i, g) in guests where g.auto.kind.rawValue == k && !g.hurt && !g.metal.awake { guests[i] = nil }
        }
        let waits = asked.count - cuts.count                                          // being cut just now
        for k in next.prefix(max(0, Self.ready - waits)) { cut(k) }
    }
    private func stand(_ g: Guest) {
        let b = g.auto.body, q = simd_quatf(simd_float3x3(b.columns.0.xyz, b.columns.1.xyz, b.columns.2.xyz)), at = (b * V4(g.metal.bones.shape.middle, 1)).xyz, u = g.auto.going
        g.metal.stand(at: at, simd_normalize(q), velocity: V3(u.x, u.y, 0), turning: V3(0, 0, g.auto.turning))
    }

    /// Each tick of the crash: those still stiff drive on; those that fold stand on their tyres.
    private func tick(_ dt: Float) {
        for c in smash.cars where c !== me {
            if c.awake { tyres(c, dt); continue }
            let w = c.turning.z * dt
            c.stand(at: c.place + c.velocity * dt, abs(w) > 1e-7 ? simd_normalize(simd_quatf(angle: w, axis: V3(0, 0, 1)) * c.pose) : c.pose, velocity: c.velocity, turning: c.turning)
            guard simd_length_squared(c.velocity) > Smash.from * Smash.from else { continue }
            // One that was knocked away and now meets a wall.
            let s = c.bones.shape, n = s.rows.count - 1
            for (j, x) in [(0, Float(1)), (0, -1), (n, 1), (n, -1), (0, 0), (n, 0)] {
                let w = c.place + c.pose.act(V3(s.half[j] * x, s.rows[j], s.mid[j]) - s.middle), g = ground.clear(V2(w.x, w.y))
                if g.distance < 0.03 + simd_length(c.velocity) * dt * 1.5, simd_length_squared(g.away) > 0.25, simd_dot(V2(c.velocity.x, c.velocity.y), g.away) < -Smash.from,
                   !smash.posts.contains(where: { !$0.broken && simd_distance_squared($0.at, V2(w.x, w.y)) < 0.36 }) { c.wake(hard: -simd_dot(V2(c.velocity.x, c.velocity.y), g.away)); break }
            }
        }
    }
    /// Four springs that can only push, weight, and tyres that hold as much as wet tar lets them.
    private func tyres(_ c: Crush, _ dt: Float) {
        let s = c.bones.shape, m = s.mass, g: Float = 9.81, q = c.pose, back = q.inverse
        let long = s.rows.last! - s.rows[0], wide = s.half.max()! * 2, high: Float = 1.2, I = V3(long * long + high * high, wide * wide + high * high, long * long + wide * wide) * (m / 12)
        var du = V3(0, 0, -g * dt), dw = V3()
        for h in s.hubs {
            let r = q.act(V3(h.x, h.y, 0.02) - s.middle), p = c.place + r, deep = ground.height(V2(p.x, p.y)) + 0.02 - p.z
            guard deep > -0.08, q.act(V3(0, 0, 1)).z > 0.3 else { continue }
            let u = c.velocity + simd_cross(c.turning, r), k = m * g / 4
            let up = simd_clamp(k * (1 + deep / 0.08) - u.z * m * 1.6, 0, k * 6) * dt
            let flat = V3(u.x, u.y, 0), l = simd_length(flat)
            var j = V3(0, 0, up)
            if l > 1e-3 { j -= flat / l * min(up * 0.55, l * m * 0.12) }
            du += j / m
            dw += q.act(back.act(simd_cross(r, j)) / I)
        }
        c.push(du, dw)
    }

    /// After the cars have moved: the traffic learns where the metal took its cars.
    func after(_ dt: Float) {
        for g in guests.values {
            let m = g.metal
            if g.bent == nil, m.awake || g.hurt, shown < most, let r = city.things[g.auto.kind.rawValue], let c = cuts[g.auto.kind.rawValue] { g.bent = Bent(r, m.bones, library: library, folder: folder, cut: c) }
            guard m.awake || g.up else { continue }
            if !g.up {
                g.up = true; g.from = V3(g.auto.going.x, g.auto.going.y, 0)
            }
            var t = float4x4(m.pose); t.columns.3 = V4(m.place - m.pose.act(m.bones.shape.middle), 1)
            traffic.carry(g.auto, t, velocity: m.velocity, spin: m.turning.z)
            let k = simd_length(m.velocity - g.from)
            if !m.awake {
                g.up = false
                let seen = g.bent != nil || shown < most                      // one that looks whole keeps its length, and goes on
                let cut = seen ? m.shorter : V2(), wheel = m.bones.shape.hubs.map { h in let d = m.moved(h); return simd_length(V2(d.x, d.y)) }.max()!
                traffic.release(g.auto, cut: cut, wrecked: seen && (cut.x > 0.28 || cut.y > 0.6 || wheel > 0.10 || g.wreck.harm.leaks), hard: k)
            }
        }
    }
    func update(_ dt: Float) { for g in guests.values where g.hurt { g.wreck.update(dt) } }
    /// Out of the city, or every car is a new one.
    func close() { guests = [:]; for (k, c) in cuts { if let r = city.things[k] { c.leave(r) } }; cuts = [:]; asked = []; idle = [:] }
    /// What it costs in memory.
    var bytes: Int { cuts.values.reduce(0) { $0 + $1.bytes } + guests.values.reduce(0) { $0 + ($1.bent?.bytes ?? 0) } }
}
