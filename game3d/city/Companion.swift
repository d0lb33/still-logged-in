import Foundation
import simd

/// Sam on his own feet: he waits, walks beside Jules, goes round to his own door, opens it, gets in and out, and goes away.
/// While `bodied` he is a walker (Jules.friend) with his own face on; while he sits he is Roam's passenger. The two never show at the same time, and neither is ever a head alone.
final class Companion {
    typealias P2 = SIMD2<Float>
    typealias V3 = SIMD3<Float>
    enum State: String { case away, waiting, following, toCar, atDoor, gettingIn, seated, gettingOut, leaving }
    /// What he has to know, once a picture. clear: how much room there is round a point and which way to more of it, walls and traffic, not Jules and not the car.
    struct World {
        var car: float4x4, jules: P2, eye: V3, clock: Float, driving: Bool, clear: (P2) -> (distance: Float, away: P2), height: (P2) -> Float
    }
    private(set) var state = State.away
    /// The passenger's door, 0...1.
    private(set) var doorOpen: Float = 0
    /// After getOut: he has gone.
    private(set) var done = false
    /// The walker draws him; else, when he is seated, Roam's passenger does.
    var bodied: Bool { ![.away, .seated].contains(state) && city.jules?.friendly == true }
    var folk: Folk? { bodied ? Folk(figure: Jules.friend, at: V3(at.x, at.y, high), yaw: yaw, walked: walked, still: simd_length(v) < 0.2 ? 1 : 0, time: clock) : nil }
    /// "open", "close": the passenger's door, for whoever makes the noise. "step": a boot, with where it is.
    var onSound: ((String, V3) -> Void)?
    /// Seconds it takes him to get in or out.
    var long: Float = 2.5

    private let city: City
    private(set) var at = P2(), yaw: Float = 0                                    // Folk.yaw: he faces (sin, -cos)
    private var v = P2(), high: Float = 0, walked: Float = 0, clock: Float = 0, strode: Float = 0
    private var u: Float = 0, boards = false, leaves = (open: false, away: true)
    private var was = P2(repeating: .nan), pace = P2(), side: Float = 0, alone: Float = 0, course = P2(), glance: Float = 0, looks = true
    static let seat = V3(0.36, 0.19, 1.18)                                          // City.seat, mirrored
    private let way = Boarding(left: false, seat: Companion.seat)
    init(city: City) { self.city = city; city.jules?.call() }

    // MARK: what he is told

    func wait(at p: V3, facing: Float) { fresh(P2(p.x, p.y), facing); high = p.z; state = .waiting }
    func follow() { if state == .away { return }; if state != .gettingIn, state != .gettingOut, state != .seated { state = .following; alone = 0 } }
    /// Walks with Jules to the car, and round it to his own door.
    func goToCar() { guard [.waiting, .following, .leaving, .atDoor].contains(state) else { return }; state = .toCar; boards = false; alone = 0 }
    /// Gets in as soon as he is at his door; on his way there he goes on first.
    func getIn() { if state == .atDoor { u = 0; state = .gettingIn } else if [.waiting, .following, .toCar, .leaving].contains(state) { state = .toCar; boards = true } }
    func getOut(leaveDoorOpen: Bool = false, thenWalkAway: Bool = true) {
        if state == .gettingIn { leaves = (leaveDoorOpen, thenWalkAway); state = .gettingOut; return }          // changed his mind half way
        guard state == .seated else { return }
        leaves = (leaveDoorOpen, thenWalkAway); u = 1; done = false; fresh(at, yaw); state = .gettingOut
    }
    /// The way he goes when he walks off, point by point. After the last he goes straight on.
    var trail: [P2] = [] { didSet { if trail.count > oldValue.count { tried = 0; hop = 12; close = 1.3 } } }
    private var tried: Float = 0, hop: Float = 12, close: Float = 1.3
    func sit() { state = .seated; trail = []; doorOpen = 0; v = .zero; done = false; city.jules?.poses[Jules.friend] = nil }
    /// Somebody shuts the door that he left open.
    func shut() { leaves.open = false }
    func remove() { state = .away; doorOpen = 0; v = .zero; done = true; city.jules?.poses[Jules.friend] = nil }
    private func fresh(_ p: P2, _ a: Float) { (at, yaw, v, done, doorOpen, alone, side) = (p, a, .zero, false, state == .seated ? 0 : doorOpen, 0, 0); was = P2(repeating: .nan) }

    // MARK: once a picture

    private static func wrap(_ a: Float) -> Float { a - 2 * .pi * (a / (2 * .pi)).rounded() }
    private static func facing(_ d: P2) -> Float { atan2(d.x, -d.y) }
    private func there(_ w: World, _ x: Float, _ y: Float) -> P2 { let q = w.car * V4(x, y, 0, 1); return P2(q.x, q.y) }
    private func local(_ w: World, _ p: P2) -> P2 { let q = w.car.inverse * V4(p.x, p.y, w.car.columns.3.z, 1); return P2(q.x, q.y) }

    func step(_ dt: Float, _ w: World) {
        clock = w.clock
        guard dt > 0, state != .away else { return }
        if !was.x.isNaN, simd_distance(w.jules, was) < 2 { pace += ((w.jules - was) / dt - pace) * min(1, dt * 5) } else { pace = .zero }; was = w.jules
        if state == .seated { return }
        if state == .gettingIn || state == .gettingOut { board(dt, w); return }
        let start = way.start(w.car), door = P2(start.at.x, start.at.y)
        var goal = at, brisk: Float = 1.35, end: Float?, stop: Float = 0.12
        switch state {
        case .waiting: goal = at
        case .following: (goal, brisk, stop) = beside(w)
        case .toCar:
            // together as long as Jules comes too; if she does not, he waits a little and then goes ahead
            let mine = simd_distance(at, door), theirs = simd_distance(w.jules, P2(w.car.columns.3.x, w.car.columns.3.y)), behind = theirs - mine, near = simd_distance(w.jules, at)
            alone = simd_length(pace) < 0.3 && !w.driving && theirs > 3.5 ? alone + dt : max(0, alone - dt * 2)
            if theirs > 6, near < 9, alone < 5, behind > -4 {
                (goal, brisk, stop) = beside(w)
                if simd_length(pace) < 0.3 { goal = at }
            } else { goal = route(w, to: door); brisk = w.driving ? 1.9 : max(1.35, min(2.4, 1.35 + (mine - theirs) * 0.12)); stop = 0.05; if simd_distance(at, door) < 0.5 { end = start.yaw } }
            if mine < 0.10, abs(Self.wrap(yaw - start.yaw)) < 0.35 { state = .atDoor }
        case .atDoor:
            goal = door; stop = 0.05; end = start.yaw
            if simd_distance(at, door) > 0.6 { state = .toCar }                         // the car was moved
            if boards { boards = false; u = 0; state = .gettingIn }
        case .leaving:
            free(dt, w)
            if let next = trail.first {                                                  // a way somebody chose for him; if he is held up on it he finds his own
                goal = next; tried += dt
                let l = simd_distance(at, next); if l < close || tried > 6 + 1.5 * hop { let d = next - at; trail = l < close ? Array(trail.dropFirst()) : []; tried = 0; hop = trail.first.map { simd_distance(at, $0) } ?? 0; if trail.isEmpty, l > 0.05 { course = d / l } }
            } else { goal = at + away(w) * 3 }
            brisk = 1.45
            // he stops, looks to one side and the other, turns round on his feet, and only then goes
            if ponder > 0 { ponder -= dt; goal = at } else if about { let d = goal - at, a = Self.facing(d); if simd_length(d) < 0.2 || abs(Self.wrap(a - yaw)) < 0.6 { about = false } else { goal = at; end = a } }
            if simd_distance(at, P2(w.eye.x, w.eye.y)) > 60 { remove(); return }
        default: break
        }
        walk(dt, w, to: goal, brisk: brisk, stop: stop, end: end)
        if state == .leaving { let a = Self.think - ponder; set(ponder > 0 ? SIMD2(0.95 * hand * sin(min(1, a / Self.think) * 2 * .pi) * min(1, a * 3), 0.10) : nil) } else if state == .toCar, simd_distance(at, door) < 1.5, simd_length(v) > 0.2 { set(SIMD2(0, 0.12)) } else { look(dt, w) }
        if leaves.open == false, state == .leaving || state == .waiting { doorOpen = max(0, doorOpen - dt * 1.6) }
    }

    /// A place at Jules's side, a little behind, on the side with more room.
    private func beside(_ w: World) -> (P2, Float, Float) {
        let go = simd_length(pace)
        guard go > 0.3 else { let d = at - w.jules, l = max(0.01, simd_length(d)); return (l > 1.7 ? w.jules + d / l * 1.3 : l < 0.7 ? w.jules + d / l * 0.95 : at, 1.3, 0.25) }
        let f = pace / go, r = P2(f.y, -f.x); func room(_ s: Float) -> Float { min(w.clear(w.jules + r * 0.85 * s).distance, w.clear(w.jules + r * 0.85 * s + f * 1.2).distance) }
        if side == 0 { side = simd_dot(at - w.jules, r) >= 0 ? 1 : -1 }
        if room(side) < 0.32, room(-side) > 0.45 { side = -side }
        let place = w.jules + r * 0.85 * side - f * 0.30, off = simd_dot(place - at, f)
        return (place + f * 0.9, max(0.5, min(3.2, go + off * 0.9)), 0.05)
    }
    /// Round the car, not through it.
    private func route(_ w: World, to door: P2) -> P2 { let p = Boarding.route(local(w, at), local(w, door)) { q in w.clear(self.there(w, q.x, q.y)).distance > 0.3 }; return there(w, p.x, p.y) }
    /// Where he goes when he has had enough: forward along the pavement, past the bonnet and through the light of the headlamps, so that whoever sits at the wheel sees him go. Any other way only when that one is not free.
    private func away(_ w: World) -> P2 {
        let c = P2(w.car.columns.3.x, w.car.columns.3.y)
        if course == .zero || w.clear(at + course * 1.2).distance < 0.4 {
            var most = -Float.infinity, best = P2(0, 1); let ahead = -simd_normalize(P2(w.car.columns.1.x, w.car.columns.1.y)), out = -simd_normalize(P2(w.car.columns.0.x, w.car.columns.0.y))
            if simd_dot(at - c, ahead) > -3 {
                for lean in [Float(0.06), 0.16, 0, 0.28, 0.42] { let d = simd_normalize(ahead + out * lean); var free: Float = 0; while free < 12, w.clear(at + out * 0.35 + d * (free + 0.6)).distance > 0.45 { free += 0.6 }; if free >= 8 { course = d; return d } }
            }
            for i in 0..<16 { let a = Float(i) / 16 * 2 * .pi, d = P2(cos(a), sin(a)); var free: Float = 0; while free < 12, w.clear(at + d * (free + 0.6)).distance > 0.45 { free += 0.6 }
                let k = free + 5 * simd_dot(d, simd_normalize(at - c)) + 4 * simd_dot(d, course) + 2 * simd_dot(d, ahead); if k > most { (most, best) = (k, d) } }
            course = best
        }
        return course
    }

    // When he gets no farther (a corner, a yard, a wreck across the way) he looks for a way out as anybody does who knows the place: spreading out from where he stands until it is far enough away. A little of it in each picture.
    private struct Search { var start: P2, from: [Int32: Int32] = [0: 0], line: [Int32] = [0], next = 0, best: Int32 = 0, far: Float = 0 }
    private var search: Search?, roomy: P2?, farthest: Float = 0, held: Float = 0, patience: Float = 3
    private var stood = P2(), ponder: Float = 0, about = false, hand: Float = 1
    private static let think: Float = 1.7
    private static let cell: Float = 0.6
    private static func key(_ x: Int32, _ y: Int32) -> Int32 { (y << 16) | (x & 0xffff) }
    private static func place(_ k: Int32, _ from: P2) -> P2 { from + P2(Float(Int32(Int16(truncatingIfNeeded: k))), Float(k >> 16)) * cell }
    private func fits(_ w: World, _ p: P2, _ least: Float) -> Bool { let q = local(w, p); return max(abs(q.x) - 0.88, abs(q.y) - 2.24) > least && w.clear(p).distance > least }
    private func free(_ dt: Float, _ w: World) {
        let eye = P2(w.eye.x, w.eye.y), l = simd_distance(at, eye)
        if fits(w, at, 0.45) { roomy = at }                                               // back to here he can always go: he has just come through
        if l > farthest + 0.5 { farthest = l; held = 0 } else { held += dt }
        if ponder <= 0, simd_distance(at, stood) < 0.5 * dt { held += 2 * dt }; stood = at                       // against something he notices soon
        if search == nil, held > patience, !about { search = Search(start: roomy ?? at); ponder = Self.think; about = true; hand = Bool.random() ? 1 : -1 }
        guard var s = search else { return }
        search = nil; var end: Int32?
        for _ in 0..<250 where end == nil {
            guard s.next < s.line.count else { end = s.best; break }
            let k = s.line[s.next], p = Self.place(k, s.start), d = simd_distance(p, eye), x = Int32(Int16(truncatingIfNeeded: k)), y = k >> 16; s.next += 1
            if d > s.far { s.far = d; s.best = k }; if d > 62 { end = k; break }
            for (i, j) in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)] as [(Int32, Int32)] {
                let n = Self.key(x + i, y + j); guard s.from[n] == nil else { continue }
                let q = Self.place(n, s.start); guard fits(w, q, simd_distance(q, s.start) < 3 ? 0.21 : 0.38), abs(w.height(q) - w.height(p)) < 0.45 else { continue }
                s.from[n] = k; s.line.append(n)
            }
        }
        guard let e = end else { search = s; return }                                    // goes on in the next picture
        var way = [Self.place(e, s.start)], k = e; while k != 0 { k = s.from[k]!; way.append(Self.place(k, s.start)) }; way.reverse()
        // straight where it can be straight
        func open(_ a: P2, _ b: P2) -> Bool { let l = simd_distance(a, b), n = max(1, Int(l / 0.3)); return (1...n).allSatisfy { let p = a + (b - a) * Float($0) / Float(n); return fits(w, p, simd_distance(p, s.start) < 3 ? 0.21 : 0.36) } }
        var out = [s.start], i = 0, long: Float = 0; while i < way.count - 1 { var j = min(way.count - 1, i + 30); while j > i + 1, !open(way[i], way[j]) { j -= 1 }; long += simd_distance(way[i], way[j]); out.append(way[j]); i = j }
        trail = []; trail = out; close = 0.45; held = 0; patience = long / 1.2 + 4                       // time to walk it before he thinks again
    }

    private func walk(_ dt: Float, _ w: World, to goal: P2, brisk: Float, stop: Float, end: Float?) {
        let d = goal - at, l = simd_length(d)
        var want = P2()
        if l > stop {
            // the straightest way that is free
            let to = d / l, tight: Float = state == .leaving && close < 1 && !trail.isEmpty ? 0.10 : 0.30; var best = P2(), most = -Float.infinity          // a way he has looked for himself is known to be free: he takes it, close to a wall too
            for a in [Float(0), 0.35, -0.35, 0.7, -0.7, 1.1, -1.1, 1.6, -1.6] {
                let q = P2(to.x * cos(a) - to.y * sin(a), to.x * sin(a) + to.y * cos(a)); var k = -abs(a) * 0.8 + (l > 0.8 && simd_length(v) > 0.2 ? 0.25 * simd_dot(q, simd_normalize(v)) : 0)
                for r in [Float(0.35), 0.8, 1.3] where r < l + 0.3 { let p = at + q * r; if room(w, p) < tight { k -= 3 / (r + 0.4) }; if simd_distance(p, w.jules) < 0.55, !w.driving { k -= 1.2 / (r + 0.4) } }
                if k > most { (most, best) = (k, q) }
            }
            want = best * min(brisk, max(0.35, l * 1.9))
        }
        let change = want - v, most = (simd_length(want) > simd_length(v) ? 3.2 : 4.5) * dt, c = simd_length(change); v += c > most ? change / c * most : change
        var p = at + v * dt; let slim: Float = state == .leaving && close < 1 && !trail.isEmpty ? 0.20 : 0.28          // out of a narrow place sideways
        for _ in 0..<2 {
            let c = w.clear(p); if c.distance < slim { p += c.away * (slim - c.distance) }
            let q = local(w, p), a = 0.88 + 0.26 - abs(q.x), b = 2.24 + 0.26 - abs(q.y); if a > 0, b > 0 { let n = a < b ? P2(q.x < 0 ? q.x - a : q.x + a, q.y) : P2(q.x, q.y < 0 ? q.y - b : q.y + b); p = there(w, n.x, n.y) }
            if !w.driving { let d = p - w.jules, l = simd_length(d); if l < 0.55, l > 0.01 { p += d / l * (0.55 - l) } }
        }
        let gone = simd_distance(p, at); if gone > 0.5 { v = .zero }; at = p; walked += gone; strode += gone
        if strode > 0.72 { strode = 0; onSound?("step", V3(at.x, at.y, high)) }
        let h = w.height(at); high += (h - high) * min(1, dt * 12); if abs(h - high) > 0.6 { high = h }
        // he turns to where he is going, and at rest to whoever he is with
        let fast = simd_length(v), to = w.jules - at; var aim = yaw, rate: Float = 5
        if let end { aim = end; if state == .leaving { rate = 2.4 } } else if fast > 0.3 { aim = Self.facing(v) } else if state != .leaving, abs(Self.wrap(Self.facing(to) - yaw)) > 0.7 || turning { aim = Self.facing(to); rate = 2.6; turning = abs(Self.wrap(aim - yaw)) > 0.12 }
        let t = Self.wrap(aim - yaw); yaw += max(-rate * dt, min(rate * dt, t * min(1, dt * 9)))
    }
    private var turning = false
    private func room(_ w: World, _ p: P2) -> Float { let q = local(w, p), c = max(abs(q.x) - 0.88, abs(q.y) - 2.24)
        guard doorOpen > 0.1 else { return min(w.clear(p).distance, c) }
        let h = P2(-0.836, -0.588), e = P2(-sin(doorOpen * 1.08), cos(doorOpen * 1.08)) * 1.05, t = max(0, min(1, simd_dot(q - h, e) / simd_length_squared(e)))          // his own door, standing open
        return min(w.clear(p).distance, c, simd_distance(q, h + e * t) - 0.02)
    }
    /// He looks at Jules when they talk, and otherwise where he goes; a look lasts a second or two.
    private func look(_ dt: Float, _ w: World) {
        glance -= dt; if glance < 0 { looks.toggle(); glance = looks ? .random(in: 1.4...3) : .random(in: 1.2...2.6); if simd_length(v) < 0.3 { looks = looks || Bool.random() } }
        let d = w.jules - at, a = Self.wrap(Self.facing(d) - yaw); set(looks && abs(a) < 2 ? SIMD2(max(-1.05, min(1.05, a)), 0.02) : SIMD2(0, 0.05))
    }
    private func set(_ l: SIMD2<Float>?) { var p = Jules.Pose(); p.look = l; city.jules?.poses[Jules.friend] = p }

    private func board(_ dt: Float, _ w: World) {
        let before = u; u += (state == .gettingIn ? dt : -dt) / long * (state == .gettingOut ? 1.1 : 1); v = .zero
        let out = state == .gettingOut, least: Float = out && leaves.open ? 0.37 : 0; u = max(least, min(1, u))
        func passed(_ x: Float) -> Bool { (before - x) * (u - x) <= 0 && before != u }
        let latch = (w.car * V4(-0.87, 0.15, 0.8, 1)).xyz
        if out ? passed(0.985) : passed(0.13) { onSound?("open", latch) }; if out ? passed(0.13) : passed(0.985) { onSound?("close", latch) }
        let g = w.height(there(w, -1.15, 0.3)), q = way.pose(u, w.car, ground: g, rest: (V3(0.445, 0.02, 0.655), V3(0.275, 0.02, 0.655)))
        (at, yaw, high, doorOpen) = (P2(q.at.x, q.at.y), q.yaw, g, way.door(u)); city.jules?.poses[Jules.friend] = q.pose
        if state == .gettingIn, u >= 1 { sit() } else if out, u <= least { city.jules?.poses[Jules.friend] = nil; course = .zero; roomy = nil; ponder = 0; about = false; farthest = 0; held = 0; patience = 3; search = nil; state = leaves.away ? .leaving : .waiting }
    }
}
