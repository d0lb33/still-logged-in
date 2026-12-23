import Foundation
import Metal
import simd

// Arms, hands and fingers of somebody who sits, and the sleeves that go with them.
//
//   let limbs = Limbs(folder: packs/city/things/sam_seat, room: city.things["sam_seat"], library: library)      // nil where there is no moves.json
//   limbs.right = limbs.act("talk", .right)          // or anything between two: Limb.mix(a, b, 0.4)
//   limbs.write(commands)                            // once a picture, before anything draws him
//
// The wrist and the hand say where; shoulder, elbow and the turning of the forearm follow, as they do in anybody. Metres, the car's own space (nose at -y, his left at +x).
struct Limb {
    enum Side: Int { case right, left }
    var hand: simd_quatf, wrist: V3, pole: V3, lift: Float, fwd: Float, fingers: [simd_quatf]

    static func mix(_ a: Limb, _ b: Limb, _ k: Float) -> Limb {
        if k <= 0 { return a }; if k >= 1 { return b }
        return Limb(hand: simd_slerp(a.hand, b.hand, k), wrist: a.wrist + (b.wrist - a.wrist) * k, pole: a.pole + (b.pole - a.pole) * k, lift: a.lift + (b.lift - a.lift) * k, fwd: a.fwd + (b.fwd - a.fwd) * k,
                    fingers: zip(a.fingers, b.fingers).map { simd_slerp($0, $1, k) })
    }
}

final class Limbs {
    private struct File: Decodable {
        struct Arm: Decodable { let features: [[Float]], spread: Float, solve: [[Float]], clav, shoulder, elbow, mid, wrist, chest: [Float], rest: [String: [Float]], handrest: [[Float]], turns: [String: [[Float]]] }
        struct Act: Decodable { let hand: [[Float]], wrist: [Float], pole: [Float], lift, fwd: Float, shape: String }
        let chest: [[Float]], restchest: [Float], handjoints: [[Float]], parents: [Int], arms: [String: Arm], acts: [String: [String: Act]], shapes: [String: [[Float]]], folds: [String]
    }
    private struct Arm {
        var features: [[Float]], spread: Float, solve: [[Float]], home: [String: V3], turn: [String: float3x3], rest: [String: V3], handrest: float3x3, up: Float, fore: Float, clav: V3, lap: Limb
    }
    private struct U { var points: UInt32 = 0, folds: UInt32 = 0, hand: UInt32 = 11, pad: UInt32 = 0, share: (V4, V4, V4, V4, V4, V4, V4, V4) = (.zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero), lift = V4() }
    private struct Bone { var q = V4(0, 0, 0, 1), d = V4() }

    var right: Limb, left: Limb
    private(set) var acts: [String: (Limb, Limb)] = [:]
    let shapes: [String: [simd_quatf]]
    private(set) var elbows = (V3(), V3())
    private let room: Room, pipe: MTLComputePipelineState, points: MTLBuffer, folds: MTLBuffer, joints: [V3], parents: [Int], chest: float3x3
    private var arms: [Arm] = [], ring: [MTLBuffer] = [], palette: [MTLBuffer] = [], slot = 0, u = U()
    var memory: Int { ([points, folds] + ring + palette).reduce(0) { $0 + $1.allocatedSize } }

    init?(folder: URL, room: Room, library: MTLLibrary) {
        let device = library.device
        guard let j = try? JSONDecoder().decode(File.self, from: Data(contentsOf: folder.appendingPathComponent("moves.json"))), let raw = try? Data(contentsOf: folder.appendingPathComponent("moves.bin")), raw.count > 12,
              let f = library.makeFunction(name: "limbs"), let p = try? device.makeComputePipelineState(function: f) else { return nil }
        let (n, k) = raw.withUnsafeBytes { (Int($0.loadUnaligned(as: UInt32.self)), Int($0.loadUnaligned(fromByteOffset: 4, as: UInt32.self))) }
        guard k <= 8, raw.count == 12 + n * 16 + n * k * 10 else { return nil }
        func buffer(_ at: Int, _ size: Int) -> MTLBuffer { raw.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress! + at, length: size, options: .storageModeShared)! } }
        let highest = raw.withUnsafeBytes { b in (0..<n).map { b.loadUnaligned(fromByteOffset: 12 + $0 * 16, as: UInt32.self) }.max() ?? 0 }
        guard Int(highest) < room.vertices else { return nil }                                        // made for another body
        (self.room, pipe, points, folds) = (room, p, buffer(12, n * 16), buffer(12 + n * 16, n * k * 10))
        (joints, parents, shapes) = (j.handjoints.map(Self.v), j.parents, j.shapes.mapValues { $0.map { simd_quatf(ix: $0[1], iy: $0[2], iz: $0[3], r: $0[0]) } })
        chest = Self.m(j.chest)
        u.points = UInt32(n); u.folds = UInt32(k)
        let shapes = shapes
        func limb(_ a: File.Act, _ s: Limb.Side) -> Limb { Limb(hand: simd_quatf(s == .right ? Self.m(a.hand) : Self.m(a.hand) * float3x3(diagonal: V3(-1, 1, 1))), wrist: Self.v(a.wrist), pole: Self.v(a.pole), lift: a.lift, fwd: a.fwd, fingers: shapes[a.shape] ?? shapes["easy"]!) }
        for (n, a) in j.acts { if let r = a["R"], let l = a["L"] { acts[n] = (limb(r, .right), limb(l, .left)) } }
        guard let lap = acts["lap"], let r = j.arms["R"], let l = j.arms["L"] else { return nil }
        (right, left) = lap
        for (a, lap) in [(r, lap.0), (l, lap.1)] {
            let rest = a.rest.mapValues(Self.v)
            arms.append(Arm(features: a.features, spread: a.spread, solve: a.solve, home: ["clav": Self.v(a.clav), "shoulder": Self.v(a.shoulder), "elbow": Self.v(a.elbow), "mid": Self.v(a.mid), "wrist": Self.v(a.wrist)], turn: a.turns.mapValues(Self.m), rest: rest, handrest: Self.m(a.handrest),
                            up: simd_distance(rest["elbow"]!, rest["shoulder"]!), fore: simd_distance(rest["wrist"]!, rest["elbow"]!), clav: Self.v(a.clav), lap: lap))
        }
        for _ in 0..<3 {
            ring.append(device.makeBuffer(bytes: room.mesh.contents(), length: room.vertices * 28, options: .storageModeShared)!)
            palette.append(device.makeBuffer(length: 45 * MemoryLayout<Bone>.stride, options: .storageModeShared)!)
        }
    }
    private static func v(_ a: [Float]) -> V3 { V3(a[0], a[1], a[2]) }
    private static func m(_ a: [[Float]]) -> float3x3 { float3x3(rows: a.map(v)) }
    func act(_ n: String, _ s: Limb.Side) -> Limb { let a = acts[n] ?? acts["lap"]!; return s == .right ? a.0 : a.1 }

    private static func axes(_ q: simd_quatf, _ s: Limb.Side) -> float3x3 { s == .right ? float3x3(q) : float3x3(q) * float3x3(diagonal: V3(-1, 1, 1)) }
    private static func frame(_ d: V3, _ h: V3) -> float3x3 { let d = simd_normalize(d), h = simd_normalize(h - d * simd_dot(h, d)); return float3x3(h, simd_cross(d, h), d) }
    private static func bone(_ r: float3x3, from a: V3, to b: V3) -> Bone {                              // x -> r (x - a) + b
        var q = simd_quatf(r).vector; if q.w < 0 { q = -q }
        let t = b - r * a
        return Bone(q: q, d: 0.5 * V4(q.w * t + simd_cross(t, q.xyz), -simd_dot(t, q.xyz)))
    }

    /// One arm: its bones from the lap to here, and how near it is to each position the cloth was tried in.
    private func solve(_ s: Limb.Side, _ l: Limb, _ to: UnsafeMutablePointer<Bone>) -> [Float] {
        let a = arms[s.rawValue], i = 1 + s.rawValue * 5
        let r = a.rest["shoulder"]! - a.rest["clav"]!, lean = chest * simd_float3x3(simd_quatf(from: simd_normalize(r), to: simd_normalize(r + V3(0, -l.fwd, l.lift)))), shoulder = a.clav + lean * r
        let d = l.wrist - shoulder, long = min(simd_length(d), (a.up + a.fore) * 0.9995), way = simd_normalize(d), x = (a.up * a.up - a.fore * a.fore + long * long) / (2 * long), h = sqrt(max(a.up * a.up - x * x, 1e-10))
        let pole = simd_normalize(l.pole - way * simd_dot(l.pole, way)), elbow = shoulder + way * x + pole * h, wrist = shoulder + way * long
        let d0 = a.rest["elbow"]! - a.rest["shoulder"]!, e0 = a.rest["wrist"]! - a.rest["elbow"]!, d1 = elbow - shoulder, e1 = wrist - elbow, h0 = simd_cross(d0, e0), h1 = simd_cross(d1, e1)
        let up = Self.frame(d1, h1) * Self.frame(d0, h0).transpose, fore = Self.frame(e1, h1) * Self.frame(e0, h0).transpose, hand = Self.axes(l.hand, s) * a.handrest.transpose
        let k = simd_normalize(e1), q = simd_quatf(hand * fore.transpose); var twist = 2 * atan2(simd_dot(q.imag, k), q.real); twist -= 2 * .pi * (twist / (2 * .pi)).rounded()
        let turn = float3x3(simd_quatf(angle: 0.62 * twist, axis: k)) * fore, mid = (elbow + wrist) / 2
        let now = [("clav", lean, a.clav), ("up", up, shoulder), ("fore", fore, elbow), ("turn", turn, mid), ("hand", hand, wrist)], was = ["clav": "clav", "up": "shoulder", "fore": "elbow", "turn": "mid", "hand": "wrist"]
        for (k, (n, m, p)) in now.enumerated() { to[i + k] = Self.bone(m * a.turn[n]!.transpose, from: a.home[was[n]!]!, to: p) }
        if s == .right { elbows.0 = elbow } else { elbows.1 = elbow }
        // The fingers, in the right hand's own space. The left hand's axes also begin at the thumb: they are a right hand's in a looking-glass, and `hand` holds them turned over, as only a true turn can be mixed with another.
        func chain(_ f: [simd_quatf]) -> [(simd_quatf, V3)] {
            var o = [(simd_quatf, V3)](repeating: (simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), .zero), count: 19)
            for j in 2..<19 { let (m, t) = o[parents[j]], q = m * f[j - 2]; o[j] = (q, m.act(joints[j]) + t - q.act(joints[j])) }
            return o
        }
        let c1 = chain(l.fingers), c0 = chain(a.lap.fingers), W = Self.axes(l.hand, s), W0 = Self.axes(a.lap.hand, s), at = 11 + s.rawValue * 17
        for j in 2..<19 { to[at + j - 2] = Self.bone(W * float3x3(c1[j].0) * float3x3(c0[j].0).transpose * W0.transpose, from: W0 * c0[j].1 + a.lap.wrist, to: W * c1[j].1 + wrist) }
        // how near to each position
        let f: [Float] = [simd_normalize(d1), simd_normalize(e1)].flatMap { [$0.x, $0.y, $0.z] } + [twist / (.pi / 2)] + { [$0.x, $0.y, $0.z] }((shoulder - a.home["shoulder"]!) / 0.10)
        let near = a.features.map { g in exp(-zip(f, g).reduce(Float(0)) { $0 + ($1.0 - $1.1) * ($1.0 - $1.1) } / a.spread) }
        var w = a.solve.map { row in max(0, zip(row, near).reduce(Float(0)) { $0 + $1.0 * $1.1 }) }
        let sum = w.reduce(0, +); if sum > 1 { w = w.map { $0 / sum } }
        return Array(w.dropFirst())
    }

    /// Once a picture. At most three pictures may be on their way.
    func write(_ c: MTLCommandBuffer) {
        slot = (slot + 1) % 3
        let b = palette[slot].contents().bindMemory(to: Bone.self, capacity: 45)
        b[0] = Bone()
        let r = solve(.right, right, b), l = solve(.left, left, b)
        let many = Int(u.folds); withUnsafeMutableBytes(of: &u.share) { let p = $0.bindMemory(to: V4.self); for k in 0..<many { p[k] = V4(r[k], l[k], 0, 0) } }
        u.lift = V4(simd_smoothstep(0.02, 0.16, simd_distance(right.wrist, arms[0].lap.wrist)), simd_smoothstep(0.02, 0.16, simd_distance(left.wrist, arms[1].lap.wrist)), 0, 0)
        guard let e = c.makeComputeCommandEncoder() else { return }
        e.label = "limbs"
        e.setComputePipelineState(pipe)
        e.setBuffer(room.mesh, offset: 0, index: 0); e.setBuffer(ring[slot], offset: 0, index: 1); e.setBuffer(points, offset: 0, index: 2); e.setBuffer(folds, offset: 0, index: 3); e.setBuffer(palette[slot], offset: 0, index: 4)
        e.setBytes(&u, length: MemoryLayout<U>.stride, index: 5)
        e.dispatchThreads(MTLSize(width: Int(u.points), height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: pipe.threadExecutionWidth, height: 1, depth: 1))
        e.endEncoding()
        room.moved = ring[slot]
    }
    /// For the tests: the points as they are written now, in metres.
    func points(_ c: MTLCommandQueue) -> [V3] {
        let b = c.makeCommandBuffer()!; write(b); b.commit(); b.waitUntilCompleted()
        let p = ring[slot].contents(); return (0..<room.vertices).map { let q = p.loadUnaligned(fromByteOffset: $0 * 28, as: MTLPackedFloat3.self); return V3(q.x, q.y, q.z) }
    }
}
