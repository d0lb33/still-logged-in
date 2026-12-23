import Foundation
import Metal
import simd

/// Mirrors CabinU in Cabin.h.
struct CabinU {
    var inv = matrix_identity_float4x4
    var bounce: (V4, V4, V4, V4) = (.zero, .zero, .zero, .zero)
    var glow = V4(0, 1, 0, 1), open = V4(), seat = V4()
    var more = V4(0, 6, 0, 0)
    var beam: (V4, V4, V4, V4) = (.zero, .zero, .zero, .zero)
}

/// How things stand inside the player's car this frame.
struct Inside {
    var dome: Float = 0                      // the roof lamp, 0…1
    var dials: Float = 1                     // the instruments and the wireless
    var windows = SIMD2<Float>(0, 0)         // driver's, passenger's: 0 shut … 1 right down
    var doors = SIMD2<Float>(0, 0)           // how far each front door stands open, radians
    var head: V3? = nil                      // the middle of the passenger's head, car space
    // what hands have done to it
    var gear = 0                             // -1 back, 0 out of gear, 1…5
    var handbrake: Float = 0                 // 0 let off … 1 on
    var blinker: Float = 0                   // -1 left … 1 right
    var wiping: Float = 0                    // the other stalk, 0…1
    var visors = SIMD2<Float>(0, 0), glovebox: Float = 0, lever = SIMD2<Float>(0, 0)     // 0…1
    var volume: Float = 0.35, tune: Float = 0                                             // 0…1, -1…1
    var map = true                           // the street map lies on the passenger's seat
    var beams: [V4] = []                     // other cars' headlamps: where they are in the world, w = strength (about 60 each when dipped)
}

/// The inside of the player's car: its light, and what its three mirrors show.
/// Needs cabin-a.ktx, cabin-b.ktx and cabin.json beside the car's other files (art/halden_light.py makes them).
final class Cabin {
    struct Looking: Decodable { var center: V3, right: V3, up: V3, out: V3 }
    private struct File: Decodable { var glasses: [String: Looking] }
    let ways: MTLTexture, own: MTLTexture
    private let inside: MTLRenderPipelineState, person: MTLRenderPipelineState, creased: MTLRenderPipelineState, whole: (inside: MTLRenderPipelineState, person: MTLRenderPipelineState, creased: MTLRenderPipelineState)
    private let glasses: [Looking]
    private let sheet: MTLTexture, ms: MTLTexture, depth: MTLTexture, dark: MTLTexture
    private var frames: [MTLBuffer] = [], turn = 0, next = 0
    private(set) var looking = false         // the mirrors' own picture is being drawn
    private var u = CabinU()
    private var car: (m: float4x4, doors: SIMD2<Float>, hinge: V3)?
    /// Set every frame by whoever drives. Nil: the car is drawn as any other thing is.
    var now: Inside?
    /// Things (by name) that sit in the car and are to take its light.
    var seated: Set<String> = [], sits = V4()
    /// How far whoever sits there has turned his trunk: to his left, forward, sideways, radians.
    var turned = V3()
    /// One mirror is brought up to date every so many pictures. 0: never (they stay dark). 2 is smooth at 60 pictures a second.
    var every = 2
    /// How far the eye has got used to the dark in here: 1 is what the street would really send in.
    var used: Float = 11
    private var glass: Glass?
    private(set) var made = 0                // how many mirror pictures so far, for the measurements

    static let size = (w: 640, h: 224)

    init?(_ device: MTLDevice, _ queue: MTLCommandQueue, _ library: MTLLibrary, shelf: Shelf, hdr: MTLPixelFormat, samples: Int) {
        guard let a = try? shelf.texture("things/halden/cabin-a.ktx"), let b = try? shelf.texture("things/halden/cabin-b.ktx"),
              let text = try? Data(contentsOf: shelf.folder.appendingPathComponent("things/halden/cabin.json")), let file = try? JSONDecoder().decode(File.self, from: text),
              let g = file.glasses["in"], let l = file.glasses["left"], let r = file.glasses["right"] else { return nil }
        (ways, own, glasses) = (a, b, [g, l, r])
        func state(_ seated: Bool, _ bent: Bool = false, whole: Bool = false) -> MTLRenderPipelineState? {
            let d = MTLRenderPipelineDescriptor(), k = MTLFunctionConstantValues()
            var on = seated, creased = bent
            k.setConstantValue(&on, type: .bool, index: 4); k.setConstantValue(&creased, type: .bool, index: 5); var full = whole; k.setConstantValue(&full, type: .bool, index: 7)
            d.label = seated ? "seated" : "cabin"
            d.vertexFunction = try? library.makeFunction(name: "cabinVertex", constantValues: k)
            d.fragmentFunction = try? library.makeFunction(name: "cabinFragment", constantValues: k)
            d.rasterSampleCount = samples
            d.depthAttachmentPixelFormat = .depth32Float
            d.colorAttachments[0].pixelFormat = hdr
            return try? device.makeRenderPipelineState(descriptor: d)
        }
        guard let i = state(false), let s = state(true), let b = state(false, true), let i1 = state(false, whole: true), let s1 = state(true, whole: true), let b1 = state(false, true, whole: true) else { return nil }
        (inside, person, creased) = (i, s, b); whole = (i1, s1, b1)
        func target(_ f: MTLPixelFormat, tile: Bool) -> MTLTexture? {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: f, width: Self.size.w, height: Self.size.h, mipmapped: !tile)
            if tile { d.textureType = .type2DMultisample; d.sampleCount = samples; d.usage = .renderTarget; d.storageMode = .memoryless }
            else { d.textureType = .type2DArray; d.arrayLength = 3; d.usage = [.renderTarget, .shaderRead]; d.storageMode = .private }
            return device.makeTexture(descriptor: d)
        }
        guard let t = target(hdr, tile: false), let m = target(hdr, tile: true), let z = target(.depth32Float, tile: true) else { return nil }
        let q = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: 1, height: 1, mipmapped: false)
        q.textureType = .type2DArray; q.arrayLength = 3
        guard let n = device.makeTexture(descriptor: q) else { return nil }
        for i in 0..<3 { n.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, slice: i, withBytes: [UInt8](arrayLiteral: 1, 1, 2, 255), bytesPerRow: 4, bytesPerImage: 4) }
        (sheet, ms, depth, dark) = (t, m, z, n)
        for _ in 0..<3 { frames.append(device.makeBuffer(length: MemoryLayout<Frame>.stride, options: .storageModeShared)!) }
        // nothing seen yet: clear all three, so that the first picture is not noise
        if let c = queue.makeCommandBuffer() {
            for i in 0..<3 {
                let p = MTLRenderPassDescriptor()
                p.colorAttachments[0].texture = sheet; p.colorAttachments[0].slice = i; p.colorAttachments[0].loadAction = .clear; p.colorAttachments[0].storeAction = .store
                c.makeRenderCommandEncoder(descriptor: p)?.endEncoding()
            }
            c.makeBlitCommandEncoder().map { $0.generateMipmaps(for: sheet); $0.endEncoding() }
            c.commit()
        }
    }

    /// Once a frame, after the bodies are known. lamps: the street lamps near the car, as the city keeps them.
    func prepare(_ bodies: [Body], lamps: [V4], time: Float, rain: Float, glass: Glass?) {
        car = nil
        self.glass = glass
        guard let s = now, let b = bodies.first(where: { $0.wiper != nil }) else { return }
        u = CabinU()
        u.inv = b.m.inverse
        u.glow = V4(s.dome, s.dials, time, min(1, rain * 1.4))
        u.open = V4(s.windows.x, s.windows.y, s.doors.x, s.doors.y)
        u.seat = s.head.map { V4($0, 1) } ?? .zero
        u.more = V4(glass != nil ? 1 : 0, used, 0, 0)
        withUnsafeMutableBytes(of: &u.beam) { let p = $0.bindMemory(to: V4.self); for (i, v) in s.beams.prefix(4).enumerated() { p[i] = v } }
        // lamplight that stands in each opening, to be sent round by the painted light
        let out = [V3(0, -0.6972, 0.7169), V3(0.936, 0, 0.352), V3(-0.936, 0, 0.352), V3(0, 0.7695, 0.6386)], at = [V3(0, -0.475, 1.14), V3(0.72, 0.1, 1.12), V3(-0.72, 0.1, 1.12), V3(0, 1.36, 1.15)]
        withUnsafeMutableBytes(of: &u.bounce) { raw in
            let p = raw.bindMemory(to: V4.self)
            for k in 0..<4 {
                let o = (b.m * V4(at[k], 1)).xyz, n = (b.m * V4(out[k], 0)).xyz
                var c = V3.zero
                for (l, tint) in lamps.map({ ($0, $0.w > 0.5 ? V3(1, 0.5, 0.17) * 95 : V3(1, 0.32, 0.03) * 40) }) + s.beams.map({ ($0, V3(1, 0.86, 0.66) * $0.w) }) {
                    let d = l.xyz - o, r2 = simd_length_squared(d)
                    if r2 > 900 || r2 < 0.01 { continue }
                    c += tint * max(0, simd_dot(d, n) / sqrt(r2)) / (r2 + 1) * simd_smoothstep(900, 500, r2) * 0.32
                }
                p[k] = V4(c, 0)
            }
        }
        car = (b.m, s.doors, V3(0.8385, -0.588, 0.6))
    }

    /// The pose of a front window. open: 0 shut … 1 right down. It drops through the slot in the door, and its foot follows an upright guide, or it would come out through the skin.
    /// Multiply by the door's own turn: door * Cabin.window(...).
    static func window(_ open: Float, right: Bool) -> float4x4 {
        let q: Float = right ? -1 : 1, lean: Float = 0.3650, slot = V3(q * 0.795, 0, 0.905), down = simd_clamp(open, 0, 1) * 0.447
        let deep = max(down - 0.028, 1e-3), a = min(lean, asin(min(1, 0.049 / deep)))
        var o = matrix_identity_float4x4, back = o
        o.columns.3 = V4(slot, 1)
        back.columns.3 = V4(-slot - V3(-q * sin(lean), 0, cos(lean)) * down, 1)
        return o * float4x4(simd_quatf(angle: (lean - a) * q, axis: V3(0, 1, 0))) * back
    }

    private struct Rest { var gate = SIMD2<Float>(), tree = SIMD2<Float>(), rate = SIMD2<Float>(), speed: V3?, at: V3?, hand: Float = 0, dash = SIMD2<Float>() }
    private var rest = Rest()
    /// Where every loose part is, for the body's pose. What rides on a door goes with it. m: the car. Call once a frame.
    func pose(_ dt: Float, _ s: Inside, _ m: float4x4, _ room: Room) -> [String: float4x4] {
        var o: [String: float4x4] = [:]
        let deg = Float.pi / 180
        func turn(_ n: String, _ degrees: Float, axis: V3? = nil) {
            guard let k = room.file.meta.nodes[n], let a = axis ?? k.axis else { return }
            var to = matrix_identity_float4x4, back = to
            to.columns.3 = V4(k.pivot, 1); back.columns.3 = V4(-k.pivot, 1)
            o[n] = to * float4x4(simd_quatf(angle: degrees * deg, axis: simd_normalize(a))) * back * (o[n] ?? matrix_identity_float4x4)
        }
        func slip(_ a: Float, _ b: Float, _ rate: Float) -> Float { a + (b - a) * min(1, dt * rate) }
        // doors, and what is on them
        for (i, k) in ["fl", "fr"].enumerated() {
            let q: Float = i == 0 ? 1 : -1
            turn("winder." + k, 1150 * q * s.windows[i]); turn("lever." + k, 28 * q * s.lever[i])
            o["window." + k] = Self.window(s.windows[i], right: i == 1)
            guard s.doors[i] > 0 else { continue }
            turn("door." + k, -q * s.doors[i] / deg)
            for n in ["winder.", "lever.", "window."] { o[n + k] = o["door." + k]! * (o[n + k] ?? matrix_identity_float4x4) }
        }
        turn("visor.fl", -88 * s.visors.x); turn("visor.fr", -88 * s.visors.y); turn("glovebox", 74 * s.glovebox); turn("lamp.switch", s.dome > 0.02 ? 14 : 0)
        rest.hand = slip(rest.hand, 1 - s.handbrake, 9); turn("handbrake", 17 * rest.hand)
        rest.dash.x = slip(rest.dash.x, s.blinker, 16); rest.dash.y = slip(rest.dash.y, s.wiping, 16); turn("stalk.l", -11 * rest.dash.x); turn("stalk.r", 11 * rest.dash.y)
        turn("knob.l", -280 * s.volume); turn("knob.r", -280 * (s.tune * 0.5 + 0.5))
        var slide = matrix_identity_float4x4; slide.columns.3.x = -0.045 * s.tune; o["tuner"] = slide
        // the gear lever goes through its gate: across in the middle, then up or down
        let across: [Float] = [-7, -7, 0, 0, 7], g = s.gear, want = g < 0 ? SIMD2<Float>(7, -9) : g == 0 ? .zero : SIMD2(across[min(4, g - 1)], g % 2 == 1 ? 9 : -9)
        if abs(rest.gate.x - want.x) > 0.6 { rest.gate.y = slip(rest.gate.y, 0, 22); if abs(rest.gate.y) < 1.5 { rest.gate.x = slip(rest.gate.x, want.x, 26) } } else { rest.gate = SIMD2(want.x, slip(rest.gate.y, want.y, 20)) }
        turn("gear", rest.gate.x, axis: V3(0, 1, 0)); turn("gear", rest.gate.y, axis: V3(1, 0, 0))
        // the tree hangs on 14 cm of elastic and feels every start, stop and corner
        let p = m.columns.3.xyz
        if let last = rest.at, dt > 0, simd_distance(last, p) < 4 {
            let v = (p - last) / dt, a = rest.speed.map { simd_clamp((v - $0) / dt, V3(repeating: -12), V3(repeating: 12)) } ?? .zero
            rest.speed = v
            let push = SIMD2(simd_dot(a, m.columns.0.xyz), simd_dot(a, m.columns.1.xyz)), n = max(1, Int(dt * 240))
            for _ in 0..<n {
                let h = dt / Float(n)
                rest.rate += (-(rest.tree * 9.81 + push) / 0.14 - rest.rate * 1.1) * h
                rest.tree = simd_clamp(rest.tree + rest.rate * h, SIMD2(repeating: -0.44), SIMD2(repeating: 0.44))
            }
        } else { rest.speed = nil }
        rest.at = p
        turn("freshener", -rest.tree.x / deg, axis: V3(0, 1, 0)); turn("freshener", rest.tree.y / deg, axis: V3(1, 0, 0))
        if !s.map { for n in ["map", "belt.fr"] { o[n] = float4x4(diagonal: V4(0, 0, 0, 1)) } }          // somebody sits there: no map and torch under him, and he wears a belt of his own
        return o
    }

    /// Is this piece the cabin's to draw?
    static func mine(_ p: Room.Paint) -> Bool { p.u.more.z > 0.5 && p.look != .glass && p.look != .glow }

    /// Draws the player's car's inside, or all of somebody who sits in it, once the caller has bound the body. Says which pieces are still the caller's to draw.
    func draw(_ r: Renderer, _ e: MTLRenderCommandEncoder, room: Room, body: Body, pose: [float4x4], m: float4x4) -> (Room.Paint) -> Bool {
        let solid = { (p: Room.Paint) in p.look == .solid || p.look == .cut }, sits = seated.contains(body.thing)
        guard car != nil, sits || body.wiper != nil else { return solid }
        let holes = sits ? person : room.gone != nil ? creased : inside
        var still = sits ? (self.sits, V4(turned, 0)) : (V4(), V4()); e.setVertexBytes(&still, length: 32, index: 15)
        bind(e)
        let full = sits ? whole.person : room.gone != nil ? whole.creased : whole.inside; var cut = false
        e.setRenderPipelineState(full)
        r.geometry(room, e, m, paint: true, base: body.m, pose: pose, dressed: { p in if (p.look == .cut) != cut { cut.toggle(); e.setRenderPipelineState(cut ? holes : full) } }) { sits ? solid($0) : Self.mine($0) }
        return { !sits && solid($0) && !Self.mine($0) }
    }
    /// For anyone else's shader that includes Cabin.h: buffers 9 and 14, textures 16...18 and 32...38 are what it asks for.
    func bind(_ e: MTLRenderCommandEncoder) {
        e.setVertexBytes(&u, length: MemoryLayout<CabinU>.stride, index: 14)
        e.setFragmentBytes(&u, length: MemoryLayout<CabinU>.stride, index: 14)
        glass?.bind(e)
        Glass.use(glass, e, mine: true)
        e.setFragmentTexture(ways, index: 16)
        e.setFragmentTexture(own, index: 17)
        e.setFragmentTexture(looking ? dark : sheet, index: 18)
    }

    // MARK: the mirrors

    /// Where each glass is now, in the world, and whether the eye can see it.
    private func place(_ i: Int, _ f: Frame) -> (Looking, Bool)? {
        guard let car else { return nil }
        let g = glasses[i], by = i == 1 ? car.doors.x * -1 : i == 2 ? car.doors.y : 0
        var m = car.m
        if by != 0 {                                          // the ones outside ride on the doors
            let h = V3(i == 1 ? car.hinge.x : -car.hinge.x, car.hinge.y, 0)
            var a = matrix_identity_float4x4, b = a; a.columns.3 = V4(h, 1); b.columns.3 = V4(-h, 1)
            m = m * a * float4x4(simd_quatf(angle: by, axis: V3(0, 0, 1))) * b
        }
        func way(_ v: V3) -> V3 { (m * V4(v, 0)).xyz }
        let w = Looking(center: (m * V4(g.center, 1)).xyz, right: way(g.right), up: way(g.up), out: way(g.out))
        guard simd_dot(f.eye.xyz - w.center, w.out) > 0.05 else { return (w, false) }
        let k = [V4(w.center, 1), V4(w.center + w.right, 1), V4(w.center - w.right, 1)].map { f.viewProj * $0 }
        return (w, k.contains { $0.w > 0 && abs($0.x) < $0.w * 1.05 && abs($0.y) < $0.w * 1.05 })
    }

    /// Before the main picture: brings one of the mirrors that can be seen up to date.
    /// The picture is the street from where the eye would be if it stood behind the glass, with the glass itself as its frame.
    func behind(_ city: City, _ r: Renderer, _ c: MTLCommandBuffer, _ main: Frame, _ shot: Shot, _ effort: Effort) {
        turn += 1
        guard every > 0, car != nil, city.inCar, turn % every == 0 else { return }
        for step in 1...3 {
            let i = (next + step) % 3
            guard let (g, seen) = place(i, main), seen else { continue }
            next = i
            let n = simd_normalize(g.out), eye = main.eye.xyz, back = eye - n * (2 * simd_dot(eye - g.center, n))
            // the passenger's one is bowed, so it takes in more
            let wide: Float = i == 2 ? 1.9 : i == 1 ? 1.25 : 1, x = simd_normalize(g.right), y = simd_normalize(simd_cross(x, n)) * -1
            let up = simd_dot(y, g.up) < 0 ? -y : y, hx = simd_length(g.right) * wide, hy = simd_length(g.up) * wide
            let to = g.center - back, d = simd_dot(to, n), ox = simd_dot(to, x), oy = simd_dot(to, up)
            // through the glass: x and y run from -1 to 1 across it, and nothing nearer than the glass is drawn
            func row(_ a: V3, _ half: Float, _ off: Float) -> V4 { let v = (a * d - n * off) / half; return V4(v, -simd_dot(v, back)) }
            var f = main
            f.wet = V4()                                      // the grid of wet air lies the other way: plain haze here
            f.viewProj = float4x4(rows: [row(x, hx, ox), row(up, hy, oy), V4(0, 0, 0, d * 1.02), V4(n, -simd_dot(n, back))])
            f.mirrorProj = f.viewProj
            f.eye = V4(back, main.eye.w)
            f.right = V4(x, d / hx); f.up = V4(up, 0); f.fwd = V4(n, main.fwd.w)
            f.ahead = V4(simd_normalize(V3(n.x, n.y, 0)), d / hy)
            f.size = V4(Float(Self.size.w), Float(Self.size.h), 1 / Float(Self.size.w), 1 / Float(Self.size.h))
            let b = frames[made % 3]
            b.contents().copyMemory(from: &f, byteCount: MemoryLayout<Frame>.stride)
            made += 1

            let p = MTLRenderPassDescriptor()
            p.colorAttachments[0].texture = ms; p.colorAttachments[0].resolveTexture = sheet; p.colorAttachments[0].resolveSlice = i
            p.colorAttachments[0].loadAction = .clear; p.colorAttachments[0].clearColor = MTLClearColor(red: 0.002, green: 0.003, blue: 0.006, alpha: 1); p.colorAttachments[0].storeAction = .multisampleResolve
            p.depthAttachment.texture = depth; p.depthAttachment.loadAction = .clear; p.depthAttachment.clearDepth = 0; p.depthAttachment.storeAction = .dontCare
            guard let e = c.makeRenderCommandEncoder(descriptor: Meter.mark(p, "car mirror")) else { return }
            e.label = "Car mirror"
            looking = true
            var flag: UInt32 = 0
            e.setVertexBuffer(b, offset: 0, index: 1); e.setFragmentBuffer(b, offset: 0, index: 1); e.setVertexBytes(&flag, length: 4, index: 2)
            city.solids(r, e, f, mirrored: false)
            var dry = shot
            dry.rain = 0                                      // too fine to see in there
            city.air(r, e, f, dry, effort)
            looking = false
            e.endEncoding()
            c.makeBlitCommandEncoder().map { $0.generateMipmaps(for: sheet); $0.endEncoding() }
            return
        }
    }
}

/// How the man beside the driver moves while he sits: he breathes, the car sways him, and now and then he shivers. Millimetres, all of it.
/// Every frame: sit.step(dt, ahead: car.ahead, aside: car.aside), then cabin.sits = sit.now and city.seat = Sit.eyes + Sit.moved(Sit.eyes, sit.now).
struct Sit {
    static let eyes = SIMD3<Float>(-0.36, 0.19, 1.18)
    private(set) var now = SIMD4<Float>()               // breath 0…1; shoulders to his left, backward (metres); shiver (metres)
    private var clock: Float = 0, breath: Float = 0, lean = SIMD2<Float>(), pace = SIMD2<Float>(), next: Float = 7, since: Float = 9, turn: Float = 0.37

    mutating func step(_ dt: Float, ahead: Float, aside: Float) {
        guard dt > 0 else { return }
        clock += dt; since += dt; next -= dt
        // cold and tired: in over 1.4 s, out over 1.7, a short rest, and no two quite alike
        breath += dt / (3.5 + 0.5 * sin(clock * 0.23))
        breath -= breath.rounded(.down)
        let b = breath < 0.40 ? 0.5 - 0.5 * cos(.pi * breath / 0.40) : breath < 0.88 ? 0.5 + 0.5 * cos(.pi * (breath - 0.40) / 0.48) : 0
        // a heavy body on a soft seat, held by the belt: a spring that swings once and settles
        let want = SIMD2(simd_clamp(aside * 0.0042, -0.020, 0.020), simd_clamp(ahead * 0.0036, -0.024, 0.012))
        for _ in 0..<4 { let h = min(dt, 0.05) / 4; pace += ((want - lean) * 70 - pace * 9) * h; lean += pace * h }
        if next <= 0 { since = 0; turn = (turn * 7.13 + 0.31).truncatingRemainder(dividingBy: 1); next = 11 + 14 * turn }
        let k = since < 1.3 ? sin(.pi * since / 1.3) : 0
        now = SIMD4(b, lean.x, lean.y, 0.0009 * k * k * sin(clock * 2 * .pi * 9.3) * (0.7 + 0.3 * sin(clock * 17)))
    }
    /// Where a point of him is when he has turned and leaned as well: the same sum as leaning() in Cabin.metal, for his head, which is all the way up.
    static func turned(_ p: SIMD3<Float>, _ s: SIMD4<Float>, _ t: SIMD3<Float>) -> SIMD3<Float> {
        let hip = SIMD3<Float>(-0.36, 0.33, 0.66), k = simd_smoothstep(0.64, 1.02, p.z) * simd_smoothstep(0.02, 0.30, simd_distance(p, SIMD3(-0.654, 0.285, 1.207)))
        return twist(t * k).act(p + moved(p, s) - hip) + hip
    }
    /// His neck stands on the chest, so his head's space turns with it.
    static func twist(_ t: SIMD3<Float>) -> simd_quatf { simd_quatf(angle: t.x, axis: SIMD3(0, 0, 1)) * simd_quatf(angle: t.z, axis: SIMD3(0, 1, 0)) * simd_quatf(angle: t.y, axis: SIMD3(1, 0, 0)) }
    /// The same sum as sitting() in Cabin.metal: how far a point of him goes. Give it the eyes for the head.
    static func moved(_ p: SIMD3<Float>, _ s: SIMD4<Float>) -> SIMD3<Float> {
        let up = simd_smoothstep(0.58, 1.04, p.z) * simd_smoothstep(0.02, 0.24, simd_distance(p, SIMD3(-0.654, 0.285, 1.207))), c = (p - SIMD3(-0.36, 0.33, 0.88)) / SIMD3(0.20, 0.20, 0.17)
        let chest = exp(-simd_dot(c, c)) * simd_smoothstep(0.43, 0.27, p.y)
        return SIMD3(s.y * up + s.w * up, s.z * up - 0.0055 * s.x * chest, 0.0020 * s.x * up + 0.0022 * s.x * chest)
    }
}
