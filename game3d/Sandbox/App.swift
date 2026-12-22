import MetalKit
import SwiftUI

// The people sandbox: every finished head in the game's own renderer, to turn round, light, and make talk. Built by tools/sandbox.sh, which puts in every face it finds.
//   -shot OUT.png | -film LINE OUT.mp4     [-light seat|drive|dash|studio|day] [-round 30] [-up 2] [-far 0.74] [-zoom 1] [-at 1.2] [-line ID] [-size 1080x1350] [-set jawOpen=0.3,...] [-who NAME] [-beside NAME] [-chorus] [-wet 0.22]
@main struct Sandbox {
    static func main() {
        let a = CommandLine.arguments
        func o(_ k: String) -> String? { a.firstIndex(of: k).flatMap { $0 + 1 < a.count ? a[$0 + 1] : nil } }
        guard a.contains("-shot") || a.contains("-film") else { PeopleSandbox.main(); return }
        let p = Puppet()
        func who(_ k: String) -> Int? { o(k).flatMap { n in p.heads.firstIndex { $0.id == n } } }
        if let i = who("-who") { p.chosen = i }; p.beside = who("-beside"); p.chorus = a.contains("-chorus"); if let v = o("-wet").flatMap(Float.init) { p.wet = v }
        if a.contains("-still") { p.idle = false }; if a.contains("-bare") { p.glasses = false }; if let v = o("-bright").flatMap(Float.init) { p.bright = v }
        if let l = o("-light") { p.light = [Light.seat, .drive, .dash, .studio, .day][["seat", "drive", "dash", "studio", "day"].firstIndex(of: l) ?? 0] }
        if let v = o("-round").flatMap(Float.init) { p.round.x = v }; if let v = o("-up").flatMap(Float.init) { p.round.y = v }
        if let q = o("-lamp")?.split(separator: ",").compactMap({ Float($0) }), q.count == 2 { p.lampAt = SIMD2<Float>(q[0], q[1]) }
        if let v = o("-far").flatMap(Float.init) { p.far = v }; if let v = o("-zoom").flatMap(Float.init) { p.zoom = v }
        for s in (o("-set") ?? "").split(separator: ",") { let q = s.split(separator: "="); for i in p.cast { let c = p.chosen; p.chosen = i; for n in p.shapes where n == q[0] || n.dropLast(2) == q[0] { p.extra[n] = Float(q[1]) }; p.chosen = c } }
        let s = (o("-size") ?? "1080x1350").split(separator: "x").compactMap { Int($0) }
        for _ in 0..<8 { p.step(0.5, silent: true); _ = p.bytes(p.target(s[0], s[1])); usleep(80000) }           // the skin's largest pictures arrive while they wait
        if let i = a.firstIndex(of: "-film") {
            guard let l = p.lines.first(where: { $0.id == a[i + 1] }) else { print("no such line"); return }
            p.shoot(l, to: URL(fileURLWithPath: a[i + 2]), s[0], s[1])
        } else {
            if let id = o("-line"), let l = p.lines.first(where: { $0.id == id }) { p.say(l); let t = o("-at").flatMap(Double.init) ?? 0.5; for _ in 0..<Int((t + 0.5) * 60) { p.step(1 / 60, silent: true) } }
            p.save(p.target(s[0], s[1]), to: URL(fileURLWithPath: o("-shot")!))
        }
    }
}

struct PeopleSandbox: App {
    @NSApplicationDelegateAdaptor(Quit.self) var quit
    @StateObject private var p = Puppet()
    var body: some Scene {
        Window("People", id: "people") {
            HStack(spacing: 0) {
                ZStack(alignment: .bottom) {
                    Screen(p: p).ignoresSafeArea()
                    Transport(p: p).padding(16)
                }.frame(minWidth: 520)
                Panel(p: p).frame(width: 340)
            }
            .frame(minHeight: 620).preferredColorScheme(.dark)
            .navigationTitle(p.cast.map { p.heads[$0].name }.joined(separator: " and "))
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
    private var from = CGPoint(), holding = false
    /// Where on the picture, 0...1 from the top left.
    private func uv(_ e: NSEvent) -> SIMD2<Float> { let q = convert(e.locationInWindow, from: nil); return SIMD2(Float(q.x / max(1, bounds.width)), Float(1 - q.y / max(1, bounds.height))) }
    override func rightMouseDown(with e: NSEvent) { from = e.locationInWindow }
    override var acceptsFirstResponder: Bool { true }
    override func acceptsFirstMouse(for e: NSEvent?) -> Bool { true }
    override func mouseDragged(with e: NSEvent) { if holding { p?.drag(0, uv(e)) } else { drag(e, lamp: e.modifierFlags.contains(.option)) } }
    override func mouseUp(with e: NSEvent) { if holding { holding = false; p?.letGo(0) } }
    override func rightMouseDragged(with e: NSEvent) { drag(e, lamp: true) }
    private func drag(_ e: NSEvent, lamp: Bool) {
        guard let p else { return }; let q = e.locationInWindow, x = Float(q.x - from.x), y = Float(from.y - q.y); from = q
        if lamp { p.lampAt = SIMD2(p.lampAt.x + x * 0.5, max(-60, min(85, p.lampAt.y - y * 0.5))) }
        else { p.round = SIMD2(p.round.x - x * 0.35, max(-50, min(70, p.round.y + y * 0.35))) }
    }
    override func scrollWheel(with e: NSEvent) { zoom(1 + Float(e.scrollingDeltaY) * (e.hasPreciseScrollingDeltas ? 0.004 : 0.04)) }
    override func magnify(with e: NSEvent) { zoom(1 + Float(e.magnification)) }
    private func zoom(_ k: Float) { guard let p else { return }; p.zoom = max(0.45, min(7, p.zoom * k)) }
    override func mouseDown(with e: NSEvent) { from = e.locationInWindow; window?.makeFirstResponder(self); choose(from.x); holding = e.clickCount == 1 && e.modifierFlags.isDisjoint(with: [.option, .shift]) && p?.grab(0, uv(e)) == true; if e.clickCount == 2, let p { p.round = SIMD2(-45, 2); p.zoom = p.beside == nil ? 0.95 : 1.33 } }
    private func choose(_ x: CGFloat) { guard let p, p.beside != nil else { return }; let q = convert(CGPoint(x: x, y: 0), from: nil).x, i = p.cast[min(p.cast.count - 1, max(0, Int(q / bounds.width * CGFloat(p.cast.count))))]; if i != p.chosen { p.chosen = i } }
    override func keyDown(with e: NSEvent) { if e.charactersIgnoringModifiers == " " { p?.toggle() } else { super.keyDown(with: e) } }
}
struct Screen: NSViewRepresentable {
    let p: Puppet
    func makeNSView(context: Context) -> Eye {
        let v = Eye(frame: .zero, device: p.device); v.p = p; v.delegate = p; v.colorPixelFormat = .bgra8Unorm; v.preferredFramesPerSecond = 120
        v.colorspace = CGColorSpace(name: CGColorSpace.sRGB); return v
    }
    func updateNSView(_ v: Eye, context: Context) {}
}

/// The line being said, along the bottom.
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
            } else { Text("Drag on a face to pull at the skin, beside it to walk round them. Scroll to come closer. Hold Shift to walk round from anywhere, Option to move the lamp.").foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true) }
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
            Who(p: p).padding([.horizontal, .top], 12)
            Picker("", selection: $tab) { Text("Talk").tag(0); Text("Face").tag(1); Text("Light").tag(2) }.pickerStyle(.segmented).labelsHidden().padding(12)
            Divider()
            switch tab { case 0: Talk(p: p); case 1: Face(p: p); default: Lamps(p: p) }
        }.background(Color(nsColor: .windowBackgroundColor))
    }
}

/// Whose head the controls move, and who else is in the picture.
struct Who: View {
    @ObservedObject var p: Puppet
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            if p.heads.count > 4 { Picker("Person", selection: $p.chosen) { names } } else { Picker("Person", selection: $p.chosen) { names }.pickerStyle(.segmented).labelsHidden().controlSize(.large) }
            if p.heads.count == 2 { Toggle("Side by side", isOn: Binding(get: { p.beside != nil }, set: { pair($0 ? 1 - p.chosen : nil) })).help("The same lens and the same light on both. Click on one to choose them.") }
            else if p.heads.count > 2 { Picker("Beside", selection: Binding(get: { p.beside }, set: { pair($0) })) { Text("Nobody").tag(Int?.none); ForEach(p.heads.indices.filter { $0 != p.chosen }, id: \.self) { Text(p.heads[$0].name).tag(Int?.some($0)) } } }
            if p.beside != nil { Toggle("Both faces make every line", isOn: $p.chorus).help("To compare how the two mouths move on the same sounds") }
        }
    }
    /// Two heads have half the picture each, so come closer for two and step back for one.
    private func pair(_ other: Int?) { if (p.beside == nil) != (other == nil) { p.zoom = max(0.45, min(7, p.zoom * (other == nil ? 1 / 1.4 : 1.4))) }; p.beside = other }
    private var names: some View { ForEach(p.heads.indices, id: \.self) { Text(p.heads[$0].name).tag($0) } }
}

struct Talk: View {
    @ObservedObject var p: Puppet
    @State private var text = ""
    @State private var spoil = false
    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            TextField("Type something for \(p.person.name) to say", text: $text, axis: .vertical).lineLimit(2...5).textFieldStyle(.roundedBorder).onSubmit { p.make(text) }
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
                let all = p.lines.filter { $0.who == p.chosen }, own = all.filter { $0.face != nil }, story = all.filter { $0.face == nil && !$0.story }, rest = all.filter(\.story)
                if !own.isEmpty { Section("Yours") { ForEach(own) { row($0) } } }
                if !story.isEmpty { Section("From the game") { ForEach(story) { row($0) } } }
                if !rest.isEmpty { Section { if spoil { ForEach(rest) { row($0) } } } header: { Toggle("The rest of the story (spoilers)", isOn: $spoil).toggleStyle(.checkbox) } }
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
                Toggle("Looks at you", isOn: $p.lookAtMe); Toggle("Alive between lines", isOn: $p.idle); if p.person.hasGlasses { Toggle("Glasses", isOn: $p.glasses) }
                HStack { Text("Sliders move").fixedSize(); Picker("Sliders move", selection: $side) { Text("Both").tag(0); Text("Left").tag(1); Text("Right").tag(2) }.pickerStyle(.segmented).labelsHidden().help("Their own left and right, not yours") }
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
                Picker("Where they are", selection: $p.light) { ForEach(Light.allCases) { Text($0.rawValue).tag($0) } }.pickerStyle(.radioGroup)
                Knob("Brightness", $p.bright, -4...3, 0); Knob("Cold to warm", $p.warm, 0...1, 0.8)
                Knob("Lamp round them", $p.lampAt.x, -180...180, -21); Knob("Lamp height", $p.lampAt.y, -60...85, 26)
                Text("Or hold Option and drag on the picture.").font(.caption).foregroundStyle(.secondary)
                Divider()
                Knob("Rain on the skin", $p.wet, 0...0.4, 0.22)
                Toggle("As on an older iPhone", isOn: $p.old).help("The lighter version the game falls back to on an iPhone 12 or a hot phone")
                Divider()
                Button("Save this picture") { save("png") { p.save(p.target(1620, 2025), to: $0) } }
                Button("Save this line as a film") { if let l = p.line { save("mp4") { p.shoot(l, to: $0) } } }.disabled(p.line == nil)
            }.padding(12)
        }
    }
    private func save(_ kind: String, _ go: (URL) -> Void) { let s = NSSavePanel(); s.nameFieldStringValue = "\(p.cast.map { p.heads[$0].name }.joined(separator: " and ")).\(kind)"; if s.runModal() == .OK, let u = s.url { go(u) } }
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
