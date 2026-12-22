import CoreGraphics
import Foundation
import ImageIO
import Metal
import simd

// One head alone, close, in the light of a car at night.   build/faces/face OUT.png W H [key=value ...]
//   people=build/faces/sam  light=seat|dash|soft|lamp|sweep  view=seatclose|seat|game|front|q|side|mouth|eyes|oneeye|brow
//   s=jawOpen:0.4,mouthSmile:0.6   look=yaw,pitch   turn=yaw,pitch,roll   wet=0.22   sss=uv|pre|none   tier=light
//   line=s.c.seven (says it, OUT is a folder: 30 pictures a second, or fps=60)   mirror=1 (lights and eye from his right)
//   frames=12 step=0.0333 (a strip of pictures)   from=0 (seconds)   car=1 (the Halden round the head)   time=1 (how long the chip took)
@main struct Bench {
    static func main() throws {
        let a = CommandLine.arguments, out = a[1], w = Int(a[2])!, h = Int(a[3])!
        var o: [String: String] = [:]
        for p in a.dropFirst(4) { let k = p.split(separator: "=", maxSplits: 1).map(String.init); o[k[0]] = k.count > 1 ? k[1] : "1" }
        func nums(_ k: String) -> [Float] { (o[k] ?? "").split(separator: ",").compactMap { Float($0) } }
        let device = MTLCreateSystemDefaultDevice()!, library = try device.makeLibrary(URL: URL(fileURLWithPath: o["lib"] ?? "build/faces/face.metallib"))
        let r = try Renderer(device: device, library: library, pack: URL(fileURLWithPath: "packs/marlow"), output: .bgra8Unorm)
        let city = Shelf(device: device, queue: r.queue, folder: URL(fileURLWithPath: "packs/city")), film = try city.film(URL(fileURLWithPath: "packs/city/film.lut"))
        let sam = try FaceModel(folder: URL(fileURLWithPath: o["people"] ?? "build/faces/sam"), device: device, queue: r.queue, library: library)
        if o["tier"] == "light" { sam.quality = .light }
        if let s = o["sss"] { sam.quality.scatter = s == "uv" ? 2 : s == "pre" ? 1 : 0 }
        if let g = nums("gather").first { sam.quality.gather = Int(g) }
        if let g = nums("hair").first { sam.quality.hair = g }
        if let g = nums("thin").first { sam.quality.thinnest = g }
        if let g = nums("detail").first { sam.quality.detail = Int(g) }
        if let g = nums("wet").first { sam.wet = g }
        if o["bare"] != nil { sam.glasses = false }
        for p in (o["s"] ?? "").split(separator: ",") {
            let k = p.split(separator: ":"), v = Float(k[1])!, n = String(k[0])
            for q in sam.shapes.indices where sam.shapes[q] == n || sam.shapes[q] == n + "_L" || sam.shapes[q] == n + "_R" { sam.weights[q] = v }
        }
        let l = nums("look"); if l.count == 2 { sam.look(yaw: l[0], pitch: l[1]) }
        let gz = nums("gaze"); if gz.count == 2 { sam.gaze = SIMD2(gz[0], gz[1]) }
        let t = nums("turn").map { $0 * .pi / 180 }
        if t.count == 3 { sam.turn = simd_quatf(angle: t[0], axis: V3(0, 0, 1)) * simd_quatf(angle: -t[1], axis: V3(1, 0, 0)) * simd_quatf(angle: t[2], axis: V3(0, 1, 0)) }
        if o["car"] != nil {
            let car = try Room("halden", sort: .thing, shelf: city, maker: r.maker)
            var seat = matrix_identity_float4x4; seat.columns.3 = V4(-0.36, 0.19, 1.18, 1)
            let base = seat.inverse
            sam.sit(r, car, seat: seat)
            sam.occluders = { e, m in r.geometry(car, e, m, level: 1, base: base) { $0.look == .solid } }
        }

        // where we look from: place, aim, millimetres of lens on a picture 36 mm tall
        let views: [String: (V3, V3, Float)] = ["seat": (V3(0.52, -0.52, 0.03), V3(0, 0.035, -0.012), 85), "seatclose": (V3(0.52, -0.52, 0.03), V3(0.005, 0.01, -0.025), 120), "front": (V3(0, -1.35, -0.005), V3(0, 0, -0.03), 120),
            "q": (V3(0.80, -1.05, 0.03), V3(0, 0.03, -0.03), 115), "side": (V3(1.35, 0.03, 0), V3(0, 0.075, -0.03), 115), "mouth": (V3(0.42, -0.62, -0.03), V3(0, 0, -0.072), 260), "mouthf": (V3(0, -0.75, -0.05), V3(0, 0, -0.075), 260),
            "eyes": (V3(0.10, -0.8, 0.02), V3(0.012, 0, 0), 260), "oneeye": (V3(0.20, -0.55, 0.02), V3(0.032, 0.01, 0), 420), "brow": (V3(0.32, -0.62, 0.06), V3(0.006, 0, 0.022), 230), "throat": (V3(0.45, -1.1, -0.08), V3(0, 0.05, -0.12), 170), "smile": (V3(0.36, -0.62, -0.01), V3(0.012, 0, -0.04), 200),
            "lips": (V3(0.52, -0.52, 0.03), V3(0.004, 0, -0.018), 112), "behind": (V3(0.0, 1.35, 0.02), V3(0, 0.09, -0.04), 95)]
        let v = o["view"] ?? "seatclose"
        var shot = Shot(), aim = V3(0, 0, -0.03)
        if v == "game" { shot.eye = V3(0.70, -0.02, 0); shot.fov = nums("fov").first ?? 62 }                // from the driver's seat, as wide as the game
        else { let q = views[v]!; shot.eye = q.0; aim = q.1; shot.fov = 2 * atan(18 / q.2 * (w < h ? Float(w) / Float(h) : 1)) * 180 / .pi }
        if o["mirror"] != nil { shot.eye.x *= -1; aim.x *= -1 }
        let d = aim - shot.eye
        shot.yaw = atan2(d.x, d.y); shot.pitch = atan2(d.z, simd_length(SIMD2(d.x, d.y)))
        if let g = nums("gain").first { shot.gain = g }

        // lights, as Blender counts them: a lamp of one watt throws 0.1013 on a white wall at one metre (measured, build/faces/tmp/cal.py)
        func lamp(_ p: V3, _ watt: Float, _ size: Float, _ c: V3, inside: Bool = false) -> FaceLamp { FaceLamp(at: p, color: c * watt * 0.1013, size: size, inside: inside) }
        let night = V3(0.0035, 0.005, 0.0075), sodium = V3(1, 0.52, 0.18), glow = lamp(V3(0.28, -0.70, -0.36), 0.55, 0.14, V3(0.55, 0.85, 0.75), inside: true)
        func light(_ t: Float) {
            sam.even = night
            switch o["light"] ?? "seat" {
            case "dash": sam.lamps = [glow]
            case "lamp": sam.lamps = [lamp(V3(0.75, -1.9, 1.15), 46, 0.16, sodium)]
            case "soft": sam.even = V3(repeating: 0.02); sam.lamps = [lamp(V3(-1.2, -1.6, 1.0), 30, 0.7, V3(1, 0.93, 0.85)), lamp(V3(1.6, -0.6, 0.4), 8, 0.6, V3(0.75, 0.85, 1))]
            case "sweep":                                                                                 // 13 m/s down a street with a lamp every 26 m on his side, and the other side's between
                sam.lamps = [glow] + (-3...3).flatMap { k -> [FaceLamp] in
                    let y = -(Float(k) * 26) + 13 * t
                    return [FaceLamp(at: V3(-3.4, y, 6.2), color: V3(1, 0.5, 0.17) * 47, size: 0.3), FaceLamp(at: V3(8.2, y + 13, 6.2), color: V3(1, 0.5, 0.17) * 47, size: 0.3)]
                }
            default: sam.lamps = [lamp(V3(0.75, -1.9, 1.15), 46, 0.16, sodium), lamp(V3(-1.3, 0.25, 0.55), 16, 0.12, V3(1, 0.55, 0.22)), glow]
            }
            if o["mirror"] != nil { for i in sam.lamps.indices { sam.lamps[i].at.x *= -1 } }
        }

        func make(_ f: MTLPixelFormat, _ x: Int, _ y: Int, samples: Int = 1, shared: Bool = false) -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: f, width: x, height: y, mipmapped: false)
            if samples > 1 { d.textureType = .type2DMultisample; d.sampleCount = samples }
            d.usage = samples > 1 ? .renderTarget : [.renderTarget, .shaderRead]; d.storageMode = shared ? .shared : samples > 1 ? .memoryless : .private
            return device.makeTexture(descriptor: d)!
        }
        let ms = make(r.hdr, w, h, samples: 4), z = make(.depth32Float, w, h, samples: 4), color = make(r.hdr, w, h), target = make(.bgra8Unorm, w, h, shared: true), bloom = (1...6).map { make(r.hdr, w >> $0, h >> $0) }
        let lens = Renderer.lens(shot, aspect: Float(w) / Float(h)), pixel = 2 / (lens.scale.y * Float(h))
        var f = Frame()
        f.eye = V4(shot.eye, 1); f.look = V4(0, nums("bloom").first ?? 0.03, nums("grain").first ?? 0, 0); f.mood = V4(0, 0, 0, shot.gain); f.size = V4(Float(w), Float(h), 1 / Float(w), 1 / Float(h))

        func picture(_ t: Float, grade: Bool = true) -> Double {
            light(t); sam.clock?.start()
            let c = r.queue.makeCommandBuffer()!
            sam.prepare(c, view: FaceView(viewProj: lens.viewProj, eye: shot.eye, pixel: pixel), time: t)
            let p = MTLRenderPassDescriptor()
            p.colorAttachments[0].texture = ms; p.colorAttachments[0].resolveTexture = color; p.colorAttachments[0].loadAction = .clear; p.colorAttachments[0].storeAction = .multisampleResolve
            p.colorAttachments[0].clearColor = MTLClearColor(red: Double(night.x), green: Double(night.y), blue: Double(night.z), alpha: 1)
            p.depthAttachment.texture = z; p.depthAttachment.loadAction = .clear; p.depthAttachment.clearDepth = 0; p.depthAttachment.storeAction = .dontCare
            sam.clock?.render(p, "picture")
            let e = c.makeRenderCommandEncoder(descriptor: p)!
            sam.solids(e); sam.clear(e); e.endEncoding()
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
        let from = nums("from").first ?? 0, step = nums("step").first ?? 1 / 30, n = Int(nums("frames").first ?? 1)
        for _ in 0..<6 { _ = picture(from, grade: false); usleep(60000) }                                  // let the pictures of the skin arrive
        if o["time"] != nil {
            sam.clock = FaceClock(device)
            var best: [(String, Double, Double)] = []
            let all = (0..<240).map { i -> Double in
                let t = picture(from + Float(i) / 60, grade: false), k = sam.clock!.read()
                best = best.count == k.count ? zip(best, k).map { ($0.0, min($0.1, $1.1), min($0.2, $1.2)) } : k
                return t
            }.sorted()
            print(best.map { String(format: "%@ %.3f+%.3f", $0.0, $0.1, $0.2) }.joined(separator: "  "))
            print(String(format: "chip: %.3f ms in the middle, %.3f best, %.3f worst of 240; %d triangles in all passes; %.1f MB", all[60], all[0], all[119], sam.triangles, Double(sam.memory) / 1e6)); return
        }
        if let id = o["line"] {
            let lips = try Lips(contentsOf: URL(fileURLWithPath: "Slice/lips.json")), fps = Int(nums("fps").first ?? 30), end = lips.end(id), many = Int((end + lips.lead) * Double(fps))
            try FileManager.default.createDirectory(atPath: out, withIntermediateDirectories: true)
            for i in 0..<many {
                for k in 0..<(60 / fps) { sam.take(lips.pose(id, at: Double(i) / Double(fps) + Double(k - 60 / fps + 1) / 60 - lips.lead), channels: lips.channels, toward: shot.eye, dt: 1 / 60) }
                _ = picture(Float(i) / Float(fps)); save(target, w, h, "\(out)/\(String(format: "%04d", i + 1)).png")
            }
            print(many, "pictures"); return
        }
        for i in 0..<n {
            _ = picture(from + Float(i) * step)
            save(target, w, h, n == 1 ? out : out.replacingOccurrences(of: ".png", with: String(format: "-%02d.png", i)))
        }
        print(String(format: "%@  %d triangles  %.1f MB", out, sam.triangles, Double(sam.memory) / 1e6))
    }
    static func save(_ t: MTLTexture, _ w: Int, _ h: Int, _ path: String) {
        var px = [UInt8](repeating: 0, count: w * h * 4)
        t.getBytes(&px, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
        let c = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
        let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, "public.png" as CFString, 1, nil)!
        CGImageDestinationAddImage(d, c.makeImage()!, nil); CGImageDestinationFinalize(d)
    }
}
