import Foundation
import simd

/// What can be seen of a block from each spot in the city, worked out beforehand by tools/see.sh. A street hides most of what is behind it.
/// File: count, sum, w, h (UInt32), x, y, cell (Float), then w * h places in the list of bit sets (all ones = never looked from here), then the bit sets.
final class Sight {
    private let w: Int, h: Int, from: SIMD2<Float>, cell: Float, words: Int, place: [UInt32], bits: [UInt32]

    /// sum: the triangles of the block, so that an old file is never used with a new block.
    init?(_ url: URL, count: Int, sum: Int) {
        guard let d = try? Data(contentsOf: url), d.count >= 28 else { return nil }
        let head = d.withUnsafeBytes { b in (0..<7).map { b.loadUnaligned(fromByteOffset: $0 * 4, as: UInt32.self) } }
        w = Int(head[2]); h = Int(head[3]); words = (count + 31) / 32
        from = SIMD2(Float(bitPattern: head[4]), Float(bitPattern: head[5])); cell = Float(bitPattern: head[6])
        guard Int(head[0]) == count, Int(head[1]) == sum, w > 0, h > 0, w * h < 1_000_000, d.count % 4 == 0, d.count >= 28 + w * h * 4 else { return nil }
        let all: [UInt32] = d.withUnsafeBytes { b in (7..<d.count / 4).map { b.loadUnaligned(fromByteOffset: $0 * 4, as: UInt32.self) } }
        place = Array(all[0..<w * h]); bits = Array(all[(w * h)...])
        for p in place where p != .max { if (Int(p) + 1) * words > bits.count { return nil } }
    }

    /// nil: nothing is known, so draw it all.
    func seen(_ p: V3) -> ArraySlice<UInt32>? {
        let q = (SIMD2(p.x, p.y) - from) / cell
        guard q.x >= 0, q.y >= 0, Int(q.x) < w, Int(q.y) < h else { return nil }
        let k = place[Int(q.y) * w + Int(q.x)]
        return k == .max ? nil : bits[Int(k) * words..<(Int(k) + 1) * words]
    }
    /// What is seen from either place.
    func seen(_ a: V3, _ b: V3) -> [UInt32]? {
        guard let x = seen(a), let y = seen(b) else { return nil }
        return zip(x, y).map { $0 | $1 }
    }
}
