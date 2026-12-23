import AVFoundation
import CoreGraphics
import Foundation
import ImageIO
import Metal
import simd

// One crash, in the real city:  smash PACK CITY METALLIB OUT W H at=x,y turn=degrees mph=35 [view=cabin|chase|bonnet] [eye=x,y,z aim=x,y,z fov=45] [every=1] [first=0] [for=seconds] [ease=1] [stills=t,t,t] [still=1]
@main struct Smashing {
    typealias V3 = SIMD3<Float>
    static func main() throws {
        let a = CommandLine.arguments
        var o: [String: String] = [:]
        for p in a.dropFirst(7) { let k = p.split(separator: "=", maxSplits: 1).map(String.init); o[k[0]] = k[1] }
        func list(_ k: String) -> [Float]? { o[k].map { $0.split(separator: ",").map { Float($0)! } } }
        func num(_ k: String, _ d: Float) -> Float { o[k].flatMap { Float($0) } ?? d }
        let device = MTLCreateSystemDefaultDevice()!
        let renderer = try Renderer(device: device, library: device.makeLibrary(URL: URL(fileURLWithPath: a[3])), pack: URL(fileURLWithPath: a[1]), output: .bgra8Unorm)
        let folder = URL(fileURLWithPath: a[2])
        let (city, front) = try renderer.openCity(folder); renderer.street = front
        renderer.city = city
        let stage = o["sound"] != nil ? SoundStage(folder: URL(fileURLWithPath: "build/sound"), offline: true) : nil      // sound=FILE.wav: what the game plays, picture by picture
        let roam = try Roam(renderer: renderer, city: city, folder: folder, sound: stage)
        let tape = AVAudioPCMBuffer(pcmFormat: AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 2)!, frameCapacity: 735)!
        let reel = try stage.map { _ in try AVAudioFile(forWriting: URL(fileURLWithPath: o["sound"]!), settings: [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: 44100, AVNumberOfChannelsKey: 2, AVLinearPCMBitDepthKey: 16]) }
        func listen(_ keep: Bool) throws { if let stage { try stage.render(into: tape, frames: 735); if keep { try reel!.write(from: tape) } } }
        let w = Int(a[5])!, h = Int(a[6])!, at = list("at")!, turn = num("turn", 0) * .pi / 180, v = num("mph", 35) * 0.44704, long = num("for", 5), every = Int(num("every", 1)), run = num("run", 1.2)
        roam.aspect = Float(w) / Float(h)
        roam.rig.view = o["view"] == "cabin" ? .cabin : o["view"] == "bonnet" ? .bonnet : .chase
        roam.begin()
        let ahead = SIMD2(sin(turn), cos(turn)), start = SIMD2(at[0], at[1]) - ahead * v * run
        roam.travel(to: start)
        var effort = Effort(); if let n = o["wrecks"].flatMap(Int.init) { effort.wrecks = n; city.wrecks = min(n, Means.wrecks) }
        let dt: Float = 1 / 60, slow = num("slow", 1), from2 = num("slowfrom", 0)
        func hold(_ go: Bool) { roam.car.put(V3(start.x, start.y, roam.ground.height(start)), yaw: turn, on: roam.ground); if go { roam.car.launch(V3(ahead.x, ahead.y, 0) * v) } }
        for _ in 0..<700 { hold(false); roam.update(dt); if city.ready { break }; usleep(4000); RunLoop.main.run(until: Date()) }
        for _ in 0..<150 { hold(false); roam.update(dt); try listen(false); RunLoop.main.run(until: Date()) }              // everything settles, the panes get wet
        roam.traffic.clear(round: SIMD2(at[0], at[1]), within: 45)
        var other: Traffic.Auto?
        // cars=kind,x,y,degrees[,mph];...   put on the street, headings as the player's turn
        for q in (o["cars"] ?? "").split(separator: ";") {
            let f = q.split(separator: ",").map(String.init), h = Float.pi / 2 - Float(f[3])! * .pi / 180
            defer { other = other ?? roam.traffic.autos.last }
            roam.traffic.put(Traffic.Kind(rawValue: f[0])!, at: SIMD2(Float(f[1])!, Float(f[2])!), heading: h, speed: f.count > 4 ? Float(f[4])! * 0.44704 : 0)
        }
        for _ in 0..<Int(num("wait", 40)) where o["cars"] != nil { hold(false); roam.update(dt); usleep(20000); RunLoop.main.run(until: Date()) }
        roam.black = 0
        hold(true)
        func memory(_ when: String) { print("MEMORY \(when): on the chip \(device.currentAllocatedSize / 1_000_000) MB, whole program \(Means.held / 1_000_000) MB; own \(((roam.bent?.bytes ?? 0) + (roam.bay?.bytes ?? 0)) / 100_000) and others \((roam.pileup?.bytes ?? 0) / 100_000) tenths of a MB") }
        memory("before")
        // weigh=1: what the driver itself says a cut, a bent car and giving it all back come to, one kind after the other
        if o["weigh"] != nil {
            let shapes = Bones.Shape.traffic(try Data(contentsOf: folder.appendingPathComponent("frames.json")))
            func now() -> Int { device.currentAllocatedSize }
            func kb(_ n: Int) -> String { String(format: "%5.2f", Double(n) / 1e6) }
            for _ in 0..<150 { autoreleasepool { roam.update(dt); usleep(10000); RunLoop.main.run(until: Date()) } }; roam.traffic.clear(round: .zero, within: 1e5); roam.pileup!.close()
            for k in Traffic.Kind.allCases.map(\.rawValue) {
                guard let r = city.things[k], let s = shapes[k] else { print("WEIGH", k, "none"); continue }
                var c: Bent.Cut?, one: Bent?, two: Bent?, said = 0; let bones = Bones(s, rate: Bones.rate), a = now()
                autoreleasepool { c = Bent.Cut(r, s, own: false) }; let b = now()
                autoreleasepool { one = Bent(r, bones, library: renderer.library, folder: folder, cut: c!) }; let d = now()
                autoreleasepool { two = Bent(r, bones, library: renderer.library, folder: folder, cut: c!); said = c!.bytes + one!.bytes }; let e = now()
                autoreleasepool { one = nil; two = nil; c!.leave(r); c = nil }
                print("WEIGH", k, "ready", kb(b - a), "first car", kb(d - a), "(said \(kb(said)))", "each more", kb(e - d), "left over", kb(now() - a))
            }
            autoreleasepool { _ = 0 }
            let a = now(), r = city.things[Roam.me]!; var m: Bent?; autoreleasepool { m = Bent(r, .halden, library: renderer.library, folder: folder) }; print("WEIGH another of the player's without its bay", kb(now() - a), "said", kb(m!.bytes)); return
        }
        // story=N: one car, never mended, crashed N times in the story among traffic; after each it has to get away by itself or be helped
        if let many = o["story"].flatMap(Int.init) {
            var g = 11 as UInt64; func r(_ a: Float, _ b: Float) -> Float { g ^= g << 13; g ^= g >> 7; g ^= g << 17; return a + (b - a) * Float(g >> 40) / Float(1 << 24) }
            func pull() -> Float {                                              // full throttle for five seconds on the same open road
                roam.traffic.clear(round: start, within: 1000); roam.travel(to: start)
                for _ in 0..<120 { roam.update(dt) }
                roam.traffic.clear(round: start, within: 1000)
                roam.hands = .init(throttle: 1); var top: Float = 0
                for _ in 0..<300 { roam.update(dt); top = max(top, abs(roam.car.speed)) }
                roam.hands = .init(); return top
            }
            roam.own = true
            let new = pull(), plain = roam.keep()!
            var bad = 0, dark = 0, longest: Float = 0, hard = 0
            for n in 0..<many {
                roam.travel(to: start); roam.traffic.clear(round: start, within: 1000)
                for _ in 0..<120 { roam.update(dt) }
                for _ in 0..<Int(r(1, 6)) { roam.traffic.put(Traffic.Kind.allCases[Int(r(0, 9.99))], at: start + SIMD2(r(-9, 9), r(-9, 9)), heading: r(-3.1, 3.1), speed: r(0, 1) < 0.4 ? 0 : r(3, 22)) }
                let y = r(-3.1, 3.1); roam.car.put(V3(start.x, start.y, roam.ground.height(start)), yaw: y, on: roam.ground)
                let ver = roam.wreck!.metal.version
                roam.car.launch(V3(sin(y), cos(y), 0) * r(6, 28)); roam.hands = .init()
                for _ in 0..<150 { roam.update(dt) }
                if roam.wreck!.metal.version != ver { hard += 1 }
                let p = SIMD2(roam.car.position.x, roam.car.position.y), was = roam.rescues; var t: Float = 0, away: Float = 0
                while t < 60, away < 12, roam.rescues == was {                  // somebody who tries both ways, steering
                    let on = t.truncatingRemainder(dividingBy: 6) < 3, turn: Float = Int(t / 12) % 2 == 0 ? 0.6 : -0.6
                    roam.hands = .init(steer: on ? turn : -turn, throttle: on ? 0.8 : 0, brake: on ? 0 : 0.8)
                    roam.update(dt); t += dt; away = simd_distance(p, SIMD2(roam.car.position.x, roam.car.position.y))
                }
                roam.hands = .init(); longest = max(longest, t)
                if roam.rescues > was { dark += 1 } else if away < 12 { bad += 1; print("BAD", n, "away", away, "at", roam.car.position) }
                if max(roam.wreck!.harm.lamps[0], roam.wreck!.harm.lamps[1]) < 0.5 { bad += 1; print("BAD", n, "no headlamp") }
                RunLoop.main.run(until: Date())
            }
            let old = pull(), keys = { (d: Data) in (try! JSONSerialization.jsonObject(with: d) as! [String: Any]).keys.sorted() }
            print("STORY \(many) crashes on one car, \(hard) of them bent it: \(bad) bad, helped \(dark) times, longest \(longest) s; five seconds of throttle: new \(new) m/s, wreck \(old) m/s; headlamps \(roam.wreck!.harm.lamps[0]) \(roam.wreck!.harm.lamps[1]); save same fields \(keys(plain) == keys(roam.keep()!)) \(plain.count) and \(roam.keep()!.count) bytes")
            roam.mend(); for _ in 0..<5 { roam.update(dt) }
            let h = roam.wreck!.harm
            print("MENDED untouched \(roam.wreck!.untouched) lamps \(h.lamps) cracks \(h.cracks) steam \(roam.wreck!.steam); throttle \(pull()) m/s")
            return
        }
        // many=N: random pile-ups without pictures
        if let many = o["many"].flatMap(Int.init) {
            var g = 7 as UInt64; func r(_ a: Float, _ b: Float) -> Float { g ^= g << 13; g ^= g >> 7; g ^= g << 17; return a + (b - a) * Float(g >> 40) / Float(1 << 24) }
            var bad = 0, slow: [Double] = [], bent = 0, wrecks = 0, awake = 0, deepest: Float = 0, off: Float = 0, most = 0, turned = 0
            for n in 0..<many {
                roam.traffic.clear(round: start, within: 1000)
                for _ in 0..<Int(r(1, 6)) {
                    let k = Traffic.Kind.allCases[Int(r(0, 9.99))]
                    roam.traffic.put(k, at: SIMD2(at[0], at[1]) + SIMD2(r(-9, 9), r(-9, 9)), heading: r(-3.1, 3.1), speed: r(0, 1) < 0.4 ? 0 : r(3, 22))
                }
                roam.car.metal!.mend(); hold(true); roam.car.launch(V3(ahead.x, ahead.y, 0) * r(0, 30))
                var worst = 0.0, note = ""
                for _ in 0..<480 {
                    let c0 = CFAbsoluteTimeGetCurrent(); roam.update(dt); worst = max(worst, CFAbsoluteTimeGetCurrent() - c0)
                    most = max(most, roam.pileup!.guests.values.filter { $0.metal.awake }.count)
                    for a in roam.traffic.autos {
                        let p = a.body.columns.3, z = roam.ground.height(SIMD2(p.x, p.y))
                        if !(abs(p.x) < 1e5 && abs(p.y) < 1e5 && p.z > z - 1.5 && p.z < z + 4) { note = "gone \(a.kind) \(a.state) \(p) ground \(z)" }
                        if a.state != .folding { off = max(off, abs(p.z - z)) }
                    }
                }
                for q in roam.pileup!.guests.values where q.hurt { bent += 1; if q.auto.wrecked { wrecks += 1 }; if q.metal.awake { awake += 1 }; if !q.metal.fine { note = "not fine" }; if q.auto.body.columns.2.z < 0.75 { turned += 1 } }
                for (i, a) in roam.traffic.autos.enumerated() { for b in roam.traffic.autos[(i + 1)...] { if a.going == .zero, b.going == .zero, let t = Solid.touch(roam.traffic.solid(a), roam.traffic.solid(b)) { deepest = max(deepest, t.depth) } } }
                if roam.pileup!.moving { print("AWAKE", n, "own at", roam.car.position, "up", roam.car.metal!.awake, "others", roam.pileup!.guests.values.filter { $0.metal.awake }.map { "\($0.auto.kind) v \(simd_length($0.metal.velocity)) w \(simd_length($0.metal.turning)) at \($0.metal.place)" }) }
                if !note.isEmpty { bad += 1; print("BAD", n, note) }
                slow.append(worst * 1000)
                RunLoop.main.run(until: Date())
            }
            slow.sort()
            print("MANY \(many): \(bad) bad; \(bent) bent, \(wrecks) wrecked, \(turned) turned over, still folding after 8 s \(awake), at most \(most) at once; boxes at rest at most \(deepest) m in each other; off the ground at most \(off) m; longest update of a crash: middle \(slow[slow.count / 2]) ms, 95 of 100 under \(slow[slow.count * 95 / 100]) ms, longest \(slow.last!) ms")
            return
        }
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
        d.usage = [.renderTarget, .shaderRead]; d.storageMode = .shared
        let target = device.makeTexture(descriptor: d)!
        try FileManager.default.createDirectory(atPath: a[4], withIntermediateDirectories: true)
        var t: Float = 0, k = 0, n = 0, cost = 0.0, gpu = 0.0, stills = list("stills"), hit: Float = -1
        roam.onCrash = { print(String(format: "  t %.2f", t), $0) }
        let old = roam.car.onImpact
        roam.car.onImpact = { s, p in if hit < 0 { hit = t }; print(String(format: "  t %.2f blow %.1f m/s at %.1f %.1f", t, s, p.x, p.y)); old?(s, p) }
        // car=1: eye and aim are in the car's own space (its nose is -y)
        func place(_ p: V3) -> V3 { guard o["car"] != nil else { return p }; let q = (o["car"] == "2" ? other!.body : roam.car.matrix) * V4(p, 1)     // car=2: of the first of cars=
           ; return V3(q.x, q.y, q.z) }
        while t < long {
            if o["sound"] != nil, let e = list("eye"), let q = list("aim") {                    // the microphone is where the camera is
                let go = simd_smoothstep(num("first", 0), long, t), e2 = list("eye2") ?? e, eye = place(V3(e[0], e[1], e[2]) * (1 - go) + V3(e2[0], e2[1], e2[2]) * go), g = (o["car"] != nil ? place(V3(q[0], q[1], q[2])) : o["follow"] != nil ? roam.car.position + V3(q[0], q[1], q[2]) : V3(q[0], q[1], q[2])) - eye
                roam.ears = (eye, atan2(g.x, g.y))
            }
            var hands = Roam.Hands()
            let back = num("back", 999), stop = num("halt", 999)
            hands.throttle = hit < 0 && v > 0 ? 0.45 : o["away"] != nil && t > num("away", 9) && t < num("away", 9) + num("awayfor", 3) ? 0.8 : 0; hands.handbrake = hit >= 0 && (t < min(back, num("away", 999)) || t > min(stop, num("away", 999) + num("awayfor", 3))) ? 1 : 0; hands.brake = t > back && t < stop ? num("push", 0.5) : 0; hands.steer = t > back ? num("steer", 0) : 0
            if let f = o["foot"].flatMap(Float.init), hit >= 0 { hands.handbrake = roam.car.speed < 0.5 ? 1 : 0; hands.brake = roam.car.speed < 0.5 ? 0 : f; hands.steer = num("steer", 0) }      // braked by a foot that does not lock the wheels
            roam.hands = hands
            if let h = list("hush"), let stage { stage.hush(t >= h[0] && t < h[0] + h[2] ? h[1] : 0) }                // hush=AT,HOW MUCH,HOW LONG: somebody speaks
            let c0 = CFAbsoluteTimeGetCurrent()
            let step = t >= from2 ? dt / slow : dt
            roam.update(step)
            cost = max(cost, CFAbsoluteTimeGetCurrent() - c0)
            if o["times"] != nil, CFAbsoluteTimeGetCurrent() - c0 > 0.0006 { print(String(format: "TIME update %.2f at %.2f", (CFAbsoluteTimeGetCurrent() - c0) * 1000, t)) }
            try listen(t >= num("first", 0))
            t += step; k += 1
            if o["memory"] != nil, k % 15 == 0 { memory(String(format: "%.2f", t)) }
            let draw: Bool
            if let s = stills, !s.isEmpty { draw = t >= s[0]; if draw { stills!.removeFirst() } } else { draw = stills == nil && k % every == 0 && t >= num("first", 0) }
            // even an unwanted picture is drawn small now and then, so that the rain on the panes is right
            if draw || (o["eye"] == nil || o["cars"] != nil) && k % 2 == 0 {
                renderer.slots.wait()
                let c = renderer.queue.makeCommandBuffer()!
                var shot = roam.shot()
                if let e = list("eye"), let q = list("aim") {
                    let go = simd_smoothstep(num("first", 0), long, t), e2 = list("eye2") ?? e, eye = place(V3(e[0], e[1], e[2]) * (1 - go) + V3(e2[0], e2[1], e2[2]) * go), to = o["car"] != nil ? place(V3(q[0], q[1], q[2])) : o["follow"] != nil ? roam.car.position + V3(q[0], q[1], q[2]) : V3(q[0], q[1], q[2]), g = to - eye
                    shot.eye = eye; shot.yaw = atan2(g.x, g.y); shot.pitch = atan2(g.z, simd_length(SIMD2(g.x, g.y))); shot.roll = 0; shot.fov = num("fov", 45)
                    roam.city.inCar = false
                }
                renderer.draw(shot, effort: effort, to: target, commands: c)
                c.commit(); c.waitUntilCompleted()
                if let e = c.error { print("GPU error:", e) }
                gpu = max(gpu, (c.gpuEndTime - c.gpuStartTime) * 1000)
                if draw { save(target, w, h, "\(a[4])/\(String(format: "%04d", n)).png"); n += 1 }
            }
            RunLoop.main.run(until: Date())
        }
        for g in roam.pileup?.guests.values.sorted(by: { $0.auto.id < $1.auto.id }) ?? [] where g.hurt {
            print("GUEST", g.auto.kind, g.auto.state, "wrecked", g.auto.wrecked, "at", g.auto.at, "cut", g.auto.cut, "fine", g.metal.fine, "bent", g.bent != nil, "points", g.bent?.room.vertices ?? 0, "lamps", g.wreck.harm.lamps.map { String(format: "%.0f", $0) }.joined(), "cracks", g.wreck.harm.cracks.map { String(format: "%.1f", $0.w) })
        }
        memory("after"); if o["memory"] != nil {
return
        }; print("PILE", (roam.pileup?.bytes ?? 0) / 1_000_000, "MB")
        // wait=S: the street goes on for a while; how many get past, how many are stuck
        if let wait = o["wait"].flatMap(Float.init) {
            var past = Set<Int>(), near: [Int: Float] = [:], k = 0, touch = 0; let here = SIMD2(roam.car.position.x, roam.car.position.y); roam.traffic.most = 14
            while Float(k) * dt < wait {
                roam.hands = Roam.Hands(handbrake: 1); roam.update(dt); k += 1
                for a in roam.traffic.autos where a.state == .driving { let d = simd_distance(a.at, here); if d < 22 { near[a.id] = min(near[a.id] ?? 99, d) } else if near[a.id] != nil { past.insert(a.id) }
                    if a.speed > 0.5 { for b in roam.traffic.autos where b !== a && b.state != .driving { if Solid.touch(roam.traffic.solid(a), roam.traffic.solid(b)) != nil { touch += 1 } }
                        for q in roam.traffic.litter where Solid.meet(a.at, a.ahead, a.half, q.at, q.along, q.half) { touch += 1 } } }
                if k % 30 == 0 { RunLoop.main.run(until: Date()) }
            }
            print("WAIT \(wait) s: came within 22 m \(near.count), got past \(past.count), stuck there now over 30 s \(roam.traffic.autos.filter { $0.state == .driving && $0.held > 30 && simd_distance($0.at, here) < 60 }.count), pictures in which one drove through something \(touch); on the street \(roam.traffic.autos.count), litter \(roam.traffic.litter.count)")
        }
        print(roam.wreck!.told, "steam", roam.wreck!.steam, city.rain.steam, "gear", roam.car.gear, "speed", roam.car.speed)
        // cost=1: the same picture forty times with the car as it is now, and with its new mesh and shaders left out
        if o["cost"] != nil {
            var ms: [[Double]] = [[], [], [], [], []]                       // as it is, drawn as new, written anew for every picture; in turn, so that the chip's clock is the same for all
            for k in 0..<600 {
                roam.plain = k % 5 == 1 || k % 5 == 3; roam.plainOthers = k % 5 == 1 || k % 5 == 4; for b in [roam.bent, roam.bay] + (roam.pileup?.guests.values.map(\.bent) ?? []) { b?.busy = k % 5 == 2; b?.held = k % 5 != 2 }
                roam.update(1 / 600)
                renderer.slots.wait()
                let c = renderer.queue.makeCommandBuffer()!
                var shot = roam.shot()
                if let e = list("eye"), let q = list("aim") { let eye = place(V3(e[0], e[1], e[2])), g = o["car"] != nil ? place(V3(q[0], q[1], q[2])) - eye : (o["follow"] != nil ? roam.car.position : V3()) + V3(q[0], q[1], q[2]) - eye; shot.eye = eye; shot.yaw = atan2(g.x, g.y); shot.pitch = atan2(g.z, simd_length(SIMD2(g.x, g.y))); shot.roll = 0; shot.fov = num("fov", 45); roam.city.inCar = false }
                renderer.draw(shot, effort: effort, to: target, commands: c)
                c.commit(); c.waitUntilCompleted()
                if k > 30 { ms[k % 5].append((c.gpuEndTime - c.gpuStartTime) * 1000) }
            }
            roam.plain = false; roam.plainOthers = false; for b in [roam.bent, roam.bay] + (roam.pileup?.guests.values.map(\.bent) ?? []) { b?.busy = false; b?.held = false }
            let r = ms.map { $0.sorted()[$0.count / 2] }
            print(String(format: "ALONE only others bent %+.2f ms, only ours bent %+.2f ms", r[3] - r[1], r[4] - r[1])); print("BENT", ((roam.bent?.bytes ?? 0) + (roam.bay?.bytes ?? 0)) / 1_000_000, "MB", roam.bent?.room.vertices ?? 0, "points"); print(String(format: "COST %dx%d  whole picture, middle of 110: as new %.2f ms, bent %.2f ms (%+.2f), while it folds %.2f ms (%+.2f)", w, h, r[1], r[0], r[0] - r[1], r[2], r[2] - r[1]))
        }
        let m = roam.car.metal!
        if o["joints"] != nil, let b = roam.wreck?.harm.joints {
            let z = m.bones, nx = z.columns
            for k in 0..<3 { for i in [0, 1, nx - 2, nx - 1] { print("JOINT", k, i, (0..<6).map { j in let q = (j * 3 + k) * nx + i; return String(format: "%.2f,%.2f>%.2f,%.2f,%.2f", z.at[q].x, z.at[q].y, b[q].x, b[q].y, b[q].z) }.joined(separator: "  ")) } }
        }
        print(String(format: "%d pictures; car at %.2f %.2f, awake %d; longest update %.2f ms, picture %.1f ms; peak %.0f g; lamps", n, roam.car.position.x, roam.car.position.y, m.awake ? 1 : 0, cost * 1000, gpu, m.peak / 9.81), roam.wreck!.harm.lamps.map { String(format: "%.1f", $0) }.joined(separator: " "))
    }
    static func save(_ t: MTLTexture, _ w: Int, _ h: Int, _ path: String) {
        var px = [UInt8](repeating: 0, count: w * h * 4)
        t.getBytes(&px, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
        let c = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue)!
        let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, "public.png" as CFString, 1, nil)!
        CGImageDestinationAddImage(d, c.makeImage()!, nil)
        CGImageDestinationFinalize(d)
    }
}
