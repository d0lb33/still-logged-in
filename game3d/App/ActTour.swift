import SwiftUI
import simd

/// "-storyTour FOLDER -beat drive -driveTest acting": how Sam plays, on film. -view seat|outside, -stills YES: every position of his hands instead; -oldActing YES: as it was before Acting.swift.
extension Tour {
    /// A small picture that nobody sees, for whatever is only made for a picture.
    func glimpse(_ r: Roam) async {
        let v = game.renderer, q = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: 426, height: 196, mipmapped: false); q.usage = [.renderTarget, .shaderRead, .shaderWrite]; q.storageMode = .private
        while v.slots.wait(timeout: .now()) != .success { try? await Task.sleep(for: .milliseconds(2)) }
        let b = v.queue.makeCommandBuffer()!; var e = Effort(); e.scale = 1; v.draw(r.shot(), effort: e, to: v.device.makeTexture(descriptor: q)!, commands: b) { _ in }; b.commit()
        await withCheckedContinuation { q in DispatchQueue.global().async { b.waitUntilCompleted(); q.resume() } }
    }
    func runActing(_ s: Slice, _ c: CityPlay, _ tick: () async -> Void, _ steer: () -> Void, _ shoot: (String) async -> Void) async {
        let r = c.roam, d = UserDefaults.standard, outside = d.string(forKey: "view") == "outside", gardens = SIMD2<Float>(-10, 175)
        func away() -> Float { simd_distance(SIMD2(r.car.position.x, r.car.position.y), gardens) }
        func view(_ o: Bool) {
            while r.outside != o { r.look() }
            if o { r.onSet = { m in let e = m * SIMD4(0.10, -1.42, 1.36, 1), t = m * SIMD4(0.0, 0.25, 1.06, 1); return (SIMD3(e.x, e.y, e.z), SIMD3(t.x, t.y, t.z), 44) } } else { r.onSet = nil; r.rig.toward = SIMD2(1.22, -0.10) }
        }
        view(outside); setvbuf(stdout, nil, _IOLBF, 0)
        func road() { let p = SIMD2(r.car.position.x, r.car.position.y), w = SIMD2(sin(r.car.yaw), cos(r.car.yaw)); r.traffic.clear(round: p + w * 14, within: 16); steer() }
        for _ in 0..<90 { steer(); await tick() }
        if d.bool(forKey: "cost") {                                              // the work on his arms and his playing, by itself: many times over, the middle one counts
            for _ in 0..<10 { road(); await tick(); await shoot("warm") }
            guard let l = r.city.limbs, let f = r.city.beside, let lips = Lips.all else { print("nothing to measure"); exit(1) }
            let q = r.city.shelf.queue; var gpu: [Double] = [], cpu: [Double] = [], play: [Double] = [], old: [Double] = []
            func middle(_ a: [Double]) -> String { let b = a.sorted(); return String(format: "%.3f ms, 95%% %.3f", b[b.count / 2] * 1000, b[b.count * 95 / 100] * 1000) }
            for k in 0..<400 {
                let b = q.makeCommandBuffer()!; var t = CACurrentMediaTime(); l.write(b); cpu.append(CACurrentMediaTime() - t); b.commit(); await b.completed(); gpu.append(b.gpuEndTime - b.gpuStartTime)
                var x = Acting.Scene(dt: 1 / 60, now: Double(k) / 60); x.talk = Lips.Talk(id: "s.garden", zero: 0, cut: nil); x.jules = r.eye; x.car = r.car.matrix
                t = CACurrentMediaTime(); let a = lips.face(x.talk, now: x.now); f.take(a, channels: lips.channels, toward: r.eye, dt: 1 / 60); old.append(CACurrentMediaTime() - t)
                t = CACurrentMediaTime(); s.acting.step(lips.face(x.talk, now: x.now), lips.channels, f, l, x); play.append(CACurrentMediaTime() - t)
            }
            print("COST arms: GPU \(middle(gpu)); main thread \(middle(cpu)); memory \(Double(l.memory) / 1e6) MB\nCOST playing him: main thread \(middle(play)); before, his face alone \(middle(old))"); exit(0)
        }
        if d.bool(forKey: "wheel") {                                             // Jules at the wheel from several sides, light head and finished one; and what the finished one costs
            for _ in 0..<40 { road(); await tick() }; if !r.outside { view(true) }
            let looks: [(String, SIMD3<Float>, SIMD3<Float>, Float)] = [("front", SIMD3(0.62, -1.45, 1.36), SIMD3(0.36, 0.2, 1.14), 26), ("side", SIMD3(2.0, -0.55, 1.38), SIMD3(0.36, 0.2, 1.14), 26), ("two", SIMD3(0.10, -1.42, 1.36), SIMD3(0, 0.25, 1.06), 44), ("far", SIMD3(3.2, -4.6, 1.75), SIMD3(0, 0, 1.0), 48), ("behind", SIMD3(0.3, 6.2, 1.85), SIMD3(0, 0, 1.0), 60)]
            for (n, e, t, a) in looks {
                r.onSet = { m in let e = m * SIMD4(e, 1), t = m * SIMD4(t, 1); return (SIMD3(e.x, e.y, e.z), SIMD3(t.x, t.y, t.z), a) }
                for (k, far) in [("light", Float(1e6)), ("full", 72)] { Jules.wheelDots = far; for _ in 0..<20 { road(); await tick() }; await shoot("wheel \(n) \(k)") }
                let g = game.renderer, w = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: 1704, height: 786, mipmapped: false); w.usage = [.renderTarget, .shaderRead, .shaderWrite]; w.storageMode = .private
                let to = g.device.makeTexture(descriptor: w)!; var e = Effort(); e.scale = 1; var took: [[Double]] = [[], []]
                for k in 0..<160 {
                    Jules.wheelDots = k % 2 == 0 ? 1e6 : 72; while g.slots.wait(timeout: .now()) != .success { try? await Task.sleep(for: .milliseconds(2)) }
                    let c = g.queue.makeCommandBuffer()!; g.draw(r.shot(), effort: e, to: to, commands: c) { _ in }; c.commit(); await withCheckedContinuation { q in DispatchQueue.global().async { c.waitUntilCompleted(); q.resume() } }
                    if k > 29 { took[k % 2].append((c.gpuEndTime - c.gpuStartTime) * 1000) }
                }
                let m = took.map { $0.sorted()[$0.count / 2] }; print("city picture", stage.shot != nil, "heads", r.city.jules?.heads ?? -1, "triangles", r.city.jules?.face?.triangles ?? -1); print(String(format: "WHEEL %@: light %.2f ms, full %.2f ms, more %.2f", n, m[0], m[1], m[1] - m[0]))
            }
            Jules.wheelDots = 72; exit(0)
        }
        if let other = d.string(forKey: "mouths"), let one = Lips.all, let two = try? Lips(contentsOf: URL(fileURLWithPath: other)) {      // two makes of the same lips, on the same face at the same moment
            for _ in 0..<30 { road(); await tick() }; await shoot("warm"); guard let f = r.city.beside else { print("nobody there"); exit(1) }
            for id in ["s.garden", "s.gentle", "s.lookout", "s.anyway", "s.quiet", "s.early", "s.early2", "s.parked", "s.walk", "s.walk2"] {
                for shape in ["jawOpen", "mouthPucker", "mouthClose"] {
                    guard let c = one.index(shape) else { print("no", shape); continue }
                    let at = stride(from: 0.0, to: one.end(id) - 1, by: 1 / 60).max { one.pose(id, at: $0)[c] < one.pose(id, at: $1)[c] } ?? 0
                    for (n, l) in [("codex", one), ("mine", two)] { for _ in 0..<60 { f.take(l.pose(id, at: at), channels: l.channels, toward: r.eye, dt: 1 / 60) }; await shoot("\(id) \(shape) \(n)") }
                    print("MOUTH", id, shape, at, one.pose(id, at: at)[c], two.pose(id, at: at)[c])
                }
            }
            exit(0)
        }
        if d.bool(forKey: "stills") {
            for _ in 0..<60 { steer(); await tick() }
            await shoot("first")
            print("limbs:", r.city.limbs.map { "\($0.acts.keys.sorted()) \($0.memory / 1_000_000) MB" } ?? "none")
            if let l = r.city.limbs { for n in l.acts.keys { l.right = l.act(n, .right); l.left = l.act(n, .left); var p = l.points(r.city.shelf.queue).map { SIMD3<Float>($0) }; try? Data(bytes: &p, count: p.count * 16).write(to: URL(fileURLWithPath: d.string(forKey: "storyTour")!).appendingPathComponent("points \(n).bin")) } }
            for o in [false, true] { view(o); for _ in 0..<60 { steer(); await tick() }
                for n in ["lap", "talk", "high", "open", "knee", "belt", "dash", "face", "side", "umbrella", "wheel", "self"] { s.acting.held = (n, n); for _ in 0..<4 { steer(); await tick() }; await shoot("\(o ? "out" : "seat") \(n)") } }
            exit(0)
        }
        var t = 0.0; while away() > 78, t < 200 { road(); await tick(); t += 1 / 30 }
        r.mend()
        print("film from \(r.car.position), after \(t) s")
        var n = 0, asked = 0
        s.heard = { h in if h.what == .began || h.what == .ended { print("SOUND \(h.what.rawValue) \(h.id) \(Double(n) / 30)") } }
        for k in 0..<(30 * 22) {
            if k == 75, asked == 0 { asked = 1; s.remark("s.garden") }
            if k == 420 { s.remark("s.gentle") }
            road(); await tick(); if n >= d.integer(forKey: "from") { await shoot(String(format: "film%05d", n)) }; n += 1; if n == d.integer(forKey: "to") { exit(0) }
        }
        exit(0)
    }
}
