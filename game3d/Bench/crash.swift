import Foundation
import simd

// Crashes without pictures: how far, how hard, how much is left, and what it costs. Bench/crash.sh runs it.

typealias F2 = SIMD2<Float>
typealias F3 = SIMD3<Float>

final class Stage: Ground {
    struct Wall { var at: F2, half: F2 }
    var walls: [Wall] = []
    let reach: Float = 5
    func height(_ p: F2) -> Float { 0 }
    func normal(_ p: F2) -> F3 { F3(0, 0, 1) }
    func surface(_ p: F2) -> Surface { .tar }
    func clear(_ p: F2) -> (distance: Float, away: F2) {
        var best = reach, away = F2()
        for w in walls {
            let l = p - w.at, q = simd_abs(l) - w.half
            if q.x <= 0, q.y <= 0 { return (0, q.x > q.y ? F2(l.x < 0 ? -1 : 1, 0) : F2(0, l.y < 0 ? -1 : 1)) }
            let o = simd_max(q, F2()), r = simd_length(o)
            if r < best { best = r; away = F2(l.x < 0 ? -o.x : o.x, l.y < 0 ? -o.y : o.y) / r }
        }
        return (best, away)
    }
}

@main enum Bench {
    static let mph: Float = 0.44704
    nonisolated(unsafe) static var bad = 0
    static func pad(_ s: String, _ n: Int) -> String { s.padding(toLength: n, withPad: " ", startingAt: 0) }
    /// Drives north into whatever stands at y 10.
    static func run(_ name: String, _ v: Float, _ s: Stage, posts: [Smash.Post] = [], x: Float = 0, yaw: Float = 0, other: (F2, Float)? = nil, looks: ((Float, Car, Smash) -> Void)? = nil) {
        let car = Car(at: F3(x, 0, 0), yaw: yaw), smash = Smash()
        car.metal = Crush(.halden); car.smash = smash
        smash.cars = [car.metal!]; smash.posts = posts
        var o: Crush?
        if let (p, a) = other { o = Crush(.halden); let q = simd_quatf(angle: .pi - a, axis: F3(0, 0, 1)); smash.cars.append(o!); o!.wake(at: F3(p.x, p.y, 0) + q.act(Bones.halden.shape.middle), q, velocity: F3(), turning: F3()) }
        for _ in 0..<60 { car.step(1 / 60, on: s) }
        car.launch(F3(sin(yaw), cos(yaw), 0) * v * mph)
        let before = 0.5 * car.spec.mass * simd_length_squared(car.velocity)
        var t: Float = 0, hit: Float = -1, stop: Float = 0, peak: Float = 0, bounce: Float = 0, from = F3(), most: Float = 0, cost = 0.0, frames = 0, list: [F3] = [], window: [Float] = [], worst = 0.0
        var least: Float = before, made: Float = 0
        while t < 4 {
            let u = car.velocity
            let c0 = DispatchTime.now().uptimeNanoseconds
            o?.push(F3(0, 0, -9.81 / 240), F3())
            car.step(1 / 240, on: s)
            let c1 = DispatchTime.now().uptimeNanoseconds
            t += 1 / 240
            if car.metal!.awake { cost += Double(c1 - c0) / 1e6; worst = max(worst, Double(c1 - c0) / 1e6); frames += 1; if hit < 0 { hit = t; from = car.position } }
            guard hit >= 0 else { continue }
            let now = smash.cars.reduce(Float(0)) { $0 + $1.folded + ($1.awake ? $1.energy + $1.stored : 0) } + (car.metal!.awake ? 0 : 0.5 * car.spec.mass * simd_length_squared(car.velocity)); if car.metal!.awake { made = max(made, now - least); least = min(least, now) }
            let f = F3(sin(yaw), cos(yaw), 0)
            window.append(simd_dot(car.velocity - u, f) * 240 / 9.81); if window.count > 5 { window.removeFirst() }          // like a CFC 60 filter: some 20 ms
            peak = max(peak, -window.reduce(0, +) / Float(window.count))
            if stop == 0, simd_dot(car.velocity, f) <= 0.05  { stop = t - hit }
            bounce = min(bounce, simd_dot(car.velocity, f))
            most = max(most, simd_dot(car.position - from, f))
            list.append(car.velocity)
            looks?(t - hit, car, smash)
            if !car.metal!.awake, t - hit > 0.6 { break }
        }
        let m = car.metal!, b = m.bones, front = (0..<15).map { m.rest[$0].y - b.at[$0].y }, all = (0..<b.at.count).map { simd_distance(F3(m.rest[$0].x, m.rest[$0].y, m.rest[$0].z), b.at[$0]) }
        let core = b.core.map { all[Int($0)] }.max()!
        let v1 = simd_length(car.velocity)
        print(pad(name, 26), String(format: "%4.0f mph  crush %5.1f cm mean %5.1f most  cabin %4.1f  travel %6.1f cm  stops in %4.0f ms  peak %5.1f g  back %4.1f m/s  left %4.0f%%  folded %5.0f kJ of %5.0f  torn %d  %.3f ms a tick (most %.3f)%@%@",
            v, front.reduce(0, +) / 15 * 100, all.max()! * 100, core * 100, most * 100, stop * 1000, peak, -bounce, 100 * 0.5 * car.spec.mass * v1 * v1 / before, m.folded / 1000, before / 1000, m.torn, cost / Double(max(frames, 1)), worst,
            (m.fine ? "" : "  BROKEN") + (made > before * 0.03 ? String(format: "  MADE %.0f kJ", made / 1000) : ""), smash.posts.contains(where: \.broken) ? "  post down" : ""))
        // A knock in town is a dent; from thirty on the nose folds. Both are wanted.
        let deep = front.reduce(0, +) / 15 * 100, screen = peak / (m.tough * m.tough) / 26
        if v <= 20, deep > 13 || screen > 1 { bad += 1; print("   BAD  that is more than a dent: \(deep) cm, windscreen \(screen)") }
        if name == "wall, straight", v == 30 && deep < 45 || v == 45 && deep < 60 { bad += 1; print("   BAD  that should fold more") }
        if let o {      // the left flank: the door's middle, the pillar behind it, the sill
            func flank(_ j: Int, _ k: Int) -> Float { let i = (j * 3 + k) * 5; return max(abs(o.rest[i].x - o.bones.at[i].x), abs(o.rest[i + 4].x - o.bones.at[i + 4].x)) * 100 }
            print(pad("", 26), String(format: "doors %.1f and %.1f cm, pillar %.1f, sill %.1f", flank(6, 1), flank(8, 1), flank(7, 1), flank(7, 0)))
        }
        if let o { print(pad("   the other", 26), String(format: "pushed in %.1f cm, folded %.0f kJ, moves at %.1f m/s, torn %d", zip(o.rest, o.bones.at).map { simd_distance(F3($0.x, $0.y, $0.z), $1) }.max()! * 100, o.folded / 1000, simd_length(o.velocity), o.torn)) }
    }
    /// Anything at any speed at any angle: does it hold together?
    static func any() {
        var seed: UInt64 = 7
        func f(_ a: Float, _ b: Float) -> Float { seed = seed &* 6364136223846793005 &+ 1442695040888963407; return a + (b - a) * Float(seed >> 40) / Float(1 << 24) }
        var fast: Float = 0, up = 0
        var bad = 0, worst: Float = 0, low: Float = 0, moved: Float = 0, through = 0, long = 0.0, woke = 0
        for n in 0..<1000 {
            let s = Stage(); s.walls = [.init(at: F2(f(-12, 12), 20), half: F2(f(0.3, 12), 8)), .init(at: F2(-30, 0), half: F2(10, 60)), .init(at: F2(30, 0), half: F2(10, 60))]
            let car = Car(at: F3(f(-2, 2), 0, 0), yaw: f(-1, 1)), smash = Smash(), v = f(3, 60)
            car.metal = Crush(.halden); car.smash = smash; smash.cars = [car.metal!]; var top = v
            for _ in 0..<Int(f(0, 3)) { let o = Crush(.halden), a = f(0, 6.28), p = F2(f(-6, 6), f(6, 14)), q = simd_quatf(angle: a, axis: F3(0, 0, 1)); o.stand(at: F3(p.x, p.y, 0) + q.act(Bones.halden.shape.middle), q, velocity: F3(f(-20, 20), f(-20, 20), 0), turning: F3(0, 0, f(-3, 3))); smash.cars.append(o); top = max(top, simd_length(o.velocity)) }
            for _ in 0..<Int(f(0, 5)) { smash.posts.append(.init(at: F2(f(-5, 5), f(5, 12)), r: f(0.04, 0.2), low: 0, high: 4, hold: f(5_000, 400_000), way: 0.3)) }
            for _ in 0..<20 { car.step(1 / 60, on: s) }
            car.launch(F3(sin(car.yaw), cos(car.yaw), 0) * v, spin: f(-4, 4))
            for k in 0..<240 {
                let c0 = DispatchTime.now().uptimeNanoseconds
                for _ in 0..<(k % 7 == 0 ? 6 : 1) { for o in smash.cars.dropFirst() where o.awake { o.push(F3(0, 0, -9.81 / 60), F3()) }; car.step(1 / 60, on: s) }
                long = max(long, Double(DispatchTime.now().uptimeNanoseconds - c0) / 1e6)
            }
            let m = car.metal!; if m.version > 0 { woke += 1 }
            for c in smash.cars {
                if c.awake {
                    up += 1
                    if up < 25 {
                        let q = (0..<c.n).max { simd_length(c.speed($0) - c.velocity - simd_cross(c.turning, c.point($0) - c.place)) < simd_length(c.speed($1) - c.velocity - simd_cross(c.turning, c.point($1) - c.place)) }!
                        print("awake: run", n, c === car.metal ? "own" : "other", "of", smash.cars.count, "posts", smash.posts.count, "goes", simd_length(c.velocity), "turns", simd_length(c.turning), "loudest", q, simd_length(c.speed(q) - c.velocity - simd_cross(c.turning, c.point(q) - c.place)), "z", c.place.z)
                    }
                }
                fast = max(fast, simd_length(c.velocity) - top)
                if !c.fine, !(simd_length(c.place) > 150) {
                    bad += 1
                    let q = (0..<c.n).max { simd_length(c.speed($0)) < simd_length(c.speed($1)) }!, far = (0..<c.n).map { simd_length(c.spot($0)) }.max()!
                    print("run", n, "speed", v, c === car.metal ? "own" : "other", "awake", c.awake, "fastest joint", q, simd_length(c.speed(q)), "m/s, furthest from home", far, "car goes", simd_length(c.velocity), "at", c.place)
                }
                for (i, p) in c.rest.enumerated() { let d = simd_distance(F3(p.x, p.y, p.z), c.bones.at[i]); worst = max(worst, d.isFinite ? d : 1e9); if d > 3 || !d.isFinite { bad += 1; print("run", n, "speed", v, "joint", i, "moved", d); break } }
                moved = max(moved, c.bones.core.map { let p = c.rest[Int($0)]; return simd_distance(F3(p.x, p.y, p.z), c.bones.at[Int($0)]) }.max()!)
            }
            low = min(low, car.position.z)
            if s.clear(F2(car.position.x, car.position.y)).distance == 0 { through += 1 }
            if car.rescues > 0 { bad += 1; print("run", n, "rescued") }
        }
        print("1000 crashes, \(woke) of them hard: \(bad) bad; a joint moved \(worst) m at most, the cabin \(moved) m; lowest \(low) m; inside a wall \(through); longest frame \(long) ms; still folding after 5 s \(up); gained at most \(fast) m/s")
    }
    static func main() {
        if let e = ProcessInfo.processInfo.environment["DOOR"] { Bones.door = Float(e)! }
        if let e = ProcessInfo.processInfo.environment["NOSE"] { Bones.nose = e.split(separator: ",").map { Float($0)! * 1000 } }
        let only = ProcessInfo.processInfo.environment["ONLY"]
        if ProcessInfo.processInfo.environment["ONLY"] == "any" { any(); return }
        if ProcessInfo.processInfo.environment["ONLY"] == "post" {
            let mph = Float(ProcessInfo.processInfo.environment["MPH"] ?? "45")!
            let free = Stage(); var k = 0
            run("post", mph, free, posts: [.init(at: F2(0.1, 10), r: 0.11, low: 0, high: 4, hold: 1e9, way: 1)]) { t, car, s in
                k += 1; guard k % 4 == 1, t < 0.25 else { return }
                let m = car.metal!
                let row = { (q: Int) in (0..<5).map { i in let p = m.point(q + i); return String(format: "%5.2f %5.2f", p.x, p.y - 10) }.joined(separator: " | ") }
                print(String(format: "%3.0f ms v %4.1f yaw %4.0f", t * 1000, simd_length(car.velocity), car.yaw * 57.3), " bumper", row(5), "  row 1", row(20))
            }
            return
        }
        let b = Bones.halden
        print(b.at.count, "joints", b.beams.count, "bars", b.cells.count, "cells", b.total, "kg; balance", zip(b.at, b.mass).reduce(F3()) { $0 + $1.0 * $1.1 } / b.total)
        var I = F3(); for (p, m) in zip(b.at, b.mass) { let r = p - b.shape.middle; I += F3(r.y * r.y + r.z * r.z, r.x * r.x + r.z * r.z, r.x * r.x + r.y * r.y) * m }
        print("turning weight", I, "the car's own", Car.Spec.halden.inertia, "lightest joint", b.mass.min()!, "kg, heaviest", b.mass.max()!)
        let wall = Stage(); wall.walls = [.init(at: F2(0, 20), half: F2(20, 10))]
        let half = Stage(); half.walls = [.init(at: F2(-10, 20), half: F2(10, 10))]
        let free = Stage()
        for v in [Float(5), 10, 20, 30, 45, 60] { run("wall, straight", v, wall) }
        if only == "side" { for v in [Float(20), 30, 45, 60] { run("into a side", v, free, other: (F2(0, 10), .pi / 2)) } }
        if only == "wall" || only == "side" { return }
        for v in [Float(20), 30, 45, 60] { run("wall, half the nose", v, half) }
        for v in [Float(20), 30, 45, 60] { run("wall, 30 degrees", v, wall, yaw: .pi / 6) }
        for v in [Float(10), 20, 30, 45, 60] { run("post that holds", v, free, posts: [.init(at: F2(0.1, 10), r: 0.11, low: 0, high: 4, hold: 1e9, way: 1)]) }
        for v in [Float(10), 20, 30, 45, 60] { run("street lamp", v, free, posts: [.init(at: F2(0.1, 10), r: 0.11, low: 0, high: 4, hold: 70_000, way: 0.25)]) }
        for v in [Float(20), 30, 45, 60] { run("into a side", v, free, other: (F2(0, 10), .pi / 2)) }
        for v in [Float(20), 30, 45, 60] { run("into a tail", v, free, other: (F2(0.3, 10), 0)) }
        for v in [Float(20), 30, 45, 60] { run("nose to nose, half", v, free, other: (F2(0.7, 10), .pi)) }
        print(bad == 0 ? "all good" : "\(bad) bad"); exit(bad == 0 ? 0 : 1)
    }
}
