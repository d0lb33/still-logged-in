import Foundation
import QuartzCore
import SwiftUI
import UIKit
import simd

/// One spoken line, as tools/audio/voices.py wrote it.
struct Spoken: Decodable {
    struct Word: Decodable { let text: String, at: Double, to: Double }
    let who: String, `where`: String?, seconds: Double, spoken: Double, words: [Word], mouth: [Float]
    /// Seconds from the end of an earlier line's sound to the beginning of this one's, as it was acted; "*": after any other. Less than nothing: it begins before the other is done.
    let gap: [String: Double]?
    func after(_ id: String) -> Double? { gap.flatMap { $0[id] ?? $0["*"] }.map { max(-0.35, $0) } }
    static let all: [String: Spoken] = {
        guard let u = Bundle.main.url(forResource: "voices", withExtension: "json"), let d = try? Data(contentsOf: u), let b = try? JSONDecoder().decode([String: Spoken].self, from: d) else { return [:] }
        return b
    }()
}

/// The first fifteen minutes: the car, the Marlow, the booth, the street, the drive, the lookout. It runs the rooms and the city by its own rules.
/// Nothing here times out. A scene is a plain list of things that happen, on a clock that stops when the game is paused.
@MainActor final class Slice: ObservableObject, Director {
    enum Beat: String, Codable, CaseIterable { case car, marlow, booth, street, drive, lookout, after }
    enum Statement: String, Codable, CaseIterable { case message, right, happy, desk }
    enum Way { case go, press, play }
    enum Exhibit: String, CaseIterable, Identifiable { case fall, back, speakers, messages, voicemail; var id: String { rawValue } }
    struct Saved: Codable {
        var beat = Beat.car, battery = 6, calls = 0, rang = false, declined = false, crossed = false, dark = false, unlocked = false
        var heard: Set<String> = [], done: Set<Statement> = [], said: Set<String> = [], caught = false, gone = false, rode = false, t = 0.0
        var called: Int?                                         // and when Sam rang it
        var clock: Int?                                          // minutes past eleven on her phone: it never goes back
        var up: Bool?                                            // he got out at the lookout: they need not be sent there again
        var down: Bool?                                          // out of the cinema again, with the phone
    }
    enum Screen: Equatable { case none, jules, maya }
    enum Line: Equatable { case idle, calling, declined }
    struct Subtitle: Equatable {
        var who: String, text: String
        /// What the voice comes out of, when it is not the person: a phone, a recording.
        var on = ""
        /// What the screen calls the speaker.
        var name: String { who.isEmpty || on.isEmpty ? who : "\(who), \(on)" }
    }

    @Published private(set) var s = Saved()
    @Published var screen = Screen.none
    @Published private(set) var line = Line.idle
    @Published private(set) var subtitle: Subtitle?
    @Published var passing: Subtitle?                       // what a stranger in the street says: only while nobody of the story does (city/CrowdTalk.swift)
    @Published private(set) var caption: String?
    @Published private(set) var hint: String?                  // what is to be done now
    @Published private(set) var tip: String?                   // the same as the glass shows it: once, for a while, and never over anything said
    @Published private(set) var ripples = 0
    @Published private(set) var side = Side.ahead
    @Published private(set) var window = false                 // it can be wound down
    @Published private(set) var wound = false
    @Published private(set) var black = true
    @Published private(set) var title = false
    @Published private(set) var incoming = false               // Sam is ringing
    @Published private(set) var picked = false                 // and has been answered
    @Published private(set) var choices = false
    @Published private(set) var presses = true                 // he can still be pressed on this one
    @Published private(set) var standing: Subtitle?           // what he said last. It stays said until it is answered.
    @Published var showing = false                             // the list of things to play him
    @Published private(set) var t = 0.0
    @Published private(set) var playing = false
    private var resumes = false                              // it ran when the game was put aside
    @Published private(set) var tries = 0
    @Published private(set) var digits = ""
    @Published var menu = false

    let game: Game
    weak var stage: Stage?
    /// The phones, as things in somebody's hand.
    private(set) lazy var handset = Handset(self)
    func putAway() { if showing { showing = false } else { screen = .none } }
    let ear: Ear?
    let maya = Recording.maya
    private(set) var now = 0.0
    private var waits: [(id: Int, ready: () -> Bool, go: CheckedContinuation<Void, Error>)] = [], waitID = 0
    private var scene: Task<Void, Never>?
    private(set) var small: Task<Void, Never>?
    var things = Touching()
    private let file: URL?
    private(set) var speech: (id: String, line: Spoken, began: Double)?      // began: when its sound began, or would have, had it been said from the start
    var log: ((String) -> Void)?

    /// Only looking round, from "Explore the city": no story, and nothing is kept.
    let visiting: Bool

    init(game: Game, file: URL? = Slice.file, visiting: Bool = false) {
        self.game = game
        self.visiting = visiting
        self.file = file
        ear = try? Ear(alone: false)
        if let file, let d = try? Data(contentsOf: file), let k = try? JSONDecoder().decode(Saved.self, from: d) { s = k }
        if visiting { s.beat = .after; s.crossed = true }
        game.director = self
        game.hud.hasTorch = true
        t = s.t
    }
    static let file = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent(UserDefaults.standard.string(forKey: "playBeat") != nil ? "voicemail-try.json" : UserDefaults.standard.string(forKey: "storyTour").map { "voicemail-tour-\(URL(fileURLWithPath: $0).lastPathComponent).json" } ?? "voicemail.json")
    static var started: Bool { FileManager.default.fileExists(atPath: file.path) }
    static func forget() { try? FileManager.default.removeItem(at: file) }
    func keep() {
        s.t = t
        guard let file else { return }
        try? FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? JSONEncoder().encode(s).write(to: file, options: .atomic)
    }
    func set(_ change: (inout Saved) -> Void) { change(&s); keep() }
    func keep(clock: Int) { s.clock = clock; if incoming, s.called == nil { s.called = clock } }

    // MARK: the clock

    /// Nothing moves behind the pause menu, or behind the city's map.
    var paused: Bool { menu || roam == nil && !inRooms || stage?.city?.paused == true }
    private var held = false
    func update(_ dt: Float) {
        if paused != held { held = paused; ear?.hold(held); if held { resumes = playing; playing = false } else if let c = clipping { ear?.play(from: c.at + now - c.began, 0.9) } else if resumes, !playing, tapeOpen, !ending { toggle() }; if !held { resumes = false } }
        ear?.quiet = !game.settings.sound
        guard !paused else { return }
        now += Double(dt)
        let ready = waits.filter { $0.ready() }.map(\.id)
        for id in ready { if let i = waits.firstIndex(where: { $0.id == id }) { waits.remove(at: i).go.resume() } }
        offer(dt)
        tips(Double(dt))
        speak()
        tape(Double(dt))
        ride(dt)
        light(dt)
        score(dt)
        tend()
        if let c = game.renderer.city { weather(dt, c.rain.weather, game.renderer.lightning, skyWatch) }
    }
    private let skyWatch = SkyWatch()
    func until(_ ready: @escaping () -> Bool) async throws {
        try Task.checkCancellation()
        waitID += 1; let id = waitID
        try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { (c: CheckedContinuation<Void, Error>) in
                if Task.isCancelled { c.resume(throwing: CancellationError()) } else { self.waits.append((id: id, ready: ready, go: c)) }
            }
        } onCancel: { Task { @MainActor in self.forget(id) } }
    }
    private func forget(_ id: Int) { if let i = waits.firstIndex(where: { $0.id == id }) { waits.remove(at: i).go.resume(throwing: CancellationError()) } }
    func wait(_ seconds: Double) async throws { let end = now + seconds; try await until { [unowned self] in self.now >= end } }
    private func run(_ body: @escaping () async throws -> Void) { scene?.cancel(); scene = Task { try? await body() } }
    func aside(_ body: @escaping () async throws -> Void) { small?.cancel(); turn += 1; let mine = turn; small = Task { try? await body(); if turn == mine { small = nil } } }
    private var turn = 0, noted = 0

    // MARK: talking

    /// Says a line and waits for the end of it. The rest of the world steps back a little.
    /// One at a time, whoever it is. What belongs to a talk waits only for its own turn; everybody else waits until the whole talk is over.
    /// A line of the talk in the car that is broken off, by a crash or because Jules gets out, is taken up again where that piece of it began.
    func say(_ id: String, _ after: Double = 0.35, early: Double = 0) async throws {
        guard let l = Spoken.all[id] else { log?("! no line \(id)"); return }
        let part = Talk.part, sam = l.who == "Sam" && beyond?.city.beside != nil
        var from = 0.0, sounds = due
        due = nil
        if let d = sounds { let d = d - (sam ? 0.35 : 0); try await until { [self] in now >= d || jolt != nil } }
        if part != .none, let j = jolt { jolt = nil; if now - j < 2.5 { sounds = nil; try await outcry() } }
        while true {
            let was = now
            if l.who == "Sam" { try await faced() }
            try await floor(part); if now - was > 0.5 { sounds = nil }
            guard let at = try await utter(id, l, from, at: sounds, early: early) else { break }
            sounds = nil
            if part == .remark { heard?(.init(.dropped, id, at, part)); if jolt != nil { jolt = nil; try await outcry() }; throw Talk.Dropped() }
            from = at
            if jolt != nil { jolt = nil; try await outcry() }
        }
        try await wait(after)
    }
    /// Several, one after the other. Between two that were acted together the pause is the one that was acted; else it is the one given here.
    private func lines(_ run: [(String, Double)]) async throws {
        defer { due = nil }
        for (i, x) in run.enumerated() {
            let gap = i + 1 < run.count ? Spoken.all[run[i + 1].0]?.after(x.0) : nil
            try await say(x.0, gap == nil ? x.1 : 0, early: max(0, -(gap ?? 0)))
            if let gap { due = now + max(0, gap) }
        }
    }
    /// His head came while he was speaking already: his mouth goes on where his voice is.
    private func catchUp() {
        guard let p = speech, p.line.who == "Sam", talk?.id != p.id || talk?.zero != p.began, beyond?.city.beside != nil else { return }
        talk = .init(id: p.id, zero: p.began, cut: nil, from: max(0, now - p.began) + 0.35)
    }
    /// Until Sam's face is there. If it never comes he speaks all the same.
    private func faced() async throws {
        guard beyond?.samComes == true, !tired else { return }
        let t = CACurrentMediaTime(); try await until { [self] in beyond?.samComes != true || CACurrentMediaTime() - t > 8 }
        if beyond?.samComes == true { tired = true }                      // once is enough
    }
    private var tired = false
    private var due: Double?, only: (() -> Bool)?
    /// Until it is this one's turn. In the car also until both of them sit in it.
    private func floor(_ part: Talk.Part) async throws {
        while true {
            if part != .none, !aboard {
                if part == .remark { throw Talk.Dropped() }
                try await until { [self] in aboard }; try await wait(1.5); continue
            }
            // Two may have waited for the same silence. Whoever wakes second finds it taken and waits again.
            if part == .talk, let only, !only() { try await until { only() }; try await wait(0.4); continue }
            if speech == nil, part != .none || !exchanging { return }
            try await until { [self] in speech == nil && (part != .none || !exchanging) }
        }
    }
    /// The line itself, from there on. Nil when it was said to its end, else where to take it up again.
    private func utter(_ id: String, _ l: Spoken, _ from: Double, at sounds: Double? = nil, early: Double = 0, firm: Bool = false) async throws -> Double? {
        uttered += 1; let mine = uttered, part = Talk.part, sam = l.who == "Sam" && (beyond?.city.beside != nil || beyond?.samComes == true), lead = max(0, sounds.map { $0 - now } ?? (sam ? 0.35 : 0))
        log?("  \(l.who): \(l.words.map(\.text).joined(separator: " "))" + (from > 0 ? String(format: "  (again, from %.1f s)", from) : ""))
        heard?(.init(.began, id, from, firm ? .cry : part))
        if l.who == "Sam", s.beat == .drive, !firm, !asking, let w = l.words.last(where: { !$0.text.isEmpty }) { said = .init(who: "Sam", text: w.text) }
        // The face starts before the voice does: a breath, and the first shape of the mouth.
        speech = (id, l, now + lead - from)
        if sam { talk = .init(id: id, zero: now + lead - from, cut: nil, from: from) }
        do {
            if lead > 0 { try await wait(lead) }
            if uttered == mine {
                aim(); ear?.speak(id, side: pan, loud, from: from, over: overlap); overlap = early > 0
                game.sound?.hush(l.who == "Jules" ? 0.47 : 0.57)
                if UIAccessibility.isVoiceOverRunning, !game.settings.sound { UIAccessibility.post(notification: .announcement, argument: l.words.map(\.text).joined(separator: " ")) }
                let end = now + l.spoken - from - early
                try await until { [self] in now >= end || end - now > 0.4 && part != .none && (!inside || !firm && jolt != nil) }
                if now < end {                                                            // broken off
                    let u = l.spoken - early - (end - now), piece = max(from, (l.words.last { $0.at <= u && !$0.text.isEmpty }?.at ?? 0) - 0.08), again = l.spoken < 1.2 || u < 0.4 || piece < 0.3 ? 0 : piece
                    if talk?.id == id { talk?.cut = now }
                    ear?.quieten(); hushed(); heard?(.init(.cut, id, u, firm ? .cry : part))
                    overlap = false
                    return again
                }
            }
        } catch { if talk?.id == id { talk?.cut = now }; if uttered == mine { ear?.quieten(); hushed() }; heard?(.init(.dropped, id, 0, part)); throw error }
        hushed(); heard?(.init(.ended, id, l.spoken - early, firm ? .cry : part))
        return nil
    }
    private(set) var talk: Lips.Talk?
    private var uttered = 0, overlap = false                                             // the last line's tail goes on under the next one
    /// For the tests: every line's beginning and end.
    var heard: ((Talk.Heard) -> Void)?
    /// Somebody is in the middle of a talk: a question, what is answered, and all that follows from it. Nobody else gets a word in, not even in its silences.
    private(set) var exchanging = false
    private func exchange(_ body: () async throws -> Void) async throws {
        while exchanging || speech != nil { try await until { [self] in !exchanging && speech == nil } }
        exchanging = true; heard?(.init(.opened, "", 0, .talk))
        defer { exchanging = false; spoke = now; jolt = nil; heard?(.init(.closed, "", 0, .talk)) }
        try await Talk.$part.withValue(.talk) { try await body() }
    }
    private func hushed() { speech = nil; subtitle = nil; game.sound?.hush(0) }
    func once(_ id: String) async throws { guard !s.said.contains(id) else { return }; set { $0.said.insert(id) }; try await say(id) }
    private var pan: Float = 0, loud: Float = 1
    /// Sam is somewhere. Turn your head and he stays there.
    private func aim() {
        (pan, loud) = (0, 1)
        guard speech?.line.who == "Sam", let r = beyond else { return }
        if r.way == .driving, r.samAt == nil { (pan, loud) = r.outside ? (r.seatBearing * 0.35, 0.85) : (sin(1.2 - r.look2.x) * 0.55, 1); return }
        guard let b = r.samAt ?? r.bystander?.at else { return }
        let d = SIMD2(b.x, b.y) - r.at, l = simd_length(d)
        pan = sin(atan2(d.x, d.y) - r.yaw) * 0.65; loud = simd_clamp(5.5 / max(3.5, l), 0.25, 1)
    }
    private func speak() {
        guard let p = speech else { return }
        let u = now - p.began, w = p.line.words.last { $0.at <= u + 0.05 && u < $0.to + 0.45 }, next = w.map { Subtitle(who: p.line.who, text: $0.text, on: p.line.where == "phone" ? "voicemail" : p.line.where == "line" ? "on the phone" : "") }
        if subtitle != next { subtitle = next }
        aim(); ear?.turn(pan, loud)
    }
    /// How far Sam's mouth is open, and how round, this instant.
    private var mouth: (open: Float, round: Float) {
        guard let p = speech, p.line.who == "Sam" else { return (0, 0) }
        let i = Int((now - p.began) * 30) * 2
        return i >= 0 && i + 1 < p.line.mouth.count ? (p.line.mouth[i], p.line.mouth[i + 1]) : (0, 0)
    }
    func note(_ c: String, _ seconds: Double = 3) { caption = c; noted += 1; let mine = noted; Task { try? await wait(seconds); if noted == mine { caption = nil } } }
    func unnote(_ c: String) { if caption == c { caption = nil; noted += 1 } }
    func advise(_ h: String?) { if hint != h { hint = h; if let h, !h.hasPrefix("Drive"), now - (tipped[h]?.last ?? -99) > 25 { tipped[h] = nil } } }
    private var tipped: [String: (seen: Double, last: Double)] = [:]
    private func tips(_ dt: Double) {
        var new: String?
        if let h = hint, subtitle == nil, caption == nil, !choices, speech == nil, !playing || screen != .maya {
            var k = tipped[h] ?? (0, now)
            if k.seen >= 7, s.beat != .drive, s.beat != .lookout, now - k.last > 45 { k.seen = 0 }            // on foot somebody may have lost the thread
            if k.seen < 7 { new = h; k = (k.seen + dt, now); tipped[h] = k }
        }
        if tip != new { tip = new }
    }

    func mark(_ id: String) { set { $0.said.insert(id) } }
    /// Words over the black, before there is anywhere to put a caption.
    private func shown(_ c: String?) { subtitle = c.map { Subtitle(who: "", text: $0) } }

    // MARK: where we are

    /// The street, while it has the player. It may stand outside for longer than that.
    var roam: Roam? { stage?.act == .city ? stage?.city?.roam : nil }
    private var beyond: Roam? { stage?.city?.roam }
    var inRooms: Bool { stage?.act == .playing && game.room != "" }
    /// From the title, or after quitting.
    func begin() {
        black = true; screen = .none; title = false; choices = false; showing = false; line = .idle; incoming = false
        switch s.beat {
        case .car: stage?.city(for: self)
        case .marlow: enterRooms(s.dark ? "upstairs" : "lobby", s.dark ? "landing" : "entrance")
        case .booth: enterRooms("upstairs", "booth")
        case .street where !(s.down ?? false): enterRooms("upstairs", "booth")                 // still upstairs: the way down belongs to it
        default: stage?.city(for: self)
        }
    }
    func end() { scene?.cancel(); small?.cancel(); quieten(); ear?.pause(); ear?.quieten(); ear?.hangUp(); playing = false; keep() }

    /// The city is open round us.
    func arrived(in r: Roam) {
        r.own = s.beat != .after; handset.open()
        switch s.beat {
        case .car:
            r.park(near: SIMD2(3, -4.5)); r.sit(cold: true); run(car)
        case .marlow, .booth:
            run(back)
        case .street:
            r.openSam(game.renderer.shelf.folder.deletingLastPathComponent().appendingPathComponent("people/sam"))
            r.park(near: SIMD2(6, -4.5)); r.stand(SIMD2(0, -3.6), facing: .pi); run(street)
        case .drive:
            r.openSam(game.renderer.shelf.folder.deletingLastPathComponent().appendingPathComponent("people/sam"))
            if !s.rode { r.park(near: SIMD2(6, -4.5)) }
            r.sit(); run(drive)
        case .lookout: run(lookout)
        case .after:
            if cameOut { r.stand(SIMD2(0, -3.6), facing: .pi) }                                // out of the doors, wherever the city was last left
            black = false; advise(nil)
        }
    }
    private func back() async throws { black = false; advise("The Marlow is where her phone is.") }

    // MARK: walking in and out

    /// Out in the street, or on the step: the next time a foot is set in the lobby, it is an arrival.
    private var out = true, across = false
    private func power() {
        for f in ["key.front", "phone"] { game.store.send(.flag(f)) }
        game.store.send(s.beat == .after ? .unflag("power.off") : .flag("power.off"))
    }
    /// The lobby is about to be looked into from the street. It has to be as the story left it.
    func ready() { power() }
    /// The rooms have the player now, a step before the doors.
    func atTheDoors() { power(); black = false; out = true; if !visiting { handset.open() } }
    /// The city has come up behind somebody who is indoors.
    func stands(_ r: Roam) {
        r.own = s.beat != .after
        if s.beat != .after, !s.rode { r.park(near: SIMD2(6, -4.5)) }
        if s.beat == .drive, !s.gone { r.passenger = .init(thing: Roam.seat); r.sam.sit() }
        r.stand(SIMD2(0, -3.6), facing: .pi)
    }
    /// The same as `goInside`, with one's own hand on the door.
    private func walkedIn() {
        guard out else { return }
        out = false
        screen = .none; advise(nil)
        if s.beat == .car { set { $0.beat = .marlow } }
        if s.beat == .marlow { run { [self] in try await marlow(walked: true) } }
    }
    /// The same as `outside`, and the street is already there.
    private func walkedOut() {
        guard !out else { return }
        out = true; cameOut = true
        if s.beat == .booth { set { $0.beat = .street } }
        if s.beat == .street { set { $0.down = true } }
        guard let r = beyond else { return }
        r.own = s.beat != .after
        switch s.beat {
        case .street:
            guard !across else { return }
            r.openSam(game.renderer.shelf.folder.deletingLastPathComponent().appendingPathComponent("people/sam"))
            if simd_distance(SIMD2(r.car.position.x, r.car.position.y), SIMD2(0, -4.5)) > 30 { r.park(near: SIMD2(6, -4.5)) }
            run(street)
        case .marlow: run(back)
        case .after: advise(nil)
        default: break
        }
    }
    /// Through the glass doors, by the button: the way in when the lobby could not be fetched in time.
    func goInside() {
        guard s.declined || s.beat == .after else { return }
        black = true
        if s.beat == .car { set { $0.beat = .marlow } }
        enterRooms("lobby", "entrance")
    }
    private func enterRooms(_ room: String, _ spot: String) {
        screen = .none; advise(nil)
        power(); out = false; handset.open()
        stage?.rooms(for: self, room, spot)
        switch s.beat {
        case .booth: run(booth)
        case .after: run(visit)
        case .street: run { [self] in try await until { [self] in inRooms }; try await wait(0.6); black = false; advise("Go down to the street.") }
        default: run { [self] in try await marlow(walked: false) }
        }
    }
    private func visit() async throws { try await until { [self] in inRooms }; try await throughTheDoors(stuck: false) }
    /// The front doors are heard, and when it is light again you are on the carpet with them behind you.
    private func throughTheDoors(stuck: Bool) async throws {
        if stuck { ear?.fx("door_front_stuck_1", 0.8); try await wait(1.1); ear?.fx("door_front_stuck_2", 0.8); try await wait(0.7); try await once("j.lift") }
        ear?.fx("door_front_open_1", 0.8); try await wait(0.9)
        black = false
        try await wait(0.7); ear?.fx("door_front_close", 0.7)
    }
    private var cameOut = false
    private func outside() {
        black = true; cameOut = true; out = true
        if s.beat == .booth { set { $0.beat = .street } }
        if s.beat == .street { set { $0.down = true } }
        stage?.city(for: self)
    }

    // MARK: the score

    /// Under everything, and never while somebody is about to be heard. It follows where the story is, so it is right after a Continue too.
    private var cue = "", tense = 0.0, mixed = ""
    private func score(_ dt: Float) {
        guard let sound = game.sound else { return }
        let stems = Sets.of(sound).stems
        stems.talk = speech == nil ? 0 : 1
        let want: String
        switch s.beat {
        case .car: want = s.declined && !black ? "car" : ""
        case .marlow: want = s.crossed && !s.dark && game.room == "upstairs" ? "stairs" : ""
        case .drive: want = black ? cue : "drive"
        default: want = ""
        }
        if want != cue {
            if cue == "car" { sound.music(nil, fade: 3) } else if cue == "stairs" { stems.stop(1.2) } else if cue == "drive" { stems.stop(5) }
            cue = want; mixed = ""
            switch want {
            case "car": sound.music("score_car", fade: 8)
            case "stairs": stems.play(["score_stairs_1", "score_stairs_2", "score_stairs_3"])
            case "drive": stems.play(["score_drive_floor", "score_drive_calm", "score_drive_pressed", "score_drive_broken"])
            default: break
            }
        }
        var mix = ""
        if cue == "stairs" { let z = game.at.z; mix = z < 2.6 ? "1" : z < 5.4 ? "2" : "3" }
        if cue == "drive" {
            if hard > 1 || choices { tense = now + 14 }
            mix = s.gone ? "floor" : s.caught || broken ? "broken" : now < tense ? "pressed" : soft > 12 ? "calm" : "floor"
        }
        guard mix != mixed else { return }
        mixed = mix
        switch mix {
        case "1": stems.mix(["score_stairs_1": 1], over: 5)
        case "2": stems.mix(["score_stairs_1": 1, "score_stairs_2": 1], over: 8)
        case "3": stems.mix(["score_stairs_1": 1, "score_stairs_2": 1, "score_stairs_3": 1], over: 8)
        case "floor": stems.mix(["score_drive_floor": 1], over: 8)
        case "calm": stems.mix(["score_drive_floor": 1, "score_drive_calm": 1], over: 10)
        case "pressed": stems.mix(["score_drive_floor": 1, "score_drive_pressed": 1], over: 6)
        case "broken": stems.mix(["score_drive_floor": 0.7, "score_drive_broken": 1], over: 9)
        default: break
        }
    }
    private func quieten() { guard let sound = game.sound else { return }; Sets.of(sound).stems.stop(0.5); sound.music(nil, fade: 0.5); cue = ""; mixed = "" }

    // MARK: 1. The car

    private func car() async throws {
        if !s.rang {
            try await wait(1.6)
            // Black. The line rings; she answers the only way she can.
            shown("[You are calling Maya.]"); ear?.line("line_ringing"); try await wait(4.4); shown(nil)
            try await say("vm", 0.2)
            shown("[Beep.]"); ear?.line("line_beep"); try await wait(1.9); shown(nil)
            ear?.line("line_declined", 0); black = false
            try await wait(2.4)
            screen = .jules
            try await wait(1)
        } else { black = false; screen = .jules }
        if !s.declined { advise("Call her."); try await until { [self] in s.declined }; advise(nil); try await wait(1.4); screen = .jules; try await say("j.who"); try await wait(0.8) }      // with “Call declined” in front of them
        screen = .none
        advise("Get out and go to the Marlow’s doors.")
        // The key is talked about when it comes out of the pocket.
        try await until { [self] in roam?.way == .walking && speech == nil }
        guard !s.said.contains("j.key") else { return }
        try await wait(0.7); ear?.fx("keys_1", 0.8); note("[Keys.]", 1.6); try await wait(1.0); try await once("j.key")
    }
    func wind() { wound.toggle(); if hint == "Wind the window down." { advise(nil) }; game.play("car_door_open", volume: 0.18) }

    // MARK: calling her

    var canCall: Bool { line == .idle && !s.dark && [.car, .marlow].contains(s.beat) }
    /// The one from the car is heard ringing inside, and then somebody turns it off. In the Marlow it rings long enough to be found.
    func call() {
        guard canCall else { return }
        line = .calling
        set { $0.battery = max(1, $0.battery - 1); $0.calls += 1 }
        let declines = s.beat == .car && !s.declined
        aside { [self] in
            do {
                try await wait(0.9)
                for n in 0..<(s.beat == .marlow ? 10 : 4) {
                    if declines, n == 3 { ear?.hangUp(); ear?.line("line_declined"); line = .declined; UINotificationFeedbackGenerator().notificationOccurred(.error); set { $0.declined = true }; try await wait(3.2); line = .idle; return }
                    ear?.line("line_ringing", screen == .none ? 0.35 : 0.8)
                    if declines, n == 1 {
                        try await wait(0.7); ring(); note("[A phone is ringing inside the Marlow.]"); window = true; set { $0.rang = true }; advise(wound ? nil : "Wind the window down.")
                        try await wait(1.3); try await say("j.inside", 0.9)
                    } else if s.beat == .marlow, n > 0, game.room == "upstairs", !s.said.contains("j.where") {      // they ask her, while she rings
                        try await wait(0.7); ring(); try await wait(2.2); try await once("j.where"); try await wait(0.7)
                    } else if s.beat != .car || n > 0 { try await wait(0.7); ring(); try await wait(3.7) } else { try await wait(4.4) }
                }
                // Once in this building is enough. After that they do what everybody does.
                if s.beat == .marlow, s.said.contains("vm.marlow") { ear?.line("line_declined", 0.4); note("[Her voicemail. You hang up before she speaks.]"); try await wait(1.2) }
                else {
                    if s.beat == .marlow { mark("vm.marlow") }
                    try await say("vm", 0.1)
                    ear?.line("line_beep"); try await wait(0.9)
                }
                line = .idle
                if s.battery <= 1, s.beat == .marlow { advise("One percent. It’s upstairs.") }
            } catch { line = .idle; ear?.hangUp() }
        }
    }
    func hangUp() { guard line == .calling else { return }; small?.cancel(); ear?.quieten(); hushed(); ear?.hangUp(); line = .idle; if s.beat == .car, !s.declined { advise("Call her.") } }

    /// Her phone, from wherever Jules is. Louder and clearer the nearer it gets, and always from the way to go.
    private func ring() {
        var name = "ring_0_street", at = SIMD3<Float>(-7.8, 9.95, 8.4), from = SIMD3<Float>(), yaw: Float = 0, v: Float = 1
        if let r = roam { from = SIMD3<Float>(r.at, 1.6); if r.way == .driving { from = r.car.position; yaw = r.car.yaw + r.look2.x } else { yaw = r.yaw }; v = simd_length(SIMD2<Float>(from.x, from.y)) > 45 ? 0 : wound || r.way == .walking ? 1 : 0.42 }
        else {
            from = game.at; yaw = game.yaw
            if game.room == "lobby" { name = "ring_1_lobby"; at = SIMD3<Float>(6.3, 4.9, 1.4) }
            else if game.room == "upstairs" { if from.z < 5.2 { name = "ring_2_stairs"; at = SIMD3<Float>(6.2, 6.7, from.z + 3) } else if from.x > 2 { name = "ring_3_landing"; at = SIMD3<Float>(1.35, 6.75, 7.6) } else { name = "ring_4_booth" } }
        }
        guard v > 0 else { return }
        var b = atan2(at.x - from.x, at.y - from.y) - yaw; b -= 2 * .pi * (b / (2 * .pi)).rounded()
        side = abs(b) < 0.5 ? .ahead : b < 0 ? .left : .right
        ear?.ring(name, side: max(-1, min(1, sin(b))), v)
        // On the stairs the music answers it, a little higher each floor.
        if cue == "stairs", let sound = game.sound {
            let n = from.z < 2 ? 1 : from.z < 4.6 ? 2 : from.z < 6.9 ? 3 : 4
            Task { [weak self] in try? await self?.wait(2.45); if self?.cue == "stairs" { sound.play("score_ring_\(n)") } }
        }
        ripples += 1
        if game.settings.haptics { UIImpactFeedbackGenerator(style: .soft).impactOccurred(intensity: 0.8) }
    }

    // MARK: 2. The Marlow

    private func marlow(walked: Bool) async throws {
        try await until { [self] in inRooms }
        try await wait(0.4)
        if s.dark { black = false; try await gone(); return }
        if s.crossed || walked { black = false } else { try await throughTheDoors(stuck: true) }
        game.hud.torch = true
        advise(s.crossed ? "Light, or a call. Not both." : nil)
        try await until { [self] in game.room == "lobby" }
        if !s.crossed {
            try await settle()
            try await wait(0.9); try await say("j.hello"); try await wait(1.2)                    // to whoever that was
            set { $0.crossed = true }
        }
        advise("Call her, and follow the ring.")
        try await until { [self] in game.room == "upstairs" }
        if s.battery > 1 { advise("Higher. Call again if you lose it.") }
        try await until { [self] in game.room == "upstairs" && game.at.z > 6.9 && simd_length(SIMD2<Float>(game.at.x - 5.85, game.at.y - 6.78)) < 1.9 }
        if line != .idle { try await wait(1.6); hangUp() }                                   // it dies in the middle of the ring
        try await gone()
    }
    /// One of the doors to the seats is still moving. It can be seen, and just heard, and it is what makes them call out.
    private func settle() async throws {
        let from: Float = 0.62, long = 4.6, began = now
        game.play("door_swing", at: SIMD3<Float>(2.6, 11.1, 1.4), volume: 0.6)
        while now - began < long { let u = Float((now - began) / long); game.pose("lobby", "stalls_east.r", from * pow(1 - u, 1.7)); try await wait(0.001) }
        game.pose("lobby", "stalls_east.r", 0, held: false)
        note("[Across the lobby, a door swings shut.]")
    }
    /// The last one percent. Then the only light is hers.
    private func gone() async throws {
        if !s.dark {
            hangUp(); screen = .none; advise(nil)
            game.hud.torch = false; ear?.fx("phone_down_1", 0.6)
            set { $0.dark = true; $0.battery = 0 }
            note("[Your phone dies.]")
            try await wait(1.2); try await say("j.battery"); try await wait(2.2)
        }
        game.pose("upstairs", "booth", 0.55, held: false)
        glowing = 1
        ear?.fx("phone_buzz", 0.25); note("[A phone buzzes on wood, further in.]")
        try await wait(1.6)
        advise("One light left. Go to it.")
    }
    private var glowing: Float = 0, glow: Float = 0
    private func light(_ dt: Float) {
        // The sign outside shines in through the doors from the first moment, not only once the city behind them has been fetched.
        if inRooms, game.renderer.city == nil, let e = Entrance.all.first(where: { $0.room == game.room }), let l = game.loaded[e.room] { e.shine(into: l, sign: game.marquee) }
        if hasTorch, !game.hud.hasTorch { game.hud.hasTorch = true }            // the rooms forget it whenever they are loaded, and the button would do nothing
        if inRooms, let l = game.loaded["lobby"] { Laptop.shows(handset.time(s.beat == .car || s.beat == .marlow ? .jules : .maya), l, game.renderer) }
        // The television in the lobby is off tonight. Without a picture it would only glow.
        let r = game.renderer; if inRooms { r.pictures["tv"] = r.shelf.dark } else if r.pictures["tv"] === r.shelf.dark { r.pictures["tv"] = nil }
        game.torchScale = s.beat == .marlow ? 0.5 : 0.7            // a phone's own little lamp, not a torch
        glow += (glowing - glow) * min(1, dt * 1.6)
        let on = inRooms && (s.dark || s.beat == .booth) && !s.unlocked && screen != .maya
        // From the landing it is a cold fan of light through the half-open door; from inside, the ceiling over the desk.
        let outside = s.beat == .marlow && game.at.x > 1.7
        // Held up to the marks on the door frame, her phone is enough to read them by.
        if things.jamb, s.beat == .booth, !s.unlocked, screen != .maya { game.glowWay = SIMD3<Float>(-1, 0.05, -0.1); game.glow = (SIMD3<Float>(-7.45, 8.45, 8.98), 0.55); game.renderer.glare["booth.phone"] = 1.5; game.renderer.glare["tv"] = 0; return }
        game.glowWay = outside ? SIMD3<Float>(4.2, -1.7, -0.5) : SIMD3<Float>(0.12, 0.1, 1)
        game.glow = on && outside && game.room == "upstairs" ? (SIMD3<Float>(-1.2, 8.3, 8.5), 2.6 * glow * (1 + 0.12 * sin(Float(now) * 2.1))) : on && game.room == "upstairs" ? (SIMD3<Float>(-7.8, 9.93, 8.42), 1.1 * (s.beat == .booth ? 1 : glow)) : nil
        game.ear += ((line == .calling && inRooms ? 1 : 0) - game.ear) * min(1, dt * 5)
        game.renderer.glare["booth.phone"] = s.unlocked ? 0 : 1.5 * max(glow, s.beat == .booth ? 1 : 0)
        game.renderer.glare["tv"] = 0
    }

    // MARK: 3. The booth

    private func booth() async throws {
        try await until { [self] in inRooms }
        black = false
        game.pose("upstairs", "booth", 1, held: false)
        if !s.unlocked {
            glowing = 1
            if hint == nil || tries == 0 { advise("It’s locked. Four numbers.") }
            try await until { [self] in s.unlocked }
            advise(nil); try await wait(0.5)
            if tries == 0 { try await once("j.right") } else { try await once("j.mine") }
            screen = .maya; page = .tape
            try await wait(1.3); try await once("j.left")                                      // it is on the glass in front of them, still open
        }
        screen = .maya
        if t < 1 { t = 440 }
        advise("Drag along the recording. Something happens in it.")
        try await until { [self] in s.heard.contains("fall") }; try await pauseTape(); try await once("j.slip")
        advise("It goes on after that. Keep going along it.")
        try await until { [self] in s.heard.isSuperset(of: ["fall", "back", "speakers"]) || s.heard.isSuperset(of: ["fall", "speakers"]) && (t > 830 || screen != .maya) }
        if s.heard.contains("back"), !s.said.contains("j.stood") { try await once("j.stood") }
        advise(nil)
        let from = now
        try await until { [self] in now - from > 7 || t > 980 || screen != .maya }
        try await pauseTape()
        // It rings in your hand.
        try await sam()
        set { $0.beat = .street }
        game.sound?.music("score_booth", fade: 0.1)
        try await once("j.rain")
        advise("Go down to the street.")
    }
    private func pauseTape() async throws { playing = false; ear?.pause(); try await wait(0.5) }
    private func sam() async throws {
        incoming = true; picked = false; screen = .maya
        while !picked { ear?.ring("ring_4_booth", side: 0, 0.7); ripples += 1; if game.settings.haptics { UINotificationFeedbackGenerator().notificationOccurred(.warning) }; let to = now + 4; try await until { [self] in picked || now > to } }
        ear?.hangUp()
        ear?.fx("rain_line", 0.5)
        try await wait(0.8); note("[Rain, and somebody breathing.]"); try await say("s.breath", 0.5); try await say("j.sam", 1.2)
        ear?.line("line_declined", 0.4); note("[He hangs up.]")
        incoming = false; screen = .none
        try await wait(1.6)
    }
    func answer() { if incoming { picked = true } }

    /// The fourth number is the answer. Nothing here is ever typed for the player, and the tries never run out.
    func press(_ d: String) {
        guard digits.count < 4, !s.unlocked, !knowing else { return }
        digits += d
        ear?.fx("ui_key", 0.3)
        guard digits.count == 4 else { return }
        let right = digits == "0928"
        aside { [self] in
            try await wait(0.25)
            if right { open(); return }
            UINotificationFeedbackGenerator().notificationOccurred(.error)
            tries += 1; digits = ""
            if tries == 1 { advise("Somebody’s birthday, but not hers."); try await say("j.pass", 0.6); try await say("j.hers") }
            else {
                advise("Your own birthday. It’s chalked on the door frame by the balcony: month, then day.")
                try await wait(0.4); try await once("j.mine")
            }
        }
    }
    /// After four wrong tries the player may hand it to Jules, by a button that says so.
    var canGiveUp: Bool { tries >= 4 && !s.unlocked && !knowing }
    func enterBirthday() {
        guard canGiveUp else { return }
        knowing = true; digits = ""
        aside { [self] in
            defer { knowing = false }
            try await wait(0.5)
            for c in "0928" { digits += String(c); ear?.fx("ui_key", 0.3); try await wait(0.42) }
            open()
        }
    }
    /// Only while that button is doing what it said.
    @Published private(set) var knowing = false
    func rub() { if !digits.isEmpty, !knowing { digits.removeLast() } }
    private func open() { digits = ""; ear?.fx("ui_unlock", 0.4); set { $0.unlocked = true } }

    // MARK: the recording

    /// How far it can be dragged yet.
    var reach: Double { s.beat == .booth ? 1000 : s.beat == .lookout || s.beat == .after ? maya.length : 0 }
    var tapeOpen: Bool { reach > 0 }
    func seek(_ to: Double) { let was = playing; ear?.pause(); playing = false; dragging = was || dragging; t = max(0, min(to, s.beat == .lookout ? maya.ring - 5 : reach)); racing = false; passed() }
    /// On the last evening what has been gone past counts as heard: nobody is sent back for it. The ring at the end is always heard.
    private func passed() { if s.beat == .lookout, !s.heard.contains("chair"), let c = Self.places.last, t > c.1.lowerBound + 1 { set { $0.heard.insert("chair") } } }
    private var dragging = false, racing = false, listened = 0.0
    func dropped() { if dragging { dragging = false; toggle() } }
    func toggle() {
        guard tapeOpen, !ending else { return }
        if playing { playing = false; ear?.pause() } else { if t >= reach - 0.5 { return }; playing = true; ear?.play(from: t) }
    }
    func jump(_ by: Int) {
        let marks = maya.subtitles.map(\.at).filter { $0 <= reach }
        if let to = by > 0 ? marks.first(where: { $0 > t + 1 }) : marks.last(where: { $0 < t - 1 }) { seek(max(0, to - 1)); dropped() }
    }
    private static let places: [(String, ClosedRange<Double>, Double)] = [("fall", 474...490, 9), ("back", 540...566, 12), ("speakers", 784...801, 11), ("chair", 5819...5827, 4)]
    private var along: [String: Double] = [:]
    private func tape(_ dt: Double) {
        guard playing else { return }
        if racing { t = min(maya.ring - 9, t + dt * 90); if t >= maya.ring - 9.01 { racing = false; ear?.play(from: t) } }
        else if game.settings.sound, let e = ear { t = max(t, min(e.now, maya.length)) } else { t = min(maya.length, t + dt) }
        for (n, r, need) in Self.places where r.contains(t) && !s.heard.contains(n) { along[n, default: 0] += dt; if along[n]! > need { set { $0.heard.insert(n) } } }
        if t > 5827 { passed() }
        if t >= reach - 0.05, reach < maya.length { playing = false; ear?.pause() }
        if s.beat == .lookout, s.heard.contains("chair"), t > 5822, !racing, t < maya.ring - 12 { listened += dt; if listened > 26 { racing = true; ear?.pause() } }
    }

    // MARK: 4. The street

    static let spot = SIMD3<Float>(-11.4, -26.2, 0.16)
    private func street() async throws {
        guard let r = beyond else { return }
        across = true
        if s.said.contains("j.getin") {                 // they were on their way to the car already
            try await until { r.black < 0.5 }; black = false
            r.passenger = .init(thing: Roam.seat); r.sam.wait(at: SIMD3(Self.spot.x, Self.spot.y, r.height(at: Self.spot)), facing: .pi - 0.38)
            try await together(r); return
        }
        r.sam.remove()                                  // his body is fetched while he is still far away
        r.bystander = .init(thing: Roam.figure("sam_stand"), at: SIMD3<Float>(Self.spot.x, Self.spot.y, r.height(at: Self.spot)), facing: .pi - 0.38)
        try await until { r.black < 0.5 }
        black = false
        try await wait(2.6)
        advise("Somebody is standing across the road. Go over to him.")
        while simd_distance(r.at, SIMD2<Float>(Self.spot.x, Self.spot.y)) > 9 || r.way == .driving {
            ear?.ring("ring_4_booth", side: 0, 0.55); ripples += 1; side = .ahead
            if game.settings.haptics { UINotificationFeedbackGenerator().notificationOccurred(.warning) }
            let to = now + 4.2
            try await until { [self] in now > to || simd_distance(r.at, SIMD2<Float>(Self.spot.x, Self.spot.y)) < 9 && r.way == .walking }
        }
        ear?.hangUp(); advise(nil)
        r.bystander?.thing = Roam.figure(r.has(Roam.figure("sam_look")) ? "sam_look" : "sam_stand")
        try await wait(0.9)
        try await lines([("s.maya", 1.6), ("j.reply", 0.17), ("s.jules", 0.9), ("s.rang", 0.8), ("j.upstairs", 0.9), ("s.message", 1.4), ("j.soaked", 0.5), ("s.walked", 1.1), ("j.getin", 0.7)])
        game.sound?.music(nil, fade: 1.5)
        set { $0.said.insert("j.getin") }
        try await together(r)
    }
    /// Back to the car, side by side. Jules gets in at one door and Sam at the other, and then they drive.
    private func together(_ r: Roam) async throws {
        let sam = r.sam, waits = now
        try await until { [self] in r.city.jules?.friendly == true || now - waits > 4 }
        if r.city.jules?.friendly == true {
            r.rouse()
            try await wait(0.3)
            sam.goToCar(); advise(Self.along)
            stage?.doorway.shut()
            var sat: Double?, stuck = false, shutOff = 0.0, nearest = Float.infinity, idle = 0.0
            while sam.state != .seated || !r.seated {
                r.held = r.way == .driving
                if r.way == .driving, r.blend(over: 0.5) { if sat == nil { sat = now }; sam.getIn(); advise(nil) }
                else if r.way == .walking {
                    sat = nil
                    let words = sam.state == .atDoor ? Self.locked : sam.state == .seated ? Self.waiting : Self.along; if hint != words { advise(words) }
                }
                // On its side, or with a wall or a wreck against the door: nobody could get in. A moment in the dark, and it stands free at the kerb.
                shutOff = r.boardable || sam.state == .gettingIn || sam.state == .seated ? 0 : shutOff + 0.1
                if shutOff > 3 { log?("  ! the car was put where one can get in"); shutOff = 0; black = true; try await wait(0.9); r.right(); r.onMoved?(Self.moved); black = false }
                // He cannot get there, through a wreck or a wall: nobody waits for ever. A moment in the dark, and he sits.
                let q = r.car.matrix * SIMD4<Float>(-1.25, 0.1, 0, 1), left = simd_distance(sam.at, SIMD2(q.x, q.y)), here = r.seated || simd_distance(r.at, SIMD2(r.car.position.x, r.car.position.y)) < 6
                if left < nearest - 0.3 || !here || sam.state != .toCar { nearest = sam.state == .toCar && here ? left : .infinity; idle = 0 } else { idle += 0.1 }
                if sam.state == .toCar, idle > 7 || sat.map({ now - $0 > 30 }) == true {
                    if r.seated { stuck = true; break }
                    log?("  ! he finds no way to his door"); idle = 0; nearest = .infinity; black = true; try await wait(0.9); r.right(); r.onMoved?(Self.moved); black = false
                }
                try await wait(0.1)
            }
            if stuck { log?("! he never reached his door"); black = true; try await wait(0.9); sam.sit(); if !r.seated { r.sit() } }
            r.held = false
        } else {                                                                 // no body to walk with on this phone
            black = true
            try await wait(0.9)
            r.passenger = .init(thing: Roam.seat); r.bystander = nil; sam.sit()
            stage?.doorway.shut()
            r.park(near: SIMD2(-8, -20)); r.sit()
        }
        advise(nil)
        set { $0.beat = .drive }
        try await wait(0.6)
        run(drive)
    }
    private static let along = "Walk back to the car with him."
    private static let locked = "He is waiting at his door. Get in."

    // MARK: 5. The drive

    private var hill: CityPlace { .named("lookout")! }
    /// Both of them sit in the car and there is a street to be seen. Only then is anything said in it.
    var aboard: Bool { inside && (s.beat != .drive || roam.map { $0.black < 0.5 } ?? false) }
    /// The same, and it may be dark for a moment: enough to go on talking.
    var inside: Bool { guard s.beat == .drive else { return true }; guard let r = roam, r.samSits else { return false }; return r.seated }
    private static let hospital = SIMD2<Float>(-143, 165)
    static let scenic: [SIMD2<Float>] = [SIMD2(-45, 24), SIMD2(105, 150), SIMD2(140, 105), SIMD2(92, 62), SIMD2(48, 20), SIMD2(100, -15), SIMD2(262, 110), SIMD2(100, 349)]
    private(set) var asked: Statement?
    private func drive() async throws {
        guard let r = roam, let c = stage?.city else { return }
        if !s.gone { if r.passenger == nil { r.passenger = .init(thing: Roam.seat) }; if r.sam.state != .seated { r.sam.sit() } }
        set { $0.rode = true }
        try await until { r.black < 0.5 }                // nobody speaks before there is a street to see
        try await faced()                                // and nobody sits down beside a man without a head
        try await wait(0.7); black = false
        // They have things to say, so it is a longer way than need be, but none that a passenger would call one. Not by the hospital.
        if s.up != true { c.hud.guide.show(hill, from: c.position, heading: c.heading, avoiding: [Self.hospital]) }
        if !s.said.contains("s.lookout"), !s.gone {
            try await wait(1.6)
            if far > 120 { try await exchange { try await once("s.lookout"); try await wait(0.8); try await once("s.anyway") } }
            direct()
            try await until { [self] in aboard && now - spoke > 9 && small == nil || far < 160 }
            if far > 200, now - spoke > 6 { try await exchange { try await once("s.quiet") } }
        }
        for st in Statement.allCases where !s.done.contains(st) && !s.gone {
            let left = Statement.allCases.filter { !s.done.contains($0) }.count
            try await road(left)
            try await exchange { try await state(st); set { $0.done.insert(st) } }
            direct()
        }
        if !s.gone {
            if s.caught {
                try await until { [self] in atHill && aboard }
                try await calm(0.8)
                try await exchange {
                    // From here the car stands, whatever foot is on whichever pedal, until he has gone.
                    try await until { [self] in atHill && aboard }; r.held = true; defer { r.held = false }
                    advise(nil); arrivedThere(); try await once("s.parked"); try await wait(4)
                    try await until { [self] in atHill && aboard }
                    try await lines([("s.walk", 0.5), ("j.walk", 0.6), ("s.walk2", 1.2)])
                    try await leave()
                }
            } else {
                try await road(1)
                try await exchange {
                    try await say("s.early", 0.4); if abs(r.car.speed) > 0.6 { advise("Pull over.") }
                    try await until { [self] in aboard && abs(r.car.speed) < 0.6 }
                    // Said while the car stands, and only then, whatever comes between.
                    only = { [weak self] in guard let self, let r = self.roam else { return true }; let ok = abs(r.car.speed) < 0.6; if !ok, self.hint == nil { self.advise("Pull over.") } else if ok, self.hint == "Pull over." { self.advise(nil) }; return ok }
                    defer { only = nil; r.held = false }
                    r.held = true
                    try await lines([("j.early", 0.4), ("s.early2", 0.8)])
                    only = nil; advise(nil)
                    try await leave()
                }
            }
        }
        if !s.caught {
            try await wait(1); if (roam?.farDoor ?? 0) > 0.2 { note("[He has left the door open.]") }; if let r = roam { try await alone(r) }
            screen = .maya; page = .messages; advise("There is something of Thursday’s on her phone.")
            try await until { [self] in s.heard.contains("seven") }
            advise(nil); try await wait(0.8); try await once("j.find7"); try await wait(1); try await once("j.three")
        }
        if s.up == true { arrivedThere() } else if !atHill { advise("Go on up to the lookout."); c.hud.guide.show(hill, from: c.position, heading: c.heading, avoiding: []); try await until { [self] in atHill } }
        set { $0.beat = .lookout }
        run(lookout)
    }
    private func direct() { advise(atHill ? nil : s.done.isEmpty ? "Drive to the lookout. It’s marked, and any road will do." : "Drive on to the lookout. Any road will do.") }
    /// Metres still to drive, roughly.
    private var far: Float {
        guard let r = beyond else { return 0 }
        let p = r.way == .driving ? SIMD2(r.car.position.x, r.car.position.y) : r.at, crow = simd_distance(p, hill.at)
        let g = stage?.city?.hud.guide; return crow < 60 ? crow : max(crow * 1.15, g?.destination?.id == hill.id ? g?.left ?? 0 : 0)
    }
    /// The road between two things he says. What is left to say is spread over what is left to drive: long silences on a long way round, short ones when the hill is near or the car stands.
    /// Never while he is being thrown about, or with somebody still talking.
    private func road(_ topics: Int) async throws {
        let from = now
        try await until { [self] in
            guard aboard, !exchanging, speech == nil, small == nil else { return false }
            let spare = Double(far / max(9, cruise)) - Double(topics) * 22, gap = far < 90 || stopped > 8 ? 3.5 : min(22, max(3.5, spare / Double(topics)))
            let quiet = now - max(from, spoke)
            return quiet > gap && (settled || now - from > 60) || now - from > 45 && quiet > 3 && settled
        }
    }
    private func calm(_ seconds: Double) async throws { let from = now; try await until { [self] in aboard && !exchanging && speech == nil && small == nil && settled && now - max(from, spoke) > seconds } }
    /// Nothing is being thrown about.
    private var settled: Bool { hard < 1 && now - blow > 3 }
    enum Page { case tape, messages }
    @Published var page = Page.tape
    private func leave() async throws {
        guard let r = roam else { return }
        try await until { [self] in inside && abs(r.car.speed) < 0.6 }
        // Against a wall his door does not open.
        let from = now; while !r.farDoorFree, now - from < 25 { if hint != Self.tight { advise(Self.tight) }; try await wait(0.2) }
        if hint == Self.tight { advise(nil); try await until { [self] in inside && abs(r.car.speed) < 0.6 } }
        parting = true; r.held = true; r.lampGoal = 1; if simd_distance(SIMD2(r.car.position.x, r.car.position.y), hill.at) < 60 { set { $0.up = true } }
        defer { r.held = false }
        guard r.city.jules?.friendly == true, r.farDoorFree else {
            black = true; try await wait(0.9); defer { black = false }
            game.play("car_door_open", volume: 0.9); try await wait(1.1); r.passenger = nil; r.sam.remove(); parting = false
            if s.caught { game.play("car_door_close", volume: 0.9); try await wait(1.2); r.lampGoal = 0 } else { r.windowGoal = 0.7 }
            set { $0.gone = true }; return
        }
        elsewhere = false
        // First his hands go back to where the getting out begins, and he sits straight.
        acting.home = true; defer { acting.home = false }
        if let l = r.city.limbs { let t = now; while !acting.settled, now - t < 1.6 { acting.rest(l); try await wait(0.05) } }
        // He turns in his seat, gets out and walks away. Jules looks after him, unless a finger wants to look elsewhere.
        let sam = r.sam
        if sam.state != .seated { sam.sit() }
        // From the terrace on the hill the way ahead ends at a wall: he goes through the light of the headlamps, round the end of the low wall, and down the road.
        let m = r.car.matrix.columns, c = SIMD2(r.car.position.x, r.car.position.y)
        if simd_distance(c, hill.at) < 16 {
            let first = c - simd_normalize(SIMD2(m.1.x, m.1.y)) * 8 - simd_normalize(SIMD2(m.0.x, m.0.y)) * 0.5
            sam.trail = (r.ground.clear(first).distance > 0.5 ? [first] : []) + [SIMD2(-97, 374), SIMD2(-107, 378), SIMD2(-122, 384), SIMD2(-140, 385)]
        }
        sam.getOut(leaveDoorOpen: !s.caught, thenWalkAway: true)
        defer { r.rig.toward = nil }
        while sam.state == .gettingOut { after(r, 1.45); try await wait(0.05) }
        if !s.caught { r.windowGoal = 0.7 }
        set { $0.gone = true }
        let from2 = now                                                           // as long as he can be seen, or until Jules drives
        while now - from2 < 16, r.samAt != nil, r.hands.throttle < 0.1 || now - from2 < 2.2 { if now - from2 > 2.2 { r.held = false }; after(r, 2.3); try await wait(0.05) }
        if s.caught { r.lampGoal = 0 }
    }
    /// Only when he is far down the road does anything else begin.
    private func alone(_ r: Roam) async throws {
        let from = now
        try await until { [self] in now - from > 40 || (r.samAt.map { simd_distance(SIMD2($0.x, $0.y), SIMD2(r.eye.x, r.eye.y)) > 34 } ?? true) }
        try await wait(2)
    }
    private static let tight = "His door is blocked. Pull forward a little."
    private var elsewhere = false
    /// Jules looks after him.
    private func after(_ r: Roam, _ most: Float) {
        guard !r.outside, r.way == .driving, let p = r.samAt else { r.rig.toward = nil; return }
        // Where the player has put the view it stays, but for one who is looking at him already.
        if r.rig.placed, r.rig.toward != nil || abs(r.look2.x - 1.2) > 0.75 { elsewhere = true }; if elsewhere { r.rig.toward = nil; return }
        var a = atan2(p.x - r.eye.x, p.y - r.eye.y) - r.car.yaw; a -= 2 * .pi * (a / (2 * .pi)).rounded()
        r.rig.toward = SIMD2(simd_clamp(a, -most, most), -0.05)
    }
    /// By the wall, where the whole city lies below. Whoever stays on the road up there is told of it once, and is not made to.
    var atHill: Bool {
        guard let r = roam else { return false }
        let p = r.way == .driving ? SIMD2<Float>(r.car.position.x, r.car.position.y) : r.at, d = simd_distance(p, hill.at)
        if r.way == .walking { return d < 38 }
        return d < 16 && p.y < 378 && abs(r.car.speed) < 1.2 || d < 42 && stood > 1.2
    }
    /// Pin and way have done their work only when something up there has begun. By themselves they go out before that.
    private func arrivedThere() { if let g = stage?.city?.hud.guide, g.destination?.id == hill.id { g.head(for: nil, from: .zero, heading: 0) } }
    private static let moved = "The car stands where both doors open."
    private static let further = "A little further. By the wall you see the whole city."
    private static let pull = "Pull in by the wall. The whole city is down there."
    private var spoke = 0.0, blow = -100.0, cried = -100.0, jolt: Double?, cries = 0

    private var reply: Way?, exhibit: Exhibit?
    func choose(_ w: Way) { if w == .play { showing = true } else { reply = w; choices = false } }
    func show(_ e: Exhibit) { showing = false; exhibit = e; reply = .play; choices = false }
    /// What there is to hold up to him. What he has answered already is not offered again.
    var exhibits: [Exhibit] {
        Exhibit.allCases.filter { switch $0 {
        case .fall: return asked == .desk ? !denied : !s.said.contains("s.p912")
        case .back: return s.heard.contains("back") && !s.said.contains("s.p913")
        case .speakers: return !s.caught
        case .messages: return !s.said.contains("j.b.play")
        case .voicemail: return !voiced
        } }
    }
    /// He has said something. It stays said until somebody answers.
    private var asking = false, said: Subtitle?
    private func ask() async throws -> (Way, Exhibit?) {
        reply = nil; exhibit = nil; asking = true
        defer { asking = false; choices = false; showing = false }
        while reply == nil {
            try await until { [self] in reply != nil || jolt != nil }
            if reply == nil { jolt = nil; try await outcry() }
        }
        return (reply!, exhibit)
    }
    /// The answers stand there while they can be given: not with nobody in the car to hear them. They come back when Jules does.
    private var away = 0.0, wasHint: String??
    /// Until the scene up there has begun there is a pin, and a way to it. Whoever stops just short of it is told, and told again.
    private var short = 0.0
    private func guide(_ dt: Float) {
        guard s.beat == .drive, s.rode, s.up != true, !parting, let r = roam, r.way == .driving, r.black < 0.5, let g = stage?.city?.hud.guide else { short = 0; return }
        if g.destination == nil, s.gone || s.said.contains("s.lookout") { g.show(hill, from: SIMD2(r.car.position.x, r.car.position.y), heading: r.car.yaw, avoiding: [Self.hospital]) }
        let d = simd_distance(SIMD2(r.car.position.x, r.car.position.y), hill.at), ready = s.done.count == Statement.allCases.count
        short = d > 41 && d < 140 && abs(r.car.speed) < 0.4 && ready && !exchanging && speech == nil && small == nil && screen == .none ? short + Double(dt) : 0
        if short > 4 { short = -16; tipped[Self.further] = nil; advise(Self.further) } else if hint == Self.further, d < 41 { advise(nil) }
    }
    private static let waiting = "Sam is still in the car."
    private func offer(_ dt: Float) {
        let c = asking && reply == nil && inside
        if choices != c { choices = c }
        let q = c && speech == nil && small == nil && !playing && screen != .maya ? said : nil; if standing?.text != q?.text { standing = q }          // not between the lines of something else
        if asking, !c, showing { showing = false }
        guide(dt)
        guard s.beat == .drive, let r = roam, r.passenger != nil, !parting else { away = 0; wasHint = nil; return }
        if r.way == .driving, !atHill, let h = hint {
            let d = simd_distance(SIMD2(r.car.position.x, r.car.position.y), hill.at)
            if d < 34, h.hasPrefix("Drive") || h.hasPrefix("Go on up") { advise(Self.pull) } else if d > 60, h == Self.pull { advise(s.gone ? "Go on up to the lookout." : "Drive on to the lookout. Any road will do.") }
        }
        if r.way == .walking { away += Double(dt); if away > 5, wasHint == nil { wasHint = .some(hint); advise(Self.waiting) } }
        else { away = 0; if let h = wasHint { if hint == Self.waiting { advise(h) }; wasHint = nil } }
    }
    private func state(_ st: Statement) async throws {
        let first = ["message": "s.a", "right": "s.b", "happy": "s.c", "desk": "s.d"][st.rawValue]!
        asked = st; voiced = false; denied = false; presses = true; defer { asked = nil }
        if st == .desk { try await lines([("j.d", 0.7), (first, 0.35)]) } else { try await say(first) }
        var pressed = false, shown = false
        // Always the same: only "Let it go" ends it. He can be pressed once, and everything there is can be played to him, until then.
        while true {
            if shown, exhibits.isEmpty { return }
            presses = !pressed && !shown
            said = Spoken.all[first]?.words.last { !$0.text.isEmpty }.map { .init(who: "Sam", text: $0.text) }          // whatever came between, this is what is being answered
            let (w, e) = try await ask()
            try await wait(0.15)
            switch (st, w) {
            case (_, .go) where shown && st != .happy: try await wait(0.8); return                 // after what he has just heard nobody says “Me too.”
            case (.message, .go): try await lines([("j.a.go", 1.2), ("s.a.go1", 0.5), ("j.a.wait", 0.5), ("s.a.go2", 1)]); return
            case (.message, .press): pressed = true; try await lines([("j.a.press", 0.5), ("s.a.press", 1)])
            case (.right, .go): try await lines([("j.b.go", 0.9), ("s.b.go", 0.35)]); return
            case (.right, .press): pressed = true; try await lines([("j.b.press", 0.5), ("s.b.press", 0.35)])
            case (.happy, .press): pressed = true; try await lines([("j.c.press", 0.6), ("s.c.press", 0.35)])
            case (.happy, .go): try await lines([("j.c.go", 0.9), ("s.c.go", 0.35)]); return
            case (.desk, .go): try await wait(1.2); try await say("s.d.go"); return
            case (.desk, .press): pressed = true; try await lines([("j.d.press", 0.7), ("s.d.press", 0.35)])
            case (_, .play): if try await played(e!, st) { return }; shown = true; if s.done.contains(st) { return }
            }
        }
    }
    /// Something is held up to him. True when that was the end of it.
    private func played(_ e: Exhibit, _ st: Statement) async throws -> Bool {
        switch e {
        case .voicemail:
            voiced = true; try await lines([("vm", 0.8), ("s.a.play", 0.35)]); return false
        case .messages:
            try await lines([("j.b.play", 1.4), ("s.b.play1", 0.8), ("s.b.play2", 0.6), ("j.b.fair", 1.2), ("s.b.play3", 1.6)])
            set { $0.said.insert("j.b.play"); $0.done.insert(.right) }
            return false
        case .fall:
            try await clip(471, 487)
            if st == .desk { try await wait(0.6); try await say("s.d.play"); denied = true; return false }
            try await lines([("s.p912", 1.4), ("s.p912b", 0.5), ("j.p912", 0.6), ("s.p912c", 1.2)])
            set { $0.said.insert("s.p912") }
            return false
        case .back:
            try await clip(539, 553)
            try await say("s.p913", 0.6); try await clip(539, 548); try await say("s.p913b", 1)
            set { $0.said.insert("s.p913") }
            return false
        case .speakers:
            try await clip(784.5, 794.5)
            broken = true; defer { broken = false }
            due = now + (Spoken.all["s.c.seven"]?.after("") ?? 2.6)
            try await lines([("s.c.seven", 2.2), ("s.c.spoon", 1.8), ("j.c.knew", 1.2), ("s.c.mic", 1), ("s.c.time", 0.8), ("j.c.police", 0.9), ("s.c.no", 1.6), ("j.c.who", 0.6), ("s.c.three", 0.7), ("j.c.mom", 0.6), ("s.c.first", 1)])
            // Kept only now. Whoever stops in the middle of it hears it from its beginning.
            set { $0.caught = true; $0.done.insert(.happy) }
            return true
        }
    }
    /// He gets out and goes, and there is nothing else to do than to look after him.
    @Published private(set) var watching = false
    private var broken = false, parting = false, voiced = false, denied = false
    /// A piece of the recording, out loud in the car.
    private func clip(_ a: Double, _ b: Double) async throws {
        var at = a
        defer { clipping = nil; ear?.pause(); subtitle = nil; game.sound?.hush(0) }
        while at < b {
            if !aboard { try await until { [self] in aboard }; try await wait(1.2); at = max(a, at - 2) }
            ear?.play(from: at, 0.9); game.sound?.hush(0.45)
            let c = (at: at, began: now); clipping = c; log?("  [the recording, from \(Int(at))]")
            while at < b, inside { at = c.at + now - c.began; let l = maya.line(at: at).map { Subtitle(who: $0.who, text: $0.text, on: $0.who.isEmpty ? "" : "on the recording") }; if subtitle != l { subtitle = l }; try await wait(0.05) }
            clipping = nil; ear?.pause(); subtitle = nil
        }
    }
    private var clipping: (at: Double, began: Double)?
    /// How he plays it: Acting.swift. One for the car, one for the street.
    let acting = Acting(), onFoot = Acting()
    private let atWheel = AtWheel()
    /// Jules's own face at the wheel. Only for a camera outside.
    private func wheel(_ r: Roam, _ dt: Float) {
        guard r.outside, !Acting.old, let f = r.city.jules?.face, let j = r.city.jules, let l = Lips.all else { return }
        let own = speech.flatMap { $0.line.who == "Jules" ? $0 : nil }, line = own.map { Lips.Talk(id: $0.id, zero: $0.began, cut: nil) } ?? talk, u = line.map { now - $0.zero } ?? 0
        atWheel.step(l.face(own == nil ? nil : line, now: now), l.channels, f, head: j.wheelLook, to: r.julesLooks, speaks: own != nil, score: line.flatMap { $0.cut == nil && u < l.end($0.id) ? Score.all[$0.id] : nil }, u: u, bend: -r.car.yawRate, dt: dt)
    }
    private func scene(_ r: Roam, _ f: FaceModel, _ dt: Float) -> Acting.Scene {
        var x = Acting.Scene(dt: dt, now: now); x.talk = talk; x.listening = clipping != nil; x.hurt = grief
        if let p = speech, p.line.who == "Jules" { x.hearing = (p.id, p.began) }
        let his = f.place.columns.3, him = SIMD3(his.x, his.y, his.z), m = r.car.matrix
        func inCar(_ p: SIMD3<Float>) -> SIMD3<Float> { let q = m * SIMD4(p, 1); return SIMD3(q.x, q.y, q.z) }
        let there = r.way == .driving, d = him - r.eye
        x.jules = there && r.outside ? inCar(SIMD3(0.36, 0.19, 1.18)) : r.eye
        var b = atan2(d.x, d.y) - r.gazing; b -= 2 * .pi * (b / (2 * .pi)).rounded(); x.watched = !r.outside && abs(b) < 0.30 && simd_length(d) < 6
        guard there else { return x }
        x.car = m; x.speed = abs(r.car.speed); x.slowing = r.car.speed > 1 ? -r.car.ahead : 0; x.bend = -r.car.yawRate
        if screen != .none || incoming { x.phone = inCar(SIMD3(0.24, -0.16, 1.0)) }
        if let id = talk?.id, let q = Self.sights.first(where: { $0.0 == id }) { x.sight = SIMD3(q.1.x, q.1.y, him.z + 4) }
        return x
    }

    /// The conversation has a pedal: how he sits, what he puts up with, and what he says about the places going by.
    private var hard: Float = 0, soft: Float = 0, stopped: Float = 0, cruise: Float = 0, nearest = Float.infinity, before: Float = 0, upset = 0, saidStop = false, rolled = false
    private var lately: Float = 0, trail: Float = 0, rises = false                       // whether what is left has grown over the last seconds
    private var walks: Float = 0, stood: Float = 0
    private func ride(_ dt: Float) {
        catchUp()
        if s.beat == .street, let r = roam, r.bystander != nil || r.samAt != nil, let f = r.city.beside, let l = Lips.all { onFoot.step(l.face(talk, now: now), l.channels, f, nil, scene(r, f, dt)) }      // across the road he talks too
        guard s.beat == .drive || s.beat == .lookout, let r = roam else { return }
        r.lamp += (r.lampGoal - r.lamp) * min(1, dt * 5); r.window += (r.windowGoal - r.window) * min(1, dt * 2)
        // In a corner between walls he may walk for ever: after a while he goes when nobody looks.
        stood = abs(r.car.speed) < 0.4 ? stood + dt : 0
        let distant = r.samAt.map { simd_distance(SIMD2($0.x, $0.y), SIMD2(r.eye.x, r.eye.y)) > 34 } ?? true, w = parting && r.way == .driving && (r.held || !distant && abs(r.car.speed) < 1)
        if watching != w { withAnimation(.easeInOut(duration: 0.8)) { watching = w } }
        walks = parting && s.gone && r.sam.state == .leaving ? walks + dt : 0
        if walks > 40, r.samUnseen { r.sam.remove() }
        if parting, s.gone, r.sam.done || r.sam.state == .away { r.passenger = nil; parting = false }                       // out of sight, and only now
        if r.passenger == nil { r.julesLooks = nil }; wheel(r, dt)
        guard var p = r.passenger else { return }
        let v = abs(r.car.speed), jolt = abs(r.car.speed - before) / max(dt, 0.001); before = r.car.speed
        hard = max(0, hard + ((v > 23 || jolt > 9 ? 1.6 : -0.5) * dt)); soft = v > 4 && hard < 0.1 ? soft + dt : 0
        stopped = v < 0.4 ? stopped + dt : 0; cruise += (v - cruise) * min(1, dt / 6)
        if v > 5 { rolled = true }
        if !parting { r.lampGoal = stopped > 1.2 && r.way == .driving ? 1 : 0 }
        // He looks at the road, at the glass, and at Jules when it matters.
        let mine = speech?.line.who, face: SIMD2<Float> = clipping != nil ? SIMD2<Float>(0.1, -0.22) : r.lampGoal > 0 ? SIMD2<Float>(0.75, -0.05) : mine == "Jules" ? SIMD2<Float>(0.6, 0) : mine == "Sam" ? SIMD2<Float>(0.22, -0.04) : now.truncatingRemainder(dividingBy: 17) < 9 ? SIMD2<Float>(-0.8, -0.03) : SIMD2<Float>(0, -0.08)
        p.yaw += (face.x - p.yaw) * min(1, dt * 1.6); p.pitch += (face.y - p.pitch) * min(1, dt * 1.6); p.jaw = mouth.open * 0.2; p.round = mouth.round
        r.passenger = p
        if let f = r.city.beside, let l = Lips.all { if Acting.old { r.city.limbsEvery = 0; f.take(touchedBy(l.face(talk, now: now), l.channels, dt), channels: l.channels, toward: r.eye, dt: dt) } else { acting.step(touchedBy(l.face(talk, now: now), l.channels, dt), l.channels, f, r.city.limbs, scene(r, f, dt)); r.julesLooks = acting.driver; r.samTurned = acting.trunk * (.pi / 180) } }
        // Whatever he has to say by the way waits for a silence that belongs to nobody, and is let go if its moment passes.
        guard s.beat == .drive, aboard, !parting, !exchanging, speech == nil, small == nil, now - blow > 2 else { return }
        if hard > 2.2 { hard = 0; if upset < 3, now - spoke > 4 { upset += 1; remark(["s.hard1", "s.hard2", "s.hard3"][upset - 1]) }; return }
        guard now - spoke > 7 else { return }
        if stopped > 7, rolled, !saidStop, far > 90, !r.queuing { saidStop = true; remark("s.stop", then: "s.light") { [weak self] in self?.stopped ?? 0 > 7 && r.lampGoal > 0 }; return }
        if soft > 50, !s.said.contains("s.gentle") { mark("s.gentle"); remark("s.gentle"); return }
        let left = far; nearest = min(nearest, left)
        lately += dt; if lately > 5 { lately = 0; rises = left > trail + 25; trail = left }
        if left > nearest + 320, left > 300, v > 6, rises, stage?.city?.hud.guide.wrong == true, !s.said.contains("s.away") { mark("s.away"); remark("s.away"); return }
        // Only what is in the windscreen, and the screen says what it is.
        for (id, at, far, name) in Self.sights where !s.said.contains(id) && seen(at, far, r) { mark(id); note("[\(name)]", 4); remark(id); return }
    }
    /// What he hears on the recording goes through him, and stays a while. Very little of it shows: the brow, the lips held shut, the eyes down and wet, and at the end of it a look at Jules.
    private var grief: Float = 0, struckBy: Float = 0, heardAt = -99.0
    private func touchedBy(_ a: [Float], _ names: [String], _ dt: Float) -> [Float] {
        if clipping != nil { heardAt = now; struckBy = 1 } else if now - heardAt > 6 { struckBy = max(asking || exchanging ? 0.45 : 0.25, struckBy - dt / 30) * (heardAt < 0 ? 0 : 1) }
        grief += (struckBy - grief) * min(1, dt * (struckBy > grief ? 1.1 : 0.5))
        guard grief > 0.01 else { return a }
        var o = a; let since = now - heardAt, look: Float = clipping == nil && since > 0.8 && since < 5 ? 1 : 0, down: Float = clipping != nil ? 0.42 : look > 0 ? 0 : 0.18, blink = Float(max(0, 1 - abs(now.truncatingRemainder(dividingBy: 5.3) - 0.35) / 0.35))
        for (i, n) in names.enumerated() where i < o.count {
            func more(_ v: Float) { o[i] = min(1, o[i] + v * grief) }
            func toward(_ v: Float, _ k: Float) { o[i] += (v - o[i]) * k * grief }
            if n.hasPrefix("browInnerUp") { more(0.42) } else if n.hasPrefix("browDown") { more(0.16) } else if n.hasPrefix("mouthPress") { more(speech?.line.who == "Sam" ? 0.08 : 0.34) }
            else if n.hasPrefix("mouthFrown") { more(0.16) } else if n.hasPrefix("mouthSmile") { toward(0, 0.9) } else if n.hasPrefix("eyeSquint") { more(0.14) }
            else if n.hasPrefix("eyeLookDown") { more(down) } else if n.hasPrefix("eyeLookUp") { toward(0, 0.8) } else if n.hasPrefix("eyeBlink") { more(0.10 + 0.8 * blink * (clipping != nil ? 1 : 0)) }
            else if n == "meet" { toward(look, clipping != nil ? 0.9 : look > 0 ? 0.9 : 0) } else if n == "swallow" { more(blink * 0.5) }
        }
        return o
    }
    private func seen(_ p: SIMD2<Float>, _ far: Float, _ r: Roam) -> Bool {
        let d = p - SIMD2<Float>(r.car.position.x, r.car.position.y), l = simd_length(d)
        var b = atan2(d.x, d.y) - r.car.yaw - r.look2.x; b -= 2 * .pi * (b / (2 * .pi)).rounded()
        return l < far && l > 6 && abs(b) < 0.5
    }
    static let sights: [(String, SIMD2<Float>, Float, String)] = [("s.tv", SIMD2<Float>(13.4, 103.8), 70, "Harbor TV"), ("s.clock", SIMD2<Float>(20, 71), 60, "The clock on the Flatiron"), ("s.garden", SIMD2<Float>(-10, 175), 70, "The gardens"), ("s.hospital", SIMD2<Float>(-143, 165), 75, "St Brannoc’s hospital"), ("s.quay", SIMD2<Float>(-60, -25), 60, "The quay"), ("s.market", SIMD2<Float>(54, 26), 55, "Bell Street market, and its diner"), ("s.fair", SIMD2<Float>(215, 60), 90, "The funfair")]
    /// Something said by the way. It takes the word at once or not at all, and what breaks it off ends it.
    func remark(_ id: String, then more: String? = nil, if fits: @escaping () -> Bool = { true }) {
        guard !exchanging, speech == nil, small == nil else { return }
        exchanging = true
        aside { [self] in
            defer { exchanging = false; spoke = now; jolt = nil }
            try await Talk.$part.withValue(.remark) {
                do { try await say(id) } catch { if Self.sights.contains(where: { $0.0 == id }) { set { $0.said.remove(id) } }; throw error }
                if let more { try await wait(1.4); if fits() { try await say(more) } }
            }
        }
    }
    /// A kerb, a landing, somebody's bumper: nothing to say about, but nobody begins to speak just then.
    func bumped(_ k: Float) { if s.beat == .drive, k > 0.6 { blow = now } }
    /// The car was in a crash, m/s. Hard enough, and it breaks into whatever is being said; then that goes on.
    func struck(_ k: Float) {
        guard s.beat == .drive, k > 4, aboard, !parting else { return }
        blow = now; hard = max(hard, 1)
        if exchanging { if k > 7, now - cried > 14 { cried = now; jolt = now }; return }
        guard speech == nil, small == nil, now - cried > 10 else { return }
        cried = now; cries += 1; remark(Self.cry(cries))
    }
    private static func cry(_ n: Int) -> String { n % 3 == 2 ? "s.hard2" : "s.hit" }
    /// He says so, and there is a moment before anybody goes on.
    private func outcry() async throws {
        cries += 1; let id = Self.cry(cries)
        guard aboard, let l = Spoken.all[id] else { return }
        if speech != nil { try await until { [self] in speech == nil } }
        _ = try await utter(id, l, 0, firm: true)
        let from = now
        try await until { [self] in now - blow > 1.6 && now - from > 1 || now - from > 6 }
    }

    /// Take 7, found by Jules alone.
    func playSeven() { aside { [self] in
        ear?.line("take_spoken"); let began = now
        for (a, b, who, x) in [(0.0, 3.6, "Maya", "For the spare button. Sam, cut everything before the click."), (3.9, 4.4, "", "[Click.]"), (4.8, 6.1, "Maya", "All right, Kit."), (6.4, 8.9, "", "[A spoon skitters across tile. A cat. A snort.]"), (9.0, 11.0, "Maya", "Let’s see who stayed.")] {
            try await until { self.now - began >= a }; subtitle = .init(who: who, text: x, on: who.isEmpty ? "" : "take 7"); try await until { self.now - began >= b }; subtitle = nil
        }
        set { $0.heard.insert("seven") }
    } }

    // MARK: 6. The lookout

    private var ending = false, chosen = false
    @Published private(set) var closing = false                // the last card, with its two ways on
    func goOn() { chosen = true }
    private func lookout() async throws {
        guard let r = roam else { return }
        if !parting { r.passenger = nil }; black = false
        try await wait(1); try await alone(r)
        if t < 1000 { t = 1000 }
        screen = .maya; page = .tape
        try await wait(1.4); try await once("j.alone")                                          // the rest of it is what they are looking at
        advise(Self.flat)
        try await along({ [self] in s.heard.contains("chair") }, "Drag along it. Near the end it is not flat.", "Play it from there.")
        advise(nil)
        try await along({ [self] in t >= maya.ring + 0.55 }, "Let it run. There is something at the very end.", "Let it run. There is something at the very end.")
        // Out, in the middle of the ring.
        ending = true; playing = false; ear?.pause(); screen = .none; black = true
        game.sound?.hush(1)
        ear?.hangUp()
        try await wait(2.6)
        title = true
        ear?.enter("score/score_title")                                                     // the city is silent, so the phone's own ear plays it
        set { $0.beat = .after }
        try await wait(10)
        title = false
        try await wait(1.4)
        chosen = false; closing = true
        try await until { [self] in chosen }
        closing = false; ear?.enter(nil)
        r.mend(); r.farDoorShut(); r.park(near: hill.at); r.sit()
        try await wait(0.8)
        game.sound?.hush(0); game.sound?.music("score_end", fade: 0.1); ending = false; r.own = false; black = false
        advise("The city stays open. Drive anywhere.")
        try await wait(9); advise(nil)
    }

    private static let flat = "Two hours. The rest of it is nearly flat."
    /// Until that has been heard. Nothing done for twenty seconds, and the glass says what there is to do; again every half minute.
    private func along(_ done: @escaping () -> Bool, _ idle: String, _ near: String) async throws {
        var from = now, at = t
        while !done() {
            try await until { [self] in done() || now - from > 20 || playing || screen != .maya || abs(t - at) > 1 }
            if done() { return }
            if playing || abs(t - at) > 1 { from = now; at = t; try await wait(0.25); continue }
            if now - from <= 20 { try await until { [self] in done() || screen == .maya || playing || now - from > 20 } }
            guard now - from > 20 else { continue }
            let h = screen != .maya ? "The rest of it is still on her phone." : t > 5760 ? near : idle
            tipped[h] = nil; advise(h); from = now - 0; at = t; try await wait(10)
        }
    }

    // MARK: what the rooms ask

    func told(_ what: String) {
        switch what {
        case "stuck door.front": if s.beat != .after { aside { [self] in try await once("j.lift") } }
        case "enter lobby": walkedIn()
        case "enter street": if beyond != nil { if !black { walkedOut() } } else if !black, s.crossed || s.beat == .after { outside() }
        default: break
        }
    }
    func thinks(_ s: String) {}
    /// Every named thing answers: Things.swift says how. Her phone is the one that carries the story on.
    func offers(_ key: String) -> Bool { key == "upstairs/booth.phone" ? !visiting && (s.beat == .marlow && s.dark || s.beat == .booth) : Thing.about(key) != nil }
    func touched(_ key: String) -> Bool {
        guard key == "upstairs/booth.phone" else { return answer(key) }
        guard offers(key) else { return false }
        if !knowing { digits = "" }
        if s.beat == .marlow { set { $0.beat = .booth }; ear?.fx("phone_up_1", 0.7); run { [self] in screen = .maya; advise(nil); try await wait(1); try await say("j.name"); try await booth() } } else { ear?.fx("phone_up_1", 0.7); screen = .maya }
        return true
    }
    /// Only whether. What Jules says about a door is in Things.swift, with the rest.
    func refuses(_ door: String) -> (say: String, sound: String?)? { door.hasPrefix("door.") && door != "door.stair" && door != "door.front" && !(door == "door.booth" && (s.dark || s.beat != .marlow)) ? ("", "door_front_stuck") : nil }
    func light(_ room: String) -> [String: Float]? { s.beat == .after ? nil : room == "street" ? ["neon": 1, "name": 1] : ["beam": 0, "lit": room == "upstairs" && now < things.flash ? 1 : 0] }
    var still: Bool { screen == .maya || menu || black }

    /// The torch in the rooms: Jules's phone until it dies, then hers.
    var hasTorch: Bool { inRooms && (s.beat == .marlow && !s.dark || s.unlocked || s.beat == .after) }
    var canPhone: Bool { s.beat == .car || s.beat == .marlow && !s.dark || s.unlocked }
    func phone() {
        if screen != .none { screen = .none; return }
        if s.beat == .car || s.beat == .marlow { screen = .jules } else { screen = .maya }
    }
    /// She has it in her hand, and it is not the time.
    func tryTape() { if !tapeOpen, speech == nil, !exchanging, small == nil { aside { [self] in try await say("j.notnow") } } }
    /// For somebody who has lost the thread.
    var what: String {
        switch s.beat {
        case .car: return s.declined ? "Somebody in the Marlow declined your call. Go to the doors." : s.rang ? "Her phone rang somewhere close. Call again." : "Call Maya."
        case .marlow: return s.dark ? "The only light is in the booth. Go to it." : "Her phone is ringing somewhere above. Call, and follow it up the stairs."
        case .booth: return s.unlocked ? "Listen to the recording. Three places in it stand out." : "It’s locked with four numbers: a birthday, but not hers. Yours is chalked on the door frame by the balcony, month and day. Put the phone down and look."
        case .street: return "Sam is across the road from the Marlow."
        case .drive: return s.gone ? "Go up to the lookout." : "Drive Sam to the lookout. Answer him when you like."
        case .lookout: return "Listen to the rest of the recording. It is almost flat, but not quite."
        case .after: return "The first fifteen minutes are over. The city is open."
        }
    }
}
