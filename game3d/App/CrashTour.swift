import SwiftUI
import simd

/// "-crashTour FOLDER": the car is crashed in the real game, by the game's own steps, and photographed from inside and outside at the blow and after.
/// Then whether it still goes, whether the story can always go on, whether a whole car comes back, and whether the save knows nothing of it.
extension Tour {
    func runCrash() async {
        stage.enterCity()
        for _ in 0..<1200 where stage.city == nil { try? await Task.sleep(for: .milliseconds(50)) }
        guard let c = stage.city else { print("no city"); exit(1) }
        let r = c.roam, gpu = game.renderer.device
        var bad = 0, slowest = 0.0, news: [String] = []
        r.onCrash = { news.append("\($0)") }
        func check(_ what: String, _ ok: Bool) { print(ok ? "  ok   " : "  BAD  ", what); if !ok { bad += 1 } }
        func tick() async {
            let a = CACurrentMediaTime(); c.update(1 / 60, Thumbs(), game.settings); let took = CACurrentMediaTime() - a; slowest = max(slowest, took)
            try? await Task.sleep(for: .seconds(max(0.001, 1 / 60 - took)))
        }
        // At the pace of life: what is prepared beside the picture needs the time it has in the game.
        func pass(_ s: Double) async { for _ in 0..<Int(s * 60) { await tick() } }
        func snap(_ n: String) async { await photo(n, CityScreen(stage: stage, game: game, city: c, story: r.own)) }
        /// Both views of the same moment. A picture moves the city on by nothing: the crash stands still for it.
        func both(_ n: String) async {
            let was = r.rig.view
            for (v, name) in [(Rig.View.cabin, "inside"), (.chase, "outside")] where !(r.own && v == .chase) { r.rig.view = v; r.rig.reset(); await tick(); await snap("\(n) \(name)") }
            r.rig.view = was; r.rig.reset()
        }
        func crash(_ n: String, at p: SIMD2<Float>, turn: Float, mph: Float, run: Float = 1.1, cars: [(Traffic.Kind, SIMD2<Float>, Float, Float)] = []) async {
            let a = turn * .pi / 180, way = SIMD2(sin(a), cos(a)), v = mph * 0.44704, from = p - way * v * run
            news = []; slowest = 0
            r.travel(to: from)
            for _ in 0..<900 { await tick(); if r.black < 0.03 { break }; try? await Task.sleep(for: .milliseconds(10)) }
            r.traffic.clear(round: p, within: 45)
            for (k, q, h, s) in cars { r.traffic.put(k, at: q, heading: .pi / 2 - h * .pi / 180, speed: s * 0.44704) }
            r.car.put(SIMD3(from.x, from.y, r.ground.height(from)), yaw: a, on: r.ground)
            r.car.launch(SIMD3(way.x, way.y, 0) * v)
            let before = r.wreck!.metal.version
            // Nothing waits here: a car that turns up at the last moment has to fold like any other.
            for _ in 0..<150 { await tick(); if r.wreck!.metal.version != before || r.wreck!.metal.awake { break } }
            await pass(0.12); await both("\(n) blow")
            await pass(3.5); await both("\(n) after")
            print(n, "news:", news.joined(separator: ", ")); print(String(format: "  slowest step %.1f ms", slowest * 1000), "graphics", gpu.currentAllocatedSize / 1_000_000, "MB, others' metal", (r.pileup?.bytes ?? 0) / 1_000_000, "MB")
            check("it bent", !r.wreck!.untouched); check("so did the other", cars.isEmpty || r.pileup!.guests.values.contains { $0.hurt && ($0.bent != nil || Means.wrecks == 0) }); check("the numbers are sound", r.wreck!.metal.fine && r.car.position.x.isFinite)
        }
        func keys() -> [String] { (r.keep().flatMap { try? JSONSerialization.jsonObject(with: $0) as? [String: Any] })?.keys.sorted() ?? [] }
        let fields = keys()

        await crash("car", at: SIMD2(41.4, 62), turn: -31, mph: 36, cars: [(.sedan, SIMD2(41.4, 62), 59, 0)])
        c.recover()
        await pass(3); await both("whole again")
        check("whole again from the pause page", r.wreck!.untouched && r.wreck!.harm.lamps.allSatisfy { $0 == 1 } && r.wreck!.steam == 0)
        await crash("lamp", at: SIMD2(-48.5, -4.35), turn: 90, mph: 32)
        await crash("many", at: SIMD2(41.4, 62), turn: -31, mph: 60, run: 0.5, cars: [(.coupe, SIMD2(41.4, 62), -31, 15), (.police, SIMD2(38.6, 67), 60, 0), (.estate, SIMD2(34, 75), 149, 40), (.bus, SIMD2(46, 65), -90, 30)])
        check("no more bent than this device may have", (r.pileup?.guests.values.filter { $0.bent != nil }.count ?? 0) <= max(2, Means.wrecks))
        check("the save knows nothing of it", keys() == fields)

        // The story: a whole car at its beginning, one lamp that lasts, and always a way on.
        r.own = true
        check("the story begins with a whole car", r.wreck!.untouched)
        await crash("story", at: SIMD2(41.4, 62), turn: -31, mph: 45, cars: [(.sedan, SIMD2(41.4, 62), 59, 0), (.taxi, SIMD2(38, 66), 100, 0)])
        check("a headlamp burns", max(r.wreck!.harm.lamps[0], r.wreck!.harm.lamps[1]) > 0.5)
        var t = 0, from = r.car.position, helped = r.rescues
        c.hud.drive.pose(steer: 0, throttle: 0.8)
        while t < 60 * 25, simd_distance(from, r.car.position) < 15, r.rescues == helped { await tick(); t += 1 }
        c.hud.drive.pose(steer: 0, throttle: 0)
        print("  foot down:", t / 60, "s, gone", simd_distance(from, r.car.position), "m, helped", r.rescues - helped)
        check("the story can go on", simd_distance(from, r.car.position) >= 15 || r.rescues > helped)
        await pass(3); await snap("story goes on")
        from = r.car.position; helped = r.rescues; t = 0
        c.hud.drive.pose(steer: 0, throttle: 0.6)
        while t < 60 * 12, simd_distance(from, r.car.position) < 25 { await tick(); t += 1 }
        c.hud.drive.pose(steer: 0, throttle: 0)
        check("and it drives", simd_distance(from, r.car.position) >= 25 || r.rescues > helped)
        print(bad == 0 ? "crash tour: all well" : "crash tour: \(bad) BAD", Means.words)
        exit(bad == 0 ? 0 : 1)
    }
}
