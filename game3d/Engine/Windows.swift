import Foundation
import Metal
import simd

/// Homes behind the windows: a lamp goes on, one goes off, and now and then somebody crosses the room, stands a while and goes.
/// The lamp of a room is a number in the four corners of its pane (blender/city.py room_pane), so switching one costs nothing to draw. Only the pane with somebody in it asks more of the shader.
final class Windows {
    /// 0 nothing changes, 1 lamps only, 2 lamps and people.
    var level = 2
    struct Pane { let ids: [Int], at: V3, n: V3, wide: Float, high: Float, left: Float, floor: Float, was: Int; var lit: Int, who = -1 }
    /// Mirrors `Stander` in City.metal. where: across, deep, how far turned aside, arm up; how: seed, there 0..1, steps taken, tall
    struct Stander { var at = V4(), how = V4() }
    private struct Guest { var tile: String, pane: Int, x: Float, goal: Float, from: Float, side: Float, deep: Float, t: Float = 0, stays: Float, state = 0, steps: Float = 0, turn: Float = 1, arm: Float = 0, lifts: Float, seed: Float, tall: Float, off: Bool }
    private var panes: [String: [Pane]] = [:], rooms: [String: ObjectIdentifier] = [:], guests: [Guest?] = [nil, nil], next: Float = 4, visit: Float = 9
    private(set) var standers: (Stander, Stander) = (Stander(), Stander())
    /// For the test drive: what happened.
    var told: ((String) -> Void)?
    /// Nobody shows near the theatre: a figure there would be taken for a part of the case.
    private static let theatre = SIMD2<Float>(0, 18), away: Float = 70

    private static func read(_ r: Room) -> [Pane] {
        let kept = r.mesh; defer { withExtendedLifetime(kept) {} }          // another mesh may take its place meanwhile
        let p = kept.contents(), all = (p + r.vertices * 28).assumingMemoryBound(to: UInt32.self); var root: [Int: Int] = [:]
        func top(_ i: Int) -> Int { var i = i; while let k = root[i], k != i { i = k }; return i }
        for q in r.pieces where r.paints[q.paint].look == .rooms { for k in stride(from: q.first, to: q.first + q.count, by: 3) {
            let a = Int(all[k]), b = Int(all[k + 1]), c = Int(all[k + 2]); for i in [a, b, c] where root[i] == nil { root[i] = i }
            let t = top(a); root[top(b)] = t; root[top(c)] = t
        } }
        var sets: [Int: [Int]] = [:]; for i in root.keys { sets[top(i), default: []].append(i) }
        return sets.values.compactMap { ids in
            let at = ids.map { i -> V3 in let v = p.loadUnaligned(fromByteOffset: i * 28, as: MTLPackedFloat3.self); return V3(v.x, v.y, v.z) }, uv = ids.map { p.loadUnaligned(fromByteOffset: $0 * 28 + 16, as: SIMD2<Float>.self) }
            let cell = Int(uv[0].x), lit = Int(uv[0].y.rounded(.down)); guard cell < 32, uv.allSatisfy({ Int($0.x) == cell && Int($0.y.rounded(.down)) == lit }) else { return nil }            // homes only
            let lo = at.reduce(at[0], simd_min), hi = at.reduce(at[0], simd_max), size = hi - lo, u = uv.map { $0.x - Float(cell) }, v = uv.map { $0.y - Float(lit) }
            let wide = simd_length(SIMD2(size.x, size.y)); guard wide > 0.5, wide < 2.6, size.z > 0.7 else { return nil }
            let m = p.loadUnaligned(fromByteOffset: ids[0] * 28 + 12, as: SIMD4<Int8>.self)
            return Pane(ids: ids, at: (lo + hi) / 2, n: simd_normalize(V3(Float(m.x), Float(m.y), 0) + V3(1e-5, 0, 0)), wide: u.max()! - u.min()!, high: size.z, left: u.min()!, floor: v.min()!, was: lit, lit: lit)
        }
    }
    private func write(_ r: Room, _ p: inout Pane, lit: Int, who: Int) {
        let d = SIMD2<Float>(Float(64 * (who - p.who)), Float(lit - p.lit)), ids = p.ids; guard d != .zero else { return }
        r.edit(ids.map { $0 * 28 + 16 }) { m in for i in ids { let a = i * 28 + 16; m.storeBytes(of: m.loadUnaligned(fromByteOffset: a, as: SIMD2<Float>.self) + d, toByteOffset: a, as: SIMD2<Float>.self) } }
        p.lit = lit; p.who = who
    }
    /// still: a story is running, and nothing in the houses draws the eye. Whoever is there goes.
    func step(_ dt: Float, eye: V3, look: V3, tiles: [String: Room], still: Bool) {
        for n in panes.keys where tiles[n] == nil { panes[n] = nil; rooms[n] = nil; for k in guests.indices where guests[k]?.tile == n { guests[k] = nil } }
        if let (n, r) = tiles.first(where: { rooms[$0.key] != ObjectIdentifier($0.value) }) {          // one block at a time, away from the picture: a big one takes milliseconds
            rooms[n] = ObjectIdentifier(r); panes[n] = nil; for k in guests.indices where guests[k]?.tile == n { guests[k] = nil }
            DispatchQueue.global(qos: .utility).async { [weak self] in let l = Self.read(r); DispatchQueue.main.async { if let self, self.rooms[n] == ObjectIdentifier(r) { self.panes[n] = l } } }
        }
        /// The windows that turn to the player, near enough to see and too far to look in.
        func seen(_ far: ClosedRange<Float>, _ ok: (Pane) -> Bool) -> [(String, Int)] {
            var a: [(String, Int)] = []
            for (n, l) in panes { for (i, p) in l.enumerated() { let q = eye - p.at, d = simd_length(q); if far.contains(d), simd_dot(q, p.n) > d * 0.35, simd_dot(q, look) < -d * 0.5, p.who < 0, ok(p) { a.append((n, i)) } } }
            return a
        }
        next -= dt; visit -= dt
        if level > 0, !still, next < 0 {
            next = .random(in: 5...17)
            let near = seen(12...110) { _ in true }, on = near.filter { panes[$0.0]![$0.1].lit > 0 }, share = Float(on.count) / Float(max(1, near.count)), out = Float.random(in: 0..<1) < simd_clamp(0.5 + (share - 0.27) * 3, 0.1, 0.9)
            if let k = (out ? on : near.filter { panes[$0.0]![$0.1].lit == 0 }).randomElement(), let r = tiles[k.0] { let p = panes[k.0]![k.1], to = out ? 0 : p.was > 0 ? p.was : [3, 4, 4, 5].randomElement()!; write(r, &panes[k.0]![k.1], lit: to, who: -1); told?("lamp \(out ? "off" : "on") \(k.0) \(p.at)") }
        }
        if level > 1, !still, visit < 0, let g = guests.firstIndex(where: { $0 == nil }) {
            visit = .random(in: 14...40)
            if let k = seen(10...60, { $0.wide * 3.6 > 0.8 && $0.high > 0.9 && $0.at.z > eye.z + 1.2 && simd_distance(SIMD2($0.at.x, $0.at.y), Self.theatre) > Self.away }).randomElement(), let r = tiles[k.0] { enter(g, k.0, k.1, r) }
        }
        for g in guests.indices { guard var q = guests[g], let r = tiles[q.tile] else { continue }
            q.t += dt; let v: Float = 0.62 / 3.6
            switch q.state {
            case 0, 2:
                let to = q.state == 0 ? q.goal : q.from, d = to - q.x, s = min(abs(d), v * dt); q.x += d < 0 ? -s : s; q.steps += s * 3.6; q.side = d < 0 ? -1 : 1; q.turn += (1 - q.turn) * min(1, dt * 4); q.arm += -q.arm * min(1, dt * 3)
                if abs(d) < 0.004 { if q.state == 0 { q.state = 1; q.t = 0 } else { write(r, &panes[q.tile]![q.pane], lit: q.off && !still ? 0 : panes[q.tile]![q.pane].lit, who: -1); told?("gone \(q.tile)"); guests[g] = nil; continue } }
            default:
                q.turn += (0.12 - q.turn) * min(1, dt * 2.5); let up: Float = q.t > q.lifts && q.t < q.lifts + 3.5 ? 1 : 0; q.arm += (up - q.arm) * min(1, dt * 2.6)
                if q.t > q.stays || still || level < 2 { q.state = 2 }
            }
            guests[g] = q
        }
        func now(_ k: Int) -> Stander { guests[k].map { Stander(at: V4($0.x, $0.deep, $0.turn * $0.side, $0.arm), how: V4($0.seed, 1, $0.steps, $0.tall)) } ?? Stander() }
        standers = (now(0), now(1))
    }
    private func enter(_ g: Int, _ tile: String, _ i: Int, _ r: Room) {
        let p = panes[tile]![i], side: Float = Bool.random() ? 1 : -1
        write(r, &panes[tile]![i], lit: p.lit > 0 ? p.lit : 4, who: g)
        let last = guests.compactMap { $0 }.first.map { Int($0.seed * 2.999) }, seed = (Float([0, 1, 2].filter { $0 != last }.randomElement()!) + .random(in: 0.05...0.95)) / 3          // never the same one twice at a time
        guests[g] = Guest(tile: tile, pane: i, x: side > 0 ? 0.03 : 0.97, goal: p.left + p.wide * .random(in: 0.30...0.70), from: Bool.random() ? 0.03 : 0.97, side: side, deep: .random(in: 0.16...0.42), stays: .random(in: 7...22), lifts: .random(in: 2...9), seed: seed, tall: seed > 0.33 && seed < 0.67 ? .random(in: 1.56...1.70) : .random(in: 1.68...1.84), off: Float.random(in: 0..<1) < 0.4)
        told?("somebody \(tile) \(p.at) n \(p.n) wide \(p.wide * 3.6) deep \(guests[g]!.deep) goal \(guests[g]!.goal)")
    }
    /// For pictures: somebody stands in the window nearest to that place.
    func pose(_ at: V3, tiles: [String: Room], x: Float, deep: Float, turn: Float, arm: Float, seed: Float = 0.1) {
        for (n, r) in tiles where rooms[n] != ObjectIdentifier(r) { panes[n] = Self.read(r); rooms[n] = ObjectIdentifier(r) }
        guard let k = panes.flatMap({ n, l in l.indices.map { (n, $0) } }).min(by: { simd_distance(panes[$0.0]![$0.1].at, at) < simd_distance(panes[$1.0]![$1.1].at, at) }), let r = tiles[k.0] else { return }
        let p = panes[k.0]![k.1]; write(r, &panes[k.0]![k.1], lit: p.lit > 0 ? p.lit : 4, who: 0); standers.0 = Stander(at: V4(p.left + p.wide * x, deep, turn, arm), how: V4(seed, 1, 0.2, seed > 0.33 && seed < 0.66 ? 1.64 : 1.75))
        if told != nil { told?("posed \(k.0) \(p.at) n \(p.n) wide \(p.wide * 3.6) high \(p.high)"); told = nil }
    }
}
