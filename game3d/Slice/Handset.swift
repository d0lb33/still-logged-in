import Combine
import Metal
import SwiftUI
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
    @Published private(set) var rolling = false                             // the car is moving: the phone stays on the dash
    @Published private(set) var up = false                                  // it can be touched
    @Published private(set) var parked = false                              // it sits in the cradle, in view
    // what the pages of the phones remember: they are drawn twice, once on the glass and once for fingers and VoiceOver
    @Published var asking = UserDefaults.standard.bool(forKey: "pad") { didSet { stale() } }
    @Published var thread = "sam" { didSet { stale() } }
    @Published var scrolled: CGFloat = 0 { didSet { stale() } }
    var longest: CGFloat = 0
    /// The call was made and the phone put back where it was, still talking.
    @Published var setDown = false
    var finger: CGPoint? { didSet { if finger != nil { touched = clock; if oldValue == nil { landed = clock } } } }
    private var landed: Float = -9                                                      // since when the finger is down

    private var jules: LiveGlass?, maya: LiveGlass?, loading = false, at = V4(), aimed = false, shown: CGFloat = 1, carry: Float = 0, wet: Float = 0, shake: Float = 0, clock: Float = 0, rings = 0, turning: Float = -1, opened: Float = 0, focus: Float = 0, heard: AnyCancellable?
    init(_ s: Slice) { slice = s; heard = s.objectWillChange.sink { [weak self] in MainActor.assumeIsolated { self?.stale() } } }

    // MARK: what is there

    /// 64 MB of hands and the two phones, read away from the picture.
    func open() {
        let r = renderer, folder = r.shelf.folder.deletingLastPathComponent().appendingPathComponent("city/things/hands_jules")
        if r.phones == nil { r.phones = try? HeldScreen(device: r.device, library: r.library, color: r.hdr, samples: r.samples) }
        guard r.hands == nil, !loading else { return }
        loading = true
        Task { [weak self] in
            let gone = Tried.lost, h: HandModel? = gone ? nil : await Task.detached(priority: .utility) { try? HandModel(folder: folder, device: r.device, queue: r.queue, library: r.library) }.value
            self?.loading = false; guard let me = self else { return }; me.failed = h == nil || r.phones == nil
            h?.glow = V3(0.18, 0.24, 0.33); h?.wet = 0.4; h?.goods = false; r.hands = h
        }
    }
    func close() { renderer.hands = nil; renderer.phones = nil; renderer.soft.much.x = 0; stage(1, 1); jules = nil; maya = nil; pose = .away; spot.quad = []; up = false; parked = false }

    /// What the story wants on somebody's screen, and where.
    private var wanted: (Pose, HeldScreen.Kind) {
        let s = slice, whose: HeldScreen.Kind = s.screen == .maya || s.showing || s.s.beat != .car && s.s.beat != .marlow ? .maya : .jules
        guard !s.black else { return (.away, whose) }
        if inCar, rolling { return (s.canPhone || s.screen != .none ? .cradle : .away, whose) }
        if s.showing || s.screen == .maya { return (.hand, .maya) }
        if s.screen == .jules { return (inCar && setDown && s.line != .idle ? .cradle : .hand, .jules) }
        if s.line == .calling, !inCar { return (.corner, .jules) }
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
        if s.showing { return rolling ? nil : .pieces }                                 // on the move they are letters already
        if s.incoming { return s.picked ? nil : .ring }
        if s.screen == .maya { return !s.s.unlocked ? (asking ? .pad : .lock) : s.page == .tape ? .tape : .notes }
        if s.screen == .jules { return s.line == .idle ? .call : .line }
        if s.line == .calling { return .line }
        return parked && s.canPhone && s.hint != nil && !s.choices ? .dash : nil
    }
    /// Nobody may be stuck because a touch did not land, or because a hand could not be read: then the same things stand beside it in plain letters.
    @Published private(set) var helping = false
    private var failed = false, helped = false, touched: Float = -9, idle: Float = 0, lost: Float = 0, mark = "", before: Page?, proven = Set<Page>()
    private func attend(_ dt: Float) {
        let p = page, s = slice, now = "\(p?.rawValue ?? "")\(s.line)\(s.digits)\(s.playing)\(thread)\(Int(scrolled))\(s.playing ? 0 : Int(s.t))", voice = Tried.spoken
        if now != mark { if clock - touched < 0.7, let b = before { proven.insert(b); idle = 0; if p == b { helping = false } }; mark = now; idle = 0 }
        idle = s.playing ? 0 : idle + dt; lost = p != nil && pose == .hand && !up ? lost + dt : 0
        let broken = failed || renderer.phones == nil && !loading || lost > 3
        var on = p != nil && p == before && helping
        if let p {
            if broken || voice { on = !(voice && !broken && (p == .dash || p == .line && pose != .hand)) }
            else if p != .line, helped && proven.isEmpty || idle > (proven.contains(p) || p == .notes ? 20 : 8) { on = true; if p != .dash, up || Tried.shut { helped = true } }   // who needed them once, and never got the glass to answer, need not wait again
        }
        before = p; if on != helping { helping = on }
    }
    func callMaya() { if inCar { setDown = true }; slice.call(); if !inCar { slice.screen = .none } }

    // MARK: once a frame

    /// After the world has moved and before it is drawn.
    func tick(_ shot: Shot, _ dt: Float, roam: Roam?) {
        clock += dt
        if let p = pending { waited += dt; if waited > 0.6 { pending = nil; p() } }        // whatever the hand does, what was touched happens
        attend(dt)
        if !asking, !slice.digits.isEmpty || slice.tries > 0 { asking = true }
        let car = roam?.cabin, still = Tried.calm, h = renderer.hands
        inCar = car != nil; renderer.indoors = roam == nil
        if slice.line == .idle, setDown { setDown = false }
        let speed = abs(roam?.car.speed ?? 0), moves = inCar && (rolling ? speed > 0.35 : speed > 0.9)
        if moves != rolling { rolling = moves }
        let (want, whose) = wanted, tall = slice.game.aspect < 1
        let side = want == .hand && whose == .maya && slice.game.aspect > 1.2 && slice.s.unlocked && slice.page == .tape && !slice.incoming && !slice.showing
        if want == .hand, pose == .hand, whose == kind, side != wide { h?.play(still ? (side ? "wide_hold" : "phone_hold") : side ? "phone_turn" : "phone_unturn", then: side ? "wide_hold" : "phone_hold", ease: still ? 0.001 : 0.18) }
        if want != pose || whose != kind {
            let was = pose, held = was == .hand || was == .corner, holds = want == .hand || want == .corner
            if holds, !held || whose != kind { h?.play(still ? (side ? "wide_hold" : "phone_hold") : side ? "wide_up" : "phone_up", then: side ? "wide_hold" : "phone_hold", ease: still ? 0.001 : 0.18); carry = was == .cradle && !still ? 0 : 1; if !held { aimed = false } }
            else if held, !holds { h?.play(wide ? "wide_down" : "phone_down", speed: still ? 6 : 1) }
            pose = want; kind = whose
        }
        if side != wide { wide = side; stale() }
        if raised != (pose == .hand) { raised = pose == .hand }
        stage(pose == .hand && inCar ? 0 : 1, dt)
        let holds = pose == .hand || pose == .corner, t = tan(shot.fov * .pi / 360)
        // How the hand is shown: turned to the right, turned up (radians), nearer (0...1 of the reading place), and nearer still by going to it (metres).
        let goal = place(t, tall: tall)
        if !aimed || still { at = goal; aimed = true } else { at += (goal - at) * (1 - exp(-dt * 7)) }
        if slice.incoming, !slice.picked, slice.ripples != rings { rings = slice.ripples; shake = 1.6 }
        shake = max(0, shake - dt)
        let eye = Self.eye(shot); var near = shot; near.yaw += at.x; near.pitch += at.y
        if shake > 0, !still { near.yaw += sin(clock * 151) * 0.0045 * min(1, shake * 3); near.pitch += cos(clock * 173) * 0.0045 * min(1, shake * 3) }
        let view = Self.eye(near); near.eye += view.columns.1.xyz * at.w
        h?.closer = holds ? at.z : 0
        h?.touch = holds ? finger.map { HandTouch(at: SIMD2(Float($0.x / Self.glass.width), 1 - Float($0.y / Self.glass.height)), down: 1) } ?? (wide ? nil : HandTouch(at: SIMD2(1.0, 0.74), down: 0)) : nil      // upright and idle, the thumb keeps out of the words' way
        h?.tick(near, dt, car: car, steering: roam?.car.steering ?? 0)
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
        let out = roam != nil && !inCar; wet += ((out && m != nil ? 0.5 : 0) - wet) * (1 - exp(-dt * (out ? 0.25 : 1)))
        renderer.phones?.cradle = slice.black || slice.s.beat == .after && slice.visiting ? nil : rest
        guard let m else { focus *= exp(-dt * 6); renderer.soft.much.x = focus; renderer.phones?.items = []; show([], up: false, parked: false); h?.screen = nil; return }
        let g = glass(kind), lit = pose == .cradle && slice.line == .idle ? Float(0.16) : kind == .jules ? 0.46 : 0.5
        g.want(tall ? 5.2 : wide ? 4.6 : 3.4); g.refresh(clock, often: parkedNow || pose == .corner ? 5 : finger != nil || clock - touched < 1.5 || !slice.playing ? 31 : 15) { AnyView(PhoneFace(slice: slice, set: self, kind: kind, far: parkedNow || pose == .corner)) }; seenFar(parkedNow || pose == .corner)
        renderer.phones?.items = [.init(kind: kind, m: m, close: holds || !parkedNow, screen: g.texture, bright: lit, wet: wet)]
        h?.glow = g.mean * (inCar ? 1.0 : 3.4) * lit
        drawn = (m, eye, t)
        // Where that is in the picture.
        let q = Self.corners.map { Self.seen((m * V4($0, 1)).xyz, eye, t, slice.game.aspect) }
        if holds, carry >= 1, shake == 0, simd_length(goal - at) < 0.02, h?.playing == "phone_hold" || h?.playing == "wide_hold", !q.contains(where: { $0 == nil }) { learn(q.map { $0! }, t, tall: tall, dt) }
        let much = pose == .hand && !q.contains { $0 == nil } ? carry : 0; focus += (much - focus) * (1 - exp(-dt * 6))
        if much > 0 { let p = q.map { SIMD2(Float($0!.x), Float($0!.y)) }; (renderer.soft.a, renderer.soft.b) = (V4(p[0].x, p[0].y, p[1].x, p[1].y), V4(p[2].x, p[2].y, p[3].x, p[3].y)) }
        renderer.soft.much = V4(focus, slice.game.aspect, 0, 0)
        show(q.contains { $0 == nil } ? [] : q.map { $0! }, up: holds && carry >= 1, parked: parkedNow)
        handle(car, eye, t, roam, dt)
    }
    private var wasFar = false
    private func seenFar(_ f: Bool) { if f != wasFar { wasFar = f; stale() } }
    /// Standing still with a phone before one's eyes, nobody needs pedals or a map.
    private func stage(_ want: CGFloat, _ dt: Float) {
        guard let hud = slice.stage?.city?.hud else { shown = 1; return }
        shown += (want - shown) * CGFloat(want == 1 ? 1 : min(1, dt * 6)); if abs(want - shown) < 0.02 { shown = want }
        if hud.alpha != shown { hud.alpha = shown }; if hud.isUserInteractionEnabled != (want == 1) { hud.isUserInteractionEnabled = want == 1 }
    }
    private func show(_ q: [CGPoint], up u: Bool, parked p: Bool) {
        // The hand sways and rises, a thumb does not: a button stays where the thumb came down on it, for as long as a press takes.
        let still = finger != nil && clock - landed < 0.7 && q.count == spot.quad.count && !q.isEmpty
        if !still, q.count != spot.quad.count || zip(q, spot.quad).contains(where: { hypot($0.x - $1.x, $0.y - $1.y) > 0.0006 }) { spot.quad = q }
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
    func stale() { jules?.stale = true; maya?.stale = true }

    // MARK: a finger on the phone in the cradle

    private var pending: (() -> Void)?, waited: Float = 0, cranking = false
    /// at: metres from the middle of the phone. It happens when the finger is there; at once when the car moves, or nothing should move.
    func tap(_ at: SIMD2<Float>, _ go: @escaping () -> Void) {
        guard pending == nil else { return }
        guard !rolling, !Tried.calm, !Tried.spoken, let car = slice.roam?.cabin, let h = renderer.hands else { go(); return }
        pending = go; waited = 0
        if !h.reach(for: "cradle_tap", at: car * HeldScreen.dash * Self.move(V3(at.x, at.y, HeldScreen.deep)), speed: 1.5, each: { [weak self] on in if on > 0.9, let p = self?.pending { self?.pending = nil; p() } }) { pending = nil; go() }
    }

    // MARK: the window

    /// Jules looks round, takes the handle and turns it.
    func wind() {
        guard let r = slice.roam, turning < 0 else { return }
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
    /// How the hand has to be shown for that. A first guess, and what was learnt from where it really landed.
    private var trims: [Int: V3] = [:], correcting = false
    private var post: Int { (pose == .corner ? 4 : 0) + (wide ? 2 : 0) + (inCar ? 1 : 0) }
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
        var m = trims[post] ?? V3(0, 0, 1); let k = 1 - exp(-dt * 4)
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

/// SwiftUI on a thing in the world: drawn when it has changed, at most thirty times a second, into a texture with all its smaller sizes.
@MainActor final class LiveGlass {
    private let r: Renderer, painter = ImageRenderer(content: AnyView(EmptyView()))
    private var buffers: [MTLBuffer] = [], next = 0, scale: CGFloat = 0, drawn: Float = -1, w = 0, h = 0, row = 0
    private(set) var texture: MTLTexture?, mean = V3(0.3, 0.35, 0.45), cost = 0.0, times = 0
    var stale = true
    init(_ r: Renderer) { self.r = r }
    func want(_ k: CGFloat) { if k != scale { scale = k; w = Int(Handset.glass.width * k); h = Int(Handset.glass.height * k); row = (w * 4 + 255) / 256 * 256; buffers = []; texture = nil; stale = true } }
    /// often: pictures a second at most. Each takes the processor a few thousandths of a second, and the phone in the player's hand gets warm from it.
    func refresh(_ now: Float, often: Float, _ view: () -> AnyView) {
        guard stale, texture == nil || now - drawn > 1 / often || now < drawn else { return }
        stale = false; drawn = now; let began = CACurrentMediaTime()
        if texture == nil {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm_srgb, width: w, height: h, mipmapped: true); d.usage = .shaderRead; d.storageMode = .private
            texture = r.device.makeTexture(descriptor: d); buffers = (0..<3).compactMap { _ in r.device.makeBuffer(length: row * h, options: .storageModeShared) }
        }
        next = (next + 1) % 3; let b = buffers[next]
        painter.content = view(); painter.proposedSize = .init(Handset.glass)
        guard let c = CGContext(data: b.contents(), width: w, height: h, bitsPerComponent: 8, bytesPerRow: row, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue) else { return }
        c.setFillColor(CGColor(red: 0, green: 0, blue: 0, alpha: 1)); c.fill(CGRect(x: 0, y: 0, width: w, height: h)); c.scaleBy(x: scale, y: scale)
        painter.render(rasterizationScale: scale) { _, draw in draw(c) }
        // its colour as a whole: what it throws on the hand
        let p = b.contents().assumingMemoryBound(to: UInt8.self); var s = V3(); var n: Float = 0
        for y in stride(from: h / 24, to: h, by: h / 12) { for x in stride(from: w / 12, to: w, by: w / 6) { let q = p + y * row + x * 4, v = V3(Float(q[2]), Float(q[1]), Float(q[0])) / 255; s += v * v; n += 1 } }
        mean = s / n + 0.02
        guard let t = texture, let q = r.queue.makeCommandBuffer(), let e = q.makeBlitCommandEncoder() else { return }
        e.copy(from: b, sourceOffset: 0, sourceBytesPerRow: row, sourceBytesPerImage: row * h, sourceSize: MTLSize(width: w, height: h, depth: 1), to: t, destinationSlice: 0, destinationLevel: 0, destinationOrigin: MTLOrigin()); e.generateMipmaps(for: t); e.endEncoding(); q.commit()
        cost += CACurrentMediaTime() - began; times += 1
    }
}

// MARK: - Fingers

/// Over the picture: the same pages again, all but invisible, bent to lie exactly on the phone's glass. So every button there is a real one, for a thumb and for VoiceOver.
struct HandsetTouch: View {
    @ObservedObject var slice: Slice
    @ObservedObject var set: Handset
    @ObservedObject var spot: Handset.Spot
    @GestureState private var down = false                                          // goes back by itself, also when a touch is broken off
    init(slice s: Slice, set h: Handset) { slice = s; set = h; spot = h.spot }
    var body: some View {
        GeometryReader { b in
            let q = spot.quad.map { CGPoint(x: $0.x * b.size.width, y: $0.y * b.size.height) }
            if q.count == 4 {
                if set.up { if set.pose == .corner { corner(q) } else { page(q) } } else if set.parked { cradle(q, b.size) }
            }
            if let w = spot.winder { Button { set.wind() } label: { Color.white.opacity(0.011).frame(width: 74, height: 74) }.position(x: w.x * b.size.width, y: w.y * b.size.height).accessibilityLabel(slice.wound ? "Close the window" : "Wind the window down") }
        }
        .ignoresSafeArea().allowsHitTesting(!Tried.shut)
    }
    private func page(_ q: [CGPoint]) -> some View {
        PhoneFace(slice: slice, set: set, kind: set.kind, far: false).frame(width: Handset.glass.width, height: Handset.glass.height).contentShape(Rectangle())
            .simultaneousGesture(DragGesture(minimumDistance: 0, coordinateSpace: .named("glass")).updating($down) { _, d, _ in d = true }.onChanged { set.finger = $0.location }.onEnded { _ in set.finger = nil })
            .onChange(of: down) { if !down { set.finger = nil } }
            .coordinateSpace(.named("glass")).opacity(Tried.look).projectionEffect(Self.bend(Handset.glass, q))
            .accessibilityAction(.escape) { if !slice.incoming { slice.putAway() } }.accessibilityHidden(Tried.spoken)
    }
    /// A small thing far away needs a bigger place to touch than itself.
    private func box(_ q: [CGPoint]) -> CGRect { let x = q.map(\.x), y = q.map(\.y); return CGRect(x: x.min()!, y: y.min()!, width: x.max()! - x.min()!, height: y.max()! - y.min()!) }
    private func clear(_ name: String, _ r: CGRect, _ go: @escaping () -> Void) -> some View {
        Button(action: go) { Color.white.opacity(0.011).frame(width: r.width, height: r.height) }.accessibilityLabel(name).position(x: r.midX, y: r.midY)
    }
    @ViewBuilder private func cradle(_ q: [CGPoint], _ all: CGSize) -> some View {
        let r = box(q), w = max(60, r.width + 14), x = r.midX - w / 2
        if slice.line == .calling {
            clear("Phone, calling Maya", CGRect(x: x, y: r.midY - max(50, r.height / 2 + 6), width: w, height: max(50, r.height / 2 + 6))) { set.setDown = false }
            clear("Hang up", CGRect(x: x, y: r.midY, width: w, height: max(50, r.height / 2 + 6))) { set.tap(SIMD2(0, -0.040)) { slice.hangUp() } }
        } else { clear("Phone", CGRect(x: x, y: r.midY - max(48, r.height / 2 + 6), width: w, height: max(96, r.height + 12))) { slice.phone() } }
    }
    @ViewBuilder private func corner(_ q: [CGPoint]) -> some View {
        let r = box(q), cut = r.minY + r.height * 0.40
        clear("Phone, calling Maya", CGRect(x: r.minX, y: r.minY, width: r.width, height: cut - r.minY)) { slice.phone() }
        clear("Hang up", CGRect(x: r.minX, y: cut, width: r.width, height: max(50, r.height * 0.34))) { slice.hangUp() }
    }
    /// The one flat picture of a rectangle that lands on these four corners.
    static func bend(_ s: CGSize, _ q: [CGPoint]) -> ProjectionTransform {
        let (a, b, c, d) = (q[0], q[1], q[2], q[3]), dx1 = b.x - c.x, dx2 = d.x - c.x, dx3 = a.x - b.x + c.x - d.x, dy1 = b.y - c.y, dy2 = d.y - c.y, dy3 = a.y - b.y + c.y - d.y, k = dx1 * dy2 - dx2 * dy1
        guard abs(k) > 1e-6 else { return ProjectionTransform() }
        let g = (dx3 * dy2 - dx2 * dy3) / k, h = (dx1 * dy3 - dx3 * dy1) / k; var m = ProjectionTransform()
        m.m11 = (b.x - a.x + g * b.x) / s.width; m.m12 = (b.y - a.y + g * b.y) / s.width; m.m13 = g / s.width
        m.m21 = (d.x - a.x + h * d.x) / s.height; m.m22 = (d.y - a.y + h * d.y) / s.height; m.m23 = h / s.height
        m.m31 = a.x; m.m32 = a.y; m.m33 = 1; return m
    }
}
