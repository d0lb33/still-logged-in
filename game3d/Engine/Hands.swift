import Foundation
import Metal
import simd

// The hands on the screen: Jules's own, and Sam's.
//
//   let hands = try HandModel(folder: city/things/hands_jules, device: device, queue: queue, library: library)      // slow: call it away from the main thread
//   hands.place = the eye: x right, y ahead, z up                       // every picture. For Sam: his body (see `body`)
//   hands.play("phone_up", then: "phone_hold")                          // names in hands.clips
//   hands.thing = the lock, the door, the wheel...                      // the thing the movement is made for, in its own axes (see each clip's note in anim.py)
//   hands.touch = HandTouch(at: SIMD2(0.7, 0.4), down: 1)               // the thumb goes to any place on the glass (0..1 from the lower left)
//   hands.scrub("steer", 37 + 120)                                      // a movement that follows a number instead of the clock
//   hands.lamps, hands.even, hands.room, hands.airMap                   // light, as for FaceModel
//   hands.update(dt)
//   hands.act                                                           // what the movement does to the thing: degrees the key has turned, how far the door has gone
//   hands.held                                                          // where the phone or key is now, in the world; nil when it still lies where it lay
//   hands.prepare(commands, view:..., time:)                            // before the render pass
//   hands.solids(encoder, renderer, frame)                              // in the main pass, after the room
//
// At most three pictures may be on their way at a time, as with Renderer.slots.

struct HandTouch { var at = SIMD2<Float>(0.6, 0.45), down: Float = 0 }
struct HandQuality: Equatable { var fine = true, shadow = 1024, detail = 0; static let light = HandQuality(fine: false, shadow: 512, detail: 1) }

private struct HandFile: Decodable {
    struct Clip: Decodable { var name: String, first: Int, count: Int, hands: Int, side: String, loop: Bool, scrub: Bool, a: Int, b: Int, act: String, out: Float?, touch: [[Float]]?, elbow: [Float]?, zoom: Float? }
    struct Run: Decodable { var at: Int, bytes: Int, count: Int }
    struct Hold: Decodable { var R: [V3], at: V3 }
    struct Read: Decodable { var from: V3, to: V3, turn: [Float], zoom: Float }
    var points: Int, joints: [V3], axes: [[V3]], parent: [Int], rest: [[Float]], half: [Float], full: [Float], grips: [String], holds: [String: Hold], clips: [Clip], stuff: [String: [Int]], arrays: [String: Run], thumbX: [Float], thumbY: [Float], wideY: [Float]?, read: Read?, width: Int
}
private struct HandU {
    var bone: (float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4)
    var half: (V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4)
    var grip = SIMD4<UInt32>(repeating: 255), much = V4(), info = V4()
}
private struct HandLampU { var at = V4(), color = V4() }
private struct HandLight {
    var viewProj = matrix_identity_float4x4, shade = matrix_identity_float4x4, from = V4(), even = V4(), grid = V4(), info = V4(), glow = V4(), glowUp = V4(), glowOut = V4(), glowColor = V4(), skin = V4(1, 0, 0, 1 / 1024), key = V4(0, 0, 1, 0), keyColor = V4(), side = V4(0, 0, 1, 0), sideColor = V4()
    var lamp = (HandLampU(), HandLampU(), HandLampU(), HandLampU(), HandLampU(), HandLampU())
}
private struct HandThing { var m = matrix_identity_float4x4, mid = matrix_identity_float4x4, upper = matrix_identity_float4x4, metal = V4() }

/// One hand at one moment, before it is anywhere.
struct HandPose {
    var eye = V3(), eyeTurn = simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), thing = V3(), thingTurn = simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), on: Float = 0
    var joint = [Float](repeating: 0, count: 22)            // index, middle, ring, little: knuckle, middle, end, sideways; thumb: across, away, roll, knuckle, end; cup
    var grips: [(Int, Float)] = [], own: Float = 0, act: Float = 0
    var slipTurn = V3(), slip = V3()                        // how the phone has slid in the hand for a far reach: turn vector, millimetres
}

final class HandModel {
    static let digits = 5, first = [4, 7, 10, 13, 16]       // thumb, index, middle, ring, little: their first bones
    let folder: URL, device: MTLDevice
    private let file: HandFile, data: MTLBuffer, frames: [Float], thumb: [Float], thumb2: [Float]
    private var u: [MTLBuffer] = [], live: [MTLBuffer] = [], turn = 0
    private let move: MTLComputePipelineState, face: MTLComputePipelineState, seek: MTLComputePipelineState, found: [MTLBuffer]
    private var key = (way: V3(0, 0, 1), color: V3(), side: V3(0, 0, 1), sideColor: V3(), seen: 0), goal = (V3(), V3(), V3(), V3()), looked = 0                   // the room's strongest light, found in its reflections
    private var draw: [String: MTLRenderPipelineState] = [:]
    private let write: MTLDepthStencilState, below: MTLDepthStencilState
    private var shade: MTLTexture!, pictures: [FacePicture] = []
    private let noAir: MTLTexture, dark: MTLTexture
    /// Where the shoulders are, when the head has turned on them (in the car, over a lock): the eye as it would be looking straight ahead. nil: they follow `place`.
    var body: float4x4?
    private(set) var clips: [String: (count: Int, hands: Int, loop: Bool, scrub: Bool, act: String, left: Bool)] = [:]

    // where, and in what light
    /// The eye: x right, y ahead, z up, in the world.
    var place = matrix_identity_float4x4
    /// What the movement is made for, in the world, without scale.
    var thing = matrix_identity_float4x4
    /// For a thing that moves with the hand on it (a door, a lever's own door): where it is once the movement has done this much.
    var moves: ((Float) -> float4x4)?
    /// Bench only: rough things to hold, by name.
    var bench: [(String, float4x4)] = []
    /// Held close: in front of every wall. Hands on a wheel or a door lie among other things and must not be. nil: chosen by the movement.
    var close: Bool?
    var lamps: [FaceLamp] = [], even = V3(), wet: Float = 0
    private var centre = V3()                                // the middle of the hands, from the eye, at the last picture
    private var dried: Float = 1                             // in the car the coat has been out of the rain for a while
    /// Reflections and light from all round: a room, which of its reflections, how strong.
    var room: (room: Room, probe: Int, power: Float)?
    var airMap: (map: MTLTexture, grid: V4, ground: Float, power: Float)?
    /// The phone's glass: what it throws on the hand, and what is on it.
    var glow = V3(), screen: (MTLTexture, Float)?, metal = V3(0.09, 0.095, 0.105)
    /// Draws the phone or key itself; switch off to put another in its place at `held`.
    var goods = true, sleeve = true, relief: Float = 1
    var quality = HandQuality() { didSet { if oldValue.shadow != quality.shadow { makeShade() }; if oldValue.detail != quality.detail { for p in pictures { p.want(quality.detail) } } } }
    /// What else stands between the lamp and the hands (a wheel, a door): draw it with this matrix from the world.
    var occluders: ((MTLRenderCommandEncoder, float4x4) -> Void)?
    /// Where the arms start and how long they are, seen from the eye: for the elbow.
    var shoulder = V3(0.19, -0.11, -0.27), arm = SIMD2<Float>(0.29, 0.255), mostWrist: Float = 62

    // what they are doing
    private struct Run { var clip: HandFile.Clip, time: Float, speed: Float, next: String? }
    private var run: Run?, from: [HandPose] = [], ease: Float = 1, easeTime: Float = 0.18
    private(set) var poses: [HandPose] = []                  // right, left
    private var plain: [HandPose] = []                      // the same before the live thumb and the closer look, which are put on afresh every time
    var touch: HandTouch? { didSet { if touch != nil, oldValue == nil { thumbs = [(Self.home, 0), (Self.homeWide, 0)] } } }
    private static let home = SIMD3<Float>(0.61, 0.45, 0), homeWide = SIMD3<Float>(0.28, 0.05, 0)
    /// Where each thumb is over the glass, in its own hand's terms, and how much it goes there: right, left.
    private var thumbs: [(at: SIMD3<Float>, hold: Float)] = [(HandModel.home, 0), (HandModel.homeWide, 0)]
    /// 1: the phone comes close and fills nearly the height of the picture, to be read; 0: an arm's bend away. It glides there. Between, or a little over 1, is allowed.
    var closer: Float = 0
    /// In the car, with something in the right hand: that hand lies in front of everything, as the thing in it does. The left stays among the parts of the wheel.
    var fore = false
    /// How much of the street's light reaches them. Less than all while they belong to somebody in a car, though the eye is outside it.
    var shaded: Float = 1
    private var near: Float = 0, zoom: Float = 1, jump = false
    /// What the closer look does to everything held: put this in front of the matrix of anything of your own drawn at `held` (viewProj * lens * held). `glass` has it already.
    var lens: float4x4 { lens(0) }
    private func lens(_ i: Int) -> float4x4 {
        guard i < poses.count, zoom != 1 else { return matrix_identity_float4x4 }
        let k = 1 + (zoom - 1) * (1 - poses[i].on), p = float3x3(place.columns.0.xyz, place.columns.1.xyz, place.columns.2.xyz), m = p * float3x3(diagonal: V3(k, 1, k)) * p.transpose, e = place.columns.3.xyz - origin, v = e - m * e
        return float4x4(V4(m.columns.0, 0), V4(m.columns.1, 0), V4(m.columns.2, 0), V4(v, 1))                    // from `origin`, as everything here is; that is also where the eye is
    }
    private(set) var held: float4x4?, act: Float = 0, playing: String?, done = true
    private var ready: [(HandU, right: Bool)] = [], arms: [(float4x4, float4x4, float4x4)] = [], tops: [float4x4] = [], shown: String?, origin = V3()

    init(folder: URL, device: MTLDevice, queue: MTLCommandQueue, library: MTLLibrary, color: MTLPixelFormat = .rg11b10Float, samples: Int = 4) throws {
        (self.folder, self.device) = (folder, device)
        let file = try JSONDecoder().decode(HandFile.self, from: Data(contentsOf: folder.appendingPathComponent("hands.json")))
        self.file = file
        let raw = try Data(contentsOf: folder.appendingPathComponent("hands.bin"), options: .mappedIfSafe)
        guard file.arrays.values.allSatisfy({ $0.at + $0.bytes <= raw.count }), file.joints.count == 19 else { throw PackFault.damaged(folder.lastPathComponent) }
        data = raw.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress!, length: raw.count, options: .storageModeShared)! }
        func floats(_ n: String) -> [Float] { let r = file.arrays[n]!; return raw.withUnsafeBytes { Array($0.baseAddress!.advanced(by: r.at).assumingMemoryBound(to: Float.self).withMemoryRebound(to: Float.self, capacity: r.bytes / 4) { UnsafeBufferPointer(start: $0, count: r.bytes / 4) }) } }
        frames = floats("frames"); thumb = floats("thumb"); thumb2 = file.arrays["thumb2"] == nil ? [] : floats("thumb2")
        move = try device.makeComputePipelineState(function: library.makeFunction(name: "handMove")!)
        face = try device.makeComputePipelineState(function: library.makeFunction(name: "handFace")!)
        seek = try device.makeComputePipelineState(function: library.makeFunction(name: "handSeek")!); found = (0..<3).map { _ in device.makeBuffer(length: 64, options: .storageModeShared)! }
        for (n, v, f) in [("hand", "handVertex", "handFragment"), ("stuff", "stuffVertex", "stuffFragment"), ("handShade", "handShadeVertex", ""), ("stuffShade", "stuffShadeVertex", "")] {
            let d = MTLRenderPipelineDescriptor()
            d.label = n; d.vertexFunction = library.makeFunction(name: v); d.depthAttachmentPixelFormat = .depth32Float
            if !f.isEmpty { d.fragmentFunction = library.makeFunction(name: f); d.colorAttachments[0].pixelFormat = color; d.rasterSampleCount = samples }
            draw[n] = try device.makeRenderPipelineState(descriptor: d)
        }
        let s = MTLDepthStencilDescriptor(); s.isDepthWriteEnabled = true; s.depthCompareFunction = .greater; write = device.makeDepthStencilState(descriptor: s)!; s.depthCompareFunction = .less; below = device.makeDepthStencilState(descriptor: s)!
        let t = MTLTextureDescriptor(); t.textureType = .type2DArray; t.pixelFormat = .rg11b10Float; (t.width, t.height, t.arrayLength) = (1, 1, 12); noAir = device.makeTexture(descriptor: t)!
        dark = device.makeTexture(descriptor: MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: 1, height: 1, mipmapped: false))!
        for _ in 0..<3 { u.append(device.makeBuffer(length: MemoryLayout<HandU>.stride * 2, options: .storageModeShared)!); live.append(device.makeBuffer(length: file.points * 64, options: .storageModePrivate)!) }
        pictures = try ["color", "shape", "more"].map { try FacePicture(folder.appendingPathComponent($0 + ".ktx"), device: device, top: 0) }
        for c in file.clips { clips[c.name] = (c.count, c.hands, c.loop, c.scrub, c.act, c.side == "left") }
        makeShade()
    }
    private func makeShade() {
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: quality.shadow, height: quality.shadow, mipmapped: false); d.usage = [.renderTarget, .shaderRead]; d.storageMode = .private; shade = device.makeTexture(descriptor: d)!
    }
    var bytes: Int { data.length + u.reduce(0) { $0 + $1.length } + live.reduce(0) { $0 + $1.length } + shade.allocatedSize + pictures.reduce(0) { $0 + $1.texture.allocatedSize } }
    var triangles: Int { file.arrays[quality.fine ? "list" : "list4"]!.count / 3 }

    // MARK: movements

    /// Starts a movement; `then` follows by itself. It flows out of whatever the hands were doing.
    func play(_ name: String, then: String? = nil, speed: Float = 1, ease t: Float = 0.18) {
        guard let c = file.clips.first(where: { $0.name == name }) else { return }
        if !poses.contains(where: { $0.on < 0.9 }) { jump = true }                                    // nothing before the eyes yet: the lens may change unseen
        from = plain; ease = from.isEmpty ? 1 : 0; easeTime = playing == "wheel" ? max(0.36, t) : max(0.001, t); run = Run(clip: c, time: 0, speed: speed, next: then); playing = name; done = false
    }
    func scrub(_ name: String, _ frame: Float) {
        guard let c = file.clips.first(where: { $0.name == name }) else { return }
        if playing != name { from = plain; ease = from.isEmpty ? 1 : 0; easeTime = 0.25 }
        run = Run(clip: c, time: simd_clamp(frame, 0, Float(c.count - 1)) / 60, speed: 0, next: nil); playing = name; done = false
    }
    /// Nothing in the picture any more.
    func stop() { run = nil; playing = nil; poses = []; plain = []; held = nil; lever = nil; zoom = 1; near = 0; onRim = false; done = true; act = 0; ready = []; arms = []; tops = []; shown = nil }   // and none left hanging in the air where they were last
    /// Seconds a movement takes.
    func length(_ name: String) -> Float { file.clips.first { $0.name == name }.map { Float($0.count) / 60 } ?? 0 }
    /// How many are drawn.
    var count: Int { ready.count }
    var debug: String { "\(ready.count) hands, on \(poses.map(\.on)), at \(arms.map { $0.0.columns.3 }), origin \(origin), grips \(poses.map(\.grips))" }
    /// Straight to a moment of the current movement (for tests).
    func seek(_ t: Float) { run?.time = t; ease = 1; near = closer; jump = true }

    private func read(_ c: HandFile.Clip, _ t: Float) -> [HandPose] {
        let x = max(0, t * 60), n = c.count, w = file.width
        let i = c.loop ? Int(x) % n : min(Int(x), n - 1), j = c.loop ? (i + 1) % n : min(i + 1, n - 1), k = x - floor(x)
        return (0..<c.hands).map { h in
            let a = (c.first + h * n + i) * w, b = (c.first + h * n + j) * w
            func v(_ o: Int) -> Float { frames[a + o] + (frames[b + o] - frames[a + o]) * k }
            func q(_ o: Int) -> simd_quatf { let p = V4(frames[a + o], frames[a + o + 1], frames[a + o + 2], frames[a + o + 3]), r = V4(frames[b + o], frames[b + o + 1], frames[b + o + 2], frames[b + o + 3]); if simd_length_squared(p) < 0.1 { return simd_quatf(ix: 0, iy: 0, iz: 0, r: 1) }; return simd_quatf(vector: simd_normalize(simd_mix(p, simd_dot(p, r) < 0 ? -r : r, V4(repeating: k)))) }
            var p = HandPose()
            p.eye = V3(v(0), v(1), v(2)); p.eyeTurn = q(3); p.thing = V3(v(7), v(8), v(9)); p.thingTurn = q(10); p.on = v(14)
            for m in 0..<22 { p.joint[m] = v(15 + m) }
            if c.a >= 0, v(37) > 0.001 { p.grips.append((c.a, v(37))) }
            if c.b >= 0, v(38) > 0.001 { p.grips.append((c.b, v(38))) }
            p.own = v(39); p.act = v(40); return p
        }
    }
    private static func mix(_ a: HandPose, _ b: HandPose, _ k: Float) -> HandPose {
        var o = b
        o.eye = simd_mix(a.eye, b.eye, V3(repeating: k)); o.eyeTurn = simd_slerp(a.eyeTurn, b.eyeTurn, k); o.on = a.on + (b.on - a.on) * k
        if a.on > 0.01 { o.thing = simd_mix(a.thing, b.thing, V3(repeating: k)); o.thingTurn = simd_slerp(a.thingTurn, b.thingTurn, k) }
        for i in 0..<22 { o.joint[i] = a.joint[i] + (b.joint[i] - a.joint[i]) * k }
        o.slipTurn = simd_mix(a.slipTurn, b.slipTurn, V3(repeating: k)); o.slip = simd_mix(a.slip, b.slip, V3(repeating: k))
        o.grips = b.grips.map { g in (g.0, g.1 * k + (a.grips.first { $0.0 == g.0 }?.1 ?? 0) * (1 - k)) } + a.grips.filter { g in !b.grips.contains { $0.0 == g.0 } }.map { ($0.0, $0.1 * (1 - k)) }
        return o
    }

    /// The hand for a place on the glass (0..1) and a height over it (0 touching .. 1 nine millimetres): 22 joints, then how the phone has slid in it.
    private func reach(_ at: SIMD2<Float>, _ high: Float, wide: Bool) -> [Float] {
        let table = wide ? thumb2 : thumb, ys = wide ? file.wideY! : file.thumbY
        let nx = Int(file.thumbX[2]), ny = Int(ys[2]), mm = (at - 0.5) * SIMD2(64.3, 139.6), size = 28
        let x = simd_clamp((mm.x - file.thumbX[0]) / (file.thumbX[1] - file.thumbX[0]) * Float(nx - 1), 0, Float(nx) - 0.35), y = simd_clamp((mm.y - ys[0]) / (ys[1] - ys[0]) * Float(ny - 1), 0, Float(ny) - 1.001)
        let i = min(Int(x), nx - 2), j = Int(y), fx = x - Float(i), fy = y - Float(j)
        return (0..<size).map { c in
            func g(_ h: Int, _ a: Int, _ b: Int) -> Float { table[(((h * ny) + b) * nx + a) * size + c] }
            func f(_ h: Int) -> Float { (g(h, i, j) * (1 - fx) + g(h, i + 1, j) * fx) * (1 - fy) + (g(h, i, j + 1) * (1 - fx) + g(h, i + 1, j + 1) * fx) * fy }
            return f(1) + (f(0) - f(1)) * high
        }
    }
    private static func turn(_ v: V3) -> simd_quatf { let a = simd_length(v); return a > 1e-6 ? simd_quatf(angle: a, axis: v / a) : simd_quatf(ix: 0, iy: 0, iz: 0, r: 1) }
    /// Moves the thumb to `at` (z: 1 touching) with weight k. The phone stays where it is; the hand moves on it.
    private func press(_ p: inout HandPose, _ at: SIMD3<Float>, _ k: Float, wide: Bool = false) {
        guard let h = file.holds[wide ? "side" : "phone"], let g = file.grips.firstIndex(of: "press"), k > 0.002 else { return }
        let r = reach(SIMD2(at.x, at.y), 1 - at.z, wide: wide); for c in 0..<22 { p.joint[c] += (r[c] - p.joint[c]) * k }
        p.slipTurn = V3(r[22], r[23], r[24]) * k; p.slip = V3(r[25], r[26], r[27]) * k
        let old = p.eyeTurn; p.eyeTurn = old * Self.turn(p.slipTurn).inverse; p.eye += (old.act(h.at) - p.eyeTurn.act(h.at + p.slip)) * 0.001
        p.grips.removeAll { $0.0 == g }; let w = simd_smoothstep(0.75, 1, at.z) * k; if w > 0.01 { p.grips.append((g, w)) }
        p.eye.y += 0.0011 * simd_smoothstep(0.8, 1, at.z) * k                                     // the phone gives a little under it
    }

    func update(_ dt: Float) {
        guard var r = run else { return }
        r.time += dt * r.speed
        let end = Float(r.clip.count - 1) / 60
        if !r.clip.loop, r.speed > 0, r.time >= end {
            if let n = r.next, let c = file.clips.first(where: { $0.name == n }) { r = Run(clip: c, time: r.time - end, speed: r.speed, next: nil); from = plain; ease = 0; easeTime = 0.12; playing = n } else { r.time = end; done = true }
        }
        run = r
        var p = read(r.clip, r.time)
        if ease < 1, !from.isEmpty { ease = min(1, ease + dt / easeTime); let k = ease * ease * (3 - 2 * ease); for i in p.indices where i < from.count { p[i] = Self.mix(from[i], p[i], k) } }
        plain = p
        // the thumb goes its own way over the glass, quick at first and soft at the end
        func much(_ q: HandPose, _ n: String) -> Float { q.grips.first { file.grips[$0.0] == n }?.1 ?? 0 }
        let wide = p.count == 2 && much(p[0], "side") > 0.5 && !thumb2.isEmpty, holds = p.first.map { $0.own > 0.99 && (wide || much($0, "phone") > 0.5) } ?? false
        for i in 0..<2 {
            // sideways, the thumb whose half it is; to the left hand the phone lies the other way up
            let mine = touch != nil && holds && (wide ? (touch!.at.y < 0.5) == (i == 0) : i == 0)
            thumbs[i].hold += ((mine ? 1 : 0) - thumbs[i].hold) * min(1, dt * 14)
            if mine, let t = touch { if thumbs[i].hold < 0.2, wide { thumbs[i].at = Self.homeWide }; let k = 1 - exp(-dt * 19), g = SIMD3(t.at.x, wide && i == 1 ? 1 - t.at.y : t.at.y, t.down); let d = g - thumbs[i].at; thumbs[i].at += SIMD3(d.x * k, d.y * k, d.z * (1 - exp(-dt * 34))) }
            if thumbs[i].hold > 0.002, i < p.count, i == 0 || wide { press(&p[i], thumbs[i].at, thumbs[i].hold, wide: wide) }
        }
        if thumbs[0].hold <= 0.002, let path = r.clip.touch, let a = path.first, !p.isEmpty {
            let i = path.lastIndex { $0[0] <= r.time } ?? 0, b = i < path.count ? path[i] : a, c = path[min(i + 1, path.count - 1)], u = c[0] > b[0] ? simd_clamp((r.time - b[0]) / (c[0] - b[0]), 0, 1) : 1
            let k = b[3] > 0.99 && c[3] > 0.99 ? u : u * u * (3 - 2 * u), q = SIMD3(b[1], b[2], b[3]); press(&p[0], q + (SIMD3(c[1], c[2], c[3]) - q) * k, ease); plain = p
        }
        // closer to the eye
        near += (closer - near) * (1 - exp(-dt * 7)); if abs(closer - near) < 0.0005 { near = closer }
        var goal = r.clip.zoom ?? 1
        if let q = file.read, let f = p.first {
            let share = much(f, "phone") / max(0.001, much(f, "phone") + much(f, "side") + much(f, "ear") + much(f, "pick")), t = r.time
            let over = r.clip.b < 0 || file.grips[r.clip.b] != "side" ? simd_smoothstep(0, 1, share) : r.clip.loop ? 0 : r.clip.zoom == 1 ? simd_smoothstep(0.42, 1.0, t) : much(f, "phone") > 0.001 || t < 0.4 ? 1 - simd_smoothstep(0, 0.40, t) : 0       // turned over: spread along the turn
            let k = near * f.own * (f.grips.isEmpty ? 0 : over), D = simd_slerp(simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), simd_quatf(ix: q.turn[0], iy: q.turn[1], iz: q.turn[2], r: q.turn[3]), k)
            if k > 0.0005 { p[0].eye = simd_mix(q.from, q.to, V3(repeating: k)) + D.act(f.eye - q.from); p[0].eyeTurn = D * f.eyeTurn; if r.clip.zoom == nil { goal = 1 + (q.zoom - 1) * k }
                if p.count > 1, r.clip.b >= 0, file.grips[r.clip.b] == "side" { let m = V3(-1, 1, 1), g = p[1]; p[1].eye = simd_mix(q.from, q.to, V3(repeating: k)) * m + Self.mirror(D).act(g.eye - q.from * m); p[1].eyeTurn = Self.mirror(D) * g.eyeTurn } }
        }
        if let q = file.read, r.clip.zoom == 1 { goal = 1 + (q.zoom - 1) * near }                       // on its way back to the upright hold
        zoom += (goal - zoom) * (1 - exp(-dt * 6)); if jump || abs(goal - zoom) < 0.001 { zoom = goal; jump = false }
        if let w = rimAt, let c = file.clips.first(where: { $0.name == "steer" }), p.count == 1, r.clip.side != "left" {
            if !onRim { take(w) }
            var l = rim(c, w, dt, both: false)[1]; if ease < 1, from.count > 1 { l = Self.mix(from[1], l, ease * ease * (3 - 2 * ease)) }; p.append(l); plain.append(l); onRim = true
        } else { onRim = false }
        poses = p
        act = p.first?.act ?? 0
        if let moves { thing = moves(act) }
        settle(r.clip)
    }

    // MARK: on a steering wheel

    /// One hand on the rim. at: how far round from its own place it is, degrees; hold: the wheel's angle when that was 0.
    private struct Grip { var hold: Float = 0, at: Float = 0, free: Float = 1, long: Float = 0.3, a: Float = 0, b: Float = 0 }
    private var grips2 = [Grip(), Grip()], wheelWas: Float = 0, wheelRate: Float = 0, wheelRest: Float = 0, lever: (run: Run, thing: float4x4, back: Bool, done: ((Float) -> Void)?)?
    /// How the hands lie on the rim at this angle. Only the left one while the right one has something else to do.
    private func rim(_ c: HandFile.Clip, _ w: Float, _ dt: Float, both: Bool) -> [HandPose] {
        if dt > 0 { wheelRate += ((w - wheelWas) / dt - wheelRate) * min(1, dt * 14) }; wheelWas = w
        wheelRest = abs(wheelRate) < 12 ? wheelRest + dt : 0
        // sign: 1 for the right hand, -1 for the left one, whose picture is mirrored. Seen that way a hand goes down with + and over the top with -.
        func off(_ i: Int) -> Float { (w - grips2[i].hold) * (i == 0 ? 1 : -1) }
        for i in 0..<2 where grips2[i].free < 1 {
            grips2[i].free = min(1, grips2[i].free + dt / grips2[i].long)
            if grips2[i].free >= 1 { grips2[i].hold = w - grips2[i].b * (i == 0 ? 1 : -1) }
        }
        let busy = lever != nil || !both && grips2[1].free < 1 || grips2.contains { $0.free < 1 }
        if !busy {
            var best: (i: Int, much: Float, to: Float)?
            for i in (both ? 0 : 1)..<2 {
                let d = off(i), rate = wheelRate * (i == 0 ? 1 : -1), long = wheelRest > 0.7 ? 0.46 : simd_clamp(0.36 - abs(wheelRate) * 0.0003, 0.19, 0.36), other = both ? min(off(1 - i), simd_clamp(off(1 - i) - rate * long, -78, 112)) : 200      // where the other one is, or will be on landing
                // no nearer to the other hand than a hand is wide
                func clear(_ t: Float) -> Float { max(t, -(other + 54)) }
                var much: Float = 0, to: Float = 0
                if rate > 0, d > 82 { much = d - 82 + 20; to = clear(-42) } else if rate < 0, d < -52 { much = -52 - d + 1; to = 44 } else if wheelRest > 0.7, abs(d) > (abs(w) < 14 ? 16 : 62) { much = 0.5; to = clear(0) }
                if much > (best?.much ?? 0), abs(to - d) > 14 { best = (i, much, to) }
            }
            if let b = best { grips2[b.i].free = 0; grips2[b.i].a = off(b.i); grips2[b.i].b = b.to; grips2[b.i].long = wheelRest > 0.7 ? 0.46 : simd_clamp(0.36 - abs(wheelRate) * 0.0003, 0.19, 0.36) }
        }
        var p: [HandPose] = []
        for i in 0..<2 {
            let g = grips2[i], sign: Float = i == 0 ? 1 : -1
            var d = g.free < 1 ? g.a + (g.b - g.a) * (g.free * g.free * (3 - 2 * g.free)) : off(i), slide: Float = 0
            // too quick for hands: the rim runs through a loose one
            let lo: Float = -78, hi: Float = 112
            if g.free >= 1, d < lo || d > hi { let k = simd_clamp(d, lo, hi); grips2[i].hold += (d - k) * sign; d = k; slide = 1 }
            if g.free < 1, both { d = max(d, -(simd_clamp(off(1 - i), lo, hi) + 50)); grips2[i].b = max(g.b, d < g.b ? g.b : min(d, -(simd_clamp(off(1 - i), lo, hi) + 50))) }
            grips2[i].at = d
            var q = read(c, (simd_clamp(d * sign, -120, 120) + 120) / 60)[i]
            let open = max(g.free < 1 ? simd_smoothstep(0, 0.22, g.free) * (1 - simd_smoothstep(0.76, 1, g.free)) : 0, slide * 0.22)
            if open > 0 {
                let round = (122 - d) * .pi / 180 - .pi / 2, up = g.free < 1 ? sin(simd_clamp((g.free - 0.08) / 0.84, 0, 1) * .pi) : 0
                q.thing += V3(cos(round) * 0.030, sin(round) * 0.030, 0.046) * up
                for f in 0..<4 { for k in 0..<3 { q.joint[f * 4 + k] *= 1 - [0.42, 0.62, 0.5][k] * open } }
                q.joint[17] += 16 * open; q.joint[19] *= 1 - 0.5 * open
                q.grips = q.grips.map { ($0.0, $0.1 * (1 - open)) }
            }
            p.append(q)
        }
        return p
    }
    private var onRim = false
    private func take(_ w: Float) { wheelWas = w; wheelRate = 0; let home = simd_clamp(w, -70, 70); grips2 = [Grip(hold: w - home), Grip(hold: w - home)] }
    /// Both hands on a steering wheel that may be turned round and round. Call it once a picture in place of update(); `thing` is the wheel's middle (x to the driver's right, y up it, z to the driver).
    /// A hand goes round with the rim as far as an arm goes, lets go, and takes a new hold further back while the other one keeps the wheel. radians: positive to the right.
    func wheel(_ radians: Float, _ dt: Float) {
        guard let c = file.clips.first(where: { $0.name == "steer" }) else { return }
        let w = radians * 180 / .pi
        if playing != "wheel" { from = poses; ease = from.isEmpty ? 1 : 0; easeTime = from.count == 1 ? 0.45 : 0.3; if poses.count < 2 || !onRim { take(w) } else { grips2[0] = Grip(hold: w) }; playing = "wheel"; done = false }
        run = Run(clip: c, time: 0, speed: 0, next: nil)
        var p = rim(c, w, dt, both: true); onRim = true
        if var l = lever {
            // one hand is somewhere else for a moment
            l.run.time += dt * l.run.speed; let long = Float(l.run.clip.count - 1) / 60, k = simd_smoothstep(0, 0.30, l.run.time) * (1 - simd_smoothstep(long - 0.34, long, l.run.time))
            let i = l.run.clip.side == "left" ? 1 : 0
            let q = seen(read(l.run.clip, l.back ? long - l.run.time : l.run.time)[0], l.thing, left: i == 1); p[i] = Self.mix(seen(p[i], thing, left: i == 1), q, k); l.done?(q.act); lever = l.run.time >= long ? nil : l
            if lever == nil { grips2[i].hold = w }
        }
        if ease < 1, !from.isEmpty { ease = min(1, ease + dt / easeTime); let k = ease * ease * (3 - 2 * ease); for i in p.indices where i < from.count { p[i] = Self.mix(from[i], p[i], k) } }
        poses = p; plain = p; act = w; near = 0; zoom += (1 - zoom) * (1 - exp(-dt * 6)); settle(c)
    }
    /// The player's own car, all in one: the arms from the seat, the wheel where it is, the hands on it. car: its matrix; steering: radians, positive to the right. Once a picture, in place of update().
    func drive(_ car: float4x4, steering: Float, _ dt: Float) {
        seat(car); body = place; moves = nil; touch = nil; wheel(steering, dt)
    }
    /// Somebody else's hands, on a figure that stands at m (its origin on the ground between the feet, looking along -Y). Every picture, before the light. They lie inside sleeves, so they must not be drawn in front of everything as the player's own are.
    func other(_ m: float4x4, _ dt: Float) { place = m * float4x4(diagonal: V4(-1, -1, 1, 1)); body = place; close = false; update(dt) }
    private func seat(_ car: float4x4) {
        place = car * float4x4(V4(-1, 0, 0, 0), V4(0, -1, 0, 0), V4(0, 0, 1, 0), V4(0.36, 0.18, 1.18, 1))
        thing = car * float4x4(V4(-1, 0, 0, 0), V4(0, -0.40674, 0.91355, 0), V4(0, 0.91355, 0.40674, 0), V4(0.36, -0.262, 0.878, 1))
    }
    /// While both hands drive: one leaves the wheel, does this at `thing`, and comes back. "gear_push", "brake_down", "cradle_tap" are for the right hand, "window_down" for the left. back: the same the other way round (winding up).
    /// each: how far it has got, once a picture: degrees of the lever or winder, 1 while a finger is on the glass. False when the hands are not both on the wheel, or one is still away.
    @discardableResult func reach(for name: String, at thing: float4x4, speed: Float = 1, back: Bool = false, each: ((Float) -> Void)? = nil) -> Bool {
        guard playing == "wheel", lever == nil, let c = file.clips.first(where: { $0.name == name }), c.hands == 1 else { return false }
        lever = (Run(clip: c, time: 0, speed: speed, next: nil), thing, back, each); return true
    }
    /// The driver's own winder in the car's axes: `reach(for: "window_down", at: car * HandModel.winder) { open = $0 / 1150 }`.
    static let winder = float4x4(V4(0, -1, 0, 0), V4(0, 0, 1, 0), V4(-1, 0, 0, 0), V4(0.7977, -0.288, 0.565, 1))
    /// The gear knob in neutral ("gear_push": 1 is pushed ahead, 9 degrees of the car's part "gear") and the hand brake as it stands pulled up ("brake_down": degrees let down, 17 at the end, part "handbrake").
    static let gearKnob = float4x4(V4(-1, 0, 0, 0), V4(0, -1, 0, 0), V4(0, 0, 1, 0), V4(0.020, -0.179, 0.676, 1))
    static let handBrake = float4x4(V4(-1, 0, 0, 0), V4(0, -0.9093, 0.4161, 0), V4(0, 0.4161, 0.9093, 0), V4(0.045, 0.082, 0.5524, 1))
    /// The same moment, said from the eye instead of from the thing.
    private func seen(_ p: HandPose, _ thing: float4x4, left: Bool) -> HandPose {
        guard p.on > 0 else { return p }
        let m = place.inverse * thing, q = simd_quatf(float3x3(m.columns.0.xyz, m.columns.1.xyz, m.columns.2.xyz)), s = V3(left ? -1 : 1, 1, 1), at = (m * V4(p.thing * s, 1)).xyz * s
        let t = q * (left ? Self.mirror(p.thingTurn) : p.thingTurn); var o = p
        o.eye = simd_mix(p.eye, at, V3(repeating: p.on)); o.eyeTurn = simd_slerp(p.eyeTurn, left ? Self.mirror(t) : t, p.on); o.on = 0; return o
    }

    private var rimAt: Float?
    /// Everything, once a picture: at the wheel when there is a car and nothing in the hand, otherwise before the eye that looks. A movement started with play() goes first.
    func tick(_ eye: Shot, _ dt: Float, car: float4x4? = nil, steering: Float = 0) {
        let busy = playing.map { $0 != "wheel" && !(done && run?.next == nil) } ?? false
        rimAt = car == nil ? nil : steering * 180 / .pi
        if let car, !busy { drive(car, steering: steering, dt); return }
        if playing == "wheel" || !busy { if playing != nil { stop() }; onRim = false; return }
        let q = simd_quatf(angle: -eye.yaw, axis: V3(0, 0, 1)); place = float4x4(q * simd_quatf(angle: eye.pitch, axis: V3(1, 0, 0)) * simd_quatf(angle: eye.roll, axis: V3(0, 1, 0))); place.columns.3 = V4(eye.eye, 1)
        if let car { let was = place; seat(car); body = place; place = was } else { var b = float4x4(q); b.columns.3 = place.columns.3; body = b }
        update(dt)
    }

    // MARK: light from where they are

    /// Out in the city, or in the car. Call it from City.prepare with what is known there; the same lamps light the face beside the driver.
    func street(posts: [V4], air: (map: MTLTexture, grid: V4), ground: Float, car: (room: Room, at: float4x4)? = nil, inner: Float = 0, dash: Float = 1, others: [(float4x4, Float)] = []) {
        let here = place.columns.3.xyz; room = nil; lamps.removeAll(keepingCapacity: true)
        for p in posts where simd_distance_squared(p.xyz, here) < 45 * 45 { lamps.append(FaceLamp(at: p.xyz, color: (p.w > 0.5 ? V3(1, 0.5, 0.17) * 47 : V3(1, 0.36, 0.085) * 24) * (1 - simd_smoothstep(30, 45, simd_distance(p.xyz, here))), size: p.w > 0.5 ? 0.3 : 0.2)) }
        for (m, on) in others where on > 0 {
            let at = m.columns.3.xyz + m.columns.2.xyz * 0.68 - m.columns.1.xyz * 2.2, d = here - at, far = simd_length(d), k = simd_dot(d / max(far, 0.1), -m.columns.1.xyz)
            if far < 60, k > 0.5 { lamps.append(FaceLamp(at: at, color: V3(1, 0.88, 0.70) * 60 * on * pow((k - 0.5) * 2, 6) * (1 - far / 60), size: 0.5)) }
        }
        even = V3(repeating: 0.002); airMap = (air.map, air.grid, ground, 1); occluders = nil
        dried = car == nil ? 1 : 0.5
        guard let car else { if shaded < 1 { for i in lamps.indices { lamps[i].color *= shaded }; airMap?.power = shaded; even *= shaded; dried = 0.3 }; return }
        // from outside only what comes in at a window: the roof and the doors keep the rest off
        let home = car.at.inverse, from = (home * V4(here + centre, 1)).xyz
        for i in lamps.indices { lamps[i].color *= 0.8 * Self.window(from, (home * V4(lamps[i].at, 1)).xyz) }
        lamps.removeAll { simd_reduce_max($0.color) < 1e-4 }
        // behind the dials, and the lamp in the roof
        lamps.append(FaceLamp(at: (car.at * V4(0.36, -0.44, 0.90, 1)).xyz, color: V3(0.80, 0.78, 0.62) * 0.015 * dash, size: 0.10, inside: true))
        let roof = max(0, (inner - 0.03) / 0.16); if roof > 0 { lamps.append(FaceLamp(at: (car.at * V4(0, 0.09, 1.45, 1)).xyz, color: V3(1, 0.70, 0.40) * 0.10 * roof, size: 0.06, inside: true)) }
        even = V3(1, 0.75, 0.45) * (inner * 0.27) + V3(repeating: 0.002); airMap?.power = 0.23
        let room = car.room, at = car.at; occluders = { [weak shadeOf] e, m in shadeOf?.geometry(room, e, m, level: 1, base: at) { $0.look == .solid } }
    }
    /// The Halden's windows, in its own axes (packs/city/things/halden/cabin.json): middle, way in, lowest and highest corner.
    private static let panes: [(V3, V3, V3, V3)] = [
        (V3(0, -0.475, 1.143), V3(0, 0.697, -0.717), V3(-0.722, -0.714, 0.928), V3(0.722, -0.240, 1.346)), (V3(0, 1.365, 1.150), V3(0, -0.770, -0.639), V3(-0.697, 1.186, 0.954), V3(0.697, 1.543, 1.345)),
        (V3(0.721, -0.045, 1.115), V3(-0.934, 0.015, -0.357), V3(0.639, -0.489, 0.932), V3(0.785, 0.239, 1.315)), (V3(0.719, 0.632, 1.132), V3(-0.938, -0.007, -0.347), V3(0.647, 0.305, 0.943), V3(0.785, 1.029, 1.315)),
        (V3(-0.721, -0.045, 1.115), V3(0.934, 0.015, -0.357), V3(-0.785, -0.489, 0.932), V3(-0.639, 0.239, 1.315)), (V3(-0.719, 0.632, 1.132), V3(0.938, -0.007, -0.347), V3(-0.785, 0.305, 0.943), V3(-0.647, 1.029, 1.315))]
    /// How much of a lamp at b reaches a, inside the car: 1 through a window, 0 through the roof or a door, soft over the width of a hand.
    private static func window(_ a: V3, _ b: V3) -> Float {
        var most: Float = 0; let d = b - a
        for (c, n, lo, hi) in panes {
            let k = simd_dot(d, n), t = simd_dot(c - a, n) / (abs(k) < 1e-6 ? 1e-6 : k); guard t > 0, t < 1 else { continue }
            let q = simd_min(a + d * t - lo, hi - a - d * t), e = simd_smoothstep(V3(repeating: -0.05), V3(repeating: 0.05), q); most = max(most, e.x * e.y * e.z)
        }
        return most
    }
    /// Needed only for the shadows a car throws on the hands.
    weak var shadeOf: Renderer?
    /// In a room: its reflections light them, from the picture taken nearest. The torch comes in by itself.
    func inside(_ r: Room) {
        let p = place.columns.3.xyz; func far(_ q: RoomFile.Probe) -> Float { simd_distance(simd_clamp(p, q.lo, q.hi), p) * 10 + simd_distance(q.at, p) }
        let all = r.file.meta.probes; dried = 1; lamps = []; even = .zero; airMap = nil; occluders = nil
        if let i = all.indices.min(by: { far(all[$0]) < far(all[$1]) }) { room = (r, i, 1) } else { room = nil }
    }

    // MARK: bones

    private static func about(_ a: V3, _ d: Float) -> float3x3 { float3x3(simd_quatf(angle: d * .pi / 180, axis: simd_normalize(a))) }
    private static func mirror(_ q: simd_quatf) -> simd_quatf { simd_quatf(ix: q.imag.x, iy: -q.imag.y, iz: -q.imag.z, r: q.real) }

    private func settle(_ clip: HandFile.Clip) {
        origin = place.columns.3.xyz; ready = []; arms = []; tops = []; held = nil; shown = nil
        let turnP = simd_quatf(float3x3(place.columns.0.xyz, place.columns.1.xyz, place.columns.2.xyz)), turnT = simd_quatf(float3x3(thing.columns.0.xyz, thing.columns.1.xyz, thing.columns.2.xyz))
        for (i, p) in poses.enumerated() {
            let left = i == 1 || (poses.count == 1 && clip.side == "left"), flip: Float = left ? -1 : 1, X = V3(1, 0, 0), Y = V3(0, 1, 0)
            let qe = turnP * (left ? Self.mirror(p.eyeTurn) : p.eyeTurn), qt = turnT * (left ? Self.mirror(p.thingTurn) : p.thingTurn)
            let pe = turnP.act(p.eye * V3(flip, 1, 1)), pt = thing.columns.3.xyz - origin + turnT.act(p.thing * V3(flip, 1, 1))
            let H = simd_float3x3(simd_slerp(qe, qt, p.on)), at = simd_mix(pe, pt, V3(repeating: p.on))      // the hand, seen from the eye but along the world's axes
            // every joint's own turn
            var T = [float3x3](repeating: matrix_identity_float3x3, count: 19), ang = [Float](repeating: 0, count: 27), j = p.joint
            func ax(_ b: Int, _ k: Int) -> V3 { file.axes[b][k] }
            for d in 1..<5 {
                let b = Self.first[d], o = (d - 1) * 4, r = file.rest[d]
                func f(_ a: Float, _ c: Float) -> float3x3 { Self.about(X, a) * Self.about(Y, c) }
                T[b] = f(j[o], j[o + 3]) * f(r[0], r[3]).transpose; T[b + 1] = Self.about(ax(b + 1, 0), j[o + 1] - r[1]); T[b + 2] = Self.about(ax(b + 2, 0), j[o + 2] - r[2])
                ang[b] = j[o]; ang[b + 1] = j[o + 1]; ang[b + 2] = j[o + 2]
            }
            let r = file.rest[0]
            T[4] = Self.about(ax(4, 0), j[16]) * Self.about(ax(4, 1), j[17]) * Self.about(ax(4, 2), j[18]); T[5] = Self.about(ax(5, 0), j[19] - r[3]); T[6] = Self.about(ax(6, 0), j[20] - r[4]); ang[5] = j[19]; ang[6] = j[20]
            for k in 0..<3 { ang[21 + k * 2] = max(0, j[16 + k]); ang[22 + k * 2] = max(0, -j[16 + k]) }
            T[3] = Self.about(X, j[21]); T[2] = Self.about(X, j[21] * 0.45); j = []
            // the arm: shoulder, elbow, wrist
            let from = body ?? place, right = simd_normalize(V3(from.columns.0.x, from.columns.0.y, 0) + V3(1e-5, 0, 0)), ahead = simd_cross(V3(0, 0, 1), right)
            var s = from.columns.3.xyz - origin + right * shoulder.x * flip + ahead * shoulder.y + V3(0, 0, 1) * shoulder.z; var w = at - s; let lean = simd_clamp(simd_length(w) - (arm.x + arm.y) * 0.93, 0, 0.12); s += simd_normalize(w) * lean; w = at - s              // the shoulder comes along when the arm is nearly straight
            let far = max(0.05, simd_length(w)), reach = min(far, (arm.x + arm.y) * 0.995); w /= far
            let x = (arm.x * arm.x - arm.y * arm.y + reach * reach) / (2 * reach), y = sqrt(max(0, arm.x * arm.x - x * x)); var pole = V3(0, 0, -1) + right * flip * (clip.out ?? 0.42) - ahead * 0.85; pole = simd_normalize(pole - w * simd_dot(pole, w))
            var elbow = at - w * (reach - x) + pole * y
            if let e = clip.elbow, e.count == 3 { elbow = (place * V4(e[0], e[1], e[2], 1)).xyz - origin }              // a coat of its own has it here
            // in the hand's own space (the left one's is mirrored)
            let S = float3x3(diagonal: V3(flip, 1, 1)), a = ax(0, 2), b = S * (H.transpose * simd_normalize(at - elbow)); let c = simd_cross(a, b), n = simd_length(c), deg = min(atan2(n, simd_dot(a, b)) * 180 / .pi, mostWrist)
            let R0 = n > 1e-5 ? Self.about(c, deg) : matrix_identity_float3x3; T[1] = R0.transpose
            let flex = atan2(T[1].columns.1.z, T[1].columns.2.z) * 180 / .pi; ang[19] = max(0, flex); ang[20] = max(0, -flex)
            // bones, from the arm outwards
            var M = [float3x3](repeating: matrix_identity_float3x3, count: 19), t = [V3](repeating: .zero, count: 19)
            for q in 0..<19 { let up = file.parent[q], m = up < 0 ? R0 : M[up], v = up < 0 ? file.joints[1] - R0 * file.joints[1] : t[up]; M[q] = up < 0 ? m : m * T[q]; t[q] = up < 0 ? v : m * file.joints[q] + v - M[q] * file.joints[q] }
            var one = HandU(bone: (matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4), half: (.zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero))
            let K = H * S
            withUnsafeMutableBytes(of: &one.bone) { let o = $0.bindMemory(to: float4x4.self); for q in 0..<19 { let m = K * M[q], v = at + K * t[q] * 0.001; o[q] = float4x4(V4(m.columns.0, 0), V4(m.columns.1, 0), V4(m.columns.2, 0), V4(v, 1)) } }
            withUnsafeMutableBytes(of: &one.half) { let o = $0.bindMemory(to: V4.self); for q in 0..<27 where file.full[q] > 0 { let h = file.half[q], e = file.full[q], a = ang[q], hi = simd_clamp((a - h) / (e - h), 0, 1.15); o[q] = V4(a <= h ? max(0, a / h) : 1 - hi, hi, q < 19 ? simd_clamp(a / 75, 0, 1) : 0, 0) } }
            for (k, g) in p.grips.sorted(by: { $0.1 > $1.1 }).prefix(4).enumerated() { one.grip[k] = UInt32(g.0); one.much[k] = g.1 }
            one.info = V4(Float(file.points), flip, 0, 0); ready.append((one, !left))
            let fore = withUnsafeBytes(of: &one.bone) { $0.load(as: float4x4.self) }
            // the upper arm: from where the elbow really came to lie, up to the shoulder
            let down = simd_normalize((fore * V4(a, 0)).xyz), joint = at - down * arm.y, lift = simd_normalize(joint - s), bendE = simd_dot(down, lift) > -0.999 ? simd_quatf(from: down, to: lift) : simd_quatf(ix: 0, iy: 0, iz: 0, r: 1)
            var upper = float4x4(bendE); upper.columns.3 = V4(joint - bendE.act(joint), 1); let less = simd_slerp(simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), bendE, 0.5); var mid = float4x4(less); mid.columns.3 = V4(joint - less.act(joint), 1); arms.append((fore, mid * fore, upper * fore)); tops.append(float4x4(V4(right * flip, 0), V4(ahead, 0), V4(0, 0, 1, 0), V4(s, 1)))
            // the thing goes with the hand
            if i == 0, let g = p.grips.max(by: { $0.1 < $1.1 }).map({ file.grips[$0.0] == "press" ? "phone" : file.grips[$0.0] }) ?? (clip.a >= 0 ? file.grips[clip.a] : nil), ["phone", "ear", "pick", "side", "key"].contains(g) {
                shown = g == "key" ? "key" : "phone"
                if p.own > 0.001 {
                    // between two grips it slides from the one to the other
                    var q0 = simd_quatf(ix: 0, iy: 0, iz: 0, r: 0), v0 = V3(), sum: Float = 0
                    for (k, m) in p.grips where file.grips[k] != "press" { guard let h = file.holds[file.grips[k]] else { continue }; let mine = file.grips[k] == "phone" || file.grips[k] == "side"; let q = (mine ? Self.turn(p.slipTurn) : Self.turn(V3())) * simd_quatf(float3x3(h.R[0], h.R[1], h.R[2])); q0.vector += (simd_dot(q0.vector, q.vector) < 0 ? -q.vector : q.vector) * m; v0 += (h.at + (mine ? p.slip : V3())) * m; sum += m }
                    if sum < 0.02, let h = file.holds[g] { q0 = simd_quatf(float3x3(h.R[0], h.R[1], h.R[2])); v0 = h.at; sum = 1 }
                    let R = H * float3x3(simd_normalize(q0)), v = at + H * (v0 / sum) * 0.001; held = float4x4(V4(R.columns.0, 0), V4(R.columns.1, 0), V4(R.columns.2, 0), V4(v + origin, 1))
                    if p.own < 0.999 { let l = lying, k = p.own * p.own * (3 - 2 * p.own), q = simd_slerp(simd_quatf(float3x3(l.columns.0.xyz, l.columns.1.xyz, l.columns.2.xyz)), simd_quatf(R), k); held = float4x4(q); held!.columns.3 = V4(simd_mix(l.columns.3.xyz, v + origin, V3(repeating: k)), 1) }
                }
            }
        }
    }

    /// The phone as it lies on a desk, `thing` being the place under its middle: turned twelve degrees to the left.
    var lying: float4x4 { thing * float4x4(V4(cos(0.2094), sin(0.2094), 0, 0), V4(-sin(0.2094), cos(0.2094), 0, 0), V4(0, 0, 1, 0), V4(0, 0, 0.004, 1)) }
    /// The four corners of the phone's picture in the world: upper left, upper right, lower right, lower left, as its reader sees them. nil when no phone is in the hand.
    /// For drawing the game's own live phone in the right place; or give that picture as `screen` and it is drawn here, under the thumb, with the glass over it.
    var glass: [V3]? {
        guard shown == "phone", let h = held else { return nil }
        return [V3(-0.03215, 0.0698, 0.004), V3(0.03215, 0.0698, 0.004), V3(0.03215, -0.0698, 0.004), V3(-0.03215, -0.0698, 0.004)].map { let q = (h * V4($0, 1)).xyz - origin; return (lens(0) * V4(q, 1)).xyz + origin }
    }

    // MARK: a picture

    private var light = HandLight()

    /// Moves the skin and draws the lamp's shadow. Before the render pass, once a picture.
    func prepare(_ c: MTLCommandBuffer, viewProj: float4x4) {
        guard !ready.isEmpty else { return }
        turn = (turn + 1) % 3
        for p in pictures { p.want(quality.detail) }
        let b = u[turn], v = live[turn]
        for (i, r) in ready.enumerated() { (b.contents() + i * MemoryLayout<HandU>.stride).storeBytes(of: r.0, as: HandU.self) }
        let e = c.makeComputeCommandEncoder(descriptor: Meter.compute("hands"))!; e.label = "Hands"
        for (k, s) in [move, face].enumerated() {
            if k == 1 { e.memoryBarrier(scope: .buffers) }
            e.setComputePipelineState(s); e.setBuffer(data, offset: file.arrays["base"]!.at, index: 0); e.setBuffer(data, offset: file.arrays["fix"]!.at, index: 1); e.setBuffer(data, offset: file.arrays["left"]!.at, index: 2)
            for i in ready.indices { e.setBuffer(b, offset: i * MemoryLayout<HandU>.stride, index: 3); e.setBuffer(v, offset: i * file.points * 32, index: 4); e.dispatchThreads(MTLSize(width: file.points, height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: min(256, s.maxTotalThreadsPerThreadgroup), height: 1, depth: 1)) }
        }
        let mid = ready.indices.reduce(V3()) { $0 + hand($1) } / Float(ready.count)
        centre = mid
        if let q = room, let probes = q.room.probes, q.power > 0 {
            // what was found three pictures ago; it moves slowly, so nobody sees the delay
            let o = found[turn].contents().bindMemory(to: V4.self, capacity: 4), up = V3(0, 0, 1e-4)
            if o[0].w > 0 { goal = (o[0].xyz, o[1].xyz, o[2].xyz, o[3].xyz); if key.seen == 0 { (key.way, key.color, key.side, key.sideColor) = goal }; key.seen += 1; o[0].w = 0 }
            if key.seen > 0 { let k = V3(repeating: 0.06); key.way = simd_normalize(simd_mix(key.way, goal.0, k) + up); key.color = simd_mix(key.color, goal.1, k); key.side = simd_normalize(simd_mix(key.side, goal.2, k) + up); key.sideColor = simd_mix(key.sideColor, goal.3, k) }
            looked += 1
            if looked % 6 == 1 || key.seen == 0 && looked < 4 {
                var r = q.room.uniforms, eye = viewProj.inverse * V4(0, 0, 1, 1); eye /= eye.w
                var at = (V4(mid + origin, Float(q.probe)), V4(simd_normalize(eye.xyz - origin - mid), 0)); e.setComputePipelineState(seek); e.setBytes(&r, length: MemoryLayout<RoomU>.stride, index: 0); e.setBytes(&at, length: 32, index: 1); e.setBuffer(found[turn], offset: 0, index: 2); e.setTexture(probes, index: 9)
                e.dispatchThreads(MTLSize(width: 1, height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: 1, height: 1, depth: 1))
            }
        } else { key.color = V3(); key.seen = 0; looked = 0; for f in found { (f.contents() + 12).storeBytes(of: 0, as: Float.self) } }
        e.endEncoding()

        // light. The strongest lamp throws the shadow
        var l = HandLight(), lamps = lamps
        // the side that is seen is helped, as a cameraman would, to a fixed share of the strongest light
        let Y = V3(0.3, 0.6, 0.1), help = simd_clamp(1.9 * simd_dot(key.color, Y) / max(1e-5, simd_dot(key.sideColor, Y)), 1, 5)
        if key.seen > 0, let q = room { l.key = V4(key.way, 1); l.keyColor = V4(key.color, 0); lamps.append(FaceLamp(at: origin + mid + key.way * 3, color: key.color * (9 * 1.3 * q.power), size: 0.6)); l.side = V4(key.side, 1); l.sideColor = V4(key.sideColor, 0); lamps.append(FaceLamp(at: origin + mid + key.side * 3, color: key.sideColor * (9 * 2.4 * q.power * help), size: 0.9)) }
        l.viewProj = viewProj * float4x4(V4(1, 0, 0, 0), V4(0, 1, 0, 0), V4(0, 0, 1, 0), V4(origin, 1)); l.from = V4(origin, (close ?? isClose) ? 1 : 0)
        let near = lamps.filter(\.on).map { ($0, simd_reduce_max($0.color) / max(0.01, simd_distance_squared($0.at - origin, mid))) }.sorted { $0.1 > $1.1 }.prefix(6)
        withUnsafeMutableBytes(of: &l.lamp) { let o = $0.bindMemory(to: HandLampU.self); for (i, q) in near.enumerated() { o[i] = HandLampU(at: V4(q.0.at - origin, q.0.size), color: V4(q.0.color, i == 0 ? 1 : 0)) } }
        l.even = V4(even, Float(room?.probe ?? 0)); l.glowOut.w = room?.power ?? 0; l.info = V4(Float(near.count), airMap?.power ?? 0, airMap?.ground ?? 0, wet * dried); l.grid = airMap?.grid ?? .zero; l.skin = V4(relief, 0, 0, 1 / Float(quality.shadow))
        if shown == "phone", let h = held { l.glow = V4(h.columns.3.xyz - origin + h.columns.2.xyz * 0.00403, 0.0698); l.glowUp = V4(h.columns.1.xyz, 0.03215); l.glowOut = V4(h.columns.2.xyz, l.glowOut.w); l.glowColor = V4(glow, screen?.1 ?? 0) }
        let radius: Float = ready.count > 1 ? 0.42 : 0.24
        if let q = near.first?.0 {
            let d = q.at - origin - mid, far = simd_length(d), z = d / far, x = simd_normalize(simd_cross(abs(z.z) > 0.95 ? V3(0, 1, 0) : V3(0, 0, 1), z)), y = simd_cross(z, x), k = max(1, (far * far - radius * radius).squareRoot() / radius) * 0.98, n = max(0.02, far - radius * 2.2), f = far + radius
            // seen from the lamp; depth in metres, so that softness can be told from it
            if far > radius * 1.6 { l.shade = float4x4(rows: [V4(x / radius, -simd_dot(x, mid) / radius), V4(y / radius, -simd_dot(y, mid) / radius), V4(-z / (f - n), (simd_dot(z, mid) + (far - n)) / (f - n)), V4(0, 0, 0, 1)]); _ = k } else { l.shade = float4x4(rows: [V4(x / radius, -simd_dot(x, mid) / radius), V4(y / radius, -simd_dot(y, mid) / radius), V4(-z / (3 * radius), simd_dot(z, mid) / (3 * radius) + 0.5), V4(0, 0, 0, 1)]) }
        }
        light = l
        let s = MTLRenderPassDescriptor(); s.depthAttachment.texture = shade; s.depthAttachment.loadAction = .clear; s.depthAttachment.clearDepth = 1; s.depthAttachment.storeAction = .store
        let q = c.makeRenderCommandEncoder(descriptor: Meter.mark(s, "hands shade"))!; q.label = "Hands' shadow"
        if !near.isEmpty {
            q.setDepthStencilState(below); q.setDepthBias(0.5, slopeScale: 1.5, clamp: 0.01)
            q.setRenderPipelineState(draw["handShade"]!); skins(q, coarse: !quality.fine)
            q.setRenderPipelineState(draw["stuffShade"]!); stuffs(q, nil)
            occluders?(q, l.shade * float4x4(V4(1, 0, 0, 0), V4(0, 1, 0, 0), V4(0, 0, 1, 0), V4(-origin, 1)))
        }
        q.endEncoding()
    }
    private func hand(_ i: Int) -> V3 { withUnsafeBytes(of: ready[i].0.bone) { ($0.load(fromByteOffset: 64, as: float4x4.self) * V4(0, 0, 0.08, 1)).xyz } }
    /// A movement made on a thing lies among the things; one in front of the eyes does not.
    var isClose: Bool { (poses.map(\.on).max() ?? 0) < 0.02 }

    private func skins(_ e: MTLRenderCommandEncoder, coarse: Bool) {
        let r = file.arrays[coarse || !quality.fine ? "list4" : "list"]!
        e.setVertexBuffer(data, offset: file.arrays["drawn"]!.at, index: 0); e.setVertexBuffer(data, offset: file.arrays["base"]!.at, index: 3)
        for i in ready.indices { seen(e, i); e.setVertexBuffer(live[turn], offset: i * file.points * 32, index: 1); e.drawIndexedPrimitives(type: .triangle, indexCount: r.count, indexType: .uint32, indexBuffer: data, indexBufferOffset: r.at) }
    }
    private(set) var drawn = 0
    /// The light and the lens for one hand; nil: a thing among the other things.
    private func seen(_ e: MTLRenderCommandEncoder, _ i: Int?) { var l = light; if let i { l.viewProj = l.viewProj * lens(i); if fore, i == 0 { l.from.w = 1 } }; e.setVertexBytes(&l, length: MemoryLayout<HandLight>.stride, index: 2) }
    private func stuffs(_ e: MTLRenderCommandEncoder, _ then: ((String) -> Void)?) {
        e.setVertexBuffer(data, offset: file.arrays["stuff"]!.at, index: 0); seen(e, nil)
        func one(_ n: String, _ m: float4x4, _ mid: float4x4? = nil, _ upper: float4x4? = nil) {
            guard let r = file.stuff[n] else { return }
            var t = HandThing(m: m, mid: mid ?? m, upper: upper ?? m, metal: V4(metal, 0)); e.setVertexBytes(&t, length: MemoryLayout<HandThing>.stride, index: 1); if then != nil { e.setFragmentBytes(&t, length: MemoryLayout<HandThing>.stride, index: 4); drawn += r[1] / 3 }
            e.drawIndexedPrimitives(type: .triangle, indexCount: r[1], indexType: .uint32, indexBuffer: data, indexBufferOffset: file.arrays["stufflist"]!.at + r[0] * 4)
        }
        if then != nil { for (n, m) in bench { var k = m; k.columns.3 -= V4(origin, 0); one("bench_" + n, k) } }
        if sleeve { for (i, (m, h, u)) in arms.enumerated() { seen(e, i); one("sleeve", m, h, u); one("shoulder", tops[i]) } }
        seen(e, 0)
        if let r = ready.first(where: { $0.right }), file.stuff["plaster"] != nil { var u = r.0; let m = withUnsafeBytes(of: &u.bone) { $0.load(fromByteOffset: 11 * MemoryLayout<float4x4>.stride, as: float4x4.self) }; one("plaster", m) }
        if goods, let n = shown { var m = held ?? lying; m.columns.3 -= V4(origin, 0); if held != nil || n == "phone" { one(n, m) } }
    }

    /// Draws them. Give the room (or block) first: its reflections, air and fog are used.
    func solids(_ e: MTLRenderCommandEncoder, _ r: Renderer, frame: MTLBuffer? = nil) {
        guard !ready.isEmpty else { return }
        drawn = triangles * ready.count
        if let q = room?.room { r.bind(q, e) }
        if let frame { e.setFragmentBuffer(frame, offset: 0, index: 1) }
        e.setDepthStencilState(write)
        e.setFragmentBytes(&light, length: MemoryLayout<HandLight>.stride, index: 3)
        for (i, p) in pictures.enumerated() { e.setFragmentTexture(p.texture, index: i) }
        e.setFragmentTexture(shade, index: 3); e.setFragmentTexture(airMap?.map ?? noAir, index: 4)
        e.setRenderPipelineState(draw["hand"]!); skins(e, coarse: false)
        e.setFragmentTexture(screen?.0 ?? dark, index: 0)
        e.setRenderPipelineState(draw["stuff"]!); stuffs(e) { _ in }
        r.count(drawn)
    }
}
