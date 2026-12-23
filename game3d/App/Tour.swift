import Metal
import SwiftUI
import UIKit
import simd

/// "-tour FOLDER": the app walks through its own screens and photographs each one, picture and interface together. For checking without a hand on the glass.
@MainActor final class Tour {
    let stage: Stage
    var game: Game
    private let out: URL, device: MTLDevice, pictures: Screens
    private var n = 0
    private let window: UIWindow

    init(stage: Stage, game: Game, device: MTLDevice, folder: String) {
        (self.stage, self.game, self.device) = (stage, game, device)
        out = URL(fileURLWithPath: folder)
        pictures = Screens(device: device, store: game.store)
        try? FileManager.default.createDirectory(at: out, withIntermediateDirectories: true)
        let scene = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first
        window = scene.map { UIWindow(windowScene: $0) } ?? UIWindow()
        window.backgroundColor = .clear
        window.isOpaque = false
    }

    private func pass(_ seconds: Double) async {
        for k in 0..<Int(seconds * 30) { game.update(1 / 30, Thumbs()); if k % 30 == 0 { await Task.yield(); try? await Task.sleep(for: .milliseconds(15)) } }
    }
    private func ready() async { for _ in 0..<400 { game.update(1 / 30, Thumbs()); try? await Task.sleep(for: .milliseconds(25)); if !game.hud.loading, !game.busy, game.room != "" { break } }; await pass(2) }

    /// "-shape 678x466": every picture in that shape instead, upright ones on their side of it. For the iPhone Duo's two screens and whatever comes next.
    private static let shape: CGSize? = UserDefaults.standard.string(forKey: "shape").flatMap { let n = $0.split(separator: "x").compactMap { Double($0) }; return n.count == 2 ? CGSize(width: max(n[0], n[1]), height: min(n[0], n[1])) : nil }

    func photo<V: View>(_ name: String, _ view: V, _ asked: CGSize = CGSize(width: 852, height: 393)) async {
        let size = Self.shape.map { asked.width > asked.height ? $0 : CGSize(width: $0.height, height: $0.width) } ?? asked
        let k: CGFloat = 2, w = Int(size.width * k), h = Int(size.height * k)
        // After a jump the city stays dark until its blocks are in, and they come at their own pace, not at the tour's.
        for _ in 0..<400 { guard let c = stage.city, c.roam.black > 0.02 else { break }; c.update(1 / 30, Thumbs(), game.settings); try? await Task.sleep(for: .milliseconds(20)) }
        game.aspect = Float(size.width / size.height)
        if stage.city == nil { game.update(1 / 30, Thumbs()) }
        if stage.act != .city { pictures.refresh(game, CACurrentMediaTime()) }
        stage.city?.roam.aspect = game.aspect
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
        d.usage = [.renderTarget, .shaderRead, .shaderWrite]
        d.storageMode = .shared
        let r = game.renderer, t = device.makeTexture(descriptor: d)!
        for _ in 0..<2 {
            while r.slots.wait(timeout: .now()) != .success { try? await Task.sleep(for: .milliseconds(5)) }
            let c = r.queue.makeCommandBuffer()!
            stage.city?.roam.again()
            var e = Effort(); e.scale = 1
            r.draw(stage.city == nil ? game.shot() : stage.shot ?? game.shot(), effort: e, to: t, commands: c) { _ in }
            c.commit()
            await withCheckedContinuation { q in DispatchQueue.global().async { c.waitUntilCompleted(); q.resume() } }
        }
        var bytes = [UInt8](repeating: 0, count: w * h * 4)
        t.getBytes(&bytes, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
        let info = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue
        let room = CGContext(data: &bytes, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: info)!.makeImage()!

        let host = UIHostingController(rootView: view.preferredColorScheme(.dark))
        host.view.backgroundColor = .clear
        host.overrideUserInterfaceStyle = .dark
        window.frame = CGRect(origin: .zero, size: size)
        window.rootViewController = host
        window.isHidden = false
        host.view.frame = window.bounds
        window.layoutIfNeeded()
        try? await Task.sleep(for: .milliseconds(900))
        let f = UIGraphicsImageRendererFormat(); f.scale = k
        let image = UIGraphicsImageRenderer(size: size, format: f).image { _ in
            UIImage(cgImage: room).draw(in: CGRect(origin: .zero, size: size))
            host.view.drawHierarchy(in: host.view.bounds, afterScreenUpdates: true)
        }
        window.isHidden = true
        n += 1
        try? image.pngData()?.write(to: out.appendingPathComponent(String(format: "%02d-%@.png", n, name)))
    }

    /// "-cityTour FOLDER": the same for the open city.
    func runCity() async {
        if UserDefaults.standard.string(forKey: "beat") == "talk" { await runTalk(); return }
        stage.enterCity()
        for _ in 0..<600 where stage.city == nil { try? await Task.sleep(for: .milliseconds(50)) }
        guard let c = stage.city else { print("no city"); exit(1) }
        let tall = CGSize(width: 393, height: 852)
        func pass(_ s: Double, _ t: Thumbs = Thumbs()) async { for k in 0..<Int(s * 30) { c.update(1 / 30, t, game.settings); if k % 5 == 0 { try? await Task.sleep(for: .milliseconds(10)) } } }
        func screen() -> some View { CityScreen(stage: stage, game: game, city: c) }
        await pass(4)
        await photo("start", screen())
        await photo("start-tall", screen(), tall)
        c.roam.look(); await pass(1)
        await photo("own eyes", screen())
        c.roam.look()
        c.recover(); await pass(2)
        c.hud.guide.head(for: .named("marlow"), from: c.position, heading: c.heading)
        c.hud.drive.pose(steer: 0, throttle: 0.7)
        await pass(3)
        await photo("driving", screen())
        await photo("driving-tall", screen(), tall)
        c.roam.look(); await pass(1)
        await photo("seat", screen())
        await photo("seat-tall", screen(), tall)
        c.hud.drive.pose(steer: 0, throttle: 0)
        c.go(to: .named("marlow")!); await pass(5)
        await photo("arrived", screen())
        c.roam.look(); c.roam.look(); await pass(1)
        c.roam.getOut(); await pass(3)
        await photo("foot", screen())
        await photo("foot-tall", screen(), tall)
        c.roam.getIn(); await pass(3)
        await photo("back in", screen())
        await photo("map", CityMap(streets: c.streets, position: c.position, heading: c.heading, visited: c.visited, destination: .named("tv"), choose: { _ in }, travel: { _ in }, close: {}))
        await photo("map-tall", CityMap(streets: c.streets, position: c.position, heading: c.heading, visited: c.visited, destination: .named("tv"), choose: { _ in }, travel: { _ in }, close: {}), tall)
        await photo("pause", CityPause(stage: stage, game: game, city: c))
        print("memory", device.currentAllocatedSize / 1_000_000)
        // On foot to the theatre's doors, and through them.
        c.go(to: .named("marlow")!); await pass(4)
        c.roam.getOut(); await pass(3)
        for _ in 0..<900 where !c.roam.atTheMarlow {
            let p = c.roam.at, aim = p.y < -4.2 && p.x < 5.2 ? SIMD2<Float>(p.y < -6.4 && p.x < 4.4 ? 5.6 : 5.6, p.x > 4.6 ? -3.4 : p.y) : SIMD2<Float>(0, -2.2)     // round the car
            let g = aim - p, b = atan2(g.x, g.y) - c.roam.yaw
            var t = Thumbs(); t.look.x = simd_clamp(b - 2 * .pi * (b / (2 * .pi)).rounded(), -0.05, 0.05); t.walk = SIMD2(0, 0.7)
            c.update(1 / 30, t, game.settings)
        }
        await pass(0.5)
        print("at the doors:", c.roam.atTheMarlow, c.door, c.roam.at)
        await photo("doors", screen())
        stage.enterMarlow()
        await ready()
        print("inside:", stage.act, game.room, "city gone:", stage.city == nil, "memory", device.currentAllocatedSize / 1_000_000)
        await photo("story", Play(stage: stage, game: game, hud: game.hud, store: game.store))
        stage.enterCity()
        for _ in 0..<600 where stage.city == nil { try? await Task.sleep(for: .milliseconds(50)) }
        print("out again:", stage.act, stage.city != nil, "memory", device.currentAllocatedSize / 1_000_000)
        guard stage.city != nil else { exit(1) }
        for k in 0..<120 { stage.city!.update(1 / 30, Thumbs(), game.settings); if k % 5 == 0 { try? await Task.sleep(for: .milliseconds(10)) } }
        await photo("out again", CityScreen(stage: stage, game: game, city: stage.city!))
        stage.leaveCity()
        await ready()
        await photo("title again", Title(stage: stage, game: game, store: game.store))
        for n in 1...3 {
            stage.enterCity()
            for _ in 0..<600 where stage.city == nil { try? await Task.sleep(for: .milliseconds(50)) }
            for k in 0..<120 { stage.city!.update(1 / 30, Thumbs(), game.settings); if k % 5 == 0 { try? await Task.sleep(for: .milliseconds(10)) } }
            let there = device.currentAllocatedSize / 1_000_000
            stage.leaveCity()
            await ready(); try? await Task.sleep(for: .seconds(1))
            print("visit", n, "in the city", there, "at the title", device.currentAllocatedSize / 1_000_000)
        }
        print("memory after", device.currentAllocatedSize / 1_000_000)
        exit(0)
    }

    func run() async {
        let store = game.store, tall = CGSize(width: 393, height: 852)
        func play() -> some View { Play(stage: stage, game: game, hud: game.hud, store: store) }
        store.send(.reset)
        game.showTitle()
        await ready()
        await photo("title", Title(stage: stage, game: game, store: store))
        await photo("title-tall", Title(stage: stage, game: game, store: store), tall)
        await photo("intro", Intro(game: game, lines: store.story.intro) {})
        for i in 0..<3 { game.showOpening(i); await ready(); await pass(3); await photo("opening", EmptyView()) }
        store.send(.start)
        game.begin()
        await ready()
        await photo("kitchen", play())
        await photo("kitchen-tall", play(), tall)
        await pass(6)
        await photo("thought", play())
        game.touch(thing: "kitchen/phone")
        await pass(1.5)
        await photo("held", play())
        await pass(6)
        game.raisePhone()
        await pass(1)
        await photo("phone", play())
        await photo("phone-tall", play(), tall)
        game.lowerPhone()
        await photo("settings", SettingsView(stage: stage, game: game))
        await photo("pause", Pause(stage: stage, game: game, hud: game.hud, store: store))
        game.scene("confession")
        await photo("told", play())
        game.hud.lines = nil
        game.hud.calling = true
        await photo("call", play())
        await photo("call-tall", play(), tall)
        game.hud.calling = false
        game.scene("call")
        await photo("choice", play())
        game.choose(1)
        await pass(1)
        await photo("ending", play())
        for _ in 0..<3 { game.advance(); await pass(2) }
        await ready()
        await photo("film", play())
        game.advance(); await pass(3)
        await photo("dark", play())
        game.advance(); await pass(1)
        await photo("finished", play())
        exit(0)
    }
}
