import Metal
import simd

/// Lighter versions of a mesh for when it is far off, in a puddle or only casting a shadow. The corners stay where they are and
/// keep their light and pictures; those within `cell` of each other become one, and what is smaller than that is gone.
enum Thin {
    private struct Key: Hashable { var at: SIMD3<Int32>, part: Int32, side: Int8 }

    static func out(_ at: [V3], _ n: [V3], _ lists: [[UInt32]], cell: Float) -> [[UInt32]] {
        // which corners hang together: a seam in the pictures must stay a seam
        var root = [Int32](0..<Int32(at.count))
        func top(_ i: Int32) -> Int32 { var i = i; while root[Int(i)] != i { root[Int(i)] = root[Int(root[Int(i)])]; i = root[Int(i)] }; return i }
        for l in lists { for t in stride(from: 0, to: l.count - 2, by: 3) { let a = top(Int32(l[t])), b = top(Int32(l[t + 1])); root[Int(b)] = a; let c = top(Int32(l[t + 2])); root[Int(c)] = a } }
        let box = at.map { SIMD3<Int32>(($0 / cell).rounded(.down)) }
        // one place for each cell, so that pieces either side of a seam still meet
        var sum: [SIMD3<Int32>: V4] = [:]
        for (i, b) in box.enumerated() { sum[b, default: .zero] += V4(at[i], 1) }
        var best: [Key: (UInt32, Float)] = [:]
        func key(_ i: Int) -> Key {
            let a = simd_abs(n[i]), k = a.x > a.y && a.x > a.z ? 0 : a.y > a.z ? 1 : 2
            return Key(at: box[i], part: top(Int32(i)), side: Int8(k * 2 + (n[i][k] < 0 ? 1 : 0)))
        }
        for i in at.indices {
            let s = sum[box[i]]!, d = simd_distance_squared(at[i], s.xyz / s.w), k = key(i)
            if let was = best[k], was.1 <= d { continue }
            best[k] = (UInt32(i), d)
        }
        return lists.map { l in
            var o: [UInt32] = []
            for t in stride(from: 0, to: l.count - 2, by: 3) {
                let a = Int(l[t]), b = Int(l[t + 1]), c = Int(l[t + 2])
                if box[a] == box[b] || box[b] == box[c] || box[a] == box[c] { continue }
                o += [best[key(a)]!.0, best[key(b)]!.0, best[key(c)]!.0]
            }
            return o
        }
    }
}
