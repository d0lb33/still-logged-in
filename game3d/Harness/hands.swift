import CoreGraphics
import Foundation
import ImageIO
import Metal
import simd

// The hands alone, from the player's eye.   build/hands/hands OUT.png W H [key=value ...]
//   who=jules  clip=phone_hold  t=0.5   frames=12 step=0.0333 (a strip; sheet=6 puts them on one picture, six in a row)   frame=157 (steer: degrees + 120)
//   light=night|room|hall|phone   touch=0.7,0.4,1 (thumb)   pitch=-10 yaw=0 fov=62   zoom=x,z,degrees (looks closer at one place)   time=1   tier=light   relief=1  wet=0
//   scene=marlow at=x,y,z,yaw (stands in the theatre, lit by it)
@main struct Bench {
    static func main() throws {
        let a = CommandLine.arguments, out = a[1], w = Int(a[2])!, h = Int(a[3])!
        var o: [String: String] = [:]
        for p in a.dropFirst(4) { let k = p.split(separator: "=", maxSplits: 1).map(String.init); o[k[0]] = k.count > 1 ? k[1] : "1" }
        func nums(_ k: String) -> [Float] { (o[k] ?? "").split(separator: ",").compactMap { Float($0) } }
        func num(_ k: String, _ d: Float) -> Float { nums(k).first ?? d }
        let device = MTLCreateSystemDefaultDevice()!, library = try device.makeLibrary(URL: URL(fileURLWithPath: "build/hands/hands.metallib"))
        let r = try Renderer(device: device, library: library, pack: URL(fileURLWithPath: "packs/marlow"), output: .bgra8Unorm)
        let city = Shelf(device: device, queue: r.queue, folder: URL(fileURLWithPath: "packs/city")), film = try city.film(URL(fileURLWithPath: "packs/city/film.lut"))
        let t0 = CFAbsoluteTimeGetCurrent()
        let me = try HandModel(folder: URL(fileURLWithPath: o["pack"] ?? "packs/city/things/hands_\(o["who"] ?? "jules")"), device: device, queue: r.queue, library: library)
        print(String(format: "opened in %.0f ms", (CFAbsoluteTimeGetCurrent() - t0) * 1000))
        if o["tier"] == "light" { me.quality = .light }
        if o["fine"] == "0" { me.quality.fine = false }
        me.relief = num("relief", 1); me.wet = num("wet", 0.06)
        if o["list"] != nil { for (n, c) in me.clips.sorted(by: { $0.key < $1.key }) { print(n, c) }; return }

        // where the eye is
        var stand = matrix_identity_float4x4, room: Room?
        if o["scene"] == "marlow" {
            let q = nums("at"), y = q.count > 3 ? q[3] : 0; let name = o["room"] ?? "lobby"
            room = try r.open(name); r.rooms = [room!]
            stand = float4x4(V4(cos(y), -sin(y), 0, 0), V4(sin(y), cos(y), 0, 0), V4(0, 0, 1, 0), V4(q.count > 2 ? V3(q[0], q[1], q[2]) : V3(0, 3, 1.62), 1))
        }
        let eye = stand.columns.3.xyz, yaw = atan2(stand.columns.1.x, stand.columns.1.y)
        var shot = Shot(); shot.eye = eye; shot.yaw = yaw + num("yaw", 0) * .pi / 180; shot.pitch = num("pitch", 0) * .pi / 180; shot.fov = num("fov", 62)
        let z3 = nums("zoom"); if z3.count == 3 { shot.yaw = yaw + z3[0] * .pi / 180; shot.pitch = z3[1] * .pi / 180; shot.fov = z3[2] }
        let from = nums("cam"), to = nums("look")                    // cam=x,y,z look=x,y,z: somebody else's hands, seen from anywhere
        if from.count == 3, to.count == 3 { let e = V3(from[0], from[1], from[2]), d = V3(to[0], to[1], to[2]) - e; shot.eye = e; shot.yaw = atan2(d.x, d.y); shot.pitch = atan2(d.z, (d.x * d.x + d.y * d.y).squareRoot()) }
        shot.gain = num("gain", 1)
        me.place = stand; me.closer = num("closer", 0)
        let clip = o["clip"] ?? "phone_hold"

        // the thing each movement is made for
        func turn(_ ax: V3, _ d: Float) -> float4x4 { float4x4(simd_quatf(angle: d * .pi / 180, axis: ax)) }
        func at(_ x: Float, _ y: Float, _ z: Float) -> float4x4 { var m = matrix_identity_float4x4; m.columns.3 = V4(x, y, z, 1); return m }
        let X = V3(1, 0, 0), Y = V3(0, 1, 0), Z = V3(0, 0, 1)
        var base = matrix_identity_float4x4, dress: (Float) -> [(String, float4x4)] = { _ in [] }
        switch clip {
        case "key_turn": base = stand * at(0.10, 0.46, -0.32); dress = { a in [("door", base * at(-0.3, 0, 0)), ("lock", base * turn(Y, a))] }
        case "door_push": let m = stand * at(0.12, 0.52, -0.22); me.moves = { a in m * at(0.33, 0, 0) * turn(Z, -a * 48) * at(-0.33, 0, 0) }; dress = { _ in [("door", me.thing * at(-0.05, 0, 0))] }
        case "handle_pull": let m = stand * at(0.13, 0.50, -0.38); me.moves = { a in m * at(0.45, 0.05, 0) * turn(Z, max(0, a - 1) * 13) * at(-0.45, -0.05, 0) }; dress = { a in [("door", me.thing * at(-0.1, 0.085, 0)), ("handle", me.thing * at(0, 0.05, 0) * turn(X, -min(1, a) * 28.7) * at(0, -0.05, 0) * turn(Y, 90))] }
        case "steer", "drive": base = stand * float4x4(V4(1, 0, 0, 0), V4(0, 0.4067, 0.9135, 0), V4(0, -0.9135, 0.4067, 0), V4(0, 0.442, -0.302, 1)); dress = { a in [("wheel", base * turn(Z, -a))] }
        case "gear_push": base = stand * at(0.34, 0.36, -0.504); dress = { a in [("gear", base * at(0, 0, -0.16) * turn(X, -a * 9) * at(0, 0, 0.16))] }
        case "brake_down": base = stand * at(0.315, 0.05, -0.62); dress = { a in [("brake", base * at(0, -0.198, 0) * turn(X, -a) * at(0, 0.198, 0) * turn(X, -90))] }
        case "window_down": base = stand * float4x4(V4(0, 1, 0, 0), V4(0, 0, 1, 0), V4(1, 0, 0, 0), V4(-0.42, 0.28, -0.60, 1)); dress = { a in [("crank", base * turn(Z, a + 34.4) * at(0, 0, 0) * turn(Z, 0) * at(0.093, 0, 0))] }
        case "phone_pick": base = stand * at(0.05, 0.42, -0.42); dress = { _ in [("desk", base)] }
        default: break
        }
        me.thing = base

        // light: a lamp of one watt throws 0.1013 on a white wall at a metre
        func lamp(_ p: V3, _ watt: Float, _ size: Float, _ c: V3) -> FaceLamp { FaceLamp(at: from.count == 3 && to.count == 3 ? shot.eye + V3(cos(shot.yaw) * p.x + sin(shot.yaw) * p.y, cos(shot.yaw) * p.y - sin(shot.yaw) * p.x, p.z) : (stand * V4(p, 1)).xyz, color: (c * watt * 0.1013), size: size) }
        switch o["light"] ?? "night" {
        case "room": me.even = V3(0.055, 0.047, 0.038); me.lamps = [lamp(V3(-0.75, -0.35, 1.05), 42, 0.28, V3(1, 0.78, 0.55)), lamp(V3(1.8, 1.4, 0.9), 30, 0.35, V3(1, 0.70, 0.42))]; me.glow = V3(0.05, 0.055, 0.065)
        case "hall": me.lamps = []; me.glow = V3(0.36, 0.48, 0.66)
        case "phone": me.even = V3(repeating: 0.0015); me.glow = V3(0.30, 0.36, 0.44) * 0.6
        case "day": me.even = V3(0.10, 0.11, 0.12); me.lamps = [lamp(V3(-1.6, -0.4, 1.4), 90, 0.8, V3(1, 0.96, 0.9))]
        default: me.even = V3(0.0045, 0.006, 0.0085); me.lamps = [lamp(V3(-1.7, -0.1, 1.8), 34, 0.14, V3(1, 0.52, 0.18)), lamp(V3(1.7, 0.2, 0.9), 9, 0.3, V3(0.45, 0.62, 1))]; me.glow = V3(0.20, 0.24, 0.29)
        }
        if let room { me.room = (room, Int(num("probe", 0)), num("fill", 1)) }
        let k = nums("glow"); if k.count == 3 { me.glow = V3(k[0], k[1], k[2]) }
        let shown = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm_srgb, width: 128, height: 278, mipmapped: false), sheet = device.makeTexture(descriptor: shown)!
        var px = [UInt8](repeating: 255, count: 128 * 278 * 4)                                             // a list of messages, roughly
        for y in 0..<278 { for x in 0..<128 { var c: (UInt8, UInt8, UInt8) = (18, 22, 30); let row = (y - 34) / 27, in_ = (y - 34) % 27; if y > 34, row < 8, in_ > 3 { let left = row % 3 != 1, x0 = left ? 7 : 40, x1 = left ? 86 - (row * 13) % 30 : 121; if x > x0, x < x1 { c = left ? (52, 58, 70) : (36, 92, 150); if in_ % 7 == 3, x > x0 + 6, x < x1 - 9 - (in_ * 5) % 17 { c = (205, 210, 218) } } }; if y < 26 { c = (30, 35, 46) }; if y > 250 { c = (34, 40, 52) }; let i = (y * 128 + x) * 4; (px[i], px[i + 1], px[i + 2]) = c } }
        sheet.replace(region: MTLRegionMake2D(0, 0, 128, 278), mipmapLevel: 0, withBytes: px, bytesPerRow: 512)
        me.screen = (sheet, num("screen", o["light"] == "room" ? 0.9 : 0.5))

        func make(_ f: MTLPixelFormat, _ x: Int, _ y: Int, samples: Int = 1, shared: Bool = false) -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: f, width: x, height: y, mipmapped: false)
            if samples > 1 { d.textureType = .type2DMultisample; d.sampleCount = samples }
            d.usage = samples > 1 ? .renderTarget : [.renderTarget, .shaderRead]; d.storageMode = shared ? .shared : samples > 1 ? .memoryless : .private
            return device.makeTexture(descriptor: d)!
        }
        let ms = make(r.hdr, w, h, samples: 4), z = make(.depth32Float, w, h, samples: 4), color = make(r.hdr, w, h), target = make(.bgra8Unorm, w, h, shared: true), bloom = (1...6).map { make(r.hdr, w >> $0, h >> $0) }
        let lens = Renderer.lens(shot, aspect: Float(w) / Float(h))
        var f = Frame()
        f.viewProj = lens.viewProj; f.eye = V4(shot.eye, 1); f.right = V4(lens.right, lens.scale.x); f.ahead = V4(lens.ahead, lens.scale.y); f.fwd = V4(lens.fwd, -100); f.up = V4(lens.up, 0)
        f.look = V4(0, num("bloom", 0.03), num("grain", 0), 0); f.mood = V4(0, 0, 0, shot.gain); f.size = V4(Float(w), Float(h), 1 / Float(w), 1 / Float(h))
        let fb = device.makeBuffer(bytes: &f, length: MemoryLayout<Frame>.stride, options: .storageModeShared)!, bare = o["bare"] != nil
        let empty = (try? r.open("lobby")), night = V3(0.004, 0.005, 0.007)
        func picture(grade: Bool = true) -> Double {
            me.bench = bare ? [] : dress(me.act)
            let c = r.queue.makeCommandBuffer()!
            me.prepare(c, viewProj: lens.viewProj)
            let p = MTLRenderPassDescriptor()
            p.colorAttachments[0].texture = ms; p.colorAttachments[0].resolveTexture = color; p.colorAttachments[0].loadAction = .clear; p.colorAttachments[0].storeAction = .multisampleResolve
            p.colorAttachments[0].clearColor = MTLClearColor(red: Double(night.x), green: Double(night.y), blue: Double(night.z), alpha: 1)
            p.depthAttachment.texture = z; p.depthAttachment.loadAction = .clear; p.depthAttachment.clearDepth = 0; p.depthAttachment.storeAction = .dontCare
            let e = c.makeRenderCommandEncoder(descriptor: p)!
            var flag: UInt32 = 0
            e.setVertexBuffer(fb, offset: 0, index: 1); e.setFragmentBuffer(fb, offset: 0, index: 1); e.setVertexBytes(&flag, length: 4, index: 2); e.setDepthStencilState(r.depthWrite)
            if let q = room ?? empty { r.bind(q, e) }
            if let room { for (look, name) in [(Room.Look.solid, "solid"), (.cut, "cut"), (.glow, "glow")] { e.setRenderPipelineState(r.states[name]!); r.geometry(room, e, f.viewProj, paint: true) { $0.look == look } } }
            me.solids(e, r, frame: fb); e.endEncoding()
            func full(_ name: String, _ t: MTLTexture, load: MTLLoadAction = .dontCare, _ body: (MTLRenderCommandEncoder) -> Void) {
                let d = MTLRenderPassDescriptor(); d.colorAttachments[0].texture = t; d.colorAttachments[0].loadAction = load; d.colorAttachments[0].storeAction = .store
                let e = c.makeRenderCommandEncoder(descriptor: d)!; e.setRenderPipelineState(r.states[name]!); e.setFragmentBytes(&f, length: MemoryLayout<Frame>.stride, index: 1); body(e)
                e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3); e.endEncoding()
            }
            if grade {
                let k: [Float] = [0.36, 0.14, 0.18, 0.10, 0.12, 0.10]
                for (i, t) in bloom.enumerated() { full("down", t) { e in var first = UInt32(i == 0 ? 1 : 0); e.setFragmentBytes(&first, length: 4, index: 0); e.setFragmentTexture(i == 0 ? color : bloom[i - 1], index: 0) } }
                for i in stride(from: 4, through: 0, by: -1) { full("up", bloom[i], load: .load) { e in var w = i == 4 ? k[5] : 1; e.setFragmentBytes(&w, length: 4, index: 0); e.setFragmentTexture(bloom[i + 1], index: 0); e.setBlendColor(red: k[i], green: k[i], blue: k[i], alpha: 1) } }
                full("film", target) { e in e.setFragmentTexture(color, index: 0); e.setFragmentTexture(bloom[0], index: 1); e.setFragmentTexture(film, index: 2); e.setFragmentTexture(film, index: 3) }
            }
            c.commit(); c.waitUntilCompleted()
            if let e = c.error { print("chip:", e) }
            return (c.gpuEndTime - c.gpuStartTime) * 1000
        }
        // from=clip: comes out of that one's end, so that joins can be looked at
        if let f = o["from"] { me.play(f); me.update(0); me.seek(me.clips[f]?.loop == true ? 0.5 : 99); for _ in 0..<30 { me.update(1 / 60) } }
        let tq = nums("touch"); if tq.count == 3 { me.touch = HandTouch(at: SIMD2(tq[0], tq[1]), down: tq[2]) }
        // clip=drive: the wheel goes round to turn=degrees in take= seconds, stays a second and comes back
        let most = num("turn", 420), take = num("take", 2); var clock: Float = 0
        func wheelAt(_ t: Float) -> Float { func s(_ x: Float) -> Float { simd_smoothstep(0, 1, x) }; return most * .pi / 180 * (s((t - 0.2) / take) - s((t - take - 1.2) / take)) }
        func go(_ dt: Float) { if clip == "drive" { clock += dt; me.wheel(wheelAt(clock), dt); if let l = o["lever"], abs(clock - num("when", 0.4)) < dt * 0.6 { me.reach(for: l, at: stand * at(0.37, 0.40, -0.52)) } } else { me.update(dt) } }
        if let n = nums("frame").first { me.scrub(clip, n) } else { me.play(clip, then: o["then"]) }
        me.update(0); if o["from"] != nil { } else if o["frame"] == nil { me.seek(num("t", 0)) } else { me.seek(num("frame", 0) / 60) }; me.update(0); if clip == "drive" { for _ in 0..<Int(num("t", 0) * 60 + 1) { go(1 / 60) } }; if tq.count == 3 { for _ in 0..<60 { me.update(1 / 60) } }
        for _ in 0..<6 { _ = picture(grade: false); usleep(60000) }
        if o["time"] != nil {
            var cpu = 0.0
            let all = (0..<240).map { _ -> Double in let c0 = CFAbsoluteTimeGetCurrent(); go(1 / 60); cpu += CFAbsoluteTimeGetCurrent() - c0; return picture(grade: false) }.sorted()
            print(String(format: "chip: %.3f ms in the middle, %.3f best, %.3f worst of 240; processor %.3f ms; %d triangles; %.1f MB", all[120], all[0], all[239], cpu / 240 * 1000, me.drawn, Double(me.bytes) / 1e6)); return
        }
        let n = Int(num("frames", 1)), step = num("step", 1 / 30), wide = Int(num("sheet", 0))
        var tiles: [[UInt8]] = []
        for i in 0..<n {
            if i > 0 { let k = max(1, Int((step * 60).rounded())); for _ in 0..<k { if o["frame"] != nil { me.scrub(clip, num("frame", 0) + Float(i) * num("by", 10)); me.update(1 / 60) } else { go(step / Float(k)) } } }
            _ = picture()
            var q = [UInt8](repeating: 0, count: w * h * 4); target.getBytes(&q, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
            if wide > 0 { tiles.append(q) } else { save(q, w, h, n == 1 ? out : out.replacingOccurrences(of: ".png", with: String(format: "-%02d.png", i))) }
        }
        if wide > 0 {
            let rows = (n + wide - 1) / wide; var big = [UInt8](repeating: 0, count: w * wide * h * rows * 4)
            for (i, t) in tiles.enumerated() { let x = i % wide, y = i / wide; for l in 0..<h { let d = ((y * h + l) * w * wide + x * w) * 4; big.replaceSubrange(d..<d + w * 4, with: t[(l * w * 4)..<((l + 1) * w * 4)]) } }
            save(big, w * wide, h * rows, out)
        }
        print(out, me.drawn, "triangles", "act", me.act); if o["debug"] != nil { print(me.debug) }
    }
    static func save(_ data: [UInt8], _ w: Int, _ h: Int, _ path: String) {
        var px = data
        let c = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
        let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, "public.png" as CFString, 1, nil)!
        CGImageDestinationAddImage(d, c.makeImage()!, nil); CGImageDestinationFinalize(d)
    }
}
