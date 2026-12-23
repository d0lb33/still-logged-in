import Foundation

/// Tyres on a wet road, worked out while it plays. Faster is louder and brighter, never higher: a hiss that is played faster sounds like a tape.
final class Road {
    struct Aim { var speed: Float = 0, wet: Float = 1, slip: Float = 0, rough: Float = 1 }     // m/s; 0 to 1; 1 is the most grip there is; the grain of the road
    var aim = Aim()
    private var dice = Chance(90210)
    private var v: Float = 0, wet: Float = 0, slide: Float = 0
    private var tear = Two.band(3400, 0.45), air = Two.band(6200, 0.8), press = Two.band(1150, 0.7), drum = Two.band(170, 0.6), arch = Two.band(520, 0.8), rubber = Two.band(980, 5), tread: Float = 0
    private var patch: Float = 0, patchTo: Float = 0, patchT: Float = 0, long = Drift(0.7), flick: Float = 0, stutter: Float = 0
    private var gains = (Float(0), Float(0), Float(0), Float(0), Float(0), Float(0))

    func run(_ out: UnsafeMutablePointer<Float>, _ n: Int) {
        let sr: Float = 44100, chunk = Float(n) / sr, ease = 1 - exp(-chunk / 0.06)
        v += (abs(aim.speed) - v) * ease; wet += (aim.wet - wet) * ease
        let s = min(1, max(0, (aim.slip - 1.05) / 1.7)); slide += (s * min(1, v / 5) - slide) * ease
        guard v > 0.15 else { for i in 0..<n { out[i] = 0 }; gains = (0, 0, 0, 0, 0, 0); return }
        let u = v / (14 + 0.25 * v) * 1.25, swell = 1 + 0.16 * long.go(chunk, &dice)
        // Water: torn at walking pace, thrown at forty, one long sheet at seventy.
        let goal = (wet * 0.115 * pow(u, 1.35) * swell, wet * 0.052 * pow(u, 1.8) * swell, (0.05 + 0.10 * wet) * pow(u, 1.15) * swell, aim.rough * 0.10 * pow(u, 1.25), wet * 0.08 * pow(max(0, u - 0.25), 1.1), slide * (0.05 + 0.12 * (1 - wet)))
        let k = 1 / Float(n), from = gains
        let d = ((goal.0 - from.0) * k, (goal.1 - from.1) * k, (goal.2 - from.2) * k, (goal.3 - from.3) * k, (goal.4 - from.4) * k, (goal.5 - from.5) * k)
        gains = goal
        let patches = max(6, v * 7) / sr, together = 1 / (1 + v * 0.16), blocks = v / 0.034 / sr
        for i in 0..<n {
            patchT += patches
            if patchT >= 1 { patchT -= 1; patch = patchTo; let q = dice.unit(); patchTo = 0.35 + 1.5 * q * q }
            let broken = 1 + ((patch + (patchTo - patch) * patchT) - 0.85) * together * 1.25
            // Spray reaches the arch in gouts.
            if dice.unit() < 0.0009 * u { flick += dice.from(0.4, 1.4) }; flick *= 0.9975
            tread += blocks; if tread > 1 { tread -= 1 }
            let a = dice.both(), b = dice.both(), f = Float(i)
            let hum = 0.80 + 0.20 * sin(tread * 2 * .pi)
            var o = tear.run(a) * (from.0 + d.0 * f) * broken * (1 + 0.55 * slide) + air.run(b) * (from.1 + d.1 * f) * broken
            o += press.run(b) * (from.2 + d.2 * f) * hum * broken + drum.run(a) * (from.3 + d.3 * f) * 1.6
            o += arch.run(a + b) * (from.4 + d.4 * f) * (0.45 + min(2, flick))
            if slide > 0.01 {     // locked wheels: the rubber takes hold and lets go
                stutter += dice.from(0.5, 1.5) * 34 / sr; if stutter > 1 { stutter -= 1 }
                o += rubber.run(a) * (from.5 + d.5 * f) * (0.4 + 1.3 * (1 - stutter) * (1 - stutter)) * 2
            }
            out[i] = o
        }
    }
}
