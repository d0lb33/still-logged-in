import Metal
import SwiftUI
import simd

/// "-storyTour FOLDER -beat walk": from the street into the Marlow and out again by hand, ten times, looking for jumps, leaks and getting stuck.
extension Tour {
    /// "-beat rooms": what each room takes in memory against its size on disk.
    func runRooms() {
        let r = game.renderer, all = r.shelf.folder.appendingPathComponent("rooms")
        for n in game.pack.rooms.keys.sorted() where game.pack.rooms[n]?.baked == nil {
            let disk = ((try? FileManager.default.contentsOfDirectory(at: all.appendingPathComponent(n), includingPropertiesForKeys: [.fileSizeKey])) ?? []).reduce(0) { $0 + ((try? $1.resourceValues(forKeys: [.fileSizeKey]).fileSize) ?? 0) }
            let a = r.device.currentAllocatedSize, h = Means.held
            guard let room = try? r.open(n) else { continue }
            let b = r.device.currentAllocatedSize, g = Means.held
            room.thinOut()
            print(n, "disk", disk / 1_000_000, "graphics", (b - a) / 1_000_000, "held", (g - h) / 1_000_000, "thinned", (Means.held - g) / 1_000_000)
        }
        exit(0)
    }
    /// How long the graphics take over a picture, in thousandths of a second. All three ways in turn, so that whatever else this Mac is doing falls on each alike.
    /// Everything; without the street's light; the rooms without the street.
    private func cost(_ s: Shot, _ r: Renderer) async -> [Double] {
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: 1704, height: 786, mipmapped: false)
        d.usage = [.renderTarget, .shaderRead, .shaderWrite]; d.storageMode = .private
        let t = r.device.makeTexture(descriptor: d)!, there = r.city, spills = r.rooms.map(\.spill)
        var e = Effort(); e.scale = 1
        var took = [[Double]](repeating: [], count: 3)
        for k in 0..<180 {
            var s = s
            if k % 3 > 0 { for q in r.rooms { q.spill = Spill() } }
            if k % 3 > 1 { r.city = nil; s.street = nil }
            while r.slots.wait(timeout: .now()) != .success { try? await Task.sleep(for: .milliseconds(2)) }
            let c = r.queue.makeCommandBuffer()!
            r.draw(s, effort: e, to: t, commands: c) { _ in }
            c.commit()
            r.city = there; for (q, x) in zip(r.rooms, spills) { q.spill = x }
            await withCheckedContinuation { q in DispatchQueue.global().async { c.waitUntilCompleted(); q.resume() } }
            if k > 29 { took[k % 3].append((c.gpuEndTime - c.gpuStartTime) * 1000) }
        }
        return took.map { $0.sorted()[$0.count / 4] }
    }
    func runWalk() async {
        let gpu = game.renderer.device
        func mb() -> Int { gpu.currentAllocatedSize / 1_000_000 }
        print("title", mb(), "MB, held", Means.held / 1_000_000, Means.words)
        stage.enterCity()
        while stage.city == nil { try? await Task.sleep(for: .milliseconds(50)) }
        guard let r = stage.city?.roam else { exit(1) }
        r.own = UserDefaults.standard.bool(forKey: "own")
        r.stand(SIMD2(1.2, -9), facing: 0)
        var last: Shot?, biggest: Float = 0, turn: Float = 0, slowest = 0.0, frames = 0, blinks = 0, had = Set<String>()
        let dark = UserDefaults.standard.bool(forKey: "dark")
        func shot() -> Shot { stage.shot! }
        func tick(_ t: Thumbs = Thumbs()) async {
            let a = CACurrentMediaTime()
            if dark, let g = stage.slice?.game, !g.store.state.flags.contains("power.off") { g.store.send(.flag("power.off")) }
            stage.advance(1 / 30, t)
            let took = CACurrentMediaTime() - a; slowest = max(slowest, took); frames += 1
            if took > 0.025 { print("  ~ a step of", Int(took * 1000), "ms, frame", frames, stage.act, stage.slice == nil ? "no slice" : "slice") }
            let s = shot(), act = stage.act
            if let l = last { let d = simd_distance(l.eye, s.eye); if d > biggest { biggest = d }; turn = max(turn, abs(remainder(s.yaw - l.yaw, 2 * .pi))) ; if d > 0.35 { print("  ! jump", d, l.eye, s.eye, act) } }
            last = s
            let now = Set(stage.game!.renderer.rooms.map(\.name))
            if s.eye.y > -8, had.contains("lobby"), !now.contains("lobby") { blinks += 1; print("  ! the lobby is gone at", s.eye) }
            had = now
            if stage.game!.isStreet || stage.act == .city, s.street == nil { print("  ! no street at", s.eye) }
            await Task.yield()
            if frames % 4 == 0 { try? await Task.sleep(for: .milliseconds(3)) }
        }
        func pass(_ x: Double) async { for _ in 0..<Int(x * 30) { await tick() } }
        func screen() -> AnyView {
            guard let g = stage.game else { return AnyView(EmptyView()) }
            if stage.act == .city, let c = stage.city { return AnyView(ZStack { CityScreen(stage: stage, game: g, city: c); if let s = stage.slice { SliceView(slice: s, city: true) } }) }
            return stage.slice.map { AnyView(SliceRooms(slice: $0, hud: g.hud)) } ?? AnyView(EmptyView())
        }
        func snap(_ n: String) async { game = stage.game!; let a = game.aspect; await photo(n, screen()); game.aspect = a }
        func time(_ n: String) async {
            let r = stage.game!.renderer, s = stage.shot!
            let c = await cost(s, r)
            print(String(format: "graphics, %@: %.2f ms; without the street's light %.2f; the rooms alone %.2f", n, c[0], c[1], c[2]))
        }
        func here() -> (SIMD2<Float>, Float) { stage.act == .city ? (r.at, r.yaw) : (SIMD2(stage.game!.at.x, stage.game!.at.y), stage.game!.yaw) }
        func walk(_ p: SIMD2<Float>, near: Float = 0.3, most: Double = 16) async -> Bool {
            for _ in 0..<Int(most * 30) {
                let (at, yaw) = here(), d = p - at
                if simd_length(d) < near { return true }
                let b = remainder(atan2(d.x, d.y) - yaw, 2 * .pi)
                var t = Thumbs(); t.look.x = simd_clamp(b, -0.1, 0.1); t.walk = SIMD2(0, abs(b) < 0.7 ? 1 : 0)
                await tick(t)
            }
            print("  ! could not walk to", p, "stands at", here().0, stage.act, stage.game!.room); return false
        }
        func turnTo(_ y: Float) async { for _ in 0..<60 { let b = remainder(y - here().1, 2 * .pi); if abs(b) < 0.02 { break }; var t = Thumbs(); t.look.x = simd_clamp(b, -0.1, 0.1); await tick(t) } }
        for _ in 0..<900 where !stage.doorway.walkable(Entrance.all[0]) { await tick(); try? await Task.sleep(for: .milliseconds(10)) }
        await pass(3)
        print("ready:", stage.doorway.walkable(Entrance.all[0]), "street", mb(), "MB, slowest step", Int(slowest * 1000), "ms"); slowest = 0
        await snap("street"); await time("street")
        // the front is a wall everywhere but at the doors
        for x: Float in [-7, -4.5, 4.5, 7] { r.stand(SIMD2(x, -4), facing: 0); await pass(0.2); for _ in 0..<120 { var t = Thumbs(); t.walk = SIMD2(0, 1); await tick(t) }; print("  at the front, x", x, "stops at", here().0, stage.act); if stage.act == .playing { _ = await walk(SIMD2(0, -3.2)) } }
        r.stand(SIMD2(0, -7), facing: 0); await pass(1); biggest = 0; turn = 0; last = nil
        var good = 0
        let trips = max(1, UserDefaults.standard.integer(forKey: "trips") == 0 ? 10 : UserDefaults.standard.integer(forKey: "trips"))
        for k in 1...trips {
            _ = await walk(SIMD2(0, -0.35))
            guard stage.act == .playing, let g = stage.game else { print("trip", k, "! the rooms did not take over at", here()); break }
            if k == 1 { await snap("step") }
            func door() -> Leaf? { g.world.leaves.values.first { $0.use == "door.front" && $0.place == "lobby" } }
            for _ in 0..<3 where g.stands(open: "door.front", in: "lobby") < 0.5 { if let l = door() { g.use(l) }; await pass(1.6) }
            if k == 1 { if dark { await pass(3) }; await snap("doors open"); print("threshold", mb(), "MB") }
            _ = await walk(SIMD2(0, 0.75), near: 0.12); if k == 1 { await snap("threshold"); await time("threshold") }
            _ = await walk(SIMD2(0, 5)); let inside = g.room == "lobby"
            if k == 1 { await snap("lobby"); await time("lobby, looking in"); print("lobby", mb(), "MB") }
            if k == 1, dark { await pass(3); _ = await walk(SIMD2(-2.4, 3.4)); await turnTo(0); await snap("dark in"); await turnTo(-1.2); await snap("dark left"); await turnTo(1.2); await snap("dark right"); _ = await walk(SIMD2(0, 3.6)) }
            await turnTo(.pi); if k == 1 { await snap("looking back"); await time("lobby, looking out") }
            if k == 1, let l = door() { g.use(l); await pass(2); await snap("looking back, shut"); _ = await walk(SIMD2(0, 1.75)); g.use(l); await pass(1.6) }
            _ = await walk(SIMD2(0, -3.4)); let out = stage.act == .city
            if k == 1 { await pass(1); await snap("out again") }
            await turnTo(0)
            if inside && out { good += 1 }
            print("trip", k, "in", inside, "out", out, mb(), "MB")
        }
        print("walked in and out", good, "of", trips, "times; furthest the eye went in a frame", biggest, "m, turned", turn, "; slowest step", Int(slowest * 1000), "ms; blinks", blinks, "; swaps", stage.doorway.swaps)
        exit(0)
    }
}
