import Foundation
import simd

// Getting in and out, Jules's eye on the way, and Sam on his own feet, among walls
// that a die has put there: tools/parity-boarding.sh compares it with tests/city/boarding.cpp.
typealias V3 = SIMD3<Float>
typealias V4 = SIMD4<Float>
extension SIMD4 where Scalar == Float { var xyz: V3 { V3(x, y, z) } }
struct Dice { var s: UInt64; init(_ n: UInt64) { s = n }
    mutating func roll() -> Float { s = (s &* 1103515245 &+ 12345) & 0x7fffffff; return Float(s >> 8) / Float(1 << 23) }
    mutating func roll(_ a: Float, _ b: Float) -> Float { a + (b - a) * roll() } }
var dice = Dice(1984), place = Dice(7)
extension Float { static func random(in r: ClosedRange<Float>) -> Float { dice.roll(r.lowerBound, r.upperBound) } }
extension Bool { static func random() -> Bool { dice.roll(0, 1) < 0.5 } }
struct Folk { var figure: Int, at: V3, yaw: Float, walked: Float, still: Float, time: Float }
final class City { var jules: Jules? = Jules() }

struct Box { var at: SIMD2<Float>, half: SIMD2<Float> }
var walls: [Box] = []
func clear(_ p: SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>) {
    var best: (Float, SIMD2<Float>) = (5, SIMD2(0, 1))
    for b in walls {
        let d = p - b.at, x = abs(d.x) - b.half.x, y = abs(d.y) - b.half.y, sx: Float = d.x < 0 ? -1 : 1, sy: Float = d.y < 0 ? -1 : 1
        var l: Float, n: SIMD2<Float>
        if x > 0, y > 0 { l = (x * x + y * y).squareRoot(); n = SIMD2(sx * x / l, sy * y / l) } else if x > y { l = max(0, x); n = SIMD2(sx, 0) } else { l = max(0, y); n = SIMD2(0, sy) }
        if l < best.0 { best = (l, n) }
    }
    return best
}
func height(_ p: SIMD2<Float>) -> Float { 0.05 * p.x + 0.02 * p.y + (p.x > 1 ? 0.12 : 0) }
func show(_ s: String, _ v: [Float]) { print(s + " " + v.map { String(format: "%.4f", $0) }.joined(separator: " ")) }
func list(_ p: V3) -> [Float] { [p.x, p.y, p.z] }
func list(_ p: Jules.Pose) -> [Float] {
    var o = list(p.bend) + (p.look.map { [$0.x, $0.y] } ?? [9, 9]) + (p.eyes.map { list($0.at) + [$0.w] } ?? [9]) + (p.knees.map(list) ?? [9]) + [p.rooted ? 1 : 0]
    for h in [p.hands.0, p.hands.1] { if let h { o += list(h.at) + list(h.fingers) + list(h.back) + [h.shut, h.w] + (h.elbow.map(list) ?? [9]) } else { o.append(9) } }
    for h in [p.steps.0, p.steps.1] { if let h { o += list(h.ankle) + [h.yaw, h.w, h.tilt] } else { o.append(9) } }
    return o
}
func turned(_ a: Float, _ lean: Float, _ p: V3) -> float4x4 {
    var m = float4x4(simd_quatf(angle: -a, axis: V3(0, 0, 1)) * simd_quatf(angle: lean, axis: V3(0, 1, 0))); m = m * float4x4(diagonal: V4(-1, -1, 1, 1)); m.columns.3 = V4(p, 1); return m
}
let aside: Float = CommandLine.arguments.count > 1 ? Float(CommandLine.arguments[1])! : 0                 // the same with him that much to one side: what a last bit can do
setvbuf(stdout, nil, _IOFBF, 1 << 16)
let dt: Float = 1 / 30
for run in 0..<60 {
    let yaw = place.roll(-3, 3), at = SIMD2(place.roll(-6, 6), place.roll(-6, 6)), car = turned(yaw, 0.03, V3(at.x, at.y, height(at)))
    walls = []
    for _ in 0..<(run % 6) { let b = Box(at: SIMD2(place.roll(-14, 14), place.roll(-14, 14)), half: SIMD2(place.roll(0.2, 2.5), place.roll(0.2, 2.5))); if simd_distance(b.at, at) > 5.5 { walls.append(b) } }
    // Jules
    let s = Seating(); var p = SIMD2(place.roll(-7, 7), place.roll(-7, 7)), front = place.roll(-3, 3), n = 0
    s.goIn(at: p, front: front)
    while s.nearing, n < 200 { _ = s.near(dt, car, at: &p, front: &front, clear: clear); n += 1; show("near \(run) \(n) \(s.nearing) \(s.on)", [p.x, p.y, front]) }
    for way in 0..<2 {
        if way == 1 { let q = s.goOut(car) { clear($0).distance }; show("out \(run) \(s.on)", q.map { [$0.x, $0.y] } ?? [9]) }
        for i in 0...20 { let b = Float(i) / 20
            show("seat \(run) \(way) \(i) \(s.into)", [s.door(b), s.opens, s.shuts, s.loose, s.held(b), s.long])
            if let q = s.body(b, car, clock: 3, height: height) { show("body", list(q.folk.at) + [q.folk.yaw] + list(q.head) + list(q.pose)) }
            if let e = s.eye(b, car, height: height, from: (V3(p.x, p.y, 1.6), front, -0.1), to: (V3(at.x, at.y, 1.2), yaw, 0.05)) { show("eye", list(e.at) + [e.yaw, e.pitch]) }
        }
        s.end()
    }
    // Sam
    let city = City(), c = Companion(city: city); c.onSound = { n, at in show("sound \(n)", list(at)) }
    c.wait(at: V3(at.x + aside + place.roll(-14, 14), at.y + place.roll(-14, 14), 0), facing: place.roll(-3, 3))
    var j = SIMD2(place.roll(-12, 12), place.roll(-12, 12)), driving = false, sat = 0, away = 0
    if run % 5 == 4 { c.follow() }
    for f in 0..<1500 {
        if f == 40 { c.goToCar() }; if f == 300 { c.getIn() }; if f == 700, run % 7 == 6 { c.getOut(leaveDoorOpen: true, thenWalkAway: false) }
        if c.state == .seated { sat += 1; if sat == 30 { if run % 2 == 0 { c.trail = [at + SIMD2(6, 0), at + SIMD2(9, 9)] }; c.getOut(leaveDoorOpen: run % 3 == 0, thenWalkAway: true) } }
        if c.state == .leaving { away += 1; if away == 60 { c.shut() } }
        if f > 280 { driving = true }
        // Jules goes to the car, with a halt on the way
        let d = at - j, l = simd_length(d); if l > 2.2, !driving, f < 80 || f > 130 { j += d / l * 1.6 * dt }
        c.step(dt, .init(car: car, jules: driving ? at : j, eye: V3(j.x, j.y, 1.6), clock: Float(f) * dt, driving: driving, clear: clear, height: height))
        if f % 5 == 0 { show("sam \(run) \(f) \(c.state.rawValue) \(c.done)", [c.at.x, c.at.y, c.yaw, c.doorOpen] + (c.folk.map { list($0.at) + [$0.walked, $0.still, $0.time] } ?? []) + (city.jules!.poses[Jules.friend].map(list) ?? [])) }
    }
}
