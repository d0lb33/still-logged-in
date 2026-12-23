import Foundation
import simd

// The native traffic with a scripted player: tools/parity-city.sh runs this and
// tests/city/traffic.cpp with one seed and compares the evening line by line.
enum PackFault: Error { case damaged(String) }
let args = CommandLine.arguments, pack = URL(fileURLWithPath: args[1]), seconds = Int(args[2])!, seed = UInt64(args[3])!
let plan = try JSONDecoder().decode(CityPlan.self, from: Data(contentsOf: pack.appendingPathComponent("city.json")))
// Our terrain also has the theatre's posts and the street's furniture in it: both sides stand on that one.
let ground = try CityGround(folder: URL(fileURLWithPath: args[4]), plan: plan)
let t = Traffic(plan, on: ground, seed: seed), names = plan.roads.keys.sorted()
setvbuf(stdout, nil, _IOFBF, 1 << 16)
func put(_ s: String, _ v: [Float]) { print(s + " " + v.map { String(format: "%.4f", $0) }.joined(separator: " ")) }
for w in t.roads.ways {
    let a = t.roads.spot[w.first], b = t.roads.spot[w.first + w.count - 1], m = t.roads.spot[w.first + w.count / 2]
    put("way \(w.id) \(w.turn.rawValue) \(names.firstIndex(of: w.road)!) \(w.node) \(w.traffic) \(w.count) \(w.next.count) \(w.over.count) \(w.cross.count)", [w.length, w.time, w.off, a.x, a.y, a.z, a.w, m.x, m.y, m.z, m.w, b.x, b.y, b.z, b.w, w.tight > 1e6 ? 0 : w.tight])
}
for l in t.paths.links { let m = t.paths.place(l.id, l.length / 2); put("link \(l.id) \(l.a) \(l.b) \(l.kind.rawValue) \(l.zebra) \(l.count)", [l.length, l.wall, m.x, m.y, m.z]) }
for s in t.stops { put("stop \(s.name.replacingOccurrences(of: " ", with: "_"))", [s.at.x, s.at.y, s.facing.x, s.facing.y]) }
for s in stride(from: 0, to: 140, by: 7) { for n in plan.nodes.indices where plan.nodes[n].signals {
    print("light \(s) \(n) " + t.roads.nodes[n].roads.map { "\(t.light(node: n, road: $0, time: Float(s)))" }.joined(separator: " ") + String(format: " %.3f", t.signals.walk(node: n, time: Float(s))))
} }
// The player drives up and down Harbour Road, leaves the car in the road, walks, and once runs into somebody.
let dt: Float = 1.0 / 60
var car = Solid(at: SIMD3(-60, -8.6, 0), yaw: -.pi / 2, half: SIMD3(0.86, 2.375, 0.72), mass: 1340)
var foot: SIMD2<Float>?, hits = 0
func eye() -> (SIMD3<Float>, SIMD3<Float>) {
    let at = foot ?? SIMD2(car.at.x, car.at.y) - SIMD2(sin(car.yaw), cos(car.yaw)) * 5
    return (SIMD3(at.x, at.y, 1.8), SIMD3(sin(car.yaw), cos(car.yaw), -0.1))
}
let first = eye()
t.settle(time: 0, eye: first.0, look: first.1, car: car, foot: nil)
for i in 0..<seconds * 60 {
    let now = Float(i) * dt, k = i / 60 % 60
    var v: Float = 0
    if k < 40 { v = 9 } else if k > 45 { foot = SIMD2(car.at.x + 0.6 * Float(k - 45), -5.2) }
    if k < 45 { foot = nil }
    if car.at.x < -230 { car.yaw = .pi / 2; car.at.y = -19.4 } else if car.at.x > 150 { car.yaw = -.pi / 2; car.at.y = -8.6 }
    car.velocity = SIMD3(sin(car.yaw) * v, 0, 0)
    // Somebody careful: no driving through what is in front, but for the one that is rammed.
    if v > 0, t.autos.contains(where: { a in let d = a.at - SIMD2(car.at.x, car.at.y), f = d.x * sin(car.yaw); return f > 0 && f < 9 && abs(d.y) < 2.4 }) { car.velocity = .zero }
    car.at += car.velocity * dt
    if k == 30, i % 60 == 0, let a = t.autos.min(by: { simd_distance($0.at, SIMD2(car.at.x, car.at.y)) < simd_distance($1.at, SIMD2(car.at.x, car.at.y)) }) {
        var s = t.solid(a); s.velocity = SIMD3(-3, 1.5, 0); s.spin = 1.2; t.pushed(s, blow: 3 * s.mass); hits += 1
    }
    let e = eye()
    t.step(dt, time: now + dt, eye: e.0, look: e.1, car: car, foot: foot)
    if i % 60 == 59 {
        for a in t.autos { put("auto \(i / 60) \(a.id) \(a.kind.rawValue) \(a.state.rawValue) \(a.lamps.rawValue) \(a.horn)", [a.at.x, a.at.y, a.z, turnOf(a.heading), a.speed, a.steer, a.paint.x, a.matrix.columns.2.x, a.matrix.columns.2.y]) }
        for w in t.walkers { put("walker \(i / 60) \(w.id) \(w.figure) \(w.state.rawValue)", [w.at.x, w.at.y, w.at.z, turnOf(w.heading), w.speed, w.walked]) }
    }
}
