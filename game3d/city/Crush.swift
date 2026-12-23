import Foundation
import simd

/// How one kind of car is put together: joints, and the bars between them. Made once and shared by every car of that kind.
/// Model space as in Car: metres, Z up, nose toward -Y, +X the car's left.
///
/// The joints stand in rows from bumper to bumper, five across, at three heights, with a roof on top of the middle rows. A cell between eight of them carries the metal you see.
final class Bones {
    typealias V3 = SIMD3<Float>
    /// What a kind of car is, for this purpose.
    struct Shape {
        var rows: [Float]                    // y of each row, front to back
        var half: [Float]                    // half its width there
        var low: [Float], mid: [Float], top: [Float]
        var roof: [Int: SIMD3<Float>]        // rows that carry a roof: y, z, half width. The rows just before and after carry the foot of the glass
        var crush: [Float]                   // N it takes to fold each gap between two rows end on
        var cell: ClosedRange<Int>           // rows of the part that must hold
        var across: Float = 1                // how hard it is to push a side in, against the player's car
        var mass: Float, middle: V3, engine: ClosedRange<Int>, engineMass: Float
        var columns = 5
        var hubs: [V3]                       // the middle of each wheel: fl fr rl rr
        var hubMass: Float = 34
        var cabin: Float = 0.40              // how far the part that holds can be pushed in, m
    }
    struct Beam { var a: Int32, b: Int32, k: Float, c: Float, press: Float, pull: Float, long: Float, tear: Float }
    let shape: Shape
    let at: [V3], mass: [Float]
    let beams: [Beam]
    /// Eight joints each, in the order x, then y, then z.
    let cells: [SIMD8<UInt16>]
    /// Outlines at three heights. Seen from above they go round against the clock, so the way out of an edge e is (e.y, -e.x).
    let rings: [[Int32]]
    /// Lines behind the skin, the same way round: what is met when everything before them is folded flat.
    let inner: [[Int32]]
    /// Every joint that can touch something, without repeats; and those of the part that holds.
    let skin: [Int32], core: [Int32]
    let coreMiddle: V3, total: Float
    /// How far each joint can be from where it belongs, m.
    let reach: [Float]
    let columns: Int
    /// From its middle to its further end.
    let long: Float

    init(_ s: Shape, rate: Float) {
        shape = s; columns = s.columns; long = max(abs(s.rows.first!), abs(s.rows.last!))
        let nx = s.columns, ny = s.rows.count
        var at: [V3] = [], roofAt: [Int: Int] = [:]
        func u(_ i: Int) -> Float { Float(i) / Float(nx - 1) * 2 - 1 }                   // -1...1
        for j in 0..<ny { for k in 0..<3 { for i in 0..<nx {
            var y = s.rows[j]
            // The nose and tail are rounded in plan.
            if j == 0 { y += 0.05 * u(i) * u(i) } else if j == ny - 1 { y -= 0.05 * u(i) * u(i) }
            at.append(V3(u(i) * s.half[j] * (k == 0 ? 0.95 : 1), y, [s.low, s.mid, s.top][k][j]))
        } } }
        for (j, r) in s.roof.sorted(by: { $0.key < $1.key }) {
            roofAt[j] = at.count
            for i in 0..<nx { at.append(V3(u(i) * r.z, r.x, r.y)) }
        }
        self.at = at
        let n = at.count
        func J(_ i: Int, _ j: Int, _ k: Int) -> Int { k < 3 ? (j * 3 + k) * nx + i : roofAt[j].map { $0 + i } ?? ((j * 3 + 2) * nx + i) }
        let roofs = s.roof.keys.sorted()

        var cells: [SIMD8<UInt16>] = []
        for j in 0..<ny - 1 { for k in 0..<3 {
            if k == 2 { guard let a = roofs.first, let b = roofs.last, j >= a - 1, j <= b else { continue } }
            for i in 0..<nx - 1 { cells.append(SIMD8((0..<8).map { q in UInt16(J(i + (q & 1), j + (q >> 1 & 1), k + (q >> 2 & 1))) })) }
        } }
        self.cells = cells

        // Weight: the engine in the nose, people and seats in the middle, wheels at their corners, the rest spread, then leaned until it balances where the car balances.
        var mass = [Float](repeating: 0, count: n)
        let people: Float = 170, share = at.map { $0.z > 1.1 ? Float(0.45) : 1 }, all = share.reduce(0, +)
        for q in 0..<n { mass[q] = (s.mass - s.engineMass - 4 * s.hubMass - people) * share[q] / all }
        func load(_ rows: ClosedRange<Int>, _ kg: Float) { let q = rows.flatMap { j in [0, 1].flatMap { k in (1..<nx - 1).map { J($0, j, k) } } }; for i in q { mass[i] += kg / Float(q.count) } }
        load(s.engine, s.engineMass); load(s.cell, people)
        for h in s.hubs { for q in (0..<ny * 3 * nx).sorted(by: { simd_distance_squared(at[$0], h) < simd_distance_squared(at[$1], h) }).prefix(4) { mass[q] += s.hubMass / 4 } }
        for _ in 0..<12 {
            let m = mass.reduce(0, +), c = zip(at, mass).reduce(V3()) { $0 + $1.0 * $1.1 } / m
            var iy: Float = 0, iz: Float = 0
            for q in 0..<n { iy += mass[q] * (at[q].y - c.y) * (at[q].y - c.y); iz += mass[q] * (at[q].z - c.z) * (at[q].z - c.z) }
            let ly = (s.middle.y - c.y) * m / iy, lz = (s.middle.z - c.z) * m / iz
            for q in 0..<n { mass[q] = max(1.6, mass[q] * (1 + simd_clamp(ly * (at[q].y - c.y), -0.5, 0.5)) * (1 + simd_clamp(lz * (at[q].z - c.z), -0.5, 0.5))) }
            let k = s.mass / mass.reduce(0, +)
            for q in 0..<n { mass[q] *= k }
        }
        self.mass = mass
        total = mass.reduce(0, +)

        // Bars. Each gap between two rows has a strength end on; it is shared out over the rails, the sills, the wings and the bonnet.
        var beams: [Beam] = [], seen = Set<UInt64>()
        func bar(_ a: Int, _ b: Int, _ press: Float, _ pull: Float, give: Float, tear: Float) {
            guard a != b, seen.insert(UInt64(min(a, b)) << 32 | UInt64(max(a, b))).inserted else { return }
            let l = simd_distance(at[a], at[b])
            guard l > 0.02 else { return }
            // Stiff enough to yield after `give` metres.
            beams.append(Beam(a: Int32(a), b: Int32(b), k: press / give, c: 0, press: press, pull: pull, long: l, tear: tear))
        }
        let sideways: Float = 26_000 * s.across
        // Doors have no beam in them: an old saloon. The pillar between them holds, the sill holds more.
        let pillar = (s.cell.lowerBound + s.cell.upperBound) / 2, soft = Self.door
        func leaf(_ i: Int, _ j: Int) -> Bool { (i == 0 || i == nx - 1) && j > s.cell.lowerBound && j < s.cell.upperBound && j != pillar }
        for j in 0..<ny {
            let held = s.cell.contains(j), hard: Float = held ? 2.6 : j < s.cell.lowerBound ? 0.55 + 0.35 * Float(j) / Float(max(1, s.cell.lowerBound)) : 0.6
            // across and up, in this row
            // (doors and wings give first, the floor and the tunnel hold; the beams behind the bumpers do not let themselves be pulled apart)
            let beam: Float = j == 1 || j == ny - 2 ? 3 : 1, lump: Float = s.engine.contains(j) ? 4 : 1
            for k in 0..<3 { for i in 0..<nx - 1 { let p = sideways * hard * [1.1, 0.8, 0.5][k] * (i > 0 && i < nx - 2 ? lump : held ? (k > 0 && leaf(i == 0 ? 0 : nx - 1, j) ? 0.03 * soft : 0.05) : 0.28); bar(J(i, j, k), J(i + 1, j, k), p, max(p * 1.5, 30_000) * (k < 2 ? beam : 1), give: 0.010, tear: 0.6) } }
            for k in 0..<2 { for i in 0..<nx {
                let q: Float = leaf(i, j) ? 0.25 * soft : 1; bar(J(i, j, k), J(i, j, k + 1), 14_000 * hard * q, 20_000 * hard * q, give: 0.008, tear: 0.8)
                if i + 1 < nx { let p: Float = held && (i == 0 || i == nx - 2) ? 3_000 * s.across * (leaf(i == 0 ? 0 : nx - 1, j) ? soft : 1) : 7_000 * hard; bar(J(i, j, k), J(i + 1, j, k + 1), p, 9_000 * hard, give: 0.010, tear: 0.9); bar(J(i + 1, j, k), J(i, j, k + 1), p, 9_000 * hard, give: 0.010, tear: 0.9) }
            } }
            guard j + 1 < ny else { continue }
            // end on
            let f = s.crush[j], whole = held && s.cell.contains(j + 1)
            let w = (0..<3 * nx).map { q -> Float in
                let k = q / nx, e = abs(u(q % nx)), rail = abs(e - 0.5) < 0.1 || nx < 5 && e < 0.1, edge = e > 0.9
                return k == 0 ? (rail ? 2.4 : edge ? 1.6 : 0.9) : k == 1 ? (rail ? 3.0 : edge ? 1.8 : 1.5) : (edge ? 1.3 : 0.5)
            }
            let sum = w.reduce(0, +)
            for k in 0..<3 { for i in 0..<nx { let p = f * 0.72 * w[k * nx + i] / sum, door = whole && k > 0 && (i == 0 || i == nx - 1)       // a door is hung in its frame, not welded to it
                bar(J(i, j, k), J(i, j + 1, k), p, door ? 22_000 * s.across * soft : p * 1.25, give: whole ? 0.008 : 0.012, tear: 0.55) } }
            // leaning ones, in the flats: they keep it square, and carry what is left
            let d = f * 0.28 / Float(8 * nx - 4) * 2.2
            for k in 0..<3 { for i in 0..<nx - 1 {
                let p = whole && (i == 0 || i == nx - 2) ? min(d, [4_000, 2_200, 1_500][k] * s.across) : d       // but a door is not a brace
                bar(J(i, j, k), J(i + 1, j + 1, k), p, p * 1.3, give: 0.012, tear: 0.7); bar(J(i + 1, j, k), J(i, j + 1, k), p, p * 1.3, give: 0.012, tear: 0.7)
            } }
            for k in 0..<2 { for i in 0..<nx { let d = whole && (i == 0 || i == nx - 1) ? min(d, 9_000 * s.across * soft) : d; bar(J(i, j, k), J(i, j + 1, k + 1), d, d * 1.3, give: 0.012, tear: 0.7); bar(J(i, j + 1, k), J(i, j, k + 1), d, d * 1.3, give: 0.012, tear: 0.7) } }
        }
        // The roof on its pillars.
        if let a = roofs.first, let b = roofs.last {
            for j in roofs {
                for i in 0..<nx { let edge = i == 0 || i == nx - 1; bar(J(i, j, 2), J(i, j, 3), edge ? 34_000 : 7_000, 36_000, give: 0.010, tear: 0.9) }
                for i in 0..<nx - 1 {
                    bar(J(i, j, 3), J(i + 1, j, 3), 16_000, 22_000, give: 0.010, tear: 0.8)
                    bar(J(i, j, 2), J(i + 1, j, 3), 14_000, 16_000, give: 0.010, tear: 0.9); bar(J(i + 1, j, 2), J(i, j, 3), 14_000, 16_000, give: 0.010, tear: 0.9)
                }
            }
            for j in (a - 1)...b { for i in 0..<nx {
                let edge = i == 0 || i == nx - 1
                bar(J(i, j, 3), J(i, j + 1, 3), edge ? 46_000 : 15_000, edge ? 46_000 : 18_000, give: 0.010, tear: 0.9)
                bar(J(i, j, 2), J(i, j + 1, 3), 15_000, 18_000, give: 0.010, tear: 0.9); bar(J(i, j + 1, 2), J(i, j, 3), 15_000, 18_000, give: 0.010, tear: 0.9)
                if i + 1 < nx { bar(J(i, j, 3), J(i + 1, j + 1, 3), 9_000, 12_000, give: 0.010, tear: 0.9); bar(J(i + 1, j, 3), J(i, j + 1, 3), 9_000, 12_000, give: 0.010, tear: 0.9) }
            } }
        }
        // Never stiffer than a step of time can follow, all the bars at one joint taken together: otherwise the crash would make energy out of nothing.
        var stiff = [Float](repeating: 0, count: n)
        for q in beams { stiff[Int(q.a)] += q.k; stiff[Int(q.b)] += q.k }
        let most = mass.indices.map { min(1, 0.7 * mass[$0] * rate * rate / stiff[$0]) }
        var slow = [Float](repeating: 0, count: n)
        for q in beams.indices {
            let a = Int(beams[q].a), b = Int(beams[q].b)
            beams[q].k *= min(most[a], most[b]); beams[q].c = 0.24 * (beams[q].k * min(mass[a], mass[b]) / 2).squareRoot()
            slow[a] += beams[q].c; slow[b] += beams[q].c
        }
        for q in beams.indices { let a = Int(beams[q].a), b = Int(beams[q].b); beams[q].c *= min(1, 0.45 * mass[a] * rate / slow[a], 0.45 * mass[b] * rate / slow[b]) }
        self.beams = beams

        // Outlines: along the nose from the right to the left, down the left side, along the tail, up the right side.
        rings = (0..<3).map { k in
            var r = (0..<nx).map { J($0, 0, k) }
            r += (1..<ny).map { J(nx - 1, $0, k) }
            r += (0..<nx - 1).reversed().map { J($0, ny - 1, k) }
            r += (1..<ny - 1).reversed().map { J(0, $0, k) }
            return r.map(Int32.init)
        }
        let c = s.cell
        inner = (0..<2).flatMap { k -> [[Int32]] in
            let nose = (1...c.lowerBound).map { j in (0..<nx).map { Int32(J($0, j, k)) } }, tail = (c.upperBound..<ny - 1).map { j in (0..<nx).reversed().map { Int32(J($0, j, k)) } }
            return nose + tail + (nx < 4 ? [] : [c.map { Int32(J(nx - 2, $0, k)) }, c.reversed().map { Int32(J(1, $0, k)) }])
        }
        skin = Array(Set(rings.flatMap { $0 } + roofs.flatMap { j in (0..<nx).map { Int32(J($0, j, 3)) } })).sorted()
        core = s.cell.flatMap { j in (0..<2).flatMap { k in (0..<nx).map { Int32(J($0, j, k)) } } }
        let held = Set(core)
        reach = at.indices.map { held.contains(Int32($0)) ? s.cabin : at[$0].z > 1.1 ? 0.55 : 1.7 }
        coreMiddle = core.reduce(V3()) { $0 + at[Int($1)] * mass[Int($1)] } / core.reduce(Float(0)) { $0 + mass[Int($1)] }
    }

    nonisolated(unsafe) static var nose: [Float] = [90_000, 190_000, 300_000, 440_000, 650_000]
    nonisolated(unsafe) static var door: Float = 0.35
    static let rate: Float = 240 * Float(Smash.looks)                                        // looks a second at the metal while it folds
    /// The player's car.
    static let halden = Bones(Shape(
        rows: [-2.385, -2.17, -1.86, -1.52, -1.14, -0.74, -0.24, 0.26, 0.74, 1.18, 1.56, 1.88, 2.18, 2.385],
        half: [0.80, 0.86, 0.865, 0.865, 0.865, 0.865, 0.865, 0.865, 0.865, 0.865, 0.865, 0.86, 0.85, 0.80],
        low: [0.36, 0.24, 0.20, 0.19, 0.18, 0.18, 0.18, 0.18, 0.18, 0.18, 0.20, 0.22, 0.26, 0.36],
        mid: [0.48, 0.52, 0.53, 0.54, 0.54, 0.54, 0.54, 0.54, 0.54, 0.54, 0.54, 0.54, 0.53, 0.48],
        top: [0.60, 0.80, 0.86, 0.89, 0.91, 0.93, 0.93, 0.93, 0.93, 0.93, 0.93, 0.92, 0.90, 0.60],
        roof: [6: V3(-0.12, 1.36, 0.62), 7: V3(0.30, 1.42, 0.63), 8: V3(0.76, 1.42, 0.62), 9: V3(1.10, 1.37, 0.61)],
        crush: Bones.nose + [2_000_000, 2_200_000, 2_200_000, 1_900_000, 700_000, 400_000, 240_000, 90_000],
        cell: 5...9, mass: 1340, middle: V3(0, -0.13, 0.53), engine: 2...4, engineMass: 190,
        hubs: [V3(0.71, -1.43, 0.31), V3(-0.71, -1.43, 0.31), V3(0.71, 1.22, 0.31), V3(-0.71, 1.22, 0.31)]), rate: rate)
}

extension Bones.Shape {
    /// The cars of the traffic, as city/frames.py measured them: three joints across, and somebody sits in them, so that less of the cabin gives.
    private struct Frame: Decodable { let rows, half, low, mid, top: [Float], roof: [String: [Float]], cell: [Int], mass: Float, hubs: [[Float]] }
    static func traffic(_ json: Data) -> [String: Bones.Shape] {
        ((try? JSONDecoder().decode([String: Frame].self, from: json)) ?? [:]).compactMapValues { f in
            let n = f.rows.count, k = f.mass / 1340, a = f.cell[0], b = f.cell[1]
            guard n <= 16, a >= 3, b < n - 1, f.hubs.count == 4 else { return nil }
            let nose: [Float] = [90_000, 210_000, 370_000, 600_000], tail: [Float] = [90_000, 240_000, 400_000, 600_000]
            let crush = (0..<n - 1).map { j in (j < a ? nose[min(3, 3 - (a - 1 - j))] : j < b ? 2_000_000 : tail[min(3, n - 2 - j)]) * k }
            let y = (f.hubs[0][1] + f.hubs[2][1]) / 2
            var roof: [Int: SIMD3<Float>] = [:]
            for (j, r) in f.roof { if let j = Int(j) { roof[j] = SIMD3(r[0], r[1], r[2]) } }
            return Bones.Shape(rows: f.rows, half: f.half, low: f.low, mid: f.mid, top: f.top, roof: roof, crush: crush, cell: a...b, across: max(1, k.squareRoot()), mass: f.mass, middle: SIMD3(0, y - 0.05, f.mid[a] + 0.02),
                               engine: 1...min(3, a - 1), engineMass: f.mass * 0.14, columns: 3, hubs: f.hubs.map { SIMD3($0[0], $0[1], $0[2]) }, hubMass: min(300, f.mass * 0.026), cabin: 0.18)
        }
    }
}

/// The metal of one car. Asleep it is a shape and costs nothing. In a crash every joint has a place and a speed of its own, and the bars between them bend, stay bent, harden and tear.
final class Crush {
    typealias V3 = SIMD3<Float>
    typealias V4 = SIMD4<Float>

    let bones: Bones
    private(set) var awake = false
    /// Where each joint is in the car's own space; w: how much the metal round it has been worked, 0 to about 1.
    private(set) var rest: [V4]
    /// How hard each joint has been rubbed and struck from outside so far, about 0 to 1.
    private(set) var rub: [Float]
    /// Counts up whenever the shape changes. 0: as new.
    private(set) var version = 0

    // the car as a stiff thing, read back from the part that holds
    private(set) var pose = simd_quatf(angle: 0, axis: V3(0, 0, 1)), place = V3(), velocity = V3(), turning = V3()

    private var home = V3()                  // while awake, places are counted from here, so that they stay exact far from the middle of the city
    let n: Int, count: Int
    let x: UnsafeMutablePointer<V4>, v: UnsafeMutablePointer<V4>        // x.w: worked; v.w: 1 / mass
    private let f: UnsafeMutablePointer<V4>
    private struct Live { var a: Int32, b: Int32, k: Float, c: Float, press: Float, pull: Float, long: Float, tear: Float, now: Float, split = false }     // now: how long it wants to be
    private let bars: UnsafeMutablePointer<Live>

    // what happened, since somebody last asked
    var folded: Float = 0                    // J that went into bending
    var struck: Float = 0, struckAt = V3()   // N s taken from outside; where, in the world
    var scraped: Float = 0                   // m/s of metal dragged along something
    var grind: (at: V3, way: V3, fast: Float)?      // where it was dragged along something hardest, for the sparks
    var peak: Float = 0                      // hardest slowing down of this crash, m/s2
    private(set) var torn = 0
    /// How stubborn the metal is this time. A knock at town speed leaves dents, not a folded nose; from about 26 mph on it is 1 and everything goes as it goes.
    private(set) var tough: Float = 1
    static func tough(_ v: Float) -> Float { let t = simd_clamp((v - 8.9) / 2.7, 0, 1); return t >= 1 ? 1 : 1 + 2.2 * (1 - t * t * (3 - 2 * t)) }
    private var calm: Float = 0, age: Float = 0, up: Float = 0

    init(_ b: Bones) {
        bones = b; n = b.at.count; count = b.beams.count
        rest = b.at.map { V4($0, 0) }; rub = [Float](repeating: 0, count: b.at.count)
        x = .allocate(capacity: n); v = .allocate(capacity: n); f = .allocate(capacity: n); bars = .allocate(capacity: count)
        x.initialize(repeating: V4(), count: n); v.initialize(repeating: V4(), count: n); f.initialize(repeating: V4(), count: n)
        lay()
    }
    deinit { x.deallocate(); v.deallocate(); f.deallocate(); bars.deallocate() }
    private func lay() { for (i, q) in bones.beams.enumerated() { (bars + i).initialize(to: Live(a: q.a, b: q.b, k: q.k, c: q.c, press: q.press, pull: q.pull, long: q.long, tear: q.tear, now: q.long)) } }

    /// As it left the factory.
    func mend() {
        awake = false; version = 0; torn = 0; folded = 0; struck = 0; peak = 0; scraped = 0
        rest = bones.at.map { V4($0, 0) }; rub = rub.map { _ in 0 }
        lay()
    }

    // MARK: from a stiff car to a soft one, and back

    /// at: the centre of mass, in the world.
    func loosen(_ v: Float) { tough = min(tough, Self.tough(v)) }
    /// hard: how fast it runs into something, m/s.
    func wake(at p: V3, _ q: simd_quatf, velocity u: V3, turning w: V3, hard: Float = 99) {
        tough = Self.tough(hard); awake = true; paired = false; calm = 0; age = 0; up = 0; peak = 0; struck = 0; struckAt = V3()
        home = V3(p.x.rounded(), p.y.rounded(), p.z.rounded())
        let c = p - home, m = bones.shape.middle
        for i in 0..<n {
            let r = q.act(V3(rest[i].x, rest[i].y, rest[i].z) - m)
            x[i] = V4(c + r, rest[i].w)
            v[i] = V4(u + simd_cross(w, r), 1 / bones.mass[i])
        }
        (pose, place, velocity, turning) = (q, p, u, w)
    }
    /// Where the stiff car is, while it is one: Smash looks whether it is about to meet something.
    func stand(at p: V3, _ q: simd_quatf, velocity u: V3, turning w: V3) { if !awake { (pose, place, velocity, turning) = (q, p, u, w) } }
    func wake(hard: Float = 99) { if !awake { wake(at: place, pose, velocity: velocity, turning: turning, hard: hard) } else { tough = min(tough, Self.tough(hard)) } }
    /// What wheels, wind and weight did in this tick, as a change of speed of the whole.
    func push(_ du: V3, _ dw: V3) {
        guard simd_length_squared(du) + simd_length_squared(dw) > 1e-14 else { return }
        var c = V3()
        for i in 0..<n { c += spot(i) * bones.mass[i] }
        c /= bones.total
        for i in 0..<n { v[i] += V4(du + simd_cross(dw, spot(i) - c), 0) }
    }

    /// The stiff part's own place, way and speed.
    func read(_ dt: Float) {
        var c = V3(), u = V3(), m: Float = 0
        for i in bones.core { let i = Int(i), k = bones.mass[i]; c += spot(i) * k; u += speed(i) * k; m += k }
        c /= m; u /= m
        // Turn the last answer until it fits (Müller and others, 2016).
        var A = simd_float3x3(0), L = V3(), I = simd_float3x3(0)
        for i in bones.core {
            let i = Int(i), k = bones.mass[i], r = spot(i) - c, s = bones.at[i] - bones.coreMiddle, d = simd_dot(r, r)
            A.columns.0 += r * (k * s.x); A.columns.1 += r * (k * s.y); A.columns.2 += r * (k * s.z)
            L += simd_cross(r, speed(i) - u) * k
            I.columns.0 += (V3(d, 0, 0) - r * r.x) * k; I.columns.1 += (V3(0, d, 0) - r * r.y) * k; I.columns.2 += (V3(0, 0, d) - r * r.z) * k
        }
        for _ in 0..<4 {
            let R = simd_float3x3(pose)
            let top = simd_cross(R.columns.0, A.columns.0) + simd_cross(R.columns.1, A.columns.1) + simd_cross(R.columns.2, A.columns.2)
            let w = top / (abs(simd_dot(R.columns.0, A.columns.0) + simd_dot(R.columns.1, A.columns.1) + simd_dot(R.columns.2, A.columns.2)) + 1e-9), l = simd_length(w)
            if l < 1e-6 { break }
            pose = simd_normalize(simd_quatf(angle: l, axis: w / l) * pose)
        }
        let was = velocity, arm = pose.act(bones.shape.middle - bones.coreMiddle)
        turning = I.inverse * L
        place = home + c + arm
        velocity = u + simd_cross(turning, arm)
        peak = max(peak, simd_length(velocity - was) / max(dt, 1e-5))
    }

    /// The present shape in the car's own space, for the picture and for later.
    private func note() {
        let back = pose.inverse, at = place - home, m = bones.shape.middle
        var lost = V3(), caught = false
        for i in 0..<n {
            var l = back.act(spot(i) - at) + m
            // However bad it was: nothing leaves the car, and the part that holds, holds.
            let from = bones.at[i], far = l - from, d = simd_length(far), most = bones.reach[i]
            if d > most {
                l = from + far * (most / d)
                let r = pose.act(l - m), own = velocity + simd_cross(turning, r)
                lost += (speed(i) - own) * bones.mass[i]; caught = true
                x[i] = V4(at + r, x[i].w); v[i] = V4(own, v[i].w)
            }
            rest[i] = V4(l, min(x[i].w, 1.5))
        }
        if caught {
            // What it was still carrying goes into the whole car, and the bars there forget the stretch: nothing comes from nothing.
            for i in 0..<n { v[i] += V4(lost / bones.total, 0) }
            for q in 0..<count {
                let a = Int(bars[q].a), b = Int(bars[q].b)
                if simd_distance(V3(rest[a].x, rest[a].y, rest[a].z), bones.at[a]) > bones.reach[a] * 0.999 || simd_distance(V3(rest[b].x, rest[b].y, rest[b].z), bones.at[b]) > bones.reach[b] * 0.999 { bars[q].now = max(simd_distance(spot(a), spot(b)), 0.01) }
            }
        }
        version += 1
    }
    /// After a tick. Once nothing moves inside any more it keeps its shape and goes to sleep: from there on it is a stiff car again, with another outline.
    func ease(_ dt: Float) {
        age += dt; up += dt
        var loud: Float = 0
        let at = place - home
        for i in 0..<n { loud = max(loud, simd_length_squared(speed(i) - velocity - simd_cross(turning, spot(i) - at))) }
        calm = up > 5 || loud < (up > 3 ? 4 : age > 0.8 ? 0.6 : 0.09) ? calm + dt : 0
        if age > 0.8 {                                   // it has had its time: what still trembles is stilled
            for i in 0..<n { v[i] += V4(velocity + simd_cross(turning, spot(i) - at) - speed(i), 0) * 0.04 }
        }
        note()
        guard up > 9 || abs(velocity.z) < 0.25 else { return }       // still on its way up a kerb, or down from it: a stiff car would keep that and sail on
        guard calm > 0.12, up > 9 || pose.act(V3(0, 0, 1)).z > 0.75 || simd_length_squared(velocity) + simd_length_squared(turning) < 0.3 else { return }       // one that still slides along on its side or its roof does so to the end
        var u = V3()
        for i in 0..<n { u += speed(i) * bones.mass[i] }
        velocity = u / bones.total; velocity.z = 0
        awake = false
    }
    /// Enough: it keeps the shape it has now. For a car that is put somewhere else in the middle of it.
    func settle() { awake = false; velocity = V3(); turning = V3() }
    /// Something outside pushed joint i with j N s, while it slid past at l m/s.
    func felt(_ i: Int, _ j: Float, _ l: Float) {
        struckAt = (struckAt * struck + point(i) * j) / max(struck + j, 1e-6)
        struck += j; scraped = max(scraped, l)
        if l > max(grind?.fast ?? 0, 2.5) { grind = (point(i), speed(i), l) }
        rub[i] = min(1.5, rub[i] + j / 220 * (0.25 + min(l, 8) * 0.14))
    }
    /// How far a place in the car's own space has gone, w: how much the metal there was worked; and how hard it was rubbed there.
    func moved(_ p: V3) -> V4 { mix(p) { rest[$0] - V4(bones.at[$0], 0) } }
    func rubbed(_ p: V3) -> Float { mix(p) { V4(rub[$0], 0, 0, 0) }.x }
    private func mix(_ p: V3, _ f: (Int) -> V4) -> V4 {
        let s = bones.shape, nx = bones.columns, roofs = s.roof.keys.sorted()
        var j = 0
        while j < s.rows.count - 2, p.y > s.rows[j + 1] { j += 1 }
        let y = simd_clamp((p.y - s.rows[j]) / (s.rows[j + 1] - s.rows[j]), 0, 1)
        func z(_ j: Int) -> V4 { V4(s.low[j], s.mid[j], s.top[j], s.roof[j]?.y ?? s.top[j] + 0.001) }
        func w(_ j: Int) -> V4 { V4(s.half[j] * 0.95, s.half[j], s.half[j], s.roof[j]?.z ?? s.half[j]) }
        let zs = z(j) * (1 - y) + z(j + 1) * y, ws = w(j) * (1 - y) + w(j + 1) * y, roof = !roofs.isEmpty && j >= roofs[0] - 1 && j <= roofs.last!
        let k = p.z < zs.y ? 0 : p.z < zs.z || !roof ? 1 : 2, h = simd_clamp((p.z - zs[k]) / max(zs[k + 1] - zs[k], 1e-3), 0, 1)
        let u = (simd_clamp(p.x / max(ws[k] * (1 - h) + ws[k + 1] * h, 0.05), -1, 1) * 0.5 + 0.5) * Float(nx - 1), i = min(Int(u), nx - 2), x = u - Float(i)
        var o = V4()
        for c in 0..<8 {
            let a = c & 1, b = c >> 1 & 1, d = c >> 2, J = j + b, K = k + d
            let n = K < 3 ? (J * 3 + K) * nx + i + a : s.roof[J] == nil ? (J * 3 + 2) * nx + i + a : s.rows.count * 3 * nx + (J - roofs[0]) * nx + i + a
            o += f(n) * ((a == 1 ? x : 1 - x) * (b == 1 ? y : 1 - y) * (d == 1 ? h : 1 - h))
        }
        return o
    }
    /// Hit again, hard: let it move.
    func again() { age = 0 }
    var old: Bool { age > 0.5 }
    /// How far the outline has been pushed at half height, at a place on it in the car's own space. For the stiff car, which has to fit where the bent one stood.
    func pushed(_ p: SIMD2<Float>) -> SIMD2<Float> {
        let r = bones.rings[1]
        var best = Float.infinity, out = SIMD2<Float>(), a = r[r.count - 1]
        for b in r {
            let A = bones.at[Int(a)], B = bones.at[Int(b)], e = SIMD2(B.x - A.x, B.y - A.y), d = p - SIMD2(A.x, A.y), t = simd_clamp(simd_dot(d, e) / simd_length_squared(e), 0, 1), q = simd_length_squared(d - e * t)
            if q < best { best = q; let m = (rest[Int(a)] - V4(A, 0)) * (1 - t) + (rest[Int(b)] - V4(B, 0)) * t; out = SIMD2(m.x, m.y) }
            a = b
        }
        return out
    }
    /// How much shorter it has become, in front and behind, where it still reaches furthest.
    var shorter: SIMD2<Float> {
        let nx = bones.columns, n = bones.shape.rows.count - 1
        guard version > 0 else { return .zero }
        func least(_ j: Int, _ s: Float) -> Float { (0..<2).flatMap { k in (0..<nx).map { i in let q = (j * 3 + k) * nx + i; return s * (self.rest[q].y - bones.at[q].y) } }.min()! }
        return SIMD2(max(0, least(0, 1)), max(0, least(n, -1)))
    }
    var fine: Bool { for i in 0..<n where !(simd_length_squared(spot(i)) < 4e4 && simd_length_squared(speed(i)) < 2.5e4) { return false }; return true }

    // MARK: metal

    nonisolated(unsafe) static var lively: Float = 0.2
    /// In a crash with another car. One alone, against a wall or a post, stays as it was tuned: there the ringing helps the nose to fold.
    var paired = false
    /// One small step of the bars: what they push and pull, and what gives.
    func strain(_ h: Float) {
        for i in 0..<n { f[i] = V4() }
        var work: Float = 0
        let back = paired ? Self.lively : 1
        for q in 0..<count {
            let k = bars[q].k, a = Int(bars[q].a), b = Int(bars[q].b)
            var d = x[b] - x[a]; d.w = 0
            let l = max(simd_length(d), 1e-4)
            d /= l
            var u = v[b] - v[a]; u.w = 0
            var now = bars[q].now, e = k * (l - now)
            let long = bars[q].long, press = bars[q].press * tough, pull = bars[q].pull * tough
            if e < -press {
                // Folded short. It gives most at first, and gets hard when there is little left to fold.
                let s = max(0, 1 - now / long), firm = press * (s < 0.5 ? 1 + 0.35 * s : 1.175 + 16 * (s - 0.5) * (s - 0.5) / max(0.06, 1 - s))
                if e < -firm {
                    let to = max(l + firm / k, long * 0.12), worked = max(0, now - to)
                    work += firm * worked
                    x[a].w += worked / long * 0.22; x[b].w += worked / long * 0.22
                    now = min(now, to); bars[q].now = now
                    e = max(k * (l - now), -firm * 3)
                }
            } else if e > pull {
                let s = max(0, now / long - 1), firm = pull * (1 + 0.8 * min(s, 0.6))
                if e > firm {
                    let to = min(l - firm / k, long * 2.1)                 // torn metal hangs on by its skin: nothing ever gets further than this from its neighbours
                    work += firm * max(0, to - now)
                    let worked = max(0, to - now) / long * 0.22
                    x[a].w += worked; x[b].w += worked
                    now = to; bars[q].now = now; e = min(k * (l - now), firm * 4)
                    if now > long * (1 + bars[q].tear), !bars[q].split { bars[q].split = true; torn += 1; bars[q].pull *= 0.3 }
                }
            }
            // On its way back it gives little of what it took: steel is no rubber. (0.2 of the energy is a bounce with under half the speed.)
            let going = simd_dot(u, d)
            if e * going < 0 { e *= back }
            let g = d * (e + simd_clamp(bars[q].c * going, -press * 0.35, press * 0.35))
            f[a] += g; f[b] -= g
        }
        folded += work
        for i in 0..<n { let m = v[i].w; v[i] += f[i] * (m * h); v[i].w = m }
    }
    /// Lifted aside a little, whole, without any speed: nothing bends and no energy comes of it.
    /// What is pressed in stays in: part of what the bars still hold is let go, and nobody gets it back.
    func yield(_ r: Float) { for q in 0..<count { let l = simd_distance(spot(Int(bars[q].a)), spot(Int(bars[q].b))); bars[q].now += (l - bars[q].now) * r } }
    nonisolated(unsafe) static var stay: Float = 0.6
    func shift(_ d: V3) { for i in 0..<n { x[i] += V4(d, 0) } }
    func move(_ h: Float) { for i in 0..<n { let w = x[i].w; x[i] += v[i] * h; x[i].w = w } }

    /// A push on one joint, N s.
    @inline(__always) func give(_ i: Int, _ j: V3) { v[i] += V4(j * v[i].w, 0) }
    @inline(__always) func speed(_ i: Int) -> V3 { V3(v[i].x, v[i].y, v[i].z) }
    @inline(__always) func spot(_ i: Int) -> V3 { V3(x[i].x, x[i].y, x[i].z) }
    @inline(__always) func point(_ i: Int) -> V3 { home + spot(i) }
    var origin: V3 { home }

    /// Held in bent springs, J, for the measurements.
    var stored: Float { var e: Float = 0; for q in 0..<count { let l = simd_distance(spot(Int(bars[q].a)), spot(Int(bars[q].b))) - bars[q].now; let m = 4.2 * (l > 0 ? bars[q].pull : bars[q].press), k = bars[q].k, s = min(abs(l), m / k); e += 0.5 * k * s * s + m * (abs(l) - s) }; return e }
    /// Of movement, J, for the measurements.
    var energy: Float { var e: Float = 0; for i in 0..<n { e += 0.5 * bones.mass[i] * simd_length_squared(speed(i)) }; return e }
}

extension Crush {
    /// Four springs that can only push, weight, and tyres that hold as much as wet tar lets them.
    func tyres(_ dt: Float, on ground: Ground) {
        typealias V2 = SIMD2<Float>
        let s = bones.shape, m = s.mass, g: Float = 9.81, q = pose, back = q.inverse
        let long = s.rows.last! - s.rows[0], wide = s.half.max()! * 2, high: Float = 1.2, I = V3(long * long + high * high, wide * wide + high * high, long * long + wide * wide) * (m / 12)
        var du = V3(0, 0, -g * dt), dw = V3()
        for h in s.hubs {
            let r = q.act(V3(h.x, h.y, 0.02) - s.middle), p = place + r, deep = ground.height(V2(p.x, p.y)) + 0.02 - p.z
            guard deep > -0.08, q.act(V3(0, 0, 1)).z > 0.3 else { continue }
            let u = velocity + simd_cross(turning, r), k = m * g / 4
            let up = simd_clamp(k * (1 + deep / 0.08) - u.z * m * 1.6, 0, k * 6) * dt
            let flat = V3(u.x, u.y, 0), l = simd_length(flat)
            var j = V3(0, 0, up)
            if l > 1e-3 { j -= flat / l * min(up * 0.55, l * m * 0.12) }
            du += j / m
            dw += q.act(back.act(simd_cross(r, j)) / I)
            // Sideways into a kerb: the rim cannot roll up it. Rolling at it, the wheel climbs, and the springs above do that.
            if let e = Self.kerb(V2(p.x, p.y), p.z - 0.02, u, q, ground) {
                let n = V3(e, 0), a = r + V3(0, 0, 0.05), x = back.act(simd_cross(a, n)), w = simd_dot(x * x, 1 / I), into = simd_dot(velocity + du + simd_cross(turning + dw, a), n)
                if into < 0 { let k = n * min(-into / (1 / m + w), m * 25 * dt); du += k / m; dw += q.act(back.act(simd_cross(a, k)) / I) }
            }
        }
        push(du, dw)
    }
    /// The way back out of a kerb that a wheel at p is being pushed into sideways; nothing if there is none, or it rolls at it.
    static func kerb(_ p: SIMD2<Float>, _ low: Float, _ u: SIMD3<Float>, _ q: simd_quatf, _ ground: Ground) -> SIMD2<Float>? {
        let a = q.act(SIMD3(1, 0, 0)), l = simd_length(SIMD2(a.x, a.y)); guard l > 0.3 else { return nil }
        let across = SIMD2(a.x, a.y) / l, s = simd_dot(SIMD2(u.x, u.y), across)
        guard abs(s) > 1.5 else { return nil }
        let far: Float = 0.16, edge = ground.height(p + across * (s > 0 ? far : -far)) - max(low, ground.height(p))
        guard edge > 0.05, edge < 0.4 else { return nil }
        let g = SIMD2(ground.height(p + SIMD2(far, 0)) - ground.height(p - SIMD2(far, 0)), ground.height(p + SIMD2(0, far)) - ground.height(p - SIMD2(0, far))), k = simd_length(g)
        guard k > 0.05 else { return nil }
        let n = -g / k
        return abs(simd_dot(n, across)) > 0.6 && simd_dot(SIMD2(u.x, u.y), n) < -1 ? n : nil
    }
    /// Would a stiff car that slides be caught by a kerb now? How fast it goes into it.
    func trips(on ground: Ground) -> Float? {
        guard simd_length_squared(velocity) > 9 else { return nil }
        let s = bones.shape
        for h in s.hubs {
            let r = pose.act(SIMD3(h.x, h.y, 0.02) - s.middle), p = place + r, u = velocity + simd_cross(turning, r)
            if let n = Self.kerb(SIMD2(p.x, p.y), p.z - 0.02, u, pose, ground) { return -simd_dot(SIMD2(u.x, u.y), n) }
        }
        return nil
    }
}
