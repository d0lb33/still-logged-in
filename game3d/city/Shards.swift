import Foundation
import Metal
import simd

/// What a crash throws on the road: splinters of glass and lens, bits of trim and filler, and what runs out. One small mesh for all of it, written only while something still flies.
final class Shards {
    typealias V2 = SIMD2<Float>
    typealias V3 = SIMD3<Float>
    typealias V4 = SIMD4<Float>
    struct Bit { var node: Int, at: V3, q: simd_quatf, v: V3, w: V3, high: Float, flies = true, age: Float = 0, turned = 0, light = false }        // light: a leaf, that sails
    /// Crumbs and coolant: a picture on the ground. w of the colour says which.
    struct Stain { var at: V3, yaw: Float, size: Float, much: Float, seed: Float, wet: Bool, grow: Float }
    private struct Shape { var points: [(p: V3, n: V3, rest: (UInt64, UInt32))], parts: [(paint: Int, list: [UInt32])], half: V3 }
    private var shapes: [Shape] = [], names: [String: Int] = [:]
    private var bits: [Bit] = [], rooms: [Room] = [], turn = 0, stale = 0, home = V3()
    private(set) var stains: [Stain] = []
    private static let most = 9000, cap = 160
    private var random = SystemRandomNumberGenerator()
    private var drip: Float = 0, leafPaint: Int?
    private static let greens = [V3(0.030, 0.052, 0.014), V3(0.048, 0.066, 0.020), V3(0.020, 0.036, 0.012), V3(0.085, 0.050, 0.020)]

    init?(_ city: City) {
        guard let r = city.things["debris"] else { return nil }
        let b = UnsafeRawPointer(r.mesh.contents()), list = (b + r.vertices * 28).assumingMemoryBound(to: UInt32.self)
        for (i, n) in r.nodeNames.enumerated() where n.hasPrefix("deb.") {
            var s = Shape(points: [], parts: [], half: .zero), seen: [UInt32: UInt32] = [:]
            for q in r.pieces where q.node == i {
                var l: [UInt32] = []
                for k in q.first..<q.first + q.count {
                    let v = list[k]
                    if seen[v] == nil {
                        seen[v] = UInt32(s.points.count)
                        let a = b + Int(v) * 28, p = a.loadUnaligned(as: MTLPackedFloat3.self), m = a.loadUnaligned(fromByteOffset: 12, as: SIMD4<Int8>.self)
                        s.points.append((V3(p.x, p.y, p.z), V3(Float(m.x), Float(m.y), Float(m.z)) / 127, (a.loadUnaligned(fromByteOffset: 16, as: UInt64.self), a.loadUnaligned(fromByteOffset: 24, as: UInt32.self))))
                        s.half = simd_max(s.half, abs(V3(p.x, p.y, p.z)))
                    }
                    l.append(seen[v]!)
                }
                s.parts.append((q.paint, l))
            }
            names[n] = shapes.count; shapes.append(s)
        }
        let flake = names["deb.paint1"].flatMap { shapes[$0].parts.first?.paint }
        for _ in 0..<3 {
            guard let m = r.mesh.device.makeBuffer(length: Self.most * 28 + Self.most * 8, options: .storageModeShared) else { return nil }
            let o = Room(r, bare: city.shelf.white, mesh: m, vertices: Self.most, pieces: [])
            for k in o.paints.indices { o.paints[k].u.emit = .zero; o.paints[k].u.emit.w = -1 }            // no lamp behind them any more
            // Leaves: three greens and a brown one, in the paint of a flake but dull.
            if let k = flake {
                leafPaint = o.paints.count
                for c in Self.greens { var p = r.paints[k]; p.u.color = V4(c, 0); p.u.rough = V4(0.55, 0.55, 0, 1); p.u.more = .zero; p.u.emit = .zero; p.u.emit.w = -1; o.paints.append(p) }
            }
            rooms.append(o)
        }
        if let l = leafPaint, let f = names["deb.paint1"].flatMap({ shapes[$0].points.first?.rest }) {
            for i in Self.greens.indices {
                let a: Float = [0.034, 0.026, 0.040, 0.030][i], b = a * [0.40, 0.50, 0.32, 0.45][i], up = a * 0.35
                let e = [V3(-a, 0, up), V3(-a * 0.1, b, 0.2 * up), V3(-a * 0.1, -b, 0.2 * up), V3(-a * 0.1, 0, 0), V3(a, 0, up * 0.8)], t: [UInt32] = [0, 3, 1, 0, 2, 3, 3, 4, 1, 3, 2, 4]
                var s = Shape(points: [], parts: [], half: V3(a, b, 0.004)); var list: [UInt32] = []
                for side in [Float(1), -1] { let n = UInt32(s.points.count); for p in e { s.points.append((p, simd_normalize(V3(p.x * -4, p.y * 6, 1)) * side, f)) }; for q in stride(from: 0, to: t.count, by: 3) { list += side > 0 ? [t[q] + n, t[q + 1] + n, t[q + 2] + n] : [t[q] + n, t[q + 2] + n, t[q + 1] + n] } }
                s.parts = [(l + i, list)]; names["leaf\(i)"] = shapes.count; shapes.append(s)
            }
        }
    }
    private func number(_ a: ClosedRange<Float>) -> Float { .random(in: a, using: &random) }

    /// what: the beginning of the names ("deb.glass"), at: the car's own metal there, v: how fast that went.
    func spill(_ what: String, _ n: Int, _ at: V3, _ v: V3, spread: Float = 0.12, burst: Float = 1.6) {
        let kinds = names.keys.filter { $0.hasPrefix(what) }.sorted()
        guard !kinds.isEmpty else { return }
        if bits.isEmpty || simd_distance(home, at) > 400 { bits = []; home = at }
        for _ in 0..<n {
            let s = names[kinds.randomElement(using: &random)!]!
            bits.append(Bit(node: s, at: at + V3(number(-1...1), number(-1...1), number(-0.5...0.5)) * spread, q: simd_quatf(angle: number(0...6.28), axis: simd_normalize(V3(number(-1...1), number(-1...1), number(-1...1)) + V3(0, 0, 0.01))),
                            v: v * number(0.25...1.0) + V3(number(-1...1), number(-1...1), number(0.1...1.1)) * burst, w: V3(number(-1...1), number(-1...1), number(-1...1)) * 18, high: shapes[s].half.z, light: what == "leaf"))
        }
        if bits.count > Self.cap { bits.removeFirst(bits.count - Self.cap) }
        stale = 3
    }
    func crumbs(_ at: V3, size: Float, much: Float) {
        stains.append(Stain(at: at, yaw: number(0...6.28), size: size, much: much, seed: number(0...1), wet: false, grow: 0))
        trim()
    }
    private func trim() { if stains.count > 48 { stains.removeFirst(stains.count - 48) } }
    /// It runs out under the car: a pool where it stands, drops along the way where it goes.
    func leak(_ at: V3, _ speed: Float, _ hard: Float, _ dt: Float) {
        guard hard > 0 else { return }
        if speed < 0.4 {
            if let i = stains.lastIndex(where: { $0.wet && $0.grow > 0 && simd_distance($0.at, at) < 0.5 }) { stains[i].size = min(0.62, stains[i].size + dt * 0.020 * hard); stains[i].much = min(1, stains[i].much + dt * 0.12) }
            else { stains.append(Stain(at: at, yaw: number(0...6.28), size: 0.16, much: 0.3, seed: number(0...1), wet: true, grow: 1)); trim() }
        } else {
            drip += dt * hard * (1.5 + min(6, speed) * 0.4)
            if drip > 1 { drip = 0; stains.append(Stain(at: at + V3(number(-0.2...0.2), number(-0.2...0.2), 0), yaw: number(0...6.28), size: number(0.05...0.16), much: number(0.5...0.9), seed: number(0...1), wet: true, grow: 0)); trim() }
        }
    }
    func clear() { bits = []; stains = []; stale = 3 }

    func step(_ dt: Float, on ground: CityGround) {
        guard bits.contains(where: { $0.flies }) else { return }
        stale = 3
        for i in bits.indices where bits[i].flies {
            var b = bits[i]
            b.age += dt
            if b.light { b.v *= exp(-dt * 2.6); b.v.z += 6 * dt }                                // the air carries it
            b.v.z -= 9.81 * dt; b.at += b.v * dt
            let s = simd_length(b.w)
            if s > 1e-3 { b.q = simd_normalize(simd_quatf(angle: s * dt, axis: b.w / s) * b.q) }
            let g = V2(b.at.x, b.at.y), z = ground.height(g) + b.high + 0.002
            if b.at.z < z {
                b.at.z = z
                let into = b.v.z
                b.v = V3(b.v.x * 0.72, b.v.y * 0.72, into < -0.7 ? -into * 0.28 : 0); b.w *= 0.6
                if simd_length(b.v) < 0.5 || b.age > 5 {                                          // lies flat on whichever side is nearer
                    let n = ground.normal(g), up = b.q.act(V3(0, 0, 1)), to = simd_dot(up, n) < 0 ? -n : n
                    b.q = simd_normalize(simd_quatf(from: up, to: to) * b.q); b.flies = false; b.v = .zero
                }
            }
            let c = ground.clear(g)
            if c.distance < 0.03 { let into = b.v.x * c.away.x + b.v.y * c.away.y; if into < 0 { b.v.x -= c.away.x * into * 1.3; b.v.y -= c.away.y * into * 1.3 } }
            if !(simd_length_squared(b.at) < 1e12) { b.flies = false; b.at = home }
            bits[i] = b
        }
    }

    func show(_ eye: V3, bodies: inout [Body], marks: inout [RoadMark], ground: CityGround) {
        for s in stains where simd_distance_squared(s.at, eye) < 45 * 45 {
            let g = V2(s.at.x, s.at.y), n = ground.normal(g), x = simd_normalize(simd_cross(V3(-sin(s.yaw), cos(s.yaw), 0), n)), y = simd_cross(n, x)
            marks.append(RoadMark(m: float4x4(V4(x * s.size, 0), V4(y * s.size, 0), V4(n, 0), V4(s.at.x, s.at.y, ground.height(g) + 0.009, 1)), color: V4(s.much, s.seed, s.size, s.wet ? 11 : 10)))
        }
        guard !bits.isEmpty, simd_distance_squared(home, eye) < 90 * 90 else { return }
        if stale > 0 { stale -= 1; turn = (turn + 1) % 3; write(rooms[turn]) }
        var m = matrix_identity_float4x4; m.columns.3 = V4(home, 1)
        bodies.append(Body(thing: "", m: m, own: rooms[turn]))
    }
    private func write(_ r: Room) {
        let b = r.mesh.contents()
        var n = 0, lists: [Int: [UInt32]] = [:], lo = V3(repeating: 1e9), hi = V3(repeating: -1e9)
        for t in bits.reversed() {                                  // the newest matter most, should the room run out
            let s = shapes[t.node]
            guard n + s.points.count <= Self.most else { break }
            let at = t.at - home, q = simd_float3x3(t.q)
            for (i, p) in s.points.enumerated() {
                let o = b + (n + i) * 28, w = q * p.p + at, d = q * p.n * 126
                lo = simd_min(lo, w); hi = simd_max(hi, w)
                o.storeBytes(of: MTLPackedFloat3Make(w.x, w.y, w.z), as: MTLPackedFloat3.self)
                o.storeBytes(of: SIMD4<Int8>(Int8(d.x), Int8(d.y), Int8(d.z), 0), toByteOffset: 12, as: SIMD4<Int8>.self)
                o.storeBytes(of: p.rest.0, toByteOffset: 16, as: UInt64.self); o.storeBytes(of: p.rest.1, toByteOffset: 24, as: UInt32.self)
            }
            for l in s.parts { lists[l.paint, default: []] += l.list.map { $0 + UInt32(n) } }
            n += s.points.count
        }
        let to = (b + Self.most * 28).assumingMemoryBound(to: UInt32.self)
        var first = 0, pieces: [Room.Piece] = []
        for (paint, l) in lists.sorted(by: { $0.key < $1.key }) where first + l.count <= Self.most * 2 {
            for (i, v) in l.enumerated() { to[first + i] = v }
            pieces.append(Room.Piece(node: 0, paint: paint, first: first, count: l.count, lo: lo, hi: hi)); first += l.count
        }
        r.pieces = pieces
    }
}
