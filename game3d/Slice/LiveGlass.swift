import SwiftUI
import simd

// The picture on a phone's glass. A page is drawn as a whole only when something on it is different; what moves by itself (the wave, the clock over it, the rings of a call) is drawn
// into its own small place on the picture that is already there. Drawing takes the main thread, so how often it happens follows what it costs.

// MARK: - What moves by itself

/// What such a part needs to know. Taken once, so that a page and its moving part always say the same.
struct LiveNow { var maya: Recording, t: Double, reach: Double, open: Bool, now: Double
    @MainActor init(_ s: Slice) { maya = s.maya; t = s.t; reach = s.reach; open = s.tapeOpen; now = s.now }
    var dots: Int { Int(now * 2.2) % 3 }
}
enum LivePart: Hashable {
    case clock(CGFloat), close, whole, rings, calling(CGFloat)

    private static func color(_ r: CGFloat, _ g: CGFloat, _ b: CGFloat, _ a: CGFloat = 1) -> CGColor { CGColor(srgbRed: r, green: g, blue: b, alpha: a) }
    private static let cream = color(0.937, 0.882, 0.776), amber = color(0.89, 0.659, 0.341), dim = color(0.66, 0.64, 0.68, 0.6), dim7 = color(0.66, 0.64, 0.68, 0.7), text = color(0.925, 0.918, 0.937), soft = color(0.725, 0.671, 0.651), shade = color(0, 0, 0, 0.35)
    @MainActor private static var bars: [Int: [CGFloat]] = [:]       // the loudest moment in each hair's breadth of all two hours: found once
    private static func words(_ s: String, _ f: UIFont, _ k: CGColor, _ c: CGContext, _ size: CGSize) {
        let l = CTLineCreateWithAttributedString(NSAttributedString(string: s, attributes: [.font: f, .foregroundColor: UIColor(cgColor: k)])), w = CTLineGetTypographicBounds(l, nil, nil, nil)
        c.textMatrix = CGAffineTransform(scaleX: 1, y: -1); c.textPosition = CGPoint(x: (size.width - w) / 2, y: (size.height - f.lineHeight) / 2 + f.ascender); CTLineDraw(l, c)
    }
    /// Into a context whose y runs down, from the part's own corner.
    @MainActor func draw(_ c: CGContext, _ s: CGSize, _ n: LiveNow) {
        switch self {
        case .clock(let z): Self.words(n.maya.clock(n.t), .monospacedSystemFont(ofSize: z, weight: .medium), Self.text, c, s)
        case .calling(let z): Self.words("calling" + String(repeating: ".", count: 1 + n.dots), .systemFont(ofSize: z, weight: .medium), z > 16 ? Self.text : Self.soft, c, s)
        case .close:
            let mid = s.width / 2, k = ReelWave.scale / 2, last = n.maya.wave.count - 1, a = max(0, Int((n.t - mid / ReelWave.scale) * 2)), b = min(last, max(0, Int((n.t + mid / ReelWave.scale) * 2) + 1))
            c.saveGState(); c.clip(to: CGRect(origin: .zero, size: s))
            if a <= b { for heard in [true, false] {
                let p = CGMutablePath()
                for i in a...b { let x = mid + (Double(i) - n.t * 2) * k; guard (x < mid) == heard else { continue }; let h = max(2, Double(n.maya.wave[i]) * s.height * 0.95); p.addRoundedRect(in: CGRect(x: x, y: (s.height - h) / 2, width: k - 1.2, height: h), cornerWidth: 1, cornerHeight: 1) }
                c.setFillColor(heard ? Self.cream : Self.dim); c.addPath(p); c.fillPath()
            } }
            c.setFillColor(Self.amber); c.fill(CGRect(x: mid - 1, y: 0, width: 2, height: s.height)); c.restoreGState()
        case .whole:
            let k = max(1, Int(s.width / 2)), per = Double(n.maya.wave.count) / Double(k), w = n.maya.wave
            let tall = Self.bars[k] ?? { let v = (0..<k).map { i in let a = Int(Double(i) * per); return CGFloat(w[a..<min(w.count, max(a + 1, Int(Double(i + 1) * per)))].max() ?? 0) }; Self.bars[k] = v; return v }()
            for heard in [true, false] {
                c.setFillColor(heard ? Self.cream : Self.dim7)
                c.fill(tall.indices.filter { (Double(Int(Double($0) * per)) / 2 < n.t) == heard }.map { i in let h = max(1.5, tall[i] * s.height); return CGRect(x: CGFloat(i) * 2, y: (s.height - h) / 2, width: 1.3, height: h) })
            }
            c.setFillColor(Self.amber); c.fill(CGRect(x: n.t / n.maya.length * s.width - 1, y: 0, width: 2, height: s.height))
            if n.open, n.reach < n.maya.length { let x = s.width * n.reach / n.maya.length; c.setFillColor(Self.shade); c.fill(CGRect(x: x, y: 0, width: s.width - x, height: s.height)) }
        case .rings:
            let beat = n.now.truncatingRemainder(dividingBy: 1.6) / 1.6
            for i in 0..<2 { let u = (beat + Double(i) * 0.5).truncatingRemainder(dividingBy: 1), d = 84 + 44 * u; c.setStrokeColor(CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 0.30 * (1 - u))); c.setLineWidth(1.6); c.strokeEllipse(in: CGRect(x: (s.width - d) / 2, y: (s.height - d) / 2, width: d, height: d)) }
        }
    }
}
struct LiveNote { var part: LivePart, bounds: Anchor<CGRect>, turned: Bool, layer = "" }
struct LiveNotes: PreferenceKey { static let defaultValue: [LiveNote] = []; static func reduce(value: inout [LiveNote], nextValue: () -> [LiveNote]) { value += nextValue() } }
struct LiveSpot: Equatable { var part: LivePart, rect: CGRect, turned: Bool }
private struct StandsKey: EnvironmentKey { static let defaultValue = false }
extension EnvironmentValues { var glassStands: Bool { get { self[StandsKey.self] } set { self[StandsKey.self] = newValue } } }       // only what stands still is wanted
/// The place of a moving part on its page. On a page at rest it stays empty and is filled afterwards; on one that slides it is drawn with the rest.
struct Live: View {
    let part: LivePart, now: LiveNow
    @Environment(\.glassStands) private var stands
    @Environment(\.glassLayer) private var layer
    init(_ p: LivePart, _ s: Slice) { part = p; now = LiveNow(s) }
    var body: some View {
        let part = part, now = now, stands = stands
        Canvas { g, s in if !stands { g.withCGContext { c in MainActor.assumeIsolated { part.draw(c, s, now) } } } }
            .anchorPreference(key: LiveNotes.self, value: .bounds) { [LiveNote(part: part, bounds: $0, turned: layer == "wide", layer: layer)] }.accessibilityHidden(true)
    }
}

// MARK: - The picture

@MainActor final class LiveGlass {
    /// What the picture should show now. page: a number for all that stands still on it; moving: one for what moves by itself, 0 for nothing.
    struct Want { var page = 0, moving = 0, often: Float = 15, free = false }          // free: a finger is on it, or something slides: then the cost does not hold it back
    /// A moving part's own place, and what lies under it.
    private struct Patch { var spot: LiveSpot, x: Int, y: Int, w: Int, h: Int, row: Int, under: [UInt8], buffers: [MTLBuffer] }
    private let r: Renderer, painter = ImageRenderer(content: AnyView(EmptyView()))
    private var buffers: [MTLBuffer] = [], next = 0, w = 0, h = 0, row = 0, page = 0, moving = 0, parts: [Patch] = [], turn = 0
    private var dear = 0.0, cheap = 0.0                                                // what the whole and what a part cost of late, in seconds
    private(set) var texture: MTLTexture?, mean = V3(0.3, 0.35, 0.45), cost = 0.0, times = 0, scale: CGFloat = 0, drawn: Float = -1
    /// Where the moving parts lie: the page says so while it is drawn.
    var spots: [LiveSpot] = []
    /// For the test: all of it or only a part, and the seconds it took: together, for laying out, for drawing; the scale.
    static var note: ((Bool, Double, Double, Double, CGFloat) -> Void)?
    init(_ r: Renderer) { self.r = r }

    /// Dots to a point of the glass.
    func want(_ k: CGFloat) { if k != scale { scale = k; w = Int(Handset.glass.width * k); h = Int(Handset.glass.height * k); row = (w * 4 + 255) / 256 * 256; buffers = []; texture = nil } }
    /// Nothing on it is older than what is wanted.
    func shows(_ a: Want) -> Bool { texture != nil && a.page == page && a.moving == moving }
    /// True when it was drawn.
    @discardableResult func refresh(_ now: Float, _ a: Want, _ n: LiveNow, _ view: () -> AnyView) -> Bool {
        let all = texture == nil || a.page != page, last = Double(now - drawn), often = 0.92 / Double(a.often)
        guard !shows(a), texture == nil || now < drawn || last > (a.free ? often : max(often, 10 * (all ? dear : cheap))) else { return false }
        let began = CACurrentMediaTime(); var laid = began, inked = began
        drawn = now; moving = a.moving
        if all { page = a.page; (laid, inked) = whole(view, still: a.moving != 0); patches(a.moving != 0) }
        if !parts.isEmpty { fill(n); if !all { inked = CACurrentMediaTime() } }
        let took = CACurrentMediaTime() - began
        if all { dear = dear == 0 ? took : dear * 0.7 + took * 0.3 } else { cheap = cheap == 0 ? took : cheap * 0.8 + took * 0.2 }
        Meter.event(all ? "phone page" : "phone part", since: began)
        cost += took; times += 1; Self.note?(all, took, laid - began, inked - laid, scale)
        return true
    }
    private static func paper(_ p: UnsafeMutableRawPointer, _ w: Int, _ h: Int, _ row: Int) -> CGContext? { CGContext(data: p, width: w, height: h, bitsPerComponent: 8, bytesPerRow: row, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue) }
    private func whole(_ view: () -> AnyView, still: Bool) -> (Double, Double) {
        if texture == nil {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm_srgb, width: w, height: h, mipmapped: true); d.usage = .shaderRead; d.storageMode = .private
            texture = r.device.makeTexture(descriptor: d); buffers = (0..<3).compactMap { _ in r.device.makeBuffer(length: row * h, options: .storageModeShared) }
        }
        Kept.scale = scale; next = (next + 1) % 3; let b = buffers[next]; var laid = 0.0
        painter.content = AnyView(view().environment(\.glassStands, still)); painter.proposedSize = .init(Handset.glass)
        guard let c = Self.paper(b.contents(), w, h, row) else { return (0, 0) }
        c.setFillColor(CGColor(red: 0, green: 0, blue: 0, alpha: 1)); c.fill(CGRect(x: 0, y: 0, width: w, height: h)); c.scaleBy(x: scale, y: scale)
        painter.render(rasterizationScale: scale) { _, draw in laid = CACurrentMediaTime(); draw(c) }
        let inked = CACurrentMediaTime()
        // its colour as a whole: what it throws on the hand
        let p = b.contents().assumingMemoryBound(to: UInt8.self); var s = V3(); var n: Float = 0
        for y in stride(from: h / 24, to: h, by: h / 12) { for x in stride(from: w / 12, to: w, by: w / 6) { let q = p + y * row + x * 4, v = V3(Float(q[2]), Float(q[1]), Float(q[0])) / 255; s += v * v; n += 1 } }
        mean = s / n + 0.02
        guard let t = texture, let q = r.queue.makeCommandBuffer(), let e = q.makeBlitCommandEncoder() else { return (laid, inked) }
        e.copy(from: b, sourceOffset: 0, sourceBytesPerRow: row, sourceBytesPerImage: row * h, sourceSize: MTLSize(width: w, height: h, depth: 1), to: t, destinationSlice: 0, destinationLevel: 0, destinationOrigin: MTLOrigin()); e.generateMipmaps(for: t); e.endEncoding(); q.commit()
        return (laid, inked)
    }
    /// The page is not a whole number of dots high, and it stands on its lower edge: this much of a dot is missing above.
    private static func cut(_ k: CGFloat, _ h: Int) -> CGFloat { Handset.glass.height * k - CGFloat(h) }
    /// Keeps what lies under each moving part, as the page was just drawn without them.
    private func patches(_ on: Bool) {
        guard on else { parts = []; return }
        let b = buffers[next].contents()
        let cut = Self.cut(scale, h)
        parts = spots.compactMap { s in
            let x = max(0, Int((s.rect.minX * scale).rounded(.down)) - 1), y = max(0, Int((s.rect.minY * scale - cut).rounded(.down)) - 1), u = min(w, Int((s.rect.maxX * scale).rounded(.up)) + 1), v = min(h, Int((s.rect.maxY * scale - cut).rounded(.up)) + 1)
            guard u > x, v > y else { return nil }
            let k = (u - x) * 4, line = (k + 255) / 256 * 256, old = parts.first { $0.spot == s && $0.w == u - x && $0.h == v - y }
            var under = [UInt8](repeating: 0, count: k * (v - y))
            under.withUnsafeMutableBytes { m in for j in 0..<(v - y) { memcpy(m.baseAddress! + j * k, b + (y + j) * row + x * 4, k) } }
            return Patch(spot: s, x: x, y: y, w: u - x, h: v - y, row: line, under: under, buffers: old?.buffers ?? (0..<4).compactMap { _ in r.device.makeBuffer(length: line * (v - y), options: .storageModeShared) })
        }
    }
    private func fill(_ n: LiveNow) {
        guard let t = texture, let q = r.queue.makeCommandBuffer(), let e = q.makeBlitCommandEncoder() else { return }
        turn = (turn + 1) % 4
        for p in parts where p.buffers.count == 4 {
            let b = p.buffers[turn], k = p.w * 4
            p.under.withUnsafeBytes { m in for j in 0..<p.h { memcpy(b.contents() + j * p.row, m.baseAddress! + j * k, k) } }
            if let c = Self.paper(b.contents(), p.w, p.h, p.row) {
                c.translateBy(x: 0, y: CGFloat(p.h)); c.scaleBy(x: scale, y: -scale); c.translateBy(x: -CGFloat(p.x) / scale, y: -(CGFloat(p.y) + Self.cut(scale, h)) / scale)          // points of the page, y down
                let z = p.spot.rect; var s = z.size
                if p.spot.turned { c.translateBy(x: z.maxX, y: z.minY); c.rotate(by: .pi / 2); s = CGSize(width: z.height, height: z.width) } else { c.translateBy(x: z.minX, y: z.minY) }
                p.spot.part.draw(c, s, n)
            }
            e.copy(from: b, sourceOffset: 0, sourceBytesPerRow: p.row, sourceBytesPerImage: p.row * p.h, sourceSize: MTLSize(width: p.w, height: p.h, depth: 1), to: t, destinationSlice: 0, destinationLevel: 0, destinationOrigin: MTLOrigin(x: p.x, y: p.y, z: 0))
        }
        e.generateMipmaps(for: t); e.endEncoding(); q.commit()
    }
    static var keep: String?
    /// For the test: the share of its dots that differ from the page drawn afresh and whole. It waits for the chip, so never in play.
    func wrong(_ view: () -> AnyView) -> Double {
        guard let t = texture, let have = r.device.makeBuffer(length: row * h, options: .storageModeShared), let q = r.queue.makeCommandBuffer(), let e = q.makeBlitCommandEncoder() else { return 0 }
        e.copy(from: t, sourceSlice: 0, sourceLevel: 0, sourceOrigin: MTLOrigin(), sourceSize: MTLSize(width: w, height: h, depth: 1), to: have, destinationOffset: 0, destinationBytesPerRow: row, destinationBytesPerImage: row * h); e.endEncoding(); q.commit(); q.waitUntilCompleted()
        var fresh = [UInt8](repeating: 0, count: row * h); let spot = spots
        fresh.withUnsafeMutableBytes { m in
            guard let c = Self.paper(m.baseAddress!, w, h, row) else { return }
            c.setFillColor(CGColor(red: 0, green: 0, blue: 0, alpha: 1)); c.fill(CGRect(x: 0, y: 0, width: w, height: h)); c.scaleBy(x: scale, y: scale)
            let p = ImageRenderer(content: view()); p.proposedSize = .init(Handset.glass); p.render(rasterizationScale: scale) { _, draw in draw(c) }
        }
        spots = spot
        let a = have.contents().assumingMemoryBound(to: UInt8.self); var n = 0
        for y in 0..<h { for x in 0..<w { let i = y * row + x * 4; if abs(Int(a[i]) - Int(fresh[i])) > 60 || abs(Int(a[i + 1]) - Int(fresh[i + 1])) > 60 || abs(Int(a[i + 2]) - Int(fresh[i + 2])) > 60 { n += 1 } } }
        if let f = Self.keep, Double(n) > 0.003 * Double(w * h) {                     // both, side by side, to see what it was
            Self.keep = nil
            for (k, m) in [("glass", have.contents()), ("fresh", UnsafeMutableRawPointer(mutating: fresh.withUnsafeBytes { $0.baseAddress! }))] { if let c = Self.paper(m, w, h, row), let i = c.makeImage() { try? UIImage(cgImage: i).pngData()?.write(to: URL(fileURLWithPath: f + "-" + k + ".png")) } }
        }
        return Double(n) / Double(w * h)
    }
}
