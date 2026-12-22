import SwiftUI

struct Recording: Decodable {
    struct Line: Decodable { let at: Double, to: Double, who: String, text: String }
    let start: Double, length: Double, ring: Double, subtitles: [Line], wave: [Float]
    static let maya: Recording = {
        guard let u = Bundle.main.url(forResource: "recording", withExtension: "json", subdirectory: "sound"), let d = try? Data(contentsOf: u), let r = try? JSONDecoder().decode(Recording.self, from: d) else { fatalError("no recording") }
        return r
    }()
    func clock(_ t: Double) -> String { let s = Int(start + t); return String(format: "%d:%02d:%02d PM", (s / 3600 + 11) % 12 + 1, s / 60 % 60, s % 60) }
    func line(at t: Double) -> Line? { subtitles.last { $0.at <= t && t < $0.to } }
}

/// Step 1 of SLICE.md: the first and last minutes of "Voicemail" with a black screen. Nobody is told what to think; what they did and what they say afterwards is kept on the phone.
@MainActor final class Test: ObservableObject {
    enum Scene: String { case cover, car, lobby, stairs, landing, dead, desk, tape, title, ask, thanks }
    enum Side: Int, CaseIterable { case left = -1, ahead = 0, right = 1; var word: String { self == .left ? "Left" : self == .right ? "Right" : "Straight on" } }
    struct Said: Equatable { var who = "", text = "" }

    @Published private(set) var scene = Scene.cover
    @Published private(set) var said: Said?
    @Published private(set) var calling = false
    @Published private(set) var declined = false
    @Published private(set) var busy = false
    @Published private(set) var window = false
    @Published private(set) var battery = 6
    @Published private(set) var time = "11:05"
    @Published private(set) var rung = 0
    @Published private(set) var from = Side.ahead            // counts each ring that is heard, and where it came from
    @Published private(set) var playing = false
    @Published private(set) var t = 0.0
    @Published private(set) var racing = false
    @Published var answers = ["", "", ""]
    let maya = Recording.maya
    static let questions = ["What just happened?", "You rang at 11:09, and it stopped after two rings. What do you think happened?", "What would you do next?"]

    private let ear: Ear?
    private var calls = 0, call: Task<Void, Never>?, began = Date(), log: [String] = [], heard: Set<String> = [], wrong = 0, clock: Task<Void, Never>?, still = 0.0, dragging = false, grain = 0.0
    private let tap = UIImpactFeedbackGenerator(style: .soft)

    init() { ear = try? Ear(); ear?.onStop = { [weak self] in self?.hold() } }
    private func note(_ s: String) { let d = Int(Date().timeIntervalSince(began)); log.append(String(format: "%d:%02d  %@", d / 60, d % 60, s)) }
    private func rest(_ s: Double) async { try? await Task.sleep(for: .seconds(s)) }
    private func say(_ text: String, _ who: String = "") { said = Said(who: who, text: text); UIAccessibility.post(notification: .announcement, argument: text) }
    /// The phone rang, or the headphones came out.
    private func hold() { hangUp(); if scene == .tape { pause() } }

    // MARK: the car

    func start() {
        began = Date(); log = []; heard = []; wrong = 0; calls = 0; answers = ["", "", ""]; battery = 6; time = "11:05"; t = 0; window = false; declined = false; still = 0
        scene = .car; note("began"); busy = true
        call = Task {
            for _ in 0..<2 { ear?.line("line_ringing"); await rest(4) }
            await voicemail()
            guard !Task.isCancelled else { return }
            ear?.enter("car_roof_rain", 0.55); await rest(1.2); said = nil; time = "11:08"; busy = false
        }
    }
    /// It is always just her.
    private func voicemail() async {
        ear?.line("line_open"); await rest(0.5)
        guard !Task.isCancelled else { return }
        say("It’s Maya.", "Maya’s voicemail"); await rest(1.7)
        guard !Task.isCancelled else { return }
        say("I’m probably recording something, so. Shh.", "Maya’s voicemail"); await rest(2.9)
        guard !Task.isCancelled else { return }
        ear?.line("line_beep"); await rest(0.6); said = nil
    }
    func wind() { window.toggle(); ear?.fx("switch_light_1", 0.5); ear?.enter(window ? "loop_rain_door" : "car_roof_rain", window ? 0.5 : 0.55); note(window ? "window down" : "window up") }

    // MARK: calling

    private var place: (ring: String, side: Side) {
        switch scene {
        case .lobby: return ("ring_1_lobby", .right)
        case .stairs: return ("ring_2_stairs", .left)
        case .landing: return ("ring_3_landing", .ahead)
        default: return ("ring_0_street", .right)
        }
    }
    func ringMaya() {
        guard !calling, !busy else { return hangUp() }
        calls += 1; let n = calls, here = scene; calling = true; declined = false; said = nil; note("call \(n) from the \(scene.rawValue)")
        call = Task {
            for k in 0..<(n == 2 ? 2 : 4) {
                ear?.line("line_ringing", 0.8); await rest(0.7)
                guard !Task.isCancelled else { return }
                // The first time, the ring in the building starts only with the second one in your ear.
                if n > 1 || k > 0 {
                    let p = place; ear?.ring(p.ring, side: Float(p.side.rawValue), here == .car && !window ? 0.62 : 1); from = p.side; rung += 1; tap.impactOccurred(intensity: 0.5)
                    if n == 1, k == 1 { note("first ring from inside") }
                }
                await rest(n == 2 && k == 1 ? 1.1 : 3.3)
                guard !Task.isCancelled else { return }
            }
            if n == 2 { ear?.hangUp(); ear?.line("line_declined"); declined = true; calling = false; time = "11:09"; battery = 4; note("declined"); return }
            await voicemail()
            guard !Task.isCancelled else { return }
            spend(); calling = false
        }
    }
    private func spend() { battery = [.car: 5, .lobby: 3, .stairs: 2, .landing: 1][scene] ?? battery }
    func hangUp() { guard calling else { return }; call?.cancel(); ear?.hangUp(); calling = false; said = nil; spend() }
    var maySeeDoor: Bool { scene == .car && calls >= 2 && !calling }

    // MARK: inside

    func goIn() {
        note("went in"); busy = true; declined = false; said = nil; time = "11:12"
        Task {
            ear?.fx("car_door_open"); await rest(1); ear?.fx("car_door_close"); ear?.enter("bed_street", 0.6); await rest(2.2)
            ear?.fx("lock_key"); await rest(1.6); ear?.fx("door_front_stuck_1"); await rest(1.3); ear?.fx("door_front_open_1"); await rest(1.2)
            scene = .lobby; ear?.enter("bed_lobby", 0.8); await rest(1); ear?.fx("door_front_close"); await rest(1.4); busy = false
        }
    }
    func go(_ side: Side) {
        guard !busy, [.lobby, .stairs, .landing].contains(scene) else { return }
        hangUp(); busy = true; said = nil
        let right = side == place.side, here = scene; note("\(here.rawValue): \(side.word.lowercased())\(right ? "" : ", wrong way")")
        Task {
            let floor = here == .lobby ? "terrazzo" : "boards"
            for k in 0..<(right ? 9 : 4) { ear?.fx("step_\(k > 4 && right ? "metal" : floor)_\(k % 6 + 1)", 0.8, side: Float(side.rawValue)); await rest(0.56) }
            if !right {
                wrong += 1; say(here == .lobby ? "A wall of old photographs." : here == .stairs ? "A locked door." : "The top of the stairs again.")
                for k in 0..<4 { await rest(0.5); ear?.fx("step_\(floor)_\(k % 6 + 1)", 0.6, side: Float(side.rawValue)) }
                await rest(0.6); busy = false; return
            }
            switch here {
            case .lobby: scene = .stairs; ear?.enter("bed_stairs", 0.8); busy = false
            case .stairs: scene = .landing; busy = false
            default: await top()
            }
        }
    }
    private func top() async {
        ear?.fx("door_office_open_1"); battery = 0; await rest(1.2); scene = .dead; ear?.fx("torch_off"); ear?.enter(nil); note("phone died"); await rest(3.4)
        scene = .desk; ear?.ring("phone_buzz", side: 0, 0.5); tap.impactOccurred(); busy = false; note("saw her phone")
    }
    var missed: Int { calls + 1 }
    func pickUp() {
        busy = true; ear?.fx("phone_up_1")
        Task { await rest(0.8); say("The passcode is your birthday. Of course it is."); await rest(3.2); said = nil; scene = .tape; busy = false; note("opened the recording"); follow() }
    }

    // MARK: the recording

    static let places: [(name: String, a: Double, b: Double)] = [("9:12", 472, 486), ("9:13", 540, 566), ("9:17", 784, 800), ("10:41", 5819, 5826)]
    private func follow() {
        clock?.cancel()
        clock = Task {
            var last = CACurrentMediaTime()
            while !Task.isCancelled, scene == .tape {
                try? await Task.sleep(for: .milliseconds(33))
                let now = CACurrentMediaTime(), dt = now - last; last = now
                guard playing, !dragging, !racing else { continue }
                t = ear?.now ?? min(maya.length, t + dt)
                for p in Self.places where t > p.a + 2.5 && t < p.b + 4 && !heard.contains(p.name) { heard.insert(p.name); note("heard \(p.name)") }
                still = t > 5820 ? still + dt : 0
                if still > 85, t < maya.ring - 60 { await race() }
                if t >= maya.length - 0.06 { ended() }
            }
        }
    }
    /// They have sat and listened. The clock runs on to where it stops, the breathing with it.
    private func race() async {
        racing = true; note("let it run on"); let a = t, b = maya.ring - 14
        for k in 1...200 { let u = Double(k) / 200; t = a + (b - a) * u * u * (3 - 2 * u); await rest(0.03); if !playing { racing = false; still = 0; return } }
        ear?.play(from: b); racing = false; still = 0
    }
    func toggle() { playing ? pause() : play() }
    func play() { if t > maya.length - 0.5 { t = 0 }; ear?.play(from: t); playing = true }
    func pause() { ear?.pause(); playing = false }
    /// A finger on the line: you hear what you pass.
    func drag(to v: Double) {
        t = max(0, min(maya.length - 0.3, v)); still = 0
        let now = CACurrentMediaTime()
        if !dragging { dragging = true; grain = 0 }
        if now - grain > 0.14 { grain = now; ear?.play(from: t, 0.7) }
    }
    func drop() { guard dragging else { return }; dragging = false; playing = true; ear?.play(from: t); note("to \(maya.clock(t))") }
    func skip(_ s: Double) { t = max(0, min(maya.length - 1, t + s)); still = 0; if playing { ear?.play(from: t) } }
    /// For VoiceOver: from one caption to the next.
    func next(_ way: Int) {
        let l = maya.subtitles, k = way > 0 ? l.first { $0.at > t + 0.5 } : l.last { $0.at < t - 2 }
        if let k { t = max(0, k.at - 0.4); still = 0; play(); note("to \(maya.clock(t))") }
    }
    private func ended() {
        playing = false; ear?.pause()
        note("reached the last ring")
        guard heard.isSuperset(of: ["9:12", "9:17"]) else { note("but had not heard: " + ["9:12", "9:17"].filter { !heard.contains($0) }.joined(separator: ", ")); return }
        scene = .title
        Task { await rest(6); scene = .ask }
    }

    // MARK: afterwards

    func done() {
        scene = .thanks; note("finished"); save()
    }
    var report: String {
        "VOICEMAIL, sound test\n\(began.formatted(date: .abbreviated, time: .shortened))\nCalls \(calls), wrong turns \(wrong), heard: \(Self.places.map(\.name).filter(heard.contains).joined(separator: ", "))\n\n"
            + zip(Self.questions, answers).map { "\($0)\n\($1.isEmpty ? "(no answer)" : $1)" }.joined(separator: "\n\n") + "\n\n" + log.joined(separator: "\n") + "\n"
    }
    /// Every run is a text file in the app's folder, which the Files app shows.
    private func save() {
        guard let d = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first else { return }
        let f = DateFormatter(); f.locale = Locale(identifier: "en_US_POSIX"); f.dateFormat = "yyyy-MM-dd HHmmss"
        try? report.write(to: d.appendingPathComponent("Test \(f.string(from: began)).txt"), atomically: true, encoding: .utf8)
    }
    func again() { ear?.enter(nil); scene = .cover; said = nil }
}
