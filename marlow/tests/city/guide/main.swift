import Foundation
import QuartzCore
import simd

// Every way between two places, and what is said along it at a steady 11 m/s:
// tools/parity-city.sh compares it with tests/city/guide.cpp.
enum PackFault: Error { case damaged(String) }
let args = CommandLine.arguments, data = try Data(contentsOf: URL(fileURLWithPath: args[1]).appendingPathComponent("city.json"))
let streets = CityStreets(try JSONDecoder().decode(CityPlan.self, from: data)), guide = CityGuide(streets)
func f(_ v: Float) -> String { String(format: "%.2f", v) }
setvbuf(stdout, nil, _IOFBF, 1 << 16)
for a in CityPlace.all { for b in CityPlace.all where a.id != b.id { for h in [Float?.none, 0.4, 3.5] {
    guard let r = streets.route(from: a.at, heading: h, to: b.at) else { print(a.id, b.id, "none"); continue }
    print(a.id, b.id, f(h ?? -1), f(r.length), f(r.seconds), r.points.count, r.turns.map { "\($0.onto) \($0.side) \(f($0.at))" }.joined(separator: "/"), CityWords.drive(r.seconds))
} } }
var clock = 0.0
for (n, b) in CityPlace.all.enumerated() {
    let a = CityPlace.all[(n * 5 + 3) % CityPlace.all.count]
    guard a.id != b.id, let whole = streets.route(from: a.at, heading: nil, to: b.at) else { continue }
    guide.driving = n % 3 != 0; guide.miles = n % 2 == 0
    guide.head(for: b, from: a.at, heading: 0, now: clock)
    var s: Float = 0, said = ""
    while s < whole.length + 40, guide.destination != nil {
        let i = max(1, whole.along.firstIndex { $0 >= s } ?? whole.points.count - 1), p = whole.points[i - 1], d = simd_normalize(whole.points[i] - p)
        let off: Float = n % 4 == 1 && s > 90 && s < 150 ? 30 : 0                      // somebody goes astray for a while
        guide.update(p + d * min(s - whole.along[i - 1], whole.along[i] - whole.along[i - 1]) + SIMD2(d.y, -d.x) * off, heading: atan2(d.x, d.y) + (n % 5 == 2 && s < 60 ? 3 : 0), now: clock)
        let now = "\(guide.road)|\(guide.hint)|\(guide.side)|\(guide.about)"
        if now != said { said = now; print(b.id, f(s), now, f(guide.done)) }
        s += 11 / 30; clock += 1.0 / 30
    }
    print(b.id, "end", f(s), guide.destination == nil)
}
