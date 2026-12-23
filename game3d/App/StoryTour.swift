import SwiftUI
import simd

/// "-storyTour FOLDER": the first fifteen minutes play themselves, faster than life, and are photographed all along. Its save is its own.
extension Tour {
    func runStory() async {
        Slice.forget()
        let from = UserDefaults.standard.string(forKey: "beat")
        if let from, let b = Slice.Beat(rawValue: from) {
            var s = Slice.Saved(); s.beat = b; s.down = true; s.rang = true; s.declined = true; s.crossed = true; s.dark = true; s.unlocked = b != .marlow && b != .booth
            if b != .marlow, b != .booth { s.heard = ["fall", "back", "speakers"]; s.t = 990 }
            if UserDefaults.standard.string(forKey: "driveTest") == "acting" { s.caught = true; s.done = Set(Slice.Statement.allCases); s.said = Set(Slice.sights.map { $0.0 } + ["s.gentle", "s.away", "s.lookout", "s.anyway"]) }
            try? FileManager.default.createDirectory(at: Slice.file.deletingLastPathComponent(), withIntermediateDirectories: true)
            try? JSONEncoder().encode(s).write(to: Slice.file)
        }
        if from == "touch" {                                                       // every thing in the lobby and upstairs, touched with a finger, all night long
            var s = Slice.Saved(); s.beat = .marlow; s.rang = true; s.declined = true; s.crossed = true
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
        if UserDefaults.standard.bool(forKey: "talk") { await runTalk(); return }
        guard let s = stage.slice, let g = stage.game else { print("no story"); exit(1) }
        game = g
        g.settings.sound = false
        var clock = 0.0, said = ""
        s.log = { print(String(format: "%6.1f %@", clock, $0)) }
        if let kind = UserDefaults.standard.string(forKey: "driveTest") { if kind.hasPrefix("f.") { await runFault(kind, s, g) }; await runDrive(kind, s, g) }
        let sky = UserDefaults.standard.bool(forKey: "sky") ? SkyTour(s, g.renderer) : nil, pace = UserDefaults.standard.string(forKey: "pace") ?? ""       // -pace slow: dawdles in every scene; hasty: waits for nothing it need not
        var scene = s.s.beat, dawdle = 0
        func tick(_ t: Thumbs = Thumbs()) async {
            let dt: Float = 1 / 30
            stage.advance(dt, t); clock += Double(dt); sky?.step(clock)
            if pace == "slow", s.s.beat != scene { scene = s.s.beat; dawdle = 30 * 150 }
            while dawdle > 0 { dawdle -= 1; stage.advance(dt, Thumbs()); clock += Double(dt); sky?.step(clock); if dawdle % 3 == 0 { await Task.yield() }; if dawdle % 30 == 0 { try? await Task.sleep(for: .milliseconds(2)) } }
            await Task.yield(); await Task.yield()
            if Int(clock * 30) % 12 == 0 { try? await Task.sleep(for: .milliseconds(2)) }
            if let h = s.hint, h != said { said = h; print(String(format: "%6.1f   > %@", clock, h)) }
        }
        func pass(_ seconds: Double) async { for _ in 0..<Int(seconds * 30 * (pace == "hasty" ? 0.35 : 1)) { await tick() } }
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

        /// Stands where a person could, looks at it, and taps the middle of it.
        func reach(_ key: String, _ c: SIMD3<Float>, _ far: Float) async -> Bool {
            var places: [(Float, SIMD3<Float>)] = []
            for d in stride(from: Float(0.6), through: far + 0.2, by: 0.15) { for k in 0..<24 {
                let a = Float(k) / 24 * 2 * .pi, x = c.x + sin(a) * d, y = c.y + cos(a) * d
                for z in stride(from: c.z - 2.6, through: c.z, by: 0.4) { if let f = g.world.floor(SIMD3(x, y, z), step: 0.25), f.clear > 0.3, f.place.name == g.room { places.append((abs(d - 1.0) - min(f.clear, 0.5), SIMD3(x, y, f.z))) } }
            } }
            for (_, p) in places.sorted(by: { $0.0 < $1.0 }).prefix(160) {
                g.at = p
                let d = simd_normalize(c - (p + SIMD3(0, 0, Game.eyeHeight))); g.yaw = atan2(d.x, d.y); g.pitch = asin(d.z)
                guard let q = g.screen(c) else { continue }
                g.face(c, over: 0.05)                                           // or the last look would go on turning the head
                switch g.pick(q) {
                case .use(let r, let u)?: if "\(r)/\(u.id)" == key { return true }
                case .leaf(let l)?: if "\(l.place)/\(l.use)" == key { return true }
                default: break
                }
            }
            return false
        }
        var answered = 0, missed: [String] = []
        /// Times over, until it has nothing left to say, and once more.
        func finger(_ key: String, _ round: String, picture: Bool) async {
            let p = key.split(separator: "/").map(String.init)
            var c = g.world.places[p[0]]?.meta.uses.first { $0.id == p[1] }?.center, far = g.world.places[p[0]]?.meta.uses.first { $0.id == p[1] }?.reach ?? 1.6
            if c == nil, let l = g.world.leaves.values.filter({ $0.place == p[0] && $0.use.hasPrefix(p[1]) }).min(by: { $0.info.name < $1.info.name }) { let (a, b) = l.line; c = (a + b) / 2 + SIMD3(0, 0, 1.1); far = 1.4 }
            guard let c, g.room == p[0] else { print("! not here:", key, g.room); missed.append(key); return }
            let real = g.world.leaves.values.filter { $0.place == p[0] && $0.use.hasPrefix(p[1]) }.min { $0.info.name < $1.info.name }.map { "\($0.place)/\($0.use)" } ?? key
            guard await reach(real, c, far) else { print("! cannot be touched:", round, key); missed.append(key); return }
            for n in 1...3 {
                await until("quiet for \(key)", 30) { s.quiet && g.hands == nil }
                let before = s.s.said
                let again = await reach(real, c, far); await pass(0.1)
                guard let q = g.screen(c) else { print("! lost sight of it:", round, key, "reached again", again, "at", g.at, "yaw", g.yaw, "pitch", g.pitch, "thing", c); missed.append(key); return }
                let hit = g.tap(q); await pass(0.4)
                let caption = s.caption ?? ""
                if picture, n == 1 { await until("something said", 3) { s.subtitle != nil || s.caption != nil }; await pass(0.7); await snap("touch \(round) \(p[1])") }
                await until("said", 20) { s.quiet }; await pass(0.2)
                let new = s.s.said.subtracting(before)
                print("  touch \(round) \(key) #\(n) hit \(hit ?? "nothing") said \(new.sorted()) caption \(caption)")
                if hit == nil { missed.append(key) }
                if g.hands != nil { g.putDown(); await until("put down", 3) { g.hands == nil } }
                if new.isEmpty { break }
            }
            answered += 1
        }
        if from == "touch" {
            let want = UserDefaults.standard.string(forKey: "only")
            let all = Thing.all.keys.sorted().filter { k in want == nil || want!.split(separator: ",").contains { k.contains($0) } }, lobby = all.filter { $0.hasPrefix("lobby/") }, up = all.filter { $0.hasPrefix("upstairs/") }
            let climb = ["latch", "hoist", "well", "mopsink"].map { "upstairs/" + $0 }
            func enter(_ room: String, _ spot: String) async { g.begin(at: room, spot: spot); await pass(0.3); await until(room, 30) { g.room == room && !g.hud.loading && !g.travelling && !s.black }; await pass(1.5) }
            await until("the lobby", 30) { s.inRooms && !s.black && !g.hud.loading }; await pass(2); await snap("touch start")
            for k in lobby { await finger(k, "1", picture: true) }
            // A call, and a hand on something while she rings: the thing answers and nobody talks over the phone.
            s.call(); await until("ringing", 9) { s.line == .calling }; await pass(3); _ = await reach("lobby/bell", SIMD3(-0.35, 7.1, 1.19), 1.6); let had = s.s.said.count; if let q = g.screen(SIMD3(-0.35, 7.1, 1.19)) { print("during a call:", g.tap(q) ?? "nothing", "still calling", s.line == .calling, "said nothing", s.s.said.count == had) }
            s.hangUp(); await pass(1)
            await enter("upstairs", "stairs")
            for k in climb where all.contains(k) { await finger(k, "1", picture: true) }
            print("dark yet:", s.s.dark)
            if !s.s.dark { await enter("upstairs", "landing"); await until("the battery", 20) { s.s.dark }; await until("quiet", 30) { s.quiet && s.hint != nil } }
            await snap("touch dark")
            for k in up where !climb.contains(k) { await finger(k, "2 dark", picture: true) }
            await enter("upstairs", "booth"); g.touch(thing: "upstairs/booth.phone"); await until("her phone", 10) { s.screen == .maya }; await pass(6); await snap("touch lock")
            func type(_ d: String) async { for c in d { s.press(String(c)); await pass(0.2) }; await pass(0.5) }
            for (n, d) in ["1234", "0000", "1111", "2512"].enumerated() { await type(d); await until("it is empty", 5) { s.digits.isEmpty }; await pass(1.5); await snap("touch wrong \(n + 1)"); print("wrong \(n + 1): open", s.s.unlocked, "button", s.canGiveUp, "tries", s.tries); await until("quiet lines", 20) { s.subtitle == nil } }
            await pass(20); print("left alone for 20 s: open", s.s.unlocked, "digits", s.digits.count)
            s.screen = .none; await pass(1); await snap("touch put down"); if all.contains("upstairs/jamb") { await finger("upstairs/jamb", "3 by her phone", picture: true) }
            g.touch(thing: "upstairs/booth.phone"); await pass(1); s.enterBirthday(); await pass(1.3); await snap("touch the button"); await until("open", 9) { s.s.unlocked }; await until("the recording", 20) { s.s.said.contains("j.left") && s.subtitle == nil }; await pass(1); await snap("touch open")
            for (n, t) in [("fall", 474.0), ("back", 540), ("speakers", 784)] { await until("free", 40) { s.subtitle == nil }; s.seek(t); if !s.playing { s.toggle() }; await until("heard \(n)", 60) { s.s.heard.contains(n) }; if n == "fall" { await until("slip", 20) { s.s.said.contains("j.slip") }; await pass(3) } }
            await until("he rings", 60) { s.incoming }; s.answer(); await until("he hangs up", 40) { !s.incoming }; await until("the street next", 20) { s.s.beat == .street && s.quiet }; await pass(6); g.hud.torch = true
            for k in up where !climb.contains(k) { await finger(k, "4 after", picture: Thing.all[k]?.late != nil) }
            await enter("upstairs", "stairs"); for k in climb where all.contains(k) { await finger(k, "4 after", picture: false) }
            await enter("lobby", "stairdoor"); g.hud.torch = true; await pass(1)
            for k in lobby { await finger(k, "4 after", picture: Thing.all[k]?.late != nil) }
            print("answered:", answered, "missed:", Set(missed).sorted())
            print("never said:", Thing.all.values.flatMap { $0.lines + [$0.late?.line].compactMap { $0 } }.filter { !s.s.said.contains($0) }.sorted())
            Slice.forget(); exit(0)
        }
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
            await until("they say so", 30) { s.s.declined && s.hint?.hasPrefix("Get out") == true }; await pass(1); await snap("get out")
            stage.city!.roam.getOut(); await pass(3); await snap("out of the car"); await until("the key", 30) { s.s.said.contains("j.key") }; await until("said", 20) { s.subtitle == nil }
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
            s.call(); await pass(6); await snap("stairs ringing"); await until("off the phone", 60) { s.line == .idle }
            g.begin(at: "upstairs", spot: "landing"); await until("the battery", 20) { s.s.dark }; await pass(0.6); await snap("phone dies"); await pass(6); await snap("only light")
        }
        if s.s.beat == .marlow || s.s.beat == .booth {
            await until("rooms", 5) { s.inRooms && !g.hud.loading && !s.black }
            g.begin(at: "upstairs", spot: "booth"); await pass(4); await snap("booth")
            g.touch(thing: "upstairs/booth.phone"); await until("her phone", 10) { s.screen == .maya }; await pass(4); await snap("her lock screen")
            let first = UserDefaults.standard.bool(forKey: "first")                 // -first YES: right at the first try
            if !first {
                for d in ["1", "2", "3", "4"] { s.press(d); await pass(0.2) }
                await pass(1.4); await snap("wrong"); await until("ready", 20) { s.subtitle == nil && s.digits.isEmpty }
                for d in ["1", "2", "2", "5"] { s.press(d); await pass(0.2) }
                await pass(2); await snap("wrong again"); await until("ready", 20) { s.subtitle == nil && s.digits.isEmpty }; await pass(1); await snap("the plain hint"); print("still locked:", !s.s.unlocked)
                s.screen = .none; await pass(1.5); await snap("phone put down"); let up = g.pitch; g.pitch = -0.85; await pass(0.6); await snap("looking down after it"); print("hands left in the air:", g.renderer.hands?.count ?? 0); g.pitch = up; _ = await walk(to: SIMD2(-7.3, 8.75), most: 12); g.touch(thing: "upstairs/jamb"); await pass(2.5); await snap("the door frame"); await until("said", 20) { s.quiet }
                g.touch(thing: "upstairs/booth.phone"); await pass(1.5)
            }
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
            await pass(4); await snap("sam"); await until("back to the car", 60) { stage.city!.roam.samAt != nil || s.s.beat == .drive }
            let r = stage.city!.roam; await pass(1); await snap("to the car")
            for _ in 0..<4 where !r.nearCar && r.way == .walking { let q = r.car.matrix * SIMD4<Float>(1.5, 0.1, 0, 1); _ = await walk(to: SIMD2(q.x, q.y), near: 0.9, most: 40) }
            if s.s.beat == .street { if !r.nearCar { print("! could not walk to the car") }; r.getIn() }; await until("both sit in it", 60) { s.s.beat == .drive }
        }
        if s.s.beat == .drive {
            await until("the car", 6) { stage.city != nil && !s.black }
            let r = stage.city!.roam
            await pass(2); await snap("in the car")
            if r.city.beside != nil {                                            // a look at who is in the other seat, talking
                r.rig.toward = SIMD2(1.25, -0.02); await pass(1.6); await snap("beside a"); await until("talking", 12) { s.subtitle?.who == "Sam" }; await pass(0.5); await snap("beside b"); await pass(0.4); await snap("beside c")
                r.rig.toward = SIMD2(0.7, -0.1); await pass(1.2); await snap("beside d"); r.rig.toward = nil
            } else { print("! nobody beside") }
            if UserDefaults.standard.bool(forKey: "sights") {                         // -sights YES: the horn, then past every place he has something to say about
                await until("quiet", 60) { s.quiet }; r.horn = true; await pass(0.4); r.horn = false; await until("he says so", 6) { s.subtitle?.who == "Sam" }; print("horn:", s.subtitle?.text ?? "nothing"); await snap("horn")
                let talked = clock + 420                                            // everything else he has to say first
                var asked = 0
                while clock < talked, s.s.done.count < Slice.Statement.allCases.count || !s.quiet { if s.choices { asked += 1; if asked == 3 { s.choose(.play); await pass(0.4); s.show(.speakers) } else { s.choose(asked == 4 ? .press : .go) } }; await tick() }
                print("talked out:", s.s.done.count, "quiet", s.quiet, "beat", s.s.beat)
                for (id, p, far, name) in Slice.sights {
                    var seen = false
                    for (k, turn) in (0..<24).map({ ($0, Float($0) * .pi / 4) }) where !seen && !s.s.said.contains(id) {
                        r.travel(to: p - SIMD2(sin(turn), cos(turn)) * far * [0.6, 0.85, 0.4][k / 8]); await until("the city there", 20) { r.black < 0.05 }
                        await until("he has thought", 30) { s.quiet }; for _ in 0..<270 where !s.s.said.contains(id) { await tick() }
                        let q = SIMD2(r.car.position.x, r.car.position.y), d = p - q; seen = s.s.said.contains(id)
                        print("  \(id) try \(k): \(Int(simd_length(d))) m off, \(Int((atan2(d.x, d.y) - r.car.yaw) * 57.3)) degrees, said \(seen), caption \(s.caption ?? "")")
                        if seen { await pass(0.6); await snap(name) }
                    }
                }
                exit(0)
            }
            let plan: [Slice.Way] = (UserDefaults.standard.string(forKey: "plan") ?? "") == "press" ? [.press, .go, .press, .press, .go, .press, .go] : [.go, .go, .play, .press]
            var k = 0
            let end = clock + 700
            // -crashes YES: every twenty seconds somebody is in the way, whatever is being said or asked just then. Nothing of the scene may be lost by it.
            let wild = UserDefaults.standard.bool(forKey: "crashes")
            var next = clock + 6, crashes = 0, bent = 0, cut = 0
            r.onCrash = { if case .hit(_, let k) = $0 { print(String(format: "%6.1f   * hit, %.1f m/s", clock, k)) } }
            func crash() async {
                crashes += 1; next = clock + 20
                let speaking = s.subtitle?.text, asked = s.choices, was = r.wreck!.metal.version, c = r.car, way = SIMD2(c.forward.x, c.forward.y) / max(0.1, simd_length(SIMD2(c.forward.x, c.forward.y)))
                let p = SIMD2(c.position.x, c.position.y), kinds: [Traffic.Kind] = [.sedan, .taxi, .bus, .police, .estate]
                r.traffic.clear(round: p, within: 25)
                r.traffic.put(kinds[crashes % kinds.count], at: p + way * 11, heading: atan2(way.y, way.x) + [1.5, 0.2, 3.0][crashes % 3])
                c.launch(SIMD3(way.x, way.y, 0) * [16, 20, 24][crashes % 3])
                await pass(0.5); if r.wreck!.metal.version != was { bent += 1 }
                print(String(format: "%6.1f   * crash %d, bent %@, said: %@, asked %@", clock, crashes, r.wreck!.metal.version != was ? "yes" : "no", speaking ?? "nothing", asked ? "yes" : "no"))
                if crashes < 5 { await snap("crash \(crashes)"); if r.city.beside != nil { r.rig.toward = SIMD2(1.1, -0.05); await pass(1.4); await snap("crash \(crashes) beside"); r.rig.toward = nil } }
                if asked, !s.choices, s.subtitle == nil { cut += 1; print("  ! the answers were gone") }
                if crashes % 3 == 0 {                                               // and then straight on, whatever is in the way
                    let from = r.car.position, helped = r.rescues; var t = 0
                    stage.city!.hud.drive.pose(steer: 0, throttle: 0.7); while t < 30 * 24, simd_distance(from, r.car.position) < 14, r.rescues == helped { await tick(); t += 1 }; stage.city!.hud.drive.pose(steer: 0, throttle: 0)
                    print(String(format: "%6.1f   * on again after %d s, helped %d", clock, t / 30, r.rescues - helped)); if t >= 30 * 24 { print("  ! it cannot go on") }
                }
            }
            while s.s.beat == .drive, clock < end {
                if wild, clock > next, r.way == .driving, r.black < 0.05 { await crash() }
                if s.choices {
                    if k < 6 { await snap("answer \(k)") }
                    let w = plan[k % plan.count]; k += 1
                    if w == .play { s.choose(.play); await pass(0.4); await snap("exhibits"); await pass(1.6); await snap("exhibits at rest"); s.show(s.s.caught ? .messages : .speakers) } else { s.choose(w) }
                }
                if s.s.done.count >= 3 || s.hint == "Go on up to the lookout.", simd_distance(SIMD2(r.car.position.x, r.car.position.y), SIMD2(-95.9, 389.3)) > 45 { stage.city!.go(to: .named("lookout")!); await pass(2); await snap("at the top") }
                if s.hint?.hasPrefix("There is something") == true, !s.s.heard.contains("seven") { await snap("her messages"); s.playSeven(); await pass(14) }
                await tick()
            }
            if wild { print("crashes:", crashes, "bent", bent, "answers lost", cut, "helped", r.rescues, "lamps", r.wreck!.harm.lamps[0], r.wreck!.harm.lamps[1]) }
            print("drive over:", s.s.beat, "caught", s.s.caught, "done", s.s.done.map(\.rawValue).sorted())
        }
        if s.s.beat == .lookout {
            await pass(9); await snap("lookout")
            await until("the tape", 70) { s.screen == .maya }; s.seek(5817); if !s.playing { s.toggle() }; await pass(5); await snap("tape late")
            await until("to the ring", 200) { s.black }; await until("title", 10) { s.title }; await pass(3); await snap("title")
            await until("the last card", 20) { s.closing }; await pass(2); await snap("the last card"); s.goOn()
            await until("free", 20) { !s.black }; await pass(3); await snap("free roam")
            s.menu = true; await photo("pause", SlicePause(slice: s)); s.menu = false
        }
        print("ends:", s.s.beat)
        Slice.forget()
        exit(0)
    }
}
