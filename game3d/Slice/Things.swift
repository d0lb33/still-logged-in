import Foundation
import UIKit
import simd

/// What one thing in the Marlow does when it is touched. The thing itself always answers. Jules says something the first time and something else the second,
/// and after that only the thing answers. A line is never spoken over anybody: if somebody is talking, or a phone is ringing, it is kept for the next touch.
struct Thing {
    var sound: String?, volume: Float = 1
    /// For the third touch, and for anybody playing without sound.
    var caption: String
    var lines: [String] = []
    /// Instead of the others, once that part of the recording has been heard.
    var late: (after: String, line: String)?
    /// Bends closer: how much nearer it looks, and for how long. Walking or looking away ends it.
    var close: Float = 0, hold = 5.0
    /// Picked up and turned in the hand.
    var lift: String?
    /// Steps of the game's own kind, for lights and the like.
    var steps: [Step] = []
    /// How long the thing has to itself before anything is said.
    var pause = 0.55

    private static func steps(_ json: String) -> [Step] { (try? JSONDecoder().decode([Step].self, from: Data(json.utf8))) ?? [] }

    static let all: [String: Thing] = [
        // The lobby
        "lobby/bell": .init(sound: "touch_bell", caption: "[Ding.]", lines: ["x.bell", "x.bell2"], late: ("fall", "x.bell3"), pause: 1.0),
        "lobby/counter": .init(sound: "touch_glass", caption: "[Knuckles on the glass counter.]", lines: ["x.counter", "x.counter2"], close: 1.3),
        "lobby/tv": .init(sound: "switch_light", caption: "[Click. The screen stays black.]", lines: ["x.tv", "x.tv2"], late: ("fall", "x.tv3"), close: 1.5),
        "lobby/fire.front": .init(sound: "touch_frame", caption: "[The frame settles on its nail.]", lines: ["j.fire", "x.front"], close: 2.0, hold: 8),
        "lobby/fire.paper": .init(sound: "touch_frame", caption: "[The frame settles on its nail.]", lines: ["x.paper", "x.paper2"], close: 2.2, hold: 9),
        "lobby/patch": .init(sound: "touch_chalk", volume: 0.7, caption: "[Clean paint, where a picture was.]", lines: ["x.patch", "x.patch2"], close: 1.8),
        "lobby/mirror": .init(sound: "cloth_jules", caption: "[Somebody very small looks back.]", lines: ["x.mirror", "x.mirror2"], close: 2.2),
        "lobby/sound.buttons": .init(sound: "touch_button", caption: "[Click.]", lines: ["x.sbuttons", "x.sbuttons2"], close: 1.7),
        "lobby/sounddesk": .init(sound: "touch_faders", caption: "[Seven faders, up and down.]", lines: ["x.desk", "x.desk2"], close: 1.3),
        "lobby/booth.button": .init(sound: "booth_mechanism", caption: "[The photo booth grinds, and gives up.]", lines: ["x.bbutton", "x.bbutton2"], close: 1.3, steps: steps(#"[{"light":"lobby","flicker":2.6}]"#), pause: 1.1),
        "lobby/booth.chute": .init(sound: "touch_frame", caption: "[The flap of the chute clacks.]", lines: ["x.chute", "x.chute2"], close: 1.7),
        "lobby/booth": .init(sound: "touch_sheet", caption: "[The curtain swings on its rings.]", lines: ["x.booth", "x.booth2"]),
        "lobby/reader": .init(sound: "door_card_accept", volume: 0.7, caption: "[The reader clicks. Green.]", lines: ["x.reader", "x.reader2"], close: 1.6, pause: 0.8),
        "lobby/door.manager": .init(sound: "door_front_stuck", caption: "[Locked.]", lines: ["x.manager", "x.manager2"], pause: 0.9),
        "lobby/door.cash": .init(sound: "door_front_stuck", caption: "[Locked.]", lines: ["x.cash"], pause: 0.9),
        "lobby/door.front0": .init(sound: "door_front_stuck", caption: "[Bolted, top and bottom.]", lines: ["x.bolted"], pause: 0.9),
        "lobby/door.front2": .init(sound: "door_front_stuck", caption: "[Bolted, top and bottom.]", lines: ["x.bolted"], pause: 0.9),
        "lobby/door.stalls": .init(sound: "door_palm", caption: "[Your hand stays on the door.]", lines: ["j.seats", "x.seats2"], late: ("speakers", "x.seats3")),
        // The stairs
        "upstairs/latch": .init(sound: "tape_flap", caption: "[The tape holds.]", lines: ["x.latch", "x.latch2"], close: 1.6),
        "upstairs/hoist": .init(sound: "touch_frame", caption: "[A tin sign, loose on one screw.]", lines: ["x.hoist", "x.hoist2"], close: 1.8, hold: 7),
        "upstairs/well": .init(sound: "touch_well", caption: "[A tick on the rail. The stairs answer, a long way down.]", lines: ["x.well", "x.well2"], late: ("fall", "x.well3"), pause: 0.9),
        "upstairs/mopsink": .init(sound: "touch_tap", caption: "[The tap squeals, spits, and drips.]", lines: ["x.sink", "x.sink2"], pause: 1.5),
        "upstairs/posters": .init(sound: "page_turn", caption: "[Stiff paper, rolled tight.]", lines: ["x.posters", "x.posters2"]),
        // The booth
        "upstairs/window": .init(sound: "touch_glass", caption: "[Knuckles on the port glass.]", lines: ["x.window", "x.window2"], late: ("fall", "x.window3")),
        "upstairs/projector": .init(sound: "touch_metal", caption: "[Warm iron.]", lines: ["x.projector", "x.projector2"], close: 1.2),
        "upstairs/gate": .init(sound: "touch_splice", volume: 0.7, caption: "[The gate opens and shuts. Empty.]", lines: ["x.gate", "x.gate2"], close: 1.9),
        "upstairs/projector2": .init(sound: "touch_sheet", caption: "[The sheet lifts, and falls back.]", lines: ["x.sheet", "x.sheet2"]),
        "upstairs/splicer": .init(sound: "touch_splice", caption: "[Clack.]", lines: ["x.splicer", "x.splicer2"], close: 1.8),
        "upstairs/loupe": .init(caption: "[Her loupe.]", lines: ["x.loupe", "x.loupe2"], lift: "booth.loupe", pause: 0.9),
        "upstairs/radio": .init(sound: "touch_wireless", caption: "[Two stations at once, and neither.]", lines: ["x.radio", "x.radio2"], close: 1.5, pause: 1.9),
        "upstairs/recorder": .init(sound: "touch_button", caption: "[A cassette recorder. The tape says “home, 2008”.]", lines: ["x.recorder", "x.recorder2"], lift: "booth.recorder", pause: 1.1),
        "upstairs/mug": .init(sound: "touch_mug", caption: "[Cold tea, half a mug.]", lines: ["x.mug", "x.mug2"], close: 1.8),
        "upstairs/lamp": .init(sound: "switch_light", caption: "[Click. Nothing.]", lines: ["x.lamp", "x.lamp2"]),
        "upstairs/trims": .init(sound: "touch_film", caption: "[Film ticks against its pegs.]", lines: ["x.trims", "x.trims2"], close: 1.3),
        "upstairs/corkboard": .init(sound: "paper", caption: "[Paper, on pins.]", lines: ["x.cork", "x.cork2"], close: 1.7, hold: 10),
        "upstairs/booth.buttons": .init(sound: "touch_button", caption: "[Click.]", lines: ["x.buttons", "x.buttons2"], close: 1.7),
        "upstairs/booth.intercom": .init(sound: "touch_handset", caption: "[No tone. You put it back.]", lines: ["x.phone", "x.phone2"], close: 1.4, pause: 0.6),
        "upstairs/shirt": .init(sound: "touch_shirt", caption: "[Soft old cotton.]", lines: ["x.shirt", "x.shirt2"], close: 1.3, pause: 0.9),
        "upstairs/cans": .init(sound: "touch_tins", caption: "[A film can slides back on its shelf.]", lines: ["x.cans", "x.cans2"], close: 1.3),
        "upstairs/switchboard": .init(sound: "breaker", caption: "[Every light on this floor comes on, and trips.]", lines: ["x.board", "x.board2"], steps: steps(#"[{"light":"upstairs","over":0.06,"flicker":0.5},{"wait":1.5},{"light":"upstairs","over":1.2}]"#), pause: 0.9),
        "upstairs/streamcam": .init(sound: "touch_glass", volume: 0.4, caption: "[A dark lens.]", lines: ["x.cam", "x.cam2"], close: 1.8),
        "upstairs/seats": .init(sound: "seat_creak", caption: "[One of the two squeaks.]", lines: ["x.row", "x.row2"], pause: 0.9),
        "upstairs/evidence": .init(sound: "paper", caption: "[An empty paper bag. “Balcony rail.”]", lines: ["x.bag"], late: ("fall", "x.bag3"), close: 1.9, hold: 8),
        "upstairs/sash": .init(sound: "touch_glass", volume: 0.8, caption: "[Rain, on the other side of the glass.]", lines: ["x.sash", "x.sash2"], close: 1.2),
        "upstairs/jamb": .init(sound: "touch_chalk", caption: "[Under every J, the same chalk: 9/28.]", lines: ["j.marks", "x.jamb2"], close: 2.4, hold: 60, pause: 1.2),
        "upstairs/policetape": .init(sound: "tape_flap", caption: "[Police tape.]", lines: ["x.ribbon"], late: ("fall", "x.ribbon3")),
        "upstairs/door.balcony": .init(sound: "door_balcony_stick", caption: "[You let go of the handle.]", lines: ["x.balcony", "x.balcony2"], late: ("fall", "x.balcony3"), pause: 0.9),
    ]
    /// One name for a door with two leaves, or for two pairs of the same doors.
    static func named(_ key: String) -> String { key.contains("/door.stalls") || key.contains("/door.house") ? "lobby/door.stalls" : key }
    static func about(_ key: String) -> Thing? { all[named(key)] }
}

/// What the last touch is still doing.
struct Touching {
    var look: (at: SIMD3<Float>, from: SIMD3<Float>, began: Double, until: Double)?
    var flash = 0.0, horn = false, jamb = false, caption = ""
}

@MainActor extension Slice {
    /// Nobody is talking, nothing rings, and there is nothing in the way of a word.
    var quiet: Bool { speech == nil && small == nil && !exchanging && line == .idle && !incoming && !playing && !black && !knowing && !choices && screen != .maya }
    /// The story is on, and Jules has something to say about its things.
    private var telling: Bool { !visiting && s.beat != .after }

    private func words(for t: Thing) -> String? {
        guard telling, quiet else { return nil }
        if let l = t.late, s.heard.contains(l.after) { return s.said.contains(l.line) ? nil : l.line }
        return t.lines.first { !s.said.contains($0) }
    }
    /// The thing answers at once. Then Jules, if there is anything left to say about it and nobody else is talking.
    func answer(_ key: String) -> Bool {
        guard let t = Thing.about(key) else { return false }
        let at = place(key)
        unnote(things.caption); things.caption = t.caption
        if let n = t.sound { game.play(n, at: at, volume: t.volume) }
        if !t.steps.isEmpty { things.flash = now + 0.75; game.run("touch", t.steps) }
        if let n = t.lift { let p = key.split(separator: "/"); game.lift(String(p[0]), n) }
        else if t.close > 0, let at { look(at: Thing.named(key) == "upstairs/jamb" ? SIMD3<Float>(at.x, at.y + 0.03, 8.96) : at, t.close, t.hold); things.jamb = key == "upstairs/jamb" }
        game.onBump?(0.4)
        guard let id = words(for: t) else { if speech == nil { note(t.caption, 2.4) }; return true }
        aside { [self] in
            try await wait(t.pause)
            guard speech == nil else { return }                       // the story had something to say first. This will keep
            try await once(id)
        }
        return true
    }
    private func place(_ key: String) -> SIMD3<Float>? {
        let p = key.split(separator: "/", maxSplits: 1).map(String.init)
        guard p.count == 2 else { return nil }
        if let u = game.world.places[p[0]]?.meta.uses.first(where: { $0.id == p[1] }) { return u.center }
        let f = SIMD3<Float>(sin(game.yaw), cos(game.yaw), 0)
        return game.at + f * 0.8 + SIMD3<Float>(0, 0, 1.1)
    }

    private func look(at p: SIMD3<Float>, _ near: Float, _ seconds: Double) {
        game.face(p, over: 0.7); game.zoomGoal = near
        things.look = (p, game.at, now, now + seconds)
    }
    private func lookAway() { things.look = nil; things.jamb = false; game.zoomGoal = 1 }
    /// Once a frame.
    func tend() {
        if let l = things.look {
            let to = simd_normalize(l.at - game.eye), f = SIMD3<Float>(sin(game.yaw) * cos(game.pitch), cos(game.yaw) * cos(game.pitch), sin(game.pitch))
            if now > l.until || !inRooms || screen == .maya || simd_distance(game.at, l.from) > 0.22 || now - l.began > 1.6 && simd_dot(to, f) < 0.9 { lookAway() }
        }
        // The horn is a thing to touch too.
        if let r = roam, r.horn != things.horn {
            things.horn = r.horn
            if r.horn, quiet {
                if s.beat == .car, !s.said.contains("x.horn") { aside { [self] in try await wait(0.5); try await once("x.horn") } }
                else if s.beat == .drive, r.passenger != nil, !s.said.contains("s.horn") { mark("s.horn"); remark("s.horn") }
            }
        }
    }
}
