import AVFoundation
import MetalKit
import SwiftUI

private struct BackU { var right = V4(), up = V4(), fwd = V4(), what = V4(), low = V4(), high = V4() }

/// How he is lit.
enum Light: String, CaseIterable, Identifiable {
    case seat = "Car, at night", drive = "Driving past lamps", dash = "Dashboard only", studio = "Studio", day = "Flat daylight"
    var id: String { rawValue }
}

/// Something he can say: a line of the game, or one typed in here.
struct Line: Identifiable, Hashable {
    var id: String, words: String, sound: URL, face: URL?, story = false, seconds: Double
}

/// The person, the camera, the light and the voice. All of it on the main thread; the chip does the rest.
final class Puppet: NSObject, ObservableObject, MTKViewDelegate {
    // what the panel changes
    @Published var light = Light.seat
    @Published var bright: Float = 0          // stops
    @Published var warm: Float = 0.8
    @Published var lampAt = SIMD2<Float>(-21, 26)     // degrees round him from the front, and up
    @Published var wet: Float = 0.22
    @Published var glasses = true
    @Published var old = false
    @Published var lookAtMe = true
    @Published var idle = true
    @Published var lips: Float = 1
    @Published var head: Float = 1
    @Published var extra: [String: Float] = [:]
    @Published var speed: Float = 1
    // what it shows
    @Published private(set) var line: Line?
    @Published private(set) var at: Double = 0
    @Published private(set) var playing = false
    @Published private(set) var cost = ""
    @Published private(set) var busy: String?
    @Published private(set) var trouble: String?
    @Published var lines: [Line] = []

    let device = MTLCreateSystemDefaultDevice()!, project: URL, r: Renderer, sam: FaceModel
    private let film: MTLTexture, back: MTLRenderPipelineState, still: MTLDepthStencilState, gate = DispatchSemaphore(value: 3)
    private var size = SIMD2<Int>(0, 0), ms, z, color: MTLTexture!, bloom: [MTLTexture] = []
    private var book: Lips?, own: Lips?, player: AVAudioPlayer?, u = 0.0, clock = 0.0, last = CACurrentMediaTime(), said = false
    private var shown: [String: Float] = [:], soft: Float = 0, chip = 0.0, frames = 0, since = CACurrentMediaTime(), drawnAt = 0.0
    // camera: round the head
    var round = SIMD2<Float>(-45, 2), far: Float = 0.74, zoom: Float = 0.95, aim = V3(0, 0.02, -0.03)

    static let places = Bundle.main.resourceURL!
    override init() {
        let r0 = Self.places
        project = URL(fileURLWithPath: try! String(contentsOf: r0.appendingPathComponent("project"), encoding: .utf8).trimmingCharacters(in: .whitespacesAndNewlines))
        let library = try! device.makeLibrary(URL: r0.appendingPathComponent("sandbox.metallib"))
        r = try! Renderer(device: device, library: library, pack: r0, output: .bgra8Unorm)
        film = try! Shelf(device: device, queue: r.queue, folder: r0).film(r0.appendingPathComponent("film.lut"))
        sam = try! FaceModel(folder: r0.appendingPathComponent("sam"), device: device, queue: r.queue, library: library)
        let d = MTLRenderPipelineDescriptor(); d.vertexFunction = library.makeFunction(name: "backVertex"); d.fragmentFunction = library.makeFunction(name: "backFragment"); d.rasterSampleCount = 4; d.colorAttachments[0].pixelFormat = r.hdr; d.depthAttachmentPixelFormat = .depth32Float
        back = try! device.makeRenderPipelineState(descriptor: d)
        let k = MTLDepthStencilDescriptor(); k.depthCompareFunction = .always; still = device.makeDepthStencilState(descriptor: k)!
        super.init()
        book = try? Lips(contentsOf: r0.appendingPathComponent("lips.json"))
        gather()
    }

    // MARK: what he can say

    private struct Said: Decodable { struct W: Decodable { var text: String }; var who: String, seconds: Double, words: [W] }
    private static let safe: Set<String> = ["s.breath", "s.anyway", "s.tv", "s.clock", "s.garden", "s.hospital", "s.quay", "s.market", "s.fair", "s.parked", "s.quiet", "s.light", "s.gentle"]
    let mine = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("Sam sandbox")
    func gather() {
        var l: [Line] = []
        for f in ((try? FileManager.default.contentsOfDirectory(at: mine, includingPropertiesForKeys: [.creationDateKey])) ?? []).filter({ $0.pathExtension == "txt" }).sorted(by: { $0.lastPathComponent > $1.lastPathComponent }) {
            let b = f.deletingPathExtension(), s = b.appendingPathExtension("m4a"), j = b.appendingPathExtension("json")
            guard FileManager.default.fileExists(atPath: j.path), let p = try? AVAudioPlayer(contentsOf: s) else { continue }
            l.append(Line(id: b.lastPathComponent, words: (try? String(contentsOf: f, encoding: .utf8)) ?? "", sound: s, face: j, seconds: p.duration))
        }
        if let d = try? Data(contentsOf: Self.places.appendingPathComponent("voices.json")), let v = try? JSONDecoder().decode([String: Said].self, from: d) {
            l += v.filter { $0.value.who == "Sam" }.map { k, s in Line(id: k, words: s.words.isEmpty ? "(a breath)" : s.words.map(\.text).joined(separator: " "), sound: Self.places.appendingPathComponent("voice/\(k).m4a"), face: nil, story: !Self.safe.contains(k), seconds: s.seconds) }.sorted { $0.words < $1.words }
        }
        lines = l
    }

    func say(_ l: Line) {
        own = l.face.flatMap { try? Lips(contentsOf: $0) }
        player = try? AVAudioPlayer(contentsOf: l.sound); player?.enableRate = true; player?.prepareToPlay()
        line = l; u = -0.5; said = false; playing = true
    }
    func toggle() {
        guard let l = line else { return }
        if !playing, u >= end - 0.02 { say(l); return }
        playing.toggle()
        if playing { if u > 0, u < (player?.duration ?? 0) { player?.currentTime = u; player?.play(); said = true } } else { player?.pause() }
    }
    func scrub(_ t: Double) { playing = false; player?.pause(); u = t; said = t > 0; at = t }
    private var script: (Lips, String)? { line.flatMap { l in l.face != nil ? own.map { ($0, "line") } : book.map { ($0, l.id) } } }
    var end: Double { script.map { $0.0.end($0.1) } ?? 0 }

    /// The studio on this Mac says it, then the face is worked out from the sound.
    func make(_ text: String) {
        guard busy == nil, !text.trimmingCharacters(in: .whitespaces).isEmpty else { return }
        busy = "Asking the voice studio"; trouble = nil
        let b = mine.appendingPathComponent(String(Int(Date().timeIntervalSince1970))), p = Process(), o = Pipe(), e = Pipe()
        try? FileManager.default.createDirectory(at: mine, withIntermediateDirectories: true)
        p.executableURL = URL(fileURLWithPath: "/opt/miniconda3/bin/python3"); p.currentDirectoryURL = project
        p.arguments = ["tools/audio/say.py", b.path, text]; p.standardOutput = o; p.standardError = e
        p.environment = ProcessInfo.processInfo.environment.merging(["PATH": "/opt/miniconda3/bin:/opt/homebrew/bin:/usr/bin:/bin"]) { $1 }
        o.fileHandleForReading.readabilityHandler = { h in if let s = String(data: h.availableData, encoding: .utf8)?.split(separator: "\n").last { DispatchQueue.main.async { if self.busy != nil { self.busy = String(s) } } } }
        p.terminationHandler = { q in
            let why = String(data: e.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8)?.split(separator: "\n").last.map(String.init)
            DispatchQueue.main.async {
                o.fileHandleForReading.readabilityHandler = nil; self.busy = nil
                guard q.terminationStatus == 0 else { self.trouble = why ?? "That did not work."; return }
                try? text.write(to: b.appendingPathExtension("txt"), atomically: true, encoding: .utf8)
                self.gather(); if let l = self.lines.first(where: { $0.id == b.lastPathComponent }) { self.say(l) }
            }
        }
        do { try p.run() } catch { busy = nil; trouble = error.localizedDescription }
    }

    // MARK: each picture

    /// Moves everything on by `dt` seconds.
    func step(_ dt: Double, silent: Bool = false) {
        clock += dt
        if playing, let q = player {
            u += dt * Double(speed); q.rate = speed
            if !silent {
                if !said, u >= 0 { said = true; q.currentTime = max(0, u); q.play() }
                if q.isPlaying, abs(q.currentTime - u) < 0.3 { u += (q.currentTime - u) * 0.2 }
            }
            if u >= end { playing = false }
        }
        if abs(at - u) > 0.03 { at = u }
        for k in Set(extra.keys).union(shown.keys) { let w = extra[k] ?? 0; shown[k] = (shown[k] ?? 0) + (w - (shown[k] ?? 0)) * Float(1 - exp(-dt / 0.07)) }

        // the script
        var w = [String: Float]()
        if let (l, id) = script, playing || u > -0.5 && u < end { let v = l.face(.init(id: id, zero: clock - u, cut: nil), now: clock); for (n, x) in zip(l.channels, v) { w[n] = x } }
        else if idle, let b = book { for (n, x) in zip(b.channels, b.idle(at: clock)) { w[n] = x } }
        for n in w.keys where n.hasPrefix("mouth") || n.hasPrefix("jaw") || n.hasPrefix("tongue") { w[n]! *= lips }
        for (i, n) in sam.shapes.enumerated() { sam.weights[i] = min(1, max(0, (w[n] ?? 0) + (shown[n] ?? 0))) }

        // the head, and where he looks: at the lens as much as the script says
        let eye = place, meet = lookAtMe ? max(w["meet"] ?? 0, line == nil || u >= end ? 0.75 : 0) : 0
        soft += (meet - soft) * Float(1 - exp(-dt / 0.16))
        let you = atan2(eye.x, -eye.y) * 180 / .pi
        let t = V3((w["headYaw"] ?? 0) * head + 13 * soft * max(-1, min(1, you / 45)), (w["headPitch"] ?? 0) * head, (w["headRoll"] ?? 0) * head) * (.pi / 180)
        sam.turn = simd_quatf(angle: t.x, axis: V3(0, 0, 1)) * simd_quatf(angle: -t.y, axis: V3(1, 0, 0)) * simd_quatf(angle: t.z, axis: V3(0, 1, 0))
        sam.shift = V3(0, 0, 0.0016 * (w["breath"] ?? 0))
        let q = sam.turn.inverse.act(eye - V3(0, 0.02, 0)), left = atan2(q.x, -q.y) * 180 / .pi, up = atan2(q.z, simd_length(SIMD2(q.x, q.y))) * 180 / .pi
        func g(_ n: String) -> Float { sam.weights[sam.shape(n)] }
        let y0 = (34 * (g("eyeLookOut_L") - g("eyeLookIn_L")) + 34 * (g("eyeLookIn_R") - g("eyeLookOut_R"))) / 2, p0 = (27 * (g("eyeLookUp_L") + g("eyeLookUp_R")) - 30 * (g("eyeLookDown_L") + g("eyeLookDown_R"))) / 2
        sam.look(yaw: y0 + meet * max(-38, min(38, left)), pitch: p0 + meet * max(-22, min(22, up)))
        sam.wet = wet; sam.glasses = glasses
        if old != (sam.quality.scatter == 1) { sam.quality = old ? .light : FaceQuality() }
        lamps(Float(clock))
    }
    /// The camera's place, round him.
    var place: V3 { let a = round * (.pi / 180); return aim + V3(sin(a.x) * cos(a.y), -cos(a.x) * cos(a.y), sin(a.y)) * far }

    private func lamps(_ t: Float) {
        func lamp(_ p: V3, _ watt: Float, _ size: Float, _ c: V3, inside: Bool = false) -> FaceLamp { FaceLamp(at: p, color: c * watt * 0.1013, size: size, inside: inside) }
        let k = pow(2, bright), a = lampAt * (.pi / 180), way = V3(sin(a.x) * cos(a.y), -cos(a.x) * cos(a.y), sin(a.y))
        let cold = V3(0.62, 0.72, 0.85), hot = V3(1, 0.44, 0.12), mid = V3(1, 0.76, 0.52), c = warm < 0.5 ? cold + (mid - cold) * (warm * 2) : mid + (hot - mid) * (warm * 2 - 1)
        let glow = lamp(V3(-0.28, -0.70, -0.36), 0.55, 0.14, V3(0.55, 0.85, 0.75), inside: true)
        sam.even = V3(0.0035, 0.005, 0.0075); sam.glows = []
        switch light {
        case .seat: sam.lamps = [lamp(way * 2.35, 46 * k, 0.16, c), lamp(V3(1.3, 0.25, 0.55), 16 * k, 0.12, V3(1, 0.55, 0.22)), glow]
        case .drive: sam.lamps = [glow] + (-3...3).flatMap { i -> [FaceLamp] in
            let y = -(Float(i) * 26) + (13 * t).truncatingRemainder(dividingBy: 26)
            return [FaceLamp(at: V3(3.4, y, 6.2), color: c * 47 * k, size: 0.3), FaceLamp(at: V3(-8.2, y + 13, 6.2), color: c * 47 * k, size: 0.3)] }
        case .dash: var g = glow; g.color *= k; sam.lamps = [g]
        case .studio: sam.even = V3(0.024, 0.018, 0.0135); sam.lamps = [lamp(way * 2.2, 30 * k, 0.7, c), lamp(V3(1.6, -0.6, 0.4), 8 * k, 0.6, V3(0.85, 0.78, 0.68))]
        case .day: sam.even = V3(0.21, 0.165, 0.12) * k; sam.lamps = [lamp(way * 2.4, 14 * k, 1.1, c)]
        }
    }

    private func room(_ w: Int, _ h: Int) {
        guard size != SIMD2(w, h) else { return }
        size = SIMD2(w, h)
        func make(_ f: MTLPixelFormat, _ x: Int, _ y: Int, samples: Int = 1) -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: f, width: max(1, x), height: max(1, y), mipmapped: false)
            if samples > 1 { d.textureType = .type2DMultisample; d.sampleCount = samples }
            d.usage = samples > 1 ? .renderTarget : [.renderTarget, .shaderRead]; d.storageMode = samples > 1 ? .memoryless : .private
            return device.makeTexture(descriptor: d)!
        }
        (ms, z, color) = (make(r.hdr, w, h, samples: 4), make(.depth32Float, w, h, samples: 4), make(r.hdr, w, h)); bloom = (1...6).map { make(r.hdr, w >> $0, h >> $0) }
    }

    func picture(_ c: MTLCommandBuffer, into target: MTLTexture) {
        let (w, h) = (target.width, target.height); room(w, h)
        var s = Shot(); s.eye = place; let d = aim - s.eye
        s.yaw = atan2(d.x, d.y); s.pitch = atan2(d.z, simd_length(SIMD2(d.x, d.y))); s.fov = min(70, 24 / zoom)
        let lens = Renderer.lens(s, aspect: Float(w) / Float(h)), pixel = 2 / (lens.scale.y * Float(h))
        var f = Frame(); f.eye = V4(s.eye, 1); f.look = V4(0, 0.03, 0.012, 0); f.mood = V4(0, 0, 0, s.gain); f.size = V4(Float(w), Float(h), 1 / Float(w), 1 / Float(h))
        sam.prepare(c, view: FaceView(viewProj: lens.viewProj, eye: s.eye, pixel: pixel), time: Float(clock))
        let p = MTLRenderPassDescriptor()
        p.colorAttachments[0].texture = ms; p.colorAttachments[0].resolveTexture = color; p.colorAttachments[0].loadAction = .clear; p.colorAttachments[0].storeAction = .multisampleResolve
        p.depthAttachment.texture = z; p.depthAttachment.loadAction = .clear; p.depthAttachment.clearDepth = 0; p.depthAttachment.storeAction = .dontCare
        let e = c.makeRenderCommandEncoder(descriptor: p)!, plain = light == .studio || light == .day
        var b = BackU(right: V4(lens.right, 0), up: V4(lens.up, 0), fwd: V4(lens.fwd, 0), what: V4(1 / lens.scale.x, 1 / lens.scale.y, Float(clock), plain ? 0 : 1),
                      low: plain ? (light == .day ? V4(0.14, 0.108, 0.08, 0) : V4(0.014, 0.0105, 0.0078, 0)) : V4(0.002, 0.0026, 0.004, 0), high: plain ? (light == .day ? V4(0.24, 0.185, 0.137, 0) : V4(0.044, 0.034, 0.025, 0)) : V4(0.004, 0.007, 0.016, 0))
        e.setRenderPipelineState(back); e.setDepthStencilState(still); e.setFragmentBytes(&b, length: MemoryLayout<BackU>.stride, index: 0); e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        sam.solids(e); sam.clear(e); e.endEncoding()
        func full(_ name: String, _ t: MTLTexture, load: MTLLoadAction = .dontCare, _ body: (MTLRenderCommandEncoder) -> Void) {
            let d = MTLRenderPassDescriptor(); d.colorAttachments[0].texture = t; d.colorAttachments[0].loadAction = load; d.colorAttachments[0].storeAction = .store
            let e = c.makeRenderCommandEncoder(descriptor: d)!; e.setRenderPipelineState(r.states[name]!); e.setFragmentBytes(&f, length: MemoryLayout<Frame>.stride, index: 1); body(e)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3); e.endEncoding()
        }
        let k: [Float] = [0.36, 0.14, 0.18, 0.10, 0.12, 0.10]
        for (i, t) in bloom.enumerated() { full("down", t) { e in var first = UInt32(i == 0 ? 1 : 0); e.setFragmentBytes(&first, length: 4, index: 0); e.setFragmentTexture(i == 0 ? color : bloom[i - 1], index: 0) } }
        for i in stride(from: 4, through: 0, by: -1) { full("up", bloom[i], load: .load) { e in var w = i == 4 ? k[5] : 1; e.setFragmentBytes(&w, length: 4, index: 0); e.setFragmentTexture(bloom[i + 1], index: 0); e.setBlendColor(red: k[i], green: k[i], blue: k[i], alpha: 1) } }
        full("film", target) { e in e.setFragmentTexture(color, index: 0); e.setFragmentTexture(bloom[0], index: 1); e.setFragmentTexture(film, index: 2); e.setFragmentTexture(film, index: 3) }
    }

    func mtkView(_ v: MTKView, drawableSizeWillChange s: CGSize) {}
    func draw(in v: MTKView) {
        let now = CACurrentMediaTime(), dt = min(0.1, now - last); last = now
        step(dt)
        gate.wait()
        guard let d = v.currentDrawable, let c = r.queue.makeCommandBuffer() else { gate.signal(); return }
        picture(c, into: d.texture)
        c.addCompletedHandler { [gate] b in gate.signal(); let t = (b.gpuEndTime - b.gpuStartTime) * 1000; DispatchQueue.main.async { self.chip += (t - self.chip) * 0.05 } }
        c.present(d); c.commit()
        frames += 1
        if now - since > 0.5 { cost = String(format: "%.0f pictures a second · %.1f ms on this Mac's chip · %d k triangles", Double(frames) / (now - since), chip, sam.triangles / 1000); frames = 0; since = now }
    }

    // MARK: to a file

    func target(_ w: Int, _ h: Int) -> MTLTexture {
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false); d.usage = [.renderTarget, .shaderRead]; d.storageMode = .shared; return device.makeTexture(descriptor: d)!
    }
    /// One finished picture, as bytes.
    func bytes(_ t: MTLTexture) -> [UInt8] {
        let c = r.queue.makeCommandBuffer()!; picture(c, into: t); c.commit(); c.waitUntilCompleted()
        if let e = c.error { print("chip:", e) }
        var px = [UInt8](repeating: 0, count: t.width * t.height * 4); t.getBytes(&px, bytesPerRow: t.width * 4, from: MTLRegionMake2D(0, 0, t.width, t.height), mipmapLevel: 0); return px
    }
    func save(_ t: MTLTexture, to u: URL) {
        var px = bytes(t)
        let c = CGContext(data: &px, width: t.width, height: t.height, bitsPerComponent: 8, bytesPerRow: t.width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
        guard let d = CGImageDestinationCreateWithURL(u as CFURL, "public.png" as CFString, 1, nil) else { return }
        CGImageDestinationAddImage(d, c.makeImage()!, nil); CGImageDestinationFinalize(d)
    }
    /// The line he is on, from the lens as it is now, as a film with its sound.
    func shoot(_ l: Line, to out: URL, _ w: Int = 1080, _ h: Int = 1350, fps: Int = 60) {
        say(l); let t = target(w, h), p = Process(), i = Pipe()
        p.executableURL = URL(fileURLWithPath: "/opt/homebrew/bin/ffmpeg")
        p.arguments = ["-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "\(w)x\(h)", "-r", "\(fps)", "-i", "pipe:0", "-itsoffset", "0.5", "-i", l.sound.path, "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out.path]
        p.standardInput = i; try! p.run()
        while playing { step(1 / Double(fps), silent: true); i.fileHandleForWriting.write(Data(bytes(t))) }
        try? i.fileHandleForWriting.close(); p.waitUntilExit()
    }
}
