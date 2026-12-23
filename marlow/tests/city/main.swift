import Foundation
import simd

// The native car with the thumbs of tests/parity/car.cpp: tools/parity-city.sh
// runs both and compares the paths line by line.
enum PackFault: Error { case damaged(String) }
typealias F2 = SIMD2<Float>
typealias F3 = SIMD3<Float>

final class Made: Ground {
    let kind: Int, reach: Float = 3
    init(_ k: Int) { kind = k }
    func height(_ p: F2) -> Float {
        if kind == 1 { return 4 * sin(p.y * 0.03) + 0.05 * p.x }
        if kind == 2 { let k = p.y - 20 * (p.y / 20).rounded(.down); return k > 14 ? 0.16 : 0 }
        return 0
    }
    func normal(_ p: F2) -> F3 { kind == 1 ? simd_normalize(F3(-0.05, -0.12 * cos(p.y * 0.03), 1)) : F3(0, 0, 1) }
    func surface(_ p: F2) -> Surface { kind == 2 && height(p) > 0 ? .slab : .tar }
    func clear(_ p: F2) -> (distance: Float, away: F2) {
        guard kind == 3 else { return (reach, F2()) }
        let d = 12 - p.x
        return d >= reach ? (reach, F2()) : (max(0, d), F2(-1, 0))
    }
}

func thumbs(_ t: Float) -> Car.Controls {
    var c = Car.Controls()
    let k = t.truncatingRemainder(dividingBy: 15)
    c.throttle = k < 7 ? 0.9 : k > 8.5 && k < 11 ? 0.5 : 0
    c.brake = k > 11.5 && k < 14.6 ? 0.8 : 0
    c.handbrake = k > 10.2 && k < 10.7 ? 1 : 0
    c.steer = 0.55 * sin(t * 0.7)
    return c
}

let args = CommandLine.arguments
// A start this much to the side shows how far the native car strays from itself.
let nudge = args.count > 2 ? Float(args[2])! : 0
setvbuf(stdout, nil, _IOFBF, 1 << 16)
func row(_ n: String, _ t: Float, _ c: Car, _ r: Rig) {
    let p = c.position, v = [t, p.x, p.y, p.z, c.yaw, c.speed, c.rpm, Float(c.gear), c.slide, c.steering, r.eye.x, r.eye.y, r.eye.z, r.yaw, r.pitch, r.fov]
    print(n + " " + v.map { String(format: "%.5f", $0) }.joined(separator: " "))
}
for (k, n) in ["flat", "hill", "kerb", "wall"].enumerated() {
    let g = Made(k), car = Car(), rig = Rig()
    car.put(F3(nudge, 0, 0), yaw: 0, on: g)
    rig.view = Rig.View(rawValue: k % 3)!
    rig.reset()
    for i in 0..<3600 {
        let t = Float(i) / 60
        car.controls = thumbs(t)
        if k == 3 { car.controls.steer = t < 3 ? 0.35 : 0.1 * sin(t); car.controls.handbrake = 0 }
        // Over kerb after kerb a hair's breadth grows without end, so somebody holds the lane.
        if k == 2 { car.controls.steer = max(-1, min(1, 0.3 * sin(t * 0.7) - 2 * car.yaw - 0.1 * car.position.x)); car.controls.handbrake = 0 }
        car.step(1.0 / 60, on: g); rig.step(1.0 / 60, car, on: g)
        if i % 30 == 29 { row(n, t, car, rig) }
    }
}
// Into the wall with bones: the car folds, the belt holds, the eye flies on.
for v in [Float(6), 13, 24] {
    let g = Made(3), car = Car(), rig = Rig(), metal = Crush(.halden), smash = Smash()
    smash.cars = [metal]; car.metal = metal; car.smash = smash
    car.put(F3(nudge, 0, 0), yaw: 1.4, on: g)
    rig.view = .cabin; rig.reset()
    car.launch(F3(sin(1.4), cos(1.4), 0) * v)
    for i in 0..<240 {
        car.controls = .init(steer: 0, throttle: 0.5, brake: 0, handbrake: 0)
        car.step(1.0 / 60, on: g); rig.step(1.0 / 60, car, on: g)
        if i % 3 == 2 { row("crash", Float(i) / 60, car, rig) }
    }
}
// Something heavy across the road, and something light.
do {
    let g = Made(0), car = Car(), rig = Rig()
    var m = [Car.Mover(at: F3(0.5, 40, 0), yaw: 1.2, half: F3(0.9, 2.3, 0.7), mass: 1250), Car.Mover(at: F3(0.4, 20, 0), yaw: 0, half: F3(0.19, 0.19, 0.355), mass: 5)]
    car.put(F3(0, 0, 0), yaw: 0, on: g)
    for i in 0..<600 {
        car.controls = .init(steer: i > 420 ? 0.4 : 0, throttle: i < 300 ? 0.8 : 0, brake: i > 420 ? 1 : 0)
        car.step(1.0 / 60, on: g, movers: &m); rig.step(1.0 / 60, car, on: g)
        for k in m.indices { m[k].velocity *= 0.98; m[k].velocity.z = 0; m[k].spin *= 0.97 }
        if i % 15 == 14 { row("push", Float(i) / 60, car, rig); print("other", m[0].at.x, m[0].at.y, m[0].yaw, m[0].struck) }
    }
}
// Looking about while driving: a finger that drags, one that lies still, something worth seeing, every view.
do {
    let folder = URL(fileURLWithPath: args[1]), plan = try! JSONDecoder().decode(CityPlan.self, from: Data(contentsOf: folder.appendingPathComponent("city.json")))
    let g = try! CityGround(folder: folder, plan: plan)
    let way = plan.edges.filter { $0.road == "hill" }.flatMap(\.points)
    for n in 0..<24 {
        let car = Car(), rig = Rig(), a = way[2 + n * (way.count - 6) / 24], b = way[4 + n * (way.count - 6) / 24]
        car.put(a + F3(nudge, 0, 0), yaw: atan2(b.x - a.x, b.y - a.y) + Float(n % 5) * 0.5, on: g)
        rig.view = Rig.View(rawValue: n % 4 == 1 ? 1 : n % 4 == 3 ? 2 : 0)!; rig.tall = n % 3 == 1; rig.steady = n % 6 == 5
        for i in 0..<1200 {
            let t = Float(i) / 60
            car.controls = .init(steer: 0.5 * sin(t * 0.9 + Float(n)), throttle: t < 8 ? 0.45 : 0, brake: t > 9 ? 0.6 : 0)
            rig.held = t > 3 && t < 7
            if t > 3, t < 4.5 { rig.drag(F2(0.02 * sin(Float(n)), 0.004)) }
            rig.toward = t > 10 && t < 15 ? F2(1.2 * cos(Float(n)), 0.1) : nil
            if n % 7 == 2, i == 960 { rig.kick(4) }
            car.step(1.0 / 60, on: g); rig.step(1.0 / 60, car, on: g)
            if i % 6 == 5 { row("look", t, car, rig) }
        }
    }
}
// Round the real streets: the same driver looks at the same points.
do {
    let folder = URL(fileURLWithPath: args[1]), plan = try! JSONDecoder().decode(CityPlan.self, from: Data(contentsOf: folder.appendingPathComponent("city.json")))
    let g = try! CityGround(folder: folder, plan: plan), car = Car(), rig = Rig()
    let way = plan.roads["hill"]!.line.count > 9 ? plan.edges.filter { $0.road == "hill" }.flatMap(\.points) : []
    car.put(way[2], yaw: atan2(way[4].x - way[2].x, way[4].y - way[2].y), on: g)
    var k = 3
    for i in 0..<3600 {
        let p = car.position
        while k < way.count - 1, simd_distance(F2(way[k].x, way[k].y), F2(p.x, p.y)) < 7 + car.speed * 0.4 { k += 1 }
        var off = atan2(way[k].x - p.x, way[k].y - p.y) - car.yaw
        off -= 2 * .pi * ((off + .pi) / (2 * .pi)).rounded(.down)
        let top = max(3, 11 - abs(off) * 12)
        car.controls = .init(steer: max(-1, min(1, off * 2)), throttle: car.speed < top ? 0.7 : 0, brake: car.speed > top + 2 ? 0.5 : 0)
        car.step(1.0 / 60, on: g); rig.step(1.0 / 60, car, on: g)
        if i % 30 == 29 { row("city", Float(i) / 60, car, rig) }
    }
}
