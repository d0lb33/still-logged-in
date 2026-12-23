// Somebody held up by the open front doors of the Marlow, or by the door to the stairs: the way round them that the
// native game finds (Game/World.swift), and where a walk of its feet ends. Compared by tools/parity-round.sh.
import Foundation
import simd
typealias V3 = SIMD3<Float>
typealias V4 = SIMD4<Float>
extension SIMD4 where Scalar == Float { var xyz: V3 { V3(x, y, z) } }
let folder = URL(fileURLWithPath: CommandLine.arguments[1]), world = World()
struct File: Decodable { var meta: RoomFile.Meta, nav: [RoomFile.Walk]? }
for n in ["lobby", "upstairs"] {
    let f = try! JSONDecoder().decode(File.self, from: Data(contentsOf: folder.appendingPathComponent("\(n)/room.json")))
    world.add(Place(name: n, meta: f.meta, walks: f.nav ?? [], nav: (try? Data(contentsOf: folder.appendingPathComponent("\(n)/nav.bin"))) ?? Data()))
}
do {                                    // the street has a file of its own kind, with the same fields in it
    let d = folder.appendingPathComponent("street"), f = try! JSONDecoder().decode(File.self, from: Data(contentsOf: d.appendingPathComponent("place.json")))
    world.add(Place(name: "street", meta: f.meta, walks: f.nav ?? [], nav: try! Data(contentsOf: d.appendingPathComponent("nav.bin"))))
}
world.near = ["lobby", "upstairs", "street"]
for n in ["front1.l", "front1.r", "stair"] { world.leaf("lobby", n)!.amount = 1 }
func out(_ v: V3) -> String { String(format: "%.3f %.3f", v.x, v.y) }
for (k, (x0, y0)) in [(Float(-1.6), Float(-0.5)), (4.9, 4.7)].enumerated() {
    for i in 0..<17 { for j in 0..<14 { for a in 0..<8 { for more in [false, true] {
        let p = V3(x0 + Float(i) * 0.2, y0 + Float(j) * 0.2, 0.16), w = Float(a) * .pi / 4 + 0.1, way = V3(sin(w), cos(w), 0)
        guard let f = world.floor(p), f.clear >= World.radius else { continue }
        let r = world.round(V3(p.x, p.y, f.z), way, wide: more)
        print(k, i, j, a, more ? 1 : 0, r.map { "\($0.points.count) through \(out($0.through)) " + $0.points.map(out).joined(separator: ", ") } ?? "none")
    } } } }
}
