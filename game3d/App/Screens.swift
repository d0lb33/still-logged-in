import Metal
import MetalKit
import SwiftUI
import UIKit

/// What is showing on the glass of things in the rooms: the old phone, the lobby television, Sam's laptop, the cinema screen.
@MainActor final class Screens {
    private let device: MTLDevice, loader: MTKTextureLoader, store: CaseStore
    private var next = 0.0, last = "", tried = Set<String>()

    init(device: MTLDevice, store: CaseStore) {
        self.device = device
        self.store = store
        loader = MTKTextureLoader(device: device)
    }

    private func texture(_ i: CGImage) -> MTLTexture? { try? loader.newTexture(cgImage: i, options: [.SRGB: true, .generateMipmaps: true, .textureUsage: MTLTextureUsage.shaderRead.rawValue]) }

    func refresh(_ g: Game, _ now: Double) {
        let t = Float(now.truncatingRemainder(dividingBy: 1000))
        // A television in a dark room is never steady.
        g.renderer.glare["tv"] = 2.6 + 0.35 * sin(t * 7.1) * sin(t * 2.3) + 0.2 * sin(t * 23)
        g.renderer.glare["phone"] = 2.2
        g.renderer.glare["stream"] = 2.4
        g.renderer.glare["film"] = 2.6 * (0.86 + 0.14 * sin(t * 47) * sin(t * 13.7)) * (sin(t * 1.9) > 0.985 ? 0.4 : 1)
        guard now > next else { return }
        next = now + 1.5
        let r = g.renderer
        if r.pictures["tv"] == nil, let i = ImageRenderer(content: Broadcast()).cgImage { r.pictures["tv"] = texture(i) }
        if r.pictures["stream"] == nil, let i = ImageRenderer(content: Replay()).cgImage { r.pictures["stream"] = texture(i) }
        // Anything else a story wants shown comes as a picture in its own pack.
        for name in Set(g.loaded.values.flatMap { $0.paints.compactMap(\.dynamic) }) where r.pictures[name] == nil && !tried.contains(name) {
            tried.insert(name)
            let url = g.renderer.shelf.folder.appendingPathComponent("pictures/\(name).jpg")
            if FileManager.default.fileExists(atPath: url.path) { r.pictures[name] = try? loader.newTexture(URL: url, options: [.SRGB: true, .generateMipmaps: true]) }
        }
        let state = "\(store.phoneClock) \(store.unread.count) \(store.solved)"
        if state != last, !g.hud.phone { last = state; if let i = PhoneMini.glass(store) { r.pictures["phone"] = texture(i) } }
    }
}

private struct Broadcast: View {
    var body: some View {
        ZStack(alignment: .bottomLeading) {
            Fill(name: "marquee", side: 900)
            VStack(alignment: .leading, spacing: 4) {
                Text("LIVE").font(.system(size: 20, weight: .bold)).padding(.horizontal, 10).padding(.vertical, 3).background(Color(red: 0.62, green: 0.08, blue: 0.07))
                Text("The Marlow, eighteen years on").font(.system(size: 32, weight: .semibold))
                Text("Harbor Television").font(.system(size: 22)).opacity(0.75)
            }
            .foregroundStyle(.white).padding(22).frame(maxWidth: .infinity, alignment: .leading).background(.black.opacity(0.6))
        }
        .frame(width: 640, height: 480).clipped()
    }
}
private struct Replay: View {
    var body: some View {
        ZStack {
            Color(red: 0.06, green: 0.06, blue: 0.07)
            VStack(spacing: 14) {
                Rectangle().fill(RadialGradient(colors: [Color(white: 0.85), Color(white: 0.35)], center: .center, startRadius: 20, endRadius: 300)).frame(width: 600, height: 300)
                HStack { Text("One last bow").font(.system(size: 26, weight: .semibold)); Spacer(); Text("Stream ended").font(.system(size: 22)).opacity(0.6) }.frame(width: 600)
            }.foregroundStyle(.white)
        }
        .frame(width: 800, height: 500)
    }
}
