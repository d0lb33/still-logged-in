import SwiftUI
import UIKit

@main struct GameApp: App {
    @StateObject private var stage = Stage()
    @Environment(\.scenePhase) private var phase
    var body: some Scene {
        WindowGroup {
            Front(stage: stage)
                .onChange(of: phase, initial: true) { _, p in stage.run(p == .active) }
                .statusBarHidden()
                .persistentSystemOverlays(.hidden)
                .preferredColorScheme(.dark)
        }
    }
}

struct Front: View {
    @ObservedObject var stage: Stage
    var body: some View {
        ZStack {
            Lens3D(stage: stage).ignoresSafeArea()
            if let f = stage.failure {
                Text(f).font(.body).foregroundStyle(Ink.cream).multilineTextAlignment(.center).padding(40)
            } else if let g = stage.game {
                switch stage.act {
                case .loading: EmptyView()
                case .title: Title(stage: stage, game: g, store: g.store).transition(.opacity)
                case .intro: Intro(game: g, lines: g.store.story.intro) { stage.introDone() }.transition(.opacity)
                case .city: if let c = stage.city { ZStack { CityScreen(stage: stage, game: g, city: c, story: stage.slice != nil && stage.slice?.s.beat != .after); if let s = stage.slice { SliceView(slice: s, city: true) } }.transition(.opacity) } else if stage.slice != nil { Color.black.ignoresSafeArea() } else { CityWait().transition(.opacity) }
                case .playing: if let s = stage.slice { SliceRooms(slice: s, hud: g.hud).transition(.opacity) } else { Play(stage: stage, game: g, hud: g.hud, store: g.store).transition(.opacity) }
                }
            }
            if stage.showStats {
                Text(stage.stats).font(.caption2.monospacedDigit()).foregroundStyle(.white.opacity(0.7))
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading).padding(.leading, 16).allowsHitTesting(false)
            }
        }
    }
}

// MARK: - Before the story

struct Title: View {
    let stage: Stage, game: Game
    @ObservedObject var store: CaseStore
    @State private var settings = false
    @State private var sure = false
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Spacer()
            Text(store.story.title).font(.serif(60, .largeTitle)).foregroundStyle(Ink.cream).lineSpacing(-8)
                .shadow(color: .black.opacity(0.8), radius: 16)
                .fixedSize(horizontal: false, vertical: true)
            Text(store.story.teaser).font(.system(.body)).foregroundStyle(Ink.cream.opacity(0.85)).padding(.top, 6)
                .shadow(color: .black, radius: 8)
                .fixedSize(horizontal: false, vertical: true)
            Button { stage.startSlice() } label: {
                Text(Slice.started ? "Continue" : "Begin").font(.system(.title3, weight: .semibold))
                    .frame(maxWidth: .infinity, minHeight: 56).foregroundStyle(Ink.black).background(Ink.cream, in: RoundedRectangle(cornerRadius: 14))
            }
            .padding(.top, 26)
            Button { stage.enterCity() } label: {
                Text("Explore the city").font(.system(.title3, weight: .medium))
                    .frame(maxWidth: .infinity, minHeight: 52).foregroundStyle(Ink.cream).background(.black.opacity(0.35), in: RoundedRectangle(cornerRadius: 14)).overlay(RoundedRectangle(cornerRadius: 14).stroke(Ink.cream.opacity(0.45)))
            }
            .padding(.top, 10)
            HStack {
                Button("Settings") { settings = true }.frame(minHeight: 44)
                Spacer()
                Button("The earlier version") { stage.start() }.frame(minHeight: 44)
                if Slice.started { Spacer(); Button("Start over") { sure = true }.frame(minHeight: 44) }
            }
            .font(.system(.body, weight: .medium)).foregroundStyle(Ink.cream.opacity(0.9)).padding(.top, 10).shadow(color: .black, radius: 6)
        }
        .frame(maxWidth: 460, alignment: .leading)
        .padding(.horizontal, 28).padding(.bottom, 14)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomLeading)
        .background(LinearGradient(colors: [.clear, .black.opacity(0.78)], startPoint: .center, endPoint: .bottom).ignoresSafeArea())
        .sheet(isPresented: $settings) { SettingsView(stage: stage, game: game) }
        .confirmationDialog("Start over? Everything found so far will be lost.", isPresented: $sure, titleVisibility: .visible) {
            Button("Start over", role: .destructive) { stage.startSlice(again: true) }
        }
    }
}

struct Intro: View {
    let game: Game, lines: [String], done: () -> Void
    @State private var n = 0
    var body: some View {
        ZStack {
            LinearGradient(stops: [.init(color: .clear, location: 0.35), .init(color: .black.opacity(0.88), location: 0.86)], startPoint: .top, endPoint: .bottom).ignoresSafeArea()
            VStack(spacing: 14) {
                Text(lines[n]).font(.serif(26, .title2)).foregroundStyle(Ink.cream).lineSpacing(4).multilineTextAlignment(.leading)
                    .fixedSize(horizontal: false, vertical: true)
                    .frame(maxWidth: 540, alignment: .leading).shadow(color: .black, radius: 8).id(n).transition(.opacity)
                Text("Tap to go on").font(.footnote).foregroundStyle(Ink.soft)
            }
            .padding(.horizontal, 30).padding(.bottom, 22).frame(maxHeight: .infinity, alignment: .bottom)
        }
        .onAppear { game.readyOpening(); game.showOpening(0) }
        .onChange(of: n) { _, n in game.showOpening(n) }
        .contentShape(Rectangle())
        .onTapGesture { if n + 1 < lines.count { withAnimation(.easeInOut(duration: 0.7)) { n += 1 } } else { done() } }
        .accessibilityAddTraits(.isButton)
    }
}

// MARK: - In the rooms

struct Play: View {
    let stage: Stage, game: Game
    @ObservedObject var hud: Hud
    @ObservedObject var store: CaseStore
    @State private var menu = false
    @State private var wanted: String?
    @Environment(\.accessibilityReduceMotion) private var still

    var body: some View {
        GeometryReader { box in
            ZStack {
                if !hud.phone && hud.lines == nil && hud.paper == nil { Dots(hud: hud, box: box) { game.tap($0) } }
                words
                if hud.lines == nil && hud.paper == nil && !hud.phone && hud.holding == nil { corners }
                if let h = hud.holding {
                    VStack { Spacer(); Text(h).font(.serif(26)).foregroundStyle(Ink.cream); Text("Drag to turn it over. Tap to put it back.").font(.footnote).foregroundStyle(Ink.soft) }
                        .shadow(color: .black, radius: 6).padding(.bottom, 40).allowsHitTesting(false)
                }
                if let c = hud.card { Chapter(card: c).transition(.opacity) }
                if let p = hud.paper { Sheet(paper: p) { game.closePaper() }.transition(.opacity) }
                if let l = hud.lines { Told(lines: l, next: { game.advance() }, choose: { game.choose($0) }) }
                if hud.calling { Call(name: "Daniel Vale") { hud.calling = false; game.tell("answered") } }
                if hud.finished { Finished(game: game, store: store) { hud.finished = false; stage.leave() } }
                if hud.phone {
                    PhoneScreen(store: store, open: $wanted) { game.lowerPhone() }
                        .transition(still ? .opacity : .move(edge: .bottom).combined(with: .opacity))
                }
                if hud.loading { ProgressView().tint(Ink.cream) }
                if let f = hud.fault { Text(f).foregroundStyle(Ink.cream).padding(30) }
            }
            .animation(.spring(duration: 0.5, bounce: 0.12), value: hud.phone)
            .animation(.easeInOut(duration: 0.6), value: hud.card)
            .animation(.easeInOut(duration: 0.3), value: hud.paper)
        }
        .onReceive(game.$wanted) { wanted = $0 }
        .sheet(isPresented: $menu) { Pause(stage: stage, game: game, hud: hud, store: store) }
    }

    private var words: some View {
        VStack(spacing: 8) {
            Spacer()
            if let c = hud.caption, !hud.phone {
                Text(c).font(.footnote).foregroundStyle(Ink.soft).padding(.horizontal, 10).padding(.vertical, 4).background(.black.opacity(0.45), in: Capsule())
            }
            if let t = hud.thought, hud.lines == nil, hud.holding == nil {
                Text(t).font(.serif(23, .title3, italic: true)).foregroundStyle(Ink.cream).multilineTextAlignment(.center).lineSpacing(2)
                    .shadow(color: .black, radius: 3).shadow(color: .black.opacity(0.9), radius: 10)
                    .fixedSize(horizontal: false, vertical: true).id(t).transition(.opacity)
            }
        }
        .frame(maxWidth: 520).padding(.horizontal, 30).padding(.bottom, 84)
        .animation(.easeInOut(duration: 0.35), value: hud.thought)
        .animation(.easeInOut(duration: 0.25), value: hud.caption)
        .allowsHitTesting(false)
    }

    private var corners: some View {
        VStack {
            HStack { Spacer(); round("pause", "Pause") { menu = true } }
            Spacer()
            HStack(alignment: .bottom) {
                if hud.hasTorch { round(hud.torch ? "flashlight.on.fill" : "flashlight.off.fill", hud.torch ? "Torch off" : "Torch on") { game.toggleTorch() } }
                Spacer()
                if store.state.flags.contains("phone") {
                    round("iphone.gen1", store.unread.isEmpty ? "Maya’s phone" : "Maya’s phone, \(store.unread.count) unread", dot: !store.unread.isEmpty) { game.raisePhone() }
                }
            }
        }
        .padding(.horizontal, 18).padding(.vertical, 10)
    }
    private func round(_ icon: String, _ name: String, dot: Bool = false, _ go: @escaping () -> Void) -> some View {
        Button(action: go) {
            Image(systemName: icon).font(.system(size: 18, weight: .medium)).foregroundStyle(Ink.cream.opacity(0.92))
                .frame(width: 50, height: 50).background(.black.opacity(0.38), in: Circle())
                .overlay(alignment: .topTrailing) { if dot { Circle().fill(Ink.amber).frame(width: 11, height: 11).offset(x: -3, y: 3) } }
        }
        .accessibilityLabel(name)
    }
}

/// What can be touched, as points of light.
struct Dots: View {
    @ObservedObject var hud: Hud
    let box: GeometryProxy, tap: (SIMD2<Float>) -> Void
    var body: some View {
        // Dots are placed on the whole screen, notch included.
        let full = CGSize(width: box.size.width + box.safeAreaInsets.leading + box.safeAreaInsets.trailing, height: box.size.height + box.safeAreaInsets.top + box.safeAreaInsets.bottom)
        return ForEach(hud.dots) { d in
            ZStack {
                Circle().fill(Ink.cream.opacity(d.near ? 0.95 : 0.5)).frame(width: d.near ? 9 : 5, height: d.near ? 9 : 5)
                if d.near {
                    Circle().stroke(Ink.cream.opacity(0.45), lineWidth: 1).frame(width: 24, height: 24)
                    Text(d.label).font(.system(.footnote, weight: .medium)).foregroundStyle(Ink.cream).fixedSize().offset(y: 26)
                }
            }
            .shadow(color: .black.opacity(0.9), radius: 4)
            .position(x: CGFloat(d.x) * full.width - box.safeAreaInsets.leading, y: CGFloat(d.y) * full.height - box.safeAreaInsets.top)
            .accessibilityElement(children: .ignore)
            .accessibilityLabel(d.label)
            .accessibilityAddTraits(.isButton)
            .accessibilityAction { tap(SIMD2(d.x, d.y)) }
        }
        .allowsHitTesting(false)
    }
}

/// A chapter's name, held on the screen for a breath.
struct Chapter: View {
    let card: Hud.Card
    var body: some View {
        VStack(spacing: 6) {
            Text(card.title).font(.serif(46, .largeTitle)).foregroundStyle(Ink.cream).multilineTextAlignment(.center)
            if !card.sub.isEmpty { Text(card.sub).font(.system(.callout)).foregroundStyle(Ink.cream.opacity(0.8)) }
        }
        .shadow(color: .black, radius: 14).padding(30).frame(maxHeight: .infinity, alignment: .top).padding(.top, 90).allowsHitTesting(false)
    }
}

/// Something written, held up to read.
struct Sheet: View {
    let paper: Hud.Paper, close: () -> Void
    var body: some View {
        ZStack {
            Color.black.opacity(0.6).ignoresSafeArea()
            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    Text(paper.title).font(.serif(28)).foregroundStyle(Ink.pen)
                    Text(paper.body).font(.typed(17)).foregroundStyle(Ink.pen).lineSpacing(5)
                }
                .frame(maxWidth: .infinity, alignment: .leading).padding(26)
                .background(Fill(name: "paper-letter")).background(Ink.hex(0xDCCDB0))
                .clipShape(RoundedRectangle(cornerRadius: 3)).shadow(radius: 20).padding(.horizontal, 26).padding(.vertical, 60)
            }
            .scrollBounceBehavior(.basedOnSize).frame(maxWidth: 520)
            Text("Tap to put it back").font(.footnote).foregroundStyle(Ink.soft).frame(maxHeight: .infinity, alignment: .bottom).padding(.bottom, 18)
        }
        .contentShape(Rectangle()).onTapGesture(perform: close)
        .accessibilityAction(.escape, close)
    }
}

/// The confession, the call and the endings: one line at a time over the room.
struct Told: View {
    let lines: Hud.Lines, next: () -> Void, choose: (Int) -> Void
    var body: some View {
        VStack(spacing: 16) {
            Spacer()
            Text(lines.lines[lines.index]).font(.serif(25, .title2)).foregroundStyle(Ink.cream).lineSpacing(4).multilineTextAlignment(.leading)
                .frame(maxWidth: .infinity, alignment: .leading).id(lines.index).transition(.opacity)
                .fixedSize(horizontal: false, vertical: true)
            if lines.choices.isEmpty {
                Text("Tap to go on").font(.footnote).foregroundStyle(Ink.soft)
            } else {
                ForEach(Array(lines.choices.enumerated()), id: \.offset) { i, c in
                    Button { choose(i) } label: {
                        Text(c).font(.system(.body, weight: .medium)).multilineTextAlignment(.leading).foregroundStyle(Ink.cream)
                            .frame(maxWidth: .infinity, minHeight: 54, alignment: .leading).padding(.horizontal, 18).padding(.vertical, 6)
                            .background(Ink.plum.opacity(0.92), in: RoundedRectangle(cornerRadius: 14)).overlay(RoundedRectangle(cornerRadius: 14).stroke(Ink.line))
                    }
                }
            }
        }
        .animation(.easeInOut(duration: 0.6), value: lines.index)
        .frame(maxWidth: 540).padding(.horizontal, 28).padding(.bottom, 26)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(LinearGradient(stops: [.init(color: .clear, location: 0.2), .init(color: .black.opacity(0.72), location: 0.6), .init(color: .black.opacity(0.92), location: 1)], startPoint: .top, endPoint: .bottom).ignoresSafeArea())
        .contentShape(Rectangle())
        .onTapGesture { if lines.choices.isEmpty { next() } }
    }
}

struct Call: View {
    let name: String, answer: () -> Void
    var body: some View {
        VStack(spacing: 8) {
            Text(name).font(.serif(44, .largeTitle)).foregroundStyle(Ink.cream).padding(.top, 110)
            Text("calling").font(.body).foregroundStyle(Ink.soft)
            Spacer()
            Button(action: answer) {
                Label("Answer", systemImage: "phone.fill").font(.system(.title3, weight: .semibold)).foregroundStyle(.white)
                    .frame(maxWidth: 320, minHeight: 58).background(Color(red: 0.16, green: 0.52, blue: 0.27), in: Capsule())
            }
            .padding(.bottom, 60)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity).background(.black.opacity(0.55))
    }
}

struct Finished: View {
    let game: Game
    @ObservedObject var store: CaseStore
    let done: () -> Void
    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Spacer()
            Text(store.story.title).font(.serif(48, .largeTitle)).foregroundStyle(Ink.cream)
            if let e = store.state.ending { Text("You reached “\(store.story.endings[e].title)”. There is one other way to answer the phone.").foregroundStyle(Ink.cream.opacity(0.85)) }
            Text("You found \(store.state.readIds.count) of \(store.story.items.count) records.").foregroundStyle(Ink.soft)
            Button(action: done) { Text("Back to the title").font(.system(.body, weight: .semibold)).frame(maxWidth: .infinity, minHeight: 54).foregroundStyle(Ink.black).background(Ink.cream, in: RoundedRectangle(cornerRadius: 14)) }
                .padding(.top, 10)
            Spacer()
        }
        .frame(maxWidth: 460).padding(30).frame(maxWidth: .infinity, maxHeight: .infinity).background(.black.opacity(0.92))
    }
}

// MARK: - Pause and settings

struct Pause: View {
    let stage: Stage, game: Game
    @ObservedObject var hud: Hud
    @ObservedObject var store: CaseStore
    @Environment(\.dismiss) private var dismiss
    @State private var settings = false
    var body: some View {
        NavigationStack {
            List {
                Section {
                    if let h = store.hint { Text(h).font(.serif(22, .title3)).foregroundStyle(Ink.cream).padding(.vertical, 4) }
                    if store.state.hints < store.guidance.count {
                        Button(store.state.hints == 0 ? "Where next?" : "Tell me more") { store.send(.hint) }
                    }
                } footer: { if let q = store.question { Text(q.prompt) } }
                Section {
                    Button("Settings") { settings = true }
                    Button("Out into the city") { dismiss(); stage.enterCity() }
                    Button("Back to the title") { dismiss(); stage.leave() }
                } footer: { Text("Your place is saved as you go.") }
            }
            .navigationTitle(game.pack.rooms[game.room]?.name ?? "Paused").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
            .navigationDestination(isPresented: $settings) { SettingsForm(stage: stage, game: game) }
        }
        .tint(Ink.amber).presentationDetents([.medium, .large])
    }
}

struct SettingsView: View {
    let stage: Stage, game: Game
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        NavigationStack { SettingsForm(stage: stage, game: game).toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } } }.tint(Ink.amber)
    }
}
/// Whose work this stands on. The voices' and the face model's licences ask for these words.
struct Credits: View {
    var body: some View {
        List {
            Section("Voices") { Text("Built with Fish Audio"); Text("Every voice in this game was made by a computer. None belongs to a real person.").font(.callout).foregroundStyle(.secondary) }
            Section("People") {
                Text("Faces start from ICT-FaceKit, © 2020 USC Institute for Creative Technologies, used under the MIT License.")
                Text("Walking comes from the 100STYLE dataset by Ian Mason, Sebastian Starke and Taku Komura, used under CC BY 4.0 and changed for this game.")
                Text("Bodies start from the Blender Foundation’s Human Base Meshes, CC0.")
            }
            Section("Surfaces") { Text("Many surfaces come from Poly Haven, CC0.") }
        }
        .navigationTitle("Credits").navigationBarTitleDisplayMode(.inline)
    }
}

struct SettingsForm: View {
    @AppStorage("reduceFlashes") private var chose: Bool?                       // nil: as the phone has it, now and later
    private var fewer: Binding<Bool> { Binding(get: { chose ?? Lightning.fewer }, set: { chose = $0 }) }
    @ObservedObject var stage: Stage
    @ObservedObject var game: Game
    var body: some View {
        Form {
            Section("Looking and walking") {
                VStack(alignment: .leading) { Text("Look speed"); Slider(value: $game.settings.look, in: 0.4...2) { Text("Look speed") } }
                Toggle("Turn up and down the other way", isOn: $game.settings.invert)
                Toggle("Steady camera", isOn: $game.settings.steady)
                Toggle("Open doors with a tap only", isOn: $game.settings.tapDoors)
            }
            CitySettings()
            Section("Sound and touch") {
                Toggle("Sound", isOn: $game.settings.sound)
                Toggle("Captions for sounds", isOn: $game.settings.captions)
                Toggle("Vibration", isOn: $game.settings.haptics)
            }
            Section {
                VStack(alignment: .leading) { Text("Brightness"); Slider(value: $game.settings.bright, in: 0.6...2.2) { Text("Brightness") } }
                Picker("Picture", selection: $stage.quality) { ForEach(Governor.Mode.allCases, id: \.self) { Text($0.rawValue) } }
                Toggle("Reduce flashes", isOn: fewer)
            } footer: { Text("Reduce flashes makes lightning one soft glow. Automatic lowers the picture a little when the phone warms up. Coolest runs at 30 frames a second.") }
            Section { NavigationLink("Measurements") { MeasuresPage(stage: stage) } }
            Section { NavigationLink("Credits") { Credits() } } footer: { Text("Built with Fish Audio") }
        }
        .navigationTitle("Settings").navigationBarTitleDisplayMode(.inline)
    }
}
