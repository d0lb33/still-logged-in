import AVFoundation
import MetalKit
import SwiftUI

// The people sandbox on an iPhone: every finished head in the game's own renderer. Touch a face and pull; drag beside it to walk round.
// Built by tools/sandbox_phone.sh. The heads, the light and the voice are Sandbox/Stage.swift, the same as on the Mac.
//   -try DIR   saves pictures of pulled skin there, then quits      -layout DIR   saves the screen as it is laid out on several iPhones
@main struct PeoplePhone: App {
    @StateObject private var p = Puppet()
    @Environment(\.scenePhase) private var phase
    init() { if !CommandLine.arguments.contains("-try"), !CommandLine.arguments.contains("-layout") { DispatchQueue.global().async { try? AVAudioSession.sharedInstance().setCategory(.playback, mode: .default); try? AVAudioSession.sharedInstance().setActive(true) } } }      // heard with the phone on silent too; the system may take its time over it
    var body: some Scene {
        WindowGroup {
            Main(p: p, awake: phase == .active).preferredColorScheme(.dark).statusBarHidden().persistentSystemOverlays(.hidden).tint(Color(red: 1, green: 0.72, blue: 0.42))
                .onAppear { if Means.size == .small { p.old = true }; if let i = CommandLine.arguments.firstIndex(of: "-try") { Trial.run(p, CommandLine.arguments[i + 1]) }
                    if let i = CommandLine.arguments.firstIndex(of: "-layout") { Trial.layout(p, CommandLine.arguments[i + 1]) } }
        }
    }
}

/// What a finger beside the face does, and whether one on it holds the skin.
enum Hand: String, CaseIterable, Identifiable {
    case pull = "Pull", turn = "Turn", lamp = "Lamp"
    var id: String { rawValue }
    var sign: String { self == .pull ? "hand.pinch.fill" : self == .turn ? "rotate.3d" : "lightbulb.fill" }
    var words: String { self == .pull ? "Pull at the face. Drag beside it to walk round." : self == .turn ? "Drag to walk round. Pinch to come closer." : "Drag to move the lamp." }
}

struct Main: View {
    @ObservedObject var p: Puppet
    let awake: Bool
    @State private var hand = Hand.pull
    @State var open: Int?
    @State private var hint = true
    var body: some View {
        GeometryReader { g in
            let wide = g.size.width > g.size.height, i = g.safeAreaInsets
            let a = wide ? AnyLayout(HStackLayout(spacing: 0)) : AnyLayout(VStackLayout(spacing: 0))
            a {
                ZStack {
                    Screen(p: p, hand: hand, awake: awake, touched: { if hint { withAnimation { hint = false } } })
                    VStack(spacing: 0) {
                        top; Spacer()
                        if hint, open == nil, p.line == nil { Text(hand.words).font(.subheadline).lineLimit(1).minimumScaleFactor(0.7).padding(.horizontal, 14).padding(.vertical, 8).background(.ultraThinMaterial, in: Capsule()).padding(.bottom, 10).allowsHitTesting(false) }
                        Said(p: p).padding(.bottom, 10); bar
                    }.padding(EdgeInsets(top: max(14, i.top + 4), leading: max(14, i.leading), bottom: open != nil && !wide ? 12 : max(14, i.bottom), trailing: open != nil && wide ? 14 : max(14, i.trailing)))
                }
                if let t = open {
                    Panel(p: p, tab: Binding(get: { t }, set: { open = $0 }), close: { withAnimation(.snappy) { open = nil } })
                        .padding(EdgeInsets(top: wide ? i.top : 4, leading: wide ? 0 : i.leading, bottom: 0, trailing: i.trailing)).background(Color(white: 0.09))
                        .frame(width: wide ? min(360, g.size.width * 0.46) + i.trailing : nil, height: wide ? nil : g.size.height * 0.46 + i.bottom)
                        .transition(.move(edge: wide ? .trailing : .bottom))
                }
            }.ignoresSafeArea()
        }.background(.black)
    }
    private var top: some View {
        HStack(spacing: 8) {
            ForEach(p.heads.indices, id: \.self) { i in
                Button { if p.beside != nil { p.beside = nil }; p.chosen = i } label: { Text(p.heads[i].name).padding(.horizontal, 14).padding(.vertical, 9) }.buttonStyle(Chip(on: p.beside == nil && p.chosen == i))
            }
            if p.heads.count > 1 { Button { p.beside = p.beside == nil ? (p.chosen + 1) % p.heads.count : nil } label: { Text("Both").padding(.horizontal, 14).padding(.vertical, 9) }.buttonStyle(Chip(on: p.beside != nil)) }
            Spacer()
            Button { p.round = SIMD2(-45, 2); p.zoom = 0.95 } label: { Image(systemName: "arrow.counterclockwise").frame(width: 40, height: 40) }.buttonStyle(Chip(on: false)).accessibilityLabel("Back to the first view")
        }.font(.subheadline.weight(.semibold))
    }
    private var bar: some View {
        HStack(spacing: 6) {
            ForEach(Hand.allCases) { h in
                Button { hand = h; withAnimation { hint = true } } label: { Image(systemName: h.sign).frame(width: 42, height: 44) }.buttonStyle(Chip(on: hand == h)).accessibilityLabel(h.rawValue)
            }
            Spacer(minLength: 4)
            if open == nil {                                    // once it is open the panel has them itself
                ForEach(Array(["Talk", "Face", "Light"].enumerated()), id: \.0) { i, n in
                    Button { withAnimation(.snappy) { open = i } } label: { Text(n).lineLimit(1).minimumScaleFactor(0.8).padding(.horizontal, 10).frame(height: 44) }.buttonStyle(Chip(on: false))
                }
            }
        }.font(.subheadline.weight(.semibold))
    }
}

struct Chip: ButtonStyle {
    let on: Bool
    func makeBody(configuration c: Configuration) -> some View {
        c.label.foregroundStyle(on ? AnyShapeStyle(.black) : AnyShapeStyle(.primary)).background(on ? AnyShapeStyle(.tint) : AnyShapeStyle(.ultraThinMaterial), in: Capsule()).contentShape(Capsule()).opacity(c.isPressed ? 0.7 : 1)
    }
}

// MARK: the picture and the fingers

final class Eye: MTKView {
    weak var p: Puppet?
    var hand = Hand.pull, touched: () -> Void = {}
    private var free: [ObjectIdentifier: CGPoint] = [:], held: Set<ObjectIdentifier> = []
    private var share: CGFloat = 1, looked = CACurrentMediaTime(), timer: Timer?

    override func didMoveToWindow() {
        super.didMoveToWindow(); isMultipleTouchEnabled = true; timer?.invalidate(); timer = nil
        if window != nil { timer = Timer.scheduledTimer(withTimeInterval: 0.6, repeats: true) { [weak self] _ in self?.weigh() } }
    }
    override func layoutSubviews() { super.layoutSubviews(); size() }
    private func size() {
        let k = (window?.screen.nativeScale ?? 2) * share, s = CGSize(width: max(16, (bounds.width * k / 8).rounded() * 8), height: max(16, (bounds.height * k / 8).rounded() * 8))
        if drawableSize != s { drawableSize = s }
    }
    /// As sharp as this phone can draw it sixty times a second.
    private func weigh() {
        guard let p, !isPaused, p.rate > 0 else { return }
        let t = CGFloat(p.chipTime), was = share
        if t > 14.5 { share = max(0.45, share * max(0.75, (12 / t).squareRoot())) } else if t < 9, share < 1 { share = min(1, share * 1.07) }
        if share < 0.7, t > 15, !p.old { p.old = true; share = 0.8 }          // finer dots are worth more than the last hairs
        if share != was { size() }
    }

    private func uv(_ t: UITouch) -> SIMD2<Float> { let q = t.location(in: self); return SIMD2(Float(q.x / max(1, bounds.width)), Float(q.y / max(1, bounds.height))) }
    override func touchesBegan(_ ts: Set<UITouch>, with e: UIEvent?) {
        touched()
        for t in ts {
            let k = ObjectIdentifier(t)
            if hand == .pull, free.isEmpty, let p, p.grab(k.hashValue, uv(t)) { held.insert(k); UIImpactFeedbackGenerator(style: .soft).impactOccurred(intensity: 0.6) } else { free[k] = t.location(in: self) }
            if t.tapCount == 2, free[k] != nil, let p { p.round = SIMD2(-45, 2); p.zoom = 0.95 }
        }
    }
    override func touchesMoved(_ ts: Set<UITouch>, with e: UIEvent?) {
        guard let p else { return }
        let was = free
        for t in ts { let k = ObjectIdentifier(t); if held.contains(k) { p.drag(k.hashValue, uv(t)) } else if free[k] != nil { free[k] = t.location(in: self) } }
        guard !was.isEmpty, was != free else { return }
        func mid(_ d: [ObjectIdentifier: CGPoint]) -> CGPoint { let n = CGFloat(d.count); return CGPoint(x: d.values.map(\.x).reduce(0, +) / n, y: d.values.map(\.y).reduce(0, +) / n) }
        func far(_ d: [ObjectIdentifier: CGPoint]) -> CGFloat { let m = mid(d); return d.values.map { hypot($0.x - m.x, $0.y - m.y) }.reduce(0, +) }
        let a = mid(was), b = mid(free), x = Float(b.x - a.x), y = Float(b.y - a.y)
        if hand == .lamp, free.count == 1 { p.lampAt = SIMD2(p.lampAt.x + x * 0.6, max(-60, min(85, p.lampAt.y - y * 0.5))) }
        else { p.round = SIMD2(p.round.x - x * 0.42, max(-50, min(70, p.round.y + y * 0.35))) }
        if free.count > 1, far(was) > 8 { p.zoom = max(0.45, min(7, p.zoom * Float(far(free) / far(was)))) }
    }
    override func touchesEnded(_ ts: Set<UITouch>, with e: UIEvent?) { lift(ts) }
    override func touchesCancelled(_ ts: Set<UITouch>, with e: UIEvent?) { lift(ts) }
    private func lift(_ ts: Set<UITouch>) {
        for t in ts { let k = ObjectIdentifier(t); free[k] = nil; if held.remove(k) != nil { p?.letGo(k.hashValue); UIImpactFeedbackGenerator(style: .light).impactOccurred(intensity: 0.8) } }
    }
}

struct Screen: UIViewRepresentable {
    let p: Puppet, hand: Hand, awake: Bool, touched: () -> Void
    func makeUIView(context: Context) -> Eye {
        let v = Eye(frame: .zero, device: p.device); v.p = p; v.delegate = p; v.colorPixelFormat = .bgra8Unorm; v.preferredFramesPerSecond = 60; v.autoResizeDrawable = false
        (v.layer as? CAMetalLayer)?.colorspace = CGColorSpace(name: CGColorSpace.sRGB); return v
    }
    func updateUIView(_ v: Eye, context: Context) { v.hand = hand; v.touched = touched; if v.isPaused == awake { v.isPaused = !awake; if !awake { p.letAllGo() } } }
}

extension Line { /// Without how it is to be said.
    var plain: String { words.replacingOccurrences(of: "\\[[^\\]]*\\]\\s*", with: "", options: .regularExpression) } }

/// The line being said.
struct Said: View {
    @ObservedObject var p: Puppet
    var body: some View {
        if let l = p.line, p.playing || !l.id.hasPrefix("touch.") {
            VStack(spacing: 2) {
                HStack(spacing: 6) {
                    if !l.id.hasPrefix("touch.") { Button { p.toggle() } label: { Image(systemName: p.playing ? "pause.fill" : "play.fill").frame(width: 36, height: 36) }.accessibilityLabel(p.playing ? "Pause" : "Play") }
                    Text(l.plain).font(.subheadline).lineLimit(2).minimumScaleFactor(0.8).frame(maxWidth: .infinity, alignment: .leading)
                    if !l.id.hasPrefix("touch.") {
                        Button { p.speed = p.speed == 1 ? 0.5 : p.speed == 0.5 ? 0.25 : 1 } label: { Text(p.speed == 1 ? "1×" : p.speed == 0.5 ? "½×" : "¼×").font(.subheadline).frame(width: 34, height: 36) }.accessibilityLabel("Speed")
                        Button { p.hush() } label: { Image(systemName: "xmark").font(.subheadline).frame(width: 32, height: 36) }.accessibilityLabel("Stop")
                    }
                }
                if !p.playing, !l.id.hasPrefix("touch.") { Slider(value: Binding(get: { min(p.end, max(-0.5, p.at)) }, set: { p.scrub($0) }), in: -0.5...max(0, p.end)).accessibilityLabel("Moment in the line").padding(.horizontal, 6) }
            }.padding(.horizontal, 10).padding(.vertical, 5).frame(maxWidth: 480, alignment: .leading).background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 16))
        }
    }
}

// MARK: the panel

struct Panel: View {
    @ObservedObject var p: Puppet
    @Binding var tab: Int
    let close: () -> Void
    var body: some View {
        VStack(spacing: 0) {
            HStack {
                Picker("What to change", selection: $tab) { Text("Talk").tag(0); Text("Face").tag(1); Text("Light").tag(2) }.pickerStyle(.segmented)
                Button(action: close) { Image(systemName: "xmark.circle.fill").font(.title2).foregroundStyle(.secondary).frame(width: 44, height: 44) }.accessibilityLabel("Close")
            }.padding(.leading, 16).padding(.trailing, 6).padding(.vertical, 6)
            ScrollView { Group { switch tab { case 0: Talk(p: p); case 1: Face(p: p); default: Lamps(p: p) } }.padding(.horizontal, 16).padding(.bottom, 30) }
        }
    }
}

struct Talk: View {
    @ObservedObject var p: Puppet
    @State private var spoil = false
    var body: some View {
        let all = p.lines.filter { $0.who == p.chosen }
        LazyVStack(alignment: .leading, spacing: 0) {
            if p.beside != nil { Text("\(p.person.name)'s lines. Touch the other face for theirs.").font(.caption).foregroundStyle(.secondary); Toggle("Both faces make every line", isOn: $p.chorus).padding(.vertical, 6) }
            ForEach(all.filter { !$0.story }) { row($0) }
            if !p.person.touchy.isEmpty { Text("When you pull").font(.headline).padding(.top, 14); ForEach(p.person.touchy) { row($0) } }
            Toggle("The rest of the story (spoilers)", isOn: $spoil).padding(.vertical, 12)
            if spoil { ForEach(all.filter(\.story)) { row($0) } }
        }
    }
    private func row(_ l: Line) -> some View {
        Button { p.say(l) } label: {
            HStack(alignment: .firstTextBaseline) { Text(l.plain).multilineTextAlignment(.leading).lineLimit(3).foregroundStyle(p.line == l ? AnyShapeStyle(.tint) : AnyShapeStyle(.primary)); Spacer(); Text(String(format: "%.0f s", max(1, l.seconds))).font(.caption).foregroundStyle(.secondary) }.padding(.vertical, 7).frame(minHeight: 44).contentShape(Rectangle())
        }.buttonStyle(.plain)
    }
}

struct Face: View {
    @ObservedObject var p: Puppet
    private static let looks: [(String, [String: Float])] = [
        ("Calm", [:]),
        ("Smile", ["mouthSmile": 0.62, "cheekSquint": 0.45, "cheekRaiser": 0.4, "eyeSquint": 0.2, "mouthUpperUp": 0.12]),
        ("Worried", ["browInnerUp": 0.8, "mouthFrown": 0.3, "eyeWide": 0.15, "mouthPress": 0.25]),
        ("Angry", ["browDown": 0.85, "eyeSquint": 0.35, "noseSneer": 0.35, "mouthPress": 0.5, "jawForward": 0.2]),
        ("Startled", ["browInnerUp": 0.7, "browOuterUp": 0.8, "eyeWide": 0.8, "jawOpen": 0.3]),
        ("Grief", ["browInnerUp": 0.9, "browDown": 0.25, "eyeSquint": 0.5, "mouthFrown": 0.55, "mouthStretch": 0.25, "mouthShrugLower": 0.35])]
    private static let parts: [(String, [(String, String)])] = [
        ("Mouth", [("Open", "jawOpen"), ("Smile", "mouthSmile"), ("Frown", "mouthFrown"), ("Pucker", "mouthPucker"), ("Funnel", "mouthFunnel"), ("Stretch", "mouthStretch"), ("Press", "mouthPress"), ("Upper lip up", "mouthUpperUp"), ("Lower lip down", "mouthLowerDown")]),
        ("Eyes and brows", [("Blink", "eyeBlink"), ("Squint", "eyeSquint"), ("Wide", "eyeWide"), ("Brows in and up", "browInnerUp"), ("Brows out and up", "browOuterUp"), ("Brows down", "browDown")]),
        ("Cheeks and nose", [("Puff", "cheekPuff"), ("Raise", "cheekRaiser"), ("Sneer", "noseSneer")])]
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            LazyVGrid(columns: [GridItem(), GridItem(), GridItem()]) {
                ForEach(Self.looks, id: \.0) { n, l in Button { var e: [String: Float] = [:]; for (k, v) in l { for q in names(k) { e[q] = v } }; p.extra = e } label: { Text(n).frame(maxWidth: .infinity, minHeight: 40) }.buttonStyle(Chip(on: false)) }
            }
            Toggle("Looks at you", isOn: $p.lookAtMe); Toggle("Alive between lines", isOn: $p.idle); if p.person.hasGlasses { Toggle("Glasses", isOn: $p.glasses) }
            Knob("Lip movement", $p.lips, 0...1.6, 1); Knob("Head movement", $p.head, 0...1.6, 1)
            ForEach(Self.parts, id: \.0) { title, list in
                Text(title).font(.headline).padding(.top, 6)
                ForEach(list.filter { !names($0.1).isEmpty }, id: \.1) { t, k in Knob(t, Binding(get: { names(k).compactMap { p.extra[$0] }.max() ?? 0 }, set: { v in for q in names(k) { p.extra[q] = v == 0 ? nil : v } }), 0...1, 0) }
            }
        }
    }
    private func names(_ k: String) -> [String] { p.shapes.filter { $0 == k || $0 == k + "_L" || $0 == k + "_R" } }
}

struct Lamps: View {
    @ObservedObject var p: Puppet
    @State private var out: Out?
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            LazyVGrid(columns: [GridItem(), GridItem()]) { ForEach(Light.allCases) { l in Button { p.light = l } label: { Text(l.rawValue).font(.subheadline).lineLimit(1).minimumScaleFactor(0.8).padding(.horizontal, 8).frame(maxWidth: .infinity, minHeight: 40) }.buttonStyle(Chip(on: p.light == l)) } }
            Knob("Rain on skin", $p.wet, 0...0.4, 0.22); Knob("Brightness", $p.bright, -4...3, 0); Knob("Cold to warm", $p.warm, 0...1, 0.8)
            Knob("Lamp round", $p.lampAt.x, -180...180, -21); Knob("Lamp height", $p.lampAt.y, -60...85, 26)
            Toggle("As on an older iPhone", isOn: $p.old)
            Button { let u = FileManager.default.temporaryDirectory.appendingPathComponent("\(p.cast.map { p.heads[$0].name }.joined(separator: " and ")).png"); p.save(p.target(1620, 2025), to: u); out = Out(url: u) } label: { Label("Share a picture", systemImage: "square.and.arrow.up").frame(maxWidth: .infinity, minHeight: 44) }.buttonStyle(Chip(on: false))
            Text(p.cost).font(.caption).monospacedDigit().foregroundStyle(.secondary)
        }.sheet(item: $out) { Sharing(url: $0.url) }
    }
    struct Out: Identifiable { let url: URL; var id: URL { url } }
}
struct Sharing: UIViewControllerRepresentable {
    let url: URL
    func makeUIViewController(context: Context) -> UIActivityViewController { UIActivityViewController(activityItems: [url], applicationActivities: nil) }
    func updateUIViewController(_ v: UIActivityViewController, context: Context) {}
}

/// A slider with its name and value; a touch on the value puts it back.
struct Knob: View {
    let name: String; @Binding var v: Float; let range: ClosedRange<Float>, rest: Float
    init(_ n: String, _ v: Binding<Float>, _ r: ClosedRange<Float>, _ rest: Float) { name = n; _v = v; range = r; self.rest = rest }
    var body: some View {
        HStack {
            Text(name).font(.subheadline).frame(width: 112, alignment: .leading).lineLimit(1).minimumScaleFactor(0.8)
            Slider(value: $v, in: range).accessibilityLabel(name)
            Button { v = rest } label: { Text(String(format: range.upperBound > 10 ? "%.0f" : "%.2f", v)).font(.caption).monospacedDigit().foregroundStyle(v == rest ? .tertiary : .primary).frame(width: 40, height: 36, alignment: .trailing) }.buttonStyle(.plain)
        }
    }
}

// MARK: trying it without a hand

enum Trial {
    /// The screen at the sizes of several iPhones, both of a folding one's among them. The insets stand for the camera and the home bar.
    static func layout(_ p: Puppet, _ dir: String) {
        let d = URL(fileURLWithPath: dir); try? FileManager.default.createDirectory(at: d, withIntermediateDirectories: true)
        let up = UIEdgeInsets(top: 59, left: 0, bottom: 34, right: 0), side = UIEdgeInsets(top: 0, left: 59, bottom: 21, right: 59), low = UIEdgeInsets(top: 24, left: 0, bottom: 21, right: 0)
        var jobs: [(String, CGSize, UIEdgeInsets, Int?, Bool)] = []
        for (n, s, i) in [("duo-out", CGSize(width: 678, height: 466), low), ("duo-in", CGSize(width: 951, height: 669), low), ("tall", CGSize(width: 375, height: 812), up), ("wide", CGSize(width: 852, height: 393), side)] { for t in [nil, 0, 1, 2] as [Int?] { jobs.append((n, s, i, t, t == nil && n != "tall")) } }
        guard let scene = UIApplication.shared.connectedScenes.first as? UIWindowScene else { return }
        func next(_ k: Int) {
            guard k < jobs.count else { exit(0) }
            let (n, s, i, t, both) = jobs[k]; p.beside = both ? 1 - p.chosen : nil; if t == nil, n != "tall" { p.say(p.lines.first { !$0.story && $0.face == nil }!) } else { p.hush() }; if t == 0 { p.say(p.lines.first { !$0.story && $0.face == nil }!); p.scrub(1) }
            let w = UIWindow(windowScene: scene), h = UIHostingController(rootView: Main(p: p, awake: true, open: t).preferredColorScheme(.dark).tint(Color(red: 1, green: 0.72, blue: 0.42)))
            w.frame = CGRect(origin: .zero, size: s); w.rootViewController = h; h.additionalSafeAreaInsets = i; w.windowLevel = .alert; w.isHidden = false
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.6) {
                let f = UIGraphicsImageRendererFormat(); f.scale = 1.5
                let g = UIGraphicsImageRenderer(size: s, format: f).image { _ in w.drawHierarchy(in: CGRect(origin: .zero, size: s), afterScreenUpdates: true) }
                try? g.pngData()?.write(to: d.appendingPathComponent("\(n)-\(t.map { ["talk", "face", "light"][$0] } ?? "bare").png")); print(n, h.view.safeAreaInsets); w.isHidden = true; next(k + 1)
            }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 1) { next(0) }
    }
    static func run(_ p: Puppet, _ dir: String) {
        let d = URL(fileURLWithPath: dir); try? FileManager.default.createDirectory(at: d, withIntermediateDirectories: true)
        let w = 780, h = 1000, t = p.target(w, h)
        func wait(_ s: Double) { for _ in 0..<Int(s * 60) { p.step(1 / 60, silent: true) } }
        func shot(_ n: String) { p.save(t, to: d.appendingPathComponent(n + ".png")) }
        for i in p.heads.indices {
            p.chosen = i; p.light = .studio; p.round = SIMD2(0, 2); p.wet = 0.1
            for _ in 0..<8 { wait(0.2); _ = p.bytes(t); usleep(80000) }
            let n = p.heads[i].id; shot("\(n)-0")
            func pull(_ name: String, _ from: [SIMD2<Float>], _ to: [SIMD2<Float>]) {
                p.round = SIMD2(0, 2); _ = p.bytes(t)
                let ok = from.enumerated().map { p.grab($0.0, $0.1) }; for k in 1...20 { for j in from.indices { p.drag(j, from[j] + (to[j] - from[j]) * (Float(k) / 20)) }; wait(1 / 60.0) }; wait(0.4)
                shot("\(n)-\(name)"); let s = p.heads[i].pinches.map { simd_length($0.grab.pull.xyz) * 1000 }
                for j in from.indices { p.letGo(j) }; wait(0.05); shot("\(n)-\(name)-after"); wait(2)
                print(n, name, ok, s.map { String(format: "%.1f mm", $0) }, "after 2 s:", p.heads[i].pinches.map(\.on), p.line?.words ?? "-"); p.hush()
            }
            pull("cheek", [SIMD2(0.66, 0.60)], [SIMD2(0.90, 0.56)])
            pull("both", [SIMD2(0.36, 0.60), SIMD2(0.64, 0.60)], [SIMD2(0.12, 0.60), SIMD2(0.88, 0.60)])
            pull("nose", [SIMD2(0.50, 0.53)], [SIMD2(0.62, 0.36)])
            pull("lip", [SIMD2(0.50, 0.68)], [SIMD2(0.50, 0.90)])
            pull("eye", [SIMD2(0.62, 0.50)], [SIMD2(0.80, 0.62)])
            p.round = SIMD2(-50, 2); wait(0.5); _ = p.bytes(t); p.light = .seat; wait(0.3); shot("\(n)-seat")
        }
        print("held", Means.held / 1_000_000, "MB"); exit(0)
    }
}
