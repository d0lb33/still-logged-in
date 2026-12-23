import SwiftUI

/// Everything the player holds up: The phone or the evidence board, and a small bar to swap them or put them away.
/// The background is clear, so the room keeps breathing behind it.
///
///     PhoneScreen(store: store, open: $record) { lowerThePhone() }
///
/// Set `open` to a record id to bring it straight up. It is set back to nil once handled.
struct PhoneScreen: View {
    @ObservedObject var store: CaseStore
    @Binding var open: String?
    let lower: () -> Void
    @ObservedObject private var place: PhonePlace
    @Environment(\.accessibilityReduceMotion) private var still

    init(store: CaseStore, open: Binding<String?> = .constant(nil), lower: @escaping () -> Void = {}) {
        self.store = store
        _open = open
        self.lower = lower
        place = store.place
    }

    var body: some View {
        GeometryReader { box in
            let wide = box.size.width > box.size.height * 1.15 && box.size.width >= 560
            let layout = wide ? AnyLayout(HStackLayout(spacing: 10)) : AnyLayout(VStackLayout(spacing: 6))
            layout {
                ZStack {
                    if place.board {
                        BoardView(store: store) { store.show($0) }
                            .transition(still ? .opacity : .asymmetric(insertion: .offset(y: 24).combined(with: .opacity), removal: .opacity))
                    } else {
                        PhoneView(store: store)
                            .transition(still ? .opacity : .asymmetric(insertion: .offset(y: 24).combined(with: .opacity), removal: .opacity))
                    }
                }
                .frame(maxWidth: wide ? .infinity : 560, maxHeight: .infinity)
                HandBar(store: store, place: place, wide: wide) {
                    store.cue("close")
                    store.events.send(.lower)
                    lower()
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .padding(.horizontal, wide ? 4 : 8)
            .padding(.top, 4)
            .padding(.bottom, max(0, 6 - box.safeAreaInsets.bottom))
        }
        .animation(still ? nil : .spring(duration: 0.42, bounce: 0.12), value: place.board)
        .dynamicTypeSize(...DynamicTypeSize.accessibility2)
        .environment(\.colorScheme, .dark)
        .onAppear { Art.warm(store.pack); jump(open) }
        .onChange(of: open) { jump($1) }
    }

    private func jump(_ id: String?) {
        guard let id else { return }
        store.show(id)
        DispatchQueue.main.async { open = nil }
    }
}

/// Under the thumb: put it away, or swap between the phone and the board.
private struct HandBar: View {
    @ObservedObject var store: CaseStore
    @ObservedObject var place: PhonePlace
    let wide: Bool
    let lower: () -> Void
    @State private var bump = false

    var body: some View {
        let layout = wide ? AnyLayout(VStackLayout(spacing: 8)) : AnyLayout(HStackLayout(spacing: 10))
        layout {
            Button(action: lower) {
                Image(systemName: "chevron.compact.down").font(.system(size: 25, weight: .semibold)).foregroundStyle(Ink.cream)
                    .frame(width: 56, height: 50).background(Ink.plum.opacity(0.86), in: RoundedRectangle(cornerRadius: 15, style: .continuous))
                    .contentShape(Rectangle())
            }
            .buttonStyle(Press())
            .accessibilityLabel("Put the phone away")
            if wide { Spacer() }
            Button {
                store.cue(place.board ? "switch" : "page")
                place.board.toggle()
            } label: { swap }
                .buttonStyle(Press())
                .accessibilityLabel(place.board ? store.phoneName : "Evidence board, \(store.state.pins.count) pinned")
        }
        .gesture(DragGesture(minimumDistance: 18).onEnded { if $0.translation.height > 34 { lower() } })
        .onChange(of: store.state.pins.count) { old, new in
            guard new > old else { return }
            withAnimation(.spring(duration: 0.2)) { bump = true }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.22) { withAnimation(.spring(duration: 0.3)) { bump = false } }
        }
    }

    @ViewBuilder private var swap: some View {
        let count = store.state.pins.count
        let picture = Image(uiImage: Art.image("pin-brass", max: 160)).resizable().scaledToFill().frame(width: 40, height: 40)
            .scaleEffect(bump ? 1.35 : 1)
        Group {
            if wide {
                VStack(spacing: 2) {
                    if place.board { AppIcon(app: .messages, size: 26) } else { picture }
                    Text(place.board ? "Phone" : "Board").font(.footnote.weight(.semibold))
                    if !place.board { Text(verbatim: "\(count)").font(.footnote.monospacedDigit()).foregroundStyle(Ink.soft) }
                }
                .frame(width: 56).padding(.vertical, 10)
            } else {
                HStack(spacing: 8) {
                    if place.board { AppIcon(app: .messages, size: 24) } else { picture }
                    Text(place.board ? store.phoneName : "Evidence board").font(.body.weight(.semibold)).lineLimit(1)
                    Spacer(minLength: 4)
                    Text(place.board ? (store.unread.isEmpty ? "" : "\(store.unread.count) unread") : count == 0 ? "" : "\(count) pinned")
                        .font(.subheadline.monospacedDigit()).foregroundStyle(Ink.soft).lineLimit(1)
                }
                .padding(.leading, place.board ? 14 : 4).padding(.trailing, 16)
                .frame(maxWidth: .infinity, minHeight: 50)
            }
        }
        .foregroundStyle(Ink.cream)
        .background(Ink.plum.opacity(0.86), in: RoundedRectangle(cornerRadius: 15, style: .continuous))
        .contentShape(Rectangle())
        .frame(maxWidth: wide ? 56 : 494)
    }
}

/// The phone by itself, filling whatever it is given.
struct PhoneView: View {
    @ObservedObject var store: CaseStore
    @ObservedObject private var place: PhonePlace
    @Environment(\.accessibilityReduceMotion) private var still

    init(store: CaseStore) {
        self.store = store
        place = store.place
    }

    var body: some View {
        GeometryReader { box in
            let wide = box.size.width > box.size.height * 1.15 && box.size.width >= 480
            let edge = min(box.size.width, box.size.height)
            let corner = min(50, edge * 0.13)
            ZStack {
                Ink.black
                screen
                    .safeAreaPadding(.leading, wide ? 24 : 0)
                VStack(spacing: 0) {
                    StatusBar(store: store, wide: wide, locked: place.screen == .locked)
                    Spacer(minLength: 0)
                    if place.screen != .locked { homeBar }
                }
                if wide { CameraHole().padding(.leading, 10).frame(maxWidth: .infinity, alignment: .leading).allowsHitTesting(false) }
            }
            .environment(\.phoneWide, wide)
            .environment(\.phoneShort, box.size.height < 600)
            .clipShape(RoundedRectangle(cornerRadius: corner, style: .continuous))
            .padding(5)
            .background { PhoneBody(corner: corner + 5) }
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel(store.phoneName)
    }

    private var screen: some View {
        ZStack {
            switch place.screen {
            case .locked: LockScreen(store: store, place: place).transition(.opacity)
            case .home: HomeScreen(store: store, place: place).transition(.opacity)
            case .search: SearchScreen(store: store, place: place).transition(.opacity)
            case .app(let app):
                AppHost(store: store, place: place, app: app).id(app)
                    .transition(still ? .opacity : .scale(scale: 0.86).combined(with: .opacity))
            }
        }
        .animation(still ? .easeOut(duration: 0.2) : .spring(duration: 0.36, bounce: 0.08), value: place.screen)
    }

    /// Tap it or push it up, as on any phone.
    private var homeBar: some View {
        Button { goHome() } label: {
            Capsule().fill(.white.opacity(place.screen == .home ? 0.28 : 0.6)).frame(width: 128, height: 5)
                .frame(maxWidth: .infinity).frame(height: 26).contentShape(Rectangle().inset(by: -9))
        }
        .buttonStyle(.plain)
        .simultaneousGesture(DragGesture(minimumDistance: 12).onEnded { if $0.translation.height < -12 { goHome() } })
        .accessibilityLabel("Home")
        .accessibilityHidden(place.screen == .home)
    }

    private func goHome() {
        guard place.screen != .home else { return }
        store.cue("close")
        place.screen = .home
    }
}

/// The handset around the glass: a black bezel inside a worn metal band.
private struct PhoneBody: View {
    let corner: CGFloat
    var body: some View {
        let shape = RoundedRectangle(cornerRadius: corner, style: .continuous)
        shape.fill(.black)
            .overlay(shape.strokeBorder(LinearGradient(stops: [
                .init(color: Ink.hex(0x8E8288), location: 0), .init(color: Ink.hex(0x3B343A), location: 0.10),
                .init(color: Ink.hex(0x544A50), location: 0.42), .init(color: Ink.hex(0x2A2429), location: 0.75),
                .init(color: Ink.hex(0x6E6268), location: 1),
            ], startPoint: .topLeading, endPoint: .bottomTrailing), lineWidth: 1.8))
            .shadow(color: .black.opacity(0.6), radius: 18, y: 10)
    }
}

/// Time, signal and an old battery that is not going to last the night.
struct StatusBar: View {
    @ObservedObject var store: CaseStore
    let wide: Bool, locked: Bool
    var body: some View {
        let charge = store.battery
        HStack(spacing: 6) {
            Text(verbatim: store.phoneClock).font(.system(size: 15, weight: .semibold).monospacedDigit())
                .opacity(locked ? 0 : 1)
            Spacer()
            HStack(alignment: .bottom, spacing: 2) {
                ForEach(0..<4, id: \.self) { i in
                    RoundedRectangle(cornerRadius: 1).fill(.white.opacity(i < 2 ? 1 : 0.32)).frame(width: 3, height: 4.5 + CGFloat(i) * 2.4)
                }
            }
            Image(systemName: "wifi").font(.system(size: 13, weight: .semibold))
            HStack(spacing: 1.5) {
                ZStack(alignment: .leading) {
                    RoundedRectangle(cornerRadius: 3.5).strokeBorder(.white.opacity(0.5), lineWidth: 1)
                    RoundedRectangle(cornerRadius: 2).fill(charge <= 20 ? Ink.hex(0xE2574C) : .white).frame(width: 19.5 * CGFloat(charge) / 100).padding(2)
                }
                .frame(width: 23.5, height: 12)
                Capsule().fill(.white.opacity(0.5)).frame(width: 1.6, height: 4.5)
            }
        }
        .foregroundStyle(.white)
        .overlay {
            // The camera, a drilled hole in the glass. On its side it is at the left, drawn by the phone itself.
            if !wide { CameraHole() }
        }
        .padding(.horizontal, wide ? 32 : 28)
        .frame(height: wide ? 30 : 40)
        .allowsHitTesting(false)
        .accessibilityElement()
        .accessibilityLabel("\(store.phoneClock), battery \(charge) percent")
    }
}

private struct CameraHole: View {
    var body: some View {
        Circle().fill(.black).frame(width: 13, height: 13)
            .overlay(Circle().fill(RadialGradient(colors: [Ink.hex(0x2B3350), .black], center: .init(x: 0.4, y: 0.35), startRadius: 0, endRadius: 5)).frame(width: 7, height: 7))
            .accessibilityHidden(true)
    }
}

/// The phone drawn small, live but not touchable: in a hand, in a corner of the screen, on a counter.
/// It lays out at full size and is scaled, so it is the same phone at any height.
struct PhoneMini: View {
    @ObservedObject var store: CaseStore
    var height: CGFloat = 200
    static let size = CGSize(width: 373, height: 760)
    var body: some View {
        PhoneView(store: store)
            .frame(width: Self.size.width, height: Self.size.height)
            .scaleEffect(height / Self.size.height)
            .frame(width: Self.size.width * height / Self.size.height, height: height)
            .allowsHitTesting(false)
            .accessibilityHidden(true)
    }

    /// The lock screen as a flat picture, for the glass of the modelled phone. Square corners, no bezel.
    @MainActor static func glass(_ store: CaseStore, scale: CGFloat = 2) -> CGImage? {
        let view = ZStack(alignment: .top) {
            LockScreen(store: store, place: store.place)
            StatusBar(store: store, wide: false, locked: true)
        }
        .frame(width: 363, height: 750).background(.black).environment(\.colorScheme, .dark)
        let renderer = ImageRenderer(content: view)
        renderer.scale = scale
        return renderer.cgImage
    }
}

// MARK: - An app: a list and a record

/// The list stays where it was while a record slides over it. On its side the two sit together.
struct AppHost: View {
    @ObservedObject var store: CaseStore
    @ObservedObject var place: PhonePlace
    let app: Story.App
    @Environment(\.phoneWide) private var wide
    @Environment(\.accessibilityReduceMotion) private var still
    @State private var pull: CGFloat = 0

    private var record: Story.Item? { place.records[app].flatMap(store.story.item).flatMap { store.isAvailable($0.id) ? $0 : nil } }

    var body: some View {
        GeometryReader { box in
            if wide {
                HStack(spacing: 0) {
                    list.frame(width: min(340, box.size.width * 0.40))
                    Rectangle().fill(Ink.rule).frame(width: 0.5)
                    ZStack {
                        if let record { detail(record).id(record.id) } else { nothing }
                    }
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                }
            } else {
                ZStack {
                    list.offset(x: record == nil || still ? 0 : -box.size.width * 0.24 * (1 - pull / box.size.width))
                        .overlay(Color.black.opacity(record == nil ? 0 : 0.5 * (1 - pull / box.size.width)).allowsHitTesting(false))
                        .accessibilityHidden(record != nil)
                    if let record {
                        detail(record).id(record.id)
                            .background(app.page)
                            .offset(x: pull)
                            .transition(still ? .opacity : .move(edge: .trailing))
                            .overlay(alignment: .leading) { edgeSwipe(box.size.width) }
                    }
                }
                .animation(still ? .easeOut(duration: 0.18) : .spring(duration: 0.38, bounce: 0), value: record?.id)
            }
        }
        .background(app.page.ignoresSafeArea())
    }

    private func edgeSwipe(_ width: CGFloat) -> some View {
        Color.clear.frame(width: 20).contentShape(Rectangle())
            .gesture(DragGesture(minimumDistance: 8, coordinateSpace: .global)
                .onChanged { pull = max(0, $0.translation.width) }
                .onEnded { v in
                    if v.translation.width > width * 0.3 || v.predictedEndTranslation.width > width * 0.7 { close() }
                    withAnimation(.spring(duration: 0.3, bounce: 0)) { pull = 0 }
                })
            .accessibilityHidden(true)
    }

    private var nothing: some View {
        AppIcon(app: app, size: 58).saturation(0).opacity(0.35)
    }

    private func close() {
        store.cue("tap")
        place.records[app] = nil
    }
    private func open(_ item: Story.Item) {
        store.cue("tap")
        store.show(item.id)
    }
    private func home() { place.screen = .home }

    @ViewBuilder private var list: some View {
        let items = store.available.filter { $0.app == app }
        switch app {
        case .messages: MessageList(store: store, items: items, chosen: record?.id, open: open, home: home)
        case .mail: MailList(store: store, items: items, chosen: record?.id, open: open, home: home)
        case .notes: NoteList(store: store, items: items, chosen: record?.id, open: open, home: home)
        case .photos: PhotoGrid(store: store, items: items, chosen: record?.id, open: open, home: home)
        case .feed: LoopFeed(store: store, items: items, chosen: record?.id, open: open, home: home)
        case .audio: MemoList(store: store, items: items, chosen: record?.id, open: open, home: home)
        }
    }
    @ViewBuilder private func detail(_ item: Story.Item) -> some View {
        switch app {
        case .messages: ThreadView(store: store, item: item, back: close)
        case .mail: MailView(store: store, item: item, back: close)
        case .notes: NoteView(store: store, item: item, back: close)
        case .photos: PhotoView(store: store, item: item, items: store.available.filter { $0.app == .photos }, back: close, open: open)
        case .feed: LoopPost(store: store, item: item, back: close)
        case .audio: MemoView(store: store, item: item, back: close)
        }
    }
}

/// The top of an app's list: a way home, a title, a way to search.
struct ListTop<Trailing: View>: View {
    @ObservedObject var store: CaseStore
    let app: Story.App
    let title: String
    let home: () -> Void
    @ViewBuilder var trailing: Trailing
    @Environment(\.phoneShort) private var short
    var body: some View {
        HStack(alignment: .firstTextBaseline) {
            Text(verbatim: title).font(short ? .title2.bold() : .largeTitle.bold()).foregroundStyle(Ink.text)
                .accessibilityAddTraits(.isHeader)
            Spacer()
            trailing
            Button { store.cue("tap"); store.place.screen = .search } label: {
                Image(systemName: "magnifyingglass").font(.system(size: 19, weight: .medium)).foregroundStyle(app.accent)
                    .frame(width: 44, height: 44).contentShape(Rectangle())
            }
            .buttonStyle(Press())
            .accessibilityLabel("Search the phone")
        }
        .padding(.leading, 20).padding(.trailing, 10)
        .padding(.top, short ? 32 : 44)
        .padding(.bottom, 2)
    }
}
