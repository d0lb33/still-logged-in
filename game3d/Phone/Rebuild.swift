import AVFoundation
import SwiftUI

/// The hands-on step after a pair is connected: line up two clocks, trace a pass, mend a tape, read a photo strip.
struct RebuildView: View {
    @ObservedObject var store: CaseStore
    let question: Story.Question
    let phone: () -> Void
    var body: some View {
        let d = store.pack.phone
        if question.reconstruction == .sync, let set = d.sync { SyncBench(store: store, set: set, phone: phone, done: done) }
        else if question.reconstruction == .access, let set = d.access { AccessBench(store: store, set: set, phone: phone, done: done) }
        else if question.reconstruction == .splice, let set = d.splice { SpliceBench(store: store, set: set, phone: phone, done: done) }
        else if question.reconstruction == .photo, let set = d.photo { PhotoBench(store: store, set: set, phone: phone, done: done) }
        // A story that sets no bench for this must not strand anybody.
        else { Color.clear.onAppear { store.send(.reconstructed) } }
    }
    private func done() {
        store.cue("solve")
        store.send(.reconstructed)
    }
}

/// The same frame round all four: what you are looking at, what to do, and one commit.
private struct Bench<Content: View>: View {
    let place: String, ask: String
    var assist: String?
    var help: () -> Void = {}
    var hint: String?, error: String?
    let action: String
    var ready = true, strong = true
    let commit: () -> Void
    let phone: () -> Void
    @ViewBuilder var content: Content
    @Environment(\.phoneWide) private var wide

    var body: some View {
        if wide {
            HStack(spacing: 0) {
                VStack(spacing: 0) {
                    ScrollView { words.padding(.horizontal, 20).padding(.top, 20) }
                    dock
                }
                .frame(maxWidth: 330).background(Color.black.opacity(0.22))
                ScrollView { content.frame(maxWidth: 560).padding(18).frame(maxWidth: .infinity) }
            }
        } else {
            VStack(spacing: 0) {
                ScrollView {
                    VStack(alignment: .leading, spacing: 20) { words; content }
                        .frame(maxWidth: 560).padding(.horizontal, 18).padding(.top, 22).padding(.bottom, 24).frame(maxWidth: .infinity)
                }
                dock
            }
        }
    }

    private var words: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(verbatim: place).font(.serif(33, .title)).accessibilityAddTraits(.isHeader)
            Text(verbatim: ask).font(.body).foregroundStyle(Ink.cream.opacity(0.94)).fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private var dock: some View {
        BoardDock {
            if let line = error ?? hint {
                Text(verbatim: line).font(.body).foregroundStyle(error == nil ? Ink.hex(0xF0D3A4) : Ink.hex(0xF0B79B)).multilineTextAlignment(.center)
                    .fixedSize(horizontal: false, vertical: true)
                    .onChange(of: line, initial: true) { UIAccessibility.post(notification: .announcement, argument: $1) }
            }
            BoardButton(title: action, strong: strong, enabled: ready, act: commit)
            HStack {
                Button(action: phone) { label("Phone", "iphone") }.buttonStyle(Press())
                Spacer()
                if let assist { Button(action: help) { label(assist, "lightbulb") }.buttonStyle(Press()) }
            }
            .padding(.vertical, -6)
        }
    }
    private func label(_ s: String, _ icon: String) -> some View {
        HStack(spacing: 6) { Image(systemName: icon).font(.system(size: 14, weight: .medium)); Text(verbatim: s).font(.subheadline.weight(.semibold)) }
            .foregroundStyle(Ink.soft).frame(minHeight: 44).contentShape(Rectangle())
    }
}

// MARK: - Two clocks

private struct SyncBench: View {
    @ObservedObject var store: CaseStore
    let set: PhoneDressing.Sync
    let phone: () -> Void, done: () -> Void
    @State private var moved: Int?
    @State private var from: Int?
    @State private var hint = false
    @State private var error: String?
    @StateObject private var duet = Duet()

    private var offset: Int { moved ?? set.start }
    private func move(_ to: Int) {
        let next = min(set.high, max(set.low, to))
        guard next != offset else { return }
        store.cue("tap")
        error = nil
        duet.stop()
        moved = next
    }

    var body: some View {
        Bench(place: set.title, ask: set.ask,
              assist: hint ? "Align for me" : "Help me align", help: { error = nil; if hint { move(0) } else { hint = true } },
              hint: !hint ? nil : offset == 0 ? set.set
                : "\(set.hint) Tap \(offset > 0 ? "Earlier" : "Later") \(abs(offset)) \(abs(offset) == 1 ? "time" : "times").",
              error: error, action: "Lock time", commit: {
                  duet.stop()
                  if offset == 0 { done() } else {
                      store.cue("miss")
                      error = set.error
                  }
              }, phone: phone) {
            VStack(alignment: .leading, spacing: 16) {
                GeometryReader { box in
                    let step = box.size.width / 28
                    VStack(spacing: 14) {
                        track(set.still.name, "Reference", set.still.record, Ink.hex(0xC9B7DA), 0)
                        track(set.moving.name, String(format: "%+.1f s", Double(offset - set.start) * set.step).replacingOccurrences(of: "-", with: "−"), set.moving.record, Ink.hex(0xEB8F72), CGFloat(offset) * step)
                            .contentShape(Rectangle())
                            .gesture(DragGesture(minimumDistance: 5).onChanged { v in
                                if from == nil { from = offset }
                                move((from ?? 0) + Int((v.translation.width / step).rounded()))
                            }.onEnded { _ in from = nil })
                            .accessibilityElement()
                            .accessibilityLabel(set.moving.name)
                            .accessibilityValue(offset == 0 ? "Lined up with \(set.still.name)" : String(format: "%.1f seconds too %@", Double(abs(offset)) * set.step, offset > 0 ? "late" : "early"))
                            .accessibilityAdjustableAction { move(offset + ($0 == .increment ? 1 : -1)) }
                    }
                    .overlay(alignment: .leading) {
                        if let at = duet.at { Rectangle().fill(Ink.cream).frame(width: 1.5).offset(x: box.size.width * at).padding(.top, 26).allowsHitTesting(false) }
                    }
                }
                .frame(height: 258)
                HStack(spacing: 10) {
                    BoardButton(title: "Earlier", icon: "arrow.left", strong: false) { move(offset - 1) }
                    Button { duet.playing ? duet.stop() : duet.play(set, offset, store: store) } label: {
                        Image(systemName: duet.playing ? "stop.fill" : "headphones").font(.system(size: 20, weight: .semibold)).foregroundStyle(Ink.amber)
                            .frame(width: 62, height: 52).background(Ink.hex(0x0E0A0F, 0.55), in: RoundedRectangle(cornerRadius: 13))
                    }
                    .buttonStyle(Press()).accessibilityLabel(duet.playing ? "Stop" : "Listen to both together")
                    BoardButton(title: "Later", icon: "arrow.right", strong: false) { move(offset + 1) }
                }
                Text(verbatim: set.foot).font(.subheadline).foregroundStyle(Ink.soft)
            }
        }
        .onDisappear { duet.stop() }
    }

    /// Sound the way a projectionist knows it: a stripe down the edge of the film.
    private func track(_ name: String, _ right: String, _ id: String, _ tint: Color, _ shift: CGFloat) -> some View {
        VStack(spacing: 6) {
            HStack {
                Text(verbatim: name).font(.subheadline.weight(.semibold))
                Spacer()
                Text(verbatim: right).font(.subheadline.weight(.semibold).monospacedDigit()).foregroundStyle(tint)
            }
            Canvas { g, size in
                let bars = store.story.waves?[id] ?? [], step = size.width / CGFloat(max(1, bars.count))
                g.fill(Path(CGRect(origin: .zero, size: size)), with: .color(Ink.hex(0x0C080B)))
                for i in -8..<48 {
                    let x = CGFloat(i) * 16 + shift.truncatingRemainder(dividingBy: 16)
                    for y in [5.0, size.height - 13] { g.fill(Path(roundedRect: CGRect(x: x, y: y, width: 8, height: 8), cornerRadius: 1.6), with: .color(Ink.hex(0x3A2B31))) }
                }
                for (i, v) in bars.enumerated() {
                    let h = max(2, (size.height - 40) * v / 100)
                    g.fill(Path(roundedRect: CGRect(x: step * CGFloat(i) + shift + step * 0.16, y: (size.height - h) / 2, width: step * 0.68, height: h), cornerRadius: 1.4), with: .color(tint))
                }
            }
            .frame(height: 92)
            .clipShape(RoundedRectangle(cornerRadius: 3))
            .overlay(RoundedRectangle(cornerRadius: 3).strokeBorder(.white.opacity(0.10), lineWidth: 0.7))
            .shadow(color: .black.opacity(0.5), radius: 7, x: 3, y: 5)
            .animation(.spring(duration: 0.25, bounce: 0.2), value: shift)
        }
    }
}

/// Both real recordings at once, as far apart as the player has left them.
@MainActor private final class Duet: ObservableObject {
    @Published private(set) var playing = false
    @Published private(set) var at: CGFloat?
    private var players = [AVAudioPlayer]()
    private var timer: Timer?
    private weak var store: CaseStore?

    func play(_ set: PhoneDressing.Sync, _ offset: Int, store: CaseStore) {
        stop()
        players = [set.still.record, set.moving.record].compactMap { PhoneFiles.story($0, "mp3") }.compactMap { try? AVAudioPlayer(contentsOf: $0) }
        guard players.count == 2 else { return }
        self.store = store
        players.forEach { $0.volume = Clip.volume }
        let gap = Double(offset) * set.step, now = players[0].deviceCurrentTime + 0.08
        players[0].play(atTime: now + max(0, -gap))
        players[1].play(atTime: now + max(0, gap))
        playing = true
        store.events.send(.listening(true))
        let start = now + max(0, -gap), length = players[0].duration, end = length + abs(gap)
        timer = Timer.scheduledTimer(withTimeInterval: 1 / 30, repeats: true) { [weak self] _ in
            MainActor.assumeIsolated {
                guard let self, let first = self.players.first else { return }
                let t = first.deviceCurrentTime - start
                if t > end { self.stop() } else { self.at = min(1, max(0, t / length)) }
            }
        }
    }
    func stop() {
        guard playing else { return }
        players.forEach { $0.stop() }
        players = []
        timer?.invalidate()
        playing = false
        at = nil
        store?.events.send(.listening(false))
    }
}

// MARK: - A pass and three keys

/// Opens a two-step bench on its second step, for the demo's pictures.
private struct TracedKey: EnvironmentKey { static let defaultValue = false }
extension EnvironmentValues { var startTraced: Bool { get { self[TracedKey.self] } set { self[TracedKey.self] = newValue } } }

private struct AccessBench: View {
    @ObservedObject var store: CaseStore
    let set: PhoneDressing.Access
    let phone: () -> Void, done: () -> Void
    @State private var traced = false
    @Environment(\.startTraced) private var second
    var body: some View {
        if traced || second { KeysBench(store: store, set: set, phone: phone, done: done).transition(.opacity) }
        else { RouteBench(store: store, set: set, phone: phone) { store.cue("connect"); withAnimation { traced = true } } }
    }
}

private struct RouteBench: View {
    @ObservedObject var store: CaseStore
    let set: PhoneDressing.Access
    let phone: () -> Void, next: () -> Void
    @State private var picked = [String]()
    @State private var hint = false
    @State private var failed = false

    private struct Tap: Identifiable { let id: String, into: Bool, pass: String, name: String }
    private var log: [Tap] {
        (store.story.item(set.log)?.body ?? "").matches(of: #/(\d:\d\d:\d\d)\s+(IN|OUT)\s+(\d+)\s+([^\n]+)/#)
            .map { Tap(id: String($0.1), into: $0.2 == "IN", pass: String($0.3), name: String($0.4)) }
    }

    var body: some View {
        Bench(place: set.route.title, ask: set.route.ask,
              assist: hint ? "Trace for me" : "Help me trace the pass", help: { failed = false; if hint { store.cue("tap"); picked = set.route.answer } else { hint = true } },
              hint: hint ? set.route.hint : nil,
              error: !failed ? nil : set.route.slips.first { slip in picked.contains { $0.hasPrefix(slip.contains) } }?.line ?? set.route.error,
              action: "Check route", ready: picked.count == 2, commit: {
                  if Set(picked) == Set(set.route.answer) { next() } else { store.cue("miss"); failed = true }
              }, phone: phone) {
            VStack(alignment: .leading, spacing: 0) {
                ForEach(log) { tap in
                    let on = picked.contains(tap.id)
                    Button {
                        store.cue("tap")
                        failed = false
                        picked = on ? picked.filter { $0 != tap.id } : Array((picked + [tap.id]).suffix(2))
                    } label: {
                        HStack(spacing: 11) {
                            Text(verbatim: tap.id).font(.typed(16, bold: true)).frame(minWidth: 72, alignment: .leading)
                            HStack(spacing: 4) {
                                Image(systemName: tap.into ? "arrow.up" : "arrow.down").font(.system(size: 12, weight: .heavy))
                                Text(verbatim: tap.into ? "IN" : "OUT").font(.typed(14, .subheadline, bold: true))
                            }
                            .foregroundStyle(tap.into ? Ink.hex(0x24446B) : Ink.hex(0x7B2B1C)).frame(minWidth: 54, alignment: .leading)
                            Text(verbatim: "\(tap.pass)  \(tap.name)").font(.typed(15)).multilineTextAlignment(.leading)
                            Spacer(minLength: 0)
                        }
                        .foregroundStyle(Ink.pen)
                        .padding(.horizontal, 14).frame(minHeight: 48)
                        .background(on ? Ink.hex(0xE9A13B, 0.58) : .clear)
                        .overlay(alignment: .bottom) { Rectangle().fill(Ink.faded.opacity(0.28)).frame(height: 0.7).padding(.horizontal, 14) }
                        .contentShape(Rectangle())
                    }
                    .buttonStyle(Press())
                    .accessibilityLabel("\(tap.into ? "Entry" : "Exit") \(tap.id), pass \(tap.pass), \(tap.name)")
                    .accessibilityAddTraits(on ? .isSelected : [])
                }
                Text(verbatim: set.route.foot).font(.typed(13, .footnote)).foregroundStyle(Ink.faded)
                    .padding(.horizontal, 14).padding(.top, 14)
            }
            .padding(.top, 22).padding(.bottom, 20)
            .onPaper("letter", tilt: -0.5)
            .overlay(alignment: .top) { Pin(kind: "brass").offset(y: -14) }
            .padding(.top, 10)
        }
    }
}

private struct KeysBench: View {
    @ObservedObject var store: CaseStore
    let set: PhoneDressing.Access
    let phone: () -> Void, done: () -> Void
    @State private var active = 0
    @State private var placed: [String]?
    @State private var hint = false
    @State private var error: String?
    @State private var drag: (key: Int, by: CGSize)?
    @State private var spots = [String: CGRect]()
    @Environment(\.dynamicTypeSize) private var type
    @Environment(\.phoneShort) private var short

    private var keys: [Story.Key] { store.story.keys }
    private var holders: [String] { placed ?? keys.map { _ in "" } }
    private var story: Story { store.story }
    /// Who signed each key out at six, from the report itself.
    private func issued(_ key: String) -> String {
        (story.item(set.log)?.body ?? "").components(separatedBy: "\n").first { $0.hasPrefix(key.capitalized + " ") }?
            .components(separatedBy: "   ").last?.split(separator: " ").first.map(String.init) ?? ""
    }

    private func give(_ key: Int, to id: String) {
        store.cue("pin")
        error = nil
        placed = holders.enumerated().map { $0 == key ? id : $1 == id ? "" : $1 }
        active = holders.firstIndex(of: "") ?? key
    }

    var body: some View {
        Bench(place: set.keys.title, ask: set.keys.ask,
              assist: hint ? "Place keys for me" : "Help me place the keys", help: { error = nil; if hint { store.cue("pin"); placed = keys.map(\.answer) } else { hint = true } },
              hint: hint ? set.keys.hint : nil,
              error: error, action: "Confirm access", ready: !holders.contains(""), commit: {
                  guard let wrong = keys.indices.first(where: { keys[$0].answer != holders[$0] }) else { return done() }
                  store.cue("miss")
                  active = wrong
                  error = set.keys.errors.indices.contains(wrong) ? set.keys.errors[wrong] : nil
              }, phone: phone) {
            VStack(alignment: .leading, spacing: 16) {
                HStack(alignment: .top, spacing: 4) { ForEach(keys.indices, id: \.self) { key($0) } }
                    .zIndex(2)
                VStack(alignment: .leading, spacing: 9) {
                    ForEach(Array((story.item(set.keys.record)?.lines ?? []).filter { line in set.keys.words.contains { line.text.range(of: "\\b\($0)\\b", options: .regularExpression) != nil } }.enumerated()), id: \.offset) { _, line in
                        (Text(verbatim: (story.person(line.from)?.first ?? "") + "  ").fontWeight(.bold) + Text(verbatim: line.text)).font(.callout).fixedSize(horizontal: false, vertical: true)
                    }
                }
                .foregroundStyle(Ink.pen).padding(15).frame(maxWidth: .infinity, alignment: .leading).onPaper("card", tilt: 0.4)
                Text(verbatim: "Who held the \(keys[active].id)?").font(.serif(24, .title3)).padding(.top, 2)
                Grid(horizontalSpacing: 9, verticalSpacing: 9) {
                    let n = type.isAccessibilitySize ? 2 : 3
                    ForEach(Array(stride(from: 0, to: story.staff.count, by: n)), id: \.self) { i in
                        GridRow { ForEach(story.staff[i..<min(i + n, story.staff.count)]) { person($0) } }
                    }
                }
            }
            .coordinateSpace(name: "keys")
            .onPreferenceChange(Spots.self) { spots = $0 }
        }
    }

    private func key(_ i: Int) -> some View {
        let holder = story.staff.first { $0.id == holders[i] }, moving = drag?.key == i ? drag!.by : .zero
        return VStack(spacing: 2) {
            Image(uiImage: Art.image("key-" + keys[i].id, max: 700)).resizable().scaledToFit().frame(height: short ? 116 : 148)
                .scaleEffect(moving == .zero ? 1 : 1.08).offset(moving)
                .gesture(DragGesture(minimumDistance: 6, coordinateSpace: .named("keys"))
                    .onChanged { v in
                        if drag == nil { store.cue("tap"); active = i; error = nil }
                        drag = (i, v.translation)
                    }
                    .onEnded { v in
                        if let id = spots.first(where: { $0.value.insetBy(dx: -8, dy: -8).contains(v.location) })?.key { give(i, to: id) }
                        withAnimation(.spring(duration: 0.35)) { drag = nil }
                    })
            Text(verbatim: "\(keys[i].id.capitalized), issued to \(issued(keys[i].id))").font(.footnote).foregroundStyle(Ink.soft).multilineTextAlignment(.center)
                .fixedSize(horizontal: false, vertical: true)
            Text(verbatim: holder.map { story.person($0.id)?.first ?? $0.name } ?? " ").font(.typed(16, bold: true)).foregroundStyle(Ink.pen)
                .frame(maxWidth: .infinity, minHeight: 34)
                .background { if holder != nil { Image(uiImage: Art.image("tape", max: 700)).resizable() } else { RoundedRectangle(cornerRadius: 3).strokeBorder(Ink.line, style: .init(lineWidth: 1, dash: [4, 4])) } }
                .padding(.top, 4)
        }
        .padding(.horizontal, 4).padding(.vertical, 8)
        .frame(maxWidth: .infinity)
        .background(active == i ? Color.white.opacity(0.07) : .clear, in: RoundedRectangle(cornerRadius: 10))
        .overlay { if active == i { RoundedRectangle(cornerRadius: 10).strokeBorder(Ink.amber.opacity(0.75), lineWidth: 1.4) } }
        .contentShape(Rectangle())
        .onTapGesture { store.cue("tap"); active = i; error = nil }
        .zIndex(moving == .zero ? 0 : 5)
        .accessibilityElement(children: .ignore)
        .accessibilityAddTraits(active == i ? [.isButton, .isSelected] : .isButton)
        .accessibilityLabel("\(keys[i].id) key")
        .accessibilityValue("Issued to \(issued(keys[i].id)). \(holder.map { "Given to \($0.name)" } ?? "Not given")")
        .accessibilityAction { active = i }
    }

    private func person(_ staff: Story.Staff) -> some View {
        let has = holders.firstIndex(of: staff.id)
        return Button { give(active, to: staff.id) } label: {
            HStack(spacing: 8) {
                VStack(alignment: .leading, spacing: 0) {
                    Text(verbatim: staff.name.split(separator: " ").first.map(String.init) ?? "").font(.body.weight(.semibold))
                    Text(verbatim: staff.job).font(.footnote).foregroundStyle(Ink.soft)
                }
                Spacer(minLength: 0)
                if let has { Image(systemName: set.keys.symbols.indices.contains(has) ? set.keys.symbols[has] : "key.fill").font(.system(size: 14)).foregroundStyle(Ink.amber) }
            }
            .padding(.horizontal, 12).frame(minHeight: 54)
            .background(Ink.hex(0x0E0A0F, 0.5), in: RoundedRectangle(cornerRadius: 11))
            .overlay(RoundedRectangle(cornerRadius: 11).strokeBorder(has == nil ? Ink.line : Ink.amber.opacity(0.7), lineWidth: 1))
            .contentShape(Rectangle())
        }
        .buttonStyle(Press())
        .background { GeometryReader { Color.clear.preference(key: Spots.self, value: [staff.id: $0.frame(in: .named("keys"))]) } }
        .accessibilityLabel("Give the \(keys[active].id) to \(staff.name), \(staff.job)")
        .accessibilityValue(has.map { "Holds the \(keys[$0].id)" } ?? "")
    }

    private struct Spots: PreferenceKey {
        static let defaultValue = [String: CGRect]()
        static func reduce(value: inout [String: CGRect], nextValue: () -> [String: CGRect]) { value.merge(nextValue()) { $1 } }
    }
}

// MARK: - A line cut out of a tape

private struct SpliceBench: View {
    @ObservedObject var store: CaseStore
    let set: PhoneDressing.Cut
    let phone: () -> Void, done: () -> Void
    @State private var picked: Int?
    @State private var hint = false
    @State private var pull: (piece: Int, by: CGFloat)?
    @Environment(\.accessibilityReduceMotion) private var still

    /// The line that was cut in is the one the story gives an original for.
    private var cut: Int { store.story.splice.firstIndex { $0.original != nil } ?? 0 }
    private var mended: Bool { picked == cut }
    private func take(_ i: Int) {
        guard !mended else { return }
        store.cue(i == cut ? "pin" : "miss")
        withAnimation(still ? nil : .spring(duration: 0.55, bounce: 0.2)) { picked = i }
    }

    var body: some View {
        Bench(place: set.title, ask: mended ? set.after : set.ask, hint: !mended && hint ? set.hint : nil,
              error: picked.flatMap { !mended && set.errors.indices.contains($0) ? set.errors[$0] : nil },
              action: mended ? "Restore recording" : hint ? "Restore for me" : "Help me find the edit", strong: mended, commit: {
                  if mended { done() } else if hint { take(cut) } else { store.cue("tap"); picked = nil; hint = true }
              }, phone: phone) {
            VStack(spacing: 0) {
                ForEach(Array(store.story.splice.enumerated()), id: \.offset) { i, piece in
                    ZStack {
                        if i == cut, mended { strip(piece.speaker, piece.original ?? "", i, old: true).transition(still ? .opacity : .move(edge: .leading).combined(with: .opacity)) }
                        else { strip(piece.speaker, piece.words, i, old: false).transition(still ? .opacity : .move(edge: .trailing).combined(with: .opacity)) }
                    }
                    .zIndex(pull?.piece == i || (i == cut && mended) ? 1 : 0)
                }
            }
            .padding(.vertical, 6)
        }
    }

    private func strip(_ speaker: String, _ words: String, _ i: Int, old: Bool) -> some View {
        let wrong = picked == i && !mended
        return VStack(alignment: .leading, spacing: 5) {
            Text(verbatim: old ? speaker + ", " + set.old : speaker).font(.subheadline.weight(.semibold)).foregroundStyle(old ? Ink.amber : Ink.soft)
            Text(verbatim: "“\(words)”").font(.serif(23, .title3)).foregroundStyle(Ink.cream).fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, minHeight: 92, alignment: .leading)
        .padding(.horizontal, 40).padding(.vertical, 14)
        .background {
            // A length of film, with the frame line where it was cut.
            ZStack {
                Ink.hex(old ? 0x1D120C : 0x0D090C)
                if old {
                    Fill(name: set.image, side: 1000, focus: .init(x: set.x, y: set.y)).brightness(0.05).padding(.horizontal, 26)
                    LinearGradient(colors: [.black.opacity(0.66), .black.opacity(0.10)], startPoint: .leading, endPoint: .trailing).padding(.horizontal, 26)
                } else { Ink.hex(0x1A1318).padding(.horizontal, 26) }
                Canvas { g, size in
                    for x in [8.0, size.width - 18] {
                        for y in stride(from: 6.0, to: size.height, by: 17) { g.fill(Path(roundedRect: CGRect(x: x, y: y, width: 10, height: 9), cornerRadius: 2), with: .color(Ink.hex(0x46343B))) }
                    }
                }
            }
            .overlay(alignment: .top) { Rectangle().fill(.black).frame(height: 1.5) }
            .overlay(alignment: .bottom) { Rectangle().fill(.black).frame(height: 1.5) }
            .overlay { if wrong { Rectangle().strokeBorder(Ink.rust, lineWidth: 2) } }
            .shadow(color: .black.opacity(0.55), radius: 8, x: 4, y: 6)
        }
        .overlay(alignment: .bottom) {
            if old { Image(uiImage: Art.image("tape", max: 700)).resizable().frame(width: 150, height: 26).opacity(0.92).rotationEffect(.degrees(-1.5)).offset(y: 13).accessibilityHidden(true) }
        }
        .offset(x: pull?.piece == i ? pull!.by : 0)
        .rotationEffect(.degrees(pull?.piece == i ? Double(pull!.by) / 60 : 0))
        .contentShape(Rectangle())
        .onTapGesture { take(i) }
        .gesture(DragGesture(minimumDistance: 14)
            .onChanged { v in if !mended, abs(v.translation.width) > abs(v.translation.height) { pull = (i, v.translation.width) } }
            .onEnded { v in
                if abs(v.translation.width) > 90 { take(i) }
                withAnimation(.spring(duration: 0.4)) { pull = nil }
            })
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(speaker): \(words)")
        .accessibilityHint(mended ? "" : "Pulls this line out of the broadcast")
        .accessibilityAddTraits(.isButton)
        .accessibilityAction { take(i) }
    }
}

// MARK: - Four flashes

private struct PhotoBench: View {
    @ObservedObject var store: CaseStore
    let set: PhoneDressing.Strip
    let phone: () -> Void, done: () -> Void
    @State private var traced = false
    @Environment(\.startTraced) private var second
    private var matched: Bool { traced || second }
    @State private var picked = [String]()
    @State private var hint = false
    @State private var failed = false

    private var answer: [String] { matched ? set.frames.answer : set.faces.answer }
    private func toggle(_ id: String) {
        store.cue("tap")
        failed = false
        picked = picked.contains(id) ? picked.filter { $0 != id } : Array((picked + [id]).suffix(2))
    }
    /// Somebody may already have said it out loud.
    private var told: Story.Line? {
        guard let told = set.frames.told, store.isRead(told.record) else { return nil }
        return store.story.item(told.record)?.lines?.first { $0.text.contains(told.contains) }
    }

    var body: some View {
        Bench(place: matched ? set.frames.title : set.faces.title,
              ask: !matched ? set.faces.ask : told == nil ? set.frames.ask : set.frames.told?.ask ?? set.frames.ask,
              assist: matched ? (hint ? "Select frames for me" : "Help me read the strip") : hint ? "Match faces for me" : "Help me compare",
              help: { failed = false; if hint { store.cue("tap"); picked = answer } else { hint = true } },
              hint: !hint ? nil : matched ? set.frames.hint : set.faces.hint, error: !failed ? nil : matched ? set.frames.error : set.faces.error,
              action: matched ? "Save frames" : "Compare faces", ready: picked.count == 2, commit: {
                  guard Set(picked) == Set(answer) else { store.cue("miss"); failed = true; return }
                  if matched { done() } else { store.cue("connect"); withAnimation { traced = true; picked = []; hint = false } }
              }, phone: phone) {
            if matched { frames } else { faces }
        }
    }

    private var faces: some View {
        VStack(spacing: 26) {
            Loupe(name: set.image).padding(6).onPaper("card", dark: 0, tilt: -1.2).frame(maxWidth: 460)
                .accessibilityElement().accessibilityLabel("Contact sheet")
                .accessibilityValue(set.faces.look)
            HStack(alignment: .top, spacing: 11) {
                ForEach(Array(store.story.faces.enumerated()), id: \.element.id) { i, face in
                    let on = picked.contains(face.id)
                    Button { toggle(face.id) } label: {
                        VStack(spacing: 7) {
                            Color.clear.aspectRatio(0.92, contentMode: .fit).overlay { Fill(name: face.id, side: 700, focus: .init(x: 0.5, y: 0.3)) }.clipped()
                            Text(verbatim: face.name).font(.serif(17, .headline)).foregroundStyle(Ink.pen).lineLimit(1).minimumScaleFactor(0.7)
                        }
                        .padding(6).padding(.bottom, 3).onPaper("card", dark: 0)
                        .overlay { if on { RoundedRectangle(cornerRadius: 2).strokeBorder(Ink.amber, lineWidth: 3) } }
                        .tilted(on ? 0 : [-1.6, 0.9, 2.0][i % 3])
                    }
                    .buttonStyle(Press())
                    .accessibilityLabel(face.name).accessibilityHint(face.look).accessibilityAddTraits(on ? .isSelected : [])
                }
            }
            .frame(maxWidth: 460)
        }
    }

    private var frames: some View {
        VStack(spacing: 16) {
            if let told {
                (Text(verbatim: (store.story.person(told.from)?.first ?? "") + "  ").fontWeight(.bold) + Text(verbatim: told.text)).font(.callout).foregroundStyle(Ink.pen)
                    .padding(14).frame(maxWidth: .infinity, alignment: .leading).onPaper("letter", tilt: 0.4)
            }
            LazyVGrid(columns: [GridItem(.flexible(), spacing: 12), GridItem(.flexible())], spacing: 14) {
                ForEach(Array(store.story.receipt.exposures.enumerated()), id: \.offset) { i, time in
                    let n = "\(i + 1)", on = picked.contains(n)
                    Button { toggle(n) } label: {
                        VStack(spacing: 6) {
                            Flash(image: set.image, number: i + 1)
                            Text(verbatim: "\(n)    \(time)").font(.typed(14, .subheadline, bold: true)).foregroundStyle(Ink.pen)
                        }
                        .padding(6).onPaper("card", dark: 0)
                        .overlay { if on { RoundedRectangle(cornerRadius: 2).strokeBorder(Ink.amber, lineWidth: 3) } }
                        .tilted(on ? 0 : [-0.8, 0.7, 0.9, -0.6][i % 4])
                    }
                    .buttonStyle(Press())
                    .accessibilityLabel("Frame \(n)").accessibilityHint("\(time) PM. \(store.story.poses[i])").accessibilityAddTraits(on ? .isSelected : [])
                }
            }
        }
        .frame(maxWidth: 480)
    }
}

/// The contact sheet under a glass. Press and move.
private struct Loupe: View {
    let name: String
    @State private var at: CGPoint?
    var body: some View {
        let image = Art.image(name, max: 1536)
        Image(uiImage: image).resizable().scaledToFit()
            .overlay {
                GeometryReader { box in
                    let r: CGFloat = 62, k: CGFloat = 2.3
                    ZStack {
                        if let at {
                            Image(uiImage: image).resizable().frame(width: box.size.width * k, height: box.size.height * k)
                                .offset(x: r - at.x * k, y: r - at.y * k)
                                .frame(width: r * 2, height: r * 2, alignment: .topLeading)
                                .clipShape(Circle())
                                .overlay(Circle().strokeBorder(LinearGradient(colors: [Ink.hex(0xD9B06A), Ink.hex(0x5C3F1E)], startPoint: .topLeading, endPoint: .bottomTrailing), lineWidth: 4))
                                .shadow(color: .black.opacity(0.7), radius: 9, x: 4, y: 7)
                                .position(x: at.x, y: at.y - 70)
                        }
                    }
                    .frame(width: box.size.width, height: box.size.height)
                    .contentShape(Rectangle())
                    .gesture(LongPressGesture(minimumDuration: 0.12).sequenced(before: DragGesture(minimumDistance: 0))
                        .onChanged { if case .second(true, let d) = $0, let d { at = CGPoint(x: min(box.size.width, max(0, d.location.x)), y: min(box.size.height, max(0, d.location.y))) } }
                        .onEnded { _ in withAnimation(.easeOut(duration: 0.15)) { at = nil } })
                }
            }
    }
}
