import Foundation
import simd

/// The solid city from two small files: how high the ground is, how far the walls are, where the kerbs run and what lies underfoot.
final class CityGround: Ground {
    private let hill: [Float], hw: Int, hh: Int, hs: Float
    private var cells: Data
    private let plants: Data?
    private let w: Int, h: Int, cs: Float
    private let from: SIMD2<Float>, kerb: Float
    let reach: Float = 5.0

    init(folder: URL, plan: CityPlan) throws {
        from = SIMD2(plan.bounds[0], plan.bounds[1])
        kerb = plan.kerb
        let a = try Data(contentsOf: folder.appendingPathComponent("hill.bin"))
        let b = try Data(contentsOf: folder.appendingPathComponent("ground.bin"))
        func size(_ d: Data) -> (Int, Int) { d.withUnsafeBytes { $0.count < 8 ? (0, 0) : (Int($0.loadUnaligned(as: UInt32.self)), Int($0.loadUnaligned(fromByteOffset: 4, as: UInt32.self))) } }
        (hw, hh) = size(a)
        (w, h) = size(b)
        guard hw > 1, w > 1, a.count == 8 + hw * hh * 2, b.count == 8 + w * h * 3 else { throw PackFault.damaged("the city's ground") }
        plants = (try? Data(contentsOf: folder.appendingPathComponent("plants.bin"))).flatMap { [w, h] d in size(d) == (w, h) && d.count == 8 + w * h ? d : nil }
        let n = hw * hh
        hill = a.withUnsafeBytes { p in (0..<n).map { Float(Float16(bitPattern: p.loadUnaligned(fromByteOffset: 8 + $0 * 2, as: UInt16.self))) } }
        cells = b
        hs = (plan.bounds[2] - plan.bounds[0]) / Float(hw)
        cs = (plan.bounds[2] - plan.bounds[0]) / Float(w)
    }

    private func rise(_ p: SIMD2<Float>) -> Float {
        let q = simd_clamp((p - from) / hs - 0.5, SIMD2(0, 0), SIMD2(Float(hw) - 1.001, Float(hh) - 1.001))
        let i = Int(q.x), j = Int(q.y), u = q.x - Float(i), v = q.y - Float(j), k = j * hw + i
        return (hill[k] * (1 - u) + hill[k + 1] * u) * (1 - v) + (hill[k + hw] * (1 - u) + hill[k + hw + 1] * u) * v
    }
    /// One of the bytes, smoothed between cells, and which way it grows.
    private func read(_ p: SIMD2<Float>, _ c: Int) -> (v: Float, grow: SIMD2<Float>) {
        let q = simd_clamp((p - from) / cs - 0.5, SIMD2(0, 0), SIMD2(Float(w) - 1.001, Float(h) - 1.001))
        let i = Int(q.x), j = Int(q.y), u = q.x - Float(i), v = q.y - Float(j), k = 8 + (j * w + i) * 3 + c, r = w * 3
        return cells.withUnsafeBytes { b in
            let a = Float(b[k]), x = Float(b[k + 3]), y = Float(b[k + r]), z = Float(b[k + r + 3])
            return ((a * (1 - u) + x * u) * (1 - v) + (y * (1 - u) + z * u) * v, SIMD2((x - a) * (1 - v) + (z - y) * v, (y - a) * (1 - u) + (z - x) * u))
        }
    }

    func height(_ p: SIMD2<Float>) -> Float { rise(p) + (read(p, 1).v > 128 ? kerb : 0) }
    /// Metres into the road (negative) or off it, up to about 2.5 either way.
    func edge(_ p: SIMD2<Float>) -> Float { (read(p, 1).v - 128) * 0.02 }
    func normal(_ p: SIMD2<Float>) -> SIMD3<Float> {
        let d: Float = 0.7
        return simd_normalize(SIMD3((rise(p - SIMD2(d, 0)) - rise(p + SIMD2(d, 0))) / (2 * d), (rise(p - SIMD2(0, d)) - rise(p + SIMD2(0, d))) / (2 * d), 1))
    }
    func surface(_ p: SIMD2<Float>) -> Surface {
        let q = simd_clamp((p - from) / cs, SIMD2(0, 0), SIMD2(Float(w) - 1, Float(h) - 1))
        return Surface(rawValue: cells[cells.startIndex + 8 + (Int(q.y) * w + Int(q.x)) * 3 + 2]) ?? .tar
    }
    func leaves(_ p: SIMD2<Float>) -> Float {
        guard let plants else { return 0 }
        let q = (p - from) / cs, i = Int(q.x), j = Int(q.y)
        return q.x >= 0 && q.y >= 0 && i < w && j < h ? Float(plants[plants.startIndex + 8 + j * w + i]) / 255 : 0
    }
    /// Something that stood here stands no more: at, how thick. What is left round it is worked out aside and put in a moment later.
    func forget(_ at: SIMD2<Float>, _ r: Float) {
        let n = Int((reach + r) / cs) + 2, q = (at - from) / cs - 0.5, i0 = max(0, Int(q.x) - 2 * n), j0 = max(0, Int(q.y) - 2 * n), i1 = min(w - 1, Int(q.x) + 2 * n), j1 = min(h - 1, Int(q.y) + 2 * n)
        guard i1 > i0, j1 > j0 else { return }
        let nw = i1 - i0 + 1, nh = j1 - j0 + 1, cs = cs, from = from, reach = reach
        var d = [Float](repeating: 0, count: nw * nh)
        for j in 0..<nh { for i in 0..<nw { d[j * nw + i] = Float(cells[cells.startIndex + 8 + ((j0 + j) * w + i0 + i) * 3]) * 0.02 } }
        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            func place(_ k: Int) -> SIMD2<Float> { from + (SIMD2(Float(i0 + k % nw), Float(j0 + k / nw)) + 0.5) * cs }
            // Whose nearest wall was the post itself? For those, every other place around that knows a wall says how far it is at most.
            var lost: [Int] = [], known: [(SIMD2<Float>, Float)] = []
            for k in d.indices {
                let l = max(0, simd_distance(place(k), at) - r)
                if d[k] < reach - 0.03, abs(l - d[k]) < 0.16 { lost.append(k) } else if d[k] < reach - 0.03 { known.append((place(k), d[k])) }
            }
            // those near a wall are enough: the others say nothing that these do not say better
            let rim = known.filter { $0.1 < 0.6 }, use = rim.isEmpty ? known : rim
            let new = lost.map { k -> (Int, UInt8) in let p = place(k); return (k, UInt8(min(250, use.reduce(reach) { min($0, $1.1 + simd_distance(p, $1.0)) } / 0.02))) }
            DispatchQueue.main.async {
                guard let self else { return }
                for (k, v) in new { self.cells[self.cells.startIndex + 8 + ((j0 + k / nw) * self.w + i0 + k % nw) * 3] = v }
            }
        }
    }
    func clear(_ p: SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>) {
        let (v, g) = read(p, 0), d = min(reach, v * 0.02), l = simd_length(g)
        if l > 0.05 { return (d, g / l) }
        if d >= reach { return (reach, .zero) }
        // Deep inside, or on a ridge between two walls: the way to the most room close by.
        var best = SIMD2<Float>(0, 1), most: Float = -1
        for r in [Float(0.5), 1.5, 4] {
            for k in 0..<12 {
                let a = Float(k) * .pi / 6, u = SIMD2(cos(a), sin(a)), m = read(p + u * r, 0).v
                if m > most { most = m; best = u }
            }
            if most > v + 3 { break }
        }
        return (d, best)
    }
    /// How far a cell is from being free, m, as less than nothing; free ones as they are.
    private func depth(_ i: Int, _ j: Int, _ b: UnsafeRawBufferPointer) -> Float {
        let v = b[8 + (j * w + i) * 3]
        if v > 0 { return Float(v) * 0.02 }
        var best: Float = 1.5
        for r in 1...6 where Float(r) * cs < best + 0.25 {
            for y in max(0, j - r)...min(h - 1, j + r) { for x in stride(from: i - r, through: i + r, by: abs(y - j) == r ? 1 : 2 * r) where x >= 0 && x < w {
                let k = b[8 + (y * w + x) * 3]
                if k > 0 { best = min(best, simd_length(SIMD2(Float(x - i), Float(y - j))) * cs - Float(k) * 0.02) }
            } }
        }
        return -max(best, 0)
    }
    func wall(_ p: SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>) {
        let (v, _) = read(p, 0)
        if v >= 14 { return clear(p) }                                       // no cell round it is inside anything
        let q = simd_clamp((p - from) / cs - 0.5, SIMD2(0, 0), SIMD2(Float(w) - 1.001, Float(h) - 1.001)), i = Int(q.x), j = Int(q.y), u = q.x - Float(i), t = q.y - Float(j)
        let c = cells.withUnsafeBytes { b in SIMD4(depth(i, j, b), depth(i + 1, j, b), depth(i, j + 1, b), depth(i + 1, j + 1, b)) }
        let d = (c.x * (1 - u) + c.y * u) * (1 - t) + (c.z * (1 - u) + c.w * u) * t, g = SIMD2((c.y - c.x) * (1 - t) + (c.w - c.z) * t, (c.z - c.x) * (1 - u) + (c.w - c.y) * u), l = simd_length(g)
        return l > 0.02 ? (d, g / l) : (d, clear(p).away)
    }
}
