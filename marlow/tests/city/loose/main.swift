import Foundation
import simd

// Every loose thing in the city struck once and kicked once, with one dice for
// both engines: tools/parity-city.sh compares it with tests/city/loose.cpp.
enum PackFault: Error { case damaged(String) }
struct CityFile { struct Loose { var kind: String, at: SIMD3<Float>, yaw: Float } }
var dice = Dice(1984)
extension Float { static func random(in r: ClosedRange<Float>) -> Float { dice.roll(r.lowerBound, r.upperBound) } }
extension Bool { static func random() -> Bool { dice.roll() < 0.5 } }
struct Row: Decodable { var kind: String, at: [Float], yaw: Float }
struct File: Decodable { var loose: [Row] }

let args = CommandLine.arguments, data = try Data(contentsOf: URL(fileURLWithPath: args[1]).appendingPathComponent("city.json"))
let ground = try CityGround(folder: URL(fileURLWithPath: args[2]), plan: try JSONDecoder().decode(CityPlan.self, from: data))
let everything = Loose(try JSONDecoder().decode(File.self, from: data).loose.map { .init(kind: $0.kind, at: SIMD3($0.at[0], $0.at[1], $0.at[2]), yaw: $0.yaw) })
var heard = 0
everything.onKnock = { _, _, _ in heard += 1 }
setvbuf(stdout, nil, _IOFBF, 1 << 16)
for f in 0..<900 {
    if f % 5 == 0, f / 5 < everything.things.count { let i = f / 5, a = Float(i) * 0.7; everything.struck(i, now: SIMD3(sin(a), cos(a), 0) * (2 + Float(i % 9)), blow: 1) }
    if f % 7 == 0, f / 7 < everything.things.count { everything.kicked(f / 7, SIMD2(1.2, 0.4)) }
    everything.step(1 / 60, on: ground, eye: SIMD2())
    if f % 30 == 29 { for (i, t) in everything.things.enumerated() where t.calm > 0 || t.moving {
        let s = t.solid, m = t.matrix.columns.3
        print("\(f) \(i) \(t.kind) \(t.moving) \(heard) " + [t.middle.x, t.middle.y, t.middle.z, t.turn.vector.x, t.turn.vector.y, t.turn.vector.z, t.turn.vector.w, s.yaw, s.at.z, m.x, m.y, m.z].map { String(format: "%.4f", $0) }.joined(separator: " "))
    } }
}
