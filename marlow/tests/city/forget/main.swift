import Foundation
import simd

// What the ground says round every post once that has gone. tests/city/forget.cpp does the same.   forget PACK CONTENT
enum PackFault: Error { case damaged(String) }
let folder = URL(fileURLWithPath: CommandLine.arguments[1])
let plan = try JSONDecoder().decode(CityPlan.self, from: Data(contentsOf: folder.appendingPathComponent("city.json")))
let ground = try CityGround(folder: folder, plan: plan)
struct Entry: Decodable { let at: [Float], r: Float }
let list = try JSONDecoder().decode([Entry].self, from: Data(contentsOf: folder.appendingPathComponent("uproot.json")))
for e in list {
    let p = SIMD2(e.at[0], e.at[1])
    ground.forget(p, e.r)
    DispatchQueue.global(qos: .userInitiated).sync(flags: .barrier) {}
    let until = Date().addingTimeInterval(0.03)
    while Date() < until { RunLoop.main.run(until: Date().addingTimeInterval(0.001)) }
}
RunLoop.main.run(until: Date().addingTimeInterval(1))
for (k, e) in list.enumerated() {
    let p = SIMD2(e.at[0], e.at[1])
    var line = "\(k)"
    for y in -2...2 { for x in -2...2 { line += String(format: " %.3f", ground.clear(p + SIMD2(Float(x), Float(y)) * 0.8).distance) } }
    print(line)
}
