import Foundation
import MediaAccessibility
import Metal
import simd

/// Lightning: the whole city lit for an instant from one side, with the shadows of what stands there, a branching bolt out over the sea, and thunder as late as it is far.
/// Never more than three flashes in any one second, for anybody. With "Reduce flashes" a single soft swell instead, and no bolt to be seen.
final class Lightning {
    static let map = Means.size == .large ? 2048 : 1536, reach: Float = 80                                    // metres to each side of the eye
    /// Fewer flashes: the player's setting, or the phone's own.
    private(set) var reduce = Lightning.fewer
    private var held: Float = 4
    /// While `forbidden`: far, silent lightning may show all the same. Set each picture, like `forbidden`.
    var distant = false
    /// What the player chose; until then what the phone says, asked anew before every flash.
    static var fewer: Bool { UserDefaults.standard.object(forKey: "reduceFlashes") as? Bool ?? MADimFlashingLightsEnabled() }
    /// For trying it out.
    var tried: Bool?
    /// The story may keep the sky quiet: while somebody says something that matters. A flash already begun ends as it would.
    var forbidden = false
    /// Toward the flash, and how far it is, metres. On the main thread.
    var onFlash: [(SIMD2<Float>, Float) -> Void] = []
    /// At the moment of the flash, when its thunder will follow: the place it struck, metres, the way there, how loud 0...1, seconds until it is heard. To make the sound ready; it is played at onThunder, which does not come if somebody has begun to speak. Not called for silent lightning.
    var onComing: [(_ at: V3, _ far: Float, _ way: SIMD2<Float>, _ loud: Float, _ after: Float) -> Void] = []
    /// How loud, 0 to 1, how far, metres, and toward it. When the sound gets here, not before.
    var onThunder: [(Float, Float, SIMD2<Float>) -> Void] = []

    private let device: MTLDevice, line: MTLRenderPipelineState, lineMirror: MTLRenderPipelineState
    /// The shadows of the flash; between flashes those of the moon.
    let shade: Shade
    /// Off on a warm phone: flashes are not drawn, but their thunder comes all the same; and the shadows of the moon go over a second and a half. They come back the same way.
    var wanted = true
    /// A small phone: the flash has no picture of its own shadows, which would hold 16 MB, and neither has the moon.
    private let plain = Means.size == .small
    private var fade: Float = 0
    private var ofMoon = false, moonAt = V3(repeating: 1e6), moonly = 0
    static let moon = simd_normalize(V3(-0.42, 0.60, 0.68))                     // MOON in Air.h
    private struct Flash { var silent = false; var way = SIMD2<Float>(), far: Float = 0, light = V3(), power: Float = 0, strokes: [(at: Float, big: Float)] = [], bolt = false, begins: Float = 0, aimed = false, bare = false, asked: Float = -1 }
    private var flash: Flash?, sounds: [(at: Float, loud: Float, far: Float, way: SIMD2<Float>)] = [], recent: [Float] = [], next: Float = -1, idle: Float = 0, time: Float = 0
    private var bolt: MTLBuffer?, bits = 0
    private var dice = SystemRandomNumberGenerator()
    private var shut: Float = 0
    private(set) var now: Float = 0                                              // how bright, for the sound of it and for others

    init?(device: MTLDevice, library: MTLLibrary) {
        self.device = device
        shade = Shade(device: device, side: Self.map, reach: Self.reach)
        func state(_ n: Int) -> MTLRenderPipelineState? {
            let d = MTLRenderPipelineDescriptor()
            d.vertexFunction = library.makeFunction(name: "boltVertex"); d.fragmentFunction = library.makeFunction(name: "boltFragment")
            d.rasterSampleCount = n; d.depthAttachmentPixelFormat = .depth32Float
            let a = d.colorAttachments[0]!
            (a.pixelFormat, a.isBlendingEnabled, a.sourceRGBBlendFactor, a.destinationRGBBlendFactor) = (.rg11b10Float, true, .one, .one)
            return try? device.makeRenderPipelineState(descriptor: d)
        }
        guard let a = state(4), let b = state(2) else { return nil }
        (line, lineMirror) = (a, b)
    }
    var bytes: Int { shade.bytes }
    /// Something of a flash is being drawn, its shadows or its light.
    var busy: Bool { flash != nil }

    /// One flash, as soon as the city has been drawn for it: in a tenth of a second. The story calls this; the storm does by itself. False: not now.
    /// way: toward it, seen from above. far: metres. bolt: whether it is seen to strike, far enough out.
    @discardableResult func strike(way: SIMD2<Float>? = nil, far: Float? = nil, bolt: Bool = true) -> Bool {
        guard flash == nil, !forbidden || distant else { return false }
        reduce = tried ?? Self.fewer
        let silent = forbidden, far = silent ? .random(in: 3300...8000, using: &dice) : far ?? exp(.random(in: log(500)...log(7000), using: &dice)), a = Float.random(in: -0.35...1.75, using: &dice)          // the sea lies east and south
        let way = simd_normalize(way ?? SIMD2(cos(-a), sin(-a)))
        var f = Flash()
        (f.way, f.far) = (way, far)
        let high = max(0.30, min(1.05, atan(900 / far) + 0.12))                     // it lights the clouds over it: never quite from the horizon
        f.light = simd_normalize(V3(way.x * cos(high), way.y * cos(high), sin(high)))
        f.power = 2.4 * pow(min(1, 900 / far), 0.85)
        f.silent = silent
        f.bolt = bolt && !reduce && far > 700
        if reduce { f.strokes = [(0, 1)]; f.power *= 0.22 } else {
            let n = Int.random(in: 1...3, using: &dice); var t: Float = 0
            for k in 0..<n { f.strokes.append((t, k == 0 ? 1 : .random(in: 0.35...0.85, using: &dice))); t += .random(in: 0.07...0.26, using: &dice) }
        }
        flash = f
        return true
    }

    /// Thunder alone, from a flash nobody saw. far: metres. It is heard at once, or not at all while the sky has to be quiet.
    @discardableResult func rumble(far: Float, way: SIMD2<Float> = SIMD2(0.8, -0.6)) -> Bool {
        guard !forbidden else { return false }
        for q in onThunder { q(pow(min(1, 600 / far), 0.7), far, way) }
        return true
    }

    /// Each picture, before its numbers are made.
    func step(_ t: Float, eye: V3, weather w: Weather, frame f: inout Frame) {
        // a storm that is still out at sea is seen from here: small, low, and where it is
        var storm = w.now.storm, off: (way: SIMD2<Float>, far: Float)?
        if let q = w.front, q.air.storm > storm { let s = -w.age(SIMD2(eye.x, eye.y)) * q.speed; if s > 200 { storm = max(storm, q.air.storm * 0.75); off = (-q.way, s + 400) } }
        let gap = t - time; time = t
        if gap < 0 || gap > 1 { flash = nil; sounds = []; next = -1; now = 0 }
        for s in sounds where t >= s.at && !forbidden { for q in onThunder { q(s.loud, s.far, s.way) } }
        sounds.removeAll { t >= $0.at }
        // the storm by itself: often when it is over us, seldom before
        if storm > 0.02, wanted, !plain { shade.ready(); idle = 0 }
        if storm > 0.05 {
            if next < 0 { next = t + .random(in: 3...8, using: &dice) }
            if forbidden && !distant { next = max(next, t + held) } else { held = .random(in: 2...8, using: &dice) }          // it waits for the quiet to end, and then never by the clock
            if t >= next, flash == nil { strike(way: off.map { o in let a = Float.random(in: -0.7...0.7, using: &dice); return SIMD2(o.way.x * cos(a) - o.way.y * sin(a), o.way.x * sin(a) + o.way.y * cos(a)) }, far: off.map { $0.far * .random(in: 1...1.6, using: &dice) } ?? exp(.random(in: log(600 + 5000 * (1 - storm))...log(8000), using: &dice))); next = t + (4 + 26 * (1 - storm)) * .random(in: 0.5...1.7, using: &dice) }
        } else { next = -1 }

        now = 0
        // The eye closes at once and opens slowly: beside the flash the lamps are weak, and come back.
        shut = max(0, shut - max(0, gap) * 1.6)
        defer { shut = max(shut, min(1, f.bolt.w * 0.55)); f.mood.w /= 1 + 1.1 * shut }
        guard var q = flash else {
            if w.now.moon > 0.03, !plain { moonlight(eye, max(0, gap), &f); return }
            moonAt = V3(repeating: 1e6); ofMoon = false; fade = 0
            idle += max(0, gap)
            if idle > 40, shade.there { shade.give(); bolt = nil }
            return
        }
        idle = 0
        let drawn = wanted || q.begins > 0 && q.aimed
        if q.asked < 0 { q.asked = t }
        if !q.aimed, plain || !shade.there && (!shade.fits || t - q.asked > 1) { q.bare = true }       // no room for its shadows: it comes without them, never not at all
        let shadows = drawn && !q.bare        // nothing drawn: place, distance and time go on for the sound
        if shadows, !shade.there { flash = q; shade.ready(); return }
        if drawn, !q.aimed { q.aimed = true; if !q.bare { ofMoon = false; moonAt = V3(repeating: 1e6); shade.aim(q.light, eye) }; if q.bolt { grow(q, eye) } }
        if !shadows || shade.whole {
            if q.begins == 0 {
                if forbidden, !(distant && q.silent) { flash = nil; now = 0; return }        // somebody has begun to speak while it was being drawn
                recent.removeAll { t - $0 > 1 }
                // never a fourth in one second
                if recent.count + q.strokes.count > 3 { flash = q; return }
                q.begins = t
                for s in q.strokes { recent.append(t + s.at) }
                if drawn { for g in onFlash { g(q.way, q.far) } }
                if !q.silent {
                    let loud = pow(min(1, 600 / q.far), 0.7)
                    sounds.append((t + q.far / 343, loud, q.far, q.way))
                    for g in onComing { g(V3(eye.x + q.way.x * q.far, eye.y + q.way.y * q.far, 0), q.far, q.way, loud, q.far / 343) }
                }
            }
            let a = t - q.begins
            if reduce { now = a < 0.35 ? a / 0.35 : exp(-(a - 0.35) * 2.6) } else {
                for s in q.strokes where a >= s.at { let u = a - s.at; now = max(now, s.big * (exp(-u * 17) + 0.16 * exp(-u * 5))) }
            }
            if a > (q.strokes.last?.at ?? 0) + (reduce ? 2.2 : 0.8) { flash = nil; now = 0; return }
        }
        flash = q
        guard drawn else { now = 0; return }
        if q.bare { if now > 0.002 { f.bolt = V4(q.light, q.power * now); f.boltProj = float4x4(0) }; return }
        guard now > 0.002, let seen = shade.seen else { return }
        f.bolt = V4(q.light, q.power * now)
        f.boltProj = shade.proj
        f.boltSeen = seen.gpuResourceID
    }

    /// Moonlight throws shadows too. Its picture is made again when the eye has gone some way; while that lasts the old one stays, a few metres off.
    private func moonlight(_ eye: V3, _ dt: Float, _ f: inout Frame) {
        if !wanted, fade <= 0 { moonAt = V3(repeating: 1e6); ofMoon = false; idle += dt; if idle > 40, shade.there { shade.give(); bolt = nil }; return }
        idle = 0
        guard shade.there else { shade.ready(); return }
        if simd_distance(eye, moonAt) > 14 { if !ofMoon { shade.forget() }; moonAt = eye; shade.aim(Self.moon, eye); ofMoon = true }
        guard ofMoon, let old = shade.shown, let seen = shade.seen else { return }
        fade = simd_clamp(fade + (wanted ? 1 : -1) * min(dt, 0.05) / 1.5, 0, 1)
        f.bolt = V4(Self.moon * (0.75 + 0.25 * fade), 0); f.boltProj = old; f.boltSeen = seen.gpuResourceID                 // a way without strength: the picture is the moon's
    }
    private var shows: Bool { now > 0.002 || ofMoon && shade.shown != nil }

    func run(_ c: MTLCommandBuffer, _ r: Renderer, _ f: Frame, city: City?) {
        guard flash?.aimed == true || ofMoon, let city else { return }
        shade.draw(c, r, f, city)
    }
    /// For faces and hands: one more lamp in their list, behind which w < 0 is its strength. FaceLamp(post:here:)
    func lamp(_ eye: V3) -> V4? { flash.flatMap { now > 0.01 ? V4(eye + $0.light * 20, -$0.power * now) : nil } }
    func use(_ e: MTLRenderCommandEncoder) { if shows, let seen = shade.seen { e.useResource(seen, usage: .read, stages: .fragment) } }

    // MARK: the bolt itself

    private struct Bit { var a = V4(), b = V4() }                                // from, half width; to, brightness
    private func grow(_ q: Flash, _ eye: V3) {
        var all: [Bit] = []
        let foot = V3(eye.x + q.way.x * q.far, eye.y + q.way.y * q.far, 0), top = foot + V3(.random(in: -350...350, using: &dice), .random(in: -350...350, using: &dice), 1100)
        func path(_ a: V3, _ b: V3, _ rough: Float, _ n: Int) -> [V3] {
            var p = [a, b]
            var s = rough * simd_distance(a, b)
            for _ in 0..<n { var o: [V3] = [p[0]]; for i in 1..<p.count { o.append((p[i - 1] + p[i]) / 2 + V3(.random(in: -s...s, using: &dice), .random(in: -s...s, using: &dice), .random(in: -s...s, using: &dice) * 0.4)); o.append(p[i]) }; p = o; s *= 0.54 }
            return p
        }
        func add(_ p: [V3], _ wide: Float, _ bright: Float, taper: Bool) {
            for i in 1..<p.count { let k = taper ? 1 - Float(i) / Float(p.count) : 1; all.append(Bit(a: V4(p[i - 1], wide * max(0.25, k)), b: V4(p[i], bright * (taper ? k : 1)))) }
        }
        let main = path(top, foot, 0.11, 6)
        add(main, 2.2, 1, taper: false)
        for _ in 0..<Int.random(in: 5...10, using: &dice) {
            let i = Int.random(in: 6..<main.count - 12, using: &dice), left = main[i].z, side = Float.random(in: 0...(2 * .pi), using: &dice), out = Float.random(in: 0.35...0.9, using: &dice) * left * 0.7
            let branch = path(main[i], main[i] + V3(cos(side) * out, sin(side) * out, -left * .random(in: 0.25...0.75, using: &dice)), 0.12, 5)
            add(branch, 1.1, 0.34, taper: true)
            if Bool.random(using: &dice) { let k = Int.random(in: 6..<20, using: &dice); add(path(branch[k], branch[k] + V3(.random(in: -out...out, using: &dice) * 0.4, .random(in: -out...out, using: &dice) * 0.4, -branch[k].z * 0.35), 0.13, 4), 0.7, 0.18, taper: true) }
        }
        bits = min(all.count, 900)
        if bolt == nil { bolt = device.makeBuffer(length: 900 * 3 * 32, options: .storageModeShared) }
        boltAt = (boltAt + 1) % 3
        all.withUnsafeBytes { bolt!.contents().advanced(by: boltAt * 900 * 32).copyMemory(from: $0.baseAddress!, byteCount: bits * 32) }
    }
    private var boltAt = 0
    /// Behind the town, after the sky. The encoder tests depth and has the picture's numbers at 1.
    func draw(_ e: MTLRenderCommandEncoder, mirrored: Bool) {
        guard now > 0.01, let q = flash, q.bolt, let bolt else { return }
        e.setRenderPipelineState(mirrored ? lineMirror : line)
        e.setVertexBuffer(bolt, offset: boltAt * 900 * 32, index: 0)
        var k = V4(now, 0, 0, 0)
        e.setVertexBytes(&k, length: 16, index: 3)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: bits)
    }
}
