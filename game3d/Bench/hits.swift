import Foundation
import simd

/// Cars of the traffic running into things, without pictures: do they behave like a tonne and a half of car?   Bench/hits.sh
///
/// What is asked, and why:
/// - energy: never more than came in, and 2% for rounding and the springs of the wheels. Nothing makes energy.
/// - lift: the middle of a car on a flat road goes up by 0.25 m at most, 0.45 m from 20 m/s on: a nose dives, a tail lifts, wheels leave the road by a hand. A car that flies is wrong.
/// - turns: none on a flat road. Only what is hit in the side by a bus at 20 m/s and more, or meets a wall or a post at 30 (108 km/h), may go over: twice at the most, 0.8 m up.
/// - back: how much of the speed they met with two things part with: 0.7 below 4.5 m/s, 0.55 below 10, 0.4 below 16, 0.25 above. Real cars are at about 0.4, 0.3, 0.2 and 0.1: these are what our metal reaches, so that it does not get worse. It was up to 0.88.
/// - slide: no further than full brakes on wet tar would allow from the speed it was hit with, v * v / (2 * 0.4 * 9.81), and a car's length.
/// - rest: at the end everything stands.
typealias V2 = SIMD2<Float>
typealias V3 = SIMD3<Float>

final class Plain: Ground {
    var kerb: Float = 1e9, end: Float = 1e9                                  // where the pavement begins (y), where a wall stands (x)
    var reach: Float { 6 }
    func height(_ p: V2) -> Float { p.y > kerb ? 0.14 : 0 }
    func normal(_ p: V2) -> V3 { V3(0, 0, 1) }
    func surface(_ p: V2) -> Surface { .tar }
    func clear(_ p: V2) -> (distance: Float, away: V2) { let d = end - p.x; return (min(6, max(0, d)), V2(-1, 0)) }
    func wall(_ p: V2) -> (distance: Float, away: V2) { (min(6, end - p.x), V2(-1, 0)) }
}
struct Put { var kind: String, at: V2, heading: Float, speed: Float, side: Float = 0 }

@main enum Hits {
    static func main() throws {
        var shapes = Bones.Shape.traffic(try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))); shapes["player"] = Bones.halden.shape
        let all = CommandLine.arguments.contains("all")
        var made: [String: Bones] = [:], bad = 0, runs = 0
        func bones(_ k: String) -> Bones { let b = made[k] ?? Bones(shapes[k]!, rate: Bones.rate); made[k] = b; return b }
        func half(_ k: String) -> Float { (shapes[k]!.rows.last! - shapes[k]!.rows[0]) / 2 }
        func wide(_ k: String) -> Float { shapes[k]!.half.max()! }

        func run(_ name: String, _ cars: [Put], _ g: Plain = Plain(), posts: [Smash.Post] = [], apart: Bool = true, wild: Bool = false, hurt: Bool = false) {
            let w = Smash(); w.posts = posts
            let list = cars.map { p -> Crush in
                let b = bones(p.kind), c = Crush(b), q = simd_quatf(angle: p.heading + .pi / 2, axis: V3(0, 0, 1)), m = q.act(b.shape.middle)
                let f = V2(cos(p.heading), sin(p.heading)), u = f * p.speed + V2(-f.y, f.x) * p.side
                c.stand(at: V3(p.at.x, p.at.y, g.height(p.at)) + m, q, velocity: V3(u.x, u.y, 0), turning: V3()); return c
            }
            w.cars = list
            if hurt { for c in list { c.wake(hard: 12) } }
            w.before = { dt in for c in list {
                if c.awake { c.tyres(dt, on: g); continue }
                if let v = c.trips(on: g) { c.wake(hard: v); continue }
                // as Pileup does with one that comes to a wall
                let u = c.velocity, sh = c.bones.shape
                if g.end < 1e8, u.x > Smash.from, [0, sh.rows.count - 1].contains(where: { j in [Float(1), -1, 0].contains { x in g.end - (c.place + c.pose.act(V3(sh.half[j] * x, sh.rows[j], sh.mid[j]) - sh.middle)).x < 0.03 + simd_length(u) * dt * 1.5 } }) { c.wake(hard: u.x); continue }
                // as Traffic does with one that slides
                let v = simd_length(c.velocity), n = max(0, v - 4.2 * dt), t = c.turning.z * max(0, 1 - dt * 2)
                c.stand(at: c.place + c.velocity * dt, simd_normalize(simd_quatf(angle: t * dt, axis: V3(0, 0, 1)) * c.pose), velocity: v > 0 ? c.velocity * (n / v) : V3(), turning: V3(0, 0, t))
            } }
            func one(_ c: Crush) -> Float {
                let s = c.bones.shape, m = c.bones.total, l = s.rows.last! - s.rows[0]
                return c.awake ? c.energy : 0.5 * m * simd_length_squared(c.velocity) + 0.5 * m * l * l / 11 * c.turning.z * c.turning.z
            }
            let z = list.map(\.place.z), from = list.map(\.place), start = list.reduce(0) { $0 + one($1) }
            let top = list.map { simd_length($0.velocity) }.max()!, meet = list.count > 1 ? simd_length(list[0].velocity - list[1].velocity) : top
            var most: Float = 0, lift: Float = 0, over: Float = 0, back: Float = 0, hit = false, after = 0
            for _ in 0..<(240 * 9) {
                w.tick(1 / 240, on: g)
                hit = hit || list.contains(where: \.awake); if hit { after += 1 }
                var e: Float = 0
                for (k, c) in list.enumerated() {
                    let up = c.place.z - z[k] - (g.kerb < 1e8 ? 0.14 : 0); lift = max(lift, up); e += one(c) + max(0, up) * c.bones.total * 9.81
                    if c.pose.act(V3(0, 0, 1)).z < 0.7 { over += simd_length(V2(c.turning.x, c.turning.y)) / 240 / (2 * .pi) }
                }
                most = max(most, e)
                if after == 60, list.count > 1 { let d = simd_normalize(list[1].place - list[0].place); back = simd_dot(list[1].velocity - list[0].velocity, d) / max(meet, 0.1) }
            }
            let slid = list.enumerated().map { simd_length($1.place - from[$0]) }.max()!, still = list.allSatisfy { simd_length($0.velocity) < 0.3 }, sound = list.allSatisfy { !$0.awake || $0.fine }
            var no: [String] = []
            if most > start * 1.02 + 400 { no.append("ENERGY") }
            if lift > (wild ? 0.8 : top > 19 ? 0.45 : 0.25) { no.append("LIFT") }
            if over > (wild ? 2 : 0.05) { no.append("TURNS") }
            if apart, back > (meet < 4.5 ? 0.7 : meet < 10 ? 0.55 : meet < 16 ? 0.4 : 0.25) { no.append("BACK") }
            if slid > top * top / 7.85 + 5 + 3 { no.append("SLIDE") }             // and up to 3 m on the way there
            if !still || !sound { no.append("REST") }
            if !hit, apart { no.append("MISSED") }
            runs += 1; if !no.isEmpty { bad += 1 }
            if all || !no.isEmpty { print(name.padding(toLength: 46, withPad: " ", startingAt: 0), String(format: "energy %4.2f  lift %5.2f  turns %4.2f  back %5.2f  slid %5.1f", most / max(start, 1), lift, over, back, slid), no.joined(separator: " ")) }
        }

        let speeds = [5, 13, 20, 30] as [Float], kinds = ["hatch", "estate", "van", "pickup", "bus", "player"]
        for a in ["sedan", "van", "bus"] { for b in kinds { for v in speeds {
            let la = half(a), lb = half(b), n = "\(a) \(Int(v)) m/s"
            run("\(n), rear of standing \(b)", [Put(kind: a, at: V2(), heading: 0, speed: v), Put(kind: b, at: V2(la + lb + 0.8, 0.1), heading: 0, speed: 0)])
            run("\(n), front of standing \(b)", [Put(kind: a, at: V2(), heading: 0, speed: v), Put(kind: b, at: V2(la + lb + 0.8, 0.1), heading: .pi, speed: 0)])
            run("\(n), front of coming \(b)", [Put(kind: a, at: V2(), heading: 0, speed: v), Put(kind: b, at: V2(la + lb + 1.5, 0.3), heading: .pi, speed: v)])
            run("\(n), rear of slower \(b)", [Put(kind: a, at: V2(), heading: 0, speed: v), Put(kind: b, at: V2(la + lb + 0.6, 0.1), heading: 0, speed: v * 0.4)])
            run("\(n), side of \(b)", [Put(kind: a, at: V2(), heading: 0, speed: v), Put(kind: b, at: V2(la + wide(b) + 0.8, 0.2), heading: .pi / 2, speed: 0)], wild: a == "bus" && v > 19)
            run("\(n), side of crossing \(b)", [Put(kind: a, at: V2(), heading: 0, speed: v), Put(kind: b, at: V2(la + wide(b) + 1.2, -0.8), heading: .pi / 2, speed: v * 0.6)], wild: a == "bus" && v > 19)
            run("\(n), corner of \(b)", [Put(kind: a, at: V2(), heading: 0, speed: v), Put(kind: b, at: V2(la + lb + 0.8, wide(a) + wide(b) - 0.6), heading: 0.3, speed: 0)])
        } } }
        for a in kinds + ["sedan"] { for v in speeds {
            let g = Plain(); g.end = half(a) + 1
            run("\(a) \(Int(v)) m/s, wall", [Put(kind: a, at: V2(), heading: 0, speed: v)], g, wild: v > 29)
            run("\(a) \(Int(v)) m/s, wall at a slant", [Put(kind: a, at: V2(-1, 0), heading: a == "bus" ? 0.3 : 0.6, speed: v)], g, wild: v > 29)
            run("\(a) \(Int(v)) m/s, post", [Put(kind: a, at: V2(), heading: 0, speed: v)], posts: [.init(at: V2(half(a) + 1, 0.1), r: 0.1, low: 0, high: 4, hold: 1e9, way: 1)], wild: v > 29)
            let k = Plain(); k.kerb = 1.6
            // Caught by a kerb.
            run("\(a) \(Int(v)) m/s, sideways into a kerb", [Put(kind: a, at: V2(), heading: 0, speed: 0.1, side: v)], k, apart: false)
            // One that has been hit already and slides over a kerb stays on the ground.
            run("\(a) \(Int(v)) m/s, crushed, sideways over a kerb", [Put(kind: a, at: V2(), heading: 0, speed: 0.1, side: v)], k, apart: false, hurt: true)
            run("\(a) \(Int(v)) m/s, sideways over a kerb into a car", [Put(kind: a, at: V2(), heading: 0, speed: 0.1, side: v), Put(kind: "estate", at: V2(0, wide(a) + wide("estate") + 1.5), heading: 0, speed: 0)], k)
        } }
        for v in speeds {
            run("three in a row, \(Int(v)) m/s", [Put(kind: "sedan", at: V2(), heading: 0, speed: v), Put(kind: "estate", at: V2(5.4, 0.2), heading: 0.1, speed: 0), Put(kind: "hatch", at: V2(10.3, -0.2), heading: 0, speed: 0)])
            run("three, one from the side, \(Int(v)) m/s", [Put(kind: "sedan", at: V2(), heading: 0, speed: v), Put(kind: "estate", at: V2(4.2, 0.2), heading: .pi / 2, speed: 0), Put(kind: "taxi", at: V2(6.6, 0), heading: .pi / 2 + 0.1, speed: 0)])
        }
        // Begun in each other: they may drift apart, or stay so, but never jump.
        for b in ["hatch", "estate", "van", "bus"] { for d in [0.1, 0.4, 0.8, 1.5, 3] as [Float] { for v in [0, 2, 5, 13] as [Float] { for h in [0, 0.4, 1.57] as [Float] {
            run("in each other by \(d) m, \(b), \(Int(v)) m/s, \(h)", [Put(kind: "sedan", at: V2(), heading: 0, speed: v), Put(kind: b, at: V2((h > 1 ? half("sedan") + wide(b) : half("sedan") + half(b)) - d, 0.15), heading: h, speed: 0)], apart: false)
        } } } }
        print("\(runs) hits, \(bad) not as they should be"); exit(bad == 0 ? 0 : 1)
    }
}
