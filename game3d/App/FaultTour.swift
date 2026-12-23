import SwiftUI
import simd

/// "-storyTour FOLDER -beat drive -driveTest f.NAME": what a player found wrong in build 12, done again the way it was done then. Each one failed there.
/// f.brake f.look f.arrive (-far METRES) f.last (-order hand, down, skip, drag, end, silent, tap, stop) f.people f.answers f.way
extension Tour {
    func runFault(_ kind: String, _ s: Slice, _ g: Game) async {
        var clock = 0.0, bad = 0, hint = "", lines: [String] = [], when: [String: Double] = [:]
        func fail(_ w: String) { bad += 1; print(String(format: "%6.1f  FAIL ", clock) + w) }
        func done() -> Never { print("RESULT \(kind) \(UserDefaults.standard.string(forKey: "order") ?? "") \(UserDefaults.standard.string(forKey: "far") ?? "") \(bad == 0 ? "PASS" : "FAIL (\(bad))")"); Slice.forget(); exit(bad == 0 ? 0 : 1) }
        s.heard = { h in if h.what == .began { lines.append(h.id); when[h.id] = clock; print(String(format: "%6.1f  ", clock) + h.id) } }
        func tick(_ t: Thumbs = Thumbs()) async {
            stage.advance(1 / 30, t); clock += 1 / 30
            await Task.yield(); await Task.yield(); await Task.yield()
            if Int(clock * 30) % 12 == 0 || (stage.city?.roam.black ?? 1) > 0.05 { try? await Task.sleep(for: .milliseconds(6)) }
            if let h = s.hint, h != hint { hint = h; print(String(format: "%6.1f    > ", clock) + h) }; if s.hint == nil { hint = "" }
        }
        func pass(_ t: Double, _ each: () -> Void = {}) async { let e = clock + t; while clock < e { each(); await tick() } }
        func until(_ t: Double, _ f: () -> Bool) async -> Bool { let e = clock + t; while clock < e { if f() { return true }; await tick() }; return f() }
        if kind == "f.door" {                                                        // the front doors from inside: with one short swipe, and with a tap from the side
            let from = clock; while g.room != "lobby" || g.hud.loading, clock - from < 60 { await tick(); try? await Task.sleep(for: .milliseconds(4)) }
            for (n, off) in [("swiped", Float(0.1)), ("swiped again", -0.25), ("tapped", 0.4)] {
                guard let l = g.world.leaves.values.filter({ $0.use == "door.front" && $0.place == "lobby" }).min(by: { $0.info.name < $1.info.name }) else { fail("no door, in \(g.room)"); break }
                for q in g.world.pair(l) { g.pose(q.place, q.info.name, 0, held: false); if n == "swiped" { q.freed = false } }
                let (a, b) = l.line, e = a + (b - a) * 0.88; g.at = SIMD3(e.x, l.info.hinge.y + 1.25, l.info.hinge.z); if n == "swiped" { print("  room \(g.room), beat \(s.s.beat)") }; g.yaw = .pi + off; g.pitch = -0.38; g.doorHand.drop(); await pass(0.3)
                let was = g.yaw; var turned: Float = 0
                let grip = a + (b - a) * 0.9 + SIMD3<Float>(0, 0, 1.1)
                for _ in 0..<60 { if let q = g.screen(grip) { if abs(q.y - 0.55) < 0.05 { break }; g.pitch -= (q.y - 0.55) * 0.2 } ; await tick() }
                print("  at \(g.at), looking \(g.yaw) \(g.pitch), the handle at \(String(describing: g.screen(grip))), leaf \(l.info.name)")
                guard let p = g.screen(grip) else { fail("\(n): the handle is not in the picture"); continue }
                if n == "tapped" { print("tapped:", g.tap(p) ?? "nothing") }
                else if g.grab(p) { for _ in 0..<12 { g.pull(SIMD2(0.004, 0.010), 1 / 30); await tick() }; g.letGo() } else { fail("\(n): no hold of it at \(p)") }
                await pass(3) { turned = max(turned, abs(Game.wrap(g.yaw - was))) }
                print("\(n): open \(l.amount), the view turned \(turned), and in the end \(abs(Game.wrap(g.yaw - was)))"); if l.amount < 0.8 { fail("\(n): it stays shut") }; if turned > 0.4 { fail("\(n): the view is thrown aside") }
            }
            done()
        }
        while stage.city == nil || s.black { await tick(); try? await Task.sleep(for: .milliseconds(10)) }
        guard let c = stage.city else { exit(1) }
        let r = c.roam, d = c.hud.drive, up = SIMD2<Float>(-86, 371)
        func put(_ p: SIMD2<Float>, _ y: Float) { r.traffic.clear(round: p, within: 40); r.car.put(SIMD3(p.x, p.y, r.ground.height(p)), yaw: y, on: r.ground) }
        func at() -> SIMD2<Float> { SIMD2(r.car.position.x, r.car.position.y) }
        func rolled(_ q: SIMD3<Float>) -> Float { let v = r.car.position - q; return simd_dot(v, r.car.forward) }
        func near(_ p: SIMD2<Float>) async { r.travel(to: p); while r.black > 0.05 { await tick() } }
        func reads(_ w: String) -> Bool { func any(_ v: UIView) -> Bool { !v.isHidden && ((v as? UILabel)?.text == w || v.subviews.contains(where: any)) }; return any(c.hud) }
        /// A stretch of the hill's road that goes up along y.
        func slope() -> (SIMD2<Float>, Float, Float) {
            var best = (SIMD2<Float>(), Float(0), Float(0))
            for e in r.plan.edges where e.lanes > 0 { for i in 1..<e.points.count { let a = SIMD2(e.points[i - 1].x, e.points[i - 1].y), b = SIMD2(e.points[i].x, e.points[i].y), l = simd_distance(a, b); guard l > 1 else { continue }
                let u = (b - a) / l, m = (a + b) / 2, k = (r.ground.height(m + u * 3) - r.ground.height(m - u * 3)) / 6; if abs(k) > abs(best.2) { best = (m, atan2(u.x, u.y) + (k > 0 ? 0 : .pi), k) } } }
            return best
        }
        /// Everything has been said, and he only wants to get out.
        func said(gone: Bool, caught: Bool = true) { s.set { $0.done = Set(Slice.Statement.allCases); $0.caught = caught; $0.rode = true; $0.gone = gone; $0.said.formUnion(["s.lookout", "s.anyway", "s.quiet"]) } }

        switch kind {
        case "f.brake":
            let (m, y, k) = slope(); print("the steepest road: \(m), \(k)")
            for (n, turn) in [("uphill", Float(0)), ("downhill", .pi)] {
                await near(m); put(m, y + turn); r.car.launch(r.car.forward * 9); d.pose(steer: 0, throttle: 0, brake: 1)
                await pass(3) { d.pose(steer: 0, throttle: 0, brake: 1) }; let q = r.car.position; var worst: Float = 0
                await pass(8) { d.pose(steer: 0, throttle: 0, brake: 1); worst = min(worst, rolled(q)) }
                print("\(n): brake held, went back \(-worst) m in 8 s, \(r.car.speed) m/s"); if worst < -0.3 { fail("\(n): the held brake became reverse") }
                await pass(0.6) { d.pose(steer: 0, throttle: 0) }; let q2 = r.car.position; await pass(3.5) { d.pose(steer: 0, throttle: 0, brake: 1) }
                print("\(n): let go and pressed again: \(rolled(q2)) m, says R \(reads("R"))"); if rolled(q2) > -0.5 { fail("\(n): no reverse when it is asked for") }; if !reads("R") { fail("\(n): reverse, and the glass does not say so") }
                put(m, y + turn); await pass(1) { d.pose(steer: 0, throttle: 0) }; r.held = true; let q3 = r.car.position; await pass(6) { d.pose(steer: 0, throttle: 0) }; await pass(4) { d.pose(steer: 0, throttle: 0, brake: 1) }
                print("\(n): held by the story: \(rolled(q3)) m"); if abs(rolled(q3)) > 0.15 { fail("\(n): the car went \(rolled(q3)) m while the story held it") }
                r.held = false; await pass(3) { d.pose(steer: 0, throttle: 0, brake: 1) }; if rolled(q3) < -0.3 { fail("\(n): reverse as soon as the story let go") }
            }
        case "f.look":
            await near(SIMD2(20, 62)); r.rig.view = .cabin; await pass(2)
            for (n, speaks) in [("silent", false), ("while somebody speaks", true)] {
                put(at(), r.car.yaw); await pass(1); r.rig.drag(SIMD2(1.15 - r.rig.look.x, -r.rig.look.y)); let x = r.rig.look.x; var least = x
                if speaks { _ = await until(40) { s.speech?.line.who == "Sam" } }
                await pass(speaks ? 6 : 20) { least = min(least, r.rig.look.x) }
                print("standing, \(n): from \(x) to \(least)"); if least < x - 0.05 { fail("standing, \(n): the view went back by itself") }
            }
            s.screen = .maya; await pass(2); r.rig.drag(SIMD2(1.15 - r.rig.look.x, 0)); await pass(8); print("phone in hand: \(r.rig.look.x)"); if r.rig.look.x < 1.1 { fail("with the phone in hand the view went back") }; s.screen = .none
            await near(SIMD2(-30, 150)); r.traffic.clear(round: at(), within: 200); r.rig.drag(SIMD2(1.15 - r.rig.look.x, 0))
            await pass(5) { d.pose(steer: 0, throttle: r.car.speed < 7 ? 0.45 : 0.1) }; print("straight on, gently: \(r.rig.look.x) at \(r.car.speed) m/s"); if r.rig.look.x < 1.05 { fail("on the move the view went back though nobody steered") }
            await near(SIMD2(-30, 150)); r.traffic.clear(round: at(), within: 200); r.car.launch(r.car.forward * 6); r.rig.drag(SIMD2(1.15 - r.rig.look.x, 0))
            var was = r.rig.look.x, fast: Float = 0, from = clock; let limit = clock + 9
            while clock < limit, r.rig.look.x > 0.1 { d.pose(steer: 0.9 * (Int(clock * 4) % 2 == 0 ? 1 : -1), throttle: 0.3); await tick(); fast = max(fast, (was - r.rig.look.x) * 30); was = r.rig.look.x }
            print("  look \(r.rig.look), speed \(r.car.speed), busy \(r.rig.busy), held \(r.rig.held), toward \(String(describing: r.rig.toward))"); print("steering: back after \(clock - from) s, at most \(fast) rad/s"); if r.rig.look.x > 0.1 { fail("steering does not bring the view back") }; if fast > 2 { fail("it snaps back: \(fast) rad/s") }; from = 0; _ = from
        case "f.arrive":
            let far = Float(UserDefaults.standard.double(forKey: "far")); said(gone: false); s.arrived(in: r); await pass(1)
            c.hud.guide.head(for: .named("lookout"), from: SIMD2(100, 349), heading: 0)
            // on the road that passes there, so far from the pin
            var p = up, y: Float = 0, off = Float.infinity
            for e in r.plan.edges where e.lanes > 0 { for i in 1..<e.points.count { let a = SIMD2(e.points[i - 1].x, e.points[i - 1].y), b = SIMD2(e.points[i].x, e.points[i].y); for k in 0..<10 { let q = a + (b - a) * Float(k) / 10, w = abs(simd_distance(q, up) - far); if w < off, r.ground.clear(q).distance > 1 { off = w; p = q; y = atan2(b.x - a.x, b.y - a.y) } } } }
            await near(p); put(p, y); print("stopped \(simd_distance(at(), up)) m from the pin, at \(at())")
            var lost: Double?, waited = 0.0; let from = clock
            while when["s.parked"] == nil, clock < from + 100 { d.pose(steer: 0, throttle: 0); await tick(); waited = clock - from
                if lost == nil, when["s.parked"] == nil, c.hud.guide.destination == nil { lost = clock - from; print("the pin has gone after \(lost!) s, and nothing has begun") }
                if far > 42, s.hint != nil, clock - from > 14 { break } }
            print("waited \(waited) s, says: \(s.hint ?? "nothing")")
            if let l = lost, l < waited - 0.5 { fail("pin and route went \(waited - l) s before anything began") }
            if far <= 42 { if waited > 12 { fail("stopped \(far) m away, and nothing for \(waited) s") } }
            else { if s.hint == nil { fail("a little too far away, and nobody says so") }; put(up, 3.05); _ = await until(20) { when["s.parked"] != nil }; if when["s.parked"] == nil { fail("nothing at the wall either") } }
            // he goes, and the player has a foot on the brake and rolls a little afterwards
            let q = r.car.position; _ = await until(200) { d.pose(steer: 0, throttle: 0, brake: 1); return r.samAt != nil }; _ = await until(60) { d.pose(steer: 0, throttle: 0, brake: 1); return s.s.gone }
            print("he is out: the car went \(rolled(q)) m"); if abs(rolled(q)) > 0.3 { fail("the car went \(rolled(q)) m during the goodbye") }
            await pass(3) { d.pose(steer: 0, throttle: 0) }; put(at() + SIMD2(sin(r.car.yaw), cos(r.car.yaw)) * -30, r.car.yaw)
            var again = false; _ = await until(90) { if s.hint == "Go on up to the lookout." { again = true }; return s.s.beat == .lookout }
            if again { fail("sent up to the lookout, where they have just been") }; if s.s.beat != .lookout { fail("the last scene does not begin") }
        case "f.last":
            let order = UserDefaults.standard.string(forKey: "order") ?? "down", far = Float(UserDefaults.standard.double(forKey: "far")); said(gone: true); put(up + SIMD2(0, far), 3.05); s.arrived(in: r); await pass(1); put(up + SIMD2(0, far), 3.05)
            if order == "hand" { s.screen = .maya }; let from = clock
            _ = await until(120) { d.pose(steer: 0, throttle: 0); return s.s.beat == .lookout && s.page == .tape && s.screen == .maya && lines.contains("j.alone") }
            print("\(order): the scene began after \(clock - from) s"); if clock - from > 14 { fail("nothing for \(clock - from) s") }
            await pass(4); var helped = s.hint; let ring = s.maya.ring
            switch order {
            case "skip": s.seek(5823.2); s.dropped(); if !s.playing { s.toggle() }                         // just after its first sound
            case "tap": s.seek(ring - 20); s.dropped(); if !s.playing { s.toggle() }
            case "end": s.seek(s.maya.length); s.dropped(); if !s.playing { s.toggle() }
            case "drag": for k in 0..<60 { s.seek(1000 + (5900 - 1000) * Double(k) / 59); await tick() }; s.dropped(); if !s.playing { s.toggle() }
            case "stop": s.seek(5823.2); s.dropped(); if !s.playing { s.toggle() }; await pass(6); if s.playing { s.toggle() }; s.screen = .none; await pass(3); s.screen = .maya; await pass(1); if !s.playing { s.toggle() }
            case "silent":
                let first = s.hint; helped = nil; _ = await until(40) { if s.tip != nil, clock > from + 25, s.hint != first { helped = s.hint }; return helped != nil }
                print("silent: \(helped ?? "nobody helps")"); if helped == nil { fail("they do nothing, and nobody helps") }; s.seek(5815); if !s.playing { s.toggle() }
            default: s.seek(5815); if !s.playing { s.toggle() }
            }
            let end = clock; let ok = await until(150) { s.s.beat == .after }; print("\(order): the end \(ok ? "" : "never ")came, \(clock - end) s, at \(s.t) of \(s.maya.length), ring at \(ring), playing \(s.playing), heard \(s.s.heard.sorted())"); if !ok { fail("it hangs") }
        case "f.people":                                                             // every picture of a drive, from outside, several of one moment too: both of them are in it
            while !r.outside { r.look() }; await pass(1); var n = 0, missing = 0, sam = 0, two = 0, at0 = 0.0
            c.hud.guide.head(for: .named("lookout"), from: c.position, heading: c.heading)
            let q = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: 426, height: 196, mipmapped: false); q.usage = [.renderTarget, .shaderRead, .shaderWrite]; q.storageMode = .private; let t = g.renderer.device.makeTexture(descriptor: q)!
            func draw() async -> Bool {
                let v = g.renderer; while v.slots.wait(timeout: .now()) != .success { try? await Task.sleep(for: .milliseconds(2)) }
                let b = v.queue.makeCommandBuffer()!; var e = Effort(); e.scale = 1; v.draw(stage.shot ?? g.shot(), effort: e, to: t, commands: b) { _ in }; b.commit()
                await withCheckedContinuation { q in DispatchQueue.global().async { b.waitUntilCompleted(); q.resume() } }
                n += 1; return r.city.jules?.atWheel == true
            }
            var many = 0; if UserDefaults.standard.bool(forKey: "front") { r.onSet = { m in let e = m * SIMD4(0.9, -2.6, 1.4, 1), t = m * SIMD4(0.1, 0.2, 1.1, 1); return (SIMD3(e.x, e.y, e.z), SIMD3(t.x, t.y, t.z), 44) } }          // near enough for the finished head
            func look(_ w: String, _ times: Int) async { for k in 0..<times { let ok = await draw(); if ok, r.city.jules?.heads != 1 { many += 1; if many < 6 { print(String(format: "%6.1f  ", clock) + "\(w), picture \(k + 1): \(r.city.jules?.heads ?? -1) heads") } }; if !ok { missing += 1; if missing < 6 { print(String(format: "%6.1f  ", clock) + "\(w), picture \(k + 1): nobody at the wheel") } }; if !r.city.bodies.contains(where: { $0.thing.hasPrefix("sam_seat") }) || r.city.beside == nil { sam += 1 } } }
            for _ in 0..<25 { await tick(); await look("warming up", 1) }; missing = 0; n = 0; sam = 0
            let end = clock + (UserDefaults.standard.object(forKey: "long") as? Double ?? 40)
            while clock < end { if clock - at0 > 0 { steerAlong(c) }; await tick(); await look("on the move", Int(clock * 30) % 60 == 0 ? 6 : 1) }; at0 = 0
            await pass(3) { d.pose(steer: 0, throttle: 0, brake: 1) }
            s.menu = true; for _ in 0..<12 { await tick(); await look("behind the pause", 1) }; s.menu = false; await tick()
            c.map = true; for _ in 0..<12 { await tick(); await look("behind the map", 1) }; c.map = false; await tick()
            s.screen = .maya; for _ in 0..<30 { await tick(); await look("the phone in the hand", 1) }; s.screen = .none
            _ = stage.stepAside(); for _ in 0..<8 { await look("the app comes back", 1) }; s.menu = false; await tick(); await look("the app is back", 2)
            print("\(n) pictures, without the driver \(missing), without Sam \(sam)"); if missing > 0 { fail("nobody at the wheel in \(missing) of \(n) pictures") }; if sam > 0 { fail("Sam missing in \(sam)") }
            // and never where they are not: in their own eyes, and out in the street
            for v in [Rig.View.cabin, .bonnet] { r.rig.view = v; r.rig.reset(); for _ in 0..<5 { await tick(); if await draw() { two += 1 } }; r.rig.view = .chase; r.rig.reset(); await tick(); if !(await draw()) { fail("back outside, and nobody at the wheel") } }
            await pass(3) { d.pose(steer: 0, throttle: 0) }; r.getOut(); for _ in 0..<120 { await tick(); let sits = await draw(), walks = r.city.folk.contains { $0.figure == Jules.figure }, h = r.city.jules?.heads ?? 0; if h > 1 || sits && h != 1 { many += 1; print("getting out: \(h) heads, at the wheel \(sits), on foot \(walks)") }; if sits, walks || r.way == .walking { two += 1 } }
            r.getIn(); for _ in 0..<240 { await tick(); let sits = await draw(), h = r.city.jules?.heads ?? 0; if h > 1 || sits && h != 1 { many += 1; print("getting in: \(h) heads, at the wheel \(sits)") } }; print("back in: \(r.way), outside \(r.outside), pictures with no head or two: \(many)"); if many > 0 { fail("not one head in \(many) pictures") }
            print("where they should not be: \(two)"); if two > 0 { fail("a second Jules in \(two) pictures") }
        case "f.help":                                                               // held fast, again and again: where the helper puts the car
            await pass((UserDefaults.standard.object(forKey: "far") as? Double) ?? 1)
            let places: [(String, SIMD2<Float>, Float)] = [("hill", SIMD2(-3.36, 320.43), -0.386), ("Station Road", SIMD2(-47.3, 13.9), 0.73), ("quay edge", SIMD2(100, -21.5), .pi), ("alley", SIMD2(11.65, 23.9), 0), ("nose between two parked cars", SIMD2(98.5, 180.5), 2.30), ("behind a parked car", SIMD2(144.9, 3.9), 0)]
            for (n, p, y) in places {
                await near(p); var spots: [SIMD2<Float>] = [], from = p, turn = y
                for k in 1...4 {
                    let h = r.rescues; var t = 0.0
                    while r.rescues == h, t < 15 { r.car.put(SIMD3(from.x, from.y, r.ground.height(from)), yaw: turn, on: r.ground); d.pose(steer: 0, throttle: 0.7); await tick(); t += 1 / 30 }
                    if r.rescues == h { fail("\(n) \(k): nobody helps"); break }
                    await pass(0.3) { d.pose(steer: 0, throttle: 0) }; while r.black > 0.05 { d.pose(steer: 0, throttle: 0); await tick() }
                    let q = at(), f = SIMD2(sin(r.car.yaw), cos(r.car.yaw)), side = SIMD2(f.y, -f.x); var free: Float = 0; while free < 12, r.ground.clear(q + f * free).distance > 1.15 { free += 0.3 }
                    var worst = ""
                    await pass(3) { d.pose(steer: 0, throttle: 0)
                        for a in r.traffic.autos { let v = a.at - q, x = simd_dot(v, side), z = simd_dot(v, f); if abs(x) < 1.9, abs(z) < 4.6 { worst = "a car in it, \(x) \(z), going \(a.speed)" } else if abs(x) < 1.7, z > 0, z < 25, simd_dot(a.ahead, f) < -0.5, a.speed > 1 { worst = "a car comes at it, \(z) m, \(a.speed) m/s" } }
                        for w in r.traffic.walkers { let v = SIMD2(w.at.x, w.at.y) - q; if abs(simd_dot(v, side)) < 1.0, abs(simd_dot(v, f)) < 2.6 { worst = "somebody under it" } } }
                    let again = spots.contains { simd_distance($0, q) < 5 }; spots.append(q)
                    print("\(n) \(k): put at \(q), \(simd_distance(q, p)) m off, facing \(r.car.yaw), free ahead \(free) m, upright \(r.car.matrix.columns.2.z) \(worst)")
                    if free < 8 { fail("\(n) \(k): only \(free) m ahead") }; if again { fail("\(n) \(k): the same place again") }; if !worst.isEmpty { fail("\(n) \(k): \(worst)") }
                    from = q; turn = r.car.yaw
                }
                let h = r.rescues, q = at(); await pass(5) { d.pose(steer: 0, throttle: 0.4) }; let gone = simd_distance(at(), q); print("\(n): and drives on \(gone) m"); if gone < 7 || r.rescues > h { fail("\(n): does not get away") }
            }
        case "f.answers":
            await near(SIMD2(20, 62)); let firsts: [(Slice.Statement, Slice.Way)] = [(.message, .press), (.right, .press), (.happy, .press), (.desk, .press)]
            for (q, w) in firsts {
                guard await until(200, { s.choices && s.asked == q }) else { fail("\(q.rawValue) is never asked"); break }
                await pass(1); s.choose(w); let n = lines.count; let back = await until(25) { s.choices && s.asked == q && lines.count > n }
                print("\(q.rawValue): pressed, the answers \(back ? "come back" : "are gone")"); if !back { fail("after Press on \(q.rawValue) the answers do not come back") }
                if q == .desk { if !s.exhibits.contains(.speakers) || !s.choices { fail("what could still be played to him cannot be played any more") } else { s.choose(.play); await pass(0.4); s.show(.speakers); if !(await until(120) { s.s.caught }) { fail("played, and nothing comes of it") } } }
                else if back { s.choose(.go); if !(await until(60) { s.asked != q }) { fail("\(q.rawValue) does not end") } }
            }
        case "f.way": await pass(1); await way(c, r, d) { await tick() } near: { await near($0) } fail: { fail($0) }
        default: print("no such test")
        }
        done()
    }
    /// Along the marked way, at a calm pace.
    func steerAlong(_ c: CityPlay, goal most: Float = 12) {
        let r = c.roam, p = SIMD2(r.car.position.x, r.car.position.y), v = r.car.speed; var goal = most, turn: Float = 0
        guard let q = c.hud.guide.route, let left = c.hud.guide.left, q.points.count > 1 else { c.hud.drive.pose(steer: 0, throttle: 0, brake: 0.6); return }
        func at(_ s: Float) -> SIMD2<Float> { var i = 1; while i < q.points.count - 1, q.along[i] < s { i += 1 }; let a = q.points[i - 1], b = q.points[i], l = max(0.01, q.along[i] - q.along[i - 1]); return a + (b - a) * simd_clamp((s - q.along[i - 1]) / l, 0, 1) }
        let done = q.length - left, ahead = 7 + abs(v) * 0.55, a = at(done + ahead), b = at(done + ahead + 3), way = simd_distance(a, b) > 0.01 ? simd_normalize(b - a) : SIMD2(sin(r.car.yaw), cos(r.car.yaw)), to = a + SIMD2(way.y, -way.x) * 2.3 - p
        turn = atan2(to.x, to.y) - r.car.yaw; turn -= 2 * .pi * (turn / (2 * .pi)).rounded()
        let far = at(done + ahead + 22) - a; var bend = atan2(far.x, far.y) - atan2(way.x, way.y); bend -= 2 * .pi * (bend / (2 * .pi)).rounded()
        goal = min(goal, 7.5 + max(0, (0.9 - abs(bend)) * 9), max(3, left * 0.5)); if abs(turn) > 0.7 { goal = min(goal, 4.5) }
        // A corner sharper than a right one: slow well before it, as anybody does. This driver went into it at 7 m/s and straight on into the house behind it.
        let slow = done + max(6, v * 2.4); for t in stride(from: done, to: slow, by: 2) { let i = at(t) - at(t - 4), o = at(t + 6) - at(t + 2); if simd_length(i) > 0.1, simd_length(o) > 0.1, simd_dot(simd_normalize(i), simd_normalize(o)) < 0.1 { goal = min(goal, 3.2) } }
        r.traffic.clear(round: p + SIMD2(sin(r.car.yaw), cos(r.car.yaw)) * (10 + v), within: 11)
        c.hud.drive.pose(steer: simd_clamp(turn * 1.7, -1, 1), throttle: goal > v ? simd_clamp((goal - v) * 0.3, 0.25, 0.6) : 0, brake: v > goal + 2 ? 0.5 : 0)
    }
    /// The way that is marked: no street and no crossing twice, not away from the hill, told in time, and nobody sent back.
    private func way(_ c: CityPlay, _ r: Roam, _ d: DriveControls, tick: () async -> Void, near: (SIMD2<Float>) async -> Void, fail: (String) -> Void) async {
        let up = CityPlace.named("lookout")!, from = c.position, g = c.hud.guide
        if g.route == nil { g.head(for: up, from: from, heading: c.heading, by: Slice.scenic) }      // the one the story has marked
        guard let q = g.route, let short = c.streets.route(from: from, heading: c.heading, to: up.at) else { fail("no way"); return }
        func at(_ s: Float) -> SIMD2<Float> { var i = 1; while i < q.points.count - 1, q.along[i] < s { i += 1 }; let l = max(0.01, q.along[i] - q.along[i - 1]); return q.points[i - 1] + (q.points[i] - q.points[i - 1]) * simd_clamp((s - q.along[i - 1]) / l, 0, 1) }
        do { let a = Date(); _ = c.streets.scenic(from: from, heading: c.heading, to: up.at, avoiding: [SIMD2(-143, 165)]); print("thought about for \(Date().timeIntervalSince(a) * 1000) ms") }; print("from \(from), heading \(c.heading)")
        print("the way: \(q.length) m, the shortest \(short.length) m; streets:", q.turns.map(\.onto), "the shortest:", short.turns.map(\.onto))
        var twice = 0, back: Float = 0, least = Float.infinity
        for a in stride(from: Float(0), to: q.length, by: 4) { let p = at(a), h = simd_distance(p, up.at); least = min(least, h); back = max(back, h - least); for b in stride(from: a + 80, to: q.length, by: 4) where simd_distance(p, at(b)) < 14 { twice += 1 } }
        print("passes \(twice) places twice, goes at most \(back) m back away from the hill"); if twice > 0 { fail("the way crosses itself") }; if back > 120 { fail("the way leads \(back) m away from the hill") }
        // driven, and what is said about it
        var said = "", soon: [Float] = [], round = 0, last = 0.0, t = 0.0; let turns = q.turns.map(\.at)
        var still = 0.0, backing = 0.0; var trail: [String] = [], blows: [String] = []; let was = r.car.onImpact; r.car.onImpact = { k, at in was?(k, at); blows.append(String(format: "%.1f s: %.1f m/s at %.1f %.1f %.1f", t, k, at.x, at.y, at.z)) }
        while let left = g.left, left > 30, t < 420 {
            if Int(t * 30) % 10 == 0 { trail.append(String(format: "%.1f s %.1f %.1f yaw %.2f v %.1f", t, r.car.position.x, r.car.position.y, r.car.yaw, r.car.speed)) }
            if UserDefaults.standard.string(forKey: "order") == "alone" { r.traffic.clear(round: c.position, within: 300) }
            if backing <= 0 { steerAlong(c) }; g.update(c.position, heading: c.heading, now: 1e9 + t); await tick(); t += 1 / 30
            if g.hint != said { said = g.hint; if said.hasSuffix("now"), let n = turns.map({ $0 - g.done }).filter({ $0 > -8 }).min() { soon.append(n) }; if said.hasPrefix("Turn round") { round += 1; print("at \(c.position): \(said)") } }
            if abs(r.car.speed) < 0.3 { still += 1 / 30 } else if backing <= 0 { still = 0 }                                  // against something: back a little, like anybody
            if still > 1.5 { backing = 3; still = 0 }
            if backing > 0 { backing -= 1 / 30; d.pose(steer: backing > 2.4 ? 0 : 0.5, throttle: 0, brake: backing > 2.4 ? 0 : 0.7) }
            if abs(r.car.speed) < 0.4 { last += 1 / 30; if last > 8 {
                let f = SIMD2(sin(r.car.yaw), cos(r.car.yaw)), n = SIMD2(f.y, -f.x), p = c.position, here = q.points.indices.dropFirst().map { simd_distance(p, CityStreets.nearest(p, q.points[$0 - 1], q.points[$0]).at) }.min() ?? 0
                print("  heading \(r.car.yaw), \(here) m beside the way, done \(g.done), next turning at \(turns.first { $0 > g.done } ?? -1), pedal \(r.hands.throttle), wheel \(r.hands.steer), speed \(r.car.speed), held \(r.held)")
                for k in 0..<12 { let a = Float(k) * .pi / 6, o = SIMD2(sin(a), cos(a)) * 2.6; let c = r.ground.clear(p + o); if c.distance < 2 { print("  solid \(c.distance) m from \(p + o), out \(c.away)") } }
                print("  hits so far:", blows.suffix(5)); print("  trail:", trail.suffix(24))
                for (w, o) in [("ahead", f * 3), ("ahead left", f * 2.6 - n * 0.9), ("ahead right", f * 2.6 + n * 0.9), ("left", -n * 1.3), ("right", n * 1.3), ("behind", -f * 3)] { print("  \(w): ground \(r.ground.height(p + o) - r.ground.height(p))") }
                fail("stuck at \(c.position)"); break } } else { last = 0 }
        }
        print("  hits: \(blows.count), helped \(r.rescues)"); print("driven in \(t) s; now, metres before the turning:", soon.map { Int($0) }, "turn round:", round); if soon.contains(where: { $0 > 14 }) { fail("now, long before the turning") }; if round > 0 { fail("sent back on a good road") }
        // off it on purpose: led on, not back
        for p in [SIMD2<Float>(100, -15), SIMD2(20, 62), SIMD2(-30, 150), SIMD2(140, 105)] { for turn in [Float(0), .pi] {
            await near(p); let w = r.car.yaw + turn; g.head(for: up, from: p, heading: w); g.update(p, heading: w, now: 2e9 + t); t += 10; g.update(p, heading: w, now: 2e9 + t); t += 10
            if g.about { fail("turn round, at \(p), facing \(w)") }
        } }
    }
}
