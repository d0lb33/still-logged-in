import Foundation
import simd

fileprivate typealias P2 = SIMD2<Float>
fileprivate typealias P3 = SIMD3<Float>

@inline(__always) func turnOf(_ a: Float) -> Float { a - (a / (2 * .pi)).rounded() * 2 * .pi }     // the same angle, within half a turn of 0
@inline(__always) fileprivate func dirOf(_ a: Float) -> P2 { P2(cos(a), sin(a)) }
@inline(__always) fileprivate func rightOf(_ d: P2) -> P2 { P2(d.y, -d.x) }
@inline(__always) fileprivate func side(_ a: P2, _ b: P2) -> Float { a.x * b.y - a.y * b.x }

/// Flat shapes with holes, sorted into rows so that asking is quick.
struct Area {
    private var rows: [[SIMD4<Float>]] = []
    private var y0: Float = 0
    private let row: Float = 4

    init(_ shapes: [CityPlan.Shape]) { self.init(rings: shapes.flatMap { [$0.poly] + $0.holes }) }
    init(rings: [[SIMD2<Float>]]) {
        let ys = rings.joined().map(\.y)
        guard let lo = ys.min(), let hi = ys.max() else { return }
        y0 = lo
        rows = Array(repeating: [], count: Int((hi - lo) / row) + 1)
        for r in rings where r.count > 2 {
            var a = r[r.count - 1]
            for b in r {
                for i in Int((min(a.y, b.y) - y0) / row)...Int((max(a.y, b.y) - y0) / row) { rows[i].append(SIMD4(a.x, a.y, b.x, b.y)) }
                a = b
            }
        }
    }
    func holds(_ p: SIMD2<Float>) -> Bool {
        let i = Int(((p.y - y0) / row).rounded(.down))
        guard i >= 0, i < rows.count else { return false }
        var odd = false
        for e in rows[i] where (e.y > p.y) != (e.w > p.y) {
            if p.x < e.x + (p.y - e.y) / (e.w - e.y) * (e.z - e.x) { odd.toggle() }
        }
        return odd
    }
    /// How far the nearest edge is, looking no further than reach.
    func edge(_ p: SIMD2<Float>, reach: Float) -> Float {
        var best = reach * reach
        let i0 = max(0, Int(((p.y - reach - y0) / row).rounded(.down))), i1 = min(rows.count - 1, Int(((p.y + reach - y0) / row).rounded(.down)))
        guard i0 <= i1 else { return reach }
        for i in i0...i1 { for e in rows[i] {
            let a = P2(e.x, e.y), d = P2(e.z, e.w) - a, l = simd_length_squared(d)
            let t = l > 0 ? simd_clamp(simd_dot(p - a, d) / l, 0, 1) : 0
            best = min(best, simd_distance_squared(p, a + d * t))
        } }
        return best.squareRoot()
    }
    /// Whether anything of the shape stands between two places.
    func cuts(_ a: SIMD2<Float>, _ b: SIMD2<Float>) -> Bool {
        let i0 = max(0, Int(((min(a.y, b.y) - y0) / row).rounded(.down))), i1 = min(rows.count - 1, Int(((max(a.y, b.y) - y0) / row).rounded(.down)))
        guard i0 <= i1 else { return false }
        let d = b - a
        for i in i0...i1 { for e in rows[i] {
            let p = P2(e.x, e.y), q = P2(e.z, e.w)
            if (side(d, p - a) > 0) != (side(d, q - a) > 0), (side(q - p, a - p) > 0) != (side(q - p, b - p) > 0) { return true }
        } }
        return false
    }
}

/// A road's centre line, measured from its start.
fileprivate struct Thread {
    var p: [P2], t: [Float]
    var length: Float { t[t.count - 1] }
    init(_ q: [P2]) {
        p = q; t = [0]
        for i in 1..<q.count { t.append(t[i - 1] + simd_distance(q[i - 1], q[i])) }
    }
    func at(_ s: Float) -> P2 {
        var i = 1
        while i < t.count - 1, t[i] < s { i += 1 }
        return p[i - 1] + (p[i] - p[i - 1]) * ((s - t[i - 1]) / max(t[i] - t[i - 1], 1e-6))      // runs on straight past either end
    }
    func dir(_ s: Float) -> P2 { simd_normalize(at(s + 2) - at(s - 2)) }
    func near(_ q: P2) -> Float {
        var best = Float.infinity, s: Float = 0
        for i in 1..<p.count {
            let d = p[i] - p[i - 1], l = max(simd_length_squared(d), 1e-9), u = simd_clamp(simd_dot(q - p[i - 1], d) / l, 0, 1)
            let e = simd_distance_squared(q, p[i - 1] + d * u)
            if e < best { best = e; s = t[i - 1] + (t[i] - t[i - 1]) * u }
        }
        return s
    }
    /// How far off a place is, taking the road to run on a little past its ends, as the tar does where one road meets another.
    func far(_ q: P2) -> Float {
        let s = near(q)
        if s > 0.01, s < length - 0.01 { return simd_distance(q, at(s)) }
        let d = s > 0.01 ? dir(length) : -dir(0), e = at(s)
        return simd_distance(q, e + d * simd_clamp(simd_dot(q - e, d), 0, 5))
    }
}

/// Every lane, and every curve that joins one lane to the next through a crossroads. A lane runs from just past one crossing to the stop line of the next.
final class Roads {
    enum Turn: UInt8 { case lane, straight, left, right, back }
    enum Rule: UInt8 { case signal, sign, free }

    struct Way {
        var id = 0, turn = Turn.lane
        var road = ""                       // for a turn: the road it leads into
        var out = ""                        // for a turn: the road it comes from
        var from = 0, node = 0              // the crossroads it starts at and the one it ends at; for a turn both are the one it crosses
        var edge = 0, way = 1, index = 0    // which stretch, with or against its points, and which lane, counted from the middle
        var shared = false                  // one narrow lane for both ways
        var traffic = true                  // false: only the player goes there
        var first = 0, count = 0, step: Float = 1, length: Float = 0
        var speed: Float = 0, time: Float = 0
        var off: Float = 0, half: Float = 0 // lane centre from the road's middle, and half the road's width
        var next: [Int] = [], back: [Int] = []
        var beside = -1                     // the other lane the same way
        var over: [Over] = []               // zebras it crosses
        var cross: [Cross] = []             // other turns it meets
        var tight: Float = .infinity        // the smallest radius
    }
    struct Over { var zebra: Int, a: Float, b: Float }
    struct Cross { var other: Int, a0: Float, a1: Float, b0: Float, b1: Float }
    struct Zebra { var at: SIMD2<Float>, along: SIMD2<Float>, road: String, half: Float, node: Int, rule: Rule, usable: Bool }
    struct Node { var at: SIMD2<Float>, roads: [String], rule: Rule, ins: [Int] = [], outs: [Int] = [], turns: [Int] = [] }

    private(set) var ways: [Way] = []
    private(set) var nodes: [Node] = []
    private(set) var zebras: [Zebra] = []
    /// Samples of all ways, one after another: x, y, z, heading. bend: 1 / radius, left positive. cap: the speed that still lets a car slow for what comes.
    private(set) var spot: [SIMD4<Float>] = []
    private(set) var bend: [Float] = []
    private(set) var cap: [Float] = []
    let label: [String: String]
    let road: Area
    private(set) var joined: [String] = []      // roads whose loose end was tied to a crossroads here because the plan has no edge for it

    static let grip: Float = 2.3                // sideways pull a driver accepts on a wet night, m/s2
    static let gentle: Float = 1.7              // slowing nobody notices
    static let bay: Float = 2.25

    fileprivate struct Stretch { var road: String, a: Int, b: Int, s0: Float, s1: Float, width: Float, lanes: Int, speed: Float, z: Thread, zs: [Float] }
    fileprivate var stretches: [Stretch] = []
    fileprivate var threads: [String: Thread] = [:]

    /// Lane centres from the middle of the road.
    static func offsets(width w: Float, lanes: Int) -> [Float] {
        if lanes == 0 { return [0] }
        if lanes == 2 { return [2.05, 5.6] }
        return [w >= 11.5 ? (w / 2 - bay) / 2 : w < 9.9 ? (w / 2 - 0.45) / 2 : w / 4]
    }

    init(_ plan: CityPlan) {
        label = plan.roads.mapValues(\.label)
        road = Area(plan.road)
        for (k, r) in plan.roads { threads[k] = Thread(r.line) }
        nodes = plan.nodes.map { n in
            let big = n.roads.filter { (plan.roads[$0]?.lanes ?? 0) > 0 }
            return Node(at: n.at, roads: n.roads, rule: n.signals ? .signal : big.count > 1 ? .sign : .free)
        }
        var edges = plan.edges
        for k in plan.roads.keys.sorted() {                                     // loose ends
            guard let t = threads[k], let r = plan.roads[k] else { continue }
            let mine = edges.filter { $0.road == k }.flatMap { [$0.a, $0.b] }
            guard let last = mine.max(by: { t.near(nodes[$0].at) < t.near(nodes[$1].at) }) else { continue }
            let s = t.near(nodes[last].at)
            if t.length - s > 20, let n = nodes.indices.filter({ $0 != last && simd_distance(nodes[$0].at, t.p[t.p.count - 1]) < 14 }).min(by: { simd_distance(nodes[$0].at, t.p[t.p.count - 1]) < simd_distance(nodes[$1].at, t.p[t.p.count - 1]) }) {
                edges.append(.init(road: k, a: last, b: n, width: r.width, lanes: r.lanes, speed: r.speed, points: [P3(nodes[last].at, 0), P3(nodes[n].at, 0)]))
                if !nodes[n].roads.contains(k) { nodes[n].roads.append(k) }
                joined.append(k)
            }
        }
        for e in edges {
            guard let t = threads[e.road] else { continue }
            stretches.append(Stretch(road: e.road, a: e.a, b: e.b, s0: t.near(nodes[e.a].at), s1: t.near(nodes[e.b].at), width: e.width, lanes: e.lanes, speed: e.speed / 3.6,
                                     z: Thread(e.points.map { P2($0.x, $0.y) }), zs: e.points.map(\.z)))
        }
        for s in plan.stops {                                                   // the bars begin 0.8 m from the crossing road's edge and are 2.8 m deep; the stop position is 3.4 m before their middle
            guard let t = threads[s.road], let r = plan.roads[s.road] else { continue }
            let m = s.s + Float(s.way) * 3.4, c = t.at(m), d = t.dir(m)
            guard let n = nodes.indices.filter({ nodes[$0].roads.contains(s.road) }).min(by: { simd_distance(nodes[$0].at, c) < simd_distance(nodes[$1].at, c) }) else { continue }
            let ends = [Float(1), -1].allSatisfy { k in
                let q = c + rightOf(d) * k * (r.width / 2 + 0.7)
                return !road.holds(q) && !road.holds(q + d * 1.0) && !road.holds(q - d * 1.0)
            }
            zebras.append(Zebra(at: c, along: d, road: s.road, half: r.width / 2, node: n, rule: nodes[n].rule, usable: ends))
        }
        for i in stretches.indices { lay(i, plan.stops) }
        for n in nodes.indices { join(n) }
        measure()
    }

    // MARK: making

    /// Where a stretch's lanes begin and end at one of its crossroads.
    private func cut(_ e: Stretch, atB: Bool, arriving: Bool, _ stops: [CityPlan.Stop]) -> Float {
        let n = atB ? e.b : e.a, s = atB ? e.s1 : e.s0, inward: Float = atB ? -1 : 1        // inward: away from the crossroads
        guard let t = threads[e.road] else { return s }
        let others = nodes[n].roads.filter { $0 != e.road }
        func wide(_ k: String) -> Float { (stretches.first { $0.road == k }?.width ?? 10) / 2 }
        if let p = stops.first(where: { $0.road == e.road && $0.way == (atB ? 1 : -1) && $0.s > e.s0 && $0.s < e.s1 }),
           others.allSatisfy({ threads[$0]!.far(t.at(p.s)) > wide($0) * 0.8 }) { return arriving ? p.s : p.s - inward * 1.4 }     // a line painted out in the crossing itself is no use
        if others.isEmpty { return s + inward * 2 }
        // No paint: far enough back to be clear of every other road here.
        var back: Float = 2
        let off = Self.offsets(width: e.width, lanes: e.lanes)
        let hand: Float = (arriving == atB) ? 1 : -1                                          // which side of the line, seen along it
        while back < min(34, (e.s1 - e.s0) * 0.6) {
            let u = s + inward * back, d = t.dir(u)
            let free = off.allSatisfy { o in
                let q = t.at(u) + rightOf(d) * hand * o
                return others.allSatisfy { k in threads[k]!.far(q) > wide(k) + 1.6 }
            }
            if free { break }
            back += 0.5
        }
        return s + inward * back
    }

    private func height(_ e: Stretch, _ p: P2) -> Float {
        let s = e.z.near(p)
        var i = 1
        while i < e.z.t.count - 1, e.z.t[i] < s { i += 1 }
        return simd_mix(e.zs[i - 1], e.zs[i], simd_clamp((s - e.z.t[i - 1]) / max(e.z.t[i] - e.z.t[i - 1], 1e-6), 0, 1))
    }

    private func lay(_ i: Int, _ stops: [CityPlan.Stop]) {
        let e = stretches[i]
        guard let t = threads[e.road] else { return }
        for way in [1, -1] {
            var a = cut(e, atB: way < 0, arriving: false, stops), b = cut(e, atB: way > 0, arriving: true, stops)
            if (b - a) * Float(way) < 1 { let m = (a + b) / 2; a = m - Float(way) * 0.5; b = m + Float(way) * 0.5 }
            let offs = Self.offsets(width: e.width, lanes: e.lanes)
            for (k, o) in offs.enumerated() {
                var w = Way()
                w.road = e.road; w.out = e.road; w.from = way > 0 ? e.a : e.b; w.node = way > 0 ? e.b : e.a
                w.edge = i; w.way = way; w.index = k; w.shared = e.lanes == 0; w.traffic = e.lanes > 0; w.speed = e.speed; w.off = o; w.half = e.width / 2
                let n = max(2, Int(abs(b - a) / 0.7))
                let pts = (0...n).map { j -> P3 in
                    let s = a + (b - a) * Float(j) / Float(n), d = t.dir(s) * Float(way), q = t.at(s) + rightOf(d) * o
                    return P3(q, height(e, q))
                }
                let id = add(w, pts)
                if k > 0 { ways[id].beside = id - 1; ways[id - 1].beside = id }
                nodes[w.node].ins.append(id); nodes[w.from].outs.append(id)
            }
        }
    }

    @discardableResult private func add(_ w: Way, _ q: [P3]) -> Int {
        var w = w, t: [Float] = [0]
        for i in 1..<q.count { t.append(t[i - 1] + simd_distance(P2(q[i].x, q[i].y), P2(q[i - 1].x, q[i - 1].y))) }
        let length = max(t[t.count - 1], 0.01), n = max(4, Int((length / 0.7).rounded(.up)))
        var even: [P3] = [], j = 1
        for i in 0...n {
            let s = length * Float(i) / Float(n)
            while j < t.count - 1, t[j] < s { j += 1 }
            even.append(q[j - 1] + (q[j] - q[j - 1]) * ((s - t[j - 1]) / max(t[j] - t[j - 1], 1e-6)))
        }
        w.id = ways.count; w.first = spot.count; w.count = n + 1; w.length = length; w.step = length / Float(n)
        var last: Float?
        for i in 0...n {
            let d = even[min(i + 1, n)] - even[max(i - 1, 0)]
            var h = atan2(d.y, d.x)
            if let l = last { h = l + turnOf(h - l) }
            last = h
            spot.append(SIMD4(even[i], h))
        }
        ways.append(w)
        return w.id
    }

    /// The shape a wheel draws when it is turned steadily, held, and let go: the angle it turns through is all that matters, the size comes after.
    private static func bow(_ angle: Float) -> (points: [P2], reach: Float) {
        let ramp: Float = 0.32, n = 40, top = angle / (1 - ramp)
        var p = P2(0, 0), h: Float = 0, out = [p]
        for i in 0..<n {
            let u = (Float(i) + 0.5) / Float(n), k = top * min(1, min(u, 1 - u) / ramp)
            h += k / Float(n) / 2; p += dirOf(h) / Float(n); h += k / Float(n) / 2
            out.append(p)
        }
        return (out, abs(sin(angle)) > 0.01 ? p.x - p.y / sin(angle) * cos(angle) : 0)
    }

    private func curve(_ a: P2, _ ha: Float, _ b: P2, _ hb: Float, _ turn: Turn) -> [P2] {
        let da = dirOf(ha), db = dirOf(hb)
        if turn == .back {                                                      // round the end of a dead road
            let span = side(db, a - b)                                        // how far across the way back lies
            var out = [a], p = a
            let wide: Float = 11
            if span < wide {
                let q = a + da * 9.5 + rightOf(da) * (wide - span)           // no longer than this: the barriers stand 20 m on
                for i in 1...12 { out.append(bezier(a, a + da * 4.2, q - da * 4.2, q, Float(i) / 12)) }
                p = q
            } else { p = a + da * 2; out.append(p) }
            let (s, _) = Self.bow(.pi), size = max(span, wide) / s[s.count - 1].y
            for u in s { out.append(p + (da * u.x - rightOf(da) * u.y) * size) }
            out.append(b)
            return out
        }
        let angle = turnOf(hb - ha), c = side(da, db)
        if abs(angle) > 0.2 {
            let u = side(b - a, db) / c, v = side(b - a, da) / c                // a + da u  =  b - db v
            if u > 1.5, -v > 1.5 || v > 1.5 {
                let x = a + da * u, back = simd_dot(b - x, db)
                if back > 1.5 {
                    let (s, reach) = Self.bow(angle)
                    var d = min(u, back)
                    if turn == .left { d = min(d, 24) }
                    var out: [P2] = []
                    while true {
                        let size = d / reach, p = x - da * d
                        out = s.map { p + (da * $0.x - rightOf(da) * $0.y) * size }
                        if turn != .right || d < 4.5 || out.allSatisfy({ road.holds($0) && road.edge($0, reach: 2.2) >= 2.15 }) { break }
                        d *= 0.93
                    }
                    if d < u - 0.05 { out.insert(a, at: 0) }
                    if d < back - 0.05 { out.append(b) }
                    return out
                }
            }
        }
        let l = simd_distance(a, b) * 0.38
        return (0...24).map { bezier(a, a + da * l, b - db * l, b, Float($0) / 24) }
    }

    private func bezier(_ a: P2, _ b: P2, _ c: P2, _ d: P2, _ t: Float) -> P2 {
        let u = 1 - t
        let p = a * (u * u * u) + b * (3 * u * u * t)
        return p + c * (3 * u * t * t) + d * (t * t * t)
    }

    private func join(_ n: Int) {
        for i in nodes[n].ins {
            let w = ways[i], e = spot[w.first + w.count - 1], h = e.w
            let outs = nodes[n].outs.filter { ways[$0].edge != w.edge }
            let dead = outs.isEmpty
            let ahead = Set(outs.map { ways[$0].edge }).min { a, b in
                func off(_ k: Int) -> Float { abs(turnOf(spot[ways[outs.first { ways[$0].edge == k }!].first].w - h)) + (ways[outs.first { ways[$0].edge == k }!].road == w.road ? 0 : 0.05) }
                return (off(a), a) < (off(b), b)
            }
            let lanes = w.beside < 0 ? 1 : 2
            for o in dead ? nodes[n].outs : outs {
                let v = ways[o], s = spot[v.first], angle = turnOf(s.w - h)
                let turn: Turn = dead ? .back : abs(angle) < 0.7 && v.edge == ahead ? .straight : angle > 0 ? .left : .right
                let many = v.beside < 0 ? 1 : 2
                switch turn {
                case .right: if w.index != lanes - 1 || v.index != many - 1 { continue }
                case .left: if w.index != 0 || v.index != 0 { continue }
                case .back: if v.index != many - 1 { continue }
                default: if v.index != min(w.index, many - 1) { if !(lanes == 1 && many == 2 && v.index == 0) { continue } }
                }
                var t = Way()
                t.turn = turn; t.road = v.road; t.out = w.road; t.from = n; t.node = n; t.edge = v.edge; t.way = v.way; t.index = v.index
                t.shared = v.shared || w.shared; t.traffic = !t.shared; t.speed = min(max(w.speed, v.speed), turn == .straight ? 20 : 9); t.off = v.off; t.half = v.half
                let q = curve(P2(e.x, e.y), h, P2(s.x, s.y), s.w, turn)
                var len: Float = 0, at: [Float] = [0]
                for k in 1..<q.count { len += simd_distance(q[k], q[k - 1]); at.append(len) }
                let id = add(t, zip(q, at).map { P3($0, simd_mix(e.z, s.z, $1 / max(len, 0.01))) })
                spot[ways[id].first].w += turnOf(h - spot[ways[id].first].w)                  // ends lie exactly along the lanes they join
                ways[id].next = [o]; ways[id].back = [i]
                ways[i].next.append(id); ways[o].back.append(id); nodes[n].turns.append(id)
            }
        }
    }

    private func measure() {
        bend = Array(repeating: 0, count: spot.count); cap = bend
        for i in ways.indices {
            let w = ways[i], n = w.count
            var raw = [Float](repeating: 0, count: n)
            for k in 0..<n {
                let a = max(k - 1, 0), b = min(k + 1, n - 1)
                raw[k] = turnOf(spot[w.first + b].w - spot[w.first + a].w) / (Float(b - a) * w.step)
            }
            for k in 0..<n {
                var sum: Float = 0, many: Float = 0
                for j in max(0, k - 2)...min(n - 1, k + 2) { sum += raw[j]; many += 1 }
                bend[w.first + k] = sum / many
            }
            var top: Float = 0
            for k in 0..<n {
                let b = abs(bend[w.first + k]); top = max(top, b)
                cap[w.first + k] = min(w.speed, (Self.grip / max(b, 1e-4)).squareRoot())
            }
            ways[i].tight = 1 / max(top, 1e-4)
            for k in stride(from: n - 2, through: 0, by: -1) {
                let v = cap[w.first + k + 1]
                cap[w.first + k] = min(cap[w.first + k], (v * v + 2 * Self.gentle * w.step).squareRoot())
            }
            var time: Float = 0
            for k in 0..<n { time += w.step / max(cap[w.first + k], 1) }
            if w.turn != .lane {
                time += nodes[w.node].rule == .signal ? 7 : nodes[w.node].rule == .sign ? 4 : 0
                time += w.turn == .left ? 3 : w.turn == .back ? 8 : 0
                if ways[i].tight < 4.6 { ways[i].traffic = false }              // no car gets round that in one go
                for (z, q) in zebras.enumerated() where q.node == w.node {
                    var a = Float.infinity, b = -Float.infinity
                    for k in 0..<n {
                        let d = P2(spot[w.first + k].x, spot[w.first + k].y) - q.at
                        if abs(simd_dot(d, q.along)) < 1.45, abs(side(q.along, d)) < q.half + 0.3 { a = min(a, Float(k) * w.step); b = max(b, Float(k) * w.step) }
                    }
                    if a <= b { ways[i].over.append(Over(zebra: z, a: a, b: b)) }
                }
                ways[i].over.sort { $0.a < $1.a }
            }
            ways[i].time = time
        }
        // Where two turns through the same crossroads come too close for two cars.
        for n in nodes { for i in n.turns { for j in n.turns where i != j && ways[i].back != ways[j].back {
            let a = ways[i], b = ways[j]
            var c = Cross(other: j, a0: .infinity, a1: -1, b0: .infinity, b1: -1)
            for k in 0..<a.count { for l in 0..<b.count {
                let p = spot[a.first + k], q = spot[b.first + l], d = P2(p.x - q.x, p.y - q.y)
                if simd_length_squared(d) < 3.3 * 3.3 {
                    let s = Float(k) * a.step, t = Float(l) * b.step
                    c.a0 = min(c.a0, s); c.a1 = max(c.a1, s); c.b0 = min(c.b0, t); c.b1 = max(c.b1, t)
                }
            } }
            if c.a1 >= 0 { ways[i].cross.append(c) }
        } } }
    }

    // MARK: asking

    @inline(__always) func place(_ i: Int, _ s: Float) -> SIMD4<Float> {
        ways.withUnsafeBufferPointer { w in
            let f = w[i].first, n = w[i].count, u = max(0, s / w[i].step), k = min(Int(u), n - 2), t = min(u - Float(k), 1)
            return spot.withUnsafeBufferPointer { $0[f + k] + ($0[f + k + 1] - $0[f + k]) * t }
        }
    }
    @inline(__always) func bend(_ i: Int, _ s: Float) -> Float { bend[ways[i].first + min(ways[i].count - 1, max(0, Int((s / ways[i].step).rounded())))] }
    @inline(__always) func cap(_ i: Int, _ s: Float) -> Float { cap[ways[i].first + min(ways[i].count - 1, max(0, Int(s / ways[i].step)))] }

    /// The nearest place on a way: how far along, and how far off.
    func near(_ i: Int, _ p: SIMD2<Float>) -> (s: Float, off: Float) {
        let w = ways[i]
        var best = Float.infinity, at = 0
        for k in 0..<w.count {
            let q = spot[w.first + k], d = simd_distance_squared(p, P2(q.x, q.y))
            if d < best { best = d; at = k }
        }
        let q = spot[w.first + at], u = simd_dot(p - P2(q.x, q.y), dirOf(q.w))
        return (simd_clamp(Float(at) * w.step + u, 0, w.length), best.squareRoot())
    }
}

// MARK: - the line the player follows

/// The way to a place, for the glowing line on the map and the arrow on the phone. Keeps the answer for one goal, so asking again from somewhere else costs little.
final class Guide {
    struct Next { var distance: Float, turn: Roads.Turn, road: String, arrive: Bool }

    let roads: Roads
    private(set) var line: [SIMD3<Float>] = []
    private(set) var length: Float = 0
    private(set) var goal: SIMD2<Float>?
    private var run: [Float] = []                       // metres along the line at each of its points
    private var steps: [(at: Float, turn: Roads.Turn, road: String)] = []
    private var cost: [Float] = []                      // seconds from the start of each way to the goal
    private var through: [Int] = []                     // the way after it; -1: the goal is on this one
    private var ends: [Int: Float] = [:]                // ways that pass the goal, and where
    private var at = 0, rest: Float = 0

    init(_ roads: Roads) { self.roads = roads }

    func clear() { goal = nil; line = []; run = []; steps = []; length = 0 }

    func route(from p: SIMD2<Float>, heading: Float, to: SIMD2<Float>) -> [SIMD3<Float>] {
        if goal.map({ simd_distance($0, to) > 0.5 }) ?? true { aim(to) }
        plan(p, heading)
        return line
    }

    /// Call every frame while driving. Moves along the line, and makes a new one when the car has left it. True when the line changed.
    @discardableResult func follow(_ p: SIMD2<Float>, heading: Float, dt: Float) -> Bool {
        guard goal != nil, line.count > 1 else { return false }
        rest -= dt
        var best = Float.infinity, k = at
        for i in max(0, at - 6)..<min(line.count, at + 40) {
            let d = simd_distance_squared(p, P2(line[i].x, line[i].y))
            if d < best { best = d; k = i }
        }
        at = k
        guard best > 11 * 11, rest <= 0 else { return false }
        rest = 1
        plan(p, heading)
        return true
    }

    /// What to do next, from where the car last was on the line.
    var next: Next? {
        guard !run.isEmpty else { return nil }
        let s = run[at]
        if let t = steps.first(where: { $0.at > s - 2 }) { return Next(distance: max(0, t.at - s), turn: t.turn, road: roads.label[t.road] ?? t.road, arrive: false) }
        return Next(distance: length - s, turn: .straight, road: "", arrive: true)
    }
    var left: Float { run.isEmpty ? 0 : length - run[at] }

    private func aim(_ to: P2) {
        goal = to
        let n = roads.ways.count
        cost = Array(repeating: .infinity, count: n); through = Array(repeating: -1, count: n); ends = [:]
        var close: [(Int, Float, Float)] = [], best = Float.infinity
        for w in roads.ways where w.turn == .lane && w.length > 3 {
            let (s, d) = roads.near(w.id, to)
            close.append((w.id, s, d)); best = min(best, d - w.half * 0.5)
        }
        var open: [Int] = []
        for (i, s, d) in close where d - roads.ways[i].half * 0.5 < best + roads.ways[i].half * 2 {
            let w = roads.ways[i], q = roads.place(i, s)
            let right = side(dirOf(q.w), to - P2(q.x, q.y)) < 0                 // on our side of the road
            let far = d - best
            ends[i] = s
            cost[i] = w.time * s / w.length + (right || w.shared ? 0 : 14) + (w.beside >= 0 && w.index == 0 ? 2 : 0) + max(0, far - w.half) * 2
            open.append(i)
        }
        // Backwards from the goal. The city is small, so a plain list does.
        while let k = open.indices.min(by: { cost[open[$0]] < cost[open[$1]] }) {
            let i = open.remove(at: k)
            func reach(_ j: Int, _ c: Float) {
                if c < cost[j] - 0.001 {
                    cost[j] = c; through[j] = i
                    if !open.contains(j) { open.append(j) }
                }
            }
            for j in roads.ways[i].back { reach(j, cost[i] + roads.ways[j].time) }
            let b = roads.ways[i].beside
            if b >= 0, roads.ways[i].length > 40 { reach(b, cost[i] + 2.5) }     // change lanes on the way
        }
    }

    private func plan(_ p: P2, _ heading: Float) {
        guard goal != nil else { return }
        var pick = -1, from: Float = 0, best = Float.infinity
        for w in roads.ways {
            let q = roads.spot[w.first + w.count / 2]
            if simd_distance(P2(q.x, q.y), p) > w.length / 2 + 40 { continue }
            let (s, d) = roads.near(w.id, p)
            if d > 40 { continue }
            var c = cost[w.id] - w.time * s / w.length
            if through[w.id] < 0, let e = ends[w.id], s > e + 4 {               // already past it: the long way round
                c = (w.next.map { cost[$0] }.min() ?? .infinity) + w.time * (1 - s / w.length)
            }
            let turn = abs(turnOf(roads.place(w.id, s).w - heading))
            c += d * d * 0.12 + (turn > 1.9 ? w.shared ? 40 : 22 : turn > 1.1 ? 6 : 0) + (w.turn == .lane ? 0 : 1.5)
            if c < best { best = c; pick = w.id; from = s }
        }
        line = []; steps = []; at = 0
        guard pick >= 0 else { run = []; length = 0; return }
        var i = pick, s = from, seen = 0, first = true, len: Float = 0
        func put(_ q: P3) {
            if let l = line.last {
                let d = simd_distance(P2(l.x, l.y), P2(q.x, q.y))
                if d < 0.3 { return }
                len += d
            }
            line.append(q)
        }
        let start = roads.place(i, s)
        put(P3(p, start.z))
        while seen < 80 {
            seen += 1
            let w = roads.ways[i]
            var end = w.length, last = false, swap = -1
            if through[i] < 0 || (first && ends[i].map { $0 >= s } ?? false && through[i] < 0) {
                if let e = ends[i], !(first && s > e + 4) { end = e; last = true }
            }
            if !last, w.turn == .lane, through[i] >= 0, roads.ways[through[i]].turn == .lane { swap = through[i] }
            if first { s = min(s + 9, end) ; if w.length - s < 1, !last { s = w.length } }     // leave the kerb gently
            if last { end = max(s, end - 9) }
            if swap >= 0 {
                let a = max(s, min(s + 6, w.length - 40)), b = min(a + 28, w.length - 4)
                var u = s
                while u < b {
                    let x = roads.place(i, u), k = simd_smoothstep(a, b, u), y = roads.place(swap, u / w.length * roads.ways[swap].length)
                    put(P3(x.x, x.y, x.z) * (1 - k) + P3(y.x, y.y, y.z) * k); u += 2
                }
                s = b / w.length * roads.ways[swap].length; i = swap; first = false
                continue
            }
            let step: Float = w.turn == .lane ? 2.5 : 1.2
            while s < end { let q = roads.place(i, s); put(P3(q.x, q.y, q.z)); s += step }
            let q = roads.place(i, end); put(P3(q.x, q.y, q.z))
            if last {
                let e = roads.place(i, ends[i] ?? end), d = dirOf(e.w), r = rightOf(d), o = max(0, w.half - w.off - 1.2)
                if !w.shared { put(P3(P2(e.x, e.y) + r * o - d * 2, e.z)); put(P3(P2(e.x, e.y) + r * o + d * 1.5, e.z)) }
                break
            }
            let on = through[i] >= 0 ? through[i] : (w.next.min { cost[$0] < cost[$1] } ?? -1)
            if on < 0 { break }
            let t = roads.ways[on]
            if t.turn != .lane {
                let goes = roads.ways[i].road != t.road
                if t.turn != .straight || goes { steps.append((len + (t.turn == .straight ? 0 : t.length * 0.35), t.turn, t.road)) }
            }
            i = on; s = 0; first = false
        }
        run = [0]
        for k in 1..<max(line.count, 1) { run.append(run[k - 1] + simd_distance(P2(line[k].x, line[k].y), P2(line[k - 1].x, line[k - 1].y))) }
        length = run[run.count - 1]
    }
}

// MARK: - pavements

/// Where people walk: along the pavements, round the corners, over the zebras that lead from kerb to kerb.
final class Pavements {
    enum Kind: UInt8 { case pavement, zebra, mouth }            // mouth: straight on across the end of a lane too narrow for traffic
    struct Link { var id: Int, a: Int, b: Int, kind: Kind, zebra: Int, road: String, first: Int, count: Int, step: Float, length: Float, wall: Float }    // wall: +1 when the houses are on the left from a to b
    struct Corner { var at: SIMD2<Float>, links: [Int] = [] }

    private(set) var links: [Link] = []
    private(set) var corners: [Corner] = []
    private(set) var spot: [SIMD3<Float>] = []                  // x, y, heading
    let roads: Roads

    static func off(_ road: String, _ width: Float) -> Float { width / 2 + (road == "harbour" ? 2.2 : road == "station" ? 2.0 : 1.75) }

    init(_ roads: Roads, _ plan: CityPlan) {
        self.roads = roads
        let land = Area(rings: [plan.land]), canal = Area(rings: [plan.canal]), lots = Area(plan.blocks.flatMap(\.lot))
        let quiet: Set<String> = ["hill"]                       // a path one person wide
        struct Arm { var stretch: Int, atB: Bool, angle: Float, s: Float, away: Float }
        var trims: [Int: (Float, [P2])] = [:]                   // stretch * 4 + end * 2 + side: where the straight part starts, and half the corner
        var tips: [Int: Int] = [:]
        for n in roads.nodes.indices {
            var arms: [Arm] = []
            for (i, e) in roads.stretches.enumerated() where e.lanes > 0 {
                for atB in [false, true] where (atB ? e.b : e.a) == n {
                    let s = atB ? e.s1 : e.s0, away: Float = atB ? -1 : 1, t = roads.threads[e.road]!, d = t.at(s + away * 14) - t.at(s)
                    arms.append(Arm(stretch: i, atB: atB, angle: atan2(d.y, d.x), s: s, away: away))
                }
            }
            arms.sort { $0.angle < $1.angle }
            guard arms.count > 1 else { continue }
            for k in arms.indices {
                let a = arms[k], b = arms[(k + 1) % arms.count]
                var f = b.angle - a.angle
                if f <= 0 { f += 2 * .pi }
                let ea = roads.stretches[a.stretch], eb = roads.stretches[b.stretch], oa = Self.off(ea.road, ea.width), ob = Self.off(eb.road, eb.width)
                let ta = roads.threads[ea.road]!, tb = roads.threads[eb.road]!
                // Along a on its left meets along b on its right.
                func left(_ u: Float) -> (P2, P2) { let d = ta.dir(a.s + a.away * u) * a.away; return (ta.at(a.s + a.away * u) - rightOf(d) * oa, d) }
                func right(_ u: Float) -> (P2, P2) { let d = tb.dir(b.s + b.away * u) * b.away; return (tb.at(b.s + b.away * u) + rightOf(d) * ob, d) }
                var u: Float = 0, v: Float = 0, bow: Float = 0
                if f < 2.8 {
                    let (p, da) = left(8), (q, db) = right(8), c = side(da, db)
                    u = 8 + side(q - p, db) / c; v = 8 + side(q - p, da) / c
                    let r = f < 1.2 ? 2.7 : max(1.8, 5 - (oa - ea.width / 2 + ob - eb.width / 2) / 2), tl = r / tan(f / 2)
                    u += tl; v += tl; bow = 4 / 3 * tan((.pi - f) / 4) * r
                } else if f > 3.5 { bow = 4 / 3 * tan((f - .pi) / 4) * (oa + ob) / 2 }
                let (p, da) = left(u), (q, db) = right(v)
                if bow == 0 { bow = simd_distance(p, q) * 0.3 }
                var half: [[P2]] = [[], []]
                for j in 0...16 {
                    let t = Float(j) / 16, m = 1 - t
                    let one = p * (m * m * m) + (p - da * bow) * (3 * m * m * t)
                    let c = one + (q - db * bow) * (3 * m * t * t) + q * (t * t * t)
                    if j <= 8 { half[0].append(c) }
                    if j >= 8 { half[1].append(c) }
                }
                let tip = corner(half[0][8])
                let ka = a.stretch * 4 + (a.atB ? 2 : 0) + (a.atB ? 1 : 0), kb = b.stretch * 4 + (b.atB ? 2 : 0) + (b.atB ? 0 : 1)       // side 0 is the left of the stretch
                trims[ka] = (a.s + a.away * u, half[0].reversed()); tips[ka] = tip
                trims[kb] = (b.s + b.away * v, half[1]); tips[kb] = tip
            }
        }
        for (i, e) in roads.stretches.enumerated() where e.lanes > 0 && !quiet.contains(e.road) {
            let t = roads.threads[e.road]!
            for hand in 0...1 {
                let k: Float = hand == 0 ? -1 : 1, o = Self.off(e.road, e.width)
                let a = trims[i * 4 + hand], b = trims[i * 4 + 2 + hand], s0 = a?.0 ?? e.s0, s1 = b?.0 ?? e.s1
                guard s1 - s0 > 4 else { continue }
                var line = a?.1 ?? []
                let n = Int((s1 - s0) / 0.6)
                for j in 0...n { let s = s0 + (s1 - s0) * Float(j) / Float(n); line.append(t.at(s) + rightOf(t.dir(s)) * k * o) }
                line += (b?.1 ?? []).reversed()
                // 0 pavement, 1 not for walking, 2 the mouth of a narrow lane
                let kind = line.map { p -> Int in
                    if roads.road.holds(p) || roads.road.edge(p, reach: 0.6) < 0.4 { return roads.nodes.contains { $0.rule == .free && simd_distance($0.at, p) < 14 } ? 2 : 1 }
                    return !land.holds(p) || canal.holds(p) || canal.edge(p, reach: 0.8) < 0.7 || lots.holds(p) && lots.edge(p, reach: 0.4) > 0.3 ? 1 : 0
                }
                var cuts: [Int: Int] = [:]                      // where a zebra begins
                for (z, q) in roads.zebras.enumerated() where q.road == e.road && q.usable {
                    let foot = q.at + rightOf(q.along) * k * o
                    let j = line.indices.min { simd_distance_squared(line[$0], foot) < simd_distance_squared(line[$1], foot) }!
                    if simd_distance(line[j], foot) < 1.2, kind[j] == 0 { cuts[j] = z }
                }
                var j = 0, at = tips[i * 4 + hand] ?? corner(line[0])
                while j < line.count - 1 {
                    var m = j + 1
                    let what = max(kind[j], kind[j + 1])
                    while m < line.count - 1, cuts[m] == nil, max(kind[m], kind[m + 1]) == what { m += 1 }
                    let to = m == line.count - 1 ? tips[i * 4 + 2 + hand] ?? corner(line[m]) : corner(line[m])
                    if what != 1 { link(at, to, what == 2 ? .mouth : .pavement, -1, e.road, Array(line[j...m]), -k) }
                    if let z = cuts[m] { foot[z, default: []].append(to) }
                    at = to; j = m
                }
            }
        }
        for (z, f) in foot.sorted(by: { $0.key < $1.key }) where f.count == 2 {
            let a = corners[f[0]].at, b = corners[f[1]].at
            link(f[0], f[1], .zebra, z, roads.zebras[z].road, [a, a + (b - a) / 2, b], 0)
        }
        foot = [:]
    }
    private var foot: [Int: [Int]] = [:]

    private func corner(_ p: P2) -> Int { corners.append(Corner(at: p)); return corners.count - 1 }

    private func link(_ a: Int, _ b: Int, _ kind: Kind, _ zebra: Int, _ road: String, _ q: [P2], _ wall: Float) {
        var t: [Float] = [0]
        for i in 1..<q.count { t.append(t[i - 1] + simd_distance(q[i], q[i - 1])) }
        let length = t[t.count - 1]
        guard length > 0.4 else {                               // too short to be a stretch of its own: the two ends are one
            for l in corners[b].links { if links[l].a == b { links[l].a = a }; if links[l].b == b { links[l].b = a }; corners[a].links.append(l) }
            for (z, f) in foot { foot[z] = f.map { $0 == b ? a : $0 } }
            return
        }
        let n = max(2, Int(length / 0.6))
        var j = 1, even: [P2] = []
        for i in 0...n {
            let s = length * Float(i) / Float(n)
            while j < t.count - 1, t[j] < s { j += 1 }
            even.append(q[j - 1] + (q[j] - q[j - 1]) * ((s - t[j - 1]) / max(t[j] - t[j - 1], 1e-6)))
        }
        let id = links.count
        links.append(Link(id: id, a: a, b: b, kind: kind, zebra: zebra, road: road, first: spot.count, count: n + 1, step: length / Float(n), length: length, wall: wall))
        var last: Float?
        for i in 0...n {
            let d = even[min(i + 1, n)] - even[max(i - 1, 0)]
            var h = atan2(d.y, d.x)
            if let l = last { h = l + turnOf(h - l) }
            last = h
            spot.append(P3(even[i], h))
        }
        corners[a].links.append(id); corners[b].links.append(id)
    }

    @inline(__always) func place(_ i: Int, _ s: Float) -> SIMD3<Float> {
        let l = links[i], u = simd_clamp(s, 0, l.length) / l.step, k = min(Int(u), l.count - 2)
        return spot[l.first + k] + (spot[l.first + k + 1] - spot[l.first + k]) * (u - Float(k))
    }
}
