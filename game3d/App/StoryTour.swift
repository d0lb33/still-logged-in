import SwiftUI
import simd

/// "-storyTour FOLDER": the first fifteen minutes play themselves, faster than life, and are photographed all along. Its save is its own.
extension Tour {
    func runStory() async {
        Slice.forget()
        let from = UserDefaults.standard.string(forKey: "beat")
        if let from, let b = Slice.Beat(rawValue: from) {
            var s = Slice.Saved(); s.beat = b; s.rang = true; s.declined = true; s.crossed = true; s.dark = true; s.unlocked = b != .marlow && b != .booth
            if b != .marlow, b != .booth { s.heard = ["fall", "back", "speakers"]; s.t = 990 }
            try? FileManager.default.createDirectory(at: Slice.file.deletingLastPathComponent(), withIntermediateDirectories: true)
            try? JSONEncoder().encode(s).write(to: Slice.file)
        }
        if from == "rooms" { runRooms(); return }
        if from == "walk" { await runWalk(); return }
        if from == "visit" {                                                       // from "Explore the city", through the doors and out again
            stage.enterCity()
            while stage.city == nil { try? await Task.sleep(for: .milliseconds(50)) }
            stage.city!.roam.stand(SIMD2(0, -2.6), facing: 0)
            for _ in 0..<30 { stage.city?.update(1 / 30, Thumbs(), stage.game!.settings); await Task.yield() }
            print("doors:", stage.city!.door)
            stage.enterMarlow()
        } else { stage.startSlice() }
        guard let s = stage.slice, let g = stage.game else { print("no story"); exit(1) }
        game = g
        g.settings.sound = false
        var clock = 0.0, said = ""
        s.log = { print(String(format: "%6.1f %@", clock, $0)) }
        func tick(_ t: Thumbs = Thumbs()) async {
            let dt: Float = 1 / 30
            stage.advance(dt, t); clock += Double(dt)
            await Task.yield(); await Task.yield()
            if Int(clock * 30) % 12 == 0 { try? await Task.sleep(for: .milliseconds(2)) }
            if let h = s.hint, h != said { said = h; print(String(format: "%6.1f   > %@", clock, h)) }
        }
        func pass(_ seconds: Double) async { for _ in 0..<Int(seconds * 30) { await tick() } }
        @discardableResult func until(_ what: String, _ most: Double, _ ready: () -> Bool) async -> Bool {
            let end = clock + most, real = Date()
            while !ready() { if clock > end { if stage.act == .city && stage.city == nil || g.hud.loading, Date().timeIntervalSince(real) < 90 { try? await Task.sleep(for: .milliseconds(20)) } else { print(String(format: "%6.1f ! never: %@", clock, what)); return false } }; await tick(); if stage.act == .city && stage.city == nil || g.hud.loading { try? await Task.sleep(for: .milliseconds(15)) } }
            return true
        }
        func snap(_ name: String) async {
            print(String(format: "%6.1f   [%@: graphics %d MB, held %d MB, %@, city %@]", clock, name, g.renderer.device.currentAllocatedSize / 1_000_000, Means.held / 1_000_000, Means.words, stage.city == nil ? "away" : "there"))
            let size = UserDefaults.standard.bool(forKey: "tall") ? CGSize(width: 393, height: 852) : CGSize(width: 852, height: 393)
            if let c = stage.city, stage.act == .city { await photo(name, ZStack { CityScreen(stage: stage, game: g, city: c, story: s.s.beat != .after); SliceView(slice: s, city: true) }, size) }
            else { await photo(name, SliceRooms(slice: s, hud: g.hud), size) }
        }
        /// On foot, in the rooms or in the street.
        func walk(to p: SIMD2<Float>, near: Float = 0.45, most: Double = 30) async -> Bool {
            let end = clock + most
            var stuck = 0, last = SIMD2<Float>()
            while clock < end {
                let (at, yaw) = s.roam.map { ($0.at, $0.yaw) } ?? (SIMD2(g.at.x, g.at.y), g.yaw), d = p - at
                if simd_length(d) < near { return true }
                var b = atan2(d.x, d.y) - yaw; b -= 2 * .pi * (b / (2 * .pi)).rounded()
                var t = Thumbs(); t.look.x = simd_clamp(b, -0.12, 0.12); t.walk = SIMD2(stuck > 20 ? (stuck / 40 % 2 == 0 ? 0.7 : -0.7) : 0, abs(b) < 0.8 ? 1 : 0)
                stuck = simd_distance(at, last) < 0.004 && abs(b) < 0.5 ? stuck + 1 : max(0, stuck - 1); last = at
                await tick(t)
            }
            print(String(format: "%6.1f ! could not walk to", clock), p, "stands at", s.roam?.at ?? SIMD2(g.at.x, g.at.y), g.room)
            return false
        }
        /// Through the front doors with a hand on them, from whichever side. They stick the first time.
        func doors(out: Bool) async -> Bool {
            _ = await walk(to: SIMD2(0, out ? 1.7 : -0.45), near: 0.3, most: 14)
            guard stage.act == .playing else { print("! the rooms did not take over", stage.act, s.roam?.at ?? .zero); return false }
            for _ in 0..<3 where g.stands(open: "door.front", in: "lobby") < 0.5 {
                if let l = g.world.leaves.values.first(where: { $0.use == "door.front" && $0.place == "lobby" }) { g.use(l) }
                await pass(1.6)
                if g.stands(open: "door.front", in: "lobby") < 0.5 { await until("he has said it", 12) { s.subtitle == nil } }
            }
            _ = await walk(to: SIMD2(0, out ? -2.2 : 1.9), near: 0.3, most: 14)
            return out ? stage.act == .city : g.room == "lobby"
        }
        func spot(_ n: String) -> SIMD2<Float>? { g.world.places[g.room]?.meta.spots[n].map { SIMD2($0.at.x, $0.at.y) } }

        if s.visiting {
            await until("the lobby", 20) { s.inRooms && !s.black && !g.hud.loading }; await pass(2); await snap("visit"); print("inside:", g.room, g.at)
            _ = await walk(to: SIMD2(0, 5)); g.yaw += 1.2; await pass(1); await snap("visit lobby"); _ = await walk(to: SIMD2(0, 1.4))
            if let l = g.world.leaves.values.filter({ $0.use == "door.front" && $0.place == "lobby" }).first ?? g.world.leaves.values.first(where: { $0.use == "door.front" }) { g.use(l); await pass(3); g.use(l); await pass(2) }
            _ = await walk(to: SIMD2(0, -2.4), near: 0.3, most: 12)
            print("out:", await until("the city again", 40) { stage.act == .city && stage.city != nil && !s.black }, stage.city?.roam.at ?? .zero); let shut = clock; await until("light outside", 60) { (stage.city?.roam.black ?? 1) < 0.1 }; print("dark for", clock - shut); await pass(1); await snap("out again")
            print("saved a story:", Slice.started); exit(0)
        }
        if s.s.beat == .car {
            await until("the city opens", 5) { stage.city != nil }
            await until("light", 40) { !s.black }
            await pass(1.4); await snap("declined"); await pass(3); await snap("car")
            s.call(); await until("ringing", 9) { s.line == .calling }; await pass(6); await snap("first call")
            await until("heard inside", 30) { s.window }; await pass(1); await snap("heard inside"); s.wind()
            await until("declined", 30) { s.s.declined }; await snap("declined again")
            await until("the key", 30) { s.s.said.contains("j.key") }; await pass(1)
            stage.city!.roam.getOut(); await pass(3); await snap("out of the car")
            let r = stage.city!.roam
            print("on foot at", r.at)
            if !(await walk(to: SIMD2(5.6, -3.4), most: 12)) { r.stand(SIMD2(3, -3.4), facing: -1) }
            _ = await walk(to: SIMD2(0, -2.6)); await pass(0.5)
            print("doors:", r.atTheMarlow, "walk in:", stage.doorway.walkable(Entrance.all[0])); await snap("doors")
            if UserDefaults.standard.bool(forKey: "button") { s.goInside() } else { print("walked in:", await doors(out: false), "stuck first:", s.s.said.contains("j.lift")); await snap("carpet") }
        }
        if s.s.beat == .marlow, !s.s.dark {
            await until("the lobby", 20) { s.inRooms && !s.black && !g.hud.loading }; await pass(1); await snap("inside")
            print("inside:", g.room, g.at)
            _ = await walk(to: SIMD2(0.4, 2.2)); await snap("lobby")
            await pass(7); await snap("lobby hello"); await pass(5)
            s.call(); await pass(6); await snap("following the ring")
            if let p = spot("stairdoor") { _ = await walk(to: p) }
            await snap("stair door")
            if let l = g.world.leaves.values.filter({ $0.use == "door.stair" }).min(by: { $0.info.name < $1.info.name }) { g.use(l); await pass(2.5) } else { print("! no stair door") }
            await until("off the phone", 40) { s.line == .idle }
            for p in [SIMD2<Float>(6.6, 3.4), SIMD2(6.6, 5.2), SIMD2(6.6, 6.9)] where g.room == "lobby" { _ = await walk(to: p, most: 8) }
            print("through the stair door on foot:", g.room == "upstairs", g.at)
            if g.room != "upstairs" { g.begin(at: "upstairs", spot: "stairs") }
            await until("stairs", 4) { g.room == "upstairs" && !g.hud.loading }; await pass(3); await snap("stairs")
            s.call(); await pass(6); await snap("stairs ringing"); await until("off the phone", 40) { s.line == .idle }
            g.begin(at: "upstairs", spot: "landing"); await until("the battery", 20) { s.s.dark }; await pass(0.6); await snap("phone dies"); await pass(6); await snap("only light")
        }
        if s.s.beat == .marlow || s.s.beat == .booth {
            await until("rooms", 5) { s.inRooms && !g.hud.loading && !s.black }
            g.begin(at: "upstairs", spot: "booth"); await pass(4); await snap("booth")
            g.touch(thing: "upstairs/booth.phone"); await until("her phone", 10) { s.screen == .maya }; await pass(4); await snap("her lock screen")
            for d in ["1", "2", "3", "4"] { s.press(d); await pass(0.2) }
            await pass(1.4); await snap("wrong"); await until("ready", 20) { !s.knowing && s.digits.isEmpty }
            for d in ["0", "9", "2", "8"] { s.press(d); await pass(0.2) }
            await until("open", 5) { s.s.unlocked }; await pass(4); await snap("the recording")
            func hear(_ n: String, _ t: Double) async { await until("free", 40) { s.subtitle == nil }; s.seek(t); if !s.playing { s.toggle() }; await pass(5); await snap("tape \(n)"); await until("heard \(n)", 40) { s.s.heard.contains(n) } }
            await hear("fall", 474); await until("slip", 20) { s.s.said.contains("j.slip") }; await pass(3)
            await hear("back", 540); await hear("speakers", 784)
            await until("he rings", 40) { s.incoming }; await pass(1); await snap("incoming"); s.answer(); await until("he hangs up", 30) { !s.incoming }
            await until("street", 20) { s.s.beat == .street }; await pass(4); await snap("booth after")
            if UserDefaults.standard.bool(forKey: "button") { s.told("enter street") } else {
                await until("the city behind", 60) { stage.city != nil }
                g.begin(at: "lobby", spot: "entrance"); await until("the lobby", 20) { g.room == "lobby" && !g.hud.loading && !g.travelling }; await pass(1); await snap("lobby again")
                print("walked out:", await doors(out: true), "beat", s.s.beat)
            }
        }
        if s.s.beat == .street {
            let dark = Date(); await until("the street", 60) { stage.city != nil && !s.black }; print("light after", Date().timeIntervalSince(dark), "real seconds"); await pass(2); await snap("across the road")
            await pass(6); await snap("he waits")
            _ = await walk(to: SIMD2(-9, -12), most: 25); await snap("halfway"); _ = await walk(to: SIMD2(-11.2, -21.5), near: 0.8, most: 25)
            await pass(4); await snap("sam"); await until("get in", 60) { s.s.beat == .drive }
        }
        if s.s.beat == .drive {
            await until("the car", 6) { stage.city != nil && !s.black }
            let r = stage.city!.roam
            await pass(2); await snap("in the car")
            if r.city.beside != nil {                                            // a look at who is in the other seat, talking
                r.rig.toward = SIMD2(1.25, -0.02); await pass(1.6); await snap("beside a"); await until("talking", 12) { s.subtitle?.who == "Sam" }; await pass(0.5); await snap("beside b"); await pass(0.4); await snap("beside c")
                r.rig.toward = SIMD2(0.7, -0.1); await pass(1.2); await snap("beside d"); r.rig.toward = nil
            } else { print("! nobody beside") }
            let plan: [Slice.Way] = (UserDefaults.standard.string(forKey: "plan") ?? "") == "press" ? [.press, .go, .press, .press, .go, .press, .go] : [.go, .go, .play, .press]
            var k = 0
            let end = clock + 700
            while s.s.beat == .drive, clock < end {
                if s.choices {
                    if k < 6 { await snap("answer \(k)") }
                    let w = plan[k % plan.count]; k += 1
                    if w == .play { s.choose(.play); await pass(0.4); await snap("exhibits"); s.show(s.s.caught ? .messages : .speakers) } else { s.choose(w) }
                }
                if s.s.done.count >= 3 || s.hint == "Go on up to the lookout.", simd_distance(SIMD2(r.car.position.x, r.car.position.y), SIMD2(-95.9, 389.3)) > 45 { stage.city!.go(to: .named("lookout")!); await pass(2); await snap("at the top") }
                if s.hint?.hasPrefix("There is something") == true, !s.s.heard.contains("seven") { await snap("her messages"); s.playSeven(); await pass(14) }
                await tick()
            }
            print("drive over:", s.s.beat, "caught", s.s.caught, "done", s.s.done.map(\.rawValue).sorted())
        }
        if s.s.beat == .lookout {
            await pass(9); await snap("lookout")
            await until("the tape", 20) { s.screen == .maya }; s.seek(5817); if !s.playing { s.toggle() }; await pass(5); await snap("tape late")
            await until("to the ring", 200) { s.black }; await until("title", 10) { s.title }; await pass(3); await snap("title")
            await until("free", 20) { !s.black }; await pass(3); await snap("free roam")
            s.menu = true; await photo("pause", SlicePause(slice: s)); s.menu = false
        }
        print("ends:", s.s.beat)
        Slice.forget()
        exit(0)
    }
}
