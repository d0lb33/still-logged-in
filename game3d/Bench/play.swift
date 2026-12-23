import Foundation
import Metal
import simd

// The game itself without a phone: streets, traffic, crashes, getting out and in, being put back on the road.
//   play MODE SEED MINUTES        MODE: trips (through the traffic, fast and slow, sometimes into it), rest (stood in a lane), doors (out and in, and put back, all over the city), feet (walking and running at walls, corners and posts, at 15 to 60 pictures a second)
//   Everything runs as in the game, only nothing is drawn. Prints FAULT lines like Bench/town.swift.
typealias F2 = SIMD2<Float>
typealias F3 = SIMD3<Float>

@main struct Play {
    static func main() throws {
        let a = CommandLine.arguments, mode = a[1], seed = UInt64(a[2])!, minutes = Float(a[3])!
        let device = MTLCreateSystemDefaultDevice()!, folder = URL(fileURLWithPath: "packs/city")
        let renderer = try Renderer(device: device, library: device.makeLibrary(URL: URL(fileURLWithPath: ProcessInfo.processInfo.environment["LIB"] ?? "build/town/mac.metallib")), pack: URL(fileURLWithPath: "packs/marlow"), output: .bgra8Unorm)
        let (city, front) = try renderer.openCity(folder); renderer.street = front; renderer.city = city
        let roam = try Roam(renderer: renderer, city: city, folder: folder), ground = try CityGround(folder: folder, plan: roam.plan), roads = Roads(roam.plan)
        roam.aspect = 2; roam.begin(); roam.black = 0
        var dice = Dice(seed), t: Float = 0, told: [String: Float] = [:], faults = 0, blows = 0, rammed = 0, metres: Float = 0, seen: [Int: F2] = [:], outs = 0, puts = 0, passed = 0, fresh = 1
        let car = roam.car
        func here() -> F2 { F2(car.position.x, car.position.y) }
        func fault(_ k: String, _ p: F2, _ s: String) { if let u = told[k], t - u < 5 { return }; told[k] = t; faults += 1; print(String(format: "FAULT\t%@\t%.1f\t%.1f\t%.2f\t%.0f\t%@", k, p.x, p.y, ground.height(p), t, s)) }
        let old = car.onImpact
        var lastBlow: Float = -9
        car.onImpact = { k, p in blows += 1; lastBlow = t; old?(k, p) }
        func view(_ p: F2) -> Bool {          // could it be seen from the eye, nothing solid between
            let s = roam.shot(), e = F2(s.eye.x, s.eye.y), d = p - e, l = simd_length(d)
            guard l < 70, abs(turnOf(atan2(d.x, d.y) - s.yaw)) < 0.75 else { return false }
            var u: Float = 1.5; while u < l - 3 { if ground.clear(e + d / l * u).distance < 0.05 { return false }; u += 0.5 }
            return true
        }
        let outline = Bench.ring
        func tight() -> Float { outline.map { let q = car.matrix * SIMD4($0.x, $0.y, 0.48, 1); return ground.clear(F2(q.x, q.y)).distance }.min()! }
        func onCar() -> Traffic.Auto? { roam.traffic.autos.first { b in outline.contains { let q = car.matrix * SIMD4($0.x, $0.y, 0, 1), d = F2(q.x, q.y) - b.at, y = simd_dot(d, b.ahead), x = simd_dot(d, F2(b.ahead.y, -b.ahead.x)); return abs(x) < b.half.x && abs(y) < b.half.y } } }
        func step(_ h: Roam.Hands) {
            let dt: Float = seed % 3 == 0 ? 1 / 30 : 1 / 60, was = here()
            t += dt; roam.hands = h; roam.update(dt); metres += simd_distance(was, here())
            if fresh > 0 { fresh -= 1; seen = Dictionary(uniqueKeysWithValues: roam.traffic.autos.map { ($0.id, $0.at) }) }
            var now: [Int: F2] = [:]
            for b in roam.traffic.autos {
                now[b.id] = b.at
                if seen[b.id] == nil, view(b.at) { fault("appears", b.at, String(format: "%@ out of nowhere, %.0f m off", b.kind.rawValue, simd_distance(b.at, F2(roam.eye.x, roam.eye.y)))) }
                if let p = seen[b.id], simd_distance(p, b.at) > abs(b.speed) * dt + simd_length(b.going) * dt + 0.35 { fault("skips", b.at, String(format: "%@ moves %.2f m in a picture at %.1f m/s, %@", b.kind.rawValue, simd_distance(p, b.at), b.speed, "\(b.state)")) }
                if b.state == .driving, ground.clear(b.at).distance < 0.6 { fault("in wall", b.at, "\(b.kind.rawValue) drives through something solid") }
                if b.state == .driving, b.held > 100 { fault("jam", b.at, String(format: "%@ stands %.0f s, blocked by %d; we are %.0f m off", b.kind.rawValue, b.held, b.blocker, simd_distance(b.at, here()))) }
                for c in roam.traffic.autos where c.id > b.id && b.state == .driving && c.state == .driving && simd_distance_squared(b.at, c.at) < 140 {
                    if let m = Solid.touch(b.at, F2(b.ahead.x, b.ahead.y), b.half, c.at, F2(c.ahead.x, c.ahead.y), c.half), m.depth > 0.2 { fault("through", b.at, String(format: "%@ and %@ %.2f m in each other", b.kind.rawValue, c.kind.rawValue, m.depth)) }
                }
            }
            for (i, p) in seen where now[i] == nil { if view(p), simd_distance(p, F2(roam.eye.x, roam.eye.y)) < 55 { fault("vanishes", p, String(format: "%.0f m off", simd_distance(p, F2(roam.eye.x, roam.eye.y)))) } }
            seen = now
            let e = roam.eye; if !e.x.isFinite || !car.position.x.isFinite { fault("number", here(), "") }
            if Int(t * 60) % 20 == 0 { usleep(300); RunLoop.main.run(until: Date()) }
        }
        func go(_ s: Float, _ h: Roam.Hands) { let end = t + s; while t < end { step(h) } }
        func hands(_ steer: Float = 0, _ throttle: Float = 0, _ brake: Float = 0) -> Roam.Hands { var h = Roam.Hands(); h.steer = steer; h.throttle = throttle; h.brake = brake; return h }
        func place(_ p: F2) { roam.travel(to: p); roam.black = 0; fresh = 2; seen = [:] }
        func somewhere() -> F2 { let q = roads.ways[dice.pick(roads.ways.count)], g = roads.place(q.id, dice.roll() * q.length); return F2(g.x, g.y) }
        while t < minutes * 60 {
            switch mode {
            case "trips":
                place(somewhere()); roam.rig.view = Rig.View(rawValue: dice.pick(3))!
                go(1.5, hands())
                let lanes = roads.ways.filter { $0.turn == .lane }.map { (id: $0.id, d: simd_distance(here(), { F2($0.x, $0.y) }(roads.place($0.id, roads.near($0.id, here()).s)))) }
                var i = lanes.min { abs($0.d) < abs($1.d) }!.id, slow: Float = 0; let limit = [Float(8), 14, 25][dice.pick(3)], rude = dice.pick(4) == 0, end = t + 240
                while t < end {
                    let p = here(), v = car.speed; var s = roads.near(i, p).s
                    if s > roads.ways[i].length - 1.5 { guard !roads.ways[i].next.isEmpty else { break }; i = roads.ways[i].next[dice.pick(roads.ways[i].next.count)]; s = 0 }
                    var j = i, f = s + max(5, v * 0.7)
                    while f > roads.ways[j].length { f -= roads.ways[j].length; guard let n = roads.ways[j].next.first else { break }; j = n }
                    let g = roads.place(j, f), to = F2(g.x, g.y) - p, fw = F2(sin(car.yaw), cos(car.yaw)), r = F2(fw.y, -fw.x), e = atan2(simd_dot(to, r), simd_dot(to, fw))
                    var goal = min(limit, max(3.5, roads.cap(j, f) * 1.1))
                    if !rude { for b in roam.traffic.autos { let q = b.at - p, x = simd_dot(q, r), y = simd_dot(q, fw); if y > 0, y < 8 + v * 1.5, abs(x) < 2.1 { goal = min(goal, max(0, y - 7) * 0.6) } } }
                    step(hands(simd_clamp(e * 1.9, -1, 1), simd_clamp((goal - v) * 0.6, 0, 1), simd_clamp((v - goal - 0.7) * 0.4, 0, 1)))
                    slow = abs(v) < 0.4 && goal > 2 ? slow + 1 / 60 : 0
                    if slow > 3 { go(2, hands(dice.roll(-1, 1), 0, 1)); slow = 0; if dice.pick(3) == 0 { break } }
                }
            case "rest":
                // Stood in the lane with a foot on the brake: nobody may run into it, and it may not hold them up for ever.
                let w = roads.ways.filter { $0.turn == .lane && $0.length > 40 && $0.traffic }, q = w[dice.pick(w.count)], g = roads.place(q.id, q.length * dice.roll(0.35, 0.8))
                place(F2(g.x, g.y)); car.mend(); car.put(F3(g.x, g.y, ground.height(F2(g.x, g.y))), yaw: .pi / 2 - g.w, on: ground); roam.traffic.clear(round: F2(g.x, g.y), within: 12); fresh = 2
                roam.rig.view = Rig.View(rawValue: dice.pick(3))!; lastBlow = -9; let from = t
                let foot = dice.pick(3) == 0; if foot { go(1.2, hands()); roam.getOut(); go(1, hands()); let r = F2(sin(car.yaw + .pi / 2), cos(car.yaw + .pi / 2)); for d in stride(from: Float(4), to: 16, by: 0.5) where !roads.road.holds(here() + r * d) && ground.clear(here() + r * d).distance > 0.5 { roam.stand(here() + r * d, facing: car.yaw); fresh = 2; break } }      // and over to the pavement: nobody drives over a person to get past
                while t < from + 150 { step(hands()); if lastBlow > from + 0.5 { rammed += 1; fault("rammed", here(), foot ? "standing empty in the lane" : "standing in the lane"); for b in roam.traffic.autos where simd_distance(b.at, here()) < 9 { print("   ", b.kind.rawValue, b.state, b.speed, simd_distance(b.at, here())) }; break } }
                passed += 1
            case "doors":
                var h = F2(); repeat { h = F2(dice.roll(roam.plan.bounds[0] + 5, roam.plan.bounds[2] - 5), dice.roll(roam.plan.bounds[1] + 5, roam.plan.bounds[3] - 5)) } while ground.clear(h).distance < 0.5
                place(dice.pick(2) == 0 ? h : somewhere()); puts += 1
                if tight() < 0.235 { fault("put into", here(), String(format: "%.2f m from something solid", tight())) }
                if let b = onCar() { fault("put onto", here(), "a \(b.kind.rawValue) stands there") }
                go(2, hands()); if simd_length(car.velocity) > 0.4 { fault("rolls", here(), "after being put there") }
                if dice.pick(2) == 0 { go(dice.roll(1, 6), hands(dice.roll(-1, 1), 0.7)); go(3, hands(0, 0, 0)); var k = 0; while abs(car.speed) > 0.4, k < 400 { step(hands(0, car.speed < 0 ? 0.3 : 0, car.speed > 0 ? 1 : 0)); k += 1 } }
                guard roam.canLeave else { continue }
                roam.getOut(); outs += 1
                if ground.clear(roam.at).distance < 0.22 { fault("out into", roam.at, String(format: "stands %.2f m from something solid", ground.clear(roam.at).distance)) }
                go(1.5, hands())
                if roam.way != .walking { fault("no way out", here(), ""); continue }
                if let b = roam.traffic.autos.first(where: { simd_distance($0.at, roam.at) < 0.8 }) { fault("out under", roam.at, b.kind.rawValue) }
                let from = roam.at; var w = Roam.Hands(); let way = dice.roll(-.pi, .pi); w.walk = F2(cos(way), sin(way)) * dice.roll(0.4, 1); go(1.2, w)      // never inside the stick's dead middle
                let q = roam.at - here(), side = simd_dot(q, F2(cos(car.yaw), -sin(car.yaw))), along = simd_dot(q, F2(sin(car.yaw), cos(car.yaw)))
                if abs(side) < 0.8, abs(along) < 2.0 { fault("in own car", roam.at, String(format: "%.2f to the side, %.2f along", side, along)) }
                if simd_distance(from, roam.at) < 0.1 { var w2 = w; w2.walk = -w.walk; go(1.2, w2); if simd_distance(from, roam.at) < 0.1 { fault("cannot walk", roam.at, "") } }
                roam.stand(car.position.x.isFinite ? F2((car.matrix * SIMD4(1.5, 0.1, 0, 1)).x, (car.matrix * SIMD4(1.5, 0.1, 0, 1)).y) : from, facing: 0); fresh = 2
                if !roam.nearCar { fault("cannot get in", roam.at, "") } else { roam.getIn(); go(1.4, hands()); if roam.way != .driving { fault("not in", here(), "") } }
            case "feet":
                // Up to something solid within 1.6 m, then on against it for two seconds: never into it or through it, and never held up where there is a way on half a metre to the side.
                var h = F2(); repeat { h = F2(dice.roll(roam.plan.bounds[0] + 5, roam.plan.bounds[2] - 5), dice.roll(roam.plan.bounds[1] + 5, roam.plan.bounds[3] - 5)) } while ground.clear(h).distance < 0.35 || ground.clear(h).distance > 1.6
                if simd_distance(h, here()) < 6 { continue }
                let c = ground.clear(h), slant = dice.roll(-1.45, 1.45), way = atan2(-c.away.x, -c.away.y) + slant, still = F2(sin(way), cos(way)); let dt: Float = [1 / 60, 1 / 30, 1 / 15][dice.pick(3)]
                roam.traffic.clear(round: h, within: 9); roam.stand(h, facing: way); outs += 1
                var w = Roam.Hands(), was = h, gone: Float = 0, stuck: Float = 0; w.walk = F2(0, dice.pick(2) == 0 ? 0.7 : 1)
                for _ in 0..<Int(2.2 / dt) {
                    t += dt; roam.hands = w; roam.update(dt)
                    let p = roam.at, d = simd_distance(p, was); gone += d; metres += d
                    if ground.clear(p).distance < 0.12 { fault("foot in wall", p, String(format: "%.2f m from it at %.0f pictures a second, pushing %.0f deg off the straight", ground.clear(p).distance, 1 / dt, slant * 57.3)); break }
                    let n = max(1, Int(d / 0.04)); if (1..<max(2, n)).contains(where: { ground.clear(was + (p - was) * Float($0) / Float(n)).distance < 0.05 }) { fault("foot through", p, String(format: "from %.2f %.2f, %.2f m in a picture", was.x, was.y, d)); break }
                    if d < 0.12 * dt { stuck += dt } else { stuck = 0 }
                    let side = F2(still.y, -still.x), way = [Float(-0.55), -0.4, -0.25, 0.25, 0.4, 0.55].contains { k in [Float(0), 0.2, 0.4].allSatisfy { ground.clear(p + side * k + still * $0).distance > 0.33 } && ground.clear(p + side * k * 0.5).distance > 0.3 }
                    if stuck > 0.8, way { fault("foot caught", p, String(format: "%.0f deg off the straight, on %.2f %.2f, away %.2f %.2f, room %.2f", slant * 57.3, still.x, still.y, ground.clear(p).away.x, ground.clear(p).away.y, ground.clear(p).distance)); break }
                    was = p
                }
            default: fatalError(mode)
            }
        }
        print(String(format: "%@ seed %llu: %.1f hours, %.0f km, %d blows, %d put back, %d times out, %d stood, %d rammed, %d faults", mode, seed, t / 3600, metres / 1000, blows, puts, outs, passed, rammed, faults))
    }
}
enum Bench { static let ring: [F2] = { var o: [F2] = []; for y in stride(from: Float(-2.135), through: 2.14, by: 0.305) { o.append(F2(0.62, y)); o.append(F2(-0.62, y)) }; for x in stride(from: Float(-0.4), through: 0.41, by: 0.2) { o.append(F2(x, 2.135)); o.append(F2(x, -2.135)) }; return o }() }
