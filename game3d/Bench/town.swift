import Foundation
import simd

// Drives the real car over the real ground of the whole city, by itself, for hours, and writes down whatever no car should do. Bench/town.sh runs it.
//   town MODE SEED MINUTES [fps]        MODE: roads (every road and lane, both ways), wild (anything), back (reversing), spots (stood everywhere there is room), crash (into whatever is there, then driven away from it)

typealias F2 = SIMD2<Float>
typealias F3 = SIMD3<Float>
enum PackFault: Error { case damaged(String) }

struct Fault { var kind: String, at: F3, t: Float, text: String }
struct Post: Decodable { var at: F3, r: Float, high: Float, kind: String }

final class Watch {
    let car: Car, rig = Rig(), ground: CityGround
    var faults: [Fault] = [], seconds: Float = 0, metres: Float = 0, top: Float = 0, high: Float = 0
    private var was = F3(), wasAt = F3(), wasPitch = F3(), told: [String: Float] = [:], noise: Float = 9, hung: Float = 0, hungAt = F2(), rest: Float = 0, restAt = F3(), restYaw: Float = 0, eye = F3(), camSpeed = F3(), calm = 0, rescues = 0, still: Float = 0
    var events = 0
    var ring: [F2] = []
    init(_ c: Car, _ g: CityGround) {
        car = c; ground = g
        let w = c.spec.body.x / 2 - 0.24, l = c.spec.body.y / 2 - 0.24
        for i in 0...4 { let x = -w + 2 * w * Float(i) / 4; ring += [F2(x, -l), F2(x, l)] }
        for i in 1..<14 { let y = -l + 2 * l * Float(i) / 14; ring += [F2(-w, y), F2(w, y)] }
        c.onImpact = { [weak self] _, _ in self?.noise = 0; self?.events += 1 }
        c.onKerb = { [weak self] _, _ in self?.noise = 0 }
        c.onLanding = { [weak self] _ in self?.noise = 0 }
    }
    func fresh() { was = car.velocity; wasAt = car.position; noise = 0; hung = 0; hungAt = F2(car.position.x, car.position.y); rest = 0; calm = 0; rig.reset(); still = 0; tilted = 0 }
    func fault(_ k: String, _ s: String) {
        if let t = told[k], seconds - t < 6 { return }
        told[k] = seconds; faults.append(Fault(kind: k, at: car.position, t: seconds, text: s))
    }
    func forget(_ k: String) { told[k] = nil }
    func outline(_ p: F2) -> F2 { let q = car.matrix * SIMD4(p.x, p.y, 0.48, 1); return F2(q.x, q.y) }
    private var tilted: Float = 0
    /// TRACE=from,to   every picture between two times, in words.
    static let trace = ProcessInfo.processInfo.environment["TRACE"]?.split(separator: ",").compactMap { Float($0) }
    /// After each picture.
    func look(_ dt: Float) {
        seconds += dt; noise += dt
        if let r = Self.trace, seconds >= r[0], seconds <= r[1] {
            let p = car.position, v = car.velocity, c = car.controls, l = ring.map { ground.clear(outline($0)).distance }
            print(String(format: "%.2f at %.2f %.2f %.2f yaw %.2f up %.3f v %.2f %.2f %.2f fwd %.2f turn %.2f | s%.2f t%.2f b%.2f h%.0f g%d rpm %.0f | load %@ gap %@ near %.2f %@ eye %.2f %.2f %.2f", seconds, p.x, p.y, p.z, car.yaw, car.up.z, v.x, v.y, v.z, car.speed, car.yawRate, c.steer, c.throttle, c.brake, c.handbrake, car.gear, car.rpm,
                         car.wheels.map { String(Int($0.load)) }.joined(separator: " "), car.wheels.map { let w = $0.matrix.columns.3; return String(format: "%.2f", w.z - 0.31 - ground.height(F2(w.x, w.y))) }.joined(separator: " "), l.min()!, car.metal?.awake == true ? "FOLDING" : car.metal!.version > 0 ? "bent" : "", rig.eye.x, rig.eye.y, rig.eye.z))
        }
        let p = car.position, v = car.velocity, folding = car.metal?.awake == true
        metres += simd_distance(p, wasAt); top = max(top, abs(car.speed))
        if !p.x.isFinite || !v.x.isFinite { fault("number", "not a number"); return }
        if car.rescues > rescues { rescues = car.rescues; fault("rescue", "had to be put back"); }
        // wheels: in the ground, or hanging while it stands
        for i in 0..<4 {
            let w = car.wheels[i].matrix.columns.3, h = ground.height(F2(w.x, w.y)), gap = w.z - car.spec.radius - h
            if gap < -0.10, car.up.z > 0.9, !folding { fault("sunk", String(format: "wheel %d %.2f m in the ground", i, -gap)) }
        }
        let hgt = p.z - ground.height(F2(p.x, p.y)); high = max(high, hgt)
        if hgt > 1.2, car.up.z > 0.8 { fault("flies", String(format: "%.1f m up at %.0f km/h", hgt, car.speed * 3.6)) }
        tilted = car.up.z < 0.75 && ground.normal(F2(p.x, p.y)).z > 0.85 ? tilted + dt : 0
        if tilted > 4 { fault("tipped", String(format: "lies on its side, up %.2f", car.up.z)) }
        // body in a wall
        if car.metal?.version == 0, car.up.z > 0.9 {
            var deep: Float = 0
            for q in ring { deep = max(deep, 0.24 - ground.clear(outline(q)).distance) }
            if deep > 0.16 { fault("inwall", String(format: "%.2f m into something at %.0f km/h", deep, car.speed * 3.6)) }
        }
        // moved further than its speed can take it
        let hop = simd_length(p - wasAt) - max(simd_length(v), simd_length(was)) * dt
        if hop > 0.10 { fault("hops", String(format: "%.2f m in one picture at %.0f km/h%@", hop, car.speed * 3.6, folding ? ", folding" : car.metal!.version > 0 ? ", bent" : "")) }
        // a push from nowhere
        let dv = v - was, flat = simd_length(F2(dv.x, dv.y))
        if flat > 18 * dt + 0.25, noise > 0.12, !folding { fault("shove", String(format: "%.1f m/s sideways or along in one picture at %.0f km/h", flat, car.speed * 3.6)) }
        let n = ground.normal(F2(p.x, p.y)), climb = -(v.x * n.x + v.y * n.y) / n.z
        if v.z - climb > 2.2 { fault("launch", String(format: "%.1f m/s off the ground at %.0f km/h", v.z - climb, car.speed * 3.6)) }
        if abs(car.yawRate) > 4 { fault("spin", String(format: "%.1f rad/s", car.yawRate)) }
        // asked to go, nothing in the way, does not go
        let c = car.controls, wants = c.throttle > 0.4 && c.brake < 0.05 && c.handbrake < 0.1
        if wants, !folding, car.speed > -0.3 { hung += dt; if simd_distance(F2(p.x, p.y), hungAt) > 1.5 { hung = 0; hungAt = F2(p.x, p.y) } } else { hung = 0; hungAt = F2(p.x, p.y) }
        if hung > 3 {
            var free: Float = 9
            for q in ring where q.y < 0 { free = min(free, ground.clear(outline(q)).distance) }
            if free > 0.34 { fault("held", String(format: "foot down %.0f s, goes %.1f m; nearest wall in front %.2f m; gear %d, %d wheels down", hung, simd_distance(F2(p.x, p.y), hungAt), free, car.gear, car.grounded)) }
        }
        // nothing pressed, nearly still: it must not creep or tremble
        if c.throttle < 0.02, c.brake < 0.02, c.handbrake < 0.02, simd_length(v) < 0.3 {
            still += dt
            if still > 2.5 { if rest == 0 { restAt = p; restYaw = car.yaw }; rest += dt; if simd_distance(p, restAt) > 0.10 { fault("creeps", String(format: "%.2f m in %.0f s, up %.3f", simd_distance(p, restAt), rest, car.up.z)); rest = 0 } }
        } else { still = 0; rest = 0 }
        // the cameras
        rig.step(dt, car, on: ground)
        let e = rig.eye
        if !e.x.isFinite || !rig.yaw.isFinite { fault("eye number", "") }
        if rig.view == .chase {
            let g = ground.clear(F2(e.x, e.y)).distance, l = (car.matrix.inverse * SIMD4(e, 1))
            if e.z - ground.height(F2(e.x, e.y)) < 0.25 { fault("eye low", String(format: "%.2f m over the ground", e.z - ground.height(F2(e.x, e.y)))) }
            if g < 0.05 { fault("eye wall", String(format: "%.2f m, %.1f m from the car", g, simd_distance(e, p))) }
            let c = ground.clear(F2(e.x, e.y)), q = F2(e.x, e.y) - c.away * (g + 0.5)
            if g < 0.38, ground.clear(q).distance < 0.1 { fault("eye near", String(format: "%.2f m from something wide, %.1f m from the car", g, simd_distance(e, p))) }
            if abs(l.x) < 0.75, abs(l.y) < 1.7, l.z >= 1.5, car.up.z > 0.8 { fault("eye above", String(format: "over the car: %.1f %.1f %.1f", l.x, l.y, l.z)) }
            if abs(l.x) < 0.9, abs(l.y) < 2.4, l.z < 1.5, l.z > 0 { fault("eye in car", String(format: "%.2f %.2f %.2f", l.x, l.y, l.z)) }
        }
        let cs = (e - eye) / dt - v
        if rig.cut || calm < 3 { calm = rig.cut ? 0 : calm + 1 } else if simd_length(cs - camSpeed) > 9, noise > 0.4, !folding { fault("eye jump", String(format: "%@ %.1f m/s in one picture", "\(rig.view)", simd_length(cs - camSpeed))) }
        camSpeed = cs; eye = e
        was = v; wasAt = p
    }
}

@main struct Town {
    static func main() throws {
        let a = CommandLine.arguments, mode = a.count > 1 ? a[1] : "roads", seed = UInt64(a.count > 2 ? a[2] : "1")!, minutes = Float(a.count > 3 ? a[3] : "10")!, fps = Float(a.count > 4 ? a[4] : "60")!
        let folder = URL(fileURLWithPath: "packs/city")
        let plan = try JSONDecoder().decode(CityPlan.self, from: Data(contentsOf: folder.appendingPathComponent("city.json")))
        let ground = try CityGround(folder: folder, plan: plan), roads = Roads(plan)
        // No lane of the traffic may lead through anything solid.
        for q in roads.ways { var t: Float = 0, least = Float.infinity, at = F2(); while t < q.length { let g = roads.place(q.id, t), d = ground.clear(F2(g.x, g.y)).distance; if d < least { least = d; at = F2(g.x, g.y) }; t += 0.5 }; if least < 0.95 { print(String(format: "FAULT\tlane\t%.1f\t%.1f\t0\t0\tlane %d of %@ is %.2f m from something solid", at.x, at.y, q.id, q.road, least)) } }
        let car = Car(.halden), metal = Crush(.halden), smash = Smash()
        car.metal = metal; car.smash = smash; smash.cars = [metal]
        let posts = try JSONDecoder().decode([Post].self, from: Data(contentsOf: folder.appendingPathComponent("uproot.json")))
        let hold: [String: (Float, Float)] = ["tall": (105_000, 0.3), "old": (135_000, 0.1), "signal": (62_000, 0.2), "mast": (130_000, 0.3), "sign": (6_500, 0.2), "meter": (22_000, 0.12), "box": (24_000, 0.06), "bin": (7_000, 0.05), "papers": (5_000, 0.05), "hydrant": (85_000, 0.05), "phone": (40_000, 0.12), "chair": (400, 0.01), "table": (700, 0.01)]
        smash.posts = posts.map { q in let h = hold[q.kind]!; return Smash.Post(at: F2(q.at.x, q.at.y), r: q.r, low: q.at.z - 0.2, high: q.at.z + q.high, hold: h.0, way: h.1) }
        smash.onBreak = { k, _ in ground.forget(smash.posts[k].at, smash.posts[k].r) }
        let w = Watch(car, ground)
        var dice = Dice(seed), left = minutes * 60
        func dt() -> Float { fps > 0 ? 1 / fps : dice.roll(0.006, 0.045) }
        func step(_ c: Car.Controls) { let d = dt(); car.controls = c; car.step(d, on: ground); w.look(d); left -= d; if w.events % 7 == 0 { RunLoop.main.run(until: Date()) } }
        func stand(_ p: F2, _ yaw: Float) { car.mend(); car.put(F3(p.x, p.y, ground.height(p)), yaw: yaw, on: ground); w.fresh() }
        func view() { w.rig.view = Rig.View(rawValue: dice.pick(3))! }
        func here() -> F2 { F2(car.position.x, car.position.y) }
        var covered = Set<Int>(), laps = 0, done = 0
        switch mode {
        case "roads":
            // Lane after lane, chosen where it has been least; keeps to the lane, sometimes on the wrong side or on the pavement.
            var count = [Int](repeating: 0, count: roads.ways.count)
            while left > 0 {
                let lanes = roads.ways.filter { $0.turn == .lane && $0.length > 4 }
                var i = lanes.min { (count[$0.id], $0.id &* Int(seed) % 97) < (count[$1.id], $1.id &* Int(seed) % 97) }!.id
                let q = roads.place(i, 0.5), aside: Float = dice.pick(5) == 0 ? dice.roll(-3.5, 3.5) : 0
                stand(F2(q.x, q.y), .pi / 2 - q.w); view()
                let limit = [Float(5), 9, 14, 20, 30, 50][dice.pick(6)], backward = dice.pick(6) == 0
                var s: Float = 0.5, legs = 0, slow: Float = 0, tries = 0
                laps += 1
                while left > 0, legs < 14 {
                    count[i] += s < 1 ? 1 : 0; covered.insert(i)
                    let p = here(), v = car.speed, n = roads.near(i, p)
                    s = n.s
                    if s > roads.ways[i].length - 1.5 { guard let t = roads.ways[i].next.min(by: { count[$0] < count[$1] }) else { break }; i = t; s = 0; legs += 1; count[i] += 1; continue }
                    if backward { break }
                    var j = i, f = s + max(4, v * 0.65)
                    while f > roads.ways[j].length { f -= roads.ways[j].length; guard let t = roads.ways[j].next.min(by: { count[$0] < count[$1] }) else { break }; j = t }
                    let g = roads.place(j, f), r = F2(sin(g.w), -cos(g.w)), to = F2(g.x, g.y) + r * aside - p, fw = F2(sin(car.yaw), cos(car.yaw)), e = atan2(to.x * fw.y - to.y * fw.x, simd_dot(to, fw))
                    let most = min(tan(car.spec.steer) / car.spec.wheelbase, 8.6 / max(v * v, 1)), steer = simd_clamp(2 * sin(e) / max(simd_length(to), 3) / most, -1, 1)
                    let goal = min(limit, max(3.5, roads.cap(j, f) * (limit > 20 ? 1.8 : 1.15)))
                    step(.init(steer: steer, throttle: simd_clamp((goal - v) * 0.6, 0, 1), brake: simd_clamp((v - goal - 0.8) * 0.4, 0, 1)))
                    slow = simd_length(car.velocity) < 0.4 ? slow + 1 / 60 : 0
                    if slow > 2, tries < 5 {                                                   // as anybody would: back a bit, with the wheel over, and again
                        tries += 1; slow = 0; let to: Float = [0, 1, -1, 0.5, -0.5][tries - 1]
                        var t: Float = 0; while t < 2.2, left > 0 { t += 1 / 60; step(.init(steer: to, brake: 1)) }
                        t = 0; while t < 0.7, left > 0 { t += 1 / 60; step(.init(throttle: 0.3)) }
                        continue
                    }
                    if s > 12 { tries = 0 }
                    if slow > 5 { w.fault("stuck", "on its way along \(roads.ways[i].road) at \(Int(s)) of \(Int(roads.ways[i].length)) m, aside \(aside)"); break }
                }
                if backward {
                    var t: Float = 0; while t < 12, left > 0 { t += 1 / 60; let q = roads.near(i, here()), g = roads.place(i, max(0, q.s)), off = turnOf(.pi / 2 - g.w - car.yaw); step(.init(steer: simd_clamp(-off * 2, -1, 1), brake: 1)) }
                }
            }
            print("lanes and turns driven: \(covered.count) of \(roads.ways.filter { $0.length > 4 || $0.turn != .lane }.count), \(laps) starts")
        case "wild", "back":
            while left > 0 {
                let q = roads.ways[dice.pick(roads.ways.count)], g = roads.place(q.id, dice.roll() * q.length)
                stand(F2(g.x, g.y), dice.roll(-3.1, 3.1)); view()
                var t: Float = 0, next: Float = 0, c = Car.Controls()
                while t < 90, left > 0 {
                    if t >= next {
                        next = t + dice.roll(0.2, 2.4); let b = mode == "back"
                        c = .init(steer: pow(dice.roll(-1.2, 1.2), 3), throttle: !b && dice.roll() < 0.8 ? dice.roll(0.2, 1.1) : 0, brake: b ? (dice.roll() < 0.85 ? 1 : 0) : dice.roll() < 0.12 ? dice.roll() : 0, handbrake: dice.roll() < 0.1 ? 1 : 0)
                        if !b, abs(car.speed) < 0.6, dice.roll() < 0.75 { c = .init(steer: dice.roll(-1, 1), brake: 1); next = t + 2.2 }
                        if dice.roll() < 0.08 { c = .init(); next = t + 7 }
                        if dice.roll() < 0.05 { view() }
                    }
                    step(c); t += 1 / 60
                }
            }
        case "spots":
            // A grid over everything: stood there, watched for two seconds, then driven off a little.
            var cell: [F2] = []
            var y = plan.bounds[1] + 3; while y < plan.bounds[3] { var x = plan.bounds[0] + 3; while x < plan.bounds[2] { if ground.clear(F2(x, y)).distance > 1.1 { cell.append(F2(x, y)) }; x += 6 }; y += 6 }
            var k = Int(seed) % 17
            while left > 0, k < cell.count {
                let yaw = dice.roll(-3.1, 3.1); let p = cell[k]; k += 17; done += 1
                stand(p, yaw)
                guard !w.ring.contains(where: { ground.clear(w.outline($0)).distance < 0.26 }) else { continue }
                view()
                for _ in 0..<Int(5 * max(fps, 30)) { step(.init()) }
                let s = dice.roll(-1, 1)
                for _ in 0..<Int(3 * max(fps, 30)) { step(.init(steer: s, throttle: 0.7)) }
                for _ in 0..<Int(3 * max(fps, 30)) { step(.init(steer: -s, brake: 1)) }
            }
            print("stood at \(done) of \(cell.count) places")
        case "hill":
            // What the play test did: into a post or a barrier up at Signal Hill, seen from outside, then the wheel hard over with the gas held.
            let up = roads.ways.filter { let g = roads.place($0.id, $0.length / 2); return simd_distance(F2(g.x, g.y), F2(-95.9, 389.3)) < 110 }
            while left > 0 {
                let q = up[dice.pick(up.count)], g = roads.place(q.id, dice.roll() * q.length), side: Float = dice.pick(2) == 0 ? -1 : 1
                stand(F2(g.x, g.y), .pi / 2 - g.w + dice.roll(-1.2, 1.2)); w.rig.view = .chase
                let e = w.events; var t: Float = 0
                while t < 8, w.events == e, left > 0 { t += 1 / 60; step(.init(throttle: 1)) }
                t = 0; while t < 6, left > 0 { t += 1 / 60; step(.init(steer: side, throttle: 1)) }
                t = 0; while t < 2.5, left > 0 { t += 1 / 60; step(.init(steer: -side, brake: 1)) }
            }
        case "crash":
            // At something, at any speed and from any side; then away from it, trying what anybody would try. After three of those the car is as bent as it gets.
            var away = 0, never = 0
            while left > 0 {
                let q = roads.ways[dice.pick(roads.ways.count)], g = roads.place(q.id, dice.roll() * q.length)
                stand(F2(g.x, g.y), dice.roll(-3.1, 3.1)); view()
                for _ in 0..<3 where left > 0 {
                    let e = w.events, s = dice.roll(-0.5, 0.5), k = dice.pick(4) == 0, hand: Float = dice.pick(5) == 0 ? 1 : 0; var t: Float = 0
                    while t < 9, w.events == e, left > 0 { t += 1 / 60; step(.init(steer: t > 1.5 ? s : 0, throttle: k ? 0 : 1, brake: k ? 1 : 0, handbrake: t > 2.5 ? hand : 0)) }
                    guard w.events > e else { break }
                    t = 0; while t < dice.roll(0.3, 2.5), left > 0 { t += 1 / 60; step(.init(throttle: k ? 0 : 1, brake: k ? 1 : 0)) }
                    t = 0; while t < 1.5, left > 0 { t += 1 / 60; step(.init()) }
                    let from = here(); var free = false
                    for (way, wheel) in [(1, Float(0)), (0, 0), (1, 1), (0, -1), (1, -1), (0, 1), (1, 0.4), (0, -0.4)] as [(Int, Float)] where !free && left > 0 {
                        t = 0; while t < 3, !free, left > 0 { t += 1 / 60; step(.init(steer: wheel, throttle: way == 0 ? 0.9 : 0, brake: way == 1 ? 1 : 0)); free = simd_distance(here(), from) > 2 }
                    }
                    if free { away += 1 } else if left > 0 { never += 1; w.forget("trapped"); w.fault("trapped", String(format: "24 s of trying, %.2f m from there, up %.2f", simd_distance(here(), from), car.up.z)); break }
                }
            }
            print("away from \(away) crashes, never from \(never)")
        default: fatalError(mode)
        }
        print(String(format: "%@ seed %llu: %.1f hours, %.0f km, top %.0f km/h, %d blows, %d faults", mode, seed, w.seconds / 3600, w.metres / 1000, w.top * 3.6, w.events, w.faults.count))
        for f in w.faults { print("FAULT\t\(f.kind)\t\(String(format: "%.1f\t%.1f\t%.2f\t%.0f", f.at.x, f.at.y, f.at.z, f.t))\t\(f.text)") }
    }
}
