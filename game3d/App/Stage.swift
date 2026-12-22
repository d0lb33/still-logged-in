import Metal
import QuartzCore
import SwiftUI
import UIKit
import simd

/// Owns the game and its frames: one tick per frame, one review per second.
@MainActor final class Stage: NSObject, ObservableObject {
    enum Act { case loading, title, intro, playing, city }
    @Published var act = Act.loading
    @Published var failure: String?
    @Published var stats = ""
    @Published private(set) var game: Game?
    @Published private(set) var city: CityPlay?
    @Published private(set) var slice: Slice?
    private var first: Game?                                 // the earlier story, waiting behind this one
    @AppStorage("stats") var showStats = false
    @AppStorage("quality") var quality = Governor.Mode.auto { didSet { governor.mode = quality } }

    let layer = CAMetalLayer(), governor = Governor()
    private var link: CADisplayLink?, last = 0.0, reviewed = 0.0, pictures: Screens?
    private let soft = UIImpactFeedbackGenerator(style: .soft), hard = UIImpactFeedbackGenerator(style: .rigid)
    var thumbs = Thumbs()

    override init() {
        super.init()
        layer.pixelFormat = .bgra8Unorm
        layer.framebufferOnly = false
        layer.isOpaque = true
        layer.colorspace = CGColorSpace(name: CGColorSpace.sRGB)
        layer.maximumDrawableCount = 3
        governor.mode = quality
        load()
    }

    private let folder = Bundle.main.resourceURL!.appendingPathComponent("packs/marlow")
    private func load() {
        guard let device = MTLCreateSystemDefaultDevice(), device.supportsFamily(.apple7) else {
            failure = "The Last Showing needs an iPhone 12 or newer."
            return
        }
        layer.device = device
        let folder = self.folder
        Task {
            do {
                let renderer = try await Task.detached(priority: .userInitiated) {
                    try Renderer(device: device, library: device.makeLibrary(URL: Bundle.main.url(forResource: "game", withExtension: "metallib")!), pack: folder, output: .bgra8Unorm)
                }.value
                let story = try StoryPack(url: folder)
                // "-startAt lobby/entrance -flags phone,torch" opens anywhere, without touching the player's save.
                let debug = UserDefaults.standard.string(forKey: "startAt")
                let store = debug == nil ? CaseStore(pack: story) : CaseStore(pack: story, file: nil)
                Art.warm(story)
                let g = try Game(folder: folder, store: store, renderer: renderer, sound: SoundStage())
                g.settings.steady = g.settings.steady || UIAccessibility.isReduceMotionEnabled
                g.onBump = { [weak self, weak g] k in
                    guard g?.settings.haptics == true else { return }
                    (k > 0.35 ? self?.hard : self?.soft)?.impactOccurred(intensity: CGFloat(min(1, k)))
                }
                pictures = Screens(device: device, store: store)
                g.showTitle()
                if let folder = UserDefaults.standard.string(forKey: "tour") {
                    link?.invalidate()
                    let quiet = CaseStore(pack: story, file: nil)
                    let t = try Game(folder: self.folder, store: quiet, renderer: renderer, sound: nil)
                    await Tour(stage: self, game: t, device: device, folder: folder).run()
                }
                game = g
                if let folder = UserDefaults.standard.string(forKey: "cityTour") {
                    link?.invalidate()
                    await Tour(stage: self, game: g, device: device, folder: folder).runCity()
                }
                if let folder = UserDefaults.standard.string(forKey: "storyTour") {
                    City.timed = true
                    link?.invalidate()
                    await Tour(stage: self, game: g, device: device, folder: folder).runStory()
                }
                if UserDefaults.standard.bool(forKey: "city") { enterCity() } else if let debug {
                    store.send(.start)
                    for q in story.story.questions.prefix(UserDefaults.standard.integer(forKey: "solved")) {
                        for id in q.solutions[0] { store.find(record: id); store.send(.pin(id)); store.send(.select(id)) }
                        store.send(.check)
                        if store.state.reconstructing { store.send(.reconstructed) }
                        store.send(.continue)
                    }
                    for f in (UserDefaults.standard.string(forKey: "flags") ?? "").split(separator: ",") { store.send(.flag(String(f))) }
                    let p = debug.split(separator: "/").map(String.init)
                    g.begin(at: p[0], spot: p.count > 1 ? p[1] : "")
                    act = .playing
                } else if UserDefaults.standard.bool(forKey: "skipTitle") { g.begin(); act = .playing } else { act = .title }
            } catch { failure = "The story could not be opened. \(error.localizedDescription)" }
        }
    }

    func start() {
        guard let g = game else { return }
        if g.store.state.started { g.begin(); withAnimation(.easeInOut(duration: 1)) { act = .playing } }
        else { withAnimation(.easeInOut(duration: 1.4)) { act = .intro } }
    }
    func introDone() { game?.begin(); withAnimation(.easeInOut(duration: 1.2)) { act = .playing } }
    func leave() {
        guard let g = game else { return }
        g.lowerPhone()
        g.keep()
        g.showTitle()
        withAnimation(.easeInOut(duration: 1)) { act = .title }
    }
    // MARK: the open city

    weak var lens: LensView?
    /// The story puts its rooms away, and the city takes their place.
    func enterCity() {
        guard act != .city, let g = game else { return }
        let story = slice
        g.lowerPhone()
        withAnimation(.easeInOut(duration: 0.6)) { act = .city }
        let r = g.renderer, sound = g.sound, folder = self.folder.deletingLastPathComponent().appendingPathComponent("city")
        Task {
            try? await Task.sleep(for: .milliseconds(650))
            g.fold()
            do {
                let (roam, city, street) = try await Task.detached(priority: .userInitiated) {
                    let a = CFAbsoluteTimeGetCurrent()
                    let (c, s) = try r.openCity(folder)
                    let b = CFAbsoluteTimeGetCurrent()
                    let m = try Roam(renderer: r, city: c, folder: folder, sound: sound)
                    if City.timed { print(String(format: "city %.2f s, roam %.2f s", b - a, CFAbsoluteTimeGetCurrent() - b)) }
                    return (m, c, s)
                }.value
                guard act == .city else { return }
                (r.city, r.street, r.rooms) = (city, street, [])
                let p = CityPlay(roam: roam, renderer: r) { [weak self, weak g] k in
                    self?.slice?.bumped(k)
                    guard g?.settings.haptics == true else { return }
                    (k > 0.35 ? self?.hard : self?.soft)?.impactOccurred(intensity: CGFloat(min(1, k)))
                }
                p.hud.walker = lens
                governor.forget()
                withAnimation(.easeInOut(duration: 0.8)) { self.city = p }
                story?.arrived(in: roam)
            } catch {
                print("the city would not open:", error)
                leaveCity()
            }
        }
    }
    private func closeCity() {
        guard let g = game else { return }
        if let c = city { c.keep(); c.roam.hush(); c.roam.close(); c.hud.mode = .hidden }
        (g.renderer.city, g.renderer.street, g.renderer.rooms) = (nil, nil, [])
        city = nil
        thumbs = Thumbs()
    }
    func leaveCity() {
        if slice != nil { leaveSlice(); return }
        closeCity()
        game?.showTitle()
        withAnimation(.easeInOut(duration: 1)) { act = .title }
    }
    /// Through the glass doors: the story, from its beginning or from where it was left.
    func enterMarlow() {
        if let slice { slice.goInside(); return }
        guard let g = game, let s = open(visiting: true) else { return }
        g.lowerPhone()
        s.goInside()
    }

    // MARK: the fifteen minutes

    func startSlice(again: Bool = false) {
        if again, slice == nil { Slice.forget() }
        open(visiting: false)?.begin()
    }
    /// A game of its own for it, so that the earlier story's save is left alone.
    private func open(visiting: Bool) -> Slice? {
        guard slice == nil, let g = game else { return nil }
        do {
            let store = CaseStore(pack: g.store.pack, file: nil)
            store.send(.start)
            let own = try Game(folder: folder, store: store, renderer: g.renderer, sound: g.sound)
            own.settings = g.settings; own.onBump = g.onBump
            g.fold()
            first = g; game = own
            let s = visiting ? Slice(game: own, file: nil, visiting: true) : Slice(game: own)
            s.stage = self
            slice = s
            return s
        } catch { failure = "The story could not be opened. \(error.localizedDescription)"; return nil }
    }
    /// The story goes from a room to the street, or from the title to the car.
    func city(for s: Slice) { if city != nil { s.arrived(in: city!.roam) } else { if act == .city { act = .playing }; enterCity() } }
    /// And from the street into a room.
    func rooms(for s: Slice, _ room: String, _ spot: String) {
        closeCity()
        s.game.begin(at: room, spot: spot)
        withAnimation(.easeInOut(duration: 0.5)) { act = .playing }
    }
    func leaveSlice() {
        guard let s = slice else { return }
        s.end()
        closeCity()
        s.game.fold()
        slice = nil
        game = first; first = nil
        if let g = game { g.sound?.onCaption = { [weak g] t in MainActor.assumeIsolated { g?.caption(t) } }; g.settings = s.game.settings }
        game?.showTitle()
        withAnimation(.easeInOut(duration: 1)) { act = .title }
    }

    private var shortOfMemory: NSObjectProtocol?
    func startOver() { game?.store.send(.reset); game?.showTitle(); act = .title }

    func run(_ on: Bool) {
        if shortOfMemory == nil {
            shortOfMemory = NotificationCenter.default.addObserver(forName: UIApplication.didReceiveMemoryWarningNotification, object: nil, queue: .main) { [weak self] _ in MainActor.assumeIsolated { self?.game?.lighten(); self?.city?.roam.city.lighten() } }
        }
        if on, link == nil {
            last = 0
            governor.forget()
            let l = CADisplayLink(target: self, selector: #selector(tick))
            l.add(to: .main, forMode: .common)
            link = l
            game?.sound?.on = game?.settings.sound ?? true
        } else if !on {
            link?.invalidate()
            link = nil
            game?.sound?.on = false
            game?.keep()
            city?.keep()
            slice?.keep()
        }
    }

    @objc private func tick(_ l: CADisplayLink) {
        let fps = Float(governor.effort.fps)
        if l.preferredFrameRateRange.preferred != fps { l.preferredFrameRateRange = CAFrameRateRange(minimum: fps, maximum: fps, preferred: fps) }
        guard let game, layer.drawableSize.width > 1 else { return }
        let now = l.timestamp, dt = last == 0 ? 0 : Float(min(0.1, now - last))
        last = now
        game.aspect = Float(layer.drawableSize.width / layer.drawableSize.height)
        UIApplication.shared.isIdleTimerDisabled = act == .playing || act == .city
        slice?.update(dt)
        if act == .city {
            guard let city else { return }
            city.roam.aspect = game.aspect
            city.update(dt, thumbs, game.settings)
            thumbs.look = .zero
        } else {
            game.update(dt, thumbs)
            thumbs.look = .zero
            pictures?.refresh(game, now)
        }
        if now - reviewed >= 1 {
            reviewed = now
            governor.review()
            if showStats { stats = String(format: "%.0f fps   %.1f ms   %d%%   %@   %d MB   %@", governor.rate, governor.gpu, Int(governor.effort.scale * 100), governor.heat.word, layer.device!.currentAllocatedSize / 1_000_000, city?.roam.here ?? game.room) }
        }
        let r = game.renderer
        guard r.slots.wait(timeout: .now()) == .success else { return }
        guard let drawable = layer.nextDrawable(), let c = r.queue.makeCommandBuffer() else { r.slots.signal(); return }
        // Behind the phone the room only needs to breathe.
        var e = governor.effort
        if slice?.screen == .maya || (city == nil ? game.hud.phone : city!.paused) { e.scale = min(e.scale, 0.6) }
        r.draw(city?.roam.shot() ?? game.shot(), effort: e, to: drawable.texture, commands: c) { [governor] b in governor.finished((b.gpuEndTime - b.gpuStartTime) * 1000) }
        c.present(drawable)
        c.commit()
        governor.tick(now)
    }
}

/// The picture, and the thumbs on it. Left half walks, right half looks. A tap uses what is under it.
final class LensView: UIView {
    let stage: Stage
    private struct Finger { var start: CGPoint, last: CGPoint, began: TimeInterval, job: Job, moved: CGFloat = 0 }
    private enum Job { case walk, look, door, spin }
    private var fingers: [ObjectIdentifier: Finger] = [:]
    private var held = Set<UIKeyboardHIDUsage>()
    private var gap: CGFloat = 0
    private let ring = CAShapeLayer(), knob = CAShapeLayer()

    init(_ s: Stage) {
        stage = s
        super.init(frame: .zero)
        s.lens = self
        backgroundColor = .black
        layer.addSublayer(s.layer)
        for (l, r, a) in [(ring, 46.0, 0.10), (knob, 20.0, 0.22)] {
            l.path = CGPath(ellipseIn: CGRect(x: -r, y: -r, width: 2 * r, height: 2 * r), transform: nil)
            l.fillColor = UIColor(red: 0.94, green: 0.88, blue: 0.78, alpha: a).cgColor
            l.opacity = 0
            layer.addSublayer(l)
        }
        isMultipleTouchEnabled = true
        isAccessibilityElement = true
        accessibilityLabel = "The room"
        accessibilityTraits = .allowsDirectInteraction
    }
    required init?(coder: NSCoder) { fatalError() }
    override var canBecomeFirstResponder: Bool { true }
    override func didMoveToWindow() { super.didMoveToWindow(); setNeedsLayout(); becomeFirstResponder() }
    override func layoutSubviews() {
        super.layoutSubviews()
        let k = window?.screen.nativeScale ?? traitCollection.displayScale
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        stage.layer.frame = bounds
        stage.layer.contentsScale = k
        stage.layer.drawableSize = CGSize(width: (bounds.width * k).rounded(), height: (bounds.height * k).rounded())
        CATransaction.commit()
    }

    private func at(_ p: CGPoint) -> SIMD2<Float> { SIMD2(Float(p.x / max(1, bounds.width)), Float(p.y / max(1, bounds.height))) }

    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard stage.act == .playing || stage.act == .city, let g = stage.game else { return }
        for t in touches {
            let p = t.location(in: self)
            var job = Job.look
            if stage.act == .city { if p.x < bounds.width * 0.45, !fingers.values.contains(where: { $0.job == .walk }) { job = .walk } }
            else if g.hands != nil { job = .spin }
            else if g.grab(at(p)) { job = .door }
            else if p.x < bounds.width * 0.45, !fingers.values.contains(where: { $0.job == .walk }) { job = .walk }
            fingers[ObjectIdentifier(t)] = Finger(start: p, last: p, began: t.timestamp, job: job)
        }
    }
    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard let g = stage.game else { return }
        let looking = fingers.values.filter { $0.job == .look }.count
        for t in touches {
            let k = ObjectIdentifier(t)
            guard var f = fingers[k] else { continue }
            let p = t.location(in: self), d = CGPoint(x: p.x - f.last.x, y: p.y - f.last.y)
            f.moved = max(f.moved, hypot(p.x - f.start.x, p.y - f.start.y))
            f.last = p
            fingers[k] = f
            switch f.job {
            case .walk:
                // The stick follows a thumb that wanders.
                var v = SIMD2(Float(p.x - f.start.x), Float(p.y - f.start.y))
                let l = simd_length(v)
                if l > 58 { let over = v * (1 - 58 / l); fingers[k]!.start = CGPoint(x: f.start.x + CGFloat(over.x), y: f.start.y + CGFloat(over.y)); v *= 58 / l }
                stage.thumbs.walk = f.moved > 9 ? SIMD2(v.x, -v.y) / 52 : .zero
                stick(fingers[k]!.start, p, f.moved > 9)
            case .look:
                if looking > 1, stage.act == .playing { pinch(g); break }
                let s = g.settings.look * 0.0056
                stage.thumbs.look += SIMD2(Float(d.x) * s, Float(d.y) * s * (g.settings.invert ? 1 : -1))
            case .door: g.pull(SIMD2(Float(d.x / bounds.width), Float(d.y / bounds.height)), 1 / 60)
            case .spin: g.spin(SIMD2(Float(d.x / bounds.width), Float(d.y / bounds.height)))
            }
        }
    }
    private func pinch(_ g: Game) {
        let p = fingers.values.filter { $0.job == .look }.map(\.last)
        guard p.count >= 2 else { return }
        let d = hypot(p[0].x - p[1].x, p[0].y - p[1].y)
        if gap > 0 { g.zoomGoal = min(2.6, max(1, g.zoomGoal * Float(d / gap))) }
        gap = d
    }
    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) { finish(touches, tap: true) }
    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) { finish(touches, tap: false) }
    private func finish(_ touches: Set<UITouch>, tap: Bool) {
        guard let g = stage.game else { return }
        for t in touches {
            guard let f = fingers.removeValue(forKey: ObjectIdentifier(t)) else { continue }
            if f.job == .walk { stage.thumbs.walk = .zero; stick(.zero, .zero, false) }
            if f.job == .door { g.letGo() }
            gap = 0
            if tap, stage.act == .playing, f.moved < 12, t.timestamp - f.began < 0.45 { g.tap(at(t.location(in: self))) }
        }
        if fingers.values.filter({ $0.job == .look }).isEmpty, g.zoomGoal < 1.15 { g.zoomGoal = 1 }
    }
    private func stick(_ a: CGPoint, _ b: CGPoint, _ on: Bool) {
        CATransaction.begin()
        CATransaction.setDisableActions(on)
        if on { ring.position = a; knob.position = b }
        ring.opacity = on ? 1 : 0
        knob.opacity = on ? 1 : 0
        CATransaction.commit()
    }

    // A keyboard works too.
    override func pressesBegan(_ presses: Set<UIPress>, with event: UIPressesEvent?) {
        if let c = stage.city, presses.reduce(false, { c.hud.key($1.key?.keyCode, down: true) || $0 }) { return }
        for p in presses { if let k = p.key?.keyCode { held.insert(k) } }
        keys()
        guard let g = stage.game, stage.act == .playing, let k = presses.first?.key?.keyCode else { return }
        switch k {
        case .keyboardF: g.toggleTorch()
        case .keyboardP: if g.hud.phone { g.lowerPhone() } else { g.raisePhone() }
        case .keyboardE, .keyboardSpacebar: g.tap(SIMD2(0.5, 0.5))
        default: break
        }
    }
    override func pressesEnded(_ presses: Set<UIPress>, with event: UIPressesEvent?) {
        if let c = stage.city { for p in presses { c.hud.key(p.key?.keyCode, down: false) } }
        for p in presses { if let k = p.key?.keyCode { held.remove(k) } }
        keys()
    }
    override func pressesCancelled(_ presses: Set<UIPress>, with event: UIPressesEvent?) { held = []; keys() }
    private func keys() {
        func on(_ a: UIKeyboardHIDUsage, _ b: UIKeyboardHIDUsage) -> Float { held.contains(a) || held.contains(b) ? 1 : 0 }
        stage.thumbs.walk = SIMD2(on(.keyboardD, .keyboardRightArrow) - on(.keyboardA, .keyboardLeftArrow), on(.keyboardW, .keyboardUpArrow) - on(.keyboardS, .keyboardDownArrow))
    }
}

struct Lens3D: UIViewRepresentable {
    let stage: Stage
    func makeUIView(context: Context) -> LensView { LensView(stage) }
    func updateUIView(_ v: LensView, context: Context) {}
}
