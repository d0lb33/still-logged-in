import Foundation
import simd

/// Where the player stands and looks. Everything eases, so a flick coasts and a tap strolls.
final class Walker {
    /// The approved view. A wide screen looks a little lower, so the puddle stays in the picture.
    private(set) static var home = Shot()
    func frame(aspect: Float) {
        var h = Shot()
        if aspect > 1 { h.tilt = 0.09 }
        let resting = goal == nil && recall == nil && simd_distance(shot.eye, Self.home.eye) < 0.1 && abs(shot.yaw - Self.home.yaw) < 0.01 && abs(shot.tilt - Self.home.tilt) < 0.01
        Self.home = h
        if resting { shot.tilt = h.tilt }
    }
    private(set) var shot = Walker.home
    var calm = false                                   // Reduce Motion
    private var spin = SIMD2<Float>()                  // coasting look
    private var goal: SIMD2<Float>?
    private var from = SIMD2<Float>(), walked: Float = 0, stride: Float = 1
    private var bob: Float = 0
    private var held = false
    private var recall: (Shot, Float)?
    var stepped: (() -> Void)?

    /// The part of the road that has scenery all round it.
    static func inside(_ p: SIMD2<Float>) -> SIMD2<Float> { simd_clamp(p, SIMD2(-8.6, -20.5), SIMD2(5.4, -7.2)) }

    func look(by d: SIMD2<Float>) { held = true; recall = nil; turn(d) }
    func release(at v: SIMD2<Float>) { held = false; spin = calm ? .zero : v }
    func show(time: Float, light: SIMD4<Float>, rain: Float, touches: [SIMD4<Float>]) { shot.time = time; shot.light = light; shot.rain = rain; shot.touches = touches }
    func pinch(_ k: Float) { shot.zoom = min(2.6, max(1, shot.zoom * k)) }

    private func turn(_ d: SIMD2<Float>) {
        // Free to look round, but never at the empty side of the street.
        let middle = atan2(-shot.eye.x * 0.6 + 0.6, -shot.eye.y)
        shot.yaw = min(middle + 0.95, max(middle - 0.95, shot.yaw + d.x))
        shot.tilt = min(0.62, max(-0.22, shot.tilt + d.y))
    }

    func walk(to p: SIMD2<Float>) {
        recall = nil
        from = SIMD2(shot.eye.x, shot.eye.y)
        let g = Self.inside(p)
        stride = max(0.6, simd_distance(from, g) / 1.75)
        goal = g
        walked = 0
        if calm { shot.eye.x = g.x; shot.eye.y = g.y; goal = nil }
    }

    func goHome() { recall = (shot, 0); goal = nil; spin = .zero }

    func step(_ dt: Float, time: Float) {
        if !held {
            turn(spin * dt)
            spin *= exp(-dt * 4.5)
        }
        if let (start, t) = recall {
            let u = min(1, t + dt / (calm ? 0.01 : 2.2)), k = u * u * (3 - 2 * u), h = Self.home
            shot.eye = simd_mix(start.eye, h.eye, SIMD3(repeating: k))
            shot.yaw += (h.yaw - start.yaw) * k - (shot.yaw - start.yaw)
            shot.tilt = start.tilt + (h.tilt - start.tilt) * k
            shot.zoom = start.zoom + (h.zoom - start.zoom) * k
            recall = u < 1 ? (start, u) : nil
        }
        if let g = goal {
            walked = min(1, walked + dt / stride)
            let k = walked * walked * (3 - 2 * walked), p = simd_mix(from, g, SIMD2(repeating: k))
            let speed = 6 * walked * (1 - walked) / stride * simd_distance(from, g)
            let before = bob
            bob += speed * dt * 4.4
            if floor(before / .pi) != floor(bob / .pi) { stepped?() }
            shot.eye.x = p.x
            shot.eye.y = p.y
            turn(.zero)
            if walked >= 1 { goal = nil }
        }
        let breath: Float = calm ? 0 : 0.006 * sin(time * 1.1) + 0.003 * sin(time * 2.3 + 1)
        shot.eye.z = Self.home.eye.z + breath + (calm ? 0 : 0.016 * abs(sin(bob)))
    }

    /// The heat test's own route, the same every time so runs can be compared.
    func tour(_ t: Float) {
        let a = t * 2 * .pi / 60
        shot.eye = SIMD3(-1.8 + 5.4 * sin(a), -13.6 - 5.2 * cos(a * 2), Self.home.eye.z)
        shot.yaw = atan2(-shot.eye.x + 1.5 * sin(a * 1.5), -3 - shot.eye.y)
        shot.tilt = 0.17 + 0.07 * sin(a * 3)
        shot.zoom = 1
    }

    // MARK: touching the world

    enum Target { case sign, canopy, road(SIMD2<Float>), nothing }

    func hit(_ point: SIMD2<Float>, in size: SIMD2<Float>) -> Target {
        let f = Renderer.lens(shot, aspect: size.x / size.y)
        let n = SIMD2(point.x / size.x * 2 - 1, 1 - point.y / size.y * 2)
        let ray = SIMD3(sin(shot.yaw), cos(shot.yaw), 0) + SIMD3(cos(shot.yaw), -sin(shot.yaw), 0) * (n.x / f.x) + SIMD3(0, 0, n.y / f.y + shot.tilt)
        if ray.y > 0.01 {
            let p = shot.eye + ray * ((-3.7 - shot.eye.y) / ray.y)
            if abs(p.x) < 4.6, p.z > 5.65, p.z < 7.5 { return .sign }
            if abs(p.x) < 5.2, p.z > 3.65, p.z <= 5.65 { return .canopy }
            if ray.z > 0.001 {   // the bulbs, seen from below
                let q = shot.eye + ray * ((3.7 - shot.eye.z) / ray.z)
                if abs(q.x) < 5, q.y > -3.7, q.y < 0.2 { return .canopy }
            }
        }
        if ray.z < -0.01 {
            let p = shot.eye + ray * (-shot.eye.z / ray.z)
            return .road(SIMD2(p.x, p.y))
        }
        return .nothing
    }
}

/// The three light layers and how they come on: bulbs warm up, old neon has to be persuaded.
final class Lights {
    private(set) var neonOn = true, houseOn = true
    private var neonAt: Float = -100, houseAt: Float = -100
    private(set) var level = SIMD4<Float>(1, 1, 1, 1)
    var calm = false
    var struck: ((Bool) -> Void)?
    private var wasLit = false

    func opening(at t: Float) {
        houseOn = true; houseAt = t + 0.9
        neonOn = true; neonAt = t + 2.1
        level = SIMD4(1, 0, 0, 0)
    }
    func toggleNeon(_ t: Float) { neonOn.toggle(); neonAt = t; wasLit = false }
    func toggleHouse(_ t: Float) { houseOn.toggle(); houseAt = t }

    func step(_ t: Float) {
        let h = t - houseAt
        let warm = houseOn ? (h < 0 ? 0 : 1 - exp(-h * 5.5)) : exp(-max(0, h) * 7)
        let n = t - neonAt
        var trim: Float = neonOn ? 0 : max(0, 1 - n * 18), name = trim
        if neonOn && n >= 0 {
            if calm { trim = min(1, n / 0.6); name = trim } else {
                trim = Self.strike(n, [(0.00, 0.07), (0.19, 0.24), (0.42, 99)])
                name = Self.strike(n, [(0.55, 0.60), (0.78, 0.88), (0.97, 1.01), (1.30, 99)])
            }
            let buzz = calm ? 1 : 1 + 0.018 * sin(t * 61) + 0.012 * sin(t * 97)
            trim *= buzz
            // Now and then the name forgets itself for a moment.
            let slip = fmod(t, 23)
            name *= buzz * (!calm && n > 3 && ((slip > 17.1 && slip < 17.16) || (slip > 17.28 && slip < 17.40)) ? 0.15 : 1)
        }
        let lit = trim > 0.5
        if lit != wasLit { struck?(lit); wasLit = lit }
        // The light on the walls comes from both sets of tubes.
        level = SIMD4(1, 0.55 * trim + 0.45 * name, warm, name)
    }

    private static func strike(_ t: Float, _ on: [(Float, Float)]) -> Float {
        for (a, b) in on where t >= a && t < b { return b > 90 ? 0.72 + 0.28 * (1 - exp(-(t - a) * 2.5)) : 0.6 }
        return 0.015
    }
}
