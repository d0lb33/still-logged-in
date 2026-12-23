import Foundation
import Metal
import simd

/// Things that stood fast in a block and do no more: their triangles leave the block's mesh and come back as a thing of their own, cut where it broke.
extension Room {
    /// Takes triangles out of the mesh for good. They stay in the list as nothing, so that every other number in it still holds.
    func erase(_ triangles: [UInt32]) {
        let list = (mesh.contents() + vertices * 28).assumingMemoryBound(to: UInt32.self)
        for t in triangles where Int(t) * 3 + 2 < (mesh.length - vertices * 28) / 4 { let k = Int(t) * 3; list[k + 1] = list[k]; list[k + 2] = list[k] }
    }

    /// What came out: a thing with the foot at its origin, in two parts, "stub" and "fall".
    struct Lifted {
        var room: Room
        /// Where the falling part can touch something, in the thing's own space; its middle; how it resists being turned, for each kilogram.
        var touch: [V3], middle: V3, turn: simd_float3x3, low: V3, high: V3
    }
    /// How it broke. cut: metres above the foot, less than nothing when the whole of it goes. ragged: cast iron. kink: pushed in at bumper height along `way`.
    /// open: above this it falls; between the two a broken piece of its own fits.
    struct Break { var cut: Float = -1, open: Float = -1, ragged: Float = 0, kink: Float = 0, way = SIMD2<Float>(0, 1) }

    /// The room lends its pictures and must still have these triangles.
    func lift(_ triangles: [UInt32], foot: V3, _ how: Break, white: MTLTexture) -> Lifted? {
        struct P { var p: V3, n: SIMD4<Int8>, t: SIMD2<Float>, l: SIMD2<UInt16> }
        let b = UnsafeRawPointer(mesh.contents()), list = (b + vertices * 28).assumingMemoryBound(to: UInt32.self)
        func point(_ i: Int) -> P {
            let q = b + i * 28, p = q.loadUnaligned(as: MTLPackedFloat3.self)
            return P(p: V3(p.x, p.y, p.z) - foot, n: q.loadUnaligned(fromByteOffset: 12, as: SIMD4<Int8>.self), t: q.loadUnaligned(fromByteOffset: 16, as: SIMD2<Float>.self), l: q.loadUnaligned(fromByteOffset: 24, as: SIMD2<UInt16>.self))
        }
        func mid(_ a: P, _ c: P, _ k: Float) -> P {
            let n = SIMD4<Float>(a.n) * (1 - k) + SIMD4<Float>(c.n) * k, l = SIMD2<Float>(a.l) * (1 - k) + SIMD2<Float>(c.l) * k
            return P(p: a.p + (c.p - a.p) * k, n: SIMD4<Int8>(Int8(n.x), Int8(n.y), Int8(n.z), a.n.w), t: a.t + (c.t - a.t) * k, l: SIMD2<UInt16>(UInt16(max(0, l.x)), UInt16(max(0, l.y))))
        }
        /// Both halves of a triangle that a surface runs through.
        func split(_ t: [P], _ f: (V3) -> Float) -> (under: [P], over: [P]) {
            let d = t.map { f($0.p) }
            if d.allSatisfy({ $0 <= 0 }) { return (t, []) }
            if d.allSatisfy({ $0 >= 0 }) { return ([], t) }
            var u: [P] = [], o: [P] = []
            for i in 0..<3 {
                let j = (i + 1) % 3
                if d[i] <= 0 { u.append(t[i]) }; if d[i] >= 0 { o.append(t[i]) }
                if d[i] * d[j] < 0 { let m = mid(t[i], t[j], d[i] / (d[i] - d[j])); u.append(m); o.append(m) }
            }
            func fan(_ q: [P]) -> [P] { q.count < 3 ? [] : (1..<q.count - 1).flatMap { [q[0], q[$0], q[$0 + 1]] } }
            return (fan(u), fan(o))
        }
        let edge = { (p: V3) -> Float in
            let a = atan2(p.y, p.x)
            return p.z - how.cut - how.ragged * (sin(a * 3 + 1.1) * 0.55 + sin(a * 7 + 0.4) * 0.45)
        }
        let rows: [Float] = how.kink > 0 ? [0.25, 0.42, 0.55, 0.68, 0.90] : []
        var parts: [[Int: [P]]] = [[:], [:]]                         // under and over the break, for each paint
        for t in triangles {
            let k = Int(t) * 3
            guard let q = pieces.first(where: { k >= $0.first && k < $0.first + $0.count }) else { continue }
            let whole = (0..<3).map { point(Int(list[k + $0])) }
            var over = whole
            if how.cut >= 0 {
                let s = split(whole, edge)
                if !s.under.isEmpty { parts[0][q.paint, default: []] += s.under }
                over = how.open > how.cut ? split(whole) { $0.z - how.open }.over : s.over
            }
            var bits = stride(from: 0, to: over.count, by: 3).map { Array(over[$0..<$0 + 3]) }
            for z in rows { bits = bits.flatMap { t -> [[P]] in let s = split(t) { $0.z - z }; return (s.under.isEmpty ? [] : stride(from: 0, to: s.under.count, by: 3).map { Array(s.under[$0..<$0 + 3]) }) + (s.over.isEmpty ? [] : stride(from: 0, to: s.over.count, by: 3).map { Array(s.over[$0..<$0 + 3]) }) } }
            for i in bits.indices { for j in 0..<3 where how.kink > 0 {
                // Folded where the bumper met it: that side is flat, the tube has gone wide, and the foot hangs back.
                let w = V3(how.way.x, how.way.y, 0), z = bits[i][j].p.z, near = max(0, 1 - abs(z - 0.55) / (z < 0.55 ? min(0.36, 0.55 - max(how.open, 0)) : 0.36)), along = simd_dot(bits[i][j].p, w)
                if z < 1.2 { bits[i][j].p += w * (how.kink * near - along * 0.42 * near * (along < 0 ? 1.2 : 0.4)) }
            } }
            if !bits.isEmpty { parts[1][q.paint, default: []] += bits.flatMap { $0 } }
        }
        guard !parts[1].isEmpty else { return nil }

        var points: [P] = [], order: [UInt32] = [], pieces: [Piece] = [], lo = V3(repeating: 1e9), hi = V3(repeating: -1e9)
        for (n, part) in parts.enumerated() { for (paint, tris) in part.sorted(by: { $0.key < $1.key }) {
            var a = V3(repeating: 1e9), z = V3(repeating: -1e9)
            for p in tris { a = simd_min(a, p.p); z = simd_max(z, p.p) }
            pieces.append(Piece(node: n + 1, paint: paint, first: order.count, count: tris.count, lo: a, hi: z))
            order += (0..<UInt32(tris.count)).map { UInt32(points.count) + $0 }; points += tris
        } }
        guard let m = mesh.device.makeBuffer(length: points.count * 28 + order.count * 4, options: .storageModeShared) else { return nil }
        for (i, p) in points.enumerated() {
            let q = m.contents() + i * 28
            q.storeBytes(of: MTLPackedFloat3Make(p.p.x, p.p.y, p.p.z), as: MTLPackedFloat3.self); q.storeBytes(of: p.n, toByteOffset: 12, as: SIMD4<Int8>.self)
            q.storeBytes(of: p.t, toByteOffset: 16, as: SIMD2<Float>.self); q.storeBytes(of: p.l, toByteOffset: 24, as: SIMD2<UInt16>.self)
        }
        order.withUnsafeBytes { (m.contents() + points.count * 28).copyMemory(from: $0.baseAddress!, byteCount: $0.count) }

        // Its weight lies in its skin.
        var sum: Float = 0, c = V3(), turn = simd_float3x3()
        var bits: [(V3, Float)] = []
        for tris in parts[1].values { for k in stride(from: 0, to: tris.count, by: 3) {
            let a = tris[k].p, b = tris[k + 1].p, d = tris[k + 2].p, w = simd_length(simd_cross(b - a, d - a)), g = (a + b + d) / 3
            sum += w; c += g * w; bits.append((g, w)); for p in [a, b, d] { lo = simd_min(lo, p); hi = simd_max(hi, p) }
        } }
        guard sum > 0 else { return nil }
        c /= sum
        for (g, w) in bits { let r = g - c, k = w / sum, l = simd_length_squared(r); turn += k * (simd_float3x3(diagonal: V3(repeating: l + 0.0004)) - simd_float3x3(columns: (r * r.x, r * r.y, r * r.z))) }
        // The points that stick out, slice by slice.
        var touch: [V3] = []
        let all = parts[1].values.flatMap { $0.map(\.p) }, n = max(2, min(20, Int((hi.z - lo.z) / 0.40)))
        for s in 0..<n {
            let a = lo.z + (hi.z - lo.z) * Float(s) / Float(n), z = lo.z + (hi.z - lo.z) * Float(s + 1) / Float(n), slab = all.filter { $0.z >= a - 1e-4 && $0.z <= z + 1e-4 }
            for d in [V3(1, 0, 0.1), V3(-1, 0, 0.1), V3(0, 1, 0.1), V3(0, -1, 0.1)] { if let p = slab.max(by: { simd_dot($0, d) < simd_dot($1, d) }), !touch.contains(where: { simd_distance_squared($0, p) < 0.0016 }) { touch.append(p) } }
        }
        return Lifted(room: Room(self, bare: white, mesh: m, vertices: points.count, pieces: pieces), touch: touch, middle: c, turn: turn, low: lo, high: hi)
    }
}
