import SwiftUI
import simd

/// "-storyTour FOLDER -beat after -talk YES": one answer with the story about, whose view then shows the words. "-cityTour FOLDER -beat talk": people in the street are asked, walked into and rained on, in the game itself, and filmed with its own subtitles, fifteen pictures a second. The people are put in place, what they do is theirs.
extension Tour {
    func runTalk() async {
        setvbuf(stdout, nil, _IOLBF, 0)
        if stage.slice == nil { stage.enterCity() }
        for _ in 0..<1200 where stage.city == nil { try? await Task.sleep(for: .milliseconds(50)) }
        guard let c = stage.city else { print("no city"); exit(1) }
        let r = c.roam, dt: Float = 1 / 30
        var clock: Float = 0, frames = 0, film = "", bad = 0
        func screen() -> some View { ZStack { CityScreen(stage: stage, game: game, city: c, story: false); if let s = stage.slice { SliceView(slice: s, city: true) } } }
        func step(_ t: Thumbs = Thumbs()) async {
            stage.advance(dt, t); clock += dt; frames += 1
            if !film.isEmpty, frames % 2 == 0 { await photo(String(format: "%@%05d", film, frames), screen()) }
            await Task.yield(); if frames % 6 == 0 { try? await Task.sleep(for: .milliseconds(4)) }
        }
        func toward(_ w: Walker?) -> (turn: Float, far: Float) { guard let w else { return (0, 99) }; let v = SIMD2(w.at.x, w.at.y) - r.at; return (remainder(atan2(v.x, v.y) - r.yaw, 2 * .pi), simd_length(v)) }
        func who(_ id: Int) -> Walker? { r.traffic.walkers.first { $0.id == id } }
        /// Somebody with this face stands there and goes that way along the street.
        func put(_ face: Int, _ x: Float, _ y: Float, _ way: Float) -> Int {
            guard let i = r.traffic.walkers.indices.filter({ r.traffic.walkers[$0].id % 10 == face - 1 }).max(by: { simd_distance(r.traffic.walkers[$0].at, r.eye) < simd_distance(r.traffic.walkers[$1].at, r.eye) }), let p = r.traffic.pavement(near: SIMD2(x, y)) else { print("nobody like that"); return -1 }
            let l = r.traffic.paths.links[p.link].length, up: Float = (r.traffic.paths.place(p.link, l).x - r.traffic.paths.place(p.link, 0).x) * way > 0 ? 1 : -1, id = r.traffic.walkers[i].id
            r.traffic.stage(i, link: p.link, s: p.s, way: up); r.crowd.stage(id); r.traffic.send(id, to: p.link, up > 0 ? l - 2 : 2); return id
        }
        r.crowd.talk.onSay = { print(String(format: "%.1f", clock), $0.id, $0.walker, $0.text) }
        func begin(_ p: SIMD2<Float>, facing: Float) async { film = ""; if r.way == .driving { r.getOut(); for _ in 0..<200 { await step() } }; r.stand(p, facing: facing); if r.shoulder { r.look() }; for _ in 0..<900 { await step(); if r.black < 0.02, frames % 150 == 0 { break } } }
        /// Goes after somebody and keeps them in the middle; near: how near.
        func follow(_ id: Int, _ near: Float, _ seconds: Float) async {
            let end = clock + seconds
            while clock < end { let (x, d) = toward(who(id)); var t = Thumbs(); t.look.x = simd_clamp(x * 0.1, -0.05, 0.05); if abs(x) < 0.7, d > near { t.walk = SIMD2(0, 0.9) }; await step(t) }
        }

        if let s = stage.slice, UserDefaults.standard.bool(forKey: "sam") {
            // "-beat street -talk YES -sam YES": across to Sam with strangers all round, touched without pause. Whoever belongs to the story is never talked over, and near him nobody says a word.
            func sam() -> SIMD2<Float>? { r.bystander.map { SIMD2($0.at.x, $0.at.y) } ?? r.samAt.map { SIMD2($0.x, $0.y) } }
            var before = false, once = 0, over = 0, close = 0, touched = 0, answered = 0, refused = [0, 0], broken = 0, was: String?, lines = 0, spoke = "", shot = 0
            func watch() async {
                let n = r.crowd.talk.now, busy = s.subtitle != nil || s.speech != nil || s.choices
                if let q = s.subtitle?.text, q != spoke { spoke = q; lines += 1; print(String(format: "%.1f STORY", clock), s.subtitle!.who) }
                // a story line begins between two pictures; the stranger must be silent by the next one
                let both = busy && (n != nil || s.subtitle != nil && s.passing != nil); if both { if before { over += 1 } else { once += 1 } }; before = both
                if let n, let w = who(n.walker), let p = sam(), simd_distance(SIMD2(w.at.x, w.at.y), p) < 12.5 { close += 1 }
                if was != nil, n == nil, busy { broken += 1 }; was = n?.text
                if busy, shot < 2, s.subtitle != nil { shot += 1; await photo("sam \(shot)", screen()); await photo("sam \(shot) tall", screen(), CGSize(width: 393, height: 852)) }
            }
            for _ in 0..<600 where sam() == nil { await step() }
            guard let there = sam() else { print("no Sam"); exit(1) }
            print("Sam is there; beat", s.s.beat.rawValue)
            for part in 0..<2 {
                // first round him, then twenty metres off, where they do answer until he speaks
                let far: Float = part == 0 ? 19 : 7, from = there + simd_normalize(SIMD2(there.x > -60 ? -1 : 1, 0.05)) * far
                r.stand(from, facing: atan2(there.x - from.x, there.y - from.y)); if r.shoulder { r.look() }
                for _ in 0..<60 { await step(); await watch() }
                let end = clock + (part == 0 ? 40 : 60); var next = clock, k = 0
                while clock < end {
                    if clock > next { next = clock + 1.1; k += 1
                        let side: Float = part == 0 ? (there.x > from.x ? -1 : 1) : (k % 2 == 0 ? 1 : -1); _ = put(1 + k * 3 % 10, r.at.x + side * 2, r.at.y, k % 2 == 0 ? 1 : -1); await step(); await watch()
                        if let w = r.traffic.walkers.min(by: { simd_distance(SIMD2($0.at.x, $0.at.y), r.at) < simd_distance(SIMD2($1.at.x, $1.at.y), r.at) }) {
                            let busy = s.subtitle != nil || s.speech != nil || s.choices; touched += 1
                            if r.crowd.touch(w.id), r.crowd.talk.now?.walker == w.id { answered += 1 } else if simd_distance(SIMD2(w.at.x, w.at.y), there) < 13 { refused[0] += 1 } else if busy { refused[1] += 1 }
                        } }
                    let v = there - r.at; var t = Thumbs(); t.look.x = simd_clamp(remainder(atan2(v.x, v.y) - r.yaw, 2 * .pi) * 0.1, -0.05, 0.05); if part == 1, simd_length(v) > 2.4 { t.walk = SIMD2(0, 0.7) }
                    await step(t); await watch()
                }
                print("part \(part): touched \(touched), answered \(answered), silent near him \(refused[0]), silent because the story speaks \(refused[1]), broken off \(broken), story lines \(lines); talked over \(over) steps, spoke near him \(close) steps")
            }
            print("one picture late:", once); print(over + close == 0 ? "all right" : "BAD"); exit(over + close == 0 ? 0 : 1)
        }
        if let s = stage.slice {
            await begin(SIMD2(-4, -3.6), facing: -.pi / 2)
            let one = put(5, -7.5, -3, 1); await follow(one, 1.7, 4)
            print("answered", r.speak(to: SIMD2(0.5, 0.45))); await follow(one, 1.7, 0.8)
            print("words in the story's view:", s.passing?.text ?? "none", "held back:", r.crowd.talk.taken)
            await photo("story", screen()); await photo("story-tall", screen(), CGSize(width: 393, height: 852))
            await follow(one, 1.7, 7); print("afterwards:", s.passing?.text ?? "none")
            exit(0)
        }
        // 1: asked again and again
        if !UserDefaults.standard.bool(forKey: "short") {                          // -short YES: without this
        await begin(SIMD2(-4, -3.6), facing: -.pi / 2)
        let old = put(5, -7.5, -3, 1); film = "a"
        await follow(old, 1.7, 4)
        for _ in 0..<5 { let had = r.crowd.talk.now; if !r.speak(to: SIMD2(0.5, 0.45)) { print(String(format: "%.1f no answer", clock)) }; if r.crowd.talk.now != nil, r.crowd.talk.now != had, c.said == nil { await step(); if c.said == nil { bad += 1; print("  BAD the words are not on the screen") } }; await follow(old, 1.7, 5.5) }
        }
        // 2: walked into
        await begin(SIMD2(-4, -3.6), facing: -.pi / 2)
        let other = put(9, -7.5, -3, 1); film = "b"
        await follow(other, 1.7, 4); r.speak(to: SIMD2(0.5, 0.45)); await follow(other, 1.5, 2.2)
        var hit: Float = -1, least: Float = 9; let till = clock + 6
        while clock < till, hit < 0 { let (x, d) = toward(who(other)); var t = Thumbs(); t.look.x = simd_clamp(x * 0.1, -0.05, 0.05); t.walk = SIMD2(0, 0.8); least = min(least, d); await step(t); if d < 0.6 { hit = clock } }
        for k in 0..<150 { let (x, d) = toward(who(other)); var t = Thumbs(); t.look.x = simd_clamp(x * 0.1, -0.03, 0.03); if k % 15 == 0 { print(String(format: "%.1f after the bump: %.2f m", clock, d)) }; if k == 45, d < 0.9 { bad += 1; print("  BAD still too near") }; await step(t) }
        if UserDefaults.standard.bool(forKey: "dry") {                              // -dry YES: ends here, with a turn round Jules under the bulbs
            film = ""; r.stand(SIMD2(1, -2), facing: .pi / 2); if !r.shoulder { r.look() }; for _ in 0..<90 { await step() }
            for k in 0..<4 { await photo("jules \(k)", screen()); for _ in 0..<24 { var t = Thumbs(); t.look.x = .pi / 2 / 24; await step(t) } }
            print(bad == 0 ? "all right" : "\(bad) BAD"); exit(bad == 0 ? 0 : 1)
        }
        // 3: a downpour
        await begin(SIMD2(-19, -4.4), facing: 1.45)
        _ = put(4, -12.5, -3, -1); _ = put(1, -7, -3, -1); film = "c"
        for k in 0..<270 { if k == 60 { r.crowd.weather = { _ in .init(rain: 1.7) } }; await step() }
        print(bad == 0 ? "all right" : "\(bad) BAD"); exit(bad == 0 ? 0 : 1)
    }
}
