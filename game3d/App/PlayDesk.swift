import SwiftUI
import UIKit
import simd

#if targetEnvironment(macCatalyst)
/// "-playDesk FOLDER": somebody who cannot see this Mac's screen plays the game, by looking at pictures and laying fingers on them.
/// The player's own start, nothing skipped. Time stands still between two commands. Fingers go to the window as touches, and the window finds what lies under them.
/// FOLDER/in/N.json asks, FOLDER/out/N.json answers with a picture and with what a player would have read, heard as a caption, or felt; nothing else.
/// build/playtest/desk/play is the other end. The whole of it hangs on one line in Stage.run and does nothing without the argument.
@MainActor enum PlayDesk {
    nonisolated static let folder = UserDefaults.standard.string(forKey: "playDesk").map { URL(fileURLWithPath: $0) }
    nonisolated static var wanted: Bool { folder != nil }
    /// One finger: down at the first moment of its path, along it, and up at the last, unless it is to stay.
    struct Finger: Decodable { var id: String, path: [[Double]], stay: Bool? }
    struct Ask: Decodable { var seconds: Double, fingers: [Finger]?, lift: [String]?, film: Int?, until: Bool?, pace: Double?, still: Bool?, grid: Bool?, quit: Bool? }
    struct Answer: Encodable { var picture: String, clock: Double, ran: Double, text: [String], down: [String] }

    private static var stage: Stage!, began = false, clock = 0.0, news: [String] = [], screens: Screens?, painted = CALayer(), pictured = 0, sheetFrames: [UIImage] = []
    private static let dt: Float = 1 / 60

    static func run(_ s: Stage) {
        guard !began, let folder else { return }
        began = true; stage = s
        for n in ["in", "out", "pictures"] { try? FileManager.default.createDirectory(at: folder.appendingPathComponent(n), withIntermediateDirectories: true) }
        own(folder); hush(); feel()
        let awake = ProcessInfo.processInfo.beginActivity(options: [.userInitiated, .latencyCritical], reason: "somebody plays")
        Task { await live(folder); ProcessInfo.processInfo.endActivity(awake); exit(0) }
    }

    // MARK: the desk
    private static func live(_ folder: URL) async {
        let shape = (UserDefaults.standard.string(forKey: "shape") ?? "678x466").split(separator: "x").compactMap { Double($0) }
        await resize(CGSize(width: shape[0], height: shape[1]))
        while stage.act == .loading, stage.failure == nil { unseen(); await nap(0.05) }
        if let g = stage.game { g.settings.sound = false; g.sound?.on = true; screens = Screens(device: g.renderer.device, store: g.store) }     // off, so that the recording keeps the desk's time and not the loudspeaker's
        await go(1, 1)
        var n = 0, last = Date()
        while Date().timeIntervalSince(last) < 7200 {
            let ask = folder.appendingPathComponent("in/\(n + 1).json")
            guard let d = try? Data(contentsOf: ask) else { await nap(0.02); continue }
            n += 1; last = Date(); unseen()
            let out = folder.appendingPathComponent("out/\(n).json")
            guard let a = try? JSONDecoder().decode(Ask.self, from: d) else { try? Data("{\"error\":\"not understood\"}".utf8).write(to: out, options: .atomic); continue }
            if a.quit == true { save(); try? Data("{\"bye\":true}".utf8).write(to: out, options: .atomic); return }
            let from = clock; news = []; sheetFrames = []
            for id in a.lift ?? [] where down[id] != nil { lift(id) }
            await perform(a)
            let name = String(format: "%04d.jpg", n), at = folder.appendingPathComponent("pictures/\(name)")
            await nap(a.still == true ? 0.05 : 0.3)                                        // what fades and slides over the picture does so in its own time
            if let p = sheetFrames.isEmpty ? await picture().map({ a.grid == true ? ruled($0) : $0 }) : sheet(sheetFrames) { try? p.jpegData(compressionQuality: 0.9)?.write(to: at) }
            let r = Answer(picture: at.path, clock: clock, ran: clock - from, text: news, down: down.keys.sorted())
            try? JSONEncoder().encode(r).write(to: out, options: .atomic)
        }
        save()
    }
    private static func save() { stage.game?.keep(); stage.city?.keep(); stage.slice?.keep(); UserDefaults.standard.synchronize() }

    private static func perform(_ a: Ask) async {
        // The window tells a tap from a pull by its own watch, so a finger's first moments, and its last, are never hurried.
        let fast = a.pace ?? (a.fingers?.isEmpty ?? true ? 5 : 3), shots = a.film ?? 0, slow = (a.fingers ?? []).flatMap { f in [f.path.first?[0] ?? 0, f.stay == true ? -9 : (f.path.last?[0] ?? 0) - 0.4] }
        func pace(_ t: Double) -> Double { slow.contains { t >= $0 - 0.02 && t < $0 + 0.62 } ? 1 : fast }
        var t = 0.0, k = 0, quietAt: Double?, due = Date()
        spent = []
        func hands() {
            for f in a.fingers ?? [] {
                guard let first = f.path.first, let end = f.path.last else { continue }
                if t + 1e-6 < first[0] { continue }
                if t >= end[0] - 1e-6, f.stay != true { if down[f.id] != nil { move(f.id, CGPoint(x: end[1], y: end[2])); lift(f.id) }; continue }
                var p = CGPoint(x: end[1], y: end[2])
                for (a, b) in zip(f.path, f.path.dropFirst()) where t >= a[0] && t < b[0] { let u = (t - a[0]) / max(1e-6, b[0] - a[0]); p = CGPoint(x: a[1] + (b[1] - a[1]) * u, y: a[2] + (b[2] - a[2]) * u) }
                if spent.contains(f.id) { continue }
                if down[f.id] == nil { land(f.id, p) } else { move(f.id, p) }
            }
        }
        while t < a.seconds - 1e-6 {
            if shots > 0, t >= a.seconds * Double(k) / Double(max(1, shots - 1)) - 1e-6, k < shots { let was = Date(); if let p = await picture(quick: true) { sheetFrames.append(p) }; k += 1; due += Date().timeIntervalSince(was) }
            hands()
            await step(); t += Double(dt)
            if a.until == true { if quietAt == nil, !news.isEmpty { quietAt = t + 0.6 }; if let q = quietAt, t >= q { break } }
            due += Double(dt) / pace(t); let left = due.timeIntervalSinceNow
            if left > 0.001 { await nap(left) } else { await Task.yield(); if Int(t * 60) % 6 == 0 { await nap(0.001) }; if left < -0.1 { due = Date() } }
        }
        hands()
        for f in a.fingers ?? [] where f.stay != true { if down[f.id] != nil { lift(f.id) } }
        if a.seconds > 0 { for _ in 0..<2 { await step() } }                               // what a finger let go of has to be noticed
        if shots > 0, sheetFrames.count < shots, let p = await picture(quick: true) { sheetFrames.append(p) }
    }

    // MARK: time

    private static var waiting: Bool { stage.act == .city && stage.city == nil || stage.game?.hud.loading == true || (stage.city.map { stage.act == .city && $0.roam.black > 0.9 } ?? false) }
    private static func step() async {
        let hurry = Date().addingTimeInterval(60)
        advance(); await Task.yield(); await Task.yield()
        while waiting, Date() < hurry { await nap(0.016); advance(); await Task.yield() }          // something is being read from the disk: that is nobody's time
    }
    private static var frames = 0
    private static func advance() {
        guard let g = stage.game, let lens = stage.lens, lens.bounds.height > 1 else { return }
        g.aspect = Float(lens.bounds.width / lens.bounds.height); stage.slice?.game.aspect = g.aspect; stage.city?.roam.aspect = g.aspect
        if g.settings.sound { g.settings.sound = false }; if g.sound?.on == false { g.sound?.on = true }
        stage.advance(dt, stage.thumbs); stage.thumbs.look = .zero
        clock += Double(dt); frames += 1
        if stage.act != .city, let g = stage.game { screens?.refresh(g, clock) }
        if frames % 15 == 0 { paint(nil) }                                                  // people are fetched whole when the picture asks for them
        listen()
        if let v = stage.lens?.window?.rootViewController?.presentedViewController { unseen(); if v.view.window === stage.lens?.window, v.additionalSafeAreaInsets.top == 0, v.view.safeAreaInsets.top > 0 { v.additionalSafeAreaInsets.top = -v.view.safeAreaInsets.top } }      // a sheet's window is new
    }
    private static func go(_ seconds: Double, _ pace: Double) async { for _ in 0..<Int(seconds * 60) { await step(); await nap(Double(dt) / pace) } }
    private static func nap(_ t: Double) async { try? await Task.sleep(for: .microseconds(Int(t * 1e6))) }

    // MARK: what a player reads, hears and feels

    private static var said = "", caption = "", advice = "", heard = "", other = "", felt = -9.0, feltHow = ""
    private static func tell(_ s: String) { let t = Int((clock * 10).rounded()); news.append(String(format: "%d:%02d.%d  ", t / 600, t / 10 % 60, t % 10) + s) }
    private static func new(_ s: String?, _ was: inout String, _ how: (String) -> String) { let s = s ?? ""; if s != was { was = s; if !s.isEmpty { tell(how(s)) } } }
    /// By the same rules as the words are drawn (SliceView.words, Play.words).
    private static func listen() {
        guard let g = stage.game else { return }
        if let s = stage.slice, stage.act == .city || stage.act == .playing, !s.menu {
            let shown = !s.black || s.subtitle != nil
            var line: Slice.Subtitle? = shown ? s.subtitle ?? (s.choices ? s.standing : nil) : nil
            if line == nil, shown, s.handset.raised, s.playing, let l = s.maya.line(at: s.t) { line = .init(who: l.who, text: l.text, on: "on the recording") }
            if line == nil, shown { line = s.passing }
            new(line.map { $0.name.isEmpty ? $0.text : "\($0.name): \($0.text)" }, &said) { $0.hasPrefix("[") ? "caption  \($0)" : "said  \($0)" }
            new(shown ? s.caption : nil, &caption) { "caption  \($0)" }
            if line == nil { new(shown ? s.hint : nil, &advice) { "hint  \($0)" } }
        } else {
            new(g.hud.lines.map { $0.lines[$0.index] } ?? stage.city?.said.map { "\($0.who): \($0.text)" } ?? g.hud.thought, &said) { "words  \($0)" }
            new(g.hud.card?.title ?? stage.city?.found?.name, &other) { "title  \($0)" }
        }
        new(g.hud.caption, &heard) { "sound  \($0)" }
    }
    /// Every vibration the game asks the phone for.
    private static func feel() {
        func buzz(_ how: String) { if clock - felt > 0.4 || how != feltHow { tell("vibration  \(how)") }; felt = clock; feltHow = how }
        func put(_ c: AnyClass, _ s: String, _ b: Any) { if let m = class_getInstanceMethod(c, NSSelectorFromString(s)) { method_setImplementation(m, imp_implementationWithBlock(b)) } }
        let hit: @convention(block) (AnyObject, CGFloat) -> Void = { _, k in MainActor.assumeIsolated { buzz(k < 0.35 ? "light" : k < 0.7 ? "clear" : "strong") } }
        let one: @convention(block) (AnyObject) -> Void = { _ in MainActor.assumeIsolated { buzz("clear") } }
        let note: @convention(block) (AnyObject, Int) -> Void = { _, k in MainActor.assumeIsolated { buzz(k == 0 ? "two quick ones" : k == 1 ? "two slow ones" : "several quick ones") } }
        put(UIImpactFeedbackGenerator.self, "impactOccurredWithIntensity:", hit); put(UIImpactFeedbackGenerator.self, "impactOccurred", one)
        put(UISelectionFeedbackGenerator.self, "selectionChanged", one); put(UINotificationFeedbackGenerator.self, "notificationOccurred:", note)
    }
    /// Settings of its own for every game on the desk: what one tester chooses changes nothing for another, nor for the tours.
    private static func own(_ folder: URL) {
        guard let mine = UserDefaults(suiteName: "com.stillloggedin.desk." + folder.deletingLastPathComponent().lastPathComponent), let m = class_getClassMethod(UserDefaults.self, NSSelectorFromString("standardUserDefaults")) else { return }
        let give: @convention(block) (AnyObject) -> UserDefaults = { _ in mine }
        method_setImplementation(m, imp_implementationWithBlock(give))
    }
    /// The game believes it can be heard. The Mac stays quiet.
    private static func hush() {
        guard let c = NSClassFromString("AVAudioMixerNode"), let m = class_getInstanceMethod(c, NSSelectorFromString("setOutputVolume:")) else { return }
        typealias Set = @convention(c) (AnyObject, Selector, Float) -> Void
        let real = unsafeBitCast(method_getImplementation(m), to: Set.self), s = NSSelectorFromString("setOutputVolume:")
        let none: @convention(block) (AnyObject, Float) -> Void = { o, _ in real(o, s, 0) }
        method_setImplementation(m, imp_implementationWithBlock(none))
    }

    // MARK: the picture

    private static var target: MTLTexture?
    private static func paint(_ done: ((MTLTexture) -> Void)?) {
        guard let g = stage.game, let v = stage.lens, !(stage.act == .city && stage.city == nil) else { return }
        let r = g.renderer, w = Int(v.bounds.width * 2), h = Int(v.bounds.height * 2)
        guard r.slots.wait(timeout: .now()) == .success else { return }
        if target?.width != w || target?.height != h {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
            d.usage = [.renderTarget, .shaderRead, .shaderWrite]; d.storageMode = .shared; target = r.device.makeTexture(descriptor: d)
        }
        guard let t = target, let c = r.queue.makeCommandBuffer() else { r.slots.signal(); return }
        var e = Effort(); e.scale = 1; r.draw(stage.shot ?? g.shot(), effort: e, to: t, commands: c) { _ in }; c.commit()
        if let done { c.waitUntilCompleted(); done(t) }
    }
    /// The world drawn afresh, with everything that lies over it as the player sees it.
    private static func picture(quick: Bool = false) async -> UIImage? {
        guard let lens = stage.lens, let v = lens.window else { return nil }
        if painted.superlayer !== lens.layer { lens.layer.insertSublayer(painted, above: stage.layer) }
        for k in 0..<(quick ? 1 : 3) {
            var ready = false; let last = k == (quick ? 0 : 2)
            while !ready { paint { t in ready = true; if last { show(t) } }; if stage.act == .city && stage.city == nil { break }; if !ready { await nap(0.004) } }
            if !last { await nap(0.08) }
        }
        await nap(0.03)
        let f = UIGraphicsImageRendererFormat(); f.scale = 2; f.opaque = true
        let all = panes()
        return UIGraphicsImageRenderer(bounds: v.bounds, format: f).image { c in
            for (i, p) in all.enumerated() {
                if i > 0 { UIColor.black.withAlphaComponent(0.45).setFill(); c.fill(v.bounds, blendMode: .normal) }
                p.window.drawHierarchy(in: CGRect(x: p.origin.x, y: p.origin.y, width: p.window.bounds.width * p.scale, height: p.window.bounds.height * p.scale), afterScreenUpdates: true)
            }
            if let q = question { ask(q, c, v.bounds) }
        }
    }
    private static func show(_ t: MTLTexture) {
        var bytes = [UInt8](repeating: 0, count: t.width * t.height * 4); t.getBytes(&bytes, bytesPerRow: t.width * 4, from: MTLRegionMake2D(0, 0, t.width, t.height), mipmapLevel: 0)
        let info = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue
        CATransaction.begin(); CATransaction.setDisableActions(true); painted.frame = stage.lens!.bounds
        painted.contents = CGContext(data: &bytes, width: t.width, height: t.height, bitsPerComponent: 8, bytesPerRow: t.width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: info)?.makeImage()
        CATransaction.commit(); CATransaction.flush()
    }
    /// Lines and numbers over the picture, a hundred of its pixels apart, to read places from.
    private static func ruled(_ p: UIImage) -> UIImage {
        let f = UIGraphicsImageRendererFormat(); f.scale = 2; f.opaque = true
        return UIGraphicsImageRenderer(size: p.size, format: f).image { c in
            p.draw(at: .zero); UIColor.yellow.withAlphaComponent(0.4).setFill()
            let ink: [NSAttributedString.Key: Any] = [.font: UIFont.boldSystemFont(ofSize: 8), .foregroundColor: UIColor.yellow, .backgroundColor: UIColor.black.withAlphaComponent(0.6)]
            for x in stride(from: 0, to: p.size.width, by: 50) { c.fill(CGRect(x: x, y: 0, width: 0.5, height: p.size.height), blendMode: .normal); ("\(Int(x * 2))" as NSString).draw(at: CGPoint(x: x + 2, y: 0), withAttributes: ink) }
            for y in stride(from: 50, to: p.size.height, by: 50) { c.fill(CGRect(x: 0, y: y, width: p.size.width, height: 0.5), blendMode: .normal); ("\(Int(y * 2))" as NSString).draw(at: CGPoint(x: 0, y: y), withAttributes: ink) }
        }
    }
    /// Frames of a film on one sheet, in the order one reads.
    private static func sheet(_ f: [UIImage]) -> UIImage {
        let across = f.count <= 4 ? 2 : 3, w = 1356.0 / Double(across) * (across == 3 ? 1.2 : 1), h = w * f[0].size.height / f[0].size.width, form = UIGraphicsImageRendererFormat(); form.scale = 1; form.opaque = true
        return UIGraphicsImageRenderer(size: CGSize(width: w * Double(across), height: h * Double((f.count + across - 1) / across)), format: form).image { _ in
            for (i, p) in f.enumerated() { let o = CGPoint(x: Double(i % across) * w, y: Double(i / across) * h); p.draw(in: CGRect(x: o.x, y: o.y, width: w - 3, height: h - 3))
                ("\(i + 1)" as NSString).draw(at: CGPoint(x: o.x + w - 24, y: o.y + h - 26), withAttributes: [.font: UIFont.boldSystemFont(ofSize: 16), .foregroundColor: UIColor.yellow, .backgroundColor: UIColor.black]) }
        }
    }

    // MARK: a question with buttons

    /// This Mac asks "Are you sure?" in a window of its own that no picture shows. So the same words and buttons are drawn here, and a finger on one of them does what that button does.
    private static var question: UIAlertController? { var v = stage.lens?.window?.rootViewController?.presentedViewController; while let q = v { if let a = q as? UIAlertController { return a }; v = q.presentedViewController }; return nil }
    private static func card(_ q: UIAlertController, _ b: CGRect) -> (CGRect, [CGRect]) {
        let h = 74 + CGFloat(q.actions.count) * 48, c = CGRect(x: b.midX - 150, y: b.midY - h / 2, width: 300, height: h)
        return (c, q.actions.indices.map { CGRect(x: c.minX + 12, y: c.minY + 68 + CGFloat($0) * 48, width: 276, height: 42) })
    }
    private static func ask(_ q: UIAlertController, _ c: UIGraphicsImageRendererContext, _ b: CGRect) {
        let (all, keys) = card(q, b), mid = NSMutableParagraphStyle(); mid.alignment = .center
        func words(_ s: String, _ r: CGRect, _ f: UIFont, _ k: UIColor) { let a: [NSAttributedString.Key: Any] = [.font: f, .foregroundColor: k, .paragraphStyle: mid], h = (s as NSString).boundingRect(with: r.size, options: .usesLineFragmentOrigin, attributes: a, context: nil).height; (s as NSString).draw(with: CGRect(x: r.minX, y: r.midY - h / 2, width: r.width, height: h + 1), options: .usesLineFragmentOrigin, attributes: a, context: nil) }
        UIColor.black.withAlphaComponent(0.45).setFill(); c.fill(b, blendMode: .normal)
        UIColor(white: 0.17, alpha: 1).setFill(); UIBezierPath(roundedRect: all, cornerRadius: 22).fill()
        words([q.title, q.message].compactMap { $0 }.joined(separator: "\n"), CGRect(x: all.minX + 14, y: all.minY + 8, width: 272, height: 56), .systemFont(ofSize: 14, weight: .semibold), .white)
        for (a, r) in zip(q.actions, keys) { UIColor(white: 0.27, alpha: 1).setFill(); UIBezierPath(roundedRect: r, cornerRadius: 21).fill(); words(a.title ?? "", r, .systemFont(ofSize: 16, weight: .semibold), a.style == .destructive ? .systemRed : .white) }
    }
    private static func answer(_ q: UIAlertController, _ p: CGPoint) {
        guard let i = card(q, stage.lens!.bounds).1.firstIndex(where: { $0.contains(p) }) else { return }
        let a = q.actions[i], go = a.value(forKey: "handler").map { unsafeBitCast($0 as AnyObject, to: (@convention(block) (UIAlertAction) -> Void).self) }
        q.dismiss(animated: false) { go?(a) }
    }

    // MARK: the window

    /// A window, and where it lies in the picture. This Mac gives a sheet a window of its own, of its own size: it is fitted into the middle, as a phone would show it over the game.
    private struct Pane { let window: UIWindow, origin: CGPoint, scale: CGFloat
        func inside(_ p: CGPoint) -> CGPoint { CGPoint(x: (p.x - origin.x) / scale, y: (p.y - origin.y) / scale) } }
    private static func panes() -> [Pane] {
        guard let first = stage.lens?.window else { return [] }
        var all = [Pane(window: first, origin: .zero, scale: 1)], up = first.rootViewController?.presentedViewController
        while let v = up { up = v.presentedViewController
            guard let w = v.view.window, !all.contains(where: { $0.window === w }), w.bounds.height > 1 else { continue }
            let z = first.bounds.size, k = min(1, z.height / w.bounds.height, z.width / w.bounds.width); all.append(Pane(window: w, origin: CGPoint(x: (z.width - w.bounds.width * k) / 2, y: (z.height - w.bounds.height * k) / 2), scale: k)) }
        return all
    }
    /// On this Mac's desktop there is nothing to see of it, nothing to click, and it is not in the Dock.
    private static func unseen() {
        typealias Number = @convention(c) (NSObject, Selector, CGFloat) -> Void
        typealias Flag = @convention(c) (NSObject, Selector, Bool) -> Void
        typealias Policy = @convention(c) (NSObject, Selector, Int) -> Bool
        guard let c = NSClassFromString("NSApplication") as? NSObject.Type, let app = c.perform(NSSelectorFromString("sharedApplication"))?.takeUnretainedValue() as? NSObject else { return }
        let p = NSSelectorFromString("setActivationPolicy:"); _ = unsafeBitCast(app.method(for: p), to: Policy.self)(app, p, 1)
        for w in app.value(forKey: "windows") as? [NSObject] ?? [] {
            let a = NSSelectorFromString("setAlphaValue:"), m = NSSelectorFromString("setIgnoresMouseEvents:")
            if w.responds(to: a) { unsafeBitCast(w.method(for: a), to: Number.self)(w, a, 0) }; if w.responds(to: m) { unsafeBitCast(w.method(for: m), to: Flag.self)(w, m, true) }
        }
    }
    private static func resize(_ z: CGSize) async {
        for _ in 0..<200 { unseen(); if stage.lens?.window?.windowScene != nil { break }; await nap(0.02) }
        guard let w = stage.lens?.window?.windowScene else { return }
        w.titlebar?.titleVisibility = .hidden; w.titlebar?.toolbar = nil
        var ask = z
        if let v = stage.lens?.window, let c = v.rootViewController { c.additionalSafeAreaInsets.top = -v.safeAreaInsets.top }          // a phone on its side has no bar up there
        for _ in 0..<10 {
            w.sizeRestrictions?.minimumSize = ask; w.sizeRestrictions?.maximumSize = ask; await nap(0.4)
            let b = stage.lens?.bounds.size ?? .zero; if abs(b.width - z.width) < 1.1, abs(b.height - z.height) < 1.1 { return }
            if b.width > 0 { ask = CGSize(width: ask.width * z.width / b.width, height: ask.height * z.height / b.height) }
        }
        print("window", stage.lens?.bounds.size ?? .zero, "asked", z)
    }

    // MARK: fingers

    private final class Tip { let touch = UITouch(), pane: Pane, number: UInt32; var window: UIWindow { pane.window }; var at: CGPoint, phase = UITouch.Phase.began; init(_ w: Pane, _ n: UInt32, _ p: CGPoint) { (pane, number, at) = (w, n, p) } }
    private static var down: [String: Tip] = [:]
    private typealias Flag = @convention(c) (NSObject, Selector, Bool) -> Void
    private typealias Thing = @convention(c) (NSObject, Selector, AnyObject?) -> Void
    private typealias Number = @convention(c) (NSObject, Selector, Int) -> Void
    private typealias Time = @convention(c) (NSObject, Selector, Double) -> Void
    private typealias Place = @convention(c) (NSObject, Selector, CGPoint, Bool) -> Void
    private typealias Raw = @convention(c) (NSObject, Selector, UnsafeRawPointer?) -> Void
    private typealias Add = @convention(c) (NSObject, Selector, AnyObject, Bool) -> Void
    private static func call<T>(_ o: NSObject, _ name: String, as t: T.Type, _ go: (T, Selector) -> Void) { let q = NSSelectorFromString(name); if o.responds(to: q) { go(unsafeBitCast(o.method(for: q), to: t), q) } }

    private static var spent = Set<String>()                                              // fingers that have answered a question already
    private static func land(_ id: String, _ p: CGPoint) {
        if let q = question { spent.insert(id); answer(q, p); return }
        guard let pane = panes().last else { return }                                      // a sheet lies over everything
        let w = pane.window, q = pane.inside(p); guard let v = w.hitTest(q, with: nil) else { return }
        let n = (1...9).first { k in !down.values.contains { $0.number == UInt32(k) } } ?? 9, tip = Tip(pane, UInt32(n), q), t = tip.touch
        call(t, "setWindow:", as: Thing.self) { $0(t, $1, w) }; call(t, "setTapCount:", as: Number.self) { $0(t, $1, 1) }
        call(t, "_setLocationInWindow:resetPrevious:", as: Place.self) { $0(t, $1, q, true) }; call(t, "setView:", as: Thing.self) { $0(t, $1, v) }
        // SwiftUI gives its controls through the hit test with a context: what comes back takes the touch.
        typealias Make = @convention(c) (AnyObject, Selector, CGPoint, Double) -> Unmanaged<AnyObject>?
        typealias Ask = @convention(c) (NSObject, Selector, AnyObject) -> Unmanaged<AnyObject>?
        let make = NSSelectorFromString("contextWithPoint:radius:"), ask = NSSelectorFromString("_hitTestWithContext:")
        if let k = NSClassFromString("_UIHitTestContext"), let m = class_getClassMethod(k, make), v.responds(to: ask), let c = unsafeBitCast(method_getImplementation(m), to: Make.self)(k, make, v.convert(q, from: w), 0)?.takeUnretainedValue(),
           let r = unsafeBitCast(v.method(for: ask), to: Ask.self)(v, ask, c)?.takeUnretainedValue() { call(t, "_setResponder:", as: Thing.self) { $0(t, $1, r) } }
        call(t, "setGestureView:", as: Thing.self) { $0(t, $1, v) }; call(t, "setIsTap:", as: Flag.self) { $0(t, $1, true) }
        call(t, "_setIsTapToClick:", as: Flag.self) { $0(t, $1, false) }; call(t, "_setIsFirstTouchForView:", as: Flag.self) { $0(t, $1, true) }
        down[id] = tip; send(id, .began)
    }
    private static func move(_ id: String, _ p: CGPoint) {
        guard let tip = down[id] else { return }
        let p = tip.pane.inside(p); guard tip.at != p else { return }
        let t = tip.touch; tip.at = p; call(t, "_setLocationInWindow:resetPrevious:", as: Place.self) { $0(t, $1, p, false) }; send(id, .moved)
    }
    private static func lift(_ id: String) { guard down[id] != nil else { return }; send(id, .ended); down[id] = nil }

    /// One event with every finger that is down, as the glass would send it: the others lie still.
    private static func send(_ id: String, _ phase: UITouch.Phase) {
        guard let w = down[id]?.window, let e = UIApplication.shared.perform(NSSelectorFromString("_touchesEvent"))?.takeUnretainedValue() as? NSObject else { return }
        let now = ProcessInfo.processInfo.systemUptime
        for (k, o) in down { let t = o.touch, p = k == id ? phase : .stationary; o.phase = p; call(t, "setPhase:", as: Number.self) { $0(t, $1, p.rawValue) }; call(t, "setTimestamp:", as: Time.self) { $0(t, $1, now) } }
        let all = down.values.sorted { $0.number < $1.number }, hid = hand(all)
        for o in all { let t = o.touch, one = hand([o]); call(t, "_setHidEvent:", as: Raw.self) { $0(t, $1, one) } }
        call(e, "_clearTouches", as: (@convention(c) (NSObject, Selector) -> Void).self) { $0(e, $1) }
        call(e, "_setHIDEvent:", as: Raw.self) { $0(e, $1, hid) }
        for o in all where o.window === w { let t = o.touch; call(e, "_addTouch:forDelayedDelivery:", as: Add.self) { $0(e, $1, t, false) } }
        UIApplication.shared.sendEvent(e as! UIEvent)
    }
    private static func hand(_ tips: [Tip]) -> UnsafeRawPointer? {
        typealias Hand = @convention(c) (CFAllocator?, UInt64, UInt32, UInt32, UInt32, UInt32, UInt32, Double, Double, Double, Double, Double, Bool, Bool, UInt32) -> UnsafeRawPointer?
        typealias One = @convention(c) (CFAllocator?, UInt64, UInt32, UInt32, UInt32, Double, Double, Double, Double, Double, Bool, Bool, UInt32) -> UnsafeRawPointer?
        typealias Join = @convention(c) (UnsafeRawPointer, UnsafeRawPointer, UInt32) -> Void
        typealias SetInt = @convention(c) (UnsafeRawPointer, UInt32, Int32) -> Void
        guard let k = dlopen("/System/Library/Frameworks/IOKit.framework/IOKit", RTLD_NOW), let h = dlsym(k, "IOHIDEventCreateDigitizerEvent"), let f = dlsym(k, "IOHIDEventCreateDigitizerFingerEvent"), let j = dlsym(k, "IOHIDEventAppendEvent"), let i = dlsym(k, "IOHIDEventSetIntegerValue") else { return nil }
        let now = mach_absolute_time(), on = tips.contains { $0.phase != .ended }, any: UInt32 = tips.contains { $0.phase == .began || $0.phase == .ended } ? 3 : 4
        guard let whole = unsafeBitCast(h, to: Hand.self)(nil, now, 3, 0, 0, any, 0, 0, 0, 0, 0, 0, on, on, 0) else { return nil }
        unsafeBitCast(i, to: SetInt.self)(whole, 0xB0019, 1)
        for t in tips { let d = t.phase != .ended; if let one = unsafeBitCast(f, to: One.self)(nil, now, t.number, t.number + 1, t.phase == .moved ? 4 : t.phase == .stationary ? 0 : 3, Double(t.at.x), Double(t.at.y), 0, 0, 0, d, d, 0) { unsafeBitCast(j, to: Join.self)(whole, one, 0) } }
        return whole
    }
}
#else
@MainActor enum PlayDesk { nonisolated static let wanted = false; static func run(_ s: Stage) {} }
#endif
