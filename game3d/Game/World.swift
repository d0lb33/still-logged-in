import Foundation
import simd

/// The shape of a room, without its looks: floors, doors, and things that can be used.
final class Place {
    let name: String
    let meta: RoomFile.Meta
    let walks: [RoomFile.Walk]
    private let field: [UInt8]

    init(name: String, meta: RoomFile.Meta, walks: [RoomFile.Walk], nav: Data) {
        self.name = name
        self.meta = meta
        self.walks = walks
        field = [UInt8](nav)
    }
    convenience init(room: Room) { self.init(name: room.name, meta: room.file.meta, walks: room.file.nav ?? [], nav: room.nav) }
    /// A place drawn some other way, such as the street.
    convenience init(name: String, folder: URL) throws {
        struct File: Decodable { var meta: RoomFile.Meta, nav: [RoomFile.Walk] }
        let f = try JSONDecoder().decode(File.self, from: Data(contentsOf: folder.appendingPathComponent("place.json")))
        let nav = try Data(contentsOf: folder.appendingPathComponent("nav.bin"))
        guard f.nav.allSatisfy({ $0.at + $0.w * $0.h <= nav.count }) else { throw PackFault.damaged(name) }
        self.init(name: name, meta: f.meta, walks: f.nav, nav: nav)
    }

    struct Floor { var z: Float, clear: Float, surface: String, wet: Bool, place: Place }

    /// What is underfoot here, if anything: the nearest floor in height, and how far the closest obstacle is.
    /// Where floors overlap you stand on the highest one a step can reach, if there is room on it. That is what carries feet on to a stair.
    static func better(_ z: Float, _ clear: Float, than b: Floor) -> Bool {
        let room = World.radius - 0.012
        if abs(z - b.z) < 0.08 || min(clear, b.clear) < room { return clear > b.clear }
        return z > b.z
    }
    func floor(_ p: V3, step: Float = 0.45) -> Floor? {
        var best: Floor?
        for w in walks {
            let gx = (p.x - w.x) / w.cell - 0.5, gy = (p.y - w.y) / w.cell - 0.5
            let i = Int(gx.rounded(.down)), j = Int(gy.rounded(.down))
            guard i >= -1, j >= -1, i < w.w, j < w.h else { continue }
            let z = w.plane.x * p.x + w.plane.y * p.y + w.plane.z
            guard abs(z - p.z) < step else { continue }
            // Nearest cell says whether we are on the sheet at all; the four around it give a smooth distance.
            let ni = Int(gx.rounded()), nj = Int(gy.rounded())
            guard ni >= 0, nj >= 0, ni < w.w, nj < w.h, field[w.at + nj * w.w + ni] > 0 else { continue }
            func at(_ a: Int, _ b: Int) -> Float {
                guard a >= 0, b >= 0, a < w.w, b < w.h else { return -1 }
                let v = field[w.at + b * w.w + a]
                return v == 0 ? -1 : Float(v - 1) / 254 * w.reach
            }
            let here = at(ni, nj), fx = gx - Float(i), fy = gy - Float(j)
            func or(_ v: Float) -> Float { v < 0 ? here : v }
            let c = simd_mix(simd_mix(or(at(i, j)), or(at(i + 1, j)), fx), simd_mix(or(at(i, j + 1)), or(at(i + 1, j + 1)), fx), fy)
            if let b = best, !Self.better(z, c, than: b) { continue }
            best = Floor(z: z, clear: c, surface: w.surface, wet: w.wet, place: self)
        }
        return best
    }
}

/// A door leaf, a drawer, a lid: something on a hinge or a slide.
final class Leaf {
    let place: String, info: RoomFile.Door
    var amount: Float = 0           // 0 shut, 1 open
    var speed: Float = 0
    var goal: Float? = nil
    var freed: Bool
    var held = false
    var box: (lo: V3, hi: V3)? = nil     // for drawers and lids, whose hinge says little about where they are
    init(place: String, info: RoomFile.Door) {
        self.place = place
        self.info = info
        freed = info.stiff == 0
    }
    var use: String { info.use ?? "door.\(info.name)" }
    var isDoor: Bool { info.slide == nil && abs((info.axis ?? V3(0, 0, 1)).z) > 0.9 && simd_length(V3(info.width[0], info.width[1], 0)) > 0.55 }
    var angle: Float { amount * info.open * .pi / 180 }

    var matrix: float4x4 {
        if let s = info.slide {
            var m = matrix_identity_float4x4
            m.columns.3 = V4(s * amount, 1)
            return m
        }
        let q = simd_quatf(angle: angle, axis: simd_normalize(info.axis ?? V3(0, 0, 1)))
        var m = float4x4(q)
        m.columns.3 = V4(info.hinge - q.act(info.hinge), 1)
        return m
    }
    /// The leaf as a line on the floor, where it is now.
    var line: (a: V3, b: V3) {
        let w = V3(info.width[0], info.width.count > 1 ? info.width[1] : 0, 0)
        return (info.hinge, info.hinge + simd_quatf(angle: angle, axis: V3(0, 0, 1)).act(w))
    }
}

/// Everything the feet and fingers need to know. No drawing, no story.
final class World {
    private(set) var places: [String: Place] = [:]
    private(set) var leaves: [String: Leaf] = [:]           // "room/name"
    static let radius: Float = 0.21

    /// Where you are and what it opens on to. Rooms that are only being kept ready may lie across the same ground, and must not be felt.
    var near: Set<String> = []
    func felt(_ n: String) -> Bool { near.contains(n) && places[n] != nil }

    func add(_ p: Place) {
        places[p.name] = p
        for d in p.meta.doors + (p.meta.slides ?? []) where leaves["\(p.name)/\(d.name)"] == nil {
            leaves["\(p.name)/\(d.name)"] = Leaf(place: p.name, info: d)
        }
    }
    func remove(_ name: String) { places[name] = nil }     // doors remember how they were left

    func floor(_ p: V3, step: Float = 0.45) -> Place.Floor? {
        var best: Place.Floor?
        for q in places.values.sorted(by: { $0.name < $1.name }) where near.contains(q.name) {
            guard let f = q.floor(p, step: step) else { continue }
            if let b = best, !Place.better(f.z, f.clear, than: b) { continue }
            best = f
        }
        return best
    }

    private func leafPush(_ p: V3) -> V3 {
        var out = V3()
        for l in leaves.values where l.isDoor && felt(l.place) && abs(l.info.hinge.z - p.z) < 1.2 {
            let (a, b) = l.line, d = b - a
            let t = simd_clamp(simd_dot(V3(p.x - a.x, p.y - a.y, 0), d) / simd_length_squared(d), 0, 1)
            var away = p - (a + d * t)
            away.z = 0
            let r = simd_length(away), want = Self.radius + 0.05
            if r < want { out += (r > 1e-4 ? away / r : V3(-d.y, d.x, 0) / simd_length(d)) * (want - r) }
        }
        return out
    }

    /// Is there room to stand here?
    func fits(_ p: V3, slack: Float = 0) -> Place.Floor? {
        guard let f = floor(p), f.clear >= Self.radius - slack else { return nil }
        return f
    }

    /// Somebody at p, going `way`, is held up by the post or the leaf of a door that stands open. The way round it and through, point by point, and which way "through" is. Nobody means to walk into a door.
    /// wide: they keep pushing, so a door a little further along the wall is meant as well.
    func round(_ p: V3, _ way: V3, wide more: Bool) -> (points: [V3], through: V3)? {
        var best: (goal: V3, through: V3, off: Float)?
        for l in leaves.values where l.isDoor && l.amount > 0.35 && felt(l.place) && abs(l.info.hinge.z - p.z) < 1.2 {
            let was = l.amount; l.amount = 0; let shut = l.line; l.amount = was
            let a = shut.a; var b = shut.b
            if let n = l.info.partner, let q = leaf(l.place, n), q.amount > 0.35 { let w = q.amount; q.amount = 0; b = q.line.a; q.amount = w }
            let along = V3(b.x - a.x, b.y - a.y, 0), wide = simd_length(along); guard wide > 0.5 else { continue }
            let d = along / wide, m = (a + b) / 2 - p, off = abs(simd_dot(V3(m.x, m.y, 0), d)); var n = V3(-d.y, d.x, 0), far = simd_dot(V3(m.x, m.y, 0), n)
            if abs(far) < 0.25 ? simd_dot(way, n) < 0 : far < 0 { n = -n; far = -far }
            guard far < 1.6, off < wide / 2 + (more ? 1.10 : 0.45), simd_dot(way, n) > 0.42 else { continue }
            if best == nil || off < best!.off { best = (p + V3(m.x, m.y, 0) + n * 0.45, n, off) }
        }
        guard let to = best else { return nil }
        // the shortest way over a small net of places where one can stand
        let e: Float = 0.1, r = 24, w = 2 * r + 1, x = V3(to.through.y, -to.through.x, 0), g = to.goal - p, gi = Int((simd_dot(g, x) / e).rounded()), gj = Int((simd_dot(g, to.through) / e).rounded())
        guard abs(gi) <= r, abs(gj) <= r else { return nil }
        var cost = [Float](repeating: .infinity, count: w * w), from = [Int](repeating: -1, count: w * w), done = [Bool](repeating: false, count: w * w), at = [V3](repeating: p, count: w * w), open = [r * w + r]; cost[open[0]] = 0
        let end = (gj + r) * w + gi + r
        while !open.isEmpty {
            func guess(_ k: Int) -> Float { cost[k] + simd_length(SIMD2(Float(k % w - r - gi), Float(k / w - r - gj))) }
            let o = open.indices.min { guess(open[$0]) < guess(open[$1]) }!, k = open.remove(at: o)
            if done[k] { continue }; done[k] = true; if k == end { break }
            for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)] {
                let i = k % w + dx, j = k / w + dy, q = j * w + i; guard i >= 0, j >= 0, i < w, j < w, !done[q] else { continue }
                let c = cost[k] + (dx != 0 && dy != 0 ? 1.414 : 1); guard c < cost[q], c < 38 else { continue }
                var s = p + x * (Float(i - r) * e) + to.through * (Float(j - r) * e); s.z = at[k].z
                guard let f = floor(s), f.clear >= Self.radius, simd_length(leafPush(s)) < 0.004 else { done[q] = true; continue }
                s.z = f.z; at[q] = s; cost[q] = c; from[q] = k; open.append(q)
            }
        }
        guard done[end], from[end] >= 0 else { return nil }
        var points: [V3] = [], k = end; while from[k] >= 0 { points.append(at[k]); k = from[k] }
        return (points.reversed(), to.through)
    }

    /// Walk, sliding along whatever is in the way. Returns the new position and what is underfoot.
    func walk(_ from: V3, by move: V3) -> (at: V3, floor: Place.Floor?) {
        var p = from
        let n = max(1, Int((simd_length(move) / 0.04).rounded(.up)))
        for _ in 0..<n {
            let d = move / Float(n)
            for try_ in [d, V3(d.x, 0, 0), V3(0, d.y, 0)] {
                guard let q = settle(p + try_, from: p) else { continue }
                p = q
                break
            }
        }
        return (p, floor(p))
    }

    private func settle(_ start: V3, from: V3) -> V3? {
        var p = start
        for _ in 0..<4 {
            let push = leafPush(p)
            p += push
            guard let f = floor(p) else { return nil }
            if f.clear < Self.radius {
                let e: Float = 0.05
                func c(_ d: V3) -> Float { floor(p + d)?.clear ?? 0 }
                var g = V3(c(V3(e, 0, 0)) - c(V3(-e, 0, 0)), c(V3(0, e, 0)) - c(V3(0, -e, 0)), 0)
                let l = simd_length(g)
                guard l > 1e-4 else { break }
                g /= l
                p += g * (Self.radius - f.clear + 0.002)
            } else if simd_length(push) < 1e-4 {
                p.z = f.z
                return p
            }
        }
        // Being slightly squeezed is better than being stuck: accept anything that is no worse than where we were.
        guard let f = floor(p) else { return nil }
        let was = floor(from)?.clear ?? 0
        guard f.clear >= min(Self.radius - 0.012, was - 0.0005), simd_length(leafPush(p)) <= max(0.012, simd_length(leafPush(from)) + 0.0005) else { return nil }
        p.z = f.z
        return p
    }

    /// Move doors along. A leaf never passes through the person standing in it: it nudges them, or waits.
    func swing(_ dt: Float, person: inout V3) -> [Leaf] {
        var moved: [Leaf] = []
        for l in leaves.values where places[l.place] != nil {
            let was = l.amount
            if let g = l.goal, !l.held {
                let k = l.info.slide == nil ? Float(9) : 14
                l.speed += ((g - l.amount) * k - l.speed * 5.2) * dt
                l.amount += l.speed * dt
                if abs(g - l.amount) < 0.002, abs(l.speed) < 0.02 { l.amount = g; l.speed = 0; l.goal = nil }
            } else if !l.held, abs(l.speed) > 0.001 {
                l.speed *= exp(-dt * 2.4)
                l.amount += l.speed * dt
            }
            if l.amount < 0 { l.amount = 0; l.speed = 0 }
            if l.amount > 1 { l.amount = 1; l.speed = 0 }
            guard l.amount != was else { continue }
            if l.isDoor {
                let push = leafPush(person)
                if simd_length(push) > 0.001 {
                    if let q = settle(person + push, from: person) { person = q } else { l.amount = was; l.speed = 0; continue }
                }
            }
            moved.append(l)
        }
        return moved
    }

    func leaf(_ room: String, _ name: String) -> Leaf? { leaves["\(room)/\(name)"] }
    func pair(_ l: Leaf) -> [Leaf] { [l] + (l.info.partner.flatMap { leaf(l.place, $0) }.map { [$0] } ?? []) }

    // MARK: reaching for things

    enum Hit { case leaf(Leaf), use(String, RoomFile.Use) }

    /// Where a finger lands: the nearest usable thing along a line from the eye.
    func touch(_ eye: V3, _ dir: V3, in rooms: [String], doors: [String] = [], extra: (String, RoomFile.Use) -> Bool = { _, _ in true }, moved: (String, String) -> float4x4? = { _, _ in nil }) -> (hit: Hit, distance: Float)? {
        var best: (hit: Hit, distance: Float, size: Float, lo: V3, hi: V3)?
        func offer(_ h: Hit, _ t: Float, _ size: Float, _ reach: Float, _ lo: V3 = V3(repeating: 1e9), _ hi: V3 = V3(repeating: 1e9)) {
            guard t <= reach else { return }
            func holds(_ a: V3, _ b: V3, _ p: V3) -> Bool { p.x > a.x && p.y > a.y && p.z > a.z && p.x < b.x && p.y < b.y && p.z < b.z }
            // Small things sitting on or inside big ones win.
            if let b = best {
                if holds(b.lo, b.hi, (lo + hi) / 2), size < b.size { best = (h, t, size, lo, hi); return }
                if holds(lo, hi, (b.lo + b.hi) / 2), size > b.size { return }
                if !(t < b.distance - 0.35 || (t < b.distance + 0.35 && size < b.size)) { return }
            }
            best = (h, t, size, lo, hi)
        }
        // Doors that belong to the room on the other side: shut, that room is not drawn, but its door is still in front of you.
        for r in rooms + near.sorted().filter({ !rooms.contains($0) }) {
            guard let p = places[r] else { continue }
            let drawn = rooms.contains(r)
            for u in p.meta.uses where drawn && extra(r, u) {
                var c = u.center
                if let n = u.node, let m = moved(r, n) { let q = m * V4(c, 1); c = q.xyz }
                let half = simd_max(u.size / 2, V3(repeating: 0.05))
                if let t = Self.box(eye, dir, c - half, c + half) { offer(.use(r, u), t, simd_length(u.size), u.reach + 0.5, c - half, c + half) }
            }
            for l in leaves.values where l.place == r && (drawn || doors.contains(l.use)) {
                if l.info.slide != nil || !l.isDoor {
                    guard let b = l.box else { continue }
                    let c = (l.matrix * V4((b.lo + b.hi) / 2, 1)).xyz
                    let half = simd_max((b.hi - b.lo) / 2, V3(repeating: 0.06))
                    if let t = Self.box(eye, dir, c - half, c + half) { offer(.leaf(l), t, 0.6, 1.9) }
                    continue
                }
                let (a, b) = l.line, n = simd_normalize(V3(-(b - a).y, (b - a).x, 0)), k = simd_dot(dir, n)
                guard abs(k) > 0.05 else { continue }
                let t = simd_dot(a - eye, n) / k
                guard t > 0 else { continue }
                let q = eye + dir * t, s = simd_dot(q - a, b - a) / simd_length_squared(b - a)
                if s > -0.02, s < 1.02, q.z > a.z, q.z < a.z + 2.4 { offer(.leaf(l), t, 2.2, 2.4) }
            }
        }
        return best.map { ($0.hit, $0.distance) }
    }

    static func box(_ o: V3, _ d: V3, _ lo: V3, _ hi: V3) -> Float? {
        let inv = V3(1 / (abs(d.x) < 1e-6 ? 1e-6 : d.x), 1 / (abs(d.y) < 1e-6 ? 1e-6 : d.y), 1 / (abs(d.z) < 1e-6 ? 1e-6 : d.z))
        let a = (lo - o) * inv, b = (hi - o) * inv
        let n = simd_reduce_max(simd_min(a, b)), f = simd_reduce_min(simd_max(a, b))
        return f >= max(n, 0) ? max(n, 0) : nil
    }
}
