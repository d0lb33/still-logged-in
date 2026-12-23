import simd

/// Rain, by what it falls on. Asks the map in a ring round the listener what lies there and what hangs over it, and mixes one loop for each kind, each in the direction where most of it is.
/// At the story's rain it adds only what is near; in a downpour it is most of what one hears. With no rain it holds nothing.
final class Patter {
    private struct Kind { var level: Float = 0, goal: Float = 0, at = V3(), want = V3() }
    private static let names = ["stone", "water", "leaves", "canvas", "tin", "heavy", "running"]
    private var kinds = [Kind](repeating: Kind(), count: 7), looked: Float = 0, told: Float = 0
    /// For tests: what is heard now, by name.
    var heard: [String: Float] { Dictionary(uniqueKeysWithValues: zip(Self.names, kinds.map(\.level))) }

    func update(_ dt: Float, _ sound: SoundStage, ear: V3, weather w: Weather, ground: Ground, city: City, inside: Bool, window: Float) {
        looked -= dt
        if looked < 0 { looked = 0.25; look(ear, w.at(SIMD2(ear.x, ear.y)), ground, city, inside ? 0.16 + 0.5 * window : 1) }
        for i in kinds.indices {
            kinds[i].level += (kinds[i].goal - kinds[i].level) * min(1, dt * 1.6)
            kinds[i].at += (kinds[i].want - kinds[i].at) * min(1, dt * 2.5)
        }
        if mute { if !on.isEmpty { close(sound) }; return }
        told -= dt
        guard told < 0 else { return }
        told = 0.06
        for (i, k) in kinds.enumerated() {
            let id = "patter \(Self.names[i])"
            if k.level > 0.012 { sound.emit(id: id, sound: "rain_" + Self.names[i], at: ear + k.at, volume: k.level); sound.muffle(id: id, amount: inside ? 0.5 - 0.35 * window : 0) }
            else if k.goal < 0.012, on.contains(i) { sound.stop(id: id, fade: 0.6) }
            if k.level > 0.012 { on.insert(i) } else if k.goal < 0.012 { on.remove(i) }
        }
    }
    private var on = Set<Int>()
    /// LiveSound makes the rain itself and only wants to know what lies round the ear.
    var mute = false
    private(set) var lie: (stone: Float, water: Float, leaves: Float, tin: Float) = (1, 0, 0, 0), low = false

    private func look(_ e: V3, _ now: Weather.State, _ ground: Ground, _ city: City, _ through: Float) {
        var share = [Float](repeating: 0, count: 5), way = [V3](repeating: V3(), count: 5), open: Float = 0, all: Float = 0
        func ask(_ off: SIMD2<Float>, _ weight: Float) {
            let p = SIMD2(e.x, e.y) + off, g = ground.height(p), at = V3(p.x, p.y, g)
            all += weight
            var k: Int
            if city.sheltered(at + V3(0, 0, 1.6)) {
                if !city.sheltered(at + V3(0, 0, 5)) { k = 3 }                              // something low and thin: an awning, a stall, a porch
                else if !city.sheltered(at + V3(0, 0, 9)), simd_length(off) < 9 { k = 4 }    // a shed
                else { return }                                                             // a house: nobody hears its roof from the street
            } else {
                open += weight
                switch ground.surface(p) { case .water: k = 1; case .grass: k = 2; case .metal: k = 4; default: k = ground.leaves(p) > 0.25 ? 2 : 0 }
            }
            share[k] += weight; way[k] += V3(off.x, off.y, k == 3 || k == 4 ? 1.6 : -1.2) * weight
        }
        ask(.zero, 2.2)
        for (r, n, weight) in [(Float(2.5), 6, Float(1)), (6, 8, 0.55), (13, 8, 0.3)] {
            for i in 0..<n { let a = (Float(i) + r * 0.13) / Float(n) * 2 * .pi; ask(SIMD2(cos(a), sin(a)) * r, weight) }
        }
        let rain = now.rain, much = rain <= 0.02 ? 0 : 0.34 * min(1, rain) + 0.75 * max(0, rain - 1) + 0.10
        for k in 0..<5 {
            let s = share[k] / all
            kinds[k].goal = s < 0.01 ? 0 : min(1, sqrt(s) * much) * through * (rain < 0.1 ? rain * 10 : 1)
            if s > 0.01 { let d = way[k] / share[k]; kinds[k].want = d + V3(0, 0, 0.001) }
        }
        let air = open / all, bare = share[0] + share[1] + share[2] + share[4]
        lie = bare < 0.01 ? (1, 0, 0, 0) : (share[0] / bare, share[1] / bare, share[2] / bare, share[4] / bare)
        low = city.sheltered(e) && !city.sheltered(e + V3(0, 0, 3.4))
        kinds[5].goal = simd_smoothstep(1.05, 1.8, rain) * (0.25 + 0.75 * air) * through; kinds[5].want = V3(0, 0, 2)
        kinds[6].goal = simd_smoothstep(0.85, 1.45, now.pond) * (0.15 + 0.85 * air) * through * 0.9; kinds[6].want = kinds[0].want
    }

    func close(_ sound: SoundStage?) { for n in Self.names { sound?.stop(id: "patter \(n)") }; on = []; for i in kinds.indices { kinds[i].level = 0; kinds[i].goal = 0 } }
}
