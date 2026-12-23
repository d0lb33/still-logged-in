import Foundation
import simd

// Half an hour of traffic with nobody watching. Bench/traffic.sh builds it, runs it and draws the pictures.
//   traffic PLAN HEIGHT.npy OUT [minutes] [seed] [crash] [patient]      crash: the player rams people's cars; patient: cars that stand too long are never taken away, so a jam cannot hide
fileprivate typealias P2 = SIMD2<Float>
fileprivate typealias P3 = SIMD3<Float>

/// The plan as solid ground: houses from the lots, the hill from height.npy, one kerb height everywhere off the road.
fileprivate final class FakeGround: Ground {
    let reach: Float = 2.5
    let road: Area, x0: Float = -352, y0: Float = -80, nx = 1408, ny = 1040, cell: Float = 0.5
    private var hill: [Float] = [], far: [Float], way: [P2], onRoad: [Bool]

    init(_ plan: CityPlan, _ npy: URL) throws {
        road = Area(plan.road)
        let d = try Data(contentsOf: npy), head = 10 + Int(d[8]) + Int(d[9]) << 8, n = nx * ny
        hill = d.subdata(in: head..<head + n * 4).withUnsafeBytes { Array($0.bindMemory(to: Float.self)) }
        far = Array(repeating: 2.5, count: n); way = Array(repeating: P2(), count: n); onRoad = Array(repeating: false, count: n)
        let lots = plan.blocks.flatMap(\.lot), inLot = Area(lots), land = Area(rings: [plan.land]), canal = Area(rings: [plan.canal])
        for i in 0..<n { onRoad[i] = road.holds(at(i)) }
        for r in lots.flatMap({ [$0.poly] + $0.holes }) + [plan.land, plan.canal] {
            for k in r.indices {
                let a = r[k], b = r[(k + 1) % r.count], v = b - a, l = max(simd_length_squared(v), 1e-9)
                let i0 = max(0, Int((min(a.x, b.x) - reach - x0) / cell)), i1 = min(nx - 1, Int((max(a.x, b.x) + reach - x0) / cell)), j0 = max(0, Int((min(a.y, b.y) - reach - y0) / cell)), j1 = min(ny - 1, Int((max(a.y, b.y) + reach - y0) / cell))
                guard i0 <= i1, j0 <= j1 else { continue }
                let bridge = r == plan.canal
                for j in j0...j1 { for i in i0...i1 where !(bridge && onRoad[j * nx + i]) {
                    let p = at(j * nx + i), t = simd_clamp(simd_dot(p - a, v) / l, 0, 1), e = p - a - v * t, s = simd_length(e)
                    if s < far[j * nx + i] { far[j * nx + i] = s; way[j * nx + i] = s > 1e-4 ? e / s : P2() }
                } }
            }
        }
        for i in 0..<n { let p = at(i); if inLot.holds(p) || !land.holds(p) || canal.holds(p) && !onRoad[i] { far[i] = 0; way[i] = -way[i] } else if canal.holds(p) { far[i] = reach } }
    }
    private func at(_ i: Int) -> P2 { P2(x0 + (Float(i % nx) + 0.5) * cell, y0 + (Float(i / nx) + 0.5) * cell) }
    private func index(_ p: P2) -> Int { min(ny - 1, max(0, Int((p.y - y0) / cell))) * nx + min(nx - 1, max(0, Int((p.x - x0) / cell))) }
    func height(_ p: P2) -> Float { let i = index(p); return hill[i] + (onRoad[i] ? 0 : 0.16) }
    func normal(_ p: P2) -> P3 { P3(0, 0, 1) }
    func surface(_ p: P2) -> Surface { onRoad[index(p)] ? .tar : .slab }
    func clear(_ p: P2) -> (distance: Float, away: P2) { let i = index(p); return (far[i], way[i]) }
}

/// Somebody at the wheel who drives about, now and then leaves the car in the middle of the road, and now and then walks.
fileprivate final class Wanderer {
    enum Mode { case drive, park, foot }
    var at = P2(-20, -8.6), heading = Float.pi, v: Float = 0, slip = P2(), spin: Float = 0, mode = Mode.drive, left: Float = 0, dice: Dice, foot: P2?, footWay: Float = 0
    let guide: Guide, wild: Bool, half = P2(0.86, 2.375)
    var hits = 0, parked = 0, walks = 0, red = 0, goal = P2(), stare: Float = 0, turned: Float = 0, stuck: Float = 0
    init(_ roads: Roads, seed: UInt64, wild: Bool) { guide = Guide(roads); dice = Dice(seed &+ 77); self.wild = wild }
    var u: P2 { P2(cos(heading), sin(heading)) }
    var solid: Solid { Solid(at: P3(at, 0), yaw: .pi / 2 - heading, half: P3(half.x, half.y, 0.72), velocity: P3(u * v + slip, 0), spin: -spin, mass: 1340) }
    var eye: P3 { P3(foot ?? at - u * 5, foot == nil ? 2.4 : 1.65) }
    var look: P3 { let a = (foot == nil ? heading : footWay) + turned; return P3(cos(a), sin(a), -0.1) }

    func step(_ dt: Float, _ t: Traffic, _ g: FakeGround) {
        left -= dt; stare -= dt
        if stare < 0 { stare = dice.roll(2, 7); turned = dice.roll() < 0.7 ? 0 : dice.roll(-2.6, 2.6) }          // looks about
        slip *= max(0, 1 - 4 * dt); spin *= max(0, 1 - 4 * dt)
        switch mode {
        case .drive:
            if guide.goal == nil || guide.left < 14 || simd_distance(at, goal) < 12 {
                goal = P2(dice.roll(-300, 250), dice.roll(-10, 230)); _ = guide.route(from: at, heading: heading, to: goal)
                if left < 0 { left = dice.roll(60, 160) }
            }
            if left < 0 {
                mode = dice.roll() < 0.5 ? .park : .foot; left = mode == .park ? dice.roll(15, 45) : dice.roll(40, 90)
                if mode == .park { parked += 1 } else { walks += 1; foot = at + P2(u.y, -u.x) * 1.6; footWay = heading }
                return
            }
            guide.follow(at, heading: heading, dt: dt)
            guard guide.line.count > 1 else { guide.clear(); return }
            var k = 0, best = Float.infinity
            for (i, p) in guide.line.enumerated() { let d = simd_distance_squared(P2(p.x, p.y), at); if d < best { best = d; k = i } }
            var j = k
            while j < guide.line.count - 1, simd_distance(P2(guide.line[j].x, guide.line[j].y), at) < 5 + v * 0.45 { j += 1 }
            let aim = P2(guide.line[j].x, guide.line[j].y) - at, off = turnOf(atan2(aim.y, aim.x) - heading)
            var top: Float = wild ? 17 : 12
            top = min(top, 3.5 + 12 * max(0, 1 - abs(off) * 2.2))
            if !wild || dice.roll() < 0.3 {                                      // stops for what is in front, not for lights
                for a in t.autos { let d = a.at - at, f = simd_dot(d, u), s = abs(u.x * d.y - u.y * d.x), e = abs(simd_dot(a.ahead, u)) * a.half.y + abs(a.ahead.x * u.y - a.ahead.y * u.x) * a.half.x
                    let w = abs(simd_dot(a.ahead, u)) * a.half.x + abs(a.ahead.x * u.y - a.ahead.y * u.x) * a.half.y
                    if f > 0, s < w + half.x + 0.3 { top = min(top, max(0, (2 * 4 * max(0, f - e - half.y - 2)).squareRoot())) } }
                for w in t.walkers where w.crossing { let d = P2(w.at.x, w.at.y) - at, f = simd_dot(d, u); if f > 0, f < 22, abs(u.x * d.y - u.y * d.x) < 2.2 { top = min(top, max(0, (2 * 4 * max(0, f - half.y - 2)).squareRoot())) } }
            }
            v += simd_clamp(top - v, -7 * dt, 2.8 * dt)
            stuck = v < 0.2 ? stuck + dt : 0
            if stuck > 25 { v = 0; heading += 0.4 * dt * (off > 0 ? 1 : -1); if stuck > 40 { place(t); stuck = 0 } }
            if v > 0.1 { heading = turnOf(heading + simd_clamp(off * 2.4, -v / 4.4, v / 4.4) * dt) }
        case .park: v = max(0, v - 5 * dt); if left < 0 { mode = .drive; left = dice.roll(60, 160) }
        case .foot:
            v = max(0, v - 5 * dt)
            guard let f = foot else { return }
            if dice.roll() < dt * 0.3 { footWay += dice.roll(-1.5, 1.5) }
            let next = f + P2(cos(footWay), sin(footWay)) * 1.5 * dt
            if g.clear(next).distance > 0.3, !t.autos.contains(where: { Solid.meet(next, P2(1, 0), P2(0.3, 0.3), $0.at, $0.ahead, $0.half) }) { foot = next } else { footWay += 1.3 }
            if left < 0 { foot = nil; mode = .drive; left = dice.roll(60, 160); guide.clear() }
        }
        at += (u * v + slip) * dt
        heading += spin * dt
        t.strike(solid) { at, j, out in
            hits += 1
            self.at += out
            let dv = j / 1340
            slip += dv - u * simd_dot(dv, u); v += simd_dot(dv, u)
            let r = at - self.at; spin += (r.x * j.y - r.y * j.x) / 2300
            spin = simd_clamp(spin, -3, 3)
        }
        if g.clear(at).distance < 0.9 { at += g.clear(at).away * 0.1; v = min(v, 3) }
    }
    func place(_ t: Traffic) { let q = t.roads.place(8, 40); at = P2(q.x, q.y); heading = q.w; guide.clear() }
}

@main struct Bench { static func main() throws {
    let args = CommandLine.arguments
    let plan = try JSONDecoder().decode(CityPlan.self, from: Data(contentsOf: URL(fileURLWithPath: args[1])))
    let ground = try FakeGround(plan, URL(fileURLWithPath: args[2]))
    let out = args[3], minutes = args.count > 4 ? Double(args[4])! : 30, seed = args.count > 5 ? UInt64(args[5])! : 1, wild = args.contains("crash")
    let made = Date()
    let traffic = Traffic(plan, on: ground, seed: seed)
    // crowd: the people have something in mind, as in the game (city/Crowd.swift). No roofs here, so nobody shelters.
    let crowd = args.contains("crowd") ? Crowd(traffic) { _ in false } : nil; var lastFoot: P2?, crowdCost = 0.0, changed = 0
    if args.contains("patient") { traffic.patience = .infinity }
    print(String(format: "made in %.0f ms: %d ways, %d of them turns, %d pavement links, stops %@", Date().timeIntervalSince(made) * 1000, traffic.roads.ways.count, traffic.roads.ways.filter { $0.turn != .lane }.count, traffic.paths.links.count, traffic.stops.map { "\($0.name) \($0.at.x),\($0.at.y)" }.joined(separator: "; ")))
    let me = Wanderer(traffic.roads, seed: seed, wild: wild)
    var shouts: [String: Int] = [:], jumps = 0; crowd?.onDone = { if $0.contains("jumps back") { jumps += 1 } }
    crowd?.talk.onSay = { n in if CrowdLines.all.contains(where: { $0.text == n.text && $0.cause == .car }) { shouts[me.foot == nil ? "at the wheel" : "on foot", default: 0] += 1; if shouts.values.reduce(0, +) < 5 { print("  shouted: \(n.text)") } } }
    let roads = traffic.roads
    func csv(_ n: String, _ s: String) { try! s.write(toFile: out + "/" + n, atomically: true, encoding: .utf8) }

    do {
        var s = ""
        for w in roads.ways { for k in 0..<w.count { let q = roads.spot[w.first + k]; s += "\(w.id),\(w.turn.rawValue),\(w.traffic ? 1 : 0),\(q.x),\(q.y),\(roads.cap[w.first + k])\n" } }
        csv("ways.csv", s); s = ""
        for l in traffic.paths.links { for k in 0..<l.count { let q = traffic.paths.spot[l.first + k]; s += "\(l.id),\(l.kind.rawValue),\(q.x),\(q.y)\n" } }
        csv("walks.csv", s)
    }

    // Whether the eye could have seen it, worked out apart from the traffic's own idea of it.
    let houses = plan.blocks.filter { !["park", "hill", "beyond", "cliffs", "gasworks", "depot", "station", "mole", "market", "quay", "ferry", "cannery_quay"].contains($0.name) }.flatMap(\.lot)
    let walls = Area(houses)
    func visible(_ p: P2) -> Bool {
        let e = P2(me.eye.x, me.eye.y), d = p - e, l = simd_length(d), f = simd_normalize(P2(me.look.x, me.look.y))
        return l < 300 && (l < 25 || simd_dot(d, f) > l * cos(Float(1.8) / 2))      // the game's widest lens, phone held sideways
            && !walls.cuts(e, p)
    }

    struct Seen { var at: P2, u: P2, s: Float, way: Int, line: Float, light: Int, v: Float }
    var was: [Int: Seen] = [:], people: [Int: (P2, Bool)] = [:]
    var faults: [String: Int] = [:], notes: [String] = []
    func fault(_ k: String, _ s: @autoclosure () -> String) { faults[k, default: 0] += 1; if faults[k]! <= 6 { notes.append("  \(k): " + s()) } }
    var cost = 0.0, worst = 0.0, costs: [Double] = [], cars = 0, folk = 0, speeds: Float = 0, moving = 0, held: Float = 0, longest = "", crossings = 0, walked = 0, startled = 0, horns = 0, stopsMade = 0, knocks = 0, deepest: Float = 0, hard = 0, quickFeet: Float = 0, states: [Int: Int] = [:]
    var trails = "", folkTrails = "", snaps = 0, dead = Set<Int>(), knocked = Set<Int>(), dwelling = Set<Int>(), shaken: [Int: Float] = [:], ids = Set<Int>(), folkIds = Set<Int>(), kinds: [String: Int] = [:]
    let dt: Float = 1 / 60, ticks = Int(minutes * 3600)
    traffic.settle(time: 0, eye: me.eye, look: me.look, car: me.solid, foot: nil)

    func snap(_ n: Int, _ now: Float) {
        var s = "me,\(me.at.x),\(me.at.y),\(me.heading),\(me.half.x),\(me.half.y),0,\(me.look.x),\(me.look.y)\n"
        for a in traffic.autos { s += "\(a.kind.rawValue),\(a.at.x),\(a.at.y),\(a.heading),\(a.half.x),\(a.half.y),\(a.speed),\(a.lamps.rawValue),\(a.state.rawValue)\n" }
        for w in traffic.walkers { s += "person,\(w.at.x),\(w.at.y),\(w.heading),0.3,0.3,\(w.speed),\(w.state.rawValue),0\n" }
        for (i, z) in roads.nodes.enumerated() where z.rule == .signal { for r in z.roads { s += "light,\(z.at.x),\(z.at.y),0,0,0,\(traffic.light(node: i, road: r, time: now)),0,0\n" } }
        csv("snap\(n).csv", s)
    }

    for i in 0..<ticks {
        let now = Float(i + 1) * dt
        me.step(dt, traffic, ground)
        let before = traffic.walkers.map { (P2($0.at.x, $0.at.y), $0.id) }
        if let crowd {
            if args.contains("levels"), i % 1200 == 0 { crowd.level.people = [24, 18, 12, 24, 12, 18][i / 1200 % 6] }      // heat comes and goes, every 20 s
            let t = DispatchTime.now().uptimeNanoseconds, l = P2(me.look.x, me.look.y)
            crowd.step(dt, .init(eye: me.eye, look: simd_normalize(l), foot: me.foot, pace: me.foot.flatMap { f in lastFoot.map { (f - $0) / dt } } ?? P2(), car: me.at, driving: me.foot == nil)); lastFoot = me.foot
            crowdCost += Double(DispatchTime.now().uptimeNanoseconds - t) / 1e6
            // Whoever is given another look: the same place, another number. Followed under the new one, and never where it could be seen.
            for (w, b) in zip(traffic.walkers, before) where w.id != b.1 { changed += 1; if visible(b.0), simd_distance(b.0, P2(me.eye.x, me.eye.y)) < 78 { fault("another look in view", "\(now) \(b.1) to \(w.id) at \(b.0) eye \(me.eye)") } }
            if zip(traffic.walkers, before).contains(where: { $0.id != $1.1 }) { people = Dictionary(uniqueKeysWithValues: traffic.walkers.map { ($0.id, (P2($0.at.x, $0.at.y), true)) }) }
        }
        let t0 = DispatchTime.now().uptimeNanoseconds
        traffic.step(dt, time: now, eye: me.eye, look: me.look, car: me.solid, foot: me.foot)
        let c = Double(DispatchTime.now().uptimeNanoseconds - t0) / 1e6
        cost += c; worst = max(worst, c); costs.append(c)
        let autos = traffic.autos
        cars += autos.count; folk += traffic.walkers.count
        var next: [Int: Seen] = [:]
        for (k, a) in autos.enumerated() {
            states[Int(a.state.rawValue), default: 0] += 1
            if a.knock > 0 { knocks += 1 }
            if a.state != .driving { knocked.insert(a.id) }
            if a.state == .driving { speeds += a.speed; moving += 1 }
            if a.horn { horns += 1 }
            if a.pull < -4.5, a.speed > 2 { hard += 1 }
            for b in autos[(k + 1)...] where simd_distance_squared(a.at, b.at) < 200 {
                if let t = Solid.touch(traffic.solid(a), traffic.solid(b)) {
                    deepest = max(deepest, t.depth)
                    if a.state == .driving && b.state == .driving { if t.depth > 0.01 { fault("cars in each other", "\(now) \(a.kind) \(a.id) \(b.kind) \(b.id) \(t.depth) at \(a.at) node \(roads.ways[a.way].node) \(roads.ways[a.way].turn) \(roads.ways[b.way].turn)") } }
                    else if t.depth > 0.25 { fault("wrecks in each other", "\(now) \(a.id) \(b.id) \(t.depth)") }
                }
            }
            if a.held > held, a.state == .driving { held = a.held; longest = "\(a.kind) \(a.id) at \(a.at) \(now)" }
            if a.held > 90, a.state == .driving, !dead.contains(a.id) { dead.insert(a.id); fault("stuck over 90 s", "\(now) \(a.kind) \(a.id) \(a.at) way \(a.way) \(roads.ways[a.way].road) node \(roads.ways[a.way].node) \(roads.ways[a.way].turn) along \(a.along) of \(roads.ways[a.way].length) blocker \(a.blocker) me \(me.mode) \(me.at) v \(me.v) stuck \(me.stuck) near " + autos.filter { simd_distance($0.at, a.at) < 25 }.map { "[\($0.id) \($0.kind) \($0.state) \($0.at) held \($0.held) by \($0.blocker) \(roads.ways[$0.way].turn) \(roads.ways[$0.way].out)->\(roads.ways[$0.way].road)]" }.joined()) }
            if i % 6 == 0, !knocked.contains(a.id) {
                for s in 0..<4 { let p = a.at + a.ahead * (s & 1 == 0 ? a.half.y : -a.half.y) + P2(-a.ahead.y, a.ahead.x) * (s & 2 == 0 ? a.half.x : -a.half.x); if !roads.road.holds(p) { fault("off the road", "\(now) \(a.kind) \(a.id) \(p) way \(a.way) \(roads.ways[a.way].turn) \(roads.ways[a.way].out)->\(roads.ways[a.way].road) node \(roads.ways[a.way].node) by \(roads.road.edge(p, reach: 3))"); break } }
            }
            let w = roads.ways[a.way], line = w.turn == .lane ? w.length - a.along - a.make.nose : -1
            let light = traffic.light(node: w.node, road: w.out, time: now)
            if let q = was[a.id] {
                if q.line > 0, line <= 0, a.state == .driving, q.v > 0.3 || simd_distance(a.at, me.at) > 20, roads.nodes[roads.ways[q.way].node].rule == .signal {
                    crossings += 1
                    if light == 0 { fault("through a red light", "\(now) \(a.kind) \(a.id) node \(w.node) \(q.v) m/s me \(me.at) \(me.v) it \(a.at) way \(w.turn) \(w.out)->\(w.road) before \(roads.ways[q.way].turn) light then \(q.light) line \(q.line) \(line) knocked \(knocked.contains(a.id)) amber \((0..<40).first { traffic.light(node: w.node, road: w.out, time: now - Float($0) / 10) != 0 }.map { Float($0) / 10 } ?? 99) s ago") }
                }
                if a.state == .driving {
                    let move = simd_distance(a.at, q.at)
                    if move > (abs(a.speed) + 0.6) * dt + 0.03, !knocked.contains(a.id), simd_distance(a.at, me.at) > 9 { fault("jumped", "\(now) \(a.kind) \(a.id) \(move)") }
                }
            } else {
                ids.insert(a.id); kinds[a.kind.rawValue, default: 0] += 1
                if i > 0, visible(a.at) { fault("appeared in view", "\(now) \(a.kind) \(a.at) eye \(me.eye)") }
                if i > 0, simd_distance(a.at, P2(me.eye.x, me.eye.y)) < 85 { fault("appeared close by", "\(now) \(simd_distance(a.at, me.at))") }
            }
            next[a.id] = Seen(at: a.at, u: a.ahead, s: a.along, way: a.way, line: line, light: light, v: a.speed)
            if i % 30 == 0, now < 600 { trails += "\(a.id),\(a.at.x),\(a.at.y),\(a.speed),\(a.state.rawValue)\n" }
            if a.dwellNow, !dwelling.contains(a.id) { stopsMade += 1; dwelling.insert(a.id) } else if !a.dwellNow { dwelling.remove(a.id) }
        }
        for (id, q) in was where next[id] == nil && visible(q.at) { fault("vanished in view", "\(now) \(id) \(q.at) eye \(me.eye) look \(me.look)") }
        was = next

        var alive: [Int: (P2, Bool)] = [:]
        for w in traffic.walkers {
            let p = P2(w.at.x, w.at.y)
            if w.crossing { walked += 1 }
            if w.startled { startled += 1 }
            if w.startled { shaken[w.id] = now }
            if roads.road.holds(p), roads.road.edge(p, reach: 1) > 0.1, now - (shaken[w.id] ?? -99) > 8 {
                let ok = roads.zebras.contains { z in let d = p - z.at; return abs(simd_dot(d, z.along)) < 1.7 && abs(z.along.x * d.y - z.along.y * d.x) < z.half + 0.6 } || roads.nodes.contains { $0.rule == .free && simd_distance($0.at, p) < 14 && (w.crossing || roads.road.edge(p, reach: 1) < 0.6) }
                if !ok { fault("walker in the road", "{\(traffic.paths.links[w.place.link].kind) s \(w.place.s) of \(traffic.paths.links[w.place.link].length) crossing \(w.crossing) in \(roads.road.edge(p, reach: 3)) stand \(w.order.stand) mate \(w.order.mate) player \(me.foot.map { simd_distance($0, p) } ?? 99)} \(now) \(w.id) \(p) \(w.state) v \(w.speed) heading \(w.heading) me \(me.mode) \(me.at) \(me.heading) foot \(me.foot ?? P2()) near " + autos.filter { simd_distance($0.at, p) < 9 }.map { "[\($0.kind) \($0.state) \($0.at) \($0.heading) v \($0.speed)]" }.joined() + traffic.walkers.filter { $0.id != w.id && simd_distance(P2($0.at.x, $0.at.y), p) < 4 }.map { "(\($0.at) \($0.state))" }.joined()) }
            }
            for a in autos where Solid.meet(a.at, a.ahead, a.half, p, P2(1, 0), P2(0.2, 0.2)) { fault("walker touched by a car", "\(now) \(w.id) \(p) by \(a.kind) \(a.state) \(a.speed)") }
            if Solid.meet(me.at, me.u, me.half, p, P2(1, 0), P2(0.2, 0.2)) { fault("walker touched by the player", "\(now) \(w.id) \(p) \(me.v)") }
            if let q = people[w.id] { let v = simd_distance(q.0, p) / dt; quickFeet = max(quickFeet, v); if v > 7 { fault("somebody leapt", "\(now) \(w.id) \(v * dt) m from \(q.0) to \(p) \(w.state) startled \(w.startled) there \(w.there) link \(w.place) \(traffic.paths.links[w.place.link].kind) seen \(visible(p)) player \(me.mode) car \(simd_distance(me.at, p)) m \(me.v) cars \(traffic.autos.filter { simd_distance($0.at, p) < 6 }.map { "\($0.kind) \($0.state) \(simd_distance($0.at, p)) m \($0.speed)" }) mate \(w.order.mate) stand \(w.order.stand) back \(w.order.back) crossing \(w.crossing)") } }
            else { folkIds.insert(w.id); if i > 0, visible(p) { fault("walker appeared in view", "\(now) \(p) eye \(me.eye)") } }
            if i % 30 == 0, now < 600 { folkTrails += "\(w.id),\(p.x),\(p.y),\(w.state.rawValue)\n" }
            alive[w.id] = (p, true)
        }
        for (id, q) in people where alive[id] == nil && visible(q.0) { fault("walker vanished in view", "\(now) \(id) \(q.0)") }
        people = alive
        if i % (ticks / 6) == ticks / 12 { snap(snaps, now); snaps += 1 }
    }
    if crowd != nil { print(String(format: "crowd: %.3f ms a step in the middle, %d given another look, %d jumped back from a car, shouted at it: %@", crowdCost / Double(ticks), changed, jumps, "\(shouts)")) }
    csv("trails.csv", trails); csv("folk.csv", folkTrails)
    // Every car its own number, those a test puts down too: two with one number were one car twice in a crash, and it flew.
    traffic.clear(round: me.at, within: 1e5)
    var had = 0, put = 0
    for _ in 0..<1200 where put < 6 {                                         // each one straight after an ordinary car has come
        traffic.step(dt, time: 1e4, eye: me.eye, look: me.look, car: me.solid, foot: me.foot)
        if traffic.autos.count > had { traffic.put(.sedan, at: me.at + P2(300 + Float(put) * 20, 0), heading: 0); put += 1 }
        had = traffic.autos.count
    }
    let last = traffic.autos.map(\.id); if Set(last).count < last.count { fault("two cars with one number", "\(last.sorted())") }
    costs.sort()
    let n = Double(ticks)
    print(String(format: "%.0f minutes at 60 Hz, seed %d%@: %.1f cars and %.1f people at a time, %d cars in all, %d people", minutes, Int(seed), wild ? ", ramming" : "", Double(cars) / n, Double(folk) / n, ids.count, folkIds.count))
    print("kinds", kinds.sorted { $0.key < $1.key }.map { "\($0.key) \($0.value)" }.joined(separator: ", "))
    print(String(format: "mean speed %.1f m/s, %d light crossings, bus stops %d, taken away for standing %d, longest stand %.0f s (%@)", speeds / Float(moving), crossings, stopsMade, traffic.cleared, held, longest))
    print(String(format: "player: %d touches, left the car in the road %d times, walked %d times; horn %.0f s, hard braking %.0f s; knocked %d; deepest touch %.2f m; people startled %.0f s, on crossings %.0f s, spared %d, fastest foot %.1f m/s", me.hits, me.parked, me.walks, Double(horns) / 60, Double(hard) / 60, knocks, deepest, Double(startled) / 60, Double(walked) / 60, traffic.spared, quickFeet))
    print("states, seconds:", states.sorted { $0.key < $1.key }.map { "\(Traffic.State(rawValue: UInt8($0.key))!) \($0.value / 60)" }.joined(separator: ", "))
    print(String(format: "cost a step: mean %.4f ms, median %.4f, 99%% %.4f, worst %.3f", cost / n, costs[costs.count / 2], costs[costs.count * 99 / 100], worst))
    if faults.isEmpty { print("no faults") } else { print("FAULTS"); for (k, v) in faults.sorted(by: { $0.key < $1.key }) { print("  \(k): \(v)") }; print(notes.joined(separator: "\n")) }
    exit(faults.isEmpty ? 0 : 1)
} }
