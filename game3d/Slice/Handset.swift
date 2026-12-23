import Combine
import Metal
import SwiftUI
import UIKit
import simd

/// The phones of the story in the world: where each one is, whose hand has it, what is on its glass, and where a finger on the picture lands on it.
/// It reads the story once a frame and tells it nothing: the buttons on the glass do that.
@MainActor final class Handset: ObservableObject {
    enum Pose { case away, hand, corner, cradle }
    static let glass = CGSize(width: 172, height: 373.4)                    // the glass in points. Held up on a phone's side they land at about their own size

    private unowned let slice: Slice
    private var renderer: Renderer { slice.game.renderer }
    private(set) var pose = Pose.away, kind = HeldScreen.Kind.jules, inCar = false
    /// What moves every frame, kept apart so that only the fingers' layer follows it.
    final class Spot: ObservableObject {
        /// Where the glass is in the picture, 0...1 from the upper left: upper left, upper right, lower right, lower left.
        @Published fileprivate(set) var quad: [CGPoint] = []
        @Published fileprivate(set) var winder: CGPoint?                    // the window's handle, when it is in view
    }
    let spot = Spot()
    @Published private(set) var raised = false                              // it is before Jules's eyes, whatever the story asks
    @Published private(set) var wide = false                                // turned on its side in both hands
    @Published private(set) var rolling = false                                        // the car is moving: the phone keeps to the side of the road
    @Published private(set) var atWheel = false                             // behind the wheel, wherever the eye is. The controls lie over the picture and stay there
    @Published private(set) var up = false                                  // it can be touched
    @Published private(set) var parked = false                              // it sits in the cradle, in view
    @Published var asking = UserDefaults.standard.bool(forKey: "pad") { didSet { stale() } }       // the numbers are wanted
    var scrolled: CGFloat { shell(kind).y("chat " + shell(kind).thread) }
    var read = Set<String>()                                                             // threads that have been opened
    var finger: CGPoint? { didSet { if finger != nil { touched = clock; if oldValue == nil { landed = clock } } } }
    private var landed: Float = -9                                                      // since when the finger is down

    private var jules: LiveGlass?, maya: LiveGlass?, loading = false, at = V4(), aimed = false, lull: Float = 0, carry: Float = 0, wet: Float = 0, shake: Float = 0, clock: Float = 0, rings = 0, turning: Float = -1, opened: Float = 0, focus: Float = 0, heard: AnyCancellable?
    init(_ s: Slice) { slice = s; heard = s.objectWillChange.sink { [weak self] in MainActor.assumeIsolated { self?.stale() } } }

    // MARK: what is there

    /// 64 MB of hands and the two phones, read away from the picture.
    func open() {
        Task.detached(priority: .utility) { for (n, s) in [("birthday", 900), ("birthday", 40), ("park", 900), ("park", 40)] as [(String, CGFloat)] { _ = Art.image(n, max: s) } }          // the first look at a picture decodes it
        let r = renderer, folder = r.shelf.folder.deletingLastPathComponent().appendingPathComponent("city/things/hands_jules")
        if r.phones == nil { r.phones = try? HeldScreen(file: r.shelf.folder.appendingPathComponent("phone/held.bin"), device: r.device, library: r.library, color: r.hdr, samples: r.samples) }
        guard r.hands == nil, !loading else { return }
        loading = true
        Task { [weak self] in
            let gone = Tried.lost, h: HandModel? = gone ? nil : await Task.detached(priority: .utility) { try? HandModel(folder: folder, device: r.device, queue: r.queue, library: r.library) }.value
            if Tried.late > 0 { while let me = self, me.pose != .hand { try? await Task.sleep(for: .milliseconds(50)) }; try? await Task.sleep(for: .seconds(Tried.late)) }          // the tests: the hands come when the phone is up already
            self?.loading = false; guard let me = self else { return }; me.failed = h == nil || r.phones == nil
            h?.glow = V3(0.18, 0.24, 0.33); h?.wet = 0.4; h?.goods = false; r.hands = h
        }
    }
    func close() { Kept.letGo(); renderer.hands = nil; renderer.phones = nil; renderer.soft.much.x = 0; slice.stage?.city?.hud.drive.onPhone = nil; slice.stage?.city?.hud.hushed = false; slice.stage?.city?.hud.told = false; jules = nil; maya = nil; pose = .away; spot.quad = []; up = false; parked = false }

    /// What the story wants on somebody's screen, and where. How fast the car goes has no say in it: what Jules has picked up stays in the hand until it is put down.
    private var wanted: (Pose, HeldScreen.Kind) {
        let s = slice, whose: HeldScreen.Kind = s.screen == .maya || s.showing || s.s.beat != .car && s.s.beat != .marlow ? .maya : .jules
        guard !s.black else { return (.away, whose) }
        if s.showing || s.screen == .maya || pretend { return (.hand, .maya) }
        if s.screen == .jules { return (.hand, .jules) }
        if s.line != .idle, !inCar { return (.corner, .jules) }
        return (inCar && s.canPhone ? .cradle : .away, whose)
    }

    /// Where a place on the page (172 across, from the upper left) is seen in the picture, 0...1: reckoned from the thing itself, for the touch test.
    private var drawn: (float4x4, float4x4, Float)?
    func landing(_ p: CGPoint) -> CGPoint? {
        guard let d = drawn else { return nil }
        let at = V3((Float(p.x / Self.glass.width) * 2 - 1) * HeldScreen.half.x, (1 - 2 * Float(p.y / Self.glass.height)) * HeldScreen.half.y, HeldScreen.deep)
        return Self.seen((d.0 * V4(at, 1)).xyz, d.1, d.2, slice.game.aspect)
    }

    // MARK: a way out

    /// What the story waits for on the glass, if it does.
    enum Page: String { case dash, call, line, lock, pad, ring, tape, notes, pieces }
    var page: Page? {
        let s = slice; guard !s.black else { return nil }
        if s.showing { return .pieces }
        if ringing { return s.picked ? nil : .ring }
        if s.screen == .maya { return !s.s.unlocked ? (asking ? .pad : .lock) : s.page == .tape ? .tape : .notes }
        if s.screen == .jules { return s.line == .idle ? .call : .line }
        if s.line == .calling { return .line }
        return parked && s.canPhone && s.hint != nil && !s.choices ? .dash : nil
    }
    /// Nobody may be stuck because a touch did not land, or because a hand could not be read: then the same things stand beside it in plain letters.
    /// They come for VoiceOver, when the glass cannot work, after many touches that met nothing, and after a long minute in which nothing happened at all.
    @Published private(set) var helping = false
    private var failed = false, touched: Float = -9, idle: Float = 0, lost: Float = 0, mark = "", before: Page?
    private func attend(_ dt: Float) {
        guard !slice.paused else { return }
        let p = page, s = slice, sh = shell(kind), now = "\(p?.rawValue ?? "")\(s.line)\(s.digits)\(s.playing)\(sh.layer)\(sh.tab)\(s.playing ? 0 : Int(s.t))", voice = Tried.spoken
        if now != mark || finger != nil { if now != mark, helping { sh.forget() }; mark = now; idle = 0 }
        idle = s.playing || s.speech != nil || rolling ? 0 : idle + dt; lost = p != nil && pose == .hand && !up ? lost + dt : 0
        let broken = failed || renderer.phones == nil && !loading || lost > 3
        var on = p != nil && p == before && helping
        if let p {
            if broken || voice { on = !(voice && !broken && (p == .dash || p == .line && pose != .hand)) }
            else if p != .line, p != .dash, sh.missed >= 6 || idle > 60 && sh.worked == 0 { on = true }          // the phone has its own button on the dash, and its own buttons on the glass
        }
        before = p; if on != helping { helping = on }
    }

    // MARK: what the phones know

    private lazy var shells: [HeldScreen.Kind: Shell] = {
        var all: [HeldScreen.Kind: Shell] = [:]
        for k in [HeldScreen.Kind.jules, .maya] {
            let s = Shell(locked: k == .maya, app: k == .maya ? .recorder : .phone); all[k] = s
            s.changed = { [weak self] in self?.stale() }
            s.click = { [weak self] key in guard let me = self else { return }; if me.slice.game.settings.haptics { UIImpactFeedbackGenerator(style: key ? .light : .soft).impactOccurred(intensity: key ? 0.75 : 0.6) }; if key, me.shell(me.kind).layer != "pad" { me.slice.ear?.fx("ui_key", 0.10) } }
            s.opened = { [weak self] in guard let me = self else { return }; me.asking = true }
            s.shut = { [weak self] in self?.slice.showing = false }
            s.leave = { [weak self] in self?.lower() }
            s.refused = { [weak self] _ in self?.refuse() }
        }
        return all
    }()
    func shell(_ k: HeldScreen.Kind) -> Shell { shells[k]! }
    func learnt(_ k: HeldScreen.Kind, _ s: [Shell.Spot]) {
        let sh = shell(k), new = sh.spots.map { $0.id + ($0.on ? "" : " off") } != s.map { $0.id + ($0.on ? "" : " off") }; sh.spots = s
        if new, helping { Task { @MainActor in self.objectWillChange.send() } }                       // the plain letters say what the glass offers, and that is known only once it is drawn
    }
    var still: Bool { Tried.calm }
    var missed: Int { max(4, 3 + slice.s.calls) }
    var canCall: Bool { slice.canCall }
    var speaking: Bool { slice.speech != nil || slice.exchanging || slice.small != nil }
    private(set) var seven = false, shiver: CGFloat = 0
    private var since: Float = 0, beat: Slice.Beat?, paged = Slice.Page.tape, opened9 = false, wrong = 0, shivers: Float = 0, refused: Float = -9
    var samRang: String { String(format: "11:%02d PM", min(59, slice.s.called ?? 24)) }
    /// The hour on the glass. It follows the story, and goes on by itself only as far as the story allows.
    /// No clock ever goes back, and none jumps while it is looked at: what a new part of the evening adds is there before the dash comes into sight.
    private var latest: [HeldScreen.Kind: Int] = [:]
    func minutes(_ k: HeldScreen.Kind) -> Int { let m = max(latest[k] ?? 0, told(k)); latest[k] = m; return m }
    private func told(_ k: HeldScreen.Kind) -> Int {
        if k == .maya { return 11 * 60 + Int(flow) }
        let s = slice.s, on = Int((clock - since) / 60), h = 11 * 60
        if k == .jules { return s.beat == .car ? h + (s.declined ? 9 : s.rang ? 8 : 7) : h + 12 + min(on, 7) }
        switch s.beat { case .car, .marlow, .booth: return h + 21 + (s.beat == .booth && slice.incoming ? 3 : 0); case .street: return slice.roam?.way == .driving ? h + 39 : h + 34 + min(on, 4); case .drive: return h + 39 + min(on, 12); default: return h + 52 + min(on, 7) }
    }
    func time(_ k: HeldScreen.Kind) -> String { let m = minutes(k); return String(format: "%d:%02d", m / 60, m % 60) }
    func charge(_ k: HeldScreen.Kind) -> Int { if k == .jules { return slice.s.battery }; switch slice.s.beat { case .car, .marlow, .booth: return 41; case .street: return 38; case .drive: return 34; default: return 30 } }
    func waiting(_ a: Shell.App, _ k: HeldScreen.Kind) -> Int { a == .phone && !read.contains("phone \(k)") ? (k == .jules ? 1 : missed + 1) : 0 }
    /// Not a call Jules can make now. They say so, and not every time.
    func refuse() { guard slice.speech == nil, !slice.exchanging, slice.small == nil, clock - refused > 5 else { return }; refused = clock; slice.aside { [slice] in try await slice.say("j.notnow") } }
    func greeting() { guard !speaking else { return }; slice.aside { [slice] in try await slice.say("vm") } }
    /// Take 7 is not for Sam's ears.
    func playSeven() { if slice.s.beat == .drive, !slice.s.gone { refuse() } else if !speaking { seven = true; slice.playing ? slice.toggle() : (); slice.playSeven(); stale() } }
    /// In the car the phone stays where it is while it rings. On foot it goes low in the hand, for there is somewhere to walk to.
    func callMaya() { guard slice.canCall else { return }; shell(.jules).hide(false); slice.call(); if !atWheel { slice.screen = .none } }
    /// Back on the dash, or into the pocket.
    func lower() { guard !ringing else { return }; if slice.showing { slice.showing = false }; slice.screen = .none }
    /// The phones hear what the story has done.
    private func follow(_ dt: Float) {
        let s = slice, m = shell(.maya), j = shell(.jules), sill = still
        m.still = sill; j.still = sill
        if beat != s.s.beat { beat = s.s.beat; since = clock; if s.s.beat == .lookout { m.open(.recorder, deep: true, at: true) } }
        if s.s.unlocked != opened9 { opened9 = s.s.unlocked; m.lock.goal = opened9 ? 0 : 1; if opened9 { asking = false; m.open(.recorder, deep: true, at: true); if pose != .hand { m.lock.set(0) } } }
        if !s.s.unlocked, !asking, !s.digits.isEmpty || s.tries > 0 { asking = true }
        if paged != s.page { paged = s.page; paged == .messages ? m.home() : m.open(.recorder, deep: true) }
        func aim(_ g: inout Glide, _ on: Bool, _ sh: Shell) { let v: CGFloat = on ? 1 : 0; if sh.finger == nil, g.goal != v { g.goal = v; if sill { g.set(v) }; stale() } }
        aim(&m.pad, asking && !s.s.unlocked, m); aim(&m.sheet, s.showing, m); aim(&m.call, ringing, m)
        if s.line == .idle, j.aside { j.hide(false) }
        aim(&j.call, s.line != .idle && !j.aside, j)
        let k = CGFloat(min(dt, 0.1)); m.step(k); j.step(k)
        if j.call.at > 0 || m.call.at > 0 { stale() }
        if pose == .hand { let sh = shell(kind); if sh.layer == "list phone" { read.insert("phone \(kind)") } }
        if seven, s.small == nil { seven = false; stale() }
        if s.tries > wrong, !sill { shivers = 0.45 }; wrong = s.tries
        if shivers > 0 { shivers = max(0, shivers - dt); shiver = CGFloat(sin(shivers * 42) * shivers * 18); stale() }
        run(dt)
        let t = minutes(kind); if t != told { told = t; stale() }
    }
    /// Her clock, in minutes past eleven. It runs like any other; a part of the evening sets how early and how late it can be, and it never jumps while it is looked at.
    private lazy var flow: Float = max(Float(slice.s.clock ?? 0), span.lowerBound)
    private var span: ClosedRange<Float> {
        switch slice.s.beat {
        case .car, .marlow, .booth: return slice.incoming ? 24.0...33.9 : 21.0...33.9
        case .street: return 25.0...40.9
        case .drive: return 27.0...52.9
        default: return 35.0...59.9
        }
    }
    private func run(_ dt: Float) {
        let r = span
        if flow < r.lowerBound { flow = min(r.lowerBound, flow + (pose == .hand ? dt / 5 : 60)) } else if flow < r.upperBound { flow = min(r.upperBound, flow + dt / 60) }
        if Int(flow) != slice.s.clock || slice.incoming && slice.s.called == nil { slice.keep(clock: Int(flow)) }
    }
    private var told = 0, seen0: [CGPoint]?
    /// Somebody is ringing. The tests may pretend it, where the story has no call.
    var ringing: Bool { slice.incoming || pretend }
    var pretend = false { didSet { stale() } }
    /// Held up to Sam. The phone shows what is being talked about, and still does when it is picked up again.
    func show(_ e: Slice.Exhibit) {
        let m = shell(.maya); slice.show(e)
        switch e { case .messages: m.thread = "sam"; m.open(.messages, deep: true); case .voicemail: m.tab = "voicemail"; m.open(.phone, deep: false); default: m.open(.recorder, deep: true) }
    }
    /// Wrong numbers typed before it was picked up this time.
    private(set) var sour = 0 { didSet { if sour != oldValue { stale() } } }
    /// To the next thing that can be heard, or the one before, and it plays from there: every stop has a sound and its words.
    func skip(_ by: Int) {
        guard slice.tapeOpen else { slice.tryTape(); return }
        let marks = slice.maya.subtitles.map(\.at).filter { $0 < slice.reach - 1 }, t = slice.t
        guard let to = by > 0 ? marks.first(where: { $0 > t + 0.6 }) : marks.last(where: { $0 < t - (slice.playing ? 2.5 : 1) }) else { UINotificationFeedbackGenerator().notificationOccurred(.warning); return }
        slice.seek(max(0, to - 0.4)); slice.dropped(); if !slice.playing { slice.toggle() }
    }
    func answer() { if pretend { pretend = false } else { slice.answer() } }
    /// What can be pressed there now, for plain letters and for the tests.
    var offered: [Shell.Spot] { let sh = shell(kind), l = sh.layer; return sh.spots.filter { guard case .tap = $0.act else { return false }; return $0.layer == l || $0.layer == "bar" } }
    /// What stands there to be read, for VoiceOver.
    var reading: [String] {
        let sh = shell(kind)
        switch sh.layer {
        case "deep messages": return Chatter.all(kind).first { $0.id == sh.thread }.map { c in [c.name] + c.lines.map { ($0.mine ? (kind == .maya ? "Maya: " : "Jules: ") : c.name + ": ") + $0.text } } ?? []
        case "deep mail": return [Chatter.show.0, Chatter.show.1 + ", " + Chatter.show.2] + Chatter.show.3
        case "lock": return ["Friday, October 2", time(kind)] + (kind == .maya ? ["Jules, \(missed) missed calls, now", "Missed call, no name, 11:00 PM"] : [])
        case "home", "list clock": return ["Friday, October 2", time(kind)]
        default: return []
        }
    }

    // MARK: once a frame

    /// After the world has moved and before it is drawn.
    /// Every picture, with the eye it is drawn from: the test measures there.
    static var each: ((Shot, Float, Roam?) -> Void)?
    func tick(_ shot: Shot, _ dt: Float, roam: Roam?) {
        Self.each?(shot, dt, roam)
        clock += dt
        if let p = pending { waited += dt; if waited > 0.6 { pending = nil; p() } }        // whatever the hand does, what was touched happens
        follow(dt); attend(dt)
        if slice.black { _ = ready([.maya, .jules], dark: true) }
        let car = roam?.cabin, still = Tried.calm, h = renderer.hands
        inCar = car != nil; renderer.indoors = roam == nil
        let wheel = roam?.way == .driving; if wheel != atWheel { atWheel = wheel }
        let speed = abs(roam?.car.speed ?? 0); lull = speed > 1 ? 0 : lull + dt
        let on = wheel && (speed > 1.6 || rolling && lull <= 2); if rolling != on { rolling = on }           // a short stop is no stop
        let (want, whose) = wanted, tall = slice.game.aspect < 1
        let mayas = shell(.maya), side = want == .hand && whose == .maya && slice.game.aspect > 1.2 && !wheel && slice.s.unlocked && !slice.incoming && !slice.showing && mayas.app == .recorder && mayas.front.goal > 0.5 && mayas.depth(.recorder).goal > 0.5
        if want == .hand, pose == .hand, whose == kind, side != wide { h?.play(still ? (side ? "wide_hold" : "phone_hold") : side ? "phone_turn" : "phone_unturn", then: side ? "wide_hold" : "phone_hold", ease: still ? 0.001 : 0.18) }
        if want != pose || whose != kind {
            let was = pose, held = was == .hand || was == .corner, holds = want == .hand || want == .corner
            if holds, !held || whose != kind { h?.play(still ? (side ? "wide_hold" : "phone_hold") : side ? "wide_up" : "phone_up", then: side ? "wide_hold" : "phone_hold", ease: still ? 0.001 : 0.18); carry = was == .cradle && !still ? 0 : 1; if !held { aimed = false } }
            else if held, !holds { h?.play(wide ? "wide_down" : "phone_down", speed: still ? 6 : 1) }
            if holds, !held { sour = slice.tries }                                    // picked up afresh, it has forgotten the last wrong number
            pose = want; kind = whose
        }
        if side != wide { wide = side; shell(.maya).wide = side; stale() }
        // Hands that were read late, or were taken away for something else, take hold of it again: a phone that is wanted is never lost.
        if pose == .hand || pose == .corner, let h, h.playing == nil || h.playing == "wheel" { h.play(side ? "wide_hold" : "phone_hold", ease: 0.001) }
        if raised != (pose == .hand) { raised = pose == .hand }
        button(roam)
        let holds = pose == .hand || pose == .corner, t = tan(shot.fov * .pi / 360)
        // How the hand is shown: turned to the right, turned up (radians), nearer (0...1 of the reading place), and nearer still by going to it (metres).
        let goal = place(t, tall: tall)
        if !aimed || still { at = goal; aimed = true } else if finger == nil || !atWheel { at += (goal - at) * (1 - exp(-dt * (atWheel ? 5 : 7))) }
        if slice.incoming, !slice.picked, slice.ripples != rings { rings = slice.ripples; shake = 1.6 }
        shake = max(0, shake - dt)
        let eye = Self.eye(shot); var near = shot; near.yaw += at.x; near.pitch += at.y
        if shake > 0, !still { near.yaw += sin(clock * 151) * 0.0045 * min(1, shake * 3); near.pitch += cos(clock * 173) * 0.0045 * min(1, shake * 3) }
        let view = Self.eye(near); near.eye += view.columns.1.xyz * at.w
        h?.closer = holds ? at.z : 0; h?.fore = holds && inCar; h?.shaded = inCar || roam == nil ? 1 : atWheel ? 0.22 : 0.4
        h?.touch = holds ? finger.map { HandTouch(at: SIMD2(Float($0.x / Self.glass.width), 1 - Float($0.y / Self.glass.height)), down: 1) } ?? (wide ? nil : HandTouch(at: SIMD2(1.12, 0.62), down: 0)) : nil      // upright and idle, the thumb keeps out of the words' way
        h?.tick(near, dt, car: roam?.byHand == true && (h?.playing == nil || h?.playing == "wheel") ? nil : car, steering: roam?.car.steering ?? 0)
        // The phone itself.
        let far = (tall ? HeldScreen.half.x / 0.66 : HeldScreen.half.y / 0.94) / t                       // without hands it hangs there by itself
        let bare = view * Self.move(V3(0, far, 0)) * float4x4(simd_quatf(angle: .pi / 2, axis: V3(1, 0, 0)))
        // what the closer look does to all that is held, about the same eye
        func seenBy(_ m: float4x4) -> float4x4 { guard let l = h?.lens else { return m }; let k = float3x3(l.columns.0.xyz, l.columns.1.xyz, l.columns.2.xyz); var o = float4x4(V4(k * m.columns.0.xyz, 0), V4(k * m.columns.1.xyz, 0), V4(k * m.columns.2.xyz, 0), V4()); o.columns.3 = V4(near.eye + k * (m.columns.3.xyz - near.eye), 1); return o }
        let going = h?.playing == "phone_down" || h?.playing == "wide_down", mine = h?.held.map(seenBy)
        var m: float4x4? = holds ? mine ?? (h == nil ? bare : nil) : going ? mine : nil
        let rest = car.map { $0 * HeldScreen.dash }
        if holds { carry = min(1, carry + dt / 0.42); if carry < 1, let a = rest, let b = m { m = Self.between(a, b, carry * carry * (3 - 2 * carry)) } }
        else if pose == .cradle, !still { carry = max(0, carry - dt / 0.42); if carry > 0, let a = rest, let b = m { m = Self.between(a, b, carry * carry * (3 - 2 * carry)) } else { m = nil } }
        let parkedNow = pose == .cradle && m == nil && rest != nil
        if parkedNow { m = rest }
        let out = roam != nil && !atWheel; wet += ((out && m != nil ? 0.5 : 0) - wet) * (1 - exp(-dt * (out ? 0.25 : 1)))
        renderer.phones?.cradle = slice.black || slice.s.beat == .after && slice.visiting ? nil : rest
        guard let m else { focus *= exp(-dt * 6); renderer.soft.much.x = focus; renderer.phones?.items = desk(roam); show([], up: false, parked: false); h?.screen = nil; h?.glow = V3(); return }
        let g = glass(kind), lit = pose == .cradle && slice.line == .idle ? Float(0.16) : kind == .jules ? 0.68 : 0.72
        let low = parkedNow || pose == .corner, w = self.want(kind, far: low)
        let k = dots(low, dt, seen0, rests: parkedNow || pose == .corner && carry >= 1 || holds && carry >= 1 && simd_length(goal - at) < 0.02)
        if low || wide || ready([kind], at: k) {
            g.want(k)
            if !low, !wide, shell(kind).lock.at == 1, shell(kind).pad.at > 0 || shell(kind).rests { _ = ready([kind], at: k, dark: true) }          // what lies behind the lock, before it is wanted
            g.refresh(clock, w, LiveNow(slice)) { face(kind, low) } }
        if let p = Self.proof, g.shows(self.want(kind, far: low)) { p("\(kind) \(low ? "far" : shell(kind).layer)") { g.wrong { face(kind, low) } } }
        _ = kind == .maya ? desk(roam) : []
        renderer.phones?.items = (kind == .jules ? desk(roam) : []) + [.init(kind: kind, m: m, close: holds || !parkedNow, screen: g.texture, bright: lit, wet: wet)]
        h?.glow = g.mean * (atWheel ? 1.0 : 2.0) * lit * 0.7
        drawn = (m, eye, t)
        // Where that is in the picture.
        let q = Self.corners.map { Self.seen((m * V4($0, 1)).xyz, eye, t, slice.game.aspect) }; seen0 = q.contains { $0 == nil } ? nil : q.map { $0! }
        if holds, carry >= 1, shake == 0, simd_length(goal - at) < 0.02, h?.playing == "phone_hold" || h?.playing == "wide_hold", !q.contains(where: { $0 == nil }) { learn(q.map { $0! }, t, tall: tall, dt) }
        let much = pose == .hand && !atWheel && !q.contains { $0 == nil } ? carry : 0; focus += (much - focus) * (1 - exp(-dt * 6))
        if much > 0 { let p = q.map { SIMD2(Float($0!.x), Float($0!.y)) }; (renderer.soft.a, renderer.soft.b) = (V4(p[0].x, p[0].y, p[1].x, p[1].y), V4(p[2].x, p[2].y, p[3].x, p[3].y)) }
        renderer.soft.much = V4(focus, slice.game.aspect, 0, 0)
        show(q.contains { $0 == nil } ? [] : q.map { $0! }, up: holds && carry >= 1, parked: parkedNow)
        handle(car, eye, t, roam, dt)
    }
    /// Her phone where she left it, on the desk of the booth: the same thing that is held later, with its own screen. Never there and in the hand at once.
    private var gone: Bool?
    private func desk(_ r: Roam?) -> [HeldScreen.Item] {
        let g = slice.game; guard r == nil, let q = g.loaded["upstairs"] else { gone = nil; return [] }
        let away = slice.s.unlocked || kind == .maya && (pose == .hand || renderer.hands?.playing == "phone_down" || renderer.hands?.playing == "wide_down"); if gone != away { gone = away; q.show("booth.phone", !away) }
        guard !away, g.room == "upstairs", let b = q.bounds(of: "booth.phone") else { return [] }
        var m = float4x4(simd_quatf(angle: .pi / 2 - 0.22, axis: V3(0, 0, 1))); m.columns.3 = V4((b.lo.x + b.hi.x) / 2, (b.lo.y + b.hi.y) / 2, b.hi.z - 0.0026, 1)          // its glass a millimetre and a half over the plain one of the room, which it covers

        let l = glass(.maya); l.want(likely); var w = self.want(.maya, far: false); w.often = 2; w.free = false; if ready([.maya]) { l.refresh(clock, w, LiveNow(slice)) { face(.maya, false) } }
        return [.init(kind: .maya, m: m, close: false, screen: l.texture, bright: 0.72, wet: 0)]
    }
    /// At the wheel the phone's button lies with the others there. It brings the phone up and sends it back, in every view of the car.
    private func button(_ r: Roam?) {
        guard let hud = slice.stage?.city?.hud else { return }
        let d = hud.drive, q = seat, over = atWheel && pose == .hand && !rolling && q.mid.x - q.long * 0.25 < box.width * 0.54            // standing, the large phone lies where the way is told; nobody needs telling then
        if hud.hushed != over { hud.hushed = over }
        d.full = atWheel && pose == .hand; hud.told = slice.tip != nil
        let on = atWheel && !slice.black && slice.canPhone && !ringing
        if on != (d.onPhone != nil) { d.onPhone = on ? { [weak self] in guard let me = self else { return }; me.slice.screen != .none || me.slice.showing ? me.lower() : me.slice.phone() } : nil }
    }
    private func show(_ q: [CGPoint], up u: Bool, parked p: Bool) {
        if q.count != spot.quad.count || zip(q, spot.quad).contains(where: { hypot($0.x - $1.x, $0.y - $1.y) > 0.0006 }) { spot.quad = q }
        if u != up { up = u; if !u { finger = nil } }
        if p != parked { parked = p }
    }
    private func glass(_ k: HeldScreen.Kind) -> LiveGlass {
        if k == .jules { if jules == nil { jules = LiveGlass(renderer) }; return jules! }
        if maya == nil { maya = LiveGlass(renderer) }; return maya!
    }
    /// What drawing the pages has cost so far, for the tour's notes.
    var painted: Int { (jules?.times ?? 0) + (maya?.times ?? 0) }
    var costs: String { [jules, maya].compactMap { $0 }.map { String(format: "%d pictures, %.2f ms each", $0.times, 1000 * $0.cost / Double(max(1, $0.times))) }.joined(separator: "; ") }
    /// The story has changed something: the glass is drawn again when there is time.
    func stale() { for s in shells.values { s.objectWillChange.send() } }
    /// Where the moving parts lie on the page that is being drawn.
    func lives(_ k: HeldScreen.Kind, _ s: [LiveSpot]) { glass(k).spots = s }
    private func face(_ k: HeldScreen.Kind, _ far: Bool) -> AnyView { shell(k).objectWillChange.send(); return AnyView(PhoneFace(slice: slice, set: self, kind: k, far: far)) }
    /// Everything that can be seen on a page, as one number: only when it is another one is the page drawn again. What moves by itself has a number of its own, as long as the page round it is at rest.
    /// Something new on a page has to be added here. The test `-proof YES` finds what was forgotten.
    private func want(_ k: HeldScreen.Kind, far: Bool) -> LiveGlass.Want {
        let s = slice, sh = shell(k); var h = Hasher(), m = Hasher(), w = LiveGlass.Want(), moves = false
        h.combine(far); h.combine(wide); h.combine(still); sh.sign(&h)
        h.combine(minutes(k)); h.combine(charge(k)); h.combine(waiting(.phone, k)); h.combine(waiting(.messages, k)); h.combine(missed); h.combine(atWheel); h.combine(ringing); h.combine(speaking); h.combine(seven); h.combine(sour); h.combine(shiver)
        h.combine(s.line); h.combine(s.subtitle?.on == "voicemail"); h.combine(s.picked); h.combine(s.playing); h.combine(s.tapeOpen); h.combine(s.reach); h.combine(s.knowing); h.combine(s.digits.count); h.combine(s.tries); h.combine(s.showing); h.combine(s.canCall); h.combine(s.canGiveUp)
        h.combine(s.s.beat); h.combine(s.s.rang); h.combine(s.s.declined); h.combine(s.s.unlocked); if sh.sheet.at > 0 { for e in s.exhibits { h.combine(e.rawValue) } }
        let calls = far ? k == .jules && s.line == .calling : sh.call.at > 0 && (k == .maya ? ringing && !s.picked : s.line == .calling)
        if calls { m.combine(Int(s.now * 2.2)); if !still, !far { m.combine(Int(s.now * 30)) }; moves = true }
        if !far, k == .maya, wide || sh.app == .recorder && sh.depth(.recorder).at > 0 && sh.front.at > 0 && sh.lock.at < 1 && sh.call.at < 1 { m.combine(s.t); moves = true }
        // at rest, and nothing lies over it that would have to be drawn over it again
        let alone = far || sh.rests && shiver == 0 && (sh.call.at == 1 || sh.call.at == 0 && sh.sheet.at == 0 && sh.drop.at == 0)
        if moves { if alone { w.moving = m.finalize() | 1 } else { h.combine(m.finalize()) } }
        w.page = h.finalize()
        w.free = !far && (finger != nil || clock - touched < 1.5 || !sh.rests && !rolling)
        w.often = far ? 5 : w.free ? 31 : rolling ? 15 : 31
        return w
    }
    /// How fine the picture has to be: a little finer than the dots of the screen it covers. Found once the phone is at rest, and kept for that place.
    private var fine: [Int: CGFloat] = [:], place0 = 0, plenty: Float = 0
    private func dots(_ far: Bool, _ dt: Float, _ box: [CGPoint]?, rests: Bool) -> CGFloat {
        let most: CGFloat = tall ? 4.4 : wide ? 4.6 : 3.8, p = (far ? 1 : 0) + (wide ? 2 : 0) + (tall ? 4 : 0) + (rolling ? 8 : 0) + (atWheel ? 16 : 0) + (pose == .corner ? 32 : 0) + Int(slice.game.aspect * 100) * 64
        if p != place0 { place0 = p; plenty = 0 }
        guard rests, let q = box, q.count == 4, let d = slice.stage?.layer.drawableSize else { plenty = 0; return min(most, fine[p] ?? (far ? 1.9 : wide ? most : likely)) }
        func long(_ a: CGPoint, _ b: CGPoint) -> CGFloat { hypot((a.x - b.x) * d.width, (a.y - b.y) * d.height) }
        let need = max(long(q[0], q[1]), long(q[1], q[2]), long(q[2], q[3]), long(q[3], q[0])) / Self.glass.height * 1.12, step = [1, 1.4, 1.9, 2.5, 3.1].first { $0 >= need } ?? most, now = min(most, fine[p] ?? (far || wide ? most : likely))
        if step != now { plenty += dt; if plenty > 0.4, far || wide || ready([kind], at: step) { plenty = 0; fine[p] = step } } else { plenty = 0 }
        return min(most, fine[p] ?? now)
    }
    private var tall: Bool { box.width < box.height }
    /// The same step, before the phone is up: from where it will be held. So a page is not drawn too fine first and then once more.
    private var likely: CGFloat {
        let most: CGFloat = tall ? 4.4 : 3.8, need = seat.long * (slice.stage?.layer.contentsScale ?? 3) / Self.glass.height * 1.12
        return min(most, [1, 1.4, 1.9, 2.5, 3.1].first { $0 >= need } ?? most)
    }
    /// What costs most on the pages is drawn while the screen is dark, one part a picture, or else in the first pictures of lifting the phone. True when nothing is missing.
    private func ready(_ ks: [HeldScreen.Kind], at size: CGFloat? = nil, dark: Bool = false) -> Bool {
        guard box.width > 10, !Kept.off else { return true }
        let z = size ?? likely
        for k in ks { let s = shell(k); if s.lock.at > 0.004 || dark && k == .maya && !slice.s.unlocked { for part in KeptParts.lock { if part.missing(k, self, z) { part.draw(k, self, slice, s, z); return false } } }
            if s.lock.at < 0.98 || dark, KeptParts.home.missing(k, self, z) { KeptParts.home.draw(k, self, slice, s, z); return false } }
        return true
    }
    /// For the test: the glass, whenever nothing on it should be older than what is wanted.
    static var proof: ((String, () -> Double) -> Void)?

    // MARK: a finger on the phone in the cradle

    private var pending: (() -> Void)?, waited: Float = 0, cranking = false
    /// at: metres from the middle of the phone. It happens when the finger is there; at once when the car moves, or nothing should move.
    func tap(_ at: SIMD2<Float>, _ go: @escaping () -> Void) {
        guard pending == nil else { return }
        guard !Tried.calm, !Tried.spoken, let car = slice.roam?.cabin, let h = renderer.hands else { go(); return }
        pending = go; waited = 0
        if !h.reach(for: "cradle_tap", at: car * HeldScreen.dash * Self.move(V3(at.x, at.y, HeldScreen.deep)), speed: 1.5, each: { [weak self] on in if on > 0.9, let p = self?.pending { self?.pending = nil; p() } }) { pending = nil; go() }
    }

    // MARK: the window

    /// Jules looks round, takes the handle and turns it.
    func wind() {
        guard let r = slice.roam, turning < 0 else { return }
        if slice.screen != .none { lower() }                                               // it takes a hand
        r.rig.toward = SIMD2(-0.86, -0.62); turning = 0
    }
    private func handle(_ car: float4x4?, _ eye: float4x4, _ t: Float, _ r: Roam?, _ dt: Float) {
        guard let car, let r else { if spot.winder != nil { spot.winder = nil }; if turning >= 0 { r?.rig.toward = nil; turning = -1; cranking = false }; return }
        if slice.s.beat == .car, !cranking { r.window += simd_clamp(opened - r.window, -dt * 0.45, dt * 0.45) }
        let p = slice.window && turning < 0 ? Self.seen((car * V4(0.77, -0.288, 0.565, 1)).xyz, eye, t, slice.game.aspect) : nil, seen = p.flatMap { (0.04...0.96).contains($0.x) && (0.04...0.96).contains($0.y) ? $0 : nil }
        if (seen == nil) != (spot.winder == nil) || seen.map({ hypot($0.x - spot.winder!.x, $0.y - spot.winder!.y) > 0.002 }) == true { spot.winder = seen }
        guard turning >= 0 else { return }
        let was = turning; turning += dt
        if was < 0.7, turning >= 0.7 {
            slice.wind(); opened = slice.wound ? 1 : 0
            // The left hand on the winder, and the glass goes as far as the handle has been turned.
            cranking = !rolling && !Tried.calm && renderer.hands?.reach(for: "window_down", at: car * HandModel.winder, back: !slice.wound) { [weak r] a in r?.window = simd_clamp(a / 1150, 0, 1); r?.windowGoal = simd_clamp(a / 1150, 0, 1) } == true
        }
        if turning > (cranking ? 5.0 : 2.9) { r.rig.toward = nil; turning = -1; cranking = false }
    }

    // MARK: arithmetic

    /// The picture's size in points, and what its edges keep for themselves, each on its own. They may change while the phone is held: then it glides to its new place, still in the hand.
    var box = CGSize(width: 852, height: 393), edge = EdgeInsets()
    /// Where in the picture the phone belongs: its middle and its length, in points. From the shape alone, never from the kind of device.
    var seat: (mid: CGPoint, long: CGFloat) {
        let w = box.width, h = box.height, k: CGFloat = 0.487, tall = w < h
        if atWheel { return pose == .corner ? free(true, 0.62) : free(rolling, 1) }
        if wide { return (CGPoint(x: w / 2, y: h * 0.56), min(0.80 * w, 0.66 * h / k)) }                              // room for the words above it
        if pose == .corner {
            let long = h * (tall ? 0.36 : 0.60); return (CGPoint(x: w - max(8, edge.trailing * 0.6) - long * k / 2, y: h * (tall ? 0.655 : 0.42) + long / 2), long)
        }
        if tall {                                                                       // the words stand below it, and the pause button beside or above it
            var top = edge.top + 14, long = min(h - top - edge.bottom - 92, 0.68 * w / k)
            if (w + long * k) / 2 > w - edge.trailing - 72 { top = edge.top + 66; long = min(h - top - edge.bottom - 92, 0.68 * w / k) }
            return (CGPoint(x: w / 2, y: top + long / 2), long)
        }
        let long = h * 0.91; return (CGPoint(x: min(w - max(8, edge.trailing) - 70 - long * k / 2, w * 0.67), y: h * 0.505), long)
    }
    /// What lies over the picture at the wheel: the pedals and buttons, the pause button, the phone's own button, and the map.
    var kept: [CGRect] {
        let w = box.width, h = box.height; var all = slice.stage?.city?.hud.drive.taken ?? []
        all.append(CGRect(x: w - edge.trailing - 68, y: edge.top + 10, width: 50, height: 50))
        if all.count > 5, let p = slice.stage?.city?.hud.drive.ownButton { all.append(p) }
        all.append(CGRect(x: 0, y: 0, width: max(edge.leading, 16) + 120, height: edge.top + 134))
        if w < h, rolling { all.append(CGRect(x: 0, y: 0, width: w, height: edge.top + 128)) }; return all
    }
    private var found: (key: String, seat: (mid: CGPoint, long: CGFloat))?
    /// The largest place for it that is clear of all that. On the move the road is kept free as well.
    private func free(_ moving: Bool, _ part: CGFloat) -> (mid: CGPoint, long: CGFloat) {
        let w = box.width, h = box.height, k: CGFloat = 0.487, tall = w < h, all = kept, key = "\(box)\(edge)\(moving)\(part)\(all)"
        if let f = found, f.key == key { return f.seat }
        let keep = all.map { $0.insetBy(dx: -7, dy: -7) }, lo = w * (moving ? tall ? 0.46 : 0.56 : 0.30), top = max(8, edge.top), hi = w - max(8, edge.trailing), end = h - max(8, edge.bottom)
        var best: (CGPoint, CGFloat)?, long = min(end - top, h * 0.92, tall ? w * 0.52 / k : 9999)
        search: while long > 120 {
            var x = hi - long * k / 2
            while x - long * k / 2 >= lo { var y = top + long / 2; while y + long / 2 <= end + 0.5 { let r = CGRect(x: x - long * k / 2, y: y - long / 2, width: long * k, height: long); if !keep.contains(where: { $0.intersects(r) }) { best = (CGPoint(x: x, y: y), long); break search }; y += 6 }; x -= 5 }
            long -= 5
        }
        let s = best ?? (CGPoint(x: w * 0.75, y: h * 0.32), h * 0.5), out = (mid: s.0, long: s.1 * part); found = (key, out); return out
    }
    /// How the hand has to be shown for that. A first guess, and what was learnt from where it really landed.
    private var trims: [Int: V3] = [:], correcting = false
    private var post: Int { (pose == .corner ? 4 : 0) + (wide ? 2 : 0) + (atWheel ? 1 : 0) + (atWheel && rolling ? 8 : 0) }
    private func place(_ t: Float, tall: Bool) -> V4 {
        let a = slice.game.aspect, across = tall ? t : t * a, up = tall ? t / a : t, s = seat, more = trims[post] ?? V3(0, 0, 1)
        let x = (Float(s.mid.x / box.width) - 0.5) * 2 * across, y = (0.5 - Float(s.mid.y / box.height)) * 2 * up
        func near(_ size: Float, _ full: Float, _ away: Float) -> Float { away * (full / size - 1) }       // how far to go for that size
        if wide { return V4(atan(x) + more.x, y + more.y, 1, near(2 * across * Float(s.long / box.width) * more.z, 1.66, 0.30)) }
        let size = 2 * up * Float(s.long / box.height) * more.z, c = simd_clamp((size - 0.33) / 0.723, 0, 1)
        return V4(atan(x) + more.x, y + 0.237 * (1 - c) + 0.042 * c + more.y, c, size > 1.053 ? near(size, 1.053, 0.27) : 0)
    }
    /// The hand lies quiet: is the glass where it belongs? Small breaths are left alone.
    private func learn(_ q: [CGPoint], _ t: Float, tall: Bool, _ dt: Float) {
        let a = slice.game.aspect, across = tall ? t : t * a, up = tall ? t / a : t, s = seat, w = box.width, h = box.height
        let mid = q.reduce(CGPoint.zero) { CGPoint(x: $0.x + $1.x / 4, y: $0.y + $1.y / 4) }, long = (hypot((q[3].x - q[0].x) * w, (q[3].y - q[0].y) * h) + hypot((q[2].x - q[1].x) * w, (q[2].y - q[1].y) * h)) / 2 / 0.955
        let off = V3(Float(s.mid.x / w - mid.x) * 2 * across, Float(mid.y - s.mid.y / h) * 2 * up, Float(s.long / max(1, long)) - 1), much = max(abs(off.x), abs(off.y), abs(off.z) * 0.5)
        if much > 0.022 { correcting = true } else if much < 0.005 { correcting = false }
        guard correcting else { return }
        var m = trims[post] ?? V3(0, 0, 1); let k = 1 - exp(-dt * 7)
        m.x = simd_clamp(m.x + off.x * k, -0.4, 0.4); m.y = simd_clamp(m.y + off.y * k, -0.4, 0.4); m.z = simd_clamp(m.z * (1 + off.z * k), 0.7, 1.4); trims[post] = m
    }

    private static let corners = [V3(-HeldScreen.half.x, HeldScreen.half.y, HeldScreen.deep), V3(HeldScreen.half.x, HeldScreen.half.y, HeldScreen.deep), V3(HeldScreen.half.x, -HeldScreen.half.y, HeldScreen.deep), V3(-HeldScreen.half.x, -HeldScreen.half.y, HeldScreen.deep)]
    private static func eye(_ s: Shot) -> float4x4 {
        var m = float4x4(simd_quatf(angle: -s.yaw, axis: V3(0, 0, 1)) * simd_quatf(angle: s.pitch, axis: V3(1, 0, 0)) * simd_quatf(angle: s.roll, axis: V3(0, 1, 0))); m.columns.3 = V4(s.eye, 1); return m
    }
    private static func move(_ p: V3) -> float4x4 { var m = matrix_identity_float4x4; m.columns.3 = V4(p, 1); return m }
    private static func between(_ a: float4x4, _ b: float4x4, _ k: Float) -> float4x4 {
        if k > 0.999 { return b }
        func q(_ m: float4x4) -> simd_quatf { simd_quatf(float3x3(simd_normalize(m.columns.0.xyz), simd_normalize(m.columns.1.xyz), simd_normalize(m.columns.2.xyz))) }
        var m = float4x4(simd_slerp(q(a), q(b), k)); m.columns.3 = simd_mix(a.columns.3, b.columns.3, V4(repeating: k)); return m
    }
    private static func seen(_ p: V3, _ eye: float4x4, _ t: Float, _ aspect: Float) -> CGPoint? {
        let q = (eye.inverse * V4(p, 1)).xyz; guard q.y > 0.01 else { return nil }
        let k = aspect < 1 ? SIMD2(1 / t, aspect / t) : SIMD2(1 / (t * aspect), 1 / t)
        return CGPoint(x: Double(0.5 + 0.5 * k.x * q.x / q.y), y: Double(0.5 - 0.5 * k.y * q.z / q.y))
    }
}

// MARK: - Fingers

/// Over the picture, and taking only what lands on the phone, on its holder or on the window's handle. Everything else goes to what lies below: the wheel, the pedals, the map.
struct HandsetTouch: UIViewRepresentable {
    let slice: Slice, set: Handset
    func makeUIView(context: Context) -> GlassFingers { GlassFingers(slice, set) }
    func updateUIView(_ v: GlassFingers, context: Context) {}
}
final class GlassFingers: UIView {
    private unowned let slice: Slice, set: Handset
    private enum Aim { case glass, raise, hang, wind }
    private var mine: UITouch?, aim = Aim.glass, bend = matrix_identity_double3x3, whose: Shell?
    init(_ s: Slice, _ h: Handset) { slice = s; set = h; super.init(frame: .zero); isMultipleTouchEnabled = true; backgroundColor = .clear; isAccessibilityElement = false }
    required init?(coder: NSCoder) { fatalError() }

    private func quad() -> [CGPoint] { set.spot.quad.map { CGPoint(x: $0.x * bounds.width, y: $0.y * bounds.height) } }
    private func aim(at p: CGPoint) -> Aim? {
        guard !Tried.shut else { return nil }
        let q = quad()
        if q.count == 4 {
            let x = q.map(\.x), y = q.map(\.y), r = CGRect(x: x.min()!, y: y.min()!, width: x.max()! - x.min()!, height: y.max()! - y.min()!)
            if set.pose == .hand, set.up {
                // A little beyond the glass still counts, for a thumb that comes in from its edge; never what belongs to a button.
                let g = Self.across(q).inverse * SIMD3(p.x, p.y, 1), u = g.x / g.z, v = g.y / g.z, s = Handset.glass
                if u > -9, u < s.width + 9, v > -8, v < s.height + 16, (0...s.width).contains(u) && (0...s.height).contains(v) || !set.atWheel || !set.kept.contains(where: { $0.contains(p) }) { return .glass }
            } else if set.parked || set.pose == .corner && set.up {
                let b = r.insetBy(dx: min(-7, (r.width - 60) / 2), dy: min(-6, (r.height - 96) / 2)), talking = slice.line == .calling
                if b.contains(p) { return talking && p.y > r.minY + r.height * (set.parked ? 0.5 : 0.4) ? .hang : .raise }
            }
        }
        if let w = set.spot.winder, hypot(p.x - w.x * bounds.width, p.y - w.y * bounds.height) < 37 { return .wind }
        return nil
    }
    override func point(inside p: CGPoint, with e: UIEvent?) -> Bool { aim(at: p) != nil }
    private func place(_ t: UITouch) -> CGPoint { let p = t.location(in: self), g = bend * SIMD3(p.x, p.y, 1); return CGPoint(x: g.x / g.z, y: g.y / g.z) }

    override func touchesBegan(_ ts: Set<UITouch>, with e: UIEvent?) {
        guard mine == nil, let t = ts.first, let a = aim(at: t.location(in: self)) else { return }
        mine = t; aim = a
        guard a == .glass else { return }
        bend = Self.across(quad()).inverse                                                 // the hand sways, a thumb does not: this touch keeps the glass as it was when it came down
        let p = place(t); whose = set.shell(set.kind); set.finger = p; whose?.down(p, t.timestamp)
    }
    override func touchesMoved(_ ts: Set<UITouch>, with e: UIEvent?) {
        guard let t = mine, ts.contains(t), aim == .glass else { return }
        for c in e?.coalescedTouches(for: t) ?? [t] { let p = place(c); set.finger = p; whose?.move(p, c.timestamp) }
    }
    override func touchesEnded(_ ts: Set<UITouch>, with e: UIEvent?) { if let t = mine, ts.contains(t) { end(t, true) } }
    override func touchesCancelled(_ ts: Set<UITouch>, with e: UIEvent?) { if let t = mine, ts.contains(t) { end(t, false) } }
    private func end(_ t: UITouch, _ ok: Bool) {
        mine = nil
        if aim == .glass { let p = place(t); set.finger = nil; whose?.up(p, t.timestamp, ok: ok && set.pose == .hand); whose = nil; return }
        guard ok, aim(at: t.location(in: self)) == aim else { return }
        switch aim {
        case .raise: slice.phone()
        case .hang: set.parked ? set.tap(SIMD2(0, -0.040)) { [slice] in slice.hangUp() } : slice.hangUp()
        case .wind: set.wind()
        case .glass: break
        }
    }
    /// From a place on the glass, in its points, to the picture.
    static func across(_ q: [CGPoint]) -> double3x3 {
        let s = Handset.glass, (a, b, c, d) = (q[0], q[1], q[2], q[3]), dx1 = b.x - c.x, dx2 = d.x - c.x, dx3 = a.x - b.x + c.x - d.x, dy1 = b.y - c.y, dy2 = d.y - c.y, dy3 = a.y - b.y + c.y - d.y, k = dx1 * dy2 - dx2 * dy1
        guard abs(k) > 1e-6 else { return matrix_identity_double3x3 }
        let g = (dx3 * dy2 - dx2 * dy3) / k, h = (dx1 * dy3 - dx3 * dy1) / k
        return double3x3(SIMD3((b.x - a.x + g * b.x) / s.width, (b.y - a.y + g * b.y) / s.width, g / s.width), SIMD3((d.x - a.x + h * d.x) / s.height, (d.y - a.y + h * d.y) / s.height, h / s.height), SIMD3(a.x, a.y, 1))
    }
}
