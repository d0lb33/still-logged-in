import simd

/// The weather of the story: an aim for each scene, and how long it may take. The engine finds the way there from wherever it is, so five minutes or thirty give the same arc. WEATHER.md
extension Slice {
    struct Sky { var aim: Weather.State, within: Float, breath: Float = 0.6, rumbles: [Float] = [] }          // rumbles: far thunder, so many seconds into the scene
    static let skies: [Beat: Sky] = [
        .car: Sky(aim: .init(), within: 60, breath: 0.45),
        .marlow: Sky(aim: .init(rain: 1.1), within: 40, breath: 0.5, rumbles: [70, 210]),
        .booth: Sky(aim: .init(rain: 1.15, wind: 1.6), within: 40, breath: 0.5, rumbles: [100]),
        .street: Sky(aim: .init(rain: 1.25, drop: 1.2, wind: 3.4, veer: 0.1), within: 25),
        .drive: Sky(aim: .init(rain: 1.3, drop: 1.35, fog: 0.08, wind: 5.5, veer: 0.2, storm: 0.5), within: 45, breath: 0.8),
        .lookout: Sky(aim: .init(rain: 0.55, drop: 0.8, fog: 0.05, wind: 2.4), within: 40, rumbles: [60]),
        .after: Sky(aim: .init(rain: 0.3, drop: 0.5, fog: 0.1, wind: 1), within: 50, breath: 0.5)]

    /// What the weather has to know of the story from one picture to the next.
    final class SkyWatch { weak var of: Weather?; var beat: Beat?, into: Float = 0, told = 0, found = 0, wait: Float = 0, since: Float = 0, shown: Float = 0; init() {} }

    /// Every picture, from update(). Nothing flashes or thunders over a voice, a recording or a call, nor in the seconds after something has been found.
    func weather(_ dt: Float, _ w: Weather, _ l: Lightning?, _ k: SkyWatch) {
        let voice = speech != nil || playing || incoming || line != .idle || small != nil
        w.speech = voice || exchanging
        k.since = voice ? 0 : k.since + dt; k.shown = choices ? k.shown + dt : 0
        w.waiting = exchanging && !voice && k.since > 3 && k.shown > 1            // he has asked and waits, and the answers have been there for a while: far lightning may show, without thunder
        if voice { w.hush(1.5) }                                             // and a breath after the last word
        let found = s.heard.count + s.done.count
        if found != k.found { k.found = found; w.hush(8) }
        guard let sky = Self.skies[s.beat] else { return }
        if let r = roam, !r.own {                                              // the story is over: once more its own weather, and then it goes its way
            if k.beat != nil, k.beat != .after, r.sky == nil { w.aim(sky.aim, within: sky.within, breath: sky.breath) }
            k.beat = .after; return
        }
        if k.beat != s.beat || k.of !== w {
            if k.of !== w { w.set(sky.aim) }                                    // a new game, one taken up again, or a city just opened
            k.of = w
            w.aim(sky.aim, within: sky.within, breath: sky.breath)
            k.beat = s.beat; k.into = 0; k.told = 0
        }
        k.into += dt
        k.wait = w.quiet ? .random(in: 2...9) : k.wait - dt                     // far thunder that was held back does not answer the last word either
        if k.told < sky.rumbles.count, k.into > sky.rumbles[k.told], k.wait <= 0, l?.rumble(far: .random(in: 5000...8000)) != false { k.told += 1 }
    }
}
