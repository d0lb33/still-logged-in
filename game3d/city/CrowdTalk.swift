import Foundation
import simd

/// Who of the people in the street says what, and when they have had enough. One voice at a time; words until there is a recording.
/// Nothing in here knows about the picture: Crowd tells it what happened and to whom.
final class CrowdTalk {
    struct Said: Equatable { let id: String, walker: Int, who: String, text: String, from: Float, to: Float, voiced: Bool }
    /// Being said now: for the subtitles.
    private(set) var now: Said?
    /// Plays the recording of this name and gives its length; nil if there is none yet, and then the line is only shown.
    var clip: ((String) -> Double?)?
    /// Somebody of the story is speaking, or waits for an answer: strangers keep quiet, and break off.
    var taken = false { didSet { if taken { now = nil } } }
    /// For tests and films.
    var onSay: ((Said) -> Void)?
    enum Answer { case says, looks, leaves, nothing }                    // looks: they heard, and have nothing to say

    private struct Mood { var asked = 0, last: Float = -999, gone = false, bumped: Float = -999 }
    private var moods: [Int: Mood] = [:], recent: [Int: [String]] = [:], told: [Int: Set<String>] = [:], calm: Float = -999, dice = Dice(90210)
    private static let lines = Dictionary(grouping: CrowdLines.all) { $0.who }
    static let names = ["Old woman", "Man", "Man in a hood", "Woman", "Old man", "Woman in a hood", "Young woman", "Woman", "Man with an umbrella", "Young man"]
    static let going: Set<String> = ["crowd.p01.a", "crowd.p01.c", "crowd.p06.a"]                      // said in passing, without stopping
    static let patience: Float = 90                                      // after so long without a word they have forgotten it

    func step(_ t: Float) { if let n = now, t >= n.to { now = nil } }
    func stop() { now = nil }

    /// How far the mouth of this one is open, 0...1: a little more than four syllables a second, shut at commas and at the end. For Jules.Pose.mouth, once acting has made it.
    func open(_ walker: Int, _ t: Float) -> Float {
        guard let n = now, n.walker == walker, t > n.from, t < n.to - 0.35 else { return 0 }
        let k = (t - n.from) / max(0.1, n.to - 0.35 - n.from), c = Array(n.text.utf8), i = min(c.count - 1, Int(k * Float(c.count)))
        if [44, 46, 63, 33].contains(c[i]) || i > 0 && [44, 46, 63, 33].contains(c[i - 1]) { return 0 }                // , . ? !
        return (0.35 + 0.35 * sin(t * 3.1 + Float(walker))) * (0.5 - 0.5 * cos(t * 27))
    }

    /// Touched, while they are on the way, at a stop or under a roof: `place` says which.
    func touched(_ walker: Int, place: CrowdLines.Cause, _ t: Float) -> Answer {
        if taken || now != nil { return now?.walker == walker ? .nothing : .looks }
        var m = mood(walker, t); if m.gone { return .nothing }
        m.asked += 1; m.last = t
        let cause: CrowdLines.Cause = m.asked == 1 ? place : m.asked < 4 ? .again : .leave
        m.gone = cause == .leave; moods[walker] = m
        return say(walker, cause, t) ? (m.gone ? .leaves : .says) : (m.gone ? .leaves : .looks)
    }
    /// Walked into by the player. It counts double.
    func bumped(_ walker: Int, _ t: Float) -> Answer {
        var m = mood(walker, t); guard t - m.bumped > 3 else { return .nothing }
        m.bumped = t; if m.gone { moods[walker] = m; return .nothing }
        m.asked += 2; m.last = t
        let enough = m.asked > 5; m.gone = enough; moods[walker] = m
        if taken || now != nil && now!.walker != walker { return enough ? .leaves : .looks }
        now = nil                                                        // a knock breaks off what they were saying
        return say(walker, enough ? .leave : .bump, t) ? (enough ? .leaves : .says) : (enough ? .leaves : .looks)
    }
    /// A downpour, a crash, a car too close: one of them says something, not all, and not again and again.
    func event(_ walker: Int, _ cause: CrowdLines.Cause, _ t: Float) -> Bool {
        guard !taken, now == nil, t - calm > 9 else { return false }
        guard say(walker, cause, t) else { return false }
        calm = t; return true
    }
    func forget(all but: Set<Int>) { if moods.count > 120 { moods = moods.filter { but.contains($0.key) } } }

    private func mood(_ w: Int, _ t: Float) -> Mood { let m = moods[w] ?? Mood(); return t - m.last > Self.patience ? Mood() : m }
    /// One person never says a line twice as long as the game runs; they nod instead. Another with the same face: not what that face said last, and rather something new.
    private func say(_ walker: Int, _ cause: CrowdLines.Cause, _ t: Float) -> Bool {
        let who = walker % 10, all = (Self.lines[who] ?? []).filter { $0.cause == cause && told[walker]?.contains($0.id) != true }, r = recent[who] ?? []
        var some = all.filter { !r.contains($0.id) }; if some.isEmpty { some = all.filter { $0.id != r.last } }
        guard !some.isEmpty else { return false }
        let l = some[min(some.count - 1, Int(dice.roll() * Float(some.count)))], long = clip?(l.id)
        recent[who] = Array((r + [l.id]).suffix(6)); told[walker, default: []].insert(l.id)
        now = Said(id: l.id, walker: walker, who: Self.names[who], text: l.text, from: t, to: t + Float(long ?? CrowdLines.seconds(l.text)), voiced: long != nil)
        onSay?(now!); return true
    }
}

extension Crowd {
    static let arm: Float = 3.2                                          // from how far somebody can be spoken to
    /// Whom a touch means: ray from the eye, as long as 1.
    func whom(_ eye: SIMD3<Float>, _ ray: SIMD3<Float>) -> Int? {
        var best: (Int, Float)?
        for w in traffic.walkers {
            let flat = P2(w.at.x - eye.x, w.at.y - eye.y), far = simd_length(flat), level = max(0.05, simd_length(P2(ray.x, ray.y))), along = simd_dot(flat, P2(ray.x, ray.y)) / level
            guard far < Self.arm, along > 0.2 else { continue }
            let side = abs(flat.x * ray.y - flat.y * ray.x) / level, z = eye.z + ray.z * along / level - w.at.z
            if side < 0.36, z > -0.1, z < 1.95, best == nil || along < best!.1 { best = (w.id, along) }
        }
        return best?.0
    }
}
