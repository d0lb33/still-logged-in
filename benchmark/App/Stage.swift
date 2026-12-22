import Metal
import QuartzCore
import SwiftUI
import UIKit
import simd

/// Runs the scene: one tick per frame, one review per second.
@MainActor
final class Stage: NSObject, ObservableObject {
    @Published var ready = false
    @Published var failure: String?
    @Published var stats = ""
    @Published var away = false
    @Published var touched = false
    @Published var testing = false
    @Published var left = 0
    @Published var report: String?
    @AppStorage("quality") var quality = Governor.Mode.auto { didSet { governor.mode = quality } }
    @AppStorage("rain") var rain = 1.0
    @AppStorage("sound") var soundOn = true { didSet { sound.on = soundOn } }
    @AppStorage("stats") var showStats = true
    @AppStorage("lastReport") var lastReport = ""

    let layer = CAMetalLayer()
    let walker = Walker(), lights = Lights(), governor = Governor()
    private let sound = Sound()
    private var renderer: Renderer?
    private var link: CADisplayLink?
    private var time: Float = 0, last = 0.0, reviewed = 0.0, touches: [SIMD4<Float>] = []
    private var test: HeatTest?, testStart = 0.0
    var size = CGSize.zero                         // points

    override init() {
        super.init()
        layer.pixelFormat = .bgra8Unorm
        layer.framebufferOnly = false
        layer.isOpaque = true
        layer.colorspace = CGColorSpace(name: CGColorSpace.sRGB)
        layer.maximumDrawableCount = 3
        governor.mode = quality
        sound.on = soundOn
        walker.stepped = { [weak self] in
            guard let self else { return }
            sound.footstep()
            let s = walker.shot
            ripple(SIMD2(s.eye.x + sin(s.yaw) * 1.6, s.eye.y + cos(s.yaw) * 1.6), 0.45)
        }
        lights.struck = { [weak self] _ in self?.sound.flick() }
        let calm = { [weak self] in
            self?.walker.calm = UIAccessibility.isReduceMotionEnabled
            self?.lights.calm = UIAccessibility.isReduceMotionEnabled
        }
        calm()
        NotificationCenter.default.addObserver(forName: UIAccessibility.reduceMotionStatusDidChangeNotification, object: nil, queue: .main) { _ in MainActor.assumeIsolated { calm() } }
        UIDevice.current.isBatteryMonitoringEnabled = true
        load()
    }

    private func load() {
        guard let device = MTLCreateSystemDefaultDevice(), device.supportsFamily(.apple6) else {
            failure = "This scene needs an iPhone 11 or newer."
            return
        }
        layer.device = device
        Task.detached(priority: .userInitiated) {
            do {
                let library = try device.makeLibrary(URL: Bundle.main.url(forResource: "scene", withExtension: "metallib")!)
                let r = try Renderer(device: device, library: library, assets: Bundle.main.resourceURL!.appendingPathComponent("Assets"), output: .bgra8Unorm)
                await MainActor.run {
                    self.renderer = r
                    self.lights.opening(at: self.time)
                    withAnimation(.easeOut(duration: 1.2)) { self.ready = true }
                }
            } catch {
                await MainActor.run { self.failure = "The scene could not be loaded. \(error.localizedDescription)" }
            }
        }
    }

    // MARK: running

    func run(_ on: Bool) {
        if on, link == nil {
            last = 0
            governor.forget()
            let l = CADisplayLink(target: self, selector: #selector(tick))
            l.add(to: .main, forMode: .common)
            link = l
            sound.start()
        } else if !on {
            link?.invalidate()
            link = nil
            sound.stop()
            if testing { endTest(finished: false) }
        }
    }

    @objc private func tick(_ l: CADisplayLink) {
        let fps = Float(governor.effort.fps)
        if l.preferredFrameRateRange.preferred != fps { l.preferredFrameRateRange = CAFrameRateRange(minimum: fps, maximum: fps, preferred: fps) }
        guard let renderer, layer.drawableSize.width > 1 else { return }
        let now = l.timestamp, dt = last == 0 ? 0 : Float(min(0.1, now - last))
        last = now
        time += dt
        walker.step(dt, time: time)
        if testing { walker.tour(Float(now - testStart)) }
        lights.step(time)
        if now - reviewed >= 1 { reviewed = now; review(now) }

        // If the chip is still busy with three pictures, let this one go rather than pile up.
        guard renderer.slots.wait(timeout: .now()) == .success else { return }
        guard let drawable = layer.nextDrawable(), let c = renderer.queue.makeCommandBuffer() else { renderer.slots.signal(); return }
        walker.show(time: time, light: lights.level, rain: Float(testing ? 1 : rain), touches: touches)
        renderer.draw(walker.shot, effort: governor.effort, to: drawable.texture, commands: c) { [governor] b in
            governor.finished((b.gpuEndTime - b.gpuStartTime) * 1000)
        }
        c.present(drawable)
        c.commit()
        governor.tick(now)
    }

    private func review(_ now: Double) {
        governor.review()
        touches.removeAll { time - $0.z > 3 }
        let s = walker.shot
        sound.mix(neon: lights.level.y, rain: Float(testing ? 1 : rain), near: min(1, 9 / simd_distance(s.eye, SIMD3(0, -3.5, 5))))
        let home = Walker.home, gone = simd_distance(s.eye, home.eye) > 0.6 || abs(s.yaw - home.yaw) > 0.15 || abs(s.tilt - home.tilt) > 0.1 || s.zoom > 1.1
        if gone != away { away = gone }
        if showStats || testing {
            stats = String(format: "%.0f fps   %.1f ms   %d%%   %@", governor.rate, governor.gpu, Int((governor.effort.scale * 100).rounded()), governor.heat.word)
        }
        if testing {
            let t = now - testStart
            left = max(0, Int(HeatTest.length - t))
            if t > 1.5 { test?.samples.append(.init(t: t, fps: governor.rate, gpu: governor.gpu, tier: governor.tier, heat: governor.heat, hitches: governor.hitches, battery: UIDevice.current.batteryLevel)) }
            if [.charging, .full].contains(UIDevice.current.batteryState) { test?.plugged = true }
            if t >= HeatTest.length { endTest(finished: true) }
        }
    }

    // MARK: touch

    private func perPoint() -> SIMD2<Float> {
        let w = Float(size.width), h = Float(size.height), f = Renderer.lens(walker.shot, aspect: w / h)
        return SIMD2(-2 / (w * f.x), 2 / (h * f.y))
    }
    func drag(_ d: CGPoint) { guard !testing else { return }; noticed(); walker.look(by: SIMD2(Float(d.x), Float(d.y)) * perPoint()) }
    func let_go(_ v: CGPoint) { guard !testing else { return }; walker.release(at: SIMD2(Float(v.x), Float(v.y)) * perPoint()) }
    func pinch(_ k: CGFloat) { guard !testing else { return }; noticed(); walker.pinch(Float(k)) }
    func tap(_ p: CGPoint) {
        guard !testing, size.width > 0 else { return }
        noticed()
        switch walker.hit(SIMD2(Float(p.x), Float(p.y)), in: SIMD2(Float(size.width), Float(size.height))) {
        case .sign: switchNeon()
        case .canopy: switchHouse()
        case .road(let q):
            ripple(q, 1)
            walker.walk(to: q)
        case .nothing: break
        }
    }
    func switchNeon() { lights.toggleNeon(time); feel() }
    func switchHouse() { lights.toggleHouse(time); sound.flick(); feel() }
    func home() { walker.goHome() }
    private func feel() { UIImpactFeedbackGenerator(style: .rigid).impactOccurred() }
    private func ripple(_ p: SIMD2<Float>, _ k: Float) { touches.append(SIMD4(p.x, p.y, time, k)); if touches.count > 8 { touches.removeFirst() } }
    private func noticed() { if !touched { withAnimation(.easeOut(duration: 0.6)) { touched = true } } }

    // MARK: heat test

    func startTest() {
        guard renderer != nil else { return }
        noticed()
        if !lights.neonOn { lights.toggleNeon(time) }
        if !lights.houseOn { lights.toggleHouse(time) }
        governor.mode = quality
        governor.forget()
        test = HeatTest(mode: quality, pixels: layer.drawableSize, brightness: UIScreen.main.brightness)
        testStart = last
        left = Int(HeatTest.length)
        testing = true
        UIApplication.shared.isIdleTimerDisabled = true
    }
    func endTest(finished: Bool) {
        guard testing else { return }
        testing = false
        UIApplication.shared.isIdleTimerDisabled = false
        walker.goHome()
        if let r = test?.report(finished: finished) { lastReport = r; report = r }
        test = nil
    }
}
