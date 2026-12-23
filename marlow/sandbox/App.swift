import MetalKit
import SwiftUI

// The people sandbox: Sam's head in the game's own renderer, to turn round, light, and make talk. Built by tools/sandbox.sh.
//   -shot OUT.png | -film LINE OUT.mp4     [-light seat|drive|dash|studio|day|marquee] [-round 30] [-up 2] [-far 0.74] [-zoom 1] [-at 1.2] [-line ID] [-size 3840x2160] [-set jawOpen=0.3,...] [-benchmark 60]
@main struct Sandbox {
    private static func fail(_ message: String) -> Never {
        FileHandle.standardError.write(Data((message + "\n").utf8))
        exit(2)
    }

    static func main() {
        let args = CommandLine.arguments
        guard args.contains("-shot") || args.contains("-film") else { PeopleSandbox.main(); return }
        func option(_ key: String, offset: Int = 1) -> String? {
            guard let i = args.firstIndex(of: key) else { return nil }
            guard i + offset < args.count else { fail("Missing argument to " + key) }
            return args[i + offset]
        }
        func number(_ key: String, fallback: Float) -> Float {
            guard let value = option(key) else { return fallback }
            guard let result = Float(value), result.isFinite else { fail("Invalid number for " + key) }
            return result
        }

        let defaultSize = args.contains("-film") ? "1080x1350" : "3840x2160"
        let size = (option("-size") ?? defaultSize).split(separator: "x")
        guard size.count == 2, let w = Int(size[0]), let h = Int(size[1]),
              (1...8192).contains(w), (1...8192).contains(h) else { fail("Expected -size WIDTHxHEIGHT") }
        let actor = option("-who")?.lowercased() ?? "sam"
        if !["sam", "jules"].contains(actor) { fail("Choose Sam or Jules.") }
        let p = Puppet()
        p.jules = actor == "jules" || args.contains("-jules")
        p.glasses = !args.contains("-bare")
        p.idle = !args.contains("-still")
        p.wet = number("-wet", fallback: p.wet)
        p.bright = number("-bright", fallback: p.bright)
        if let light = option("-light") {
            guard let index = ["seat", "drive", "dash", "studio", "day", "marquee"].firstIndex(of: light) else {
                fail("Unknown studio light " + light)
            }
            p.light = Light.allCases[index]
        }
        p.round.x = number("-round", fallback: p.round.x)
        p.round.y = number("-up", fallback: p.round.y)
        p.far = number("-far", fallback: p.far)
        p.zoom = number("-zoom", fallback: p.zoom)
        guard p.far > 0 && p.zoom > 0 else { fail("Distance and zoom must be positive.") }
        for pair in (option("-set") ?? "").split(separator: ",") {
            let item = pair.split(separator: "=")
            guard item.count == 2, let value = Float(item[1]), value.isFinite else {
                fail("Expected -set jawOpen=0.3,...")
            }
            let name = String(item[0])
            let keys = p.shapes.filter { $0 == name || $0 == name + "_L" || $0 == name + "_R" }
            guard !keys.isEmpty else { fail("Unknown shape " + name) }
            for key in keys { p.extra[key] = value }
        }
        func line(_ id: String) -> Line {
            guard let line = p.lines.first(where: { $0.id == id }) else { fail("Unknown line " + id) }
            return line
        }

        // Prime gaze and slider interpolation at the same clock as the original
        // studio. All content is resident, so there is no asset streaming wait.
        p.step(4, silent: true)
        if args.contains("-check-preview") {
            // Exercise the actual drawable sizing code and presentation pass
            // without putting up a window or borrowing an existing one.
            let view = Eye(frame: NSRect(x: 0, y: 0, width: 960, height: 540), device: p.device)
            view.isPaused = true
            view.autoResizeDrawable = false
            view.p = p
            view.syncResolution()
            guard view.drawableSize == CGSize(width: 3840, height: 2160) else {
                fail("Incorrect 4K preview resolution.")
            }
            let layer = CAMetalLayer()
            layer.device = p.device
            layer.pixelFormat = .bgra8Unorm
            layer.drawableSize = CGSize(width: w, height: h)
            guard let drawable = layer.nextDrawable() else { fail("Metal preview unavailable.") }
            p.preview(drawable)
        }
        _ = p.bytes(p.target(64, 64))
        if let id = option("-film"), let output = option("-film", offset: 2) {
            guard w.isMultiple(of: 2), h.isMultiple(of: 2) else { fail("H.264 needs even dimensions.") }
            p.shoot(line(id), to: URL(fileURLWithPath: output), w, h)
        } else if let output = option("-shot") {
            if let id = option("-line") {
                p.say(line(id))
                p.step(max(0, Double(number("-at", fallback: 0.5)) + 0.5), silent: true)
            }
            p.save(p.target(w, h), to: URL(fileURLWithPath: output))
        }
        if let message = p.trouble { fail(message) }
        if let requested = option("-benchmark") {
            guard let count = Int(requested), count > 0 else { fail("Expected a positive frame count.") }
            let layer = CAMetalLayer()
            layer.device = p.device
            layer.pixelFormat = .bgra8Unorm
            layer.drawableSize = CGSize(width: w, height: h)
            func draw() {
                autoreleasepool {
                    guard let drawable = layer.nextDrawable() else { fail("Metal preview unavailable.") }
                    p.step(1.0 / 60.0, silent: true)
                    p.preview(drawable)
                }
            }
            for _ in 0..<3 { draw() }
            StudioWaitForFrames()
            let start = CACurrentMediaTime()
            for _ in 0..<count { draw() }
            StudioWaitForFrames()
            let elapsed = CACurrentMediaTime() - start
            print(p.device.name, String(format: "%d × %d, 4× MSAA, %d frames in %.2f s (%.1f fps, %.1f ms/frame)",
                         w, h, count, elapsed, Double(count) / elapsed, 1000 * elapsed / Double(count)))
        }
    }
}

struct PeopleSandbox: App {
    @NSApplicationDelegateAdaptor(Quit.self) var quit
    @StateObject private var p = Puppet()
    var body: some Scene {
        Window("Sam & Jules", id: "sam") {
            HStack(spacing: 0) {
                ZStack(alignment: .bottom) {
                    Screen(p: p).ignoresSafeArea()
                    Transport(p: p).padding(16)
                }.frame(minWidth: 520)
                Panel(p: p).frame(width: 340)
            }
            .frame(minHeight: 620).preferredColorScheme(.dark)
        }.defaultSize(width: 1240, height: 860)
    }
}
final class Quit: NSObject, NSApplicationDelegate {
    func applicationDidFinishLaunching(_ n: Notification) { NSApp.setActivationPolicy(.regular); NSApp.activate(ignoringOtherApps: true) }
    func applicationShouldTerminateAfterLastWindowClosed(_ s: NSApplication) -> Bool { true }
}

// MARK: the picture

final class Eye: MTKView {
    weak var p: Puppet?

    // MTKView's drawable is measured in physical pixels. Keep the actual
    // backing scale as a minimum and supersample in 4K mode without changing
    // framing when a window is resized or moved between displays.
    func syncResolution() {
        guard let p, bounds.width > 0, bounds.height > 0 else { return }
        let native = convertToBacking(bounds).size
        let edge = max(native.width, native.height)
        guard edge > 0 else { return }
        let scale = p.ultra && !p.old ? max(1, 3840 / edge) : 1
        let size = CGSize(width: max(1, (native.width * scale).rounded()),
                          height: max(1, (native.height * scale).rounded()))
        if drawableSize != size { drawableSize = size }
    }
    override func layout() { super.layout(); syncResolution() }
    override func viewDidChangeBackingProperties() { super.viewDidChangeBackingProperties(); syncResolution() }
    override func viewDidMoveToWindow() { super.viewDidMoveToWindow(); syncResolution() }

    private var from = CGPoint()
    override func rightMouseDown(with e: NSEvent) { from = e.locationInWindow }
    override var acceptsFirstResponder: Bool { true }
    override func acceptsFirstMouse(for e: NSEvent?) -> Bool { true }
    override func mouseDragged(with e: NSEvent) { drag(e, lamp: e.modifierFlags.contains(.option)) }
    override func rightMouseDragged(with e: NSEvent) { drag(e, lamp: true) }
    private func drag(_ e: NSEvent, lamp: Bool) {
        guard let p else { return }; let q = e.locationInWindow, x = Float(q.x - from.x), y = Float(from.y - q.y); from = q
        if lamp { p.lampAt = SIMD2(p.lampAt.x + x * 0.5, max(-60, min(85, p.lampAt.y - y * 0.5))) }
        else { p.round = SIMD2(p.round.x - x * 0.35, max(-50, min(70, p.round.y + y * 0.35))) }
    }
    override func scrollWheel(with e: NSEvent) { zoom(1 + Float(e.scrollingDeltaY) * (e.hasPreciseScrollingDeltas ? 0.004 : 0.04)) }
    override func magnify(with e: NSEvent) { zoom(1 + Float(e.magnification)) }
    private func zoom(_ k: Float) { guard let p else { return }; p.zoom = max(0.45, min(7, p.zoom * k)) }
    override func mouseDown(with e: NSEvent) { from = e.locationInWindow; window?.makeFirstResponder(self); if e.clickCount == 2 { p?.round = SIMD2(-45, 2); p?.zoom = 0.95 } }
    override func keyDown(with e: NSEvent) { if e.charactersIgnoringModifiers == " " { p?.toggle() } else { super.keyDown(with: e) } }
}
struct Screen: NSViewRepresentable {
    @ObservedObject var p: Puppet
    func makeNSView(context: Context) -> Eye {
        let v = Eye(frame: .zero, device: p.device); v.p = p; v.delegate = p; v.colorPixelFormat = .bgra8Unorm; v.preferredFramesPerSecond = 120
        v.autoResizeDrawable = false
        v.colorspace = CGColorSpace(name: CGColorSpace.sRGB)
        return v
    }
    func updateNSView(_ v: Eye, context: Context) { v.syncResolution() }
}

/// The line he is saying, along the bottom.
struct Transport: View {
    @ObservedObject var p: Puppet
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            if let l = p.line {
                Text(l.words).font(.title3).lineLimit(3).fixedSize(horizontal: false, vertical: true)
                HStack(spacing: 12) {
                    Button { p.toggle() } label: { Image(systemName: p.playing ? "pause.fill" : "play.fill").frame(width: 18) }.help("Space does the same")
                    Slider(value: Binding(get: { min(p.end, max(-0.5, p.at)) }, set: { p.scrub($0) }), in: -0.5...max(0, p.end)).help("Drag to stop on any moment")
                    Picker("Speed", selection: $p.speed) { Text("1×").tag(Float(1)); Text("½×").tag(Float(0.5)); Text("¼×").tag(Float(0.25)) }.pickerStyle(.segmented).labelsHidden().frame(width: 120)
                }
            } else { Text("Drag to walk round him. Scroll to come closer. Hold Option and drag to move the lamp.").foregroundStyle(.secondary) }
            Text(p.cost).font(.caption).monospacedDigit().foregroundStyle(.tertiary)
        }
        .padding(14).frame(maxWidth: 640, alignment: .leading).background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 12))
    }
}

// MARK: the panel

struct Panel: View {
    @ObservedObject var p: Puppet
    @State private var tab = 0
    var body: some View {
        VStack(spacing: 0) {
            Picker("", selection: $tab) { Text("Talk").tag(0); Text("Face").tag(1); Text("Light").tag(2) }.pickerStyle(.segmented).labelsHidden().padding(12)
            Divider()
            switch tab { case 0: Talk(p: p); case 1: Face(p: p); default: Lamps(p: p) }
        }.background(Color(nsColor: .windowBackgroundColor))
    }
}

struct Talk: View {
    @ObservedObject var p: Puppet
    @State private var text = ""
    @State private var spoil = false
    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            TextField(p.jules ? "Type something for Jules to say" : "Type something for Sam to say", text: $text, axis: .vertical).lineLimit(2...5).textFieldStyle(.roundedBorder).onSubmit { p.make(text) }
            HStack {
                Menu("Mood") { ForEach(["quiet", "warm", "dry", "amused", "angry, low", "scared, whispering", "sad, voice cracking", "shouting", "tired", "pleading"], id: \.self) { m in Button(m.capitalized) { text = "[\(m)] " + text } } }.frame(width: 90)
                Spacer()
                if p.busy != nil { ProgressView().controlSize(.small) }
                Button("Say it") { p.make(text) }.keyboardShortcut(.return, modifiers: .command).disabled(p.busy != nil || text.isEmpty)
            }
            if let b = p.busy { Text(b).font(.caption).foregroundStyle(.secondary) }
            if let t = p.trouble { Text(t).font(.caption).foregroundStyle(.orange) }
            Divider()
            List {
                let own = p.lines.filter { $0.face != nil }, story = p.lines.filter { $0.face == nil && !$0.story }, rest = p.lines.filter(\.story)
                if !own.isEmpty { Section("Yours") { ForEach(own) { row($0) } } }
                Section("From the drive") { ForEach(story) { row($0) } }
                Section { if spoil { ForEach(rest) { row($0) } } } header: { Toggle("The rest of the story (spoilers)", isOn: $spoil).toggleStyle(.checkbox) }
            }.listStyle(.inset).scrollContentBackground(.hidden)
        }.padding([.horizontal, .top], 12)
    }
    private func row(_ l: Line) -> some View {
        Button { p.say(l) } label: {
            HStack(alignment: .firstTextBaseline) { Text(l.words).lineLimit(2).foregroundStyle(p.line == l ? Color.accentColor : .primary); Spacer(); Text(String(format: "%.0f s", l.seconds)).font(.caption).foregroundStyle(.secondary) }.contentShape(Rectangle())
        }.buttonStyle(.plain).padding(.vertical, 2)
    }
}

struct Face: View {
    @ObservedObject var p: Puppet
    @State private var side = 0
    private static let looks: [(String, [String: Float])] = [
        ("Calm", [:]),
        ("Smile", ["mouthSmile": 0.62, "cheekSquint": 0.45, "cheekRaiser": 0.4, "eyeSquint": 0.2, "mouthUpperUp": 0.12]),
        ("Worried", ["browInnerUp": 0.8, "mouthFrown": 0.3, "eyeWide": 0.15, "mouthPress": 0.25]),
        ("Angry", ["browDown": 0.85, "eyeSquint": 0.35, "noseSneer": 0.35, "mouthPress": 0.5, "jawForward": 0.2]),
        ("Startled", ["browInnerUp": 0.7, "browOuterUp": 0.8, "eyeWide": 0.8, "jawOpen": 0.3]),
        ("Grief", ["browInnerUp": 0.9, "browDown": 0.25, "eyeSquint": 0.5, "mouthFrown": 0.55, "mouthStretch": 0.25, "mouthShrugLower": 0.35])]
    private static let parts: [(String, [String])] = [
        ("Mouth", ["jawOpen", "mouthClose", "mouthFunnel", "mouthPucker", "mouthSmile", "mouthFrown", "mouthUpperUp", "mouthLowerDown", "mouthStretch", "mouthPress", "mouthDimple", "mouthRollUpper", "mouthRollLower", "mouthShrugUpper", "mouthShrugLower", "mouthLeft", "mouthRight", "tongueUp", "tongueOut", "swallow"]),
        ("Jaw", ["jawForward", "jawLeft", "jawRight"]), ("Eyes", ["eyeBlink", "eyeSquint", "eyeWide", "PupilDilate"]), ("Brows", ["browInnerUp", "browOuterUp", "browDown"]), ("Cheeks and nose", ["cheekSquint", "cheekRaiser", "cheekPuff", "noseSneer"])]
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                LazyVGrid(columns: [GridItem(), GridItem(), GridItem()]) { ForEach(Self.looks, id: \.0) { n, l in Button { var e: [String: Float] = [:]; for (k, v) in l { for q in names(k, 0) { e[q] = v } }; p.extra = e } label: { Text(n).frame(maxWidth: .infinity) } } }
                Knob("Lip movement", $p.lips, 0...1.6, 1); Knob("Head movement", $p.head, 0...1.6, 1)
                Picker("Actor", selection: $p.jules) { Text("Sam").tag(false); Text("Jules").tag(true) }.pickerStyle(.segmented)
                Toggle("Looks at you", isOn: $p.lookAtMe); Toggle("Alive between lines", isOn: $p.idle); Toggle("Glasses", isOn: $p.glasses).disabled(p.jules)
                Picker("Sliders move", selection: $side) { Text("Both").tag(0); Text("His left").tag(1); Text("His right").tag(2) }.pickerStyle(.segmented)
                ForEach(Self.parts, id: \.0) { title, list in
                    Text(title).font(.headline).padding(.top, 4)
                    ForEach(list.filter { !names($0, 0).isEmpty }, id: \.self) { k in Knob(plain(k), Binding(get: { names(k, side).compactMap { p.extra[$0] }.max() ?? 0 }, set: { v in for q in names(k, side) { p.extra[q] = v == 0 ? nil : v } }), 0...1, 0) }
                }
            }.padding(12)
        }
    }
    private func names(_ k: String, _ side: Int) -> [String] { p.shapes.filter { $0 == k || ($0 == k + "_L" && side != 2) || ($0 == k + "_R" && side != 1) } }
    private func plain(_ k: String) -> String { let s = k.reduce("") { $0 + ($1.isUppercase ? " " + $1.lowercased() : String($1)) }.trimmingCharacters(in: .whitespaces); return s.prefix(1).uppercased() + s.dropFirst() }
}

struct Lamps: View {
    @ObservedObject var p: Puppet
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                Picker("Where he is", selection: $p.light) { ForEach(Light.allCases) { Text($0.rawValue).tag($0) } }.pickerStyle(.radioGroup)
                Knob("Brightness", $p.bright, -4...3, 0); Knob("Cold to warm", $p.warm, 0...1, 0.8)
                Knob("Lamp round him", $p.lampAt.x, -180...180, -21); Knob("Lamp height", $p.lampAt.y, -60...85, 26)
                Text("Or hold Option and drag on the picture.").font(.caption).foregroundStyle(.secondary)
                Divider()
                Knob("Rain on his skin", $p.wet, 0...0.4, 0.22)
                Toggle("As on an older iPhone", isOn: $p.old).help("The lighter version the game falls back to on an iPhone 12 or a hot phone")
                Divider()
                Toggle("4K preview", isOn: $p.ultra).disabled(p.old)
                    .help("Render at 3840 pixels on the long side or at the display’s full density, whichever is higher.")
                Picker("Export", selection: $p.format) {
                    ForEach(OutputSize.allCases, id: \.self) { Text($0.rawValue).tag($0) }
                }
                Button("Save this picture") {
                    save("png") { p.save(p.target(p.format.width, p.format.height), to: $0) }
                }
                Button("Save this line as a film") {
                    if let l = p.line { save("mp4") { p.shoot(l, to: $0, p.format.width, p.format.height) } }
                }.disabled(p.line == nil)
                if let message = p.trouble { Text(message).font(.caption).foregroundStyle(.orange) }
            }.padding(12)
        }
    }
    private func save(_ kind: String, _ go: (URL) -> Void) { let s = NSSavePanel(); s.nameFieldStringValue = "Sam.\(kind)"; if s.runModal() == .OK, let u = s.url { go(u) } }
}

/// A slider with its name, its value, and a click on the value to put it back.
struct Knob: View {
    let name: String; @Binding var v: Float; let range: ClosedRange<Float>, rest: Float
    init(_ n: String, _ v: Binding<Float>, _ r: ClosedRange<Float>, _ rest: Float) { name = n; _v = v; range = r; self.rest = rest }
    var body: some View {
        HStack {
            Text(name).frame(width: 118, alignment: .leading).lineLimit(1)
            Slider(value: $v, in: range)
            Button(String(format: range.upperBound > 10 ? "%.0f" : "%.2f", v)) { v = rest }.buttonStyle(.plain).monospacedDigit().foregroundStyle(v == rest ? .tertiary : .primary).frame(width: 40, alignment: .trailing).help("Click to put it back")
        }.font(.callout)
    }
}
