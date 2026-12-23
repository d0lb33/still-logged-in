import SwiftUI

/// A part of a phone's page that stands still while the page around it moves: drawn once at the size of the glass, dot for dot, then only laid down, shifted or faded.
/// Without it a page that slides draws its shadows and its wallpaper afresh each time, 20 ms on a Mac.
/// It is painted in `pieces`, one over the other, so that nobody has to wait for all of them in one picture: the view is given the number of the piece to show, or -1 for all.
struct KeptLayer<V: View>: View {
    /// All that its picture depends on, except the size of the dots.
    let key: String
    var pieces = 1
    @ViewBuilder let view: (Int) -> V
    var body: some View {
        if let i = Kept.image(key, pieces, view) {
            // It stands on the lower edge like the glass, whose height is no whole number of dots. A canvas was tried instead: it lay a whole dot too high.
            Image(decorative: i, scale: Kept.scale).interpolation(.none).frame(width: Handset.glass.width, height: Handset.glass.height, alignment: .bottomLeading)
        } else if Kept.stepping { Color.clear } else { view(-1) }
    }
}
extension View {
    /// Shown only when its piece is painted. It keeps its place either way.
    func piece(_ n: Int, of now: Int) -> some View { opacity(now < 0 || now == n ? 1 : 0) }
}
@MainActor enum Kept {
    /// Dots to a point of the glass that is being drawn: LiveGlass sets it before each page.
    static var scale: CGFloat = 0
    /// One piece only, and no picture: Handset is getting ready.
    static var stepping = false
    static let off = UserDefaults.standard.bool(forKey: "oldGlass")          // "-oldGlass YES": as it was, to compare
    private static var all: [(key: String, image: CGImage)] = [], begun: [(key: String, paper: CGContext, next: Int)] = [], skipped: Set<String> = []
    static func letGo() { all = []; begun = []; skipped = [] }
    static func has(_ key: String, _ s: CGFloat) -> Bool { let k = "\(key)@\(s)"; return skipped.contains(k) || all.contains { $0.key == k } }
    static func skip(_ key: String, _ s: CGFloat) { skipped.insert("\(key)@\(s)") }
    static func has(begun key: String, _ s: CGFloat) -> Bool { begun.contains { $0.key == "\(key)@\(s)" } }
    static func image(_ key: String, _ pieces: Int, _ view: (Int) -> some View) -> CGImage? {
        guard !off, scale > 0 else { return nil }
        let k = "\(key)@\(scale)"
        if let i = all.firstIndex(where: { $0.key == k }) { if stepping { return nil }; let hit = all.remove(at: i); all.append(hit); return hit.image }
        let g = Handset.glass, w = Int((g.width * scale).rounded(.up)), h = Int((g.height * scale).rounded(.up))
        var job: (key: String, paper: CGContext, next: Int)
        if let i = begun.firstIndex(where: { $0.key == k }) { job = begun.remove(at: i) } else {
            guard let c = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue) else { return nil }
            c.scaleBy(x: scale, y: scale); job = (k, c, 0)
        }
        while job.next < pieces {
            let p = ImageRenderer(content: view(job.next).frame(width: g.width, height: g.height).foregroundStyle(Ink.text).environment(\.colorScheme, .dark).environment(\.dynamicTypeSize, .large)); p.proposedSize = .init(g); p.render(rasterizationScale: scale) { _, draw in draw(job.paper) }
            job.next += 1
            if stepping, job.next < pieces { begun.append(job); if begun.count > 3 { begun.removeFirst() }; return nil }
        }
        guard let i = job.paper.makeImage() else { return nil }
        all.append((k, i)); if all.count > 7 { all.removeFirst() }          // both phones, and one more; 2.5 MB each on the largest phone
        return stepping ? nil : i
    }
}
