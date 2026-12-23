import Foundation
import simd

/// Jules's own right hand on the doors of a building: a step up to it, the hand on the plate, the bar or the knob, and it stays there while the door goes.
/// The door itself moves as it always has (World.swing); the hand holds on to where it is. Without hands in memory, or with something in them, doors open as they did.
@MainActor final class DoorHand {
    private enum Part { case near, reach, turn, hold, away }
    private struct Grip { var clip: String, along: Float, high: Float, off: Float }        // metres in from the free edge, above the sill, out from the middle of the leaf
    private unowned let game: Game
    private var leaf: Leaf?, grip = Grip(clip: "", along: 0, high: 0, off: 0), part = Part.near, t: Float = 0, times = 0, act: (() -> Void)?, gave = false, before: (pitch: Float, low: Float)?, side: Float = 1
    /// A finger is still on the door: the hand stays until it is lifted.
    var held = false
    var busy: Bool { leaf != nil }
    init(_ g: Game) { game = g }

    private var pace: Float { min(1.5, 1 + 0.08 * Float(times)) }
    private var hands: HandModel? { game.renderer.hands }

    /// What there is to take hold of (blender/craft.py, deco.py, rooms/alley.py). pushes: it swings away from Jules.
    private static func grip(_ l: Leaf, pushes: Bool, outside: Bool) -> Grip {
        switch l.info.sound {
        case "door.swing": return pushes ? Grip(clip: "door_push", along: 0.085, high: 1.25, off: 0.032) : Grip(clip: "handle_pull", along: 0.012, high: 1.16, off: 0.020)
        case "door.front": return outside ? Grip(clip: "door_push", along: 0.068, high: 1.16, off: 0.116) : Grip(clip: "handle_pull", along: 0.22, high: 1.02, off: 0.076)
        case "door.fire": return pushes ? Grip(clip: "door_push", along: 0.16, high: 1.05, off: 0.10) : Grip(clip: "handle_pull", along: 0.085, high: 0.99, off: 0.080)
        default: return Grip(clip: "handle_pull", along: 0.068, high: 1.07, off: 0.060)
        }
    }
    /// Where the hand goes: x to Jules's right along the door, y into it, z up.
    private func place(_ l: Leaf) -> float4x4 {
        let (a, b) = l.line, d = simd_normalize(b - a), n = V3(-d.y, d.x, 0) * side, y = -n, z = V3(0, 0, 1), p = b - d * grip.along + n * grip.off + z * grip.high
        return float4x4(V4(simd_cross(y, z), 0), V4(y, 0), V4(z, 0), V4(p, 1))
    }
    private static func turns(_ l: Leaf) -> V3 { let (a, b) = l.line, d = b - a; return V3(-d.y, d.x, 0) * (l.info.open < 0 ? -1 : 1) }          // which way the edge goes when it opens

    /// then: what the door does once the hand has it. False: no hand for it, do it now.
    func take(_ l: Leaf, dragging: Bool = false, then: @escaping () -> Void) -> Bool {
        guard leaf == nil, l.isDoor, let h = hands, h.playing == nil else { return false }
        let (a, b) = l.line, d = simd_normalize(b - a), who = game.at - a; side = simd_dot(V3(-d.y, d.x, 0), who) < 0 ? -1 : 1
        let opens = l.amount < 0.5, away = simd_dot(Self.turns(l), who) < 0
        grip = Self.grip(l, pushes: away == opens, outside: game.at.y < l.info.hinge.y)
        let p = place(l).columns.3.xyz, far = simd_length(V3(p.x - game.at.x, p.y - game.at.y, 0)), to = atan2(p.x - game.at.x, p.y - game.at.y)
        guard far > 0.12, far < 2.0, abs(Game.wrap(to - game.yaw)) < 1.2 else { return false }
        (leaf, act, gave, t, held) = (l, then, false, 0, dragging); part = dragging || far < 0.72 ? .reach : .near
        if !dragging { before = (game.pitch, 0); game.face(p + V3(0, 0, 0.18), over: 0.35) }
        times += 1; return true
    }

    /// Once a picture, before the doors move.
    func step(_ dt: Float) {
        guard let l = leaf else { return }
        guard let h = hands, part == .near || part == .reach && t == 0 || h.playing == grip.clip else { give(); end(stop: false); return }          // the hand has something else to do
        t += dt * pace
        let m = place(l), p = m.columns.3.xyz, far = simd_length(V3(p.x - game.at.x, p.y - game.at.y, 0)), pull = grip.clip == "handle_pull"
        h.moves = { _ in m }
        switch part {
        case .near:
            let d = V3(p.x - game.at.x, p.y - game.at.y, 0), k = min(dt * 2.6, max(0, far - 0.58)); game.nudge(to: d / max(far, 0.01) * k)
            if far < 0.66 || t > 0.6 { if far > 0.95 { give(); end(stop: true) } else { part = .reach; t = 0 } }
        case .reach:
            h.scrub(grip.clip, min(1, t / 0.27) * 34)
            if t > 0.27 { part = pull ? .turn : .hold; t = 0; if !pull { give() } }
        case .turn:                                                    // the knob, or taking the weight
            h.scrub(grip.clip, 44 + min(1, t / 0.13) * 30); if t > 0.13 { part = .hold; t = 0; give() }
        case .hold:
            h.scrub(grip.clip, pull ? 80 : 46)
            if held { if far > 0.95 { held = false }; break }
            if l.goal == nil, l.amount < 0.02 {                        // it does not give: twice against it
                game.pose(l.place, l.info.name, 0.010 * abs(sin(t * 16)), held: t < 0.36); if t > 0.36 { part = .away; t = 0 }
            } else if t > 0.42 || far > 0.86 || far < 0.24 { part = .away; t = 0 }
        case .away:
            let from: Float = pull ? 122 : 106, to: Float = pull ? 156 : 138; h.scrub(grip.clip, from + (to - from) * min(1, t / 0.30))
            if t > 0.30 { end(stop: true) }
        }
    }
    private func give() { guard !gave else { return }; gave = true; act?(); act = nil }
    private func end(stop: Bool) {
        if let l = leaf, l.held, !held { l.held = false }
        if let h = hands { h.moves = nil; if stop { h.stop() } }
        if let b = before, game.turningDone { game.level(b.pitch) }
        (leaf, act, before, held) = (nil, nil, nil, false)
    }
    /// Somewhere else, or the game is put away: nothing is left hanging in the air.
    func drop() { if leaf != nil { give(); held = false; end(stop: hands?.playing == grip.clip) } }
}
