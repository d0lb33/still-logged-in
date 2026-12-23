import Foundation
import simd

/// Everything that is being broken just now: cars that fold, against walls, against each other, against what stands on the street. Nothing in it, nothing to do.
final class Smash {
    typealias V2 = SIMD2<Float>
    typealias V3 = SIMD3<Float>
    static let from: Float = 1.7                         // m/s into something: below this a car only bumps, as it always did
    private static let lost: Float = 0.45                // m: metal gives way before it, so nothing gets this far into another car unless it began there
    static let looks = 8                                 // small steps in one tick of 1/240 s

    /// Something that stands with its foot in the ground. hold: N its foot can take; way: metres it bends before it goes.
    struct Post { var at: V2, r: Float, low: Float, high: Float, hold: Float, way: Float; var gone = V2(), given: Float = 0, broken = false, left: Float = 0 }

    // gap: how far off it is, less where the joint was when that was measured, so that it can be followed without asking again
    private struct Wall { var i: Int32, n: V3, gap: Float }
    private struct Edge { var a: Int32, b: Int32, t: Float, n: V3, gap: Float, post: Int }
    // up, share: the outline above or below, and how much of the push it takes, so that both cars are pushed at the same height
    private struct Meet { var i: Int32, a: Int32, b: Int32, t: Float, n: V3, gap: Float, up: Int32, share: Float }

    var cars: [Crush] = []
    var posts: [Post] = []
    var onTouch: ((Int) -> Void)?                        // it has begun to give
    var onBreak: ((Int, V2) -> Void)?                    // which post, and how fast the metal went that broke it

    /// Before each tick: whoever moves cars of his own puts them where they are.
    var before: ((Float) -> Void)?

    func tick(_ dt: Float, on ground: Ground) {
        before?(dt)
        meet(dt)
        let live = cars.filter(\.awake)
        guard !live.isEmpty else { return }
        let walls = live.map { near($0, ground, dt) }, edges = live.map { near($0, dt) }
        var meets: [(Crush, Crush, [Meet])] = []
        for c in live { for d in live where c !== d && simd_distance_squared(c.place, d.place) < 170 {
            let m = near(c, d, dt)
            if !m.isEmpty { meets.append((c, d, m)); c.paired = true; d.paired = true }
        } }
        // It brushed something first, and now comes the real thing: then it folds like the real thing.
        for (k, c) in live.enumerated() where c.tough > 1 {
            var v: Float = 0
            for w in walls[k] where abs(w.n.z) < 0.5 { v = max(v, -simd_dot(c.velocity, w.n)) }
            for e in edges[k] where !posts[e.post].broken { v = max(v, simd_dot(c.velocity, e.n)) }
            for m in meets where m.0 === c || m.1 === c { let u = m.0.velocity - m.1.velocity; for x in m.2 { v = max(v, abs(simd_dot(u, x.n)) * 0.8) } }
            c.loosen(v)
        }
        let h = dt / Float(Self.looks), was = live.map(\.velocity)
        for _ in 0..<Self.looks {
            for k in posts.indices { posts[k].left = posts[k].hold * h }
            for c in live { c.strain(h) }
            for (k, c) in live.enumerated() { against(c, walls[k], h); against(c, edges[k], h) }
            for m in meets { against(m.0, m.1, m.2, h) }
            for c in live { c.move(h) }
        }
        for m in meets {
            apart(m.0, m.1, m.2, dt)
            // On their way apart again.
            var d = m.0.place - m.1.place; d.z = 0
            if simd_dot(m.0.velocity - m.1.velocity, d) > 0.1 * simd_length(d) { m.0.yield(Crush.stay); m.1.yield(Crush.stay) }
        }
        for (k, c) in live.enumerated() { c.read(dt); if simd_length(c.velocity - was[k]) > 0.4 { c.again() }; c.ease(dt) }
    }

    /// Stiff cars about to run into something hard enough to bend become soft, and so does what they run into.
    private func meet(_ dt: Float) {
        for (k, c) in cars.enumerated() {
            let fast = simd_length(c.velocity)
            if !c.awake, fast > Self.from {
                let back = c.pose.inverse, m = c.bones.shape.middle, reach = fast * dt * 1.5 + 0.02
                for q in posts where !q.broken && simd_distance_squared(q.at, V2(c.place.x, c.place.y)) < max(9, (c.bones.long + 0.6) * (c.bones.long + 0.6)) {
                    let l = back.act(V3(q.at.x + q.gone.x, q.at.y + q.gone.y, c.place.z) - c.place) + m, u = back.act(c.velocity)
                    for ring in c.bones.rings {
                        let e = Self.edge(ring, V2(l.x, l.y)) { V2(c.rest[$0].x, c.rest[$0].y) }
                        if e.gap - q.r < reach, simd_dot(V2(u.x, u.y), e.n) > Self.from { c.wake(hard: simd_dot(V2(u.x, u.y), e.n)); break }
                    }
                    if c.awake { break }
                }
            }
            for d in cars[(k + 1)...] where !(c.awake && d.awake) {
                let far = simd_distance_squared(c.place, d.place), u = c.velocity - d.velocity
                let from = c.awake || d.awake ? 0.6 : Self.from           // what is soft already pushes softly at anything
                guard far < max(36, (c.bones.long + d.bones.long + 0.5) * (c.bones.long + d.bones.long + 0.5)), simd_length_squared(u) > from * from else { continue }
                if let v = Self.near(c, d, u, dt, from) ?? Self.near(d, c, -u, dt, from) { c.wake(hard: v * 0.8); d.wake(hard: v * 0.8) }       // each takes its share
            }
        }
    }
    /// How fast a corner of c comes in, if it would be at the outline of d within the next tick.
    private static func near(_ c: Crush, _ d: Crush, _ u: V3, _ dt: Float, _ from: Float) -> Float? {
        let there = d.pose.inverse, m = d.bones.shape.middle, reach = simd_length(u) * dt * 1.5 + 0.02, way = there.act(u), ring = c.bones.rings[1], other = d.bones.rings[1]
        for i in ring {
            let s = c.rest[Int(i)], w = c.place + c.pose.act(V3(s.x, s.y, s.z) - c.bones.shape.middle), l = there.act(w - d.place) + m
            guard abs(l.x) < 1.6, abs(l.y) < max(3.6, d.bones.long + 1) else { continue }
            let e = edge(other, V2(l.x, l.y)) { V2(d.rest[$0].x, d.rest[$0].y) }
            if e.gap < reach, simd_dot(V2(way.x, way.y), e.n) < -from { return -simd_dot(V2(way.x, way.y), e.n) }
        }
        return nil
    }

    // MARK: what is close

    private func near(_ c: Crush, _ ground: Ground, _ dt: Float) -> [Wall] {
        var out: [Wall] = []
        let reach = 0.05 + simd_length(c.velocity) * dt * 1.5, p = V2(c.place.x, c.place.y)
        let wide = c.bones.long > 2.7 || ground.clear(p).distance < min(ground.reach - 0.01, 3.3), floor = ground.height(p), up = Self.lie(ground, p)
        let close = wide ? posts.filter { simd_distance_squared($0.at, p) < max(12, (c.bones.long + 1) * (c.bones.long + 1)) } : []
        for i in 0..<c.n {
            let q = Int32(i), s = c.point(i), g = V2(s.x, s.y)
            if wide {
                let w = ground.wall(g)
                if w.distance < reach, simd_length_squared(w.away) > 0.25, !close.contains(where: { abs(simd_distance(g, $0.at) - $0.r - w.distance) < 0.17 }) {       // a post is not a wall: it answers for itself
                    var n = simd_normalize(V3(w.away.x, w.away.y, 0)), far = w.distance
                    // Something thin that has got between this point and the middle of the car: the nearest way out would draw the car on through it. The way out is the way it came.
                    let r = c.rest[i], m = c.place + c.pose.act(V3(r.x * 0.2, simd_clamp(r.y, -1.2, 1.2), r.z) - c.bones.shape.middle), home = V2(m.x, m.y) - g, l = simd_length(home)
                    if l > 0.1, simd_dot(home, V2(n.x, n.y)) < -0.15 * l, let deep = Self.behind(ground, g, V2(n.x, n.y)) { n = -n; far = -deep }
                    out.append(Wall(i: q, n: n, gap: far - simd_dot(c.spot(i), n))) }
            }
            if s.z < floor + 0.5 {                        // the road, for a car on its side or a bumper on the ground
                let z = ground.height(g)
                if s.z - z < 0.08 + reach { out.append(Wall(i: q, n: up, gap: (s.z - z) * up.z - simd_dot(c.spot(i), up))) }
            }
        }
        return out
    }
    /// How the road lies here, up. A kerb is a step in it, not a ramp: taken for one, it threw whatever slid over it metres into the air. So of the two sides the flatter one counts.
    private static func lie(_ ground: Ground, _ p: V2) -> V3 {
        let d: Float = 0.6, z = ground.height(p)
        func slope(_ e: V2) -> Float { let a = ground.height(p + e * d) - z, b = z - ground.height(p - e * d); return (abs(a) < abs(b) ? a : b) / d }
        return simd_normalize(V3(-slope(V2(1, 0)), -slope(V2(0, 1)), 1))
    }
    /// How far it is from p, against n, to the other side of a thin wall; nothing if it is not thin.
    private static func behind(_ ground: Ground, _ p: V2, _ n: V2) -> Float? {
        var t: Float = 0, least = Float.infinity                              // a fence is thinner than the cells of the plan: there it only gets near to nothing
        while t < 0.8 {
            let d = ground.wall(p - n * t).distance
            if d > max(least, 0) + 0.05, least < 0.2 { return t - 0.05 }
            least = min(least, d); t += 0.04
        }
        return nil
    }
    /// The nearest place on an outline: which edge, how far along it, the way out, and how far outside (less than none: inside).
    @inline(__always) private static func edge(_ ring: [Int32], _ p: V2, _ at: (Int) -> V2) -> (a: Int32, b: Int32, t: Float, n: V2, gap: Float) {
        var best = Float.infinity, inside = false, ia = ring[ring.count - 1], out = (a: ia, b: ia, t: Float(0), n: V2(1, 0), gap: Float(0)), off = V2(), face = V2()
        var a = at(Int(ia))
        for ib in ring {
            let b = at(Int(ib)), e = b - a, d = p - a
            if (a.y > p.y) != (b.y > p.y), p.x < e.x * (p.y - a.y) / e.y + a.x { inside.toggle() }
            let l = max(simd_length_squared(e), 1e-6), t = simd_clamp(simd_dot(d, e) / l, 0, 1), r = d - e * t, q = simd_length_squared(r)
            if q < best { best = q; out.a = ia; out.b = ib; out.t = t; off = r; face = V2(e.y, -e.x) / l.squareRoot() }
            a = b; ia = ib
        }
        // On an edge the way out is square to it; past a corner it leads from the corner.
        let far = best.squareRoot(), way = inside || far < 1e-4 ? face : off / far
        out.n = way
        out.gap = inside ? -far : far
        return out
    }
    private func near(_ c: Crush, _ dt: Float) -> [Edge] {
        var out: [Edge] = []
        guard !posts.isEmpty else { return out }
        let p = V2(c.place.x, c.place.y), o = c.origin, reach = 0.06 + simd_length(c.velocity) * dt * 1.5
        for (k, q) in posts.enumerated() where !q.broken && simd_distance_squared(q.at, p) < max(10, (c.bones.long + 0.7) * (c.bones.long + 0.7)) {
            for ring in c.bones.rings {
                let at = q.at + q.gone - V2(o.x, o.y), e = Self.edge(ring, at, { let s = c.spot($0); return V2(s.x, s.y) })
                guard e.gap - q.r < reach else { continue }
                func touch(_ a: Int32, _ b: Int32, _ t: Float, _ w: V2, _ gap: Float) {
                    let s = c.spot(Int(a)) * (1 - t) + c.spot(Int(b)) * t, z = s.z + o.z, n = V3(w.x, w.y, 0)      // n points out of the car, toward the post
                    if z > q.low, z < q.high { out.append(Edge(a: a, b: b, t: t, n: n, gap: gap - q.r + simd_dot(s, n) - simd_dot(q.gone, w), post: k)) }
                }
                if e.gap <= 0 { touch(e.a, e.b, e.t, e.n, e.gap); continue }
                // The metal wraps round it, so every edge that is close holds it, not only the nearest.
                var ia = ring[ring.count - 1]
                for ib in ring {
                    let s = c.spot(Int(ia)), u = c.spot(Int(ib)), a = V2(s.x, s.y), d = V2(u.x, u.y) - a, t = simd_clamp(simd_dot(at - a, d) / max(simd_length_squared(d), 1e-6), 0, 1), off = at - a - d * t, far = simd_length(off)
                    if far - q.r < reach, far > 1e-4, t < 1 { touch(ia, ib, t, off / far, far) }       // a joint belongs to the edge after it
                    ia = ib
                }
            }
            // and the engine, the firewall, the floor behind it: folded metal is a hand thick, and there it ends
            let at = q.at + q.gone - V2(o.x, o.y), thick: Float = 0.10
            for line in c.bones.inner { for m in 1..<line.count {
                let a = Int(line[m - 1]), b = Int(line[m]), s = c.spot(a), u = c.spot(b), p = V2(s.x, s.y), d = V2(u.x, u.y) - p, l = max(simd_length(d), 1e-3), t = simd_dot(at - p, d) / (l * l)
                guard t >= 0, t < 1 else { continue }
                let face = V2(d.y, -d.x) / l, gap = simd_dot(at - p, face) - q.r - thick
                guard gap < reach, gap > -0.35, s.z + o.z > q.low, s.z + o.z < q.high else { continue }
                let w = s * (1 - t) + u * t, n = V3(face.x, face.y, 0)
                out.append(Edge(a: line[m - 1], b: line[m], t: t, n: n, gap: gap + simd_dot(w, n) - simd_dot(q.gone, face), post: k))
            } }
        }
        return out
    }
    private func near(_ c: Crush, _ d: Crush, _ dt: Float) -> [Meet] {
        var out: [Meet] = []
        let reach = 0.05 + simd_length(c.velocity - d.velocity) * dt * 1.5, shift = c.origin - d.origin
        var lo = V2(repeating: 1e9), hi = V2(repeating: -1e9)
        for r in d.bones.rings { for i in r { let s = d.spot(Int(i)); lo = simd_min(lo, V2(s.x, s.y)); hi = simd_max(hi, V2(s.x, s.y)) } }
        lo -= reach; hi += reach
        for r in c.bones.rings { for i in r {
            let s = c.spot(Int(i)) + shift, p = V2(s.x, s.y)
            guard all(p .> lo), all(p .< hi) else { continue }
            var ring = 0, off = Float.infinity            // the outline of the other that is nearest in height
            for (m, q) in d.bones.rings.enumerated() { let z = abs(d.spot(Int(q[q.count / 4])).z - s.z); if z < off { off = z; ring = m } }
            let e = Self.edge(d.bones.rings[ring], p, { let s = d.spot($0); return V2(s.x, s.y) })
            guard e.gap < reach else { continue }
            let t = d.spot(Int(e.a)) * (1 - e.t) + d.spot(Int(e.b)) * e.t, n = V3(e.n.x, e.n.y, 0)
            // The joint is seldom at the height of an outline: the next one, on its side, takes its part. Otherwise every push would also turn the pair over.
            let to = ring + (s.z > t.z ? 1 : -1)
            var up: Int32 = 0, share: Float = 0
            if to >= 0, to < d.bones.rings.count {
                up = d.bones.rings[to][0] - d.bones.rings[ring][0]                       // the outlines run alike, joint for joint
                let z = d.spot(Int(e.a + up)).z * (1 - e.t) + d.spot(Int(e.b + up)).z * e.t
                share = abs(z - t.z) > 0.03 ? simd_clamp((s.z - t.z) / (z - t.z), 0, 1) : 0
            }
            out.append(Meet(i: i, a: e.a, b: e.b, t: e.t, n: n, gap: e.gap - simd_dot(c.spot(Int(i)) - t, n), up: up, share: share))
        } }
        return out
    }

    // MARK: what gives way to what

    /// The speed two things may still have toward each other: as much as there is room for; if they are already in each other, a little apart.
    @inline(__always) private func room(_ gap: Float, _ h: Float) -> Float { gap < 0 ? min(-gap * 0.12 / h, 1.2) : -gap / h }
    private func against(_ c: Crush, _ list: [Wall], _ h: Float) {
        for w in list {
            let i = Int(w.i), gap = simd_dot(c.spot(i), w.n) + w.gap, u = c.speed(i), into = simd_dot(u, w.n), out = room(gap, h)
            guard into < out else { continue }
            let m = c.bones.mass[i], j = (out - into) * m, flat = u - w.n * into, l = simd_length(flat)
            var k = w.n * j
            if l > 1e-3 { k -= flat / l * min(l * m, j * (w.n.z > 0.5 ? 0.45 : 0.32)) }
            c.give(i, k)
            if gap < 0.01 { c.felt(i, j, l) }
        }
    }
    private func against(_ c: Crush, _ list: [Edge], _ h: Float) {
        for e in list where !posts[e.post].broken {
            let a = Int(e.a), b = Int(e.b), n = e.n, post = posts[e.post]
            let s = c.spot(a) * (1 - e.t) + c.spot(b) * e.t, u = c.speed(a) * (1 - e.t) + c.speed(b) * e.t
            let gap = e.gap - simd_dot(s, n) + simd_dot(V3(post.gone.x, post.gone.y, 0), n), into = simd_dot(u, n), out = -room(gap, h)
            guard into > out else { continue }
            let m = 1 / ((1 - e.t) * (1 - e.t) * c.v[a].w + e.t * e.t * c.v[b].w), can = post.left
            var j = (into - out) * m
            if j > can {
                // The foot gives: the post goes with the car for as far as it bends, then lets go.
                j = can
                let go = max(0, into - j / m) * h
                if posts[e.post].given == 0 { onTouch?(e.post) }
                posts[e.post].gone += V2(n.x, n.y) * go; posts[e.post].given += go
                if posts[e.post].given > post.way { posts[e.post].broken = true; onBreak?(e.post, V2(u.x, u.y)) }
            }
            posts[e.post].left -= j
            let flat = u - n * into, l = simd_length(flat)
            var g = n * -j
            if l > 1e-3 { g -= flat / l * min(l * m, j * 0.25) }
            c.give(a, g * (1 - e.t)); c.give(b, g * e.t)
            if gap < 0.01 { c.felt(a, j, l) }
        }
    }
    /// Two cars that are in each other, however that came about, are drawn apart along the line between them: at walking pace, both as a whole, without giving them any speed.
    private func apart(_ c: Crush, _ d: Crush, _ list: [Meet], _ dt: Float) {
        guard !(c.old && d.old) else { return }               // two that have come to rest in each other stay so
        var deep: Float = 0
        for e in list { let t = d.spot(Int(e.a)) * (1 - e.t) + d.spot(Int(e.b)) * e.t; deep = max(deep, -(e.gap + simd_dot(c.spot(Int(e.i)) - t, e.n))) }
        guard deep > 0.03 else { return }
        var way = c.place - d.place; way.z = 0
        let l = simd_length(way); way = l > 0.05 ? way / l : c.pose.act(V3(1, 0, 0))
        let go = min(deep * 4, 0.8) * dt / 2, m = c.bones.total + d.bones.total       // the lighter one goes further; asked twice, once from each side
        c.shift(way * (go * 2 * d.bones.total / m)); d.shift(way * (-go * 2 * c.bones.total / m))
    }
    private func against(_ c: Crush, _ d: Crush, _ list: [Meet], _ h: Float) {
        for e in list {
            let i = Int(e.i), a = Int(e.a), b = Int(e.b), n = e.n
            let t = d.spot(a) * (1 - e.t) + d.spot(b) * e.t, gap = e.gap + simd_dot(c.spot(i) - t, n)
            guard gap > -Self.lost else { continue }                                    // so far in, no way out is the right one: apart() alone
            let a2 = a + Int(e.up), b2 = b + Int(e.up), wa = (1 - e.t) * (1 - e.share), wb = e.t * (1 - e.share), wc = (1 - e.t) * e.share, wd = e.t * e.share
            let u = c.speed(i) - d.speed(a) * wa - d.speed(b) * wb - d.speed(a2) * wc - d.speed(b2) * wd
            let into = simd_dot(u, n), out = gap < 0 ? 0 : room(gap, h)                 // in each other already: no further in, but never flung out
            guard into < out else { continue }
            var give = c.v[i].w + wa * wa * d.v[a].w + wb * wb * d.v[b].w
            if e.share > 0 { give += wc * wc * d.v[a2].w + wd * wd * d.v[b2].w }
            let m = 1 / give, j = (out - into) * m, flat = u - n * into, l = simd_length(flat)
            var k = n * j
            if l > 1e-3 { k -= flat / l * min(l * m, j * 0.3) }
            c.give(i, k); d.give(a, k * -wa); d.give(b, k * -wb)
            if e.share > 0 { d.give(a2, k * -wc); d.give(b2, k * -wd) }
            if gap < 0.01 { c.felt(i, j, l); d.felt(a, j, l) }
        }
    }
}
