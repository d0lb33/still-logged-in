import Foundation
import simd

extension Roam {
    /// A short touch in the street, on foot: the telephone in its kiosk, or a cat. p: 0 to 1 across the picture, and down. True when something took it.
    @discardableResult func tap(_ p: SIMD2<Float>) -> Bool {
        guard way == .walking, let life else { return false }
        let s = shot(), l = Renderer.lens(s, aspect: aspect), d = simd_normalize(l.fwd + l.right * ((p.x * 2 - 1) / l.scale.x) + l.up * ((1 - p.y * 2) / l.scale.y))
        // From over the shoulder a hand still reaches no further than from the body.
        let from = shoulder ? s.eye + d * max(0, simd_dot(SIMD3(at.x, at.y, ground.height(at) + 1.6) - s.eye, d)) : s.eye, calls = life.phone?.busy == true
        guard life.touch(from: from, way: d) else { return false }
        if shoulder, !calls, life.phone?.busy == true { look() }          // one telephones through one's own eyes
        return true
    }
}
extension Slice {
    /// The night is over and kept as such. Before that no telephone in the street rings by itself.
    static var over: Bool { (try? Data(contentsOf: file)).flatMap { try? JSONDecoder().decode(Saved.self, from: $0) }?.beat == .after }
}
