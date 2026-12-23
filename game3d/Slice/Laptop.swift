import UIKit
import MetalKit

/// The laptop on the sound desk in the lobby. It is locked, and its clock is the story's: the one on the phones.
@MainActor enum Laptop {
    private static var told = "", made: MTLTexture?, spot: (ObjectIdentifier, Int)?
    private static weak var room: Room?
    static func shows(_ time: String, _ r: Room, _ to: Renderer) {
        guard time != told || room !== r else { return }
        guard let i = place(r, to) else { room = r; told = time; return }
        if time != told || made == nil { told = time; made = paint(time).cgImage.flatMap { try? MTKTextureLoader(device: to.device).newTexture(cgImage: $0, options: [.SRGB: true, .generateMipmaps: true, .textureUsage: MTLTextureUsage.shaderRead.rawValue]) } }
        room = r; if let made { r.paints[i].color = made }
    }
    private static func place(_ r: Room, _ to: Renderer) -> Int? {
        if let s = spot, s.0 == ObjectIdentifier(r), room === r { return s.1 }
        guard let t = try? to.shelf.texture("materials/lobby_laptop-c.ktx"), let i = r.paints.firstIndex(where: { $0.color === t }) else { return nil }
        spot = (ObjectIdentifier(r), i); return i
    }
    /// The same picture as art/lobby_laptop.png, with the hour of now.
    private static func paint(_ time: String) -> UIImage {
        let z = CGSize(width: 1600, height: 1024), f = UIGraphicsImageRendererFormat(); f.scale = 1; f.opaque = true
        return UIGraphicsImageRenderer(size: z, format: f).image { c in
            UIColor(red: 0.050, green: 0.078, blue: 0.145, alpha: 1).setFill(); c.fill(CGRect(origin: .zero, size: z))
            for (x, y, r) in [(240.0, 330.0, 720.0), (1450, 620, 700)] {
                let g = CGGradient(colorsSpace: nil, colors: [UIColor(red: 0.13, green: 0.23, blue: 0.40, alpha: 1).cgColor, UIColor(red: 0.13, green: 0.23, blue: 0.40, alpha: 0).cgColor] as CFArray, locations: [0, 1])!
                c.cgContext.drawRadialGradient(g, startCenter: CGPoint(x: x, y: y), startRadius: 0, endCenter: CGPoint(x: x, y: y), endRadius: r, options: [])
            }
            let ink = UIColor(red: 0.91, green: 0.95, blue: 1, alpha: 1)
            func words(_ s: String, _ y: CGFloat, _ size: CGFloat, _ w: UIFont.Weight, _ k: CGFloat = 1, x: CGFloat = 800, left: Bool = false) {
                let a: [NSAttributedString.Key: Any] = [.font: UIFont.systemFont(ofSize: size, weight: w), .foregroundColor: ink.withAlphaComponent(k)], b = (s as NSString).size(withAttributes: a)
                (s as NSString).draw(at: CGPoint(x: left ? x : x - b.width / 2, y: y - b.height / 2), withAttributes: a)
            }
            words("100%", 54, 30, .regular, 0.85, x: 1418); ink.withAlphaComponent(0.85).setStroke(); ink.withAlphaComponent(0.85).setFill()
            let cell = UIBezierPath(roundedRect: CGRect(x: 1475, y: 40, width: 62, height: 28), cornerRadius: 7); cell.lineWidth = 3; cell.stroke(); UIBezierPath(roundedRect: CGRect(x: 1480, y: 45, width: 52, height: 18), cornerRadius: 3).fill(); c.fill(CGRect(x: 1541, y: 48, width: 5, height: 12))
            words(time, 240, 220, .light)
            UIColor(red: 0.04, green: 0.07, blue: 0.13, alpha: 0.85).setFill(); let note = UIBezierPath(roundedRect: CGRect(x: 332, y: 429, width: 938, height: 220), cornerRadius: 30); note.fill(); ink.withAlphaComponent(0.16).setStroke(); note.lineWidth = 2; note.stroke()
            words("Please leave the lid open.", 503, 72, .medium); words("S.", 592, 68, .medium, 0.85)
            UIColor(red: 0.29, green: 0.36, blue: 0.51, alpha: 1).setFill(); UIBezierPath(ovalIn: CGRect(x: 754, y: 706, width: 92, height: 92)).fill(); words("SD", 752, 38, .semibold)
            words("Sound desk", 836, 38, .regular, 0.9)
            let field = UIBezierPath(roundedRect: CGRect(x: 610, y: 869, width: 380, height: 57), cornerRadius: 28); UIColor(red: 0.04, green: 0.07, blue: 0.13, alpha: 0.7).setFill(); field.fill(); ink.withAlphaComponent(0.35).setStroke(); field.lineWidth = 2; field.stroke()
            words("Password", 898, 30, .regular, 0.6, x: 638, left: true)
        }
    }
}
