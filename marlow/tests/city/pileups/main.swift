import Foundation
import Metal
import simd

// The crash tour with the native Roam and no app round it: what tests/city/pileups.cpp does and prints.   PACK CITY METALLIB
@main struct Pileups {
    static func main() throws {
        let a = CommandLine.arguments, device = MTLCreateSystemDefaultDevice()!
        let renderer = try Renderer(device: device, library: device.makeLibrary(URL: URL(fileURLWithPath: a[3])), pack: URL(fileURLWithPath: a[1]), output: .bgra8Unorm)
        let folder = URL(fileURLWithPath: a[2])
        let (city, front) = try renderer.openCity(folder); renderer.street = front; renderer.city = city
        let r = try Roam(renderer: renderer, city: city, folder: folder)
        var hands = Roam.Hands(), slowest = 0.0, all = 0.0, steps = 0
        func tick() {
            r.hands = hands
            let t = CFAbsoluteTimeGetCurrent(); r.update(1 / 60); let took = (CFAbsoluteTimeGetCurrent() - t) * 1000
            slowest = max(slowest, took); all += took; steps += 1
            RunLoop.main.run(until: Date()); usleep(1000)
        }
        func pass(_ s: Float) { for _ in 0..<Int(s * 60) { tick() } }
        func here() -> SIMD2<Float> { SIMD2(r.car.position.x, r.car.position.y) }
        func crash(_ n: String, at p: SIMD2<Float>, turn: Float, mph: Float, run: Float = 1.1, cars: [(Traffic.Kind, SIMD2<Float>, Float, Float)] = []) {
            let q = turn * .pi / 180, way = SIMD2(sin(q), cos(q)), v = mph * 0.44704, from = p - way * v * run
            r.travel(to: from); pass(0.5)
            for _ in 0..<400 where !city.ready { r.update(0.0001); usleep(4000); RunLoop.main.run(until: Date()) }
            r.traffic.clear(round: p, within: 45)
            for (k, q, h, s) in cars { r.traffic.put(k, at: q, heading: .pi / 2 - h * .pi / 180, speed: s * 0.44704) }
            r.car.put(SIMD3(from.x, from.y, r.ground.height(from)), yaw: q, on: r.ground)
            r.car.launch(SIMD3(way.x, way.y, 0) * v)
            let before = r.wreck!.metal.version; slowest = 0; all = 0; steps = 0
            for _ in 0..<150 { tick(); if r.wreck!.metal.version != before || r.wreck!.metal.awake { break } }
            pass(3.6)
            let w = r.wreck!, s = w.metal.shorter, l = w.harm.lamps
            print(n, String(format: "ends at %.1f %.1f, shorter %.2f %.2f, steam %.2f,", here().x, here().y, s.x, s.y, w.steam), "lamps", (0..<10).map { l[$0] > 0.5 ? "1" : "0" }.joined(), "others hurt", r.pileup!.guests.values.filter(\.hurt).count, "cut", r.traffic.autos.filter { $0.cut != .zero }.map { String(format: "%@ %.2f %.2f%@", "\($0.kind)", $0.cut.x, $0.cut.y, $0.wrecked ? " wrecked" : "") }.sorted().joined(separator: ", "), "down", r.posts!.downs.filter { $0.value.loose }.map { "\($0.key)" }.sorted().joined(separator: " "), String(format: "step %.2f slowest %.2f", all / Double(max(1, steps)), slowest))
        }
        r.travel(to: SIMD2(41.4, 55)); pass(2)
        crash("car", at: SIMD2(41.4, 62), turn: -31, mph: 36, cars: [(.sedan, SIMD2(41.4, 62), 59, 0)])
        r.mend(); r.travel(to: here()); pass(3)
        crash("lamp", at: SIMD2(-48.5, -4.35), turn: 90, mph: 32)
        crash("many", at: SIMD2(41.4, 62), turn: -31, mph: 60, run: 0.5, cars: [(.coupe, SIMD2(41.4, 62), -31, 15), (.police, SIMD2(38.6, 67), 60, 0), (.estate, SIMD2(34, 75), 149, 40), (.bus, SIMD2(46, 65), -90, 30)])
        r.own = true
        crash("story", at: SIMD2(41.4, 62), turn: -31, mph: 45, cars: [(.sedan, SIMD2(41.4, 62), 59, 0), (.taxi, SIMD2(38, 66), 100, 0)])
        let from = here(), helped = r.rescues
        var t = 0
        hands.throttle = 0.8
        while t < 60 * 25, simd_distance(from, here()) < 15, r.rescues == helped { tick(); t += 1 }
        print(String(format: "foot down %.1f s, gone %.1f m, helped %d", Float(t) / 60, simd_distance(from, here()), r.rescues - helped))
    }
}
