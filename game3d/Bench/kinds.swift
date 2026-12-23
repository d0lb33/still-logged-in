import Foundation
import simd
// Every kind of car in the traffic against a wall and against the player's: how deep, how fast afterwards, how long a tick takes.   Bench/kinds.sh
final class Wall: Ground {
    var reach: Float { 6 }
    func height(_ p: SIMD2<Float>) -> Float { 0 }
    func normal(_ p: SIMD2<Float>) -> SIMD3<Float> { SIMD3(0, 0, 1) }
    func surface(_ p: SIMD2<Float>) -> Surface { .tar }
    func clear(_ p: SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>) { (max(0, min(6, p.y)), SIMD2(0, 1)) }
}
final class Open: Ground {
    var reach: Float { 6 }
    func height(_ p: SIMD2<Float>) -> Float { 0 }
    func normal(_ p: SIMD2<Float>) -> SIMD3<Float> { SIMD3(0, 0, 1) }
    func surface(_ p: SIMD2<Float>) -> Surface { .tar }
    func clear(_ p: SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>) { (6, SIMD2(0, 1)) }
}
@main struct Kinds {
    static func main() throws {
        let shapes = Bones.Shape.traffic(try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))
        let wall = Wall(), open = Open()
        let q = simd_quatf(angle: 0, axis: SIMD3(0, 0, 1))
        func depth(_ c: Crush, _ front: Bool) -> Float { let r = front ? 0 : c.bones.shape.rows.count - 1, nx = c.bones.columns; return (0..<nx).map { i in let k = (r * 3 + 1) * nx + i; return abs(c.rest[k].y - c.bones.at[k].y) }.max()! }
        func cabin(_ c: Crush) -> Float { c.bones.core.map { let i = Int($0); return simd_distance(SIMD3(c.rest[i].x, c.rest[i].y, c.rest[i].z), c.bones.at[i]) }.max()! }
        for (k, s) in shapes.sorted(by: { $0.key < $1.key }) {
            let t0 = CFAbsoluteTimeGetCurrent(), b = Bones(s, rate: Bones.rate), t1 = CFAbsoluteTimeGetCurrent()
            print(k, b.at.count, "joints", b.beams.count, "bars", String(format: "made in %.1f ms", (t1 - t0) * 1000))
            for mph in [15, 30, 60] as [Float] {
                let v = mph * 0.447, w = Smash(), c = Crush(b); w.cars = [c]
                c.stand(at: SIMD3(0, s.middle.y - s.rows[0] + 0.05, s.middle.z), q, velocity: SIMD3(0, -v, 0), turning: .zero); c.wake()
                var n = 0, long = 0.0
                while c.awake, n < 1200 { let a = CFAbsoluteTimeGetCurrent(); w.tick(1 / 240, on: wall); long += CFAbsoluteTimeGetCurrent() - a; n += 1 }
                // the player's car into the side, the back and the nose of it, standing
                var out = ""
                for (way, name) in [(Float.pi / 2, "side"), (Float.pi, "nose"), (Float(0), "back")] {
                    let w = Smash(), me = Crush(.halden), c = Crush(b), turn = simd_quatf(angle: way, axis: SIMD3(0, 0, 1)); w.cars = [me, c]
                    let half = name == "side" ? s.half.max()! : name == "nose" ? -s.rows[0] : s.rows.last!, mid = turn.act(s.middle * SIMD3(1, 1, 0))
                    me.stand(at: SIMD3(0, half + 2.7, 0.53), q, velocity: SIMD3(0, -v, 0), turning: .zero); c.stand(at: SIMD3(mid.x + (name == "side" ? 0.3 : 0.2), mid.y, s.middle.z), turn, velocity: .zero, turning: .zero)
                    var n = 0, most: Float = 0, long = 0.0
                    while n < 900 {
                        if !me.awake { me.stand(at: me.place + me.velocity / 240, q, velocity: me.velocity, turning: me.turning) }
                        let a = CFAbsoluteTimeGetCurrent(); w.tick(1 / 240, on: open); long = max(long, CFAbsoluteTimeGetCurrent() - a); n += 1; most = max(most, simd_length(c.velocity))
                        if n > 60, !me.awake, !c.awake { break }
                    }
                    out += String(format: "  %@ mine %.2f its cabin %.2f v %.1f/%.1f %@", name, depth(me, true), cabin(c), simd_length(me.velocity), simd_length(c.velocity), c.fine && me.fine && !c.awake ? "" : "BAD")
                }
                print(String(format: "  %2.0f mph wall: %.2f m, cabin %.2f, back at %.1f, %.0f g, asleep after %.2f s, %.3f ms a tick;", mph, depth(c, true), cabin(c), c.velocity.y, c.peak / 9.81, Float(n) / 240, long / Double(n) * 1000), out)
            }
        }
    }
}
