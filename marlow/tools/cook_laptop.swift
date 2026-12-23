// The laptop on the sound desk in the lobby: its locked screen without the hour, and every minute of the
// evening, 11:00 to 11:59. After Slice/Laptop.swift; rooms.cpp puts the two together when the clock moves.
// swiftc tools/cook_laptop.swift && ./cook_laptop MATERIAL OUT
import AppKit

let w = 1600, h = 1024, material = UInt32(CommandLine.arguments[1])!
func paint(_ body: (CGContext) -> Void) -> [UInt8] {
    var data = [UInt8](repeating: 0, count: w * h * 4)
    data.withUnsafeMutableBytes { p in
        let c = CGContext(data: p.baseAddress, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        c.translateBy(x: 0, y: CGFloat(h)); c.scaleBy(x: 1, y: -1); c.setShouldSmoothFonts(false)
        NSGraphicsContext.current = NSGraphicsContext(cgContext: c, flipped: true); body(c)
    }
    return data
}
func rgb(_ r: CGFloat, _ g: CGFloat, _ b: CGFloat, _ a: CGFloat = 1) -> NSColor { NSColor(srgbRed: r, green: g, blue: b, alpha: a) }
let ink = rgb(0.91, 0.95, 1)
func round(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ r: CGFloat) -> NSBezierPath { NSBezierPath(roundedRect: CGRect(x: x, y: y, width: w, height: h), xRadius: r, yRadius: r) }
func words(_ s: String, _ y: CGFloat, _ size: CGFloat, _ weight: NSFont.Weight, _ k: CGFloat = 1, x: CGFloat = 800, left: Bool = false, color: NSColor = ink) {
    let a: [NSAttributedString.Key: Any] = [.font: NSFont.systemFont(ofSize: size, weight: weight), .foregroundColor: color.withAlphaComponent(k)], b = (s as NSString).size(withAttributes: a)
    (s as NSString).draw(at: CGPoint(x: left ? x : x - b.width / 2, y: y - b.height / 2), withAttributes: a)
}
// All but the ground, which rooms.cpp mixes itself.
let over = paint { c in
    words("100%", 54, 30, .regular, 0.85, x: 1418); ink.withAlphaComponent(0.85).setStroke(); ink.withAlphaComponent(0.85).setFill()
    let cell = round(1475, 40, 62, 28, 7); cell.lineWidth = 3; cell.stroke(); round(1480, 45, 52, 18, 3).fill(); c.fill(CGRect(x: 1541, y: 48, width: 5, height: 12))
    rgb(0.04, 0.07, 0.13, 0.85).setFill(); let note = round(332, 429, 938, 220, 30); note.fill(); ink.withAlphaComponent(0.16).setStroke(); note.lineWidth = 2; note.stroke()
    words("Please leave the lid open.", 503, 72, .medium); words("S.", 592, 68, .medium, 0.85)
    rgb(0.29, 0.36, 0.51).setFill(); NSBezierPath(ovalIn: CGRect(x: 754, y: 706, width: 92, height: 92)).fill(); words("SD", 752, 38, .semibold)
    words("Sound desk", 836, 38, .regular, 0.9)
    let field = round(610, 869, 380, 57, 28); rgb(0.04, 0.07, 0.13, 0.7).setFill(); field.fill(); ink.withAlphaComponent(0.35).setStroke(); field.lineWidth = 2; field.stroke()
    words("Password", 898, 30, .regular, 0.6, x: 638, left: true)
}
var out = Data()
func put(_ v: UInt32) { withUnsafeBytes(of: v.littleEndian) { out.append(contentsOf: $0) } }
out.append(contentsOf: Array("MLP1".utf8)); put(material); put(UInt32(w)); put(UInt32(h))
/// Runs of the same: how many (two bytes), then what.
func runs(_ d: [UInt8], _ step: Int) {
    var body = Data(), i = 0; let n = d.count / step
    while i < n { var j = i + 1; while j < n, j - i < 65535, (0..<step).allSatisfy({ d[j * step + $0] == d[i * step + $0] }) { j += 1 }
        body.append(UInt8((j - i) & 255)); body.append(UInt8((j - i) >> 8)); body.append(contentsOf: d[i * step..<(i + 1) * step]); i = j }
    put(UInt32(body.count)); out.append(body)
}
runs(over, 4)
let x0 = 400, y0 = 110, tw = 800, th = 260; put(UInt32(x0)); put(UInt32(y0)); put(UInt32(tw)); put(UInt32(th))
for m in 0..<60 {
    let p = paint { _ in words(String(format: "11:%02d", m), 240, 220, .light, color: .white) }
    var a = [UInt8](); a.reserveCapacity(tw * th); for y in y0..<y0 + th { for x in x0..<x0 + tw { a.append(p[(y * w + x) * 4 + 3]) } }
    precondition((0..<h).allSatisfy { y in (0..<w).allSatisfy { x in (y >= y0 && y < y0 + th && x >= x0 && x < x0 + tw) || p[(y * w + x) * 4 + 3] == 0 } }, "the hour does not fit")
    runs(a, 1)
}
let file = URL(fileURLWithPath: CommandLine.arguments[2]); try out.write(to: file, options: .atomic); print("\(file.lastPathComponent): the lobby's laptop, 60 minutes, \(out.count / 1024) KB")
