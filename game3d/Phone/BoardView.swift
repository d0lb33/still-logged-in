import SwiftUI

/// The evidence board: plum felt, paper, brass pins and one red thread.
/// `inspect` is asked to open a record. Confession, call and endings are not here: the game stages those.
struct BoardView: View {
    @ObservedObject var store: CaseStore
    let inspect: (String) -> Void
    @State private var reviewing = false
    @State private var accusing = false
    @Environment(\.accessibilityReduceMotion) private var still

    private enum Stage: Hashable { case question(Int), rebuild(Int), reveal(Int), theory, accuse, journal }
    private var stage: Stage {
        let s = store.state
        if s.revealing != nil { return s.reconstructing ? .rebuild(s.solved) : .reveal(s.solved) }
        if reviewing { return .journal }
        if store.question == nil { return store.canAccuse && (accusing || s.checkpoint != nil) ? .accuse : .journal }
        if s.solved == store.story.halfway, s.theory == nil, !store.story.leads.isEmpty { return .theory }
        return .question(s.solved)
    }

    var body: some View {
        GeometryReader { box in
            let wide = box.size.width > box.size.height * 1.15 && box.size.width >= 480
            let corner = min(26, min(box.size.width, box.size.height) * 0.07)
            ZStack {
                Felt()
                Group {
                    switch stage {
                    case .question: QuestionBoard(store: store, inspect: inspect) { store.cue("page"); reviewing = true }
                    case .rebuild(let n): RebuildView(store: store, question: store.story.questions[n]) { store.place.board = false }
                    case .reveal(let n): RevealBoard(store: store, index: n, inspect: inspect)
                    case .theory: TheoryView(store: store, inspect: inspect)
                    case .accuse: AccusationView(store: store) { store.cue("page"); accusing = false; reviewing = true }
                    case .journal: Journal(store: store, inspect: inspect, back: store.question == nil && !store.canAccuse ? nil : { store.cue("page"); reviewing = false; accusing = store.canAccuse })
                    }
                }
                .id(stage)
                .transition(still ? .opacity : .opacity.combined(with: .offset(y: 14)))
            }
            .environment(\.phoneWide, wide)
            .environment(\.phoneShort, box.size.height < 600)
            .clipShape(RoundedRectangle(cornerRadius: corner, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: corner, style: .continuous).strokeBorder(LinearGradient(colors: [Ink.hex(0x7A5B45), Ink.hex(0x2B1D18), Ink.hex(0x4B352A)], startPoint: .topLeading, endPoint: .bottomTrailing), lineWidth: 3))
            .shadow(color: .black.opacity(0.6), radius: 18, y: 10)
            .animation(still ? .easeOut(duration: 0.2) : .spring(duration: 0.45, bounce: 0.05), value: stage)
        }
        .foregroundStyle(Ink.cream)
    }
}

private struct Felt: View {
    var body: some View {
        ZStack {
            Ink.plum
            Fill(name: "felt", side: 2000, focus: .init(x: 0.12, y: 0))
        }
    }
}

// MARK: - Shared board pieces

/// Amber says "this moves the case on". Everything else is a quieter key.
struct BoardButton: View {
    let title: String
    var icon: String?
    var strong = true
    var enabled = true
    let act: () -> Void
    var body: some View {
        Button(action: act) {
            HStack(spacing: 9) {
                if let icon { Image(systemName: icon).font(.system(size: 16, weight: .semibold)) }
                Text(verbatim: title).font(.body.weight(.semibold)).multilineTextAlignment(.center)
            }
            .foregroundStyle(!enabled ? Ink.soft.opacity(0.8) : strong ? Ink.hex(0x23150F) : Ink.cream)
            .padding(.horizontal, 16).padding(.vertical, 9)
            .frame(maxWidth: .infinity, minHeight: 52)
            .background {
                RoundedRectangle(cornerRadius: 13, style: .continuous).fill(enabled && strong ? Ink.amber : Ink.hex(0x0E0A0F, 0.55))
                RoundedRectangle(cornerRadius: 13, style: .continuous).strokeBorder(enabled && strong ? .white.opacity(0.25) : Ink.line, lineWidth: 1)
            }
            .contentShape(Rectangle())
        }
        .buttonStyle(Press(shrink: 0.985))
        .disabled(!enabled)
    }
}

/// The controls keep their own row, however tall the evidence is.
struct BoardDock<Content: View>: View {
    /// Side by side when the phone is on its side, to leave the evidence the height.
    var row = false
    @ViewBuilder var content: Content
    @Environment(\.phoneWide) private var wide
    var body: some View {
        let layout = row && wide ? AnyLayout(HStackLayout(spacing: 16)) : AnyLayout(VStackLayout(spacing: 10))
        layout { content }
            .frame(maxWidth: row && wide ? 760 : 620)
            .padding(.horizontal, 16).padding(.top, wide ? 8 : 11).padding(.bottom, wide ? 10 : 15)
            .frame(maxWidth: .infinity)
            .background(LinearGradient(colors: [Ink.hex(0x100A11, 0.72), Ink.hex(0x0B070C, 0.96)], startPoint: .top, endPoint: .bottom))
            .overlay(alignment: .top) { Rectangle().fill(Ink.line).frame(height: 0.7) }
    }
}

struct Pin: View {
    var kind = "brass"
    var size: CGFloat = 46
    var body: some View {
        // The pin's point, not its head, sits at the centre of this view.
        Image(uiImage: Art.image("pin-" + kind, max: 240)).resizable().frame(width: size, height: size)
            .offset(x: size * 0.045, y: size * 0.045)
            .allowsHitTesting(false).accessibilityHidden(true)
    }
}

/// A sheet of real paper behind something.
extension View {
    func onPaper(_ kind: String, dark: Double = 0.06, tilt: Double = 0, lift: CGFloat = 1) -> some View {
        background {
            Fill(name: "paper-" + kind, side: 1100).brightness(0.10 - dark)
                .clipShape(RoundedRectangle(cornerRadius: 1.5))
                .overlay(RoundedRectangle(cornerRadius: 1.5).strokeBorder(LinearGradient(colors: [.white.opacity(0.30), .black.opacity(0.18)], startPoint: .topLeading, endPoint: .bottomTrailing), lineWidth: 0.6))
                .shadow(color: .black.opacity(0.62), radius: 1.5, x: 0.8, y: 1.2)
                .shadow(color: .black.opacity(0.42), radius: 8 * lift, x: 4 * lift, y: 7 * lift)
        }
        .tilted(tilt)
    }
    /// Drawn whole, then turned, so tilted paper has clean edges instead of steps.
    func tilted(_ degrees: Double, anchor: UnitPoint = .center) -> some View {
        padding(1).compositingGroup().rotationEffect(.degrees(degrees), anchor: anchor).padding(-1)
    }
}

/// Twisted red cotton. `slack` lets it hang.
struct RedThread: Shape {
    var a: CGPoint, b: CGPoint, slack: CGFloat
    var animatableData: AnimatablePair<AnimatablePair<CGFloat, CGFloat>, AnimatablePair<AnimatablePair<CGFloat, CGFloat>, CGFloat>> {
        get { .init(.init(a.x, a.y), .init(.init(b.x, b.y), slack)) }
        set { a = CGPoint(x: newValue.first.first, y: newValue.first.second); b = CGPoint(x: newValue.second.first.first, y: newValue.second.first.second); slack = newValue.second.second }
    }
    func path(in rect: CGRect) -> Path {
        var p = Path()
        p.move(to: a)
        p.addQuadCurve(to: b, control: CGPoint(x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 + slack))
        return p
    }
}

struct ThreadLook: View {
    let a: CGPoint, b: CGPoint
    var slack: CGFloat = 20
    var limp = false
    var body: some View {
        let line = RedThread(a: a, b: b, slack: slack)
        ZStack {
            line.stroke(.black.opacity(0.5), style: .init(lineWidth: 3.4, lineCap: .round)).offset(x: 3.5, y: 6).blur(radius: 2.4)
            line.stroke(limp ? Ink.hex(0x4A2320) : Ink.hex(0x7E1A1C), style: .init(lineWidth: 3, lineCap: .round))
            line.stroke(limp ? Ink.hex(0x74413B) : Ink.hex(0xC9403A), style: .init(lineWidth: 1.7, lineCap: .butt, dash: [2.6, 2.2]))
        }
        .allowsHitTesting(false).accessibilityHidden(true)
    }
}

// MARK: - The question, the pins and the thread

private struct PinSpot: PreferenceKey {
    static let defaultValue = [String: Anchor<CGPoint>]()
    static func reduce(value: inout [String: Anchor<CGPoint>], nextValue: () -> [String: Anchor<CGPoint>]) { value.merge(nextValue()) { $1 } }
}

private struct QuestionBoard: View {
    @ObservedObject var store: CaseStore
    let inspect: (String) -> Void
    let review: () -> Void
    @State private var filed = false
    @Environment(\.phoneWide) private var wide
    @Environment(\.accessibilityReduceMotion) private var still

    private var question: Story.Question { store.story.questions[min(store.solved, store.story.questions.count - 1)] }
    private var used: Set<String> { Set(store.state.proofs.flatMap { $0 }) }
    private var pins: [Story.Item] { store.state.pins.reversed().compactMap(store.story.item) }
    private var active: [Story.Item] { pins.filter { !used.contains($0.id) || store.state.selected.contains($0.id) } }
    private var old: [Story.Item] { pins.filter { used.contains($0.id) && !store.state.selected.contains($0.id) } }
    private var wrong: (keep: [String], reason: String)? { store.state.correction(in: store.story) }

    var body: some View {
        if wide {
            HStack(spacing: 0) {
                VStack(spacing: 0) {
                    ScrollView { heading.padding(.horizontal, 22).padding(.top, 20).padding(.bottom, 14) }
                    dock
                }
                .frame(maxWidth: 340)
                .background(Color.black.opacity(0.22))
                ScrollView { wall(columns: 3).padding(16) }
            }
        } else {
            VStack(spacing: 0) {
                ScrollView {
                    VStack(alignment: .leading, spacing: 20) { heading; wall(columns: 2) }
                        .padding(.horizontal, 18).padding(.top, 22).padding(.bottom, 26)
                }
                dock
            }
        }
    }

    // The question itself, chalked straight onto the felt.
    private var heading: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(verbatim: "Deduction \(store.solved + 1) of \(store.story.questions.count)").font(.subheadline.weight(.medium)).foregroundStyle(Ink.amber)
                Spacer()
                if store.solved > 0 {
                    Button(action: review) { Text("Look back").font(.subheadline.weight(.semibold)).foregroundStyle(Ink.soft).frame(minHeight: 44).contentShape(Rectangle()) }
                        .buttonStyle(Press()).accessibilityLabel("Look back at earlier deductions")
                }
            }
            .frame(minHeight: 30)
            Text(verbatim: question.title).font(.serif(46, .largeTitle)).accessibilityAddTraits(.isHeader)
            Text(verbatim: question.prompt).font(.title3).foregroundStyle(Ink.cream.opacity(0.94)).fixedSize(horizontal: false, vertical: true)
            Hints(store: store, question: question, inspect: inspect)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private func wall(columns: Int) -> some View {
        VStack(alignment: .leading, spacing: 22) {
            if active.isEmpty { empty } else {
                Masonry(items: active, columns: columns) { card($0) }
                    .overlayPreferenceValue(PinSpot.self) { spots in GeometryReader { threads($0, spots) } }
            }
            if !old.isEmpty {
                Button { store.cue("tap"); withAnimation(still ? nil : .spring(duration: 0.35)) { filed.toggle() } } label: {
                    HStack {
                        Text(verbatim: "Already connected, \(old.count)").font(.subheadline.weight(.semibold))
                        Image(systemName: "chevron.down").font(.system(size: 12, weight: .bold)).rotationEffect(.degrees(filed ? 180 : 0))
                    }
                    .foregroundStyle(Ink.soft).frame(minHeight: 44).contentShape(Rectangle())
                }
                .buttonStyle(Press())
                .accessibilityValue(filed ? "Shown" : "Hidden")
                if filed { Masonry(items: old, columns: columns) { card($0) }.opacity(0.78) }
            }
        }
    }

    private func card(_ item: Story.Item) -> some View {
        let s = store.state, chosen = s.selected.contains(item.id)
        let full = !s.failed && s.selected.count == question.required && !chosen
        return EvidenceCard(store: store, item: item, chosen: chosen, weak: wrong.map { chosen && !$0.keep.contains(item.id) } ?? false, faded: full, select: {
            store.cue("tap")
            withAnimation(still ? nil : .spring(duration: 0.32, bounce: 0.3)) { store.send(.select(item.id)) }
        }, inspect: { inspect(item.id) })
        .anchorPreference(key: PinSpot.self, value: .unitPoint(UnitPoint(x: 0.5, y: 0))) { [item.id: $0] }
    }

    @ViewBuilder private func threads(_ box: GeometryProxy, _ spots: [String: Anchor<CGPoint>]) -> some View {
        let ends = store.state.selected.compactMap { spots[$0] }.map { box[$0] }
        if ends.count == 2 {
            if store.state.failed {
                // It gave. Both ends hang where they were tied.
                let away: CGFloat = ends[0].x < ends[1].x ? 1 : -1
                ThreadLook(a: ends[0], b: CGPoint(x: ends[0].x + 20 * away, y: ends[0].y + 64), slack: 12, limp: true)
                ThreadLook(a: ends[1], b: CGPoint(x: ends[1].x - 14 * away, y: ends[1].y + 78), slack: 14, limp: true)
            } else {
                let far = hypot(ends[0].x - ends[1].x, ends[0].y - ends[1].y)
                ThreadLook(a: ends[0], b: ends[1], slack: min(34, 8 + far * 0.10)).transition(.opacity)
            }
        } else if let one = ends.first {
            ThreadLook(a: one, b: CGPoint(x: one.x + 16, y: one.y + 70), slack: 16)
        }
        ForEach(store.state.selected, id: \.self) { id in
            if let spot = spots[id] { Pin(kind: "oxblood").position(box[spot]) }
        }
    }

    private var empty: some View {
        let new = store.solved > 0
        return VStack(alignment: .leading, spacing: 8) {
            Text(new ? "A new lead" : "Start with a pin").font(.serif(29, .title2)).foregroundStyle(Ink.pen)
            Text(new ? "Check what’s new on the phone. The rest is out in the rooms." : "Open a record on the phone and tap Pin. What isn’t on the phone is somewhere in the room.").font(.body)
            Text("Then choose two of them here and see if they tell the same story.").font(.body)
        }
        .foregroundStyle(Ink.pen.opacity(0.92))
        .fixedSize(horizontal: false, vertical: true)
        .frame(maxWidth: 330, alignment: .leading)
        .padding(.horizontal, 20).padding(.top, 30).padding(.bottom, 24)
        .onPaper("letter", tilt: -1.6)
        .overlay(alignment: .top) { Pin(kind: "brass").offset(y: -14) }
        .padding(.top, 22)
        .frame(maxWidth: .infinity)
    }

    private var dock: some View {
        let s = store.state, ready = s.selected.count == question.required
        let names = s.selected.compactMap { store.story.item($0)?.short }
        return BoardDock {
            if let wrong {
                Text(verbatim: wrong.reason).font(.body).foregroundStyle(Ink.hex(0xF0B79B)).multilineTextAlignment(.center)
                    .fixedSize(horizontal: false, vertical: true).accessibilityAddTraits(.updatesFrequently)
                BoardButton(title: wrong.keep.isEmpty ? "Try another pair" : "Keep the lead", icon: "arrow.uturn.backward", strong: false) {
                    store.cue("unpin")
                    withAnimation(still ? nil : .spring(duration: 0.35)) { store.send(.retry) }
                }
            } else {
                Text(verbatim: names.isEmpty ? (active.count < question.required ? "Pin two records, then tie them together." : "Choose two that answer the question.")
                     : names.count == 1 ? "“\(names[0])” and what else?" : "“\(names[0])” and “\(names[1])”")
                    .font(.subheadline).foregroundStyle(names.isEmpty ? Ink.soft : Ink.cream).multilineTextAlignment(.center).lineLimit(3)
                BoardButton(title: "Connect", icon: "link", enabled: ready) {
                    let right = question.proves(s.selected)
                    store.cue(right ? (question.reconstruction == nil ? "solve" : "connect") : "miss")
                    withAnimation(still ? nil : .spring(duration: 0.4, bounce: 0.25)) { store.send(.check) }
                    UIAccessibility.post(notification: .announcement, argument: right ? "Connected" : store.state.correction(in: store.story)?.reason ?? "")
                }
            }
        }
    }
}

/// Hints come one at a time, and only the last one names anything.
private struct Hints: View {
    @ObservedObject var store: CaseStore
    let question: Story.Question
    let inspect: (String) -> Void
    var body: some View {
        let n = store.state.hints, way = store.guidance, walking = !store.missing.isEmpty, last = n >= way.count
        VStack(alignment: .leading, spacing: 4) {
            if n > 0 {
                Text(verbatim: way[min(n, way.count) - 1]).font(.body).foregroundStyle(Ink.hex(0xF0D3A4))
                    .fixedSize(horizontal: false, vertical: true)
                    .padding(.leading, 13)
                    .overlay(alignment: .leading) { Rectangle().fill(Ink.amber).frame(width: 2) }
                    .padding(.top, 6)
            }
            if last, !walking {
                ForEach(question.solutions.flatMap { $0 }.filter(store.isAvailable).reduce(into: [String]()) { if !$0.contains($1) { $0.append($1) } }, id: \.self) { id in
                    if let item = store.story.item(id) {
                        Button { inspect(id) } label: {
                            HStack(spacing: 10) {
                                AppIcon(app: item.app, size: 28)
                                Text(verbatim: item.short).font(.body.weight(.medium)).multilineTextAlignment(.leading)
                                Spacer()
                                if store.isPinned(id) { Image(systemName: "pin.fill").foregroundStyle(Ink.amber).font(.system(size: 14)) }
                                Image(systemName: "chevron.right").font(.system(size: 13, weight: .bold)).foregroundStyle(Ink.soft)
                            }
                            .frame(minHeight: 46).contentShape(Rectangle())
                        }
                        .buttonStyle(Press())
                        .accessibilityLabel("Open \(item.short)")
                    }
                }
            } else if !last {
                Button { store.cue("tap"); withAnimation { store.send(.hint) } } label: {
                    HStack(spacing: 7) {
                        Image(systemName: "lightbulb").font(.system(size: 15, weight: .medium))
                        Text(n == 0 ? "A hint" : n + 1 == way.count ? (walking ? "Tell me where" : "Tell me which two") : "Another hint").font(.subheadline.weight(.semibold))
                    }
                    .foregroundStyle(Ink.soft).frame(minHeight: 44).contentShape(Rectangle())
                }
                .buttonStyle(Press())
            }
        }
    }
}

/// Cards of different heights, packed the way a hand would pack them.
private struct Masonry<Card: View>: View {
    let items: [Story.Item]
    let columns: Int
    @ViewBuilder let card: (Story.Item) -> Card
    @Environment(\.dynamicTypeSize) private var type
    var body: some View {
        let n = type.isAccessibilitySize ? max(1, columns - 1) : columns
        HStack(alignment: .top, spacing: 15) {
            ForEach(0..<n, id: \.self) { c in
                VStack(spacing: 28) {
                    ForEach(split(n)[c]) { card($0) }
                }
                .frame(maxWidth: .infinity)
                .padding(.top, c % 2 == 1 ? 15 : 0)
            }
        }
        .padding(.top, 14)
    }
    private func split(_ n: Int) -> [[Story.Item]] {
        var out = Array(repeating: [Story.Item](), count: n), tall = Array(repeating: 0.0, count: n)
        for item in items {
            let c = tall.indices.min { tall[$0] < tall[$1] } ?? 0
            out[c].append(item)
            tall[c] += item.image != nil ? 1.35 : 1
        }
        return out
    }
}

/// One record as a thing you could hold: a print, a letter, an index card, a cassette label.
private struct EvidenceCard: View {
    @ObservedObject var store: CaseStore
    let item: Story.Item
    let chosen: Bool, weak: Bool, faded: Bool
    let select: () -> Void, inspect: () -> Void
    @State private var shake = 0.0
    @Environment(\.accessibilityReduceMotion) private var still

    private var tilt: Double { Double(item.id.unicodeScalars.reduce(7) { ($0 &* 31 &+ Int($1.value)) % 97 }) / 97 * 4 - 2 }

    var body: some View {
        Button(action: select) { face }
            .buttonStyle(Press(shrink: 0.985))
            .overlay(alignment: .bottomTrailing) {
                Button(action: inspect) {
                    Image(systemName: "arrow.up.left.and.arrow.down.right").font(.system(size: 13, weight: .bold))
                        .foregroundStyle(item.app == .audio ? Ink.cream.opacity(0.85) : Ink.pen.opacity(0.75)).frame(width: 44, height: 44).contentShape(Rectangle())
                }
                .buttonStyle(Press())
                .accessibilityLabel("Open \(item.short)")
            }
            .overlay { if chosen { RoundedRectangle(cornerRadius: 2).strokeBorder(weak ? Ink.rust : Ink.amber, lineWidth: 2.4) } }
            .overlay(alignment: .top) { if !chosen { Pin(kind: ["brass", "cream"][abs(Int(tilt * 10)) % 2]).offset(y: -23) } }
            .tilted(chosen && !weak ? tilt * 0.3 : weak ? tilt - 3 : tilt, anchor: .top)
            .scaleEffect(chosen ? 1.02 : 1)
            .offset(x: shake)
            .opacity(faded ? 0.5 : 1)
            .onChange(of: weak) { if $1, !still { withAnimation(.linear(duration: 0.07).repeatCount(5, autoreverses: true)) { shake = 5 }; DispatchQueue.main.asyncAfter(deadline: .now() + 0.36) { withAnimation { shake = 0 } } } }
            .accessibilityElement(children: .contain)
            .accessibilityLabel(item.short)
            .accessibilityAddTraits(chosen ? .isSelected : [])
    }

    @ViewBuilder private var face: some View {
        let line = store.preview(item)
        switch item.app {
        case .photos: printed(Fill(name: item.image ?? "", side: 700, focus: .init(x: 0.5, y: 0.3)), ratio: store.pack.phone.shape[item.id] ?? 1.02)
        case .feed where item.image != nil: printed(Fill(name: item.image ?? "", side: 700, focus: .init(x: 0.5, y: 0.35)), ratio: 1.2)
        case .audio:
            VStack(alignment: .leading, spacing: 8) {
                HStack(spacing: 0) {
                    ForEach(0..<30, id: \.self) { i in
                        let v = store.story.waves?[item.id].map { $0[i * $0.count / 30] } ?? Double((i * 37 + item.id.count * 13) % 41 + 6)
                        Capsule().fill(Story.App.audio.accent.opacity(0.9)).frame(height: max(2, v * 0.36)).padding(.horizontal, 0.9).frame(maxWidth: .infinity)
                    }
                }
                .frame(height: 38)
                caption(Ink.cream, Ink.soft)
            }
            .padding(.horizontal, 13).padding(.top, 24).padding(.bottom, 14)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background {
                RoundedRectangle(cornerRadius: 5).fill(LinearGradient(colors: [Ink.hex(0x2A2023), Ink.hex(0x171113)], startPoint: .top, endPoint: .bottom))
                    .overlay(alignment: .top) { Rectangle().fill(Ink.hex(0x8C2B2C)).frame(height: 7) }.clipShape(RoundedRectangle(cornerRadius: 5))
                    .overlay(RoundedRectangle(cornerRadius: 5).strokeBorder(.white.opacity(0.12), lineWidth: 0.7))
                    .shadow(color: .black.opacity(0.55), radius: 8, x: 4, y: 7)
            }
        case .messages:
            VStack(alignment: .leading, spacing: 9) {
                HStack(spacing: 8) { Faces(story: store.story, item: item, size: 34); Spacer(minLength: 0) }
                caption(Ink.pen, Ink.faded)
                Text(verbatim: line).font(.footnote).foregroundStyle(Ink.pen).lineLimit(4).multilineTextAlignment(.leading)
                    .padding(.horizontal, 10).padding(.vertical, 7).background(Ink.pen.opacity(0.10), in: RoundedRectangle(cornerRadius: 11, style: .continuous))
            }
            .paperCard("letter")
        case .mail, .feed:
            VStack(alignment: .leading, spacing: 8) {
                caption(Ink.pen, Ink.faded)
                Rectangle().fill(Ink.pen.opacity(0.25)).frame(height: 0.7)
                Text(verbatim: line).font(.footnote).foregroundStyle(Ink.pen.opacity(0.9)).lineLimit(5).multilineTextAlignment(.leading)
            }
            .paperCard("letter")
        case .notes:
            VStack(alignment: .leading, spacing: 8) {
                caption(Ink.pen, Ink.faded)
                Text(verbatim: line).font(store.pack.phone.paper[item.id] == "ledger" ? .typed(13, .footnote) : .footnote).foregroundStyle(Ink.pen.opacity(0.9)).lineLimit(5).multilineTextAlignment(.leading)
            }
            .paperCard(store.pack.phone.paper[item.id] ?? "card")
        }
    }

    private func caption(_ ink: Color, _ quiet: Color) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(verbatim: item.short).font(.serif(20, .headline)).foregroundStyle(ink).multilineTextAlignment(.leading).fixedSize(horizontal: false, vertical: true)
            Text(verbatim: item.time).font(.caption).foregroundStyle(quiet).lineLimit(1).minimumScaleFactor(0.75).padding(.trailing, 26)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private func printed(_ picture: Fill, ratio: CGFloat) -> some View {
        VStack(alignment: .leading, spacing: 9) {
            Color.clear.aspectRatio(ratio, contentMode: .fit).overlay { picture }.clipped()
                .overlay(Rectangle().strokeBorder(.black.opacity(0.25), lineWidth: 0.6))
            caption(Ink.pen, Ink.faded)
        }
        .padding(8).padding(.top, 5).padding(.bottom, 5)
        .onPaper("card", dark: 0)
    }
}

private extension View {
    func paperCard(_ kind: String) -> some View {
        padding(.horizontal, 13).padding(.top, 22).padding(.bottom, 34).frame(maxWidth: .infinity, alignment: .leading).onPaper(kind)
    }
}

// MARK: - The reveal

private struct RevealBoard: View {
    @ObservedObject var store: CaseStore
    let index: Int
    let inspect: (String) -> Void
    @State private var shown = false
    @Environment(\.accessibilityReduceMotion) private var still
    var body: some View {
        let q = store.story.questions[index]
        VStack(spacing: 0) {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    Text(verbatim: q.title).font(.serif(46, .largeTitle)).accessibilityAddTraits(.isHeader)
                    Proof(store: store, index: index, ids: store.state.revealing ?? [], inspect: inspect, lit: shown)
                }
                .frame(maxWidth: 640)
                .padding(.horizontal, 20).padding(.top, 26).padding(.bottom, 26)
                .frame(maxWidth: .infinity)
            }
            BoardDock(row: true) {
                let n = store.arriving(after: index).count
                if n > 0 { Text(verbatim: n == 1 ? "One more record is coming through." : "\(n) more records are coming through.").font(.subheadline).foregroundStyle(Ink.soft) }
                BoardButton(title: "Continue") {
                    store.cue("page")
                    store.send(.continue)
                }
            }
        }
        .onAppear { withAnimation(still ? nil : .easeOut(duration: 0.8).delay(0.55)) { shown = true } }
    }
}

/// The deduction, with both papers and the words that match marked on them.
private struct Proof: View {
    @ObservedObject var store: CaseStore
    let index: Int
    let ids: [String]
    let inspect: (String) -> Void
    var lit = true
    @Environment(\.phoneWide) private var wide
    @State private var zoomed = false

    var body: some View {
        let q = store.story.questions[index]
        VStack(alignment: .leading, spacing: 24) {
            if q.reconstruction == .photo, let strip = store.pack.phone.photo {
                Button { zoomed = true } label: {
                    Image(uiImage: Art.image(strip.image, max: 1536)).resizable().scaledToFit().padding(6).onPaper("card", dark: 0, tilt: -1.4)
                }
                .buttonStyle(Press())
                .frame(maxWidth: 420).frame(maxWidth: .infinity)
                .accessibilityLabel(strip.label)
                .fullScreenCover(isPresented: $zoomed) { Lightbox(name: strip.image, label: strip.label) { zoomed = false } }
            }
            Text(verbatim: q.reveal).font(.serif(25, .title2)).lineSpacing(4).fixedSize(horizontal: false, vertical: true)
            let layout = wide ? AnyLayout(HStackLayout(alignment: .top, spacing: 20)) : AnyLayout(VStackLayout(spacing: 30))
            layout {
                ForEach(Array(ids.enumerated()), id: \.element) { i, id in
                    if let item = store.story.item(id) { paper(item, q.excerpts?[id] ?? "", tilt: i == 0 ? -0.9 : 0.8) }
                }
            }
            .overlayPreferenceValue(PinSpot.self) { spots in
                GeometryReader { box in
                    let ends = ids.compactMap { spots[$0] }.map { box[$0] }
                    if ends.count == 2 { ThreadLook(a: ends[0], b: ends[1], slack: wide ? 26 : 0) }
                    ForEach(Array(ends.enumerated()), id: \.offset) { Pin(kind: "oxblood").position($1) }
                }
            }
            .padding(.top, 8)
        }
    }

    private func paper(_ item: Story.Item, _ quote: String, tilt: Double) -> some View {
        Button { inspect(item.id) } label: {
            VStack(alignment: .leading, spacing: 10) {
                VStack(alignment: .leading, spacing: 1) {
                    Text(verbatim: item.short).font(.serif(23, .headline)).multilineTextAlignment(.leading)
                    Text(verbatim: item.time).font(.footnote).foregroundStyle(Ink.faded)
                }
                .padding(.trailing, wide ? 0 : 26)
                Text(marked(item, quote)).font(.callout).lineSpacing(5).multilineTextAlignment(.leading).fixedSize(horizontal: false, vertical: true)
            }
            .foregroundStyle(Ink.pen)
            .padding(.horizontal, 18).padding(.top, 20).padding(.bottom, 20)
            .frame(maxWidth: .infinity, alignment: .leading)
            .onPaper(store.pack.phone.paper[item.id] ?? (item.app == .notes || item.app == .photos ? "card" : "letter"), tilt: tilt)
        }
        .buttonStyle(Press(shrink: 0.99))
        .anchorPreference(key: PinSpot.self, value: .unitPoint(UnitPoint(x: wide ? 0.5 : 0.94, y: wide ? 0.02 : 0.05))) { [item.id: $0] }
        .accessibilityLabel("\(item.short): \(quote)")
        .accessibilityHint("Opens the record")
    }

    /// The matching words with just enough around them to know where they came from.
    private func marked(_ item: Story.Item, _ quote: String) -> AttributedString {
        let text = item.text
        guard let r = text.range(of: quote) else { return AttributedString(quote) }
        let before = text[..<r.lowerBound], after = text[r.upperBound...]
        // Whole lines when they are short, otherwise back to the nearest sentence.
        let lead = before.components(separatedBy: "\n").last ?? "", tail = after.components(separatedBy: "\n").first ?? ""
        let head = lead.count > 110 ? "… " + (lead.components(separatedBy: ". ").last ?? "") : lead
        let end = tail.count > 110 ? (tail.components(separatedBy: ". ").first ?? "") + ". …" : tail
        var mid = AttributedString(quote)
        mid.backgroundColor = Ink.hex(0xE9A13B, lit ? 0.62 : 0)
        mid.font = .callout.weight(.semibold)
        return AttributedString(head) + mid + AttributedString(end)
    }
}

// MARK: - Looking back

private struct Journal: View {
    @ObservedObject var store: CaseStore
    let inspect: (String) -> Void
    let back: (() -> Void)?
    @State private var open: Int?
    @Environment(\.accessibilityReduceMotion) private var still

    var body: some View {
        let s = store.state
        VStack(spacing: 0) {
            ScrollView {
                VStack(alignment: .leading, spacing: 6) {
                    Text(s.ending != nil ? "Case closed" : store.canAccuse ? "Who did it?" : "What we know").font(.serif(46, .largeTitle)).accessibilityAddTraits(.isHeader)
                    if store.canAccuse {
                        Text(verbatim: "Read these again before you name anybody.").font(.body).foregroundStyle(Ink.cream.opacity(0.9)).padding(.bottom, 8)
                    }
                    if let theory = s.theory, theory != "open", let name = store.story.person(theory)?.name {
                        Text(verbatim: "At halfway you suspected \(name).").font(.body).foregroundStyle(Ink.soft).padding(.bottom, 8)
                    }
                    ForEach(Array(s.proofs.enumerated()), id: \.offset) { i, ids in entry(i, ids) }
                    if !store.story.nightShift.ids.isEmpty { NightShiftNote(store: store, inspect: inspect) }
                }
                .frame(maxWidth: 640)
                .padding(.horizontal, 20).padding(.top, 26).padding(.bottom, 30)
                .frame(maxWidth: .infinity)
            }
            if let back {
                BoardDock { BoardButton(title: store.canAccuse ? "Name the killer" : "Back to the question", strong: store.canAccuse, act: back) }
            }
        }
        .onAppear { open = store.solved - 1 }
    }

    private func entry(_ i: Int, _ ids: [String]) -> some View {
        let q = store.story.questions[i]
        return VStack(alignment: .leading, spacing: 14) {
            Button { store.cue("page"); withAnimation(still ? nil : .spring(duration: 0.4, bounce: 0)) { open = open == i ? nil : i } } label: {
                HStack(alignment: .firstTextBaseline, spacing: 14) {
                    Text(verbatim: "\(i + 1)").font(.serif(27, .title2, italic: true)).foregroundStyle(Ink.amber).frame(width: 20)
                    Text(verbatim: q.title).font(.serif(27, .title2))
                    Spacer()
                    Image(systemName: "chevron.down").font(.system(size: 13, weight: .bold)).foregroundStyle(Ink.soft).rotationEffect(.degrees(open == i ? 180 : 0))
                }
                .frame(minHeight: 52).contentShape(Rectangle())
            }
            .buttonStyle(Press())
            .accessibilityValue(open == i ? "Open" : "Closed")
            if open == i { Proof(store: store, index: i, ids: ids, inspect: inspect).padding(.bottom, 22) }
        }
        .overlay(alignment: .bottom) { Rectangle().fill(Ink.line).frame(height: 0.7) }
    }
}

/// The optional case. Says only what the player could already know.
private struct NightShiftNote: View {
    @ObservedObject var store: CaseStore
    let inspect: (String) -> Void
    private func unlocked(_ id: String) -> Bool { (store.story.item(id)?.unlock ?? .max) <= store.solved }
    var body: some View {
        let n = store.story.nightShift, next = n.ids.firstIndex { !store.isRead($0) }
        VStack(alignment: .leading, spacing: 8) {
            Text(verbatim: n.title).font(.serif(27, .title2, italic: true)).accessibilityAddTraits(.isHeader)
            if let next {
                let id = n.ids[next]
                Text(verbatim: store.isAvailable(id) ? n.hints[next] : unlocked(id) ? store.story.evidence?.hints?[id]?.first ?? "" : "Something about this hasn’t come through yet.").font(.body).foregroundStyle(Ink.cream.opacity(0.9))
                Text(verbatim: "\(n.ids.filter(store.isRead).count) of \(n.ids.count) found").font(.subheadline).foregroundStyle(Ink.soft)
            } else if let last = n.ids.last {
                Button { inspect(last) } label: {
                    Text(verbatim: store.pack.phone.sideFound).font(.body).foregroundStyle(Ink.amber).multilineTextAlignment(.leading).frame(minHeight: 44)
                }
                .buttonStyle(Press())
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.top, 22)
    }
}
