import SwiftUI

/// Everything the first fifteen minutes put on the glass, over the rooms and over the city alike.
struct SliceView: View {
    @ObservedObject var slice: Slice
    @ObservedObject var set: Handset
    let city: Bool
    init(slice s: Slice, city c: Bool) { slice = s; set = s.handset; city = c }
    @Environment(\.accessibilityReduceMotion) private var still
    @State private var box = CGSize(width: 852, height: 393)
    @State private var edge = EdgeInsets()
    private var wide: Bool { box.width > box.height }
    private var held: Bool { self.set.raised }                                    // a phone is up, right of the middle, or on its side across it
    private var side: Bool { held && set.wide }

    /// The measure is taken from outside. Taken from within, what is drawn could move it, and it what is drawn, without end.
    var body: some View {
        GeometryReader { b in
            let all = Room4(size: b.size, edge: b.safeAreaInsets)
            glass.frame(width: b.size.width, height: b.size.height).onAppear { size(all) }.onChange(of: all) { size(all) }
        }
    }
    private var glass: some View {
        ZStack {
            if slice.black { Color.black.ignoresSafeArea().transition(.opacity) }
            Ripples(count: slice.ripples, side: slice.side, still: still)
            if !slice.black { HandsetTouch(slice: slice, set: set) }
            if !slice.black || slice.subtitle != nil { words }
            if !slice.black { corners }
            if self.set.helping, let p = self.set.page { plain(p) }
            if slice.choices, !held { if !slice.showing { answers } else if self.set.rolling { pieces } }
            if slice.title {
                Text("STILL LOGGED IN").font(.serif(54, .largeTitle)).kerning(5).minimumScaleFactor(0.5).lineLimit(1).foregroundStyle(Ink.cream).padding(30).transition(.opacity)
            }
        }
        .animation(.easeInOut(duration: slice.black ? 0.25 : 1.1), value: slice.black)
        .animation(.easeInOut(duration: 1.6), value: slice.title)
        .animation(.easeInOut(duration: 0.35), value: held)
        .animation(.easeInOut(duration: 0.25), value: slice.choices)
        .sheet(isPresented: $slice.menu) { SlicePause(slice: slice) }
    }

    private struct Room4: Equatable { var size: CGSize, edge: EdgeInsets }
    private func size(_ r: Room4) {
        let all = CGSize(width: r.size.width + r.edge.leading + r.edge.trailing, height: r.size.height + r.edge.top + r.edge.bottom), e = r.edge
        guard abs(all.width - box.width) > 0.5 || abs(all.height - box.height) > 0.5 || abs(e.top - edge.top) > 0.5 || abs(e.bottom - edge.bottom) > 0.5 || abs(e.leading - edge.leading) > 0.5 || abs(e.trailing - edge.trailing) > 0.5 || self.set.box != box else { return }
        edge = e; box = all; self.set.edge = e; self.set.box = all
    }
    /// The left side of the phone on the dash. What there is to answer ends before it.
    private var dash: CGFloat { max(0, box.width * 0.5 - box.height * 0.262 + 8 - edge.trailing) }
    /// What the glass offers, in letters: beside the phone, or at the foot of the picture when there is no room beside it.
    private func plain(_ p: Handset.Page) -> some View {
        let beside = held && wide && !side, room = beside ? max(270, self.set.seat.mid.x - self.set.seat.long * 0.25 - edge.leading - 20) : 460
        return Ordinary(slice: slice, set: self.set, page: p).frame(maxWidth: min(room, 460)).padding(.leading, beside ? 6 : 0)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: beside ? .bottomLeading : .bottom).padding(.bottom, p == .dash || p == .line && !held ? (wide ? 84 : 226) : 6)
    }
    private var foot: CGFloat { if self.set.helping, held, !side, let p = self.set.page { return Ordinary.high(p) + (p == .pad && slice.canGiveUp ? 46 : 0) } else { return 0 } }
    /// Under a phone held upright: half of what is left there.
    private var below: CGFloat { let s = self.set.seat; return max(14, (box.height - s.mid.y - s.long / 2 - 64) / 2 - edge.bottom) }

    /// What is said, heard and advised. Beside the phone while one is up, never on it.
    private var words: some View {
        VStack(spacing: 8) {
            if !side { Spacer() }
            if let c = slice.caption { Text(c).font(.footnote).foregroundStyle(Ink.cream.opacity(0.85)).padding(.horizontal, 10).padding(.vertical, 4).background(.black.opacity(0.5), in: Capsule()) }
            if let q = slice.subtitle ?? (slice.choices ? slice.standing : nil) { Said(q: q) }
            else if held, slice.playing, let l = slice.maya.line(at: slice.t) { Said(q: .init(who: l.who, text: l.text, on: "on the recording")) }
            else if let h = slice.hint { Text(h).font(.system(.callout, weight: .medium)).foregroundStyle(Ink.cream.opacity(0.92)).shadow(color: .black, radius: 3).shadow(color: .black.opacity(0.8), radius: 10) }
            if side { Spacer() }
        }
        .multilineTextAlignment(.center).frame(maxWidth: side ? 560 : held && wide ? min(330, self.set.seat.mid.x - self.set.seat.long * 0.25 - edge.leading - 34) : 520).padding(.leading, side ? 60 : wide ? (held ? 16 : slice.choices ? 74 : box.width * 0.18) : 28).padding(.trailing, side ? 60 : wide ? (held ? 0 : slice.choices ? dash : box.width * 0.18) : 28).padding(.top, side ? 14 : 0)
        .padding(.bottom, side ? 0 : slice.choices && !held ? (wide ? (slice.showing ? 196 : 142) : slice.showing ? 398 : 294) : held ? max(wide ? 96 : below, foot > 0 ? foot + 10 : 0) : city ? (wide ? 26 : 168) : 84)
        .frame(maxWidth: .infinity, alignment: held && wide && !side ? .leading : .center)
        .allowsHitTesting(false)
    }

    /// One small kind of button for all that has no place in the world. They step back when they are left alone.
    private var corners: some View {
        VStack {
            if !city { HStack { Spacer(); key("pause", "Pause") { slice.menu = true } } }
            Spacer()
            if window, !held { HStack { Button { slice.handset.wind() } label: { Label("Window", systemImage: "arrow.turn.down.left").font(.system(.callout, weight: .semibold)).foregroundStyle(Ink.cream).shadow(color: .black, radius: 3).shadow(color: .black.opacity(0.8), radius: 9).frame(minWidth: 110, minHeight: 56) }.accessibilityLabel(slice.wound ? "Close the window" : "Wind the window down").tried("Window"); Spacer() }.padding(.bottom, wide ? 0 : 60).transition(.opacity) }
            HStack(alignment: .bottom, spacing: 12) {
                if slice.hasTorch, !held { key(slice.game.hud.torch ? "flashlight.on.fill" : "flashlight.off.fill", slice.game.hud.torch ? "Torch off" : "Torch on") { slice.game.toggleTorch(); slice.objectWillChange.send() } }
                Spacer()
                PhoneKey(slice: slice, set: slice.handset, held: held) { key("iphone.gen1", "Phone") { slice.phone() } }
            }
            .padding(.bottom, city ? (wide ? 150 : 214) : 0)
        }
        .padding(.horizontal, 18).padding(.vertical, 10)
    }
    /// It is worth saying only while it helps to hear her.
    private var window: Bool { slice.window && !slice.wound && slice.s.beat == .car && !slice.s.declined }
    private func key(_ icon: String, _ name: String, _ go: @escaping () -> Void) -> some View { SmallKey(icon: icon, name: name, go: go) }

    /// A little dusk behind letters that lie on lit dials and wet streets.
    private var shade: some View { RoundedRectangle(cornerRadius: 22).fill(.black.opacity(0.42)).blur(radius: 14).allowsHitTesting(false) }
    /// Three answers to anything. They wait, in the same quiet letters as what he said.
    private var answers: some View {
        let row = Group {
            Reply("Let it go") { slice.choose(.go) }
            Reply("Press") { slice.choose(.press) }
            Reply("Play it to him") { slice.choose(.play) }
        }
        return HStack(spacing: 0) { row }.frame(maxWidth: 372).background(shade)      // clear of the wheel and of the pedals
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottom).padding(.bottom, wide ? 80 : 226).padding(.leading, wide ? 74 : 0).padding(.trailing, wide ? dash : 0).transition(.opacity)
    }
    /// On the move the phone stays on the dash, and what there is to play him stands where the answers were.
    private var pieces: some View {
        LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 0), count: wide ? 3 : 2), spacing: 0) {
            ForEach(slice.exhibits) { e in
                Button { slice.show(e) } label: { VStack(spacing: 0) { Text(e.words.0).font(.system(.callout, weight: .semibold)).foregroundStyle(Ink.amber); Text(e.words.1).font(.system(.caption, weight: .medium)).foregroundStyle(Ink.cream) }.quiet() }.tried(e.words.0)
            }
            Button { slice.showing = false } label: { Text("Not now").font(.system(.callout, weight: .semibold)).foregroundStyle(Ink.cream).quiet() }
        }
        .frame(maxWidth: wide ? 372 : 330).background(shade).frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottom).padding(.bottom, wide ? 78 : 226).padding(.leading, wide ? 74 : 0).padding(.trailing, wide ? dash : 0).transition(.opacity)
    }
}
private extension View { func quiet() -> some View { lineLimit(1).minimumScaleFactor(0.75).shadow(color: .black, radius: 2).shadow(color: .black.opacity(0.85), radius: 8).frame(maxWidth: .infinity, minHeight: 54).contentShape(Rectangle()) } }

/// In the car the phone sits on the dash and is its own button. This one is for when it is not in view.
private struct PhoneKey<K: View>: View {
    @ObservedObject var slice: Slice
    @ObservedObject var set: Handset
    @ObservedObject var spot: Handset.Spot
    let held: Bool, key: () -> K
    init(slice s: Slice, set h: Handset, held b: Bool, key k: @escaping () -> K) { slice = s; set = h; spot = h.spot; held = b; key = k }
    var body: some View { if slice.canPhone, !held, slice.line != .calling, !set.parked || spot.quad.contains(where: { $0.x < 0.02 || $0.x > 0.98 || $0.y < 0.05 || $0.y > 0.98 }) { key() } }
}
private struct SmallKey: View {
    let icon: String, name: String, go: () -> Void
    @State private var quiet = false
    var body: some View {
        Button { quiet = false; go(); rest() } label: { Image(systemName: icon).font(.system(size: 17, weight: .medium)).foregroundStyle(Ink.cream).shadow(color: .black.opacity(0.7), radius: 3).frame(width: 50, height: 50).background(.black.opacity(0.32), in: Circle()) }
            .accessibilityLabel(name).opacity(quiet && !UIAccessibility.isVoiceOverRunning && !UIAccessibility.isDarkerSystemColorsEnabled ? 0.4 : 1).animation(.easeInOut(duration: 0.8), value: quiet).onAppear { rest() }
    }
    private func rest() { Task { try? await Task.sleep(for: .seconds(4)); quiet = true } }
}

private struct Reply: View {
    let text: String, go: () -> Void
    init(_ t: String, _ g: @escaping () -> Void) { (text, go) = (t, g) }
    var body: some View {
        Button(action: go) {
            Text(text).font(.system(.body, weight: .semibold)).foregroundStyle(Ink.amber).lineLimit(1).minimumScaleFactor(0.8).shadow(color: .black, radius: 2).shadow(color: .black.opacity(0.85), radius: 8)
                .frame(maxWidth: .infinity, minHeight: 56).contentShape(Rectangle())
        }.tried(text)
    }
}

struct Said: View {
    let q: Slice.Subtitle
    var body: some View {
        (Text(q.name.isEmpty ? "" : q.name + "   ").font(.system(.footnote, weight: .bold)).foregroundColor(Ink.amber) + Text(q.text).font(.system(.title3, weight: .medium)).foregroundColor(Ink.cream))
            .shadow(color: .black, radius: 2).padding(.horizontal, 12).padding(.vertical, 6).background(.black.opacity(0.5), in: RoundedRectangle(cornerRadius: 8)).fixedSize(horizontal: false, vertical: true)
    }
}

// MARK: - Pause

struct SlicePause: View {
    @ObservedObject var slice: Slice
    @Environment(\.dismiss) private var dismiss
    @State private var settings = false
    var body: some View {
        NavigationStack {
            List {
                Section { Text(slice.what) } header: { Text("Now") }
                Section {
                    Button("Settings") { settings = true }
                    Button("Back to the title") { dismiss(); slice.stage?.leaveSlice() }
                } footer: { Text("Your place is saved as you go.") }
            }
            .navigationTitle("Paused").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
            .navigationDestination(isPresented: $settings) { if let g = slice.stage { SettingsForm(stage: g, game: slice.game) } }
        }
        .tint(Ink.amber).presentationDetents([.medium, .large])
    }
}

/// The rooms, with this story's screens over them.
struct SliceRooms: View {
    @ObservedObject var slice: Slice
    @ObservedObject var hud: Hud
    var body: some View {
        GeometryReader { box in
            ZStack {
                if slice.screen == .none { Dots(hud: hud, box: box) { slice.game.tap($0) } }
                SliceView(slice: slice, city: false)
                if hud.loading { ProgressView().tint(Ink.cream) }
            }
        }
    }
}
