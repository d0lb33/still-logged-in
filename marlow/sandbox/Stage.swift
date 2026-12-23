import AVFoundation
import MetalKit
import SwiftUI

// The Swift layer owns controls, dialogue playback and export. All rendering
// and rig deformation use the portable game's renderer through Bridge.mm.
private struct FaceData: Decodable { let shapes: [String] }

/// How he is lit.
enum Light: String, CaseIterable, Identifiable {
    case seat = "Car, at night", drive = "Driving past lamps", dash = "Dashboard only", studio = "Studio", day = "Flat daylight", marquee = "Marlow marquee"
    var id: String { rawValue }
}

enum OutputSize: String, CaseIterable {
    case landscape = "4K · 3840 × 2160"
    case vertical = "4K · 2160 × 3840"
    case portrait = "Portrait · 2160 × 2700"
    case picture = "Portrait · 1620 × 2025"
    case clip = "Portrait · 1080 × 1350"

    var width: Int {
        switch self {
        case .landscape: return 3840
        case .vertical, .portrait: return 2160
        case .picture: return 1620
        case .clip: return 1080
        }
    }
    var height: Int {
        switch self {
        case .landscape: return 2160
        case .vertical: return 3840
        case .portrait: return 2700
        case .picture: return 2025
        case .clip: return 1350
        }
    }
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
    @Published var jules = false {
        didSet { if oldValue != jules { player?.stop(); playing = false; line = nil; gather() } }
    }
    @Published var glasses = true
    @Published var old = false
    @Published var ultra = true
    @Published var format = OutputSize.landscape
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

    let device = MTLCreateSystemDefaultDevice()!
    let project: URL
    let shapes: [String]
    private let channelNames: [String]
    private var book: Lips?, own: Lips?, player: AVAudioPlayer?
    private var u = 0.0, clock = 0.0, last = CACurrentMediaTime(), said = false
    private var frames = 0, since = CACurrentMediaTime(), costAverage = 0.0
    private var pose = StudioPose()
    private var samples = [Float](repeating: 0, count: 65)
    private var overrides = [Float](repeating: 0, count: 60)
    var round = SIMD2<Float>(-45, 2), far: Float = 0.74, zoom: Float = 0.95

    static let places = Bundle.main.resourceURL!
    override init() {
        let folder = Self.places
        let url = folder.appendingPathComponent("project")
        let root = ProcessInfo.processInfo.environment["GAME3D"]
            ?? (try? String(contentsOf: url, encoding: .utf8).trimmingCharacters(in: .whitespacesAndNewlines))
            ?? ""
        project = URL(fileURLWithPath: root, isDirectory: true,
                      relativeTo: Bundle.main.bundleURL.deletingLastPathComponent()).standardizedFileURL
        guard let bytes = try? Data(contentsOf: folder.appendingPathComponent("face.json")),
              let data = try? JSONDecoder().decode(FaceData.self, from: bytes), data.shapes.count == 60 else {
            fatalError("Missing the 60-channel Sam face rig. Rebuild with tools/sandbox.sh.")
        }
        shapes = data.shapes
        channelNames = shapes + ["headYaw", "headPitch", "headRoll", "meet", "breath"]
        super.init()
        guard StudioStart(device) else { fatalError("Cannot initialize Metal or load the film LUT.") }
        book = try? Lips(contentsOf: folder.appendingPathComponent("lips.json"))
        gather()
    }

    deinit { StudioStop() }

    // MARK: what he can say

    private struct Said: Decodable { struct W: Decodable { var text: String }; var who: String, seconds: Double, words: [W] }
    private static let safe: Set<String> = ["s.breath", "s.anyway", "s.tv", "s.clock", "s.garden", "s.hospital", "s.quay", "s.market", "s.fair", "s.parked", "s.quiet", "s.light", "s.gentle"]
    let mine = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("Sam sandbox")
    func gather() {
        var l: [Line] = []
        for f in ((try? FileManager.default.contentsOfDirectory(at: mine, includingPropertiesForKeys: [.creationDateKey])) ?? []).filter({ $0.pathExtension == "txt" }).sorted(by: { $0.lastPathComponent > $1.lastPathComponent }) {
            let b = f.deletingPathExtension(), s = b.appendingPathExtension("m4a"), j = b.appendingPathExtension("json")
            let who = (try? String(contentsOf: b.appendingPathExtension("who"), encoding: .utf8)) ?? "sam"
            guard who == (jules ? "jules" : "sam"), FileManager.default.fileExists(atPath: j.path),
                  let p = try? AVAudioPlayer(contentsOf: s) else { continue }
            l.append(Line(id: b.lastPathComponent, words: (try? String(contentsOf: f, encoding: .utf8)) ?? "", sound: s, face: j, seconds: p.duration))
        }
        if let d = try? Data(contentsOf: Self.places.appendingPathComponent("voices.json")), let v = try? JSONDecoder().decode([String: Said].self, from: d) {
            l += v.filter { $0.value.who == (jules ? "Jules" : "Sam") }.map { k, s in Line(id: k, words: s.words.isEmpty ? "(a breath)" : s.words.map(\.text).joined(separator: " "), sound: Self.places.appendingPathComponent("voice/\(k).m4a"), face: nil, story: !Self.safe.contains(k), seconds: s.seconds) }.sorted { $0.words < $1.words }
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
    var end: Double { max(line?.seconds ?? 0, script.map { $0.0.end($0.1) } ?? 0) }

    /// The studio on this Mac says it, then the face is worked out from the sound.
    func make(_ text: String) {
        guard busy == nil, !text.trimmingCharacters(in: .whitespaces).isEmpty else { return }
        busy = "Asking the voice studio"; trouble = nil
        let b = mine.appendingPathComponent(String(Int(Date().timeIntervalSince1970))), p = Process(), o = Pipe(), e = Pipe()
        try? FileManager.default.createDirectory(at: mine, withIntermediateDirectories: true)
        guard FileManager.default.fileExists(atPath: project.appendingPathComponent("tools/audio/say.py").path) else {
            trouble = "Set GAME3D to your voice studio project to record new lines."; busy = nil; return
        }
        p.executableURL = URL(fileURLWithPath: ProcessInfo.processInfo.environment["STUDIO_PYTHON"] ?? "/opt/miniconda3/bin/python3")
        p.currentDirectoryURL = project
        let actor = jules ? "Jules" : "Sam"
        p.arguments = ["tools/audio/say.py", b.path, text, actor]; p.standardOutput = o; p.standardError = e
        p.environment = ProcessInfo.processInfo.environment.merging(["PATH": "/opt/miniconda3/bin:/opt/homebrew/bin:/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"]) { $1 }
        o.fileHandleForReading.readabilityHandler = { h in if let s = String(data: h.availableData, encoding: .utf8)?.split(separator: "\n").last { DispatchQueue.main.async { if self.busy != nil { self.busy = String(s) } } } }
        p.terminationHandler = { q in
            let why = String(data: e.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8)?.split(separator: "\n").last.map(String.init)
            DispatchQueue.main.async {
                o.fileHandleForReading.readabilityHandler = nil; self.busy = nil
                guard q.terminationStatus == 0 else { self.trouble = why ?? "That did not work."; return }
                try? actor.lowercased().write(to: b.appendingPathExtension("who"), atomically: true, encoding: .utf8)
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
        if playing {
            let rate: Float = silent ? 1 : speed
            u += dt * Double(rate)
            player?.rate = rate
            if !silent, let q = player {
                if !said, u >= 0 { said = true; q.currentTime = max(0, u); q.play() }
                if q.isPlaying, abs(q.currentTime - u) < 0.3 { u += (q.currentTime - u) * 0.2 }
            }
            if u >= end { playing = false }
        }
        if abs(at - u) > 0.03 { at = u }
        let elapsed = Float(dt)
        let active = playing || u > -0.5 && u < end
        pose = StudioPose(time: Float(clock), delta: elapsed, azimuth: round.x, elevation: round.y,
                          distance: far, zoom: zoom, light: Int32(Light.allCases.firstIndex(of: light) ?? 0),
                          bright: bright, warm: warm, lampAzimuth: lampAt.x, lampElevation: lampAt.y,
                          wet: wet, lips: lips, head: head, jules: jules, glasses: glasses, old: old, lookAtMe: lookAtMe,
                          idle: idle, scripted: active && script != nil)
        // The C++ rig handles procedural idle and smooths manual offsets.
        if pose.scripted, let (l, id) = script {
            let values = l.face(.init(id: id, zero: clock - u, cut: nil), now: clock)
            let current = Dictionary(uniqueKeysWithValues: zip(l.channels, values))
            for (i, name) in channelNames.enumerated() { samples[i] = current[name] ?? 0 }
        }
        for (i, name) in shapes.enumerated() { overrides[i] = extra[name] ?? 0 }
    }

    func mtkView(_ v: MTKView, drawableSizeWillChange s: CGSize) {}
    func draw(in v: MTKView) {
        let now = CACurrentMediaTime(), dt = min(0.1, now - last); last = now
        step(dt)
        guard let drawable = v.currentDrawable else { return }
        let start = CACurrentMediaTime()
        preview(drawable)
        costAverage += ((CACurrentMediaTime() - start) * 1000 - costAverage) * 0.05
        frames += 1
        if now - since > 0.5 {
            cost = String(format: "%.0f fps · %.1f ms CPU · %d × %d · Metal 4× MSAA", Double(frames)/(now - since),
                          costAverage, drawable.texture.width, drawable.texture.height)
            frames = 0; since = now
        }
    }

    func preview(_ drawable: CAMetalDrawable) {
        StudioPicture(pose, samples, overrides, drawable.texture, drawable)
    }

    // MARK: to a file

    func target(_ w: Int, _ h: Int) -> MTLTexture {
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false); d.usage = [.renderTarget, .shaderRead]; d.storageMode = .shared; return device.makeTexture(descriptor: d)!
    }
    /// One finished picture, as bytes.
    func bytes(_ t: MTLTexture) -> [UInt8] {
        StudioPicture(pose, samples, overrides, t, nil)
        var px = [UInt8](repeating: 0, count: t.width * t.height * 4); t.getBytes(&px, bytesPerRow: t.width * 4, from: MTLRegionMake2D(0, 0, t.width, t.height), mipmapLevel: 0); return px
    }
    func save(_ t: MTLTexture, to u: URL) {
        trouble = nil
        var px = bytes(t)
        let c = CGContext(data: &px, width: t.width, height: t.height, bitsPerComponent: 8, bytesPerRow: t.width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
        guard let d = CGImageDestinationCreateWithURL(u as CFURL, "public.png" as CFString, 1, nil),
              let frame = c.makeImage() else { trouble = "Could not prepare the PNG."; return }
        CGImageDestinationAddImage(d, frame, nil)
        if !CGImageDestinationFinalize(d) { trouble = "Could not save the PNG." }
    }
    /// The line he is on, from the lens as it is now, as a film with its sound.
    func shoot(_ l: Line, to out: URL, _ w: Int = 1080, _ h: Int = 1350, fps: Int = 60) {
        trouble = nil
        say(l)
        // The old portrait preset has an odd height. H.264 4:2:0 uses pairs
        // of scan lines, so render the film at the next even height.
        let h = h + h % 2
        let t = target(w, h), p = Process(), i = Pipe()
        let ffmpeg = ProcessInfo.processInfo.environment["FFMPEG"] ?? "/opt/homebrew/bin/ffmpeg"
        p.executableURL = URL(fileURLWithPath: ffmpeg)
        p.arguments = ["-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "\(w)x\(h)", "-r", "\(fps)", "-i", "pipe:0", "-itsoffset", "0.5", "-i", l.sound.path, "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out.path]
        p.standardInput = i
        do { try p.run() }
        catch { playing = false; trouble = "Cannot start ffmpeg at " + ffmpeg; return }
        while playing && p.isRunning {
            autoreleasepool {
                step(1 / Double(fps), silent: true)
                do { try i.fileHandleForWriting.write(contentsOf: Data(bytes(t))) }
                catch { playing = false; trouble = error.localizedDescription }
            }
        }
        try? i.fileHandleForWriting.close(); p.waitUntilExit()
        playing = false
        if p.terminationStatus != 0 { trouble = "Video encoding failed." }
    }
}
