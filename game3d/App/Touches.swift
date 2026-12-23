import SwiftUI
import UIKit.UIGestureRecognizerSubclass
import simd

#if targetEnvironment(macCatalyst)
/// The touch test, on the Mac only: the story runs live in a window of the wanted shape, and a mouse presses on it.
/// Each press is an event for the window. The window looks for what lies under that point, and the control it finds has to do its work. Nothing here calls a control.
/// StillLoggedIn -playBeat car|booth|ring|drive -try 678x466 [-shut YES: the glass takes no touches, to test the way out]
@MainActor enum Touches {
    private static var stage: Stage!, bad = 0, good = 0, shape = "", size = CGSize.zero
    private static var s: Slice { stage.slice! }
    private static var h: Handset { stage.slice!.handset }
    static let wanted = UserDefaults.standard.string(forKey: "playBeat") != nil
    static func run(_ st: Stage) {
        prepare(UserDefaults.standard.string(forKey: "playBeat")); st.startSlice()
        guard let v = UserDefaults.standard.string(forKey: "try") else { return }
        stage = st; shape = v; let n = v.split(separator: "x").compactMap { Double($0) }; size = CGSize(width: n[0], height: n[1])
        setvbuf(stdout, nil, _IONBF, 0)
        Task { await resize(size); await go(UserDefaults.standard.string(forKey: "playBeat")!); print("done \(shape): \(good) landed, \(bad) did not"); exit(bad == 0 ? 0 : 1) }
    }

    /// The story as it stands when that part begins, in a file of its own.
    private static func prepare(_ from: String?) {
        Slice.forget()
        guard let from, let b = Slice.Beat(rawValue: from == "ring" || from == "keys" || from == "aside" ? "booth" : from == "lobby" ? "marlow" : from == "settings" || from == "swipe" ? "drive" : from), b != .car else { return }
        var s = Slice.Saved(); s.beat = b; s.down = true; s.rang = true; s.declined = true; s.crossed = true; s.dark = true; s.unlocked = b != .marlow && b != .booth || from == "ring" || from == "keys" || from == "aside"
        if from == "lobby" { s.dark = false; s.battery = 5 }
        if from == "ring" || from == "aside" { s.heard = ["fall", "back"]; s.t = 700; s.said = ["j.slip"] }
        if b != .marlow, b != .booth { s.heard = ["fall", "back", "speakers"]; s.t = 990 }
        try? FileManager.default.createDirectory(at: Slice.file.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? JSONEncoder().encode(s).write(to: Slice.file)
    }

    // MARK: the window and the mouse

    /// Hears every touch that UIKit gives the window, and takes none.
    private final class Ear4: UIGestureRecognizer {
        override func touchesBegan(_ t: Set<UITouch>, with e: UIEvent) { for x in t { let p = x.location(in: view); print(String(format: "    window heard a touch at %.0f, %.0f on ", p.x, p.y) + String(describing: x.view.map { type(of: $0) }).prefix(60)) }; state = .failed }
    }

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
        if let v = stage.lens?.window, !(v.gestureRecognizers ?? []).contains(where: { $0 is Ear4 }) { let e = Ear4(); e.cancelsTouchesInView = false; v.addGestureRecognizer(e) }
        print("window", stage.lens?.bounds.size ?? .zero, "asked", z)
    }
    private static var over: UIWindow?                                                // on the Mac a sheet has a window of its own: the finger goes there
    private static var finger: UITouch?, view: UIView?, told = false, asked = false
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
        guard let w = over ?? stage.lens?.window else { return }
        let p = CGPoint(x: at.x * w.bounds.width, y: at.y * w.bounds.height), a = UIApplication.shared
        if type == 1 { view = w.hitTest(p, with: nil); finger = UITouch(); if !UserDefaults.standard.bool(forKey: "look") { print("    under it:", h.spot.quad.map { String(format: "%.0f,%.0f", $0.x * size.width, $0.y * size.height) }, "finger", h.finger as Any) } } else if !UserDefaults.standard.bool(forKey: "look") { print("    the page's finger:", h.finger as Any) }
        guard let t = finger, let v = view else { print("    nothing under that point"); return }
        let phase: UITouch.Phase = type == 1 ? .began : type == 2 ? .ended : .moved
        if type == 1 {
            call(t, "setWindow:", as: Thing.self).map { $0.0(t, $0.1, w) }; call(t, "setTapCount:", as: Number.self).map { $0.0(t, $0.1, 1) }
            call(t, "_setLocationInWindow:resetPrevious:", as: Place.self).map { $0.0(t, $0.1, p, true) }; call(t, "setView:", as: Thing.self).map { $0.0(t, $0.1, v) }
            if UserDefaults.standard.bool(forKey: "look") || !told {                       // once: what a touch and a view can be told here
                told = true; var n: UInt32 = 0; if let l = class_copyMethodList(UITouch.self, &n) { print("    touch:", (0..<Int(n)).map { NSStringFromSelector(method_getName(l[$0])) }.filter { $0.lowercased().contains("set") || $0.lowercased().contains("gesture") }.joined(separator: " ")); free(l) }
                print("    view:", Swift.type(of: v), "recognisers", (v.gestureRecognizers ?? []).map { String(describing: Swift.type(of: $0)) }, "container", v.responds(to: NSSelectorFromString("_gestureRecognizerContainer")))
            }
            // Newer SwiftUI gives its controls through the hit test with a context: what comes back takes the touch.
            typealias Make = @convention(c) (AnyObject, Selector, CGPoint, Double) -> Unmanaged<AnyObject>?
            typealias Ask = @convention(c) (NSObject, Selector, AnyObject) -> Unmanaged<AnyObject>?
            let make = NSSelectorFromString("contextWithPoint:radius:"), ask = NSSelectorFromString("_hitTestWithContext:")
            if let k = NSClassFromString("_UIHitTestContext"), let m = class_getClassMethod(k, make), v.responds(to: ask), let c = unsafeBitCast(method_getImplementation(m), to: Make.self)(k, make, v.convert(p, from: w), 0)?.takeUnretainedValue() {
                let r = unsafeBitCast(v.method(for: ask), to: Ask.self)(v, ask, c)?.takeUnretainedValue(); if UserDefaults.standard.bool(forKey: "look") || !asked { asked = true; print("    responder:", r.map { String(describing: Swift.type(of: $0)).prefix(80) } ?? "none") }
                if let r { call(t, "_setResponder:", as: Thing.self).map { $0.0(t, $0.1, r) } }
            } else if !asked { asked = true; print("    no hit test with a context") }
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
    private static func wait(_ what: String, _ most: Double, _ ready: () -> Bool) async -> Bool {
        let end = Date().addingTimeInterval(most); while !ready() { if Date() > end { print("  not reached: \(what)   screen \(s.screen) line \(s.line) pose \(h.pose) up \(h.up) page \(h.page?.rawValue ?? "-")"); bad += 1; return false }; await nap(0.03) }; return true
    }
    private static func press(_ what: String, _ at: @autoclosure () -> CGPoint?, within: Double = 1.6, _ then: () -> Bool) async {
        let seen = Date().addingTimeInterval(4); while Date() < seen { if let p = at(), p.x > 0.01, p.x < 0.99, p.y > 0.01, p.y < 0.985 { break }; await nap(0.03) }
        guard let p = at() else { print("  FAILED \(what): not in the picture"); bad += 1; return }
        let inside = p.x > 0 && p.x < 1 && p.y > 0 && p.y < 1
        if UserDefaults.standard.string(forKey: "playBeat") == "keys" { asked = false }
        mouse(1, p); await nap(0.03); let q0 = h.spot.quad.first, f0 = h.finger; await nap(0.06); let q1 = h.spot.quad.first; if h.up { print("      glass moved", q0.flatMap { a in q1.map { String(format: "%.1f, %.1f", ($0.x - a.x) * size.width, ($0.y - a.y) * size.height) } } ?? "-", "finger", f0 as Any) }; mouse(2, p)
        let end = Date().addingTimeInterval(within); while !then(), Date() < end { await nap(0.02) }
        let ok = then(); ok ? (good += 1) : (bad += 1)
        print(String(format: "  %@ %@ at %.0f, %.0f%@", ok ? "landed" : "FAILED", what, p.x * size.width, p.y * size.height, inside ? "" : " (outside)")); await nap(0.25)
    }
    private static func quiet(_ n: String) async { await nap(1.6); let a = h.painted; await nap(2); print("  glass drawn, \(n): \(Double(h.painted - a) / 2) a second") }
    private static func pull(_ a: CGPoint?, _ b: CGPoint?) async {
        guard let a, let b else { return }; mouse(1, a); for k in 1...12 { await nap(0.02); let f = CGFloat(k) / 12; mouse(6, CGPoint(x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f)) }; mouse(2, b); await nap(0.2)
    }
    /// A place on the page, as the glass shows it now.
    private static func on(_ x: CGFloat, _ y: CGFloat) -> CGPoint? { h.landing(CGPoint(x: x, y: y)) }
    /// The same on the page turned on its side: from the middle, points across and down.
    private static func wide(_ x: CGFloat, _ y: CGFloat) -> CGPoint? { h.landing(CGPoint(x: 86 - y, y: 186.7 + x)) }
    private static func word(_ n: String) -> CGPoint? { let b = stage.lens!.bounds; return Tried.frames[n].map { CGPoint(x: $0.midX / b.width, y: $0.midY / b.height) } }
    private static func key(_ d: String) -> CGPoint? { let i = Int(d) ?? 0, k = d == "⌫" ? 11 : i == 0 ? 10 : i - 1; return on(86 + CGFloat(k % 3 - 1) * 55, 58 + 19 + 9 + 12 + 8 + 9 - 3 + 24 + CGFloat(k / 3) * 57) }
    private static let key0: CGFloat = 58 + 19 + 9 + 12 + 8 + 9 - 3 + 24 + 3 * 57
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
        while r.slots.wait(timeout: .now()) != .success { await nap(0.004) }
        guard let shot = stage.shot else { r.slots.signal(); return }                // only now: while it waited the car drove on, and an older eye would sit in the back seat
        let t = r.device.makeTexture(descriptor: d)!, c = r.queue.makeCommandBuffer()!; var e = Effort(); e.scale = 1; r.draw(shot, effort: e, to: t, commands: c) { _ in }; c.commit()
        await withCheckedContinuation { q in DispatchQueue.global().async { c.waitUntilCompleted(); q.resume() } }
        var bytes = [UInt8](repeating: 0, count: w * h * 4); t.getBytes(&bytes, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
        let info = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue
        let world = CGContext(data: &bytes, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: info)!.makeImage()!
        let over = UIImageView(image: UIImage(cgImage: world)); over.frame = lens.bounds; lens.addSubview(over); await nap(0.05)
        let i = UIGraphicsImageRenderer(bounds: v.bounds).image { _ in v.drawHierarchy(in: v.bounds, afterScreenUpdates: true) }; over.removeFromSuperview()
        let odd = Tried.lost ? "-nohands" : UserDefaults.standard.bool(forKey: "spoken") ? "-spoken" : ""
        try? i.pngData()?.write(to: URL(fileURLWithPath: UserDefaults.standard.string(forKey: "tryOut") ?? "/tmp").appendingPathComponent("\(shape)-\(n)\(odd).png"))
    }

    // MARK: the scenes

    private static func go(_ scene: String) async {
        let shut = UserDefaults.standard.bool(forKey: "shut")
        switch scene {
        case "car":
            guard await wait("the phone in the hand", 90, { (h.up || Tried.lost) && h.page == .call && s.canCall }) else { return }
            if shut {
                guard await wait("plain letters", 12, { word("Call Maya") != nil }) else { return }; await nap(0.4); await picture("plain call")
                await press("Call Maya, plain", word("Call Maya")) { s.line == .calling }; return
            }
            if UserDefaults.standard.bool(forKey: "look") {
                await nap(2); await picture("layer"); print("quad", h.spot.quad.map { String(format: "%.0f,%.0f", $0.x * size.width, $0.y * size.height) })
                for y in stride(from: 0.04, to: 1.0, by: 0.08) { var row = ""; for x in stride(from: 0.02, to: 1.0, by: 0.04) { let p = CGPoint(x: x, y: y); mouse(1, p); await nap(0.012); row += h.finger.map { String(format: "(%.0f,%.0f)", $0.x, $0.y) } ?? "."; mouse(2, p); await nap(0.012); if s.line != .idle { row += "CALL"; s.hangUp() } }; print("scan", Int(y * size.height), row) }
                return
            }
            await picture("car")
            await press("Call Maya, at once", on(86, 335)) { s.line == .calling }
            if s.line == .idle { await nap(1.6); await picture("car settled"); await press("Call Maya, settled", on(86, 335)) { s.line == .calling } }
            if s.line == .idle { for y in stride(from: CGFloat(300), through: 360, by: 12) { await press("y \(y)", on(86, y), within: 0.4) { s.line == .calling }; if s.line != .idle { break } } }
            guard await wait("the cradle", 6, { h.parked && h.pose == .cradle }) else { return }; await nap(0.3)
            await press("Hang up in the cradle", on(86, 285)) { s.line == .idle }
            guard await wait("the phone back", 6, { h.up && s.canCall }) else { return }
            await press("Call Maya", on(86, s.s.rang ? 305 : 335)) { s.line == .calling }
            guard await wait("the cradle", 6, { h.parked && h.pose == .cradle }) else { return }; await nap(0.3)
            await press("the phone in the cradle", on(86, 110)) { h.pose == .hand }
            guard await wait("up", 5, { h.up }) else { return }
            // the screen is opened while the call goes on
            let was = size, other = size.width > size.height ? CGSize(width: size.width == 951 ? 678 : 951, height: size.width == 951 ? 466 : 669) : CGSize(width: size.width == 669 ? 466 : 669, height: size.width == 669 ? 678 : 951)
            size = other; await resize(other); let on1 = s.line == .calling; await nap(0.6)
            print("  another screen: call goes on \(on1), up \(h.up)"); if !on1 { bad += 1 }
            await press("Hang up in the hand, on the other screen", on(86, 306)) { s.line == .idle }
            size = was; await resize(was)
            guard await wait("up", 6, { h.up && s.canCall }) else { return }
            await press("Call Maya, third", on(86, s.s.rang ? 305 : 335)) { s.line == .calling }
            guard await wait("the cradle", 6, { h.parked && h.pose == .cradle }), let d = stage.city?.hud.drive else { return }
            stage.city?.roam.start(); await nap(1.6); d.pose(steer: 0, throttle: 0.45); guard await wait("moving", 9, { h.rolling }) else { return }; await nap(0.8)
            await press("Hang up while the car moves", on(86, 285)) { s.line == .idle }
            d.pose(steer: 0, throttle: 0, brake: 1); _ = await wait("standing", 9, { !h.rolling }); d.pose(steer: 0, throttle: 0)
        case "street":                                                                    // his hand and Jules's in one picture, with a phone in each
            guard await wait("the street", 120, { stage.city != nil && !s.black && s.s.beat == .street }), let r = stage.city?.roam else { return }
            guard await wait("him", 60, { r.renderer.guest != nil && r.bystander != nil }) else { return }
            let b = r.bystander!; print("  he stands at", b.at); let p = SIMD2<Float>(b.at.x, b.at.y), d = simd_normalize(SIMD2<Float>(0.6, 3))
            r.stand(p + d * 2.4, facing: atan2(-d.x, -d.y) - 0.30); await nap(2.5); await picture("him")
            s.phone(); guard await wait("her phone", 8, { h.up }) else { return }; await nap(1.8); await picture("him and the phone"); print("  both:", r.renderer.guest != nil, r.renderer.hands != nil)
            let w = h.wide; await press("Put the phone down", w ? wide(-101, 62) : on(145, 19)) { s.screen == .none }; await nap(1); await picture("him, put away")
        case "keys":                                                                      // the buttons on the glass, before and after the pause, and after a finger that lay there when the sheet came
            guard await wait("the booth", 90, { s.inRooms && !s.black && !stage.game!.hud.loading }) else { return }
            await nap(2); let e = stage.lens!.window!.safeAreaInsets
            func corner(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: x / size.width, y: y / size.height) }
            let pause = corner(size.width - e.right - 43, e.top + 35), torch = corner(e.left + 43, size.height - e.bottom - 35), phone = corner(size.width - e.right - 43, size.height - e.bottom - 35)
            func all(_ n: String) async {
                print(" ", n, "key window", stage.lens!.window!.isKeyWindow, "sheet", stage.lens!.window!.rootViewController?.presentedViewController != nil)
                await picture("keys \(n)"); let on = stage.game!.hud.torch; if s.hasTorch { await press("torch \(n)", torch) { stage.game!.hud.torch != on } }
                if s.canPhone { await press("phone \(n)", phone, within: 3) { s.screen == .maya || h.up }; await nap(2); h.lower(); _ = await wait("down", 8, { !h.up && s.screen == .none }); await nap(1) }
            }
            await press("phone, the very first touch", phone, within: 3) { s.screen == .maya || h.up }; await nap(2); h.lower(); _ = await wait("down", 8, { !h.up && s.screen == .none }); await nap(1)
            await all("at first")
            for k in 1...3 {
                await press("pause \(k)", pause, within: 3) { s.menu }; await nap(1.5); s.menu = false; await nap(k == 3 ? 0.2 : 1.6); await all("after pause \(k)")
            }
            mouse(1, CGPoint(x: 0.25, y: 0.6)); await nap(0.2); s.menu = true; await nap(1.5); s.menu = false; await nap(1.5); mouse(2, CGPoint(x: 0.25, y: 0.6)); await nap(0.3); await all("after a finger that lay there")
        case "aside":                                                                     // the phone is taken away for a moment: with the recording playing
            guard await wait("the booth", 90, { s.inRooms && !s.black && !stage.game!.hud.loading }) else { return }
            let g = stage.game!; g.begin(at: "upstairs", spot: "booth"); await nap(3); g.touch(thing: "upstairs/booth.phone"); guard await wait("her phone", 15, { s.screen == .maya && s.tapeOpen }) else { return }; s.seek(700); if !s.playing { s.toggle() }; await nap(1.5)
            await aside("recording", s) { s.playing }
            s.seek(784); if !s.playing { s.toggle() }; guard await wait("somebody rings", 40, { s.incoming }) else { return }; await nap(1); await aside("ringing", s) { s.incoming }; s.answer(); _ = await wait("answered", 20, { !s.incoming })
        case "settings":                                                                  // at speed: pause, Settings, a switch in there, and on
            guard await wait("the drive", 120, { stage.city != nil && !s.black && s.s.beat == .drive && stage.city!.roam.seated }), let c = stage.city else { return }
            let r = c.roam, d = c.hud.drive; r.start(); await nap(2); d.pose(steer: 0, throttle: 0.6)
            guard await wait("speed", 25, { r.car.speed > 9 }) else { return }; _ = await wait("somebody speaks", 25, { s.speech != nil })
            let e = stage.lens!.window!.safeAreaInsets, line = s.speech?.id
            func views(_ fits: (UIView) -> Bool) -> [UIView] {
                func all(_ v: UIView) -> [UIView] { [v] + v.subviews.flatMap(all) }
                var top = stage.lens!.window!.rootViewController!; while let n = top.presentedViewController { top = n }
                return all(top.view).filter { fits($0) && $0.window != nil && !$0.isHidden && $0.bounds.height > 20 }.sorted { $0.convert(CGPoint.zero, to: nil).y < $1.convert(CGPoint.zero, to: nil).y }
            }
            func cells() -> [UIView] { views { $0 is UICollectionViewCell } }
            func middle(_ v: UIView?, _ x: CGFloat = 0.3) -> CGPoint? { v.map { let p = $0.convert(CGPoint(x: $0.bounds.width * x, y: $0.bounds.midY), to: nil), b = $0.window!.bounds; over = $0.window; return CGPoint(x: p.x / b.width, y: p.y / b.height) } }
            func title() -> String { (views { $0 is UINavigationBar }.first as? UINavigationBar)?.topItem?.title ?? "none" }
            print("  where the pause is:", c.hud.convert(CGPoint.zero, to: nil), "insets", e); await picture("settings, before")
            let v0 = r.car.speed; await press("pause at speed", CGPoint(x: (size.width - e.right - 43) / size.width, y: (e.top + 35) / size.height), within: 3) { s.menu }
            let p = r.car.position, v = r.car.speed, now = s.now; await nap(1.5); await picture("settings, the pause"); print("  the sheet:", title(), "cells", cells().map { "\($0.convert($0.bounds, to: nil))" }, "in", cells().first?.window?.bounds ?? .zero)
            await press("Settings", middle(cells().dropFirst(2).first), within: 4) { title() == "Settings" }; await nap(1); await picture("settings, open")
            let was = s.game.settings.steady
            await press("Steady camera", middle(views { $0 is UISwitch }.dropFirst().first, 0.5)) { s.game.settings.steady != was }
            await press("back to the first menu", middle(views { $0 is UINavigationBar }.first, 0.07), within: 3) { title() == "Paused" }; await nap(0.8); await picture("settings, back")
            if !s.menu { print("  FAILED the pause went away by itself"); bad += 1 }
            let went = simd_distance(r.car.position, p), told = s.now - now; await press("Done", middle(views { $0 is UINavigationBar }.first, 0.92), within: 3) { !s.menu }; over = nil; let after = r.car.speed, says = s.speech?.id; await nap(1.5); await picture("settings, after")
            let ok = went < 0.6 && s.game.settings.steady != was && told < 0.1 && abs(after - v) < 2 && (line == nil || says == line || s.speech != nil) && simd_distance(r.car.position, p) > 1
            ok ? (good += 1) : (bad += 1)
            print(" ", ok ? "landed" : "FAILED", "settings at speed: before \(v0), paused at \(v), after \(after) m/s; went on \(went) m, story \(told) s; line \(line ?? "none") then \(says ?? "none")")
        case "lobby":                                                                     // going on in the lobby: does the light jump
            guard await wait("the lobby", 90, { s.inRooms && !s.black && !stage.game!.hud.loading }) else { return }
            for i in 0..<14 { let g = stage.game!; print("  light", i, "torch", g.hud.torch, "phone", h.up, "levels", g.loaded["lobby"]?.levels ?? [], "beam", g.shot().torch.map { "\($0.at) \($0.dir) \($0.power)" } ?? "none", "city", g.renderer.city != nil, "street", g.renderer.street != nil, g.shot().street != nil, "rooms", g.renderer.rooms.count, "hands", g.renderer.hands != nil, "in", g.loaded.keys.sorted()); if i % 2 == 0 { await picture("lobby \(i)") }; await nap(0.5); if i == 5 { s.phone() }; if i == 10 { h.lower() } }
        case "booth", "ring":
            guard await wait("the booth", 90, { s.inRooms && !s.black && !stage.game!.hud.loading }) else { return }
            let g = stage.game!; g.begin(at: "upstairs", spot: "booth"); await nap(3); g.touch(thing: "upstairs/booth.phone")
            guard await wait("her phone", 15, { (h.up || Tried.lost) && s.screen == .maya }) else { return }
            if scene == "ring" {
                s.seek(784); await nap(0.4)
                if Tried.lost { s.toggle() } else if Tried.spoken { guard await wait("plain player", 12, { word("Play") != nil }) else { return }; await nap(0.4); await press("Play, plain", word("Play")) { s.playing } } else if h.wide { await press("Play, on its side", wide(0, 62)) { s.playing } } else { await press("Play", on(86, 292)) { s.playing } }
                guard await wait("he rings", 90, { s.incoming && (Tried.lost || h.up && !h.wide) }) else { return }
                if shut { guard await wait("plain letters", 12, { word("Answer") != nil }) else { return }; await nap(0.4); await picture("plain answer"); await press("Answer, plain", word("Answer")) { s.picked || !s.incoming }; return }
                await press("Answer, while it shakes", on(86, 310)) { s.picked || !s.incoming }; return
            }
            if shut {
                guard await wait("plain letters", 12, { word("Unlock") != nil }) else { return }; await press("Unlock, plain", word("Unlock")) { h.asking }
                guard await wait("plain numbers", 12, { word("9") != nil }) else { return }; await nap(0.4); await picture("plain numbers")
                for (i, d) in ["0", "9", "2", "8"].enumerated() { await press("\(d), plain", word(d)) { s.digits.count == i + 1 || s.knowing || s.s.unlocked } }
                guard await wait("open", 8, { s.s.unlocked }), await wait("plain player", 25, { word("Play") != nil }) else { return }; await nap(0.4); await picture("plain player")
                await press("Play, plain", word("Play")) { s.playing }; return
            }
            await quiet("locked, untouched"); await press("Tap to unlock", on(86, 210)) { h.asking }; await picture("pad")
            await press("1", key("1")) { s.digits.count == 1 }; await press("delete", key("⌫")) { s.digits.isEmpty }
            for d in ["3", "4", "5"] { let n = s.digits.count; await press(d, key(d)) { s.digits.count == n + 1 } }
            for _ in 0..<3 { await press("delete", key("⌫")) { true } }
            await press("the phone down, still locked", on(31, key0)) { s.screen == .none }; _ = await wait("away", 6, { !h.up }); await nap(0.8); await picture("put down")
            g.touch(thing: "upstairs/booth.phone"); guard await wait("in the hand again", 8, { h.up && s.screen == .maya }) else { return }
            if !h.asking { await press("Tap to unlock, again", on(86, 210)) { h.asking } }
            if UserDefaults.standard.bool(forKey: "give") {
                for n in 1...4 { for _ in 0..<4 { await press("1", key("1"), within: 0.5) { true } }; _ = await wait("wrong \(n)", 6, { s.tries == n }) }
                await nap(0.6); await picture("give up"); guard s.canGiveUp else { print("  FAILED no button"); bad += 1; return }
                await press("Enter my birthday", on(86, key0 + 49)) { s.knowing || s.s.unlocked }; _ = await wait("open", 8, { s.s.unlocked }); return
            }
            for (i, d) in ["0", "9", "2", "8"].enumerated() { await press(d, key(d)) { s.digits.count == i + 1 && s.digits.last.map { String($0) } == d || s.knowing || s.s.unlocked } }
            guard await wait("open", 8, { s.s.unlocked }), await wait("the recording", 8, { h.up && h.page == .tape }) else { return }; await nap(1.4); await picture("tape")
            let w = h.wide; print("  on its side: \(w)")
            await quiet("recording, stopped"); await press("Play", w ? wide(0, 62) : on(86, 292)) { s.playing }; await nap(1.6); await quiet("recording, playing"); await press("Pause", w ? wide(0, 62) : on(86, 292)) { !s.playing }
            let t0 = s.t; await pull(w ? wide(-60, 21) : on(50, 236), w ? wide(20, 21) : on(110, 236)); print("  \(s.t != t0 ? "landed" : "FAILED") a pull along the whole recording, \(Int(t0)) to \(Int(s.t)) s"); s.t != t0 ? (good += 1) : (bad += 1)
            s.seek(600); await nap(0.4); let t1 = s.t; await pull(w ? wide(30, -25) : on(110, 145), w ? wide(-50, -25) : on(50, 145)); print("  \(s.t != t1 ? "landed" : "FAILED") a pull along the close view, \(Int(t1)) to \(Int(s.t)) s"); s.t != t1 ? (good += 1) : (bad += 1)
            let t2 = s.t; await press("the next sound", w ? wide(44, 62) : on(142, 292)) { s.t != t2 }
            await press("Messages", w ? wide(95, 62) : on(86, 351)) { s.page == .messages }
            guard await wait("upright", 6, { h.up && !h.wide }) else { return }; await nap(1.5); await picture("messages")
            let y = h.scrolled; await pull(on(86, 220), on(86, 110)); print("  \(h.scrolled != y ? "landed" : "FAILED") a pull on the messages"); h.scrolled != y ? (good += 1) : (bad += 1)
            await press("The last reel", on(86, 351)) { s.page == .tape }; _ = await wait("up", 6, { h.up && h.wide == w }); await nap(1.4)
            await press("Put the phone down", w ? wide(-101, 62) : on(145, 19)) { s.screen == .none }
        default:
            guard await wait("answers", 120, { s.choices && !s.showing }) else { return }; await nap(0.8)
            await press("Play it to him", word("Play it to him")) { s.showing }
            if shut { guard await wait("plain letters", 14, { word("9:17 PM") != nil }) else { return }; await nap(0.4); await picture("plain pieces"); await press("9:17 PM, plain", word("9:17 PM")) { !s.showing }; return }
            guard await wait("the list in the hand", 6, { h.up && h.page == .pieces }) else { return }; await picture("pieces")
            await press("Not now", on(86, 351)) { !s.showing }
            guard await wait("answers", 6, { s.choices && word("Play it to him") != nil }) else { return }; await nap(0.5)
            await press("Play it to him, again", word("Play it to him")) { s.showing }; guard await wait("the list", 6, { h.up }) else { return }
            await press("Not now, before", on(86, 351)) { !s.showing }
            for k in 0..<10 {                                                             // as early as a thumb can be there, and later and later
                guard await wait("answers", 6, { s.choices && word("Play it to him") != nil }) else { return }; await nap(0.35)
                await press("open \(k)", word("Play it to him")) { s.showing }; guard await wait("the list", 6, { h.up && h.page == .pieces }) else { return }
                await nap(Double(k) * 0.05); await press(String(format: "Not now, %.2f s after", Double(k) * 0.05), on(86, 351), within: 0.8) { !s.showing }
                if s.showing { await nap(1); await press("Not now, late", on(86, 351)) { !s.showing } }
            }
            guard await wait("answers", 6, { s.choices && word("Play it to him") != nil }) else { return }; await nap(0.35)
            await press("Play it to him", word("Play it to him")) { s.showing }; guard await wait("the list", 6, { h.up }) else { return }
            await press("the third in the list", on(80, 37 + 56 * 2 + 25)) { !s.showing && !s.choices }
            guard await wait("answers, later", 90, { s.choices }), let d = stage.city?.hud.drive else { return }
            d.pose(steer: 0, throttle: 0.4); guard await wait("moving", 9, { h.rolling }) else { return }; await nap(0.8); d.pose(steer: 0, throttle: 0.2)
            await press("Play it to him, moving", word("Play it to him")) { s.showing }; await nap(0.5); await picture("moving")
            await press("a piece, moving", word("9:12 PM")) { !s.showing }; d.pose(steer: 0, throttle: 0, brake: 1)
        }
    }
}
#else
@MainActor enum Touches { static let wanted = false; static func run(_ s: Stage) {} }
#endif
