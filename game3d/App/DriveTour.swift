import SwiftUI
import simd

/// "-storyTour FOLDER -beat drive -driveTest KIND -seed N": the drive with Sam, really driven, over real roads to the hill, while he talks and is answered.
/// calm, wild (fast, and into other cars), stops (stop and go), out (gets out in the middle of a word, and comes back), outside (seen from behind), early (at the hill at once), all (everything). "-beat street": from the talk on the quay, and back to the car on foot first.
/// Every line's beginning and end is written down, and it fails on: two voices at once, a line broken off and not taken up again, something said by the way inside a talk, a line that had to come and did not,
/// a line where it cannot be said, words or lips that are not those of the voice, answers that go or stay when they should not, a head without a body.
/// "-play YES": what he says is answered by playing him the recording. "-snaps YES": pictures on the way.
extension Tour {
    func runDrive(_ kind: String, _ s: Slice, _ g: Game) async {
        var dice = Luck(UInt64(UserDefaults.standard.integer(forKey: "seed")) &* 7919 &+ 17)
        var halts = 0, paused2 = false, rose = false
        let shape = { (q: [Double]) in q.count == 2 ? CGSize(width: q[0], height: q[1]) : CGSize(width: 852, height: 393) }((UserDefaults.standard.string(forKey: "shape") ?? "").split(separator: "x").compactMap { Double($0) })
        let snaps = UserDefaults.standard.bool(forKey: "snaps"), play = UserDefaults.standard.bool(forKey: "play"), all = kind == "all"
        var clock = 0.0, bad: [String] = []
        func fail(_ w: String) { let l = String(format: "%6.1f  FAIL ", clock) + w; print(l); bad.append(l) }
        // MARK: who said what
        var open: String?, piece: String?, talking = false, ended: [String] = [], began = 0, cuts = 0, dropped = 0, remarks = 0, cries = 0, wanted: [String] = [], quietSince = 0.0, silences: [Double] = [], answerAt: Slice.Statement?
        let r0 = { self.stage.city?.roam }
        func cabin(_ id: String) -> Bool { ["car", "car_near"].contains(Spoken.all[id]?.where ?? "") }
        func here() -> Bool { guard let r = r0() else { return false }; return r.way == .driving && r.seated && r.samSits }
        func hill() -> Float { r0().map { r in simd_distance(r.way == .driving ? SIMD2(r.car.position.x, r.car.position.y) : r.at, SIMD2(-86, 371)) } ?? 0 }
        s.heard = { h in
            let v = r0().map { abs($0.car.speed) } ?? 0
            if h.what != .opened, h.what != .closed { print(String(format: "%6.1f  ", clock) + "\(h.what.rawValue) \(h.id) " + String(format: "%.1f  (%.0f m/s, %.0f m to go) ", h.at, v, hill()) + h.part.rawValue + (r0()?.outside == true ? ", from outside" : "")) }
            switch h.what {
            case .opened: talking = true
            case .closed: talking = false; if let p = piece { fail("\(p) was broken off and never taken up again"); piece = nil }
            case .began:
                began += 1
                if let o = open { fail("\(h.id) over \(o)") }
                open = h.id; silences.append(clock - quietSince)
                if h.part == .remark { remarks += 1; if talking { fail("\(h.id) by the way, inside a talk") } }
                if h.part == .cry { cries += 1 }
                if h.part == .none, talking { fail("\(h.id) inside a talk it has no part in") }
                if h.part == .talk { if let p = piece { if p != h.id { fail("\(p) was broken off, and then came \(h.id)") }; piece = nil } else if h.at > 0 { fail("\(h.id) begins in its middle") } }
                if cabin(h.id), !["j.find7", "j.three"].contains(h.id), !here() { fail("\(h.id) with nobody to hear it in the car") }
                switch h.id {
                case "s.stop": if v > 0.6 { fail("s.stop at \(v) m/s") }
                case "s.light": if (r0()?.lamp ?? 0) < 0.5 { fail("s.light in the dark") }
                case "s.gentle": if v < 2 { fail("s.gentle while standing") }
                case "s.lookout", "s.anyway": if hill() < 90 { fail("\(h.id) at the lookout") }
                case "s.parked", "s.walk", "j.walk", "s.walk2": if hill() > 60 { fail("\(h.id) away from the hill") }
                case "j.early", "s.early2": if hill() > 60, v > 14 { fail("\(h.id) at \(v) m/s") }
                default: break
                }
            case .ended: if open != h.id { fail("\(h.id) ends, but \(open ?? "nobody") was speaking") }; open = nil; quietSince = clock; ended.append(h.id); if let l = Spoken.all[h.id], h.at < l.spoken - 0.36 { fail("\(h.id) was called done \(l.spoken - h.at) s early") }
            case .cut: open = nil; quietSince = clock; cuts += 1; if h.part == .talk { piece = h.id }
            case .dropped: open = nil; quietSince = clock; dropped += 1; if h.part == .talk { fail("\(h.id) was given up") }
            }
        }
        s.log = { if $0.contains("(again") || $0.contains("[") || $0.contains("!") { print(String(format: "%6.1f ", clock) + $0) } }
        // MARK: a step, and what must be so after each
        var spoken = 0.0, moving = 0.0, arrived: Double?
        var samState = Companion.State.away, doubled = 0, sawOut = false
        var outOfPlace = 0.0, headless = 0, headed = false, hadChoices = false, chose = false, hint = "", mismatched = 0
        var after: Float = 0, lastAt = SIMD2<Float>(), distantAt = -99.0, goneAt = -1.0                        // how far Jules walked towards him since he was last beyond 34 m, and when that was
        let film = UserDefaults.standard.bool(forKey: "film"); var rolling = false, frames = 0          // -film YES: the way back to the car, picture by picture
        func tick(_ t: Thumbs = Thumbs()) async {
            let dt: Float = 1 / 30
            stage.advance(dt, t); clock += Double(dt)
            if rolling, Int((clock * 30).rounded()) % 2 == 0, let c = stage.city { frames += 1; await photo(String(format: "film%05d", frames), ZStack { CityScreen(stage: stage, game: g, city: c, story: true); SliceView(slice: s, city: true) }) }
            await Task.yield(); await Task.yield(); await Task.yield()
            if let h = s.hint, h != hint { hint = h; print(String(format: "%6.1f    > ", clock) + h) }
            guard let r = r0() else { return }
            if s.s.gone, goneAt < 0 { goneAt = clock }
            if s.s.gone, r.samAt.map({ simd_distance(SIMD2($0.x, $0.y), SIMD2(r.eye.x, r.eye.y)) > 34 }) ?? true { distantAt = clock; after = 0 }
            if s.s.gone, let h = r.samAt, r.way == .walking { let step = r.at - lastAt, to = SIMD2(h.x, h.y) - r.at; if simd_length(step) < 0.4 { after += simd_dot(step, to / max(0.1, simd_length(to))) } }; lastAt = r.at
            if Int(clock * 30) % 12 == 0 || r.black > 0.05 { try? await Task.sleep(for: .milliseconds(r.black > 0.05 ? 12 : 2)) }
            guard s.s.beat == .drive || s.s.beat == .lookout || s.s.beat == .street && r.passenger != nil, !s.paused else { return }
            if let p = s.speech, cabin(p.id), s.exchanging, s.now > p.began, !here() { outOfPlace += Double(dt); if outOfPlace > 0.45 { fail("\(p.id) goes on with nobody in the car"); outOfPlace = -100 } } else { outOfPlace = 0 }
            if s.speech != nil, s.s.beat == .drive, r.passenger != nil { spoken += Double(dt); if abs(r.car.speed) > 1 { moving += Double(dt) } }; if arrived == nil, hill() < 38 { arrived = clock }
            if let q = s.subtitle, let p = s.speech { if q.who != p.line.who || !p.line.words.contains(where: { $0.text == q.text }) { mismatched += 1; if mismatched == 3 { fail("the words on the screen are not \(p.id)'s: \(q.text)") } } else { mismatched = 0 } }
            if (r.city.beside != nil) != headed { headed.toggle(); print(String(format: "%6.1f    * his head is %@, he says %@", clock, headed ? "there" : "gone", s.speech.map { "\($0.id) for \(s.now - $0.began) s" } ?? "nothing")) }
            if UserDefaults.standard.double(forKey: "lateHead") == 0, let p = s.speech, p.line.who == "Sam", r.passenger != nil, r.city.beside == nil { fail("he says \(p.id) and has no head") }
            if let p = s.speech, p.line.who == "Sam", r.city.beside != nil, s.talk?.id != p.id || s.talk?.cut != nil { fail("his lips say \(s.talk?.id ?? "nothing") and his voice \(p.id)") }
            let sits = r.city.bodies.contains { $0.thing.hasPrefix("sam_seat") }, walks = r.city.folk.contains { $0.figure == Jules.friend }, body = sits || walks || r.bystander != nil
            if sits && walks { doubled += 1; if doubled == 2 { fail("he is there twice") } }
            if r.sam.state != samState { samState = r.sam.state; if samState == .gettingOut { sawOut = true }; print(String(format: "%6.1f    ~ Sam: ", clock) + samState.rawValue) }
            if (r.city.beside != nil || r.passenger != nil) && !body { headless += 1; if headless == 2 { fail(r.city.beside != nil ? "a head without a body" : "he should be there and is not") } } else { headless = 0 }
            if s.choices, r.way != .driving { fail("answers with nobody at the wheel") }
            if hadChoices, !s.choices, !chose, s.aboard { fail("the answers went away by themselves") }
            hadChoices = s.choices; if !s.choices { chose = false }
        }
        func pass(_ t: Double) async { let end = clock + t; while clock < end { await tick() } }
        func snap(_ n: String) async { guard snaps, let c = stage.city else { return }; await photo(n, ZStack { CityScreen(stage: stage, game: g, city: c, story: true); SliceView(slice: s, city: true) }, shape) }

        while stage.city == nil || s.black { await tick(); try? await Task.sleep(for: .milliseconds(10)) }
        guard let c = stage.city else { exit(1) }
        let r = c.roam
        var hits = 0; r.onCrash = { if case .hit(_, let k) = $0 { hits += 1; print(String(format: "%6.1f    * hit, %.1f m/s", clock, k)) } }
        if kind == "outside" { var n = 0; while !r.outside, n < 4 { r.look(); n += 1 }; if !r.outside { fail("there is no view from outside") } }

        if s.s.beat == .street {                                                    // "-beat street": to him, and back to the car side by side
            func on(to p: @autoclosure () -> SIMD2<Float>, near: Float, run: Bool = false) async -> Bool {
                for _ in 0..<1500 { let d = p() - r.at; if simd_length(d) < near { return true }
                    var b = atan2(d.x, d.y) - r.yaw; b -= 2 * .pi * (b / (2 * .pi)).rounded(); var t = Thumbs()
                    if rolling, let q = r.samAt { var a = atan2(q.x - r.at.x, q.y - r.at.y) - r.yaw - b; a -= 2 * .pi * (a / (2 * .pi)).rounded(); t.look.x = simd_clamp((b + simd_clamp(a, -1.5, 1.5) * 0.85) * 0.12, -0.05, 0.05); t.walk = SIMD2(sin(b), cos(b)) * (simd_distance(SIMD2(q.x, q.y), r.at) > 4 ? 0.3 : 0.55); await tick(t); continue }          // for the film: on towards the car, with an eye on him
                    t.look.x = simd_clamp(b, -0.1, 0.1); t.walk = SIMD2(0, abs(b) < 0.8 ? run ? 1 : 0.7 : 0); await tick(t) }
                return false
            }
            await pass(4); _ = await on(to: SIMD2(-9, -12), near: 0.6, run: true); if !(await on(to: SIMD2(-11.2, -22.6), near: 0.8)) { fail("could not walk to him") }
            await snap("he stands"); let talk = clock + 90; var told = false; while r.bystander != nil, clock < talk { if s.speech?.id == "j.getin", !told { told = true; await snap("before") }; await tick() }
            await snap("on his own feet"); await pass(0.5); await snap("on his own feet 2")
            if r.sam.state == .away { fail("he did not come along") }
            if dice.roll(0, 1) < 0.3 { await pass(8) }
            // "-mess side|wall|boxed|wreck|moved": what may have become of the car meanwhile. There must be a way on every time.
            let mess = UserDefaults.standard.string(forKey: "mess") ?? "", c0 = SIMD2(r.car.position.x, r.car.position.y), f = SIMD2(sin(r.car.yaw), cos(r.car.yaw)), side = SIMD2(f.y, -f.x)
            switch mess {
            case "side": r.car.tip(1.6); await pass(1.5)
            case "wall":                                                            // as close to a wall as it fits, his door towards it
                var found = false
                search: for ring in 1..<20 { for a in 0..<16 { for y in 0..<8 where !found {
                    let q = c0 + SIMD2(cos(Float(a) * .pi / 8), sin(Float(a) * .pi / 8)) * Float(ring), w = Float(y) * .pi / 4, u = SIMD2(sin(w), cos(w))
                    guard [Float(-1.6), 0, 1.6].allSatisfy({ r.ground.clear(q + u * $0).distance > 0.95 }) else { continue }
                    r.car.put(SIMD3(q.x, q.y, r.ground.height(q)), yaw: w, on: r.ground); if !r.farDoorFree { found = true; break search }
                } } }
                if !found { fail("no wall found for the test") }
            case "boxed": for s in [Float(1), -1] { r.traffic.put(.sedan, at: c0 + side * 2.0 * s, heading: atan2(f.y, f.x)) }
            case "wreck": r.car.launch(SIMD3(side.x, side.y, 0) * 18 + SIMD3(f.x, f.y, 0) * 10); await pass(4)
            case "moved": Task { @MainActor in while r.sam.state != .atDoor && r.sam.state != .gettingIn && s.s.beat == .street { try? await Task.sleep(nanoseconds: 1_000_000) }; r.car.launch(SIMD3(f.x, f.y, 0) * 7); print("    * the car rolls away") }
            default: break
            }
            if !mess.isEmpty { print(String(format: "%6.1f    * mess \(mess): upright %.2f, his door free \(r.farDoorFree), one can get in \(r.boardable)", clock, r.car.matrix.columns.2.z) + ", car at \(r.car.position), Jules at \(r.at)"); await snap("mess \(mess)") }
            rolling = film
            var n = 0, pinned = 0; func door() -> SIMD2<Float> { let q = r.car.matrix * SIMD4(1.5, 0.1, 0, 1); return SIMD2(q.x, q.y) }
            for _ in 0..<(mess.isEmpty ? 12 : 30) {
                let d = door() - r.at; if simd_length(d) < 1.2 || !mess.isEmpty && r.nearCar && r.boardable { break }
                let was = r.at, to = r.at + d / simd_length(d) * min(4, simd_length(d)); _ = await on(to: to, near: 0.8); n += 1
                pinned = simd_distance(was, r.at) < 0.5 ? pinned + 1 : 0; if pinned > 1 { print("    ! the test cannot find a way round from \(r.at) to \(door())"); r.stand(door(), facing: r.car.yaw); break }
                if snaps, let q = r.samAt { let was = r.yaw; r.stand(r.at, facing: atan2(q.x - r.at.x, q.y - r.at.y)); await tick(); await snap("together \(n)"); r.stand(r.at, facing: was) }
                print(String(format: "%6.1f    . Jules at %.1f %.1f, Sam at %.1f %.1f, ", clock, r.at.x, r.at.y, r.samAt?.x ?? 0, r.samAt?.y ?? 0) + r.sam.state.rawValue)
            }
            if film || dice.roll(0, 1) < 0.5 { let t = clock + 12; while r.sam.state != .atDoor, clock < t {
                var look = Thumbs(); if film, let q = r.samAt { var b = atan2(q.x - r.at.x, q.y - r.at.y) - r.yaw; b -= 2 * .pi * (b / (2 * .pi)).rounded(); look.look.x = simd_clamp(b * 0.15, -0.06, 0.06) }
                await tick(look) } }
            if !r.nearCar { fail("could not walk to the car"); r.stand(door(), facing: r.car.yaw) }
            r.getIn(); let t = clock + 60; var k = 0
            var stoodStill = film
            while s.s.beat == .street, clock < t { if !stoodStill, r.way == .walking { stoodStill = true; await halt() }; if film { if r.sam.state == .gettingIn { r.rig.toward = SIMD2(1.15, -0.05) }; await tick() } else if r.sam.state == .gettingIn, snaps, k < 8 { if k == 0, !r.outside { r.rig.toward = SIMD2(1.15, -0.05) }; await snap("gets in \(k)"); k += 1; await pass(0.3) } else { await tick() } }
            r.rig.toward = nil
            if s.s.beat != .drive { fail("they never drove off: \(r.sam.state.rawValue)"); exit(1) }
            if film { await pass(2); print("film: \(frames) pictures"); exit(0) }
            await snap("both in")
        }
        if kind == "pull" {                                                         // from the road over the kerb to the wall, from both sides
            for (n, p, y) in [("from the east", SIMD2<Float>(-62, 385), Float(-1.55)), ("from the west", SIMD2(-112, 382), 1.5)] where n.hasSuffix("west") == (UserDefaults.standard.integer(forKey: "seed") == 2) {
                r.car.put(SIMD3(p.x, p.y, r.ground.height(p)), yaw: y, on: r.ground); await pass(1); let from = clock; var hard: Float = 0, was = r.car.speed
                while clock - from < 30 {
                    let q = SIMD2(r.car.position.x, r.car.position.y), to = SIMD2<Float>(-86, 371) - q, l = simd_length(to), v = r.car.speed
                    var turn = atan2(to.x, to.y) - r.car.yaw; turn -= 2 * .pi * (turn / (2 * .pi)).rounded(); let goal: Float = l < 3 ? 0 : min(5, l * 0.5)
                    c.hud.drive.pose(steer: simd_clamp(turn * 1.7, -1, 1), throttle: goal > v ? 0.35 : 0, brake: goal < 0.1 ? 0.8 : v > goal + 1 ? 0.4 : 0); await tick()
                    hard = max(hard, was - r.car.speed); was = r.car.speed; if l < 3.5, abs(v) < 0.4 { break }
                }
                print("pull \(n): \(clock - from) s, at \(r.car.position), facing \(r.car.yaw), hardest jolt \(hard) m/s, there \(s.atHill), rescues \(r.rescues)"); await snap("pull \(n)")
            }
            exit(0)
        }
        if kind == "map" {                                                          // where one can walk round the lookout: # solid, + tight, . free, C the car
            for y in stride(from: Float(398), through: 352, by: -1.5) { print(String(format: "%5.0f ", y), stride(from: Float(-150), through: -50, by: 1.5).map { x in let p = SIMD2(x, y), d = r.ground.clear(p).distance; return simd_distance(p, SIMD2(-86, 371)) < 1.2 ? "C" : d < 0.05 ? "#" : d < 0.45 ? "+" : "." }.joined()) }
            print("heights", [SIMD2<Float>(-86, 371), SIMD2(-100, 384), SIMD2(-120, 384), SIMD2(-140, 384), SIMD2(-60, 384)].map { r.ground.height($0) }); exit(0)
        }
        if kind == "corner" {                                                       // stuck, and out of the car every four seconds: helped all the same. Parked by a wall on purpose: left alone
            func stay(_ t: Double, gas: Float = 0) async { let e = clock + t; while clock < e { c.hud.drive.pose(steer: 0.3, throttle: gas); await tick() } }
            func out(_ t: Double, walk: Bool) async {
                c.hud.drive.pose(steer: 0, throttle: 0); if !r.canLeave { print("cannot leave"); return }
                r.getOut(); await pass(1.6); let e = clock + t; while clock < e { var k = Thumbs(); if walk { k.walk = SIMD2(0, 0.7); k.look = SIMD2(4, 0) }; await tick(k) }
                if !r.nearCar { let q = r.car.matrix * SIMD4(1.42, 0.2, 0, 1); r.stand(SIMD2(q.x, q.y), facing: r.car.yaw) }; await pass(0.1); r.getIn(); let e2 = clock + 15; while !r.seated, clock < e2 { await tick() }
            }
            let q = SIMD2<Float>(96.634, 161.09); r.travel(to: q); while r.black > 0.05 { await tick() }
            r.traffic.clear(round: q, within: 30); r.car.put(SIMD3(q.x, q.y, r.ground.height(q)), yaw: 2.162, on: r.ground); await pass(1)
            var pushed = 0.0; let h0 = r.rescues
            for _ in 0..<8 where r.rescues == h0 { let a = clock; while clock < a + 4, r.rescues == h0 { c.hud.drive.pose(steer: 0.3, throttle: 0.8); await tick() }; pushed += clock - a; if r.rescues == h0 { await out(3, walk: false) } }
            print("stuck: gas for \(pushed) s in all, helped \(r.rescues - h0) times, now at", r.car.position); if r.rescues != h0 + 1 { fail("the stuck car was not helped once") }
            c.hud.drive.pose(steer: 0, throttle: 0)
            // beside a wall: from the kerb to the right, until a hand's breadth is left all along the car
            var spot = SIMD2<Float>(), turned: Float = 0
            for from in [SIMD2<Float>(30, 150), SIMD2(-40, 150), SIMD2(140, 150), SIMD2(60, 62), SIMD2(0, 62), SIMD2(-60, 150)] where spot == .zero {
                r.travel(to: from); while r.black > 0.05 { await tick() }
                let o = SIMD2(r.car.position.x, r.car.position.y), f = SIMD2(sin(r.car.yaw), cos(r.car.yaw)), side = SIMD2(f.y, -f.x)
                func room(_ q: SIMD2<Float>) -> Float { stride(from: Float(-2), through: 8, by: 0.5).map { r.ground.clear(q + f * $0).distance }.min()! }
                for k in stride(from: Float(0), through: 9, by: 0.05) { let q = o + side * k; if room(q) < 1.0 { break }; if room(q) < 1.2, r.ground.clear(q).distance < 1.3 { spot = q; turned = r.car.yaw; break } }
            }
            if spot == .zero { fail("no wall found to park by") }
            r.traffic.clear(round: spot, within: 30); r.car.put(SIMD3(spot.x, spot.y, r.ground.height(spot)), yaw: turned, on: r.ground); await pass(2); let p = r.car.position, h1 = r.rescues, was = r.car.yaw
            print("parked at", p, "clear", r.ground.clear(spot).distance)
            await out(30, walk: true); await stay(25); let moved = simd_distance(r.car.position, p)
            print("parked: moved \(moved) m, turned \(abs(r.car.yaw - was)), helped \(r.rescues - h1) times"); if moved > 0.3 || r.rescues != h1 { fail("the parked car was moved") }
            c.hud.drive.pose(steer: 0, throttle: 0.6); await pass(3); print("held \(r.held)", "then off: \(simd_distance(r.car.position, p)) m, helped \(r.rescues - h1)"); if r.rescues != h1 { fail("helped while driving off") }
            print(bad.isEmpty ? "RESULT corner PASS" : "RESULT corner FAIL"); exit(bad.isEmpty ? 0 : 1)
        }
        if kind == "bent" {                                                         // moved elsewhere while the metal still gives way
            for wait in [0.1, 0.5, 1, 2, 3, 4] {
                r.travel(to: SIMD2(30, 150)); while r.black > 0.05 { await tick() }
                let p = SIMD2(r.car.position.x, r.car.position.y), w = simd_normalize(SIMD2(r.car.forward.x, r.car.forward.y)); r.traffic.clear(round: p, within: 25); r.traffic.put(.bus, at: p + w * 9, heading: atan2(w.y, w.x) + 1); r.car.launch(SIMD3(w.x, w.y, 0) * 20); await pass(0.4 + wait)
                let still = r.car.metal?.awake ?? false; r.travel(to: SIMD2(-86, 371)); await pass(1)
                print("bent: \(wait) s after the blow, still giving way \(still), \(simd_distance(SIMD2(r.car.position.x, r.car.position.y), SIMD2(-86, 371))) m from where it was put"); if simd_distance(SIMD2(r.car.position.x, r.car.position.y), SIMD2(-86, 371)) > 40 { fail("it came back") }
                r.mend()
            }
            // the other ways in which a car is put somewhere, each half a second after a blow, while the metal still gives way
            for (n, move) in [("the rescue", { r.travel(to: SIMD2(r.car.position.x, r.car.position.y), facing: r.car.yaw) }), ("back on the road", { c.recover() }), ("a place on the map", { c.go(to: .named("lookout")!) }),
                              ("the start of a scene", { r.own = false; r.own = true; r.park(near: SIMD2(3, -4.5)); r.sit(cold: false) }), ("the save", { r.begin(r.keep()) })] as [(String, () -> Void)] {
                r.travel(to: SIMD2(30, 150)); while r.black > 0.05 { await tick() }
                let p = SIMD2(r.car.position.x, r.car.position.y), w = simd_normalize(SIMD2(r.car.forward.x, r.car.forward.y)); r.traffic.clear(round: p, within: 25); r.traffic.put(.bus, at: p + w * 9, heading: atan2(w.y, w.x) + 1); r.car.launch(SIMD3(w.x, w.y, 0) * 20); await pass(0.6)
                let still = r.car.metal?.awake ?? false, crash = r.car.position; move(); let put = r.car.position; await pass(3); let q = r.car.position
                print("bent: \(n), still giving way \(still), crash at \(crash), put at \(put), \(simd_distance(q, put)) m from there after 3 s, upright \(r.car.matrix.columns.2.z), clear \(r.ground.clear(SIMD2(q.x, q.y)).distance), sound \(r.car.metal!.fine)")
                if simd_distance(q, put) > 0.5 || !still { fail("\(n): it did not stay") }; r.mend()
            }
            exit(bad.isEmpty ? 0 : 1)
        }
        func steerOut(_ r: Roam, _ c: CityPlay) { c.hud.drive.pose(steer: 0, throttle: r.car.speed < 6 ? 0.6 : 0.1) }
        if kind == "people" {                                                       // from outside, picture after picture: who is to be seen in the car
            let hud = c.hud, end = clock + 12; while !r.outside { r.look() }; await pass(2); var n = 0
            while clock < end { c.hud.guide.head(for: .named("lookout"), from: c.position, heading: c.heading); steerOut(r, c); await tick(); n += 1
                if n % 6 == 0 { await photo(String(format: "p%04d", n), CityScreen(stage: stage, game: g, city: c, story: true)) } }
            _ = hud; exit(0)
        }
        if kind == "spots" {                                                        // where to stop on the hill, to see the city: from the seat, ahead and to the left
            for (n, p, y) in [("north kerb, west", SIMD2<Float>(-94, 387.3), Float(-1.6)), ("south kerb, west", SIMD2(-88, 380.6), -1.6), ("south kerb, east", SIMD2(-88, 380.6), 1.54), ("on the platform, south", SIMD2(-86, 371), 3.05)] {
                r.travel(to: p); while r.black > 0.05 { await tick() }; r.car.put(SIMD3(p.x, p.y, r.ground.height(p)), yaw: y, on: r.ground); await pass(1.5)
                print("spot \(n): clear \(r.ground.clear(p).distance)")
                for (m, t) in [("ahead", Float(0)), ("left", -0.9), ("right", 1.1)] { r.rig.toward = SIMD2(t, 0.02); await pass(3); await snap("\(n) \(m)") }
            }
            exit(0)
        }
        if kind == "look" {                                                         // who sits in the car, seen from outside, new and under different lamps
            r.look(); while !r.outside { r.look() }
            for (n, p) in [("theatre", SIMD2<Float>(-30, -20)), ("clock", SIMD2(20, 62)), ("hotel", SIMD2(105, 150)), ("hill", SIMD2(100, 349))] {
                r.travel(to: p); while r.black > 0.05 { await tick() }
                for (k, x) in [("behind", Float(0)), ("left", 1.35), ("right", -1.35), ("front", 2.7)] { r.rig.toward = SIMD2(x, 0.12); await pass(3); await snap("\(n) \(k)") }
            }
            exit(0)
        }
        /// The pause, at whatever speed: nothing out there may go on, and afterwards everything goes on from where it was.
        func halt() async {
            let p = r.car.position, v = r.car.speed, foot = r.at, line = s.speech?.id, at = s.now; if !stage.stepAside() { s.menu = true }
            var broke: String?
            for _ in 0..<45 { if r.way == .walking { var t = Thumbs(); t.walk = SIMD2(0, 1); await tick(t) } else { await tick() }; if s.speech?.id != line { broke = s.speech?.id ?? "nobody" } }
            if let broke { fail("behind the pause it went from \(line ?? "nobody") to \(broke)") }
            if r.way == .walking, simd_distance(r.at, foot) > 0.05 { fail("Jules walked on \(simd_distance(r.at, foot)) m behind the pause") }
            if simd_distance(r.car.position, p) > 0.6 { fail("the car went on \(simd_distance(r.car.position, p)) m behind the pause, at \(v) m/s") }
            if s.now - at > 0.1 { fail("the story went on behind the pause") }
            let said = ended.count; s.menu = false; await tick()
            // A line may come to its own end in the one step that is taken here. It says so itself (.ended); one that is lost does not.
            let over = ended.count > said && ended.last == line
            if abs(r.car.speed - v) > 1.5 { fail("\(v) m/s before the pause, \(r.car.speed) after it") }
            if over { print("  (\(line!) came to its end in this very step)") } else if let line, s.speech?.id != line { fail("\(line) was speaking before the pause, \(s.speech?.id ?? "nobody") after it") }
            halts += 1; print(String(format: "%6.1f    * pause at %.1f m/s", clock, v))
        }
        // MARK: the driver
        var stalled = 0.0, backing = 0.0, wide = 0.0, blocked = 0, pen = SIMD2<Float>(), holdUntil = -1.0, nextStop = clock + dice.roll(12, 25), nextHit = clock + dice.roll(8, 14), nextOut = clock + dice.roll(9, 20), nextOdd = clock + dice.roll(15, 30), outs = 0, stops = 0, crashes = 0, travelled = false, answers = 0, looked = 0.0
        let fast = kind == "wild" || all
        func steer() {
            guard r.way == .driving else { return }
            let p = SIMD2(r.car.position.x, r.car.position.y), v = r.car.speed
            // Told that his door stands against something, anybody rolls a little on, or back if that way is shut.
            if s.hint?.hasPrefix("His door is blocked") == true, !r.farDoorFree { let on = Int(clock / 3.5) % 2 == 0; c.hud.drive.pose(steer: 0, throttle: on ? 0.35 : 0, brake: on ? 0 : 0.45); return }
            var goal: Float = fast ? 24 : kind == "outside" ? 15 : 12, turn: Float = 0
            if c.hud.guide.destination == nil, hill() > 30 { if clock > 20 { print("  ! no way shown") }; c.hud.guide.head(for: .named("lookout"), from: c.position, heading: c.heading) }
            c.hud.guide.update(p, heading: r.car.yaw, now: 1e9 + clock)                  // by this clock, not by the wall's
            if let q = c.hud.guide.route, let left = c.hud.guide.left, q.points.count > 1 {
                func at(_ s: Float) -> SIMD2<Float> { var i = 1; while i < q.points.count - 1, q.along[i] < s { i += 1 }; let a = q.points[i - 1], b = q.points[i], l = max(0.01, q.along[i] - q.along[i - 1]); return a + (b - a) * simd_clamp((s - q.along[i - 1]) / l, 0, 1) }
                let done = q.length - left, ahead = 7 + abs(v) * 0.55, a = at(done + ahead), b = at(done + ahead + 3), way = simd_distance(a, b) > 0.01 ? simd_normalize(b - a) : SIMD2(sin(r.car.yaw), cos(r.car.yaw))
                let to = a + SIMD2(way.y, -way.x) * (wide > 0 ? -1 : 2.3) - p
                turn = atan2(to.x, to.y) - r.car.yaw; turn -= 2 * .pi * (turn / (2 * .pi)).rounded()
                let far = at(done + ahead + 22) - a; var bend = atan2(far.x, far.y) - atan2(way.x, way.y); bend -= 2 * .pi * (bend / (2 * .pi)).rounded()
                goal = min(goal, (fast ? 15 : 7.5) + max(0, (0.9 - abs(bend)) * (fast ? 14 : 9)), max(3, left * 0.5))
                if abs(turn) > 0.7 { goal = min(goal, 4.5) }
            }
            if hill() < 22 || hill() < 34 && goal < 5 || clock < holdUntil { goal = 0 }
            if s.hint == "Pull over." { goal = 0 }; if r.held { goal = 0; stalled = 0 }
            if !fast { r.traffic.clear(round: p + SIMD2(sin(r.car.yaw), cos(r.car.yaw)) * (10 + v), within: 11) }
            stalled = goal > 1 && abs(v) < 0.5 ? stalled + 1 / 30 : 0
            // As anybody would: back off, then round it. If that does not help, something is really wrong.
            if stalled > 2.5 { stalled = 0; backing = 2.2; wide = 9; if simd_distance(p, pen) > 12 { pen = p; blocked = 0 }; blocked += 1; if blocked == 8 { fail("the car cannot get away from \(p), facing \(r.car.yaw), upright \(r.car.matrix.columns.2.z), helped \(r.rescues) times") } }
            backing -= 1 / 30; wide -= 1 / 30
            if backing > 0 { c.hud.drive.pose(steer: -simd_clamp(turn * 1.5, -1, 1), throttle: 0, brake: 0.7) }
            else { c.hud.drive.pose(steer: simd_clamp(turn * 1.7, -1, 1), throttle: goal > v ? simd_clamp((goal - v) * 0.3, 0.25, fast ? 1 : 0.6) : 0, brake: goal < 0.1 ? (v > 0.3 ? 0.8 : 0) : v > goal + (kind == "acting" ? 0.8 : 2) ? (kind == "acting" ? 0.2 : 0.5) : 0) }
        }
        if kind == "acting" { await runActing(s, c, { await tick() }, { steer() }, { await photo($0, ZStack { CityScreen(stage: self.stage, game: g, city: c, story: true); SliceView(slice: s, city: true) }) }) }
        func crash() async {
            crashes += 1; nextHit = clock + dice.roll(8, 20)
            let car = r.car, way = simd_normalize(SIMD2(car.forward.x, car.forward.y) + SIMD2(0.0001, 0)), p = SIMD2(car.position.x, car.position.y), k: [Traffic.Kind] = [.sedan, .taxi, .bus, .police, .estate]
            r.traffic.clear(round: p, within: 22); r.traffic.put(k[crashes % 5], at: p + way * 11, heading: atan2(way.y, way.x) + Float(dice.roll(0, 3))); car.launch(SIMD3(way.x, way.y, 0) * Float(dice.roll(9, 23)))
            await pass(0.4); if crashes < 4 { await snap("crash \(crashes)") }
        }
        /// Out of the car, a few steps, and back again.
        func stepOut() async {
            holdUntil = clock + 30; let speaking = s.speech?.id
            while abs(r.car.speed) > 1.5, clock < holdUntil { steer(); await tick() }
            guard r.canLeave else { return }
            outs += 1; r.getOut(); print(String(format: "%6.1f    * out of the car, during ", clock) + (s.speech?.id ?? speaking ?? "a silence"))
            await pass(1.6); await snap("out \(outs)"); let from = r.at
            var t = Thumbs(); t.walk = SIMD2(0, 0.7); for _ in 0..<Int(dice.roll(1, 5) * 30) { await tick(t) }
            await pass(dice.roll(1, 9)); await snap("out \(outs) further")
            _ = from; if !r.nearCar { let q = r.car.matrix * SIMD4(1.42, 0.2, 0, 1); r.stand(SIMD2(q.x, q.y), facing: r.car.yaw) }; await pass(0.1); r.getIn(); let t0 = clock; while !r.seated, clock < t0 + 15 { await tick() }; if clock > t0 + 5 { print(String(format: "%6.1f    ! took %.1f s to get in", clock, clock - t0)) }; if !r.seated { fail("could not get in again"); r.sit() }
            print(String(format: "%6.1f    * back in", clock)); holdUntil = clock + 1; nextOut = clock + dice.roll(16, 40)
        }
        let paths: [String: [String]] = ["message.go": ["j.a.go", "s.a.go1", "j.a.wait", "s.a.go2"], "message.press": ["j.a.press", "s.a.press"], "right.go": ["j.b.go", "s.b.go"], "right.press": ["j.b.press", "s.b.press"], "happy.go": ["j.c.go", "s.c.go"], "happy.press": ["j.c.press", "s.c.press"],
            "desk.go": ["s.d.go"], "desk.press": ["j.d.press", "s.d.press"], "speakers": ["s.c.seven", "s.c.spoon", "j.c.knew", "s.c.mic", "s.c.time", "j.c.police", "s.c.no", "j.c.who", "s.c.three", "j.c.mom", "s.c.first"],
            "messages": ["j.b.play", "s.b.play1", "s.b.play2", "j.b.fair", "s.b.play3"], "fall": ["s.p912", "s.p912b", "j.p912", "s.p912c"], "fall.desk": ["s.d.play"], "back": ["s.p913", "s.p913b"], "voicemail": ["vm", "s.a.play"]]
        let firsts: [Slice.Statement: String] = [.message: "s.a", .right: "s.b", .happy: "s.c", .desk: "s.d"]
        var asked: Set<Slice.Statement> = [], shownTo: Set<Slice.Statement> = []
        let end = clock + 1500; var waited = 0.0, leftOnce = false
        while s.s.beat == .drive, clock < end {
            steer()
            if s.choices, let q = s.asked {
                if answerAt != q { answerAt = q; waited = clock + dice.roll(0.3, 7); if asked.insert(q).inserted { wanted.append(firsts[q]!); if q == .desk { wanted.append("j.d") }; await snap("asked \(q.rawValue)") } }
                if clock > waited, s.choices {
                    answers += 1; let line = String(format: "%6.1f    < ", clock)
                    if play || dice.roll(0, 1) < 0.35 {
                        s.choose(.play); await pass(0.4)
                        let e = play && q == .happy ? Slice.Exhibit.speakers : s.exhibits.randomElement(using: &dice) ?? .voicemail
                        if s.showing, s.exhibits.contains(e) { chose = true; shownTo.insert(q); s.show(e); wanted += paths[e == .fall && q == .desk ? "fall.desk" : e.rawValue]!; print(line + "plays him \(e.rawValue) to \(q.rawValue)") }
                    } else {
                        let press = s.presses && dice.roll(0, 1) < 0.5; chose = true; s.choose(press ? .press : .go); print(line + (press ? "presses, " : "lets it go, ") + q.rawValue)
                        if press || q == .happy || !shownTo.contains(q) { wanted += paths["\(q.rawValue).\(press ? "press" : "go")"]! }
                    }
                    answerAt = nil
                }
            }
            if UserDefaults.standard.bool(forKey: "watchActing"), Int(clock * 30) % 60 == 0 { await glimpse(r) }          // his arms are only made for a picture
            if kind == "stops" || all, clock > nextStop, r.way == .driving { stops += 1; holdUntil = clock + dice.roll(3, 16); nextStop = holdUntil + dice.roll(8, 25) }
            if fast, clock > nextHit, r.seated, r.black < 0.05, hill() > 40 { await crash() }
            if kind == "out" || all, clock > nextOut, r.seated, r.passenger != nil, s.speech != nil || s.choices || dice.roll(0, 1) < 0.01 { await stepOut() }
            if kind == "early" || all, !travelled, ended.contains(all ? "s.b" : "s.a") { travelled = true; print(String(format: "%6.1f    * straight to the hill", clock)); c.go(to: .named("lookout")!); if dice.roll(0, 1) < 0.6 { r.car.put(SIMD3(-86, 371, r.ground.height(SIMD2(-86, 371))), yaw: 3.05, on: r.ground); if UserDefaults.standard.integer(forKey: "seed") % 2 == 1 { r.mend() }; print("    * on the terrace") } }
            if !rose, s.s.gone, s.screen == .maya {
                rose = true; let d = r.samAt.map { simd_distance(SIMD2($0.x, $0.y), SIMD2(r.eye.x, r.eye.y)) } ?? 999
                print(String(format: "%6.1f    * the phone comes up, he is %.1f m away, was beyond 34 m %.1f s ago, Jules went %.1f m after him since", clock, d, clock - distantAt, after))
                // Slice.alone waits for 34 m, but never longer than 40 s, then 2 s more; it begins 1 s after he has gone.
                let longEnough = goneAt >= 0 && clock - goneAt >= 42.5; if longEnough, clock - distantAt > 3 { print("           the 40 seconds were over") }
                if !longEnough, clock - distantAt > 3 || after > 2 { fail("the phone came up too early: he is \(d) m away") }
            }
            if !paused2, kind != "early", r.way == .driving, r.seated, r.car.speed > 6, let h = s.speech, UserDefaults.standard.object(forKey: "toEnd") == nil ? clock > 12 : (h.line.spoken - (s.now - h.began)) * 30 < UserDefaults.standard.double(forKey: "toEnd") { paused2 = true; _ = h; await halt() }
            if all, clock > nextOdd {                                              // the map, the pause, the horn, the view
                nextOdd = clock + dice.roll(10, 30)
                switch Int(dice.roll(0, 4)) {
                case 0: c.map = true; await pass(1.5); c.map = false
                case 1: await halt()
                case 2: r.horn = true; await pass(0.3); r.horn = false
                default: r.look()
                }
            }
            if s.hint?.hasPrefix("There is something") == true, !s.s.heard.contains("seven"), s.small == nil { s.playSeven() }
            if r.sam.state == .gettingOut, !leftOnce {
                leftOnce = true; c.hud.drive.pose(steer: 0, throttle: 0, brake: 0)
                for i in 0..<8 { await snap("leaves \(i)"); await pass(0.35) }
                for i in 0..<4 { await snap("goes \(i)"); await pass(1.2) }
            }
            if snaps, clock - looked > 30 { looked = clock; await snap("road")
                if r.outside { for (n, x) in [("side", Float(-1.4)), ("other side", 1.4), ("front", 2.6)] { r.rig.toward = SIMD2(x, 0); for _ in 0..<40 { steer(); await tick() }; await snap("from the \(n)") }; r.rig.toward = nil }
            }
            if clock > end - 1 { fail("it never ended: hint \(s.hint ?? "none"), done \(s.s.done.map(\.rawValue).sorted()), hill \(hill()) m, choices \(s.choices), speech \(s.speech?.id ?? "none")"); break }
            await tick()
        }
        // He is not simply taken away: he walks until nobody can see him any more.
        let gone = clock + 120; while r.passenger != nil, clock < gone { await tick(); if snaps, r.samAt != nil, Int(clock * 30) % 240 == 0 { await snap("far away") } }
        if r.passenger != nil || r.samAt != nil { fail("he never got out of sight: \(r.sam.state.rawValue), he is at \(r.sam.at), the eye at \(r.eye)") }
        if !sawOut { fail("he never got out") }
        if r.farDoor > 0, s.s.caught { fail("his door stayed open") }
        wanted += s.s.caught ? ["s.parked", "s.walk", "j.walk", "s.walk2"] : ["s.early", "j.early", "s.early2", "j.find7", "j.three"]
        for w in Set(wanted).sorted() where !ended.contains(w) { fail("\(w) was never said to its end") }
        for q in Slice.Statement.allCases where !s.s.done.contains(q) { fail("\(q.rawValue) never came up") }
        for id in Set(ended) where !["vm", "s.a.play", "s.hit", "s.hard2"].contains(id) && ended.filter({ $0 == id }).count > 1 { fail("\(id) was said \(ended.filter { $0 == id }.count) times") }
        print("RESULT \(kind) seed \(UserDefaults.standard.integer(forKey: "seed")) \(bad.isEmpty ? "PASS" : "FAIL"): \(Int(clock)) s, \(began) begun, \(ended.count) ended, \(cuts) broken off, \(dropped) let go, \(remarks) by the way, \(cries) cries, \(answers) answers, \(crashes) crashes, \(hits) hits, \(stops) stops, \(outs) times out, talk on the move \(Int(100 * moving / max(1, spoken)))% of \(Int(spoken)) s, at the hill after \(Int(arrived ?? -1)) s, longest silence \(Int(silences.max() ?? 0)) s, caught \(s.s.caught), \(bad.count) faults")
        Slice.forget(); exit(bad.isEmpty ? 0 : 1)
    }
}
private struct Luck: RandomNumberGenerator {
    mutating func next() -> UInt64 { _ = roll(0, 1); return x &* 0x2545F4914F6CDD1D }
    var x: UInt64
    init(_ s: UInt64) { x = s &+ 0x9E3779B97F4A7C15 }
    mutating func roll(_ a: Double, _ b: Double) -> Double { x ^= x << 13; x ^= x >> 7; x ^= x << 17; return a + (b - a) * Double(x % 100_000) / 100_000 }
}
