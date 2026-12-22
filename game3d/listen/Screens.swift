import SwiftUI

private let cream = Color(red: 0.937, green: 0.882, blue: 0.776), amber = Color(red: 0.89, green: 0.659, blue: 0.341), dim = Color(red: 0.66, green: 0.64, blue: 0.68)

@main struct VoicemailApp: App {
    @StateObject private var test = Test()
    var body: some SwiftUI.Scene {
        WindowGroup {
            Black(test: test).preferredColorScheme(.dark).statusBarHidden().persistentSystemOverlays(.hidden)
                .onAppear {
                    UIApplication.shared.isIdleTimerDisabled = true
                    #if targetEnvironment(macCatalyst)
                    if let i = CommandLine.arguments.firstIndex(of: "-walk"), i + 1 < CommandLine.arguments.count { Task { await walk(test, URL(fileURLWithPath: CommandLine.arguments[i + 1])) } }
                    #endif
                }
        }
    }
}

struct Black: View {
    @ObservedObject var test: Test
    @Environment(\.accessibilityReduceMotion) private var still
    var body: some View {
        ZStack {
            Color.black.ignoresSafeArea()
            Ripples(count: test.rung, side: test.from, still: still)
            Group {
                switch test.scene {
                case .cover: Cover(test: test)
                case .car, .lobby, .stairs, .landing: Calling(test: test)
                case .dead: Text("Your phone dies.").font(.title3).foregroundStyle(dim)
                case .desk: Desk(test: test)
                case .tape: Tape(test: test)
                case .title: Text("STILL LOGGED IN").font(.system(.largeTitle, design: .serif)).tracking(4).foregroundStyle(cream).minimumScaleFactor(0.6).lineLimit(1).padding()
                case .ask: Ask(test: test)
                case .thanks: Thanks(test: test)
                }
            }
            .frame(maxWidth: 520)
        }
        .animation(.easeInOut(duration: test.scene == .title ? 0 : 0.6), value: test.scene)
    }
}

/// The ring, for eyes: circles that come from the side it comes from.
private struct Ripples: View {
    let count: Int, side: Test.Side, still: Bool
    @State private var began = Date.distantPast
    var body: some View {
        TimelineView(.animation(paused: Date().timeIntervalSince(began) > 3)) { c in
            let u = c.date.timeIntervalSince(began) / 2.2
            Canvas { g, s in
                guard u >= 0, u < 1 else { return }
                let at = side == .ahead ? CGPoint(x: s.width / 2, y: 0) : CGPoint(x: side == .left ? 0 : s.width, y: s.height * 0.36)
                for k in 0..<3 {
                    let v = still ? 0.35 : u - Double(k) * 0.16
                    guard v > 0, !still || k == 0 else { continue }
                    let r = 20 + v * 230, a = (1 - (still ? u : v)) * 0.6
                    g.stroke(Path(ellipseIn: CGRect(x: at.x - r, y: at.y - r, width: r * 2, height: r * 2)), with: .color(amber.opacity(a)), lineWidth: still ? 14 : 2.5)
                }
            }
        }
        .ignoresSafeArea().allowsHitTesting(false).accessibilityHidden(true)
        .onChange(of: count) { began = Date(); UIAccessibility.post(notification: .announcement, argument: side == .ahead ? "Ringing, ahead of you" : side == .left ? "Ringing, to your left" : "Ringing, to your right") }
    }
}

private struct Big: ButtonStyle {
    var bright = false
    func makeBody(configuration c: Configuration) -> some View {
        c.label.font(.body.weight(.medium)).multilineTextAlignment(.center).frame(maxWidth: .infinity, minHeight: 56).padding(.horizontal, 10)
            .foregroundStyle(bright ? .black : cream).background(bright ? cream : Color.white.opacity(0.09), in: RoundedRectangle(cornerRadius: 16)).opacity(c.isPressed ? 0.6 : 1)
    }
}

private struct Words: View {
    let said: Test.Said?
    var body: some View {
        VStack(spacing: 6) {
            if let said {
                if !said.who.isEmpty { Text(said.who).font(.footnote).foregroundStyle(dim) }
                Text(said.text).font(.title3).foregroundStyle(said.text.hasPrefix("[") ? dim : cream).multilineTextAlignment(.center)
            }
        }
        .frame(maxWidth: .infinity, minHeight: 104).padding(.horizontal, 20).accessibilityElement(children: .combine)
    }
}

private struct Cover: View {
    let test: Test
    var body: some View {
        VStack(spacing: 18) {
            Spacer()
            Text("Voicemail").font(.system(size: 46, design: .serif)).foregroundStyle(cream)
            Text("Mostly you listen. It takes about ten minutes.\nIt’s better with headphones, and it can be played with the sound off.").font(.body).foregroundStyle(dim).multilineTextAlignment(.center)
            Spacer()
            Button("Begin") { test.start() }.buttonStyle(Big(bright: true))
        }
        .padding(24)
    }
}

/// Your own phone, nearly empty.
private struct Calling: View {
    @ObservedObject var test: Test
    private var where_: String {
        switch test.scene { case .lobby: "The lobby. It’s dark."; case .stairs: "The stairs."; case .landing: "The top landing."; default: "Outside the Marlow. Rain." }
    }
    var body: some View {
        VStack(spacing: 14) {
            HStack { Text(test.time); Spacer(); Label("\(test.battery)%", systemImage: "battery.0percent").foregroundStyle(test.battery < 4 ? .red : dim) }.font(.footnote.monospacedDigit()).foregroundStyle(dim)
            ScrollView {
                VStack(spacing: 14) {
                    Text(where_).font(.system(.title2, design: .serif)).foregroundStyle(cream).padding(.top, 18)
                    if test.scene == .car {
                        VStack(alignment: .leading, spacing: 12) {
                            row("Mom", "Missed call", "10:22 PM")
                            row("Officer Pruitt", "So sorry for your loss. We still haven’t found your sister’s phone. If it turns up, please call me.", "10:36 PM")
                            row("Maya", "You called", "11:02 PM"); row("Maya", "You called", "11:05 PM")
                        }
                        .padding(16).background(Color.white.opacity(0.05), in: RoundedRectangle(cornerRadius: 16)).opacity(test.time == "11:05" ? 0 : 1)
                    }
                }
            }
            .scrollBounceBehavior(.basedOnSize)
            Text(test.calling ? "Calling Maya…" : test.declined ? "Call declined" : " ").font(.headline).foregroundStyle(test.declined ? .red : amber)
            Words(said: test.said)
            if test.scene == .car {
                HStack(spacing: 12) {
                    Button(test.window ? "Wind the window up" : "Wind the window down") { test.wind() }.buttonStyle(Big())
                    if test.maySeeDoor { Button("Go in") { test.goIn() }.buttonStyle(Big()) }
                }
                .disabled(test.busy).opacity(test.busy ? 0.3 : 1)
            } else {
                HStack(spacing: 12) { ForEach(Test.Side.allCases, id: \.self) { s in Button(s.word) { test.go(s) }.buttonStyle(Big()) } }.disabled(test.busy).opacity(test.busy ? 0.3 : 1)
            }
            Button(test.calling ? "Hang up" : "Call Maya") { test.ringMaya() }.buttonStyle(Big(bright: true)).disabled(test.busy).opacity(test.busy ? 0.3 : 1)
        }
        .padding(20)
    }
    private func row(_ a: String, _ b: String, _ c: String) -> some View {
        VStack(alignment: .leading, spacing: 2) { HStack { Text(a).font(.subheadline.weight(.semibold)).foregroundStyle(cream); Spacer(); Text(c).font(.caption).foregroundStyle(dim) }; Text(b).font(.subheadline).foregroundStyle(b.hasPrefix("Missed") ? .red : dim) }
            .accessibilityElement(children: .combine)
    }
}

private struct Desk: View {
    let test: Test
    var body: some View {
        VStack(spacing: 40) {
            Text("The projection booth. One light, face up on the desk.").font(.system(.title3, design: .serif)).foregroundStyle(cream).multilineTextAlignment(.center)
            Button { test.pickUp() } label: {
                VStack(spacing: 8) { Text("11:19").font(.system(size: 44, weight: .light)); Spacer(); Text("Jules").font(.title2.weight(.semibold)); Text("\(test.missed) missed calls").font(.subheadline).foregroundStyle(dim); Spacer() }
                    .padding(.vertical, 26).frame(width: 190, height: 340).foregroundStyle(.white).background(Color(white: 0.13), in: RoundedRectangle(cornerRadius: 30)).shadow(color: .white.opacity(0.25), radius: 50)
            }
            .accessibilityLabel("Maya’s phone. Jules, \(test.missed) missed calls")
            Words(said: test.said ?? .init(text: "Pick it up"))
        }
        .padding(24)
    }
}

private struct Tape: View {
    @ObservedObject var test: Test
    @State private var origin: Double?
    var body: some View {
        VStack(spacing: 16) {
            VStack(spacing: 4) {
                Text("New Recording").font(.system(.title, design: .serif)).foregroundStyle(cream)
                Text("9:04 PM · 1:58:11 · ended by an incoming call").font(.footnote).foregroundStyle(dim).multilineTextAlignment(.center)
            }
            .padding(.top, 12)
            Spacer(minLength: 0)
            Words(said: test.maya.line(at: test.t).map { .init(who: $0.who, text: $0.text) })
            Text(test.maya.clock(test.t)).font(.system(.title, design: .rounded).monospacedDigit().weight(.semibold)).foregroundStyle(amber)
            Wave(maya: test.maya, t: test.t).frame(height: 150).contentShape(Rectangle())
                .gesture(DragGesture(minimumDistance: 2).onChanged { g in let o = origin ?? test.t; origin = o; test.drag(to: o - g.translation.width / Wave.scale) }.onEnded { _ in origin = nil; test.drop() })
            Whole(maya: test.maya, t: test.t) { test.drag(to: $0) } end: { test.drop() }.frame(height: 64)
            HStack { Text("9:04 PM"); Spacer(); Text("11:02 PM") }.font(.caption).foregroundStyle(dim)
            HStack(spacing: 44) {
                Button { test.skip(-15) } label: { Image(systemName: "gobackward.15").font(.title) }.accessibilityLabel("Back fifteen seconds")
                Button { test.toggle() } label: { Image(systemName: test.playing ? "pause.fill" : "play.fill").font(.system(size: 40)).frame(width: 64, height: 64) }.accessibilityLabel(test.playing ? "Pause" : "Play")
                Button { test.skip(15) } label: { Image(systemName: "goforward.15").font(.title) }.accessibilityLabel("Forward fifteen seconds")
            }
            .foregroundStyle(cream).disabled(test.racing)
            Text("Drag either line to move through it.").font(.footnote).foregroundStyle(dim)
        }
        .padding(20)
        .onReceive(NotificationCenter.default.publisher(for: .nextSound)) { n in test.next(n.object as? Int ?? 1) }
    }
}

/// The recording close up. It moves under a line that stays where it is.
private struct Wave: View {
    static let scale = 7.0
    let maya: Recording, t: Double
    var body: some View {
        Canvas { g, s in
            let mid = s.width / 2, k = Self.scale / 2, first = Int((t - mid / Self.scale) * 2), last = Int((t + mid / Self.scale) * 2) + 1
            for i in max(0, first)...min(maya.wave.count - 1, max(0, last)) {
                let x = mid + (Double(i) - t * 2) * k, h = max(2, Double(maya.wave[i]) * s.height * 0.95)
                g.fill(Path(roundedRect: CGRect(x: x, y: (s.height - h) / 2, width: k - 1.2, height: h), cornerRadius: 1), with: .color(x < mid ? cream : dim.opacity(0.6)))
            }
            g.fill(Path(CGRect(x: mid - 1, y: 0, width: 2, height: s.height)), with: .color(amber))
        }
        .accessibilityHidden(true)
    }
}

/// All two hours of it. The loudest moment in each hair's breadth is what shows.
private struct Whole: View {
    let maya: Recording, t: Double, move: (Double) -> Void, end: () -> Void
    @GestureState private var held = false
    var body: some View {
        GeometryReader { b in
            Canvas { g, s in
                let n = Int(s.width / 2), per = Double(maya.wave.count) / Double(n)
                for i in 0..<n {
                    let a = Int(Double(i) * per), v = maya.wave[a..<min(maya.wave.count, max(a + 1, Int(Double(i + 1) * per)))].max() ?? 0, h = max(1.5, Double(v) * s.height)
                    g.fill(Path(CGRect(x: Double(i) * 2, y: (s.height - h) / 2, width: 1.3, height: h)), with: .color(Double(a) / 2 < t ? cream : dim.opacity(0.7)))
                }
                g.fill(Path(CGRect(x: t / maya.length * s.width - 1, y: 0, width: 2, height: s.height)), with: .color(amber))
            }
            .contentShape(Rectangle())
            .gesture(DragGesture(minimumDistance: 0).onChanged { move($0.location.x / b.size.width * maya.length) }.onEnded { _ in end() })
        }
        .accessibilityElement().accessibilityLabel("The whole recording").accessibilityValue(maya.clock(t)).accessibilityHint("Swipe up or down for the next thing on it")
        .accessibilityAdjustableAction { d in NotificationCenter.default.post(name: .nextSound, object: d == .increment ? 1 : -1) }
    }
}
extension Notification.Name { static let nextSound = Notification.Name("next sound") }

private struct Ask: View {
    @ObservedObject var test: Test
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 22) {
                Text("Three questions").font(.system(.title, design: .serif)).foregroundStyle(cream)
                Text("There are no wrong answers. Say it the way you would to a friend.").foregroundStyle(dim)
                ForEach(0..<3) { i in
                    VStack(alignment: .leading, spacing: 8) {
                        Text(Test.questions[i]).font(.headline).foregroundStyle(cream)
                        TextField("", text: $test.answers[i], axis: .vertical).lineLimit(3...8).padding(12).foregroundStyle(cream).background(Color.white.opacity(0.09), in: RoundedRectangle(cornerRadius: 12)).accessibilityLabel(Test.questions[i])
                    }
                }
                Button("Done") { test.done() }.buttonStyle(Big(bright: true))
            }
            .padding(24)
        }
        .scrollDismissesKeyboard(.interactively)
    }
}

private struct Thanks: View {
    let test: Test
    var body: some View {
        VStack(spacing: 16) {
            Spacer()
            Text("Thank you.").font(.system(.largeTitle, design: .serif)).foregroundStyle(cream)
            Text("Please hand the phone back.").foregroundStyle(dim)
            Spacer()
            ShareLink("Share these answers", item: test.report).buttonStyle(Big())
            Button("Next person") { test.again() }.buttonStyle(Big(bright: true))
        }
        .padding(24)
    }
}

#if targetEnvironment(macCatalyst)
/// "-walk FOLDER": plays itself through, in real time, and photographs each screen.
@MainActor private func walk(_ t: Test, _ out: URL) async {
    try? FileManager.default.createDirectory(at: out, withIntermediateDirectories: true)
    var n = 0
    let w = UIWindow(frame: CGRect(x: 0, y: 0, width: 393, height: 852)), h = UIHostingController(rootView: Black(test: t).preferredColorScheme(.dark))
    if let s = UIApplication.shared.connectedScenes.first as? UIWindowScene { w.windowScene = s }
    w.rootViewController = h; w.isHidden = false; h.view.frame = w.bounds; h.view.layoutIfNeeded()
    func rest(_ s: Double) async { try? await Task.sleep(for: .seconds(s)) }
    func photo(_ name: String) {
        n += 1
        let i = UIGraphicsImageRenderer(bounds: w.bounds).image { _ in h.view.drawHierarchy(in: w.bounds, afterScreenUpdates: true) }
        try? i.pngData()?.write(to: out.appendingPathComponent(String(format: "%02d-%@.png", n, name)))
    }
    await rest(1); photo("cover"); t.start(); await rest(10.5); photo("voicemail"); while t.busy { await rest(0.2) }
    photo("car"); t.wind(); t.ringMaya(); await rest(5.6); photo("ringing"); while t.calling { await rest(0.2) }
    t.ringMaya(); while t.calling { await rest(0.1) }; photo("declined"); await rest(1); t.goIn(); await rest(3); while t.busy { await rest(0.2) }
    photo("lobby"); t.ringMaya(); await rest(1.2); photo("lobby ring"); t.go(.left); await rest(3); photo("wrong way"); while t.busy { await rest(0.2) }
    t.go(.right); while t.busy { await rest(0.2) }; t.ringMaya(); await rest(5); t.go(.left); while t.busy { await rest(0.2) }; t.go(.ahead); while t.busy { await rest(0.2) }
    await rest(0.5); photo("desk"); t.pickUp(); await rest(1.5); photo("passcode"); while t.scene != .tape { await rest(0.2) }
    await rest(0.5); photo("tape")
    for (a, b, name) in [(474.0, 13.0, "912"), (539, 8, "913"), (784, 11, "917")] { t.drag(to: a); t.drop(); await rest(b * 0.6); photo(name); await rest(b * 0.4) }
    t.drag(to: 5817); t.drop(); await rest(5); photo("chair"); print("listening from", t.t); await rest(83); print("running on:", t.racing, t.t); await rest(4); photo("running on")
    while t.scene == .tape { await rest(0.05) }; photo("title"); await rest(7); photo("questions"); t.answers = ["test run", "test run", ""]; t.done(); await rest(1); photo("thanks"); print(t.report); exit(0)
}
#endif
