import SwiftUI
import UIKit
import simd

/// Presses everything on both phones the way a finger does, in every place the phone can be in, and watches what must hold all the while. On the Mac only.
/// StillLoggedIn -phoneTest FOLDER -scene car|booth|ring|drive|seven|lookout -try 678x466 [-quick YES: only the pictures]
#if targetEnvironment(macCatalyst)
@MainActor enum PhoneTest {
    static let wanted = UserDefaults.standard.string(forKey: "phoneTest") != nil
    private static var stage: Stage!, good = 0, bad = 0, shape = "", size = CGSize.zero, out = "", scene = "", watching = false, faults = Set<String>(), seenPoses: [Handset.Pose] = []
    private static var s: Slice { stage.slice! }
    private static var h: Handset { stage.slice!.handset }
    private static var sh: Shell { h.shell(h.kind) }
    private static var r: Roam? { stage.city?.roam }
    private static var quick: Bool { UserDefaults.standard.bool(forKey: "quick") }

    static func run(_ st: Stage) {
        let d = UserDefaults.standard; out = d.string(forKey: "phoneTest")!; scene = d.string(forKey: "scene") ?? "car"; shape = d.string(forKey: "try") ?? "678x466"
        prepare(); st.startSlice(); stage = st
        let n = shape.split(separator: "x").compactMap { Double($0) }; size = CGSize(width: n[0], height: n[1]); shape = scene + "-" + shape
        setvbuf(stdout, nil, _IONBF, 0)
        Task { await resize(size); Task { await watch() }; await go(); for f in faults.sorted() { print("  FAULT", f) }; report(); print("done \(shape): \(good) right, \(bad) wrong, \(faults.count) faults; \(h.costs)"); exit(bad + faults.count == 0 ? 0 : 1) }
    }
    private static func prepare() {
        Slice.forget()
        guard scene != "car" else { return }
        var s = Slice.Saved(); s.rang = true; s.declined = true; s.crossed = true; s.dark = true
        s.beat = ["booth": .booth, "ring": .booth, "drive": .drive, "seven": .drive, "lookout": .lookout, "swipe": .drive, "buttons": .drive][scene] ?? .car; s.unlocked = scene != "booth"
        if scene == "ring" { s.heard = ["fall", "back"]; s.t = 700; s.said = ["j.slip"] }
        if ["drive", "seven", "lookout", "swipe", "buttons"].contains(scene) { s.heard = ["fall", "back", "speakers"]; s.t = 990 }
        if scene == "drive" { s.said = ["s.lookout", "s.anyway", "s.quiet"] }
        if scene == "seven" { s.gone = true; s.done = [.message, .right, .happy, .desk]; s.said = ["s.lookout", "s.anyway", "s.quiet"] }
        try? FileManager.default.createDirectory(at: Slice.file.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? JSONEncoder().encode(s).write(to: Slice.file)
    }

    // MARK: the window and the mouse

    private static func resize(_ z: CGSize) async {
        guard let w = UIApplication.shared.connectedScenes.compactMap({ $0 as? UIWindowScene }).first else { return }
        w.titlebar?.titleVisibility = .hidden; w.titlebar?.toolbar = nil
        var ask = z
        for _ in 0..<8 {
            w.sizeRestrictions?.minimumSize = ask; w.sizeRestrictions?.maximumSize = ask
            try? await Task.sleep(for: .milliseconds(500)); let b = stage.lens?.bounds.size ?? .zero
            if abs(b.width - z.width) < 2, abs(b.height - z.height) < 2 { break }
            if b.width > 0 { ask = CGSize(width: ask.width * z.width / b.width, height: ask.height * z.height / b.height) }
        }
        print("window", stage.lens?.bounds.size ?? .zero, "asked", z)
    }
    private static var finger: UITouch?, view: UIView?
    private static func call<T>(_ o: NSObject, _ name: String, as t: T.Type) -> (T, Selector)? { let q = NSSelectorFromString(name); guard o.responds(to: q) else { print("    no", name); return nil }; return (unsafeBitCast(o.method(for: q), to: t), q) }
    private typealias Flag = @convention(c) (NSObject, Selector, Bool) -> Void
    private typealias Thing = @convention(c) (NSObject, Selector, AnyObject?) -> Void
    private typealias Number = @convention(c) (NSObject, Selector, Int) -> Void
    private typealias Time = @convention(c) (NSObject, Selector, Double) -> Void
    private typealias Place = @convention(c) (NSObject, Selector, CGPoint, Bool) -> Void
    private typealias Raw = @convention(c) (NSObject, Selector, UnsafeRawPointer?) -> Void
    private static func digit(_ p: CGPoint, _ down: Bool, _ moved: Bool) -> UnsafeRawPointer? {
        typealias Hand = @convention(c) (CFAllocator?, UInt64, UInt32, UInt32, UInt32, UInt32, UInt32, Double, Double, Double, Double, Double, Bool, Bool, UInt32) -> UnsafeRawPointer?
        typealias Tip = @convention(c) (CFAllocator?, UInt64, UInt32, UInt32, UInt32, Double, Double, Double, Double, Double, Bool, Bool, UInt32) -> UnsafeRawPointer?
        typealias Join = @convention(c) (UnsafeRawPointer, UnsafeRawPointer, UInt32) -> Void
        typealias SetInt = @convention(c) (UnsafeRawPointer, UInt32, Int32) -> Void
        guard let k = dlopen("/System/Library/Frameworks/IOKit.framework/IOKit", RTLD_NOW), let h = dlsym(k, "IOHIDEventCreateDigitizerEvent"), let f = dlsym(k, "IOHIDEventCreateDigitizerFingerEvent"), let j = dlsym(k, "IOHIDEventAppendEvent"), let i = dlsym(k, "IOHIDEventSetIntegerValue") else { return nil }
        let now = mach_absolute_time(), mask: UInt32 = moved ? 4 : 3
        guard let hand = unsafeBitCast(h, to: Hand.self)(nil, now, 3, 0, 0, mask, 0, 0, 0, 0, 0, 0, down, down, 0), let tip = unsafeBitCast(f, to: Tip.self)(nil, now, 1, 2, mask, Double(p.x), Double(p.y), 0, 0, 0, down, down, 0) else { return nil }
        unsafeBitCast(i, to: SetInt.self)(hand, 0xB0019, 1); unsafeBitCast(j, to: Join.self)(hand, tip, 0); return hand
    }
    /// type 1 down, 2 up, 6 dragged. at: 0...1 of the picture from the upper left. UIKit gets a touch at that point; the window's own hit test says on what.
    private static func mouse(_ type: UInt, _ at: CGPoint) {
        guard let w = stage.lens?.window else { return }
        let p = CGPoint(x: at.x * w.bounds.width, y: at.y * w.bounds.height), a = UIApplication.shared
        if type == 1 { view = w.hitTest(p, with: nil); finger = UITouch() }
        guard let t = finger, let v = view else { print("    nothing under that point"); return }
        let phase: UITouch.Phase = type == 1 ? .began : type == 2 ? .ended : .moved
        if type == 1 {
            call(t, "setWindow:", as: Thing.self).map { $0.0(t, $0.1, w) }; call(t, "setTapCount:", as: Number.self).map { $0.0(t, $0.1, 1) }
            call(t, "_setLocationInWindow:resetPrevious:", as: Place.self).map { $0.0(t, $0.1, p, true) }; call(t, "setView:", as: Thing.self).map { $0.0(t, $0.1, v) }
            // Newer SwiftUI gives its controls through the hit test with a context: what comes back takes the touch.
            typealias Make = @convention(c) (AnyObject, Selector, CGPoint, Double) -> Unmanaged<AnyObject>?
            typealias Ask = @convention(c) (NSObject, Selector, AnyObject) -> Unmanaged<AnyObject>?
            let make = NSSelectorFromString("contextWithPoint:radius:"), ask = NSSelectorFromString("_hitTestWithContext:")
            if let k = NSClassFromString("_UIHitTestContext"), let m = class_getClassMethod(k, make), v.responds(to: ask), let c = unsafeBitCast(method_getImplementation(m), to: Make.self)(k, make, v.convert(p, from: w), 0)?.takeUnretainedValue() {
                let r = unsafeBitCast(v.method(for: ask), to: Ask.self)(v, ask, c)?.takeUnretainedValue()
                if let r { call(t, "_setResponder:", as: Thing.self).map { $0.0(t, $0.1, r) } }
            }
            if t.responds(to: NSSelectorFromString("setGestureView:")) { call(t, "setGestureView:", as: Thing.self).map { $0.0(t, $0.1, v) } }
            if t.responds(to: NSSelectorFromString("setIsTap:")) { call(t, "setIsTap:", as: Flag.self).map { $0.0(t, $0.1, true) } }
            if t.responds(to: NSSelectorFromString("_setIsTapToClick:")) { call(t, "_setIsTapToClick:", as: Flag.self).map { $0.0(t, $0.1, false) } }
            if t.responds(to: NSSelectorFromString("_setIsFirstTouchForView:")) { call(t, "_setIsFirstTouchForView:", as: Flag.self).map { $0.0(t, $0.1, true) } }
        } else { call(t, "_setLocationInWindow:resetPrevious:", as: Place.self).map { $0.0(t, $0.1, p, false) } }
        call(t, "setPhase:", as: Number.self).map { $0.0(t, $0.1, phase.rawValue) }; call(t, "setTimestamp:", as: Time.self).map { $0.0(t, $0.1, ProcessInfo.processInfo.systemUptime) }
        let hid = digit(p, type != 2, type == 6); if t.responds(to: NSSelectorFromString("_setHidEvent:")) { call(t, "_setHidEvent:", as: Raw.self).map { $0.0(t, $0.1, hid) } }
        guard let e = a.perform(NSSelectorFromString("_touchesEvent"))?.takeUnretainedValue() as? NSObject else { print("    no event"); return }
        if e.responds(to: NSSelectorFromString("_clearTouches")) { e.perform(NSSelectorFromString("_clearTouches")) }
        if e.responds(to: NSSelectorFromString("_setHIDEvent:")) { call(e, "_setHIDEvent:", as: Raw.self).map { $0.0(e, $0.1, hid) } }
        typealias Add = @convention(c) (NSObject, Selector, AnyObject, Bool) -> Void
        call(e, "_addTouch:forDelayedDelivery:", as: Add.self).map { $0.0(e, $0.1, t, false) }
        a.sendEvent(e as! UIEvent); if type == 2 { finger = nil }
    }
    private static func nap(_ t: Double) async { try? await Task.sleep(for: .milliseconds(Int(t * 1000))) }
    /// The world drawn afresh, with the buttons as they are over it: a window's own picture may keep an old frame of the world.
    /// What happens when the app goes away and comes back, asked for on purpose.
    static func aside(_ n: String, _ s: Slice, _ on: () -> Bool) async {
        let t = s.t, now = s.now, was = on(), opened = stage.stepAside(), again = stage.stepAside(); await nap(2)
        let moved = abs(s.t - t) > 0.3 || s.now - now > 0.2, quiet = !s.playing; s.menu = false; await nap(1.5)
        let good = opened && !again && !moved && quiet && on() == was && s.now > now + 0.5
        print(" ", good ? "landed" : "FAILED", "aside with", n, "opened", opened, "twice", again, "went on behind it", moved, "before", was, "after", on(), "from", t, "to", s.t)
    }
    private static func picture(_ n: String) async {
        guard let v = stage.lens?.window, let lens = stage.lens, let g = stage.game else { return }
        let r = g.renderer, w = Int(v.bounds.width * 2), h = Int(v.bounds.height * 2), d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
        d.usage = [.renderTarget, .shaderRead, .shaderWrite]; d.storageMode = .shared
        let early = stage.shot; if UserDefaults.standard.bool(forKey: "oldEye") { await nap(0.1) }
        while r.slots.wait(timeout: .now()) != .success { await nap(0.004) }
        guard let shot = stage.shot else { r.slots.signal(); return }                // only now: while it waited the car drove on, and an older eye would sit in the back seat
        if let early, let c = Self.r, c.way == .driving, c.rig.view == .cabin, c.seated { lateEye.append(simd_length(fromSeat(early.eye, c))); let d = simd_length(fromSeat(shot.eye, c)); check(String(format: "picture %@: the eye is in the seat, %.2f m", n, d), d < 0.25) }
        let t = r.device.makeTexture(descriptor: d)!, c = r.queue.makeCommandBuffer()!; var e = Effort(); e.scale = 1; r.draw(UserDefaults.standard.bool(forKey: "oldEye") ? early ?? shot : shot, effort: e, to: t, commands: c) { _ in }; c.commit()
        await withCheckedContinuation { q in DispatchQueue.global().async { c.waitUntilCompleted(); q.resume() } }
        var bytes = [UInt8](repeating: 0, count: w * h * 4); t.getBytes(&bytes, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
        let info = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue
        let world = CGContext(data: &bytes, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: info)!.makeImage()!
        let over = UIImageView(image: UIImage(cgImage: world)); over.frame = lens.bounds; lens.addSubview(over); await nap(0.05)
        let i = UIGraphicsImageRenderer(bounds: v.bounds).image { _ in v.drawHierarchy(in: v.bounds, afterScreenUpdates: true) }; over.removeFromSuperview()
        try? i.pngData()?.write(to: URL(fileURLWithPath: out).appendingPathComponent("\(shape)-\(n).png"))
    }

    // MARK: what must hold all the while

    private static var pose = Handset.Pose.away, layer = "", allowed = Date.distantPast, moved = [CGPoint](), throttle: Float = 0, brake: Float = 0, steer: Float = 0, calm = Date(), worst = 0.0
    /// Something was done just now that may change what the phone does.
    private static func did(_ t: Double = 1.6) { allowed = max(allowed, Date().addingTimeInterval(t)) }
    private static func watch() async {
        var last = Date(), gaps = [(Date, Double)]()
        measure()
        while true {
            await nap(0.016)
            let gap = Date().timeIntervalSince(last); last = Date(); gaps.append((last, gap)); gaps.removeAll { last.timeIntervalSince($0.0) > 4 }; worst = max(worst, gap)
            guard let hud = stage.city?.hud else { continue }
            if throttle > 0 || brake > 0 { hud.drive.pose(steer: steer, throttle: throttle, brake: brake) }
            guard watching else { pose = h.pose; layer = sh.layer; continue }
            func fault(_ t: String) { if faults.insert(t).inserted { print("  FAULT", t, String(format: "[longest stall in 4 s: %.2f s, %.2f s past the time allowed]", gaps.map(\.1).max() ?? 0, Date().timeIntervalSince(allowed))) } }
            if h.atWheel, hud.alpha < 1 || !hud.isUserInteractionEnabled { fault("the controls went away") }
            if h.helping { fault("plain letters without need on \(sh.layer)") }
            if h.atWheel { let k = h.kept.dropLast(h.box.width < h.box.height && h.rolling ? 1 : 0); for (i, a) in k.enumerated() { for b in k.dropFirst(i + 1) { let o = a.intersection(b); if o.width > 3, o.height > 3 { fault(String(format: "two buttons over each other at %.0f, %.0f and %.0f, %.0f", a.midX, a.midY, b.midX, b.midY)) } } } }
            if Date() > allowed {
                if h.pose != pose { fault("the phone went from \(pose) to \(h.pose) by itself, \(r.map { String(format: "%.0f m/s", $0.car.speed) } ?? "")") }
                if sh.layer != layer { fault("the page went from \(layer) to \(sh.layer) by itself"); for t in turns.suffix(5) { print(String(format: "      %.2f s ago: ", Date().timeIntervalSince(t.0)) + t.1) } }
                if h.atWheel, h.pose == .hand, h.up, Date().timeIntervalSince(calm) > 2.5, h.spot.quad.count == 4 {
                    let q = h.spot.quad.map { CGPoint(x: $0.x * h.box.width, y: $0.y * h.box.height) }, x = q.map(\.x), y = q.map(\.y), all = CGRect(x: x.min()!, y: y.min()!, width: x.max()! - x.min()!, height: y.max()! - y.min()!)
                    for k in h.kept { let i = k.intersection(all); if i.width > 5, i.height > 5 { fault(String(format: "the glass (%.0f %.0f %.0f %.0f) lies %.0f by %.0f over a control at %.0f, %.0f, %@", all.minX, all.minY, all.width, all.height, i.width, i.height, k.midX, k.midY, h.rolling ? "moving" : "standing")) } }
                    if x.min()! < 0 || y.min()! < 0 || x.max()! > h.box.width || y.max()! > h.box.height { fault("the glass hangs out of the picture") }
                }
            } else { calm = Date() }
            pose = h.pose; layer = sh.layer
        }
    }

    // MARK: every picture: where the eye is, and what the glass costs

    private static var away = [Float](), hops = [Float](), frames = [Float](), before: V3?, costs = [(all: Bool, t: Double, laid: Double, ink: Double, scale: CGFloat, on: Double, state: String)](), turns = [(Date, String)](), begun = 0.0, onDuty = [String: Double](), lateEye = [Float](), proved = 0.0, provedOf = "", proofs = 0, furthest = 0.0
    private static var state: String { guard h.atWheel else { return "on foot" }; return (h.pose == .hand ? "hand" : "dash") + (h.rolling ? " rolling" : " standing") }
    /// The eye in the car's own space, from the driver's seat, in metres.
    private static func fromSeat(_ eye: V3, _ r: Roam) -> V3 { let q = r.car.matrix.inverse * SIMD4(eye, 1); return V3(q.x, q.y, q.z) - r.rig.seat }
    private static func measure() {
        let slow = UserDefaults.standard.double(forKey: "slow"); begun = CACurrentMediaTime()
        Handset.each = { shot, dt, r in
            onDuty[state, default: 0] += Double(dt)
            if slow > 0 { Thread.sleep(forTimeInterval: Double.random(in: 0...(2 * slow))) }                 // uneven on purpose
            guard let r, r.way == .driving, r.rig.view == .cabin, r.seated else { before = nil; return }
            frames.append(dt); let d = fromSeat(shot.eye, r); away.append(simd_length(d))
            if let b = before, abs(r.car.speed) > 3 { hops.append(simd_distance(b, d)) }; before = d
            if simd_length(d) > 0.25, faults.insert("the eye has left the seat").inserted { print(String(format: "  FAULT the eye is %.2f %.2f %.2f m from the seat at %.1f m/s, frame %.3f s, arrived %@", d.x, d.y, d.z, r.car.speed, dt, r.blend(over: 0.99999) ? "yes" : "no")) }
        }
        if UserDefaults.standard.bool(forKey: "proof") { Handset.proof = { what, wrong in
            guard CACurrentMediaTime() - proved > 0.3 || what != provedOf else { return }; if !faults.contains("old glass: " + what) { LiveGlass.keep = out + "/proof-" + shape + "-" + what }; let d = wrong(); LiveGlass.keep = nil; proved = CACurrentMediaTime(); provedOf = what; proofs += 1; furthest = max(furthest, d)
            if d > 0.003 { let t = String(format: "the glass is not what the page says, %@, %.2f%% of it", what, d * 100); if faults.insert("old glass: " + what).inserted { print("  FAULT", t) } } } }
        LiveGlass.note = { all, t, l, i, k in costs.append((all, t * 1000, l * 1000, i * 1000, k, CACurrentMediaTime() - begun, state)) }
        Shell.turned = { a, b, who in
            let w = who.dropFirst(3).prefix(9).compactMap { l -> String? in let p = l.split(separator: " ", omittingEmptySubsequences: true); return p.count > 3 ? String(p[3].prefix(70)) : nil }
            turns.append((Date(), "\(a) -> \(b), by " + w.joined(separator: " < "))); if turns.count > 12 { turns.removeFirst() } }
    }
    private static func at<T: Comparable>(_ v: [T], _ k: Double) -> T? { let s = v.sorted(); return s.isEmpty ? nil : s[min(s.count - 1, Int(Double(s.count) * k))] }
    private static func report() {
        print(String(format: "  longest stall of the main thread: %.2f s", worst)); if proofs > 0 { print(String(format: "  glass against the page drawn afresh: %d times, at most %.3f%% of the dots different", proofs, furthest * 100)) }
        if let m = away.max() { print(String(format: "  eye: %d pictures from the seat, away from it: middle %.3f, 95%% %.3f, most %.3f m; from one to the next while driving 95%% %.4f, most %.4f m; frame middle %.3f, longest %.3f s", away.count, at(away, 0.5)!, at(away, 0.95)!, m, at(hops, 0.95) ?? 0, hops.max() ?? 0, at(frames, 0.5)!, frames.max()!)) }
        if let m = lateEye.max() { print(String(format: "  the test's own camera, had it kept the eye from before its wait: up to %.2f m off", m)) }
        for k in Set(costs.map(\.state)).sorted() { let c = costs.filter { $0.state == k }, t = c.map(\.t), long = onDuty[k] ?? 1, busy = t.reduce(0, +) / 1000
            var most = 0; for x in c { most = max(most, c.filter { $0.on >= x.on && $0.on < x.on + 1 }.count) }
            print(String(format: "  glass, %@: %d drawn (%d only in part) in %.0f s, average %.2f, 95%% %.2f, worst %.2f ms (laid out %.2f, drawn %.2f); most in a second %d; %.1f%% of the time; scale %.1f to %.1f", k, c.count, c.filter { !$0.all }.count, long, t.reduce(0, +) / Double(t.count), at(t, 0.95)!, t.max()!, c.map(\.laid).reduce(0, +) / Double(c.count), c.map(\.ink).reduce(0, +) / Double(c.count), most, 100 * busy / max(long, 0.01), c.map(\.scale).min()!, c.map(\.scale).max()!)) }
    }

    // MARK: what a test is made of

    private static func check(_ what: String, _ ok: Bool) { ok ? (good += 1) : (bad += 1); if !ok || !quick { print("  \(ok ? "right" : "WRONG") \(what)\(ok ? "" : "   page \(sh.layer) pose \(h.pose) up \(h.up) screen \(s.screen) line \(s.line), met \(sh.met)")") } }
    private static func wait(_ what: String, _ most: Double = 6, _ ready: () -> Bool) async -> Bool { let end = Date().addingTimeInterval(most); while !ready(), Date() < end { await nap(0.02) }; let ok = ready(); check(what, ok); return ok }
    private static func on(_ x: CGFloat, _ y: CGFloat) -> CGPoint? { h.landing(h.wide ? CGPoint(x: 172 - y, y: x) : CGPoint(x: x, y: y)) }
    /// Presses the middle of what the page calls by that name.
    private static func press(_ id: String, _ then: @escaping () -> Bool) async {
        let end = Date().addingTimeInterval(5); var p: CGPoint?, last: CGPoint?
        while Date() < end { if h.up, let k = h.offered.first(where: { $0.id == id }), let q = h.landing(CGPoint(x: k.rect.midX, y: k.rect.midY)) { let same = last.map { hypot(($0.x - q.x) * size.width, ($0.y - q.y) * size.height) < 1.5 } ?? false; last = q; if same, q.x > 0, q.x < 1, q.y > 0, q.y < 1 { p = q; break } }; await nap(0.06) }
        guard let p else { check("\(id): not there, only \(h.offered.map(\.id))", false); return }
        did(); mouse(1, p); await nap(0.07); mouse(2, p)
        let till = Date().addingTimeInterval(1.6); while !then(), Date() < till { await nap(0.02) }
        check(String(format: "%@ at %.0f, %.0f", id, p.x * size.width, p.y * size.height), then()); await nap(0.35)
    }
    private static func tap(_ what: String, _ p: CGPoint?, _ then: @escaping () -> Bool) async {
        guard let p else { check("\(what): not in the picture", false); return }
        did(); mouse(1, p); await nap(0.07); mouse(2, p); let till = Date().addingTimeInterval(1.8); while !then(), Date() < till { await nap(0.02) }; check(what, then()); await nap(0.35)
    }
    private static func pull(_ what: String, _ a: CGPoint, _ b: CGPoint, _ time: Double = 0.2, then: @escaping () -> Bool) async {
        var last = CGPoint.zero, still = 0; for _ in 0..<50 { let n = on(a.x, a.y) ?? .zero; still = hypot((n.x - last.x) * size.width, (n.y - last.y) * size.height) < 1 ? still + 1 : 0; last = n; if still > 1 { break }; await nap(0.06) }          // it has come to rest
        guard let p = on(a.x, a.y), let q = on(b.x, b.y) else { check("\(what): not in the picture", false); return }
        did(2.2); mouse(1, p); for k in 1...12 { await nap(time / 12); let f = CGFloat(k) / 12; mouse(6, CGPoint(x: p.x + (q.x - p.x) * f, y: p.y + (q.y - p.y) * f)) }; mouse(2, q)
        let till = Date().addingTimeInterval(1.6); while !then(), Date() < till { await nap(0.02) }; check(what, then()); await nap(0.4)
    }
    private static func home() async { if sh.layer == "home" { return }; await pull("up from the edge: home", CGPoint(x: h.wide ? 186 : 86, y: h.wide ? 165 : 368), CGPoint(x: h.wide ? 186 : 86, y: h.wide ? 70 : 230)) { sh.layer == "home" } }
    private static func back() async { await pull("in from the side: back", CGPoint(x: 4, y: 180), CGPoint(x: 120, y: 184)) { sh.layer.hasPrefix("list") } }
    private static func key() async { let k = h.kept; let was = h.pose == .hand
        if !h.atWheel { did(); was ? h.lower() : s.phone(); _ = await wait("put away or brought, on foot") { (h.pose == .hand) != was }; return }
        guard k.count > 7 else { check("the phone's button", false); return }; let c = k.last { $0.width == 50 && $0.height == 50 }!; await tap(was ? "the phone's button puts it away" : "the phone's button brings it", CGPoint(x: c.midX / size.width, y: c.midY / size.height)) { (h.pose == .hand) != was } }
    private static func cradle(_ y: CGFloat, _ what: String, _ then: @escaping () -> Bool) async { await tap(what, h.landing(CGPoint(x: 86, y: y)), then) }
    /// Every page of the phone that is up, there and back.
    private static func tourOf(_ k: HeldScreen.Kind, _ n: String) async {
        await home(); await nap(0.5); await picture(n + " home"); if quick { return }
        if n.hasSuffix("1") { for a in ["calendar", "weather", "photos", "camera", "maps", "music", "notes", "sums", "settings"] { await press("app " + a) { sh.layer == "list " + a }; if a == "sums" { for k in ["7", "×", "8", "="] { await press("sum " + k) { true } }; check("7 × 8", sh.sum.shown == "56"); await picture(n + " sums") }; if a == "calendar" || a == "photos" { await nap(0.4); await picture(n + " " + a) }; await home() } }
        await press("app phone") { sh.layer == "list phone" }; await nap(0.4); if n.hasSuffix("1") { await picture(n + " phone") }
        for t in ["people", "voicemail", "recents"] { await press("tab " + t) { sh.tab == t } }
        await home(); await press("app messages") { sh.layer == "list messages" }; if n.hasSuffix("1") { await picture(n + " messages") }
        let c = k == .maya ? "sam" : "maya"
        await press("chat " + c) { sh.layer == "deep messages" && sh.thread == c }; await nap(0.4)
        await pull("the thread runs", CGPoint(x: 86, y: 290), CGPoint(x: 86, y: 150)) { sh.y("chat " + c) > 60 || sh.share("chat " + c) == nil }; if n.hasSuffix("1") { await picture(n + " thread") }
        await back(); await home(); await press("app clock") { sh.layer == "list clock" }; await home()
        if k == .maya {
            await press("app mail") { sh.layer == "list mail" }; await press("letter") { sh.layer == "deep mail" }; await nap(0.3); if n.hasSuffix("1") { await picture(n + " mail") }; await press("back") { sh.layer == "list mail" }; await home()
            await press("app recorder") { sh.layer.hasSuffix("recorder") || sh.layer == "wide" }
        }
    }
    private static func go(_ v: Float, for t: Double) async { throttle = v; brake = 0; await nap(t) }
    private static func stop() async { throttle = 0; brake = 1; let end = Date().addingTimeInterval(8); while abs(r?.car.speed ?? 0) > 0.4, Date() < end { await nap(0.05) }; brake = 0; stage.city?.hud.drive.pose(steer: 0, throttle: 0, brake: 0) }
    private static func view(_ v: Rig.View) async { did(2); r?.rig.view = v; r?.rig.reset(); await nap(1.6) }
    private static func turnScreen(_ then: String) async {
        let was = size, other = size.width > size.height ? CGSize(width: size.width == 951 ? 678 : 951, height: size.width == 951 ? 466 : 669) : CGSize(width: size.height, height: size.width), p = h.pose, l = sh.layer
        size = other; did(3); await resize(other); await nap(1.5); check("another screen: \(then) stays", h.pose == p && (sh.layer == l || l == "wide" || sh.layer == "wide")); size = was; did(3); await resize(was); await nap(1.5)
    }

    // MARK: the scenes

    private static func go() async {
        switch scene {
        case "car":
            guard await wait("the phone in the hand", 90, { h.up && sh.layer == "list phone" && s.canCall }) else { return }
            await nap(1.5); did(); watching = true; await picture("1 hand")
            await tourOf(.jules, "jules 1")
            if h.pose == .hand { await key() }; _ = await wait("on the dash") { h.parked }; await nap(0.4); await picture("2 dash")
            await cradle(180, "a touch on the dash brings it") { h.pose == .hand }; _ = await wait("up") { h.up }; await home(); await press("app phone") { sh.layer == "list phone" }
            await press("call") { s.line == .calling }; await nap(1); await picture("3 call"); check("it stays in the hand while it rings", h.pose == .hand)
            await press("lower") { h.pose == .cradle }; _ = await wait("on the dash, ringing") { h.parked }; await picture("4 dash call")
            await cradle(90, "back in the hand") { h.pose == .hand }; _ = await wait("up") { h.up }
            await press("hang") { s.line == .idle }; await nap(0.8); check("the phone stays after hanging up", h.pose == .hand && h.up)
            await view(.chase); await picture("6 outside"); await press("tab people") { sh.tab == "people" }; await press("tab recents") { sh.tab == "recents" }; await key(); await nap(0.8); await key(); _ = await wait("up outside") { h.up }
            await view(.cabin)
            await turnScreen("the phone")
            did(); s.menu = true; await nap(3); s.menu = false; await nap(1); check("up after the pause", h.pose == .hand && h.up)
            did(60); await press("call") { s.line == .calling }; 
            _ = await wait("the call ends by itself", 40) { s.line == .idle }
        case "booth":
            guard await wait("her phone", 90, { s.s.beat == .booth && s.game.room == "upstairs" && !s.black }) else { return }
            await nap(1.5); if s.screen == .none { s.phoneForTest() }
            guard await wait("locked, in the hand", 8, { h.up && sh.layer == "lock" }) else { return }; await nap(2.5); check("all of the lock screen is in the picture", h.spot.quad.allSatisfy { $0.y > -0.005 && $0.y < 1.005 && $0.x < 1.005 }); did(); watching = true; await picture("1 lock")
            await pull("up: the numbers", CGPoint(x: 86, y: 300), CGPoint(x: 86, y: 150)) { sh.layer == "pad" }; await nap(0.4); await picture("2 pad")
            for d in ["1", "2", "3"] { let n = s.digits.count; await press("key " + d) { s.digits.count == n + 1 } }
            await press("key ⌫") { s.digits == "12" }; await press("key 9") { s.digits == "129" }; await press("key 0") { s.digits.isEmpty && s.tries == 1 }
            _ = await wait("she has spoken", 12) { s.speech == nil && s.small == nil }
            did(8); await key(); await nap(1.2); if let b = s.game.loaded["upstairs"]?.bounds(of: "booth.phone") { let c = (b.lo + b.hi) / 2; for _ in 0..<400 { let d = V3(c.x - s.game.at.x, c.y - s.game.at.y, 0), f = simd_length(d); if f < 0.75 { break }; s.game.nudge(to: d / f * 0.03); await nap(0.01) }; s.game.face(c, over: 0.4); await nap(1.4) }; check("she lies on the desk, and is not in the hand", stage.game!.renderer.phones?.items.count == 1 && h.pose != .hand); await picture("2 desk")
            did(8); await key(); _ = await wait("in the hand again") { h.up }; await nap(0.8); check("and not on the desk any more", stage.game!.renderer.phones?.items.count == 1); check("the last wrong number is forgotten", s.tries <= h.sour); await picture("2 pad again"); if sh.layer == "lock" { await pull("up: the numbers, again", CGPoint(x: 86, y: 300), CGPoint(x: 86, y: 150)) { sh.layer == "pad" } }
            did(60); for d in ["0", "9", "2"] { await press("key " + d) { s.digits.hasSuffix(d) } }; await press("key 8") { s.s.unlocked }
            guard await wait("the recording, on its side or not", 8, { sh.layer == "wide" || sh.layer == "deep recorder" }) else { return }
            _ = await wait("up") { h.up }; await nap(4); await picture("3 tape"); did()
            func middle(_ id: String) -> CGRect { let k = sh.spots.last { $0.id == id }?.rect ?? .zero; return h.wide ? CGRect(x: k.minY, y: 172 - k.maxX, width: k.height, height: k.width) : k }
            await press("play") { s.playing }; await nap(0.6); await press("play") { !s.playing }
            let t0 = s.t; await press("next") { s.t > t0 + 1 }; if s.playing { await press("play") { !s.playing } }
            s.seek(500); let c = middle("close"), t1 = s.t; await pull("the close view pulled back", CGPoint(x: c.midX - 30, y: c.midY), CGPoint(x: c.midX + 40, y: c.midY), 0.5) { s.t < t1 - 4 }
            let a = middle("whole"); await pull("all of it, by the finger", CGPoint(x: a.minX + 10, y: a.midY), CGPoint(x: a.minX + a.width * 0.05, y: a.midY), 0.3) { abs(s.t - 0.05 * s.maya.length) < 160 }
            did(); s.menu = true; await nap(2); s.menu = false; await nap(1); check("up after the pause", h.pose == .hand && h.up)
            if h.wide { await press("wide back") { sh.layer == "list recorder" }; await nap(1); await picture("4 list"); await home() } else { await back(); await picture("4 list") }
            await tourOf(.maya, "maya 1"); await turnScreen("the phone")
        case "ring":
            guard await wait("the recording", 90, { h.up && (sh.layer == "wide" || sh.layer == "deep recorder") }) else { return }
            did(); watching = true; if h.wide { await press("wide home") { sh.layer == "home" } } else { await home() }; await press("app mail") { sh.layer == "list mail" }                // something else is open when it rings
            did(200); _ = await wait("Sam rings", 120) { s.incoming || { if !s.playing, sh.layer != "call" { s.seek(778); s.toggle() }; return false }() }
            guard await wait("the call takes the glass", 5, { sh.layer == "call" && h.up }) else { return }; await nap(1); await picture("1 ring"); await press("answer") { s.picked }
        case "drive":
            guard await wait("he sits there", 90, { s.s.beat == .drive && r?.passenger != nil && r?.seated == true && !s.black }) else { return }
            await nap(2.5); did(); watching = true
            await view(.cabin); for (i, a) in [Float(0.25), 0.55, 1, -0.25, -0.55, -1].enumerated() { steer = a; throttle = 0; brake = 0.02; await nap(1.6); await picture("0 wheel \(i) \(a)") }; steer = 0; await nap(1); brake = 0
            did(4); await key(); _ = await wait("up") { h.up }; await nap(1); did(4); await key(); for i in 0..<5 { await picture("0 going \(i)"); await nap(0.02) }; await nap(1)
            did(4); await key(); _ = await wait("her phone") { h.up && h.kind == .maya }; await nap(1); await picture("1 hand")
            await tourOf(.maya, "maya 2"); did(); if h.pose == .hand { await key() }
            guard await wait("he asks", 60, { s.choices }) else { return }; await nap(0.5); await picture("2 answers")
            for (n, v) in [("inside", Rig.View.cabin), ("outside", .chase)] {
                await view(v)
                for (m, moving) in [("standing", false), ("moving", true)] {
                    if moving { await go(0.45, for: 3) } else { await stop(); did(4); await nap(3) }
                    did(3); await tap("Play it to him, \(n), \(m)", word("Play it to him")) { s.showing }; _ = await wait("the pieces, \(n), \(m)") { h.up && sh.layer == "sheet" }; did(3); await nap(2.2); await picture("3 pieces \(n) \(m)")
                    await press("not now") { !s.showing }; _ = await wait("the phone goes back") { h.pose != .hand }; await nap(0.5)
                    did(3); await key(); _ = await wait("up, \(n), \(m)") { h.up }; await nap(1); check("answers stay with the phone up", word("Let it go") != nil); await picture("4 phone and answers \(n) \(m)"); await key()
                }
            }
            for (n, v) in [("inside", Rig.View.cabin), ("outside", .chase)] {                // the phone stays up while the car starts and stops
                await view(v); await stop(); did(4); await nap(3); did(3); await key(); _ = await wait("up, before it starts") { h.up }; await nap(1); apart("standing, \(n)")
                did(6); await go(0.4, for: 2.5); await nap(1)
                if let c = r, abs(c.car.speed) < 1 { print("  the car stood against something: put on the road again"); did(9); await stop(); c.travel(to: SIMD2(c.car.position.x, c.car.position.y)); await nap(2.5); if h.pose != .hand { await key(); _ = await wait("up again") { h.up } }; await go(0.4, for: 2.5); await nap(1) }
                 print(String(format: "  speed %.2f m/s, pedal %.2f, brake %.2f", r?.car.speed ?? -1, throttle, brake)); check("it is rolling", h.rolling); apart("after starting, \(n)")
                did(8); await stop(); await nap(3.5); check("it stands", !h.rolling); apart("after stopping, \(n)"); await picture("6 stopped with it up \(n)"); did(3); await key()
            }
            for (n, v, moving) in [("inside", Rig.View.cabin, false), ("inside", .cabin, true), ("outside", .chase, true)] {
                await view(v); if moving { await go(0.4, for: 2.5) } else { await stop() }
                did(3); await key(); _ = await wait("up before it rings") { h.up }; await home(); await press("app sums") { sh.layer == "list sums" }                  // something is open when it rings
                did(3); h.pretend = true; _ = await wait("the call takes the glass, \(n), \(moving ? "moving" : "standing")") { h.up && sh.layer == "call" }; await nap(1); await picture("5 ringing \(n) \(moving ? "moving" : "standing")"); apart("ringing, \(n)")
                await press("answer") { !h.pretend }; _ = await wait("back to what was open") { sh.layer == "list sums" }; await key(); await stop()
                did(3); h.pretend = true; _ = await wait("it comes up from the dash, ringing") { h.up && sh.layer == "call" }; await press("answer") { !h.pretend }; _ = await wait("and goes back") { h.pose != .hand }
            }
            await stop(); did(3); await nap(3); await view(.cabin); await tap("Play it to him", word("Play it to him")) { s.showing }; _ = await wait("the pieces") { h.up }
            await press("piece messages") { !s.showing && !s.choices }; did(3); await nap(1); check("it goes back when a piece is played", h.pose != .hand); did(4); await key(); _ = await wait("up, after a piece") { h.up }; await nap(0.5); check("their messages show their messages", sh.layer == "deep messages"); await picture("7 their messages")
            await home(); await press("app phone") { sh.layer == "list phone" }; await press("tab voicemail") { sh.tab == "voicemail" }; _ = await wait("nobody speaks", 40) { !h.speaking }; did(30); await press("greeting") { h.speaking }; await press("greeting") { sh.no > 0 }; await picture("8 voicemail")
        case "swipe":                                                               // the phone in the hand, and a finger beside it turns the head to Sam: it stays there
            guard await wait("he sits there", 90, { s.s.beat == .drive && r?.passenger != nil && r?.seated == true && !s.black }), let c = r else { return }
            await nap(2.5); await view(.cabin); await stop(); did(4); await key(); _ = await wait("her phone") { h.up }; await nap(1)
            for k in 0..<3 where c.rig.look.x < 0.7 {
                let a = CGPoint(x: 0.05, y: 0.42), b = CGPoint(x: 0.27, y: 0.42), was = c.rig.look.x
                did(2); mouse(1, a); for i in 1...12 { await nap(0.02); mouse(6, CGPoint(x: a.x + (b.x - a.x) * CGFloat(i) / 12, y: a.y)) }; mouse(2, b); await nap(0.3); print("  swipe \(k + 1): the head from \(was) to \(c.rig.look.x)")
            }
            check("a swipe turns the head to Sam with the phone up", h.up && c.rig.look.x > 0.7); let x = c.rig.look.x; await picture("s phone up, looking at Sam")
            await nap(12); print("  after 12 s: \(c.rig.look.x), phone up \(h.up)"); check("and it stays there", abs(c.rig.look.x - x) < 0.05); await picture("s 12 s later")
        case "buttons":                                                             // where everything lies on the glass while driving, standing, being asked, and with the phone up
            guard await wait("he sits there", 90, { s.s.beat == .drive && r?.passenger != nil && r?.seated == true && !s.black }), let c = r else { return }
            throttle = 0.5; _ = await wait("a hint", 25) { s.tip != nil }; await nap(0.4); await picture("b1 driving")
            await stop(); stage.city?.hud.drive.parked = true; await nap(1); await picture("b2 standing, brake on"); stage.city?.hud.drive.parked = false
            did(4); await key(); _ = await wait("her phone") { h.up }; await nap(1); await picture("b3 phone up"); did(4); await key(); throttle = 0.35
            _ = await wait("answers", 90) { s.choices }; await nap(0.5); await picture("b4 answers"); c.look(); await nap(1.5); await picture("b5 from outside"); throttle = 0
        case "seven":
            guard await wait("her phone comes up", 90, { h.up && h.kind == .maya }) else { return }; await nap(1); did(); watching = true; await picture("1 home")
            await press("app recorder") { sh.layer == "list recorder" || sh.layer == "deep recorder" }; if sh.layer == "deep recorder" { await press("back") { sh.layer == "list recorder" } }
            await nap(0.5); await picture("2 list"); did(30); await press("seven") { h.seven }; _ = await wait("take 7 heard", 20) { s.s.heard.contains("seven") }
        case "lookout":
            guard await wait("the recording", 90, { h.up && (sh.layer.contains("recorder") || sh.layer == "wide") }) else { return }; await nap(1); did(); watching = true; await picture("1 tape")
            await press("play") { s.playing }; await press("play") { !s.playing }; await press(h.wide ? "wide back" : "back") { sh.layer == "list recorder" }; await press("reel") { sh.layer == "deep recorder" || sh.layer == "wide" }; await nap(1); s.seek(480); did(60)
            for i in 1...9 { let t = s.t; await press("next") { s.t > t + 0.5 && s.playing }; _ = await wait("stop \(i) has words, at \(Int(s.t))", 1.2) { s.maya.line(at: s.t) != nil }; if i == 3 || i == 6 { await picture("2 stop \(i)") } }
            let b0 = s.t; await press("before") { s.t < b0 && s.playing }; await press("play") { !s.playing }
            await home(); await key(); await nap(1); await key(); _ = await wait("up") { h.up }
        default: break
        }
    }
    /// The answers and the glass must not lie over each other, however the car has moved since the phone came up.
    private static func apart(_ what: String) { let q = h.spot.quad.map { CGPoint(x: $0.x * h.box.width, y: $0.y * h.box.height) }, x = q.map(\.x), y = q.map(\.y); guard q.count == 4, h.up, s.choices else { check("answers and glass apart, \(what): no glass or no answers to compare", false); return }
        let all = CGRect(x: x.min()!, y: y.min()!, width: x.max()! - x.min()!, height: y.max()! - y.min()!), over = ["Let it go", "Press", "Play it to him"].filter { n in Tried.frames[n].map { $0.intersection(all).width > 3 && $0.intersection(all).height > 3 } ?? true }
        check("answers and glass apart, \(what) \(over)", over.isEmpty) }
    private static func word(_ n: String) -> CGPoint? { Tried.frames[n].map { CGPoint(x: $0.midX / size.width, y: $0.midY / size.height) } }
}
private extension Slice { func phoneForTest() { _ = touched("upstairs/booth.phone") } }
#else
@MainActor enum PhoneTest { static let wanted = false; static func run(_ st: Stage) {} }
#endif
