import SwiftUI

/// What was waiting. Says who and what, never anything that has not arrived.
struct Notice: View {
    @ObservedObject var store: CaseStore
    let item: Story.Item
    let open: () -> Void
    var body: some View {
        let chat = item.app == .messages
        let name = chat ? item.title : item.from.map(store.story.byline) ?? item.app.name
        Button(action: open) {
            HStack(alignment: .top, spacing: 11) {
                Group {
                    if chat {
                        Face(story: store.story, from: item.from, fallback: item.title, size: 40)
                            .overlay(alignment: .bottomTrailing) { AppIcon(app: .messages, size: 17).offset(x: 4, y: 3) }
                    } else { AppIcon(app: item.app, size: 40) }
                }
                VStack(alignment: .leading, spacing: 2) {
                    HStack(alignment: .firstTextBaseline) {
                        Text(verbatim: name).font(.subheadline.weight(.semibold)).lineLimit(1)
                        Spacer(minLength: 6)
                        Text(verbatim: item.time).font(.footnote).foregroundStyle(.white.opacity(0.62)).lineLimit(1).layoutPriority(1)
                    }
                    Text(verbatim: chat ? store.preview(item) : item.title).font(.subheadline).lineLimit(2)
                        .foregroundStyle(.white.opacity(0.92)).multilineTextAlignment(.leading)
                }
            }
            .foregroundStyle(.white)
            .padding(12)
            .background(Ink.hex(0x1E1A20, 0.90), in: RoundedRectangle(cornerRadius: 20, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: 20, style: .continuous).strokeBorder(.white.opacity(0.09), lineWidth: 0.7))
            .contentShape(Rectangle())
        }
        .buttonStyle(Press(shrink: 0.98))
        .accessibilityElement(children: .combine)
        .accessibilityHint("Opens \(item.app.name)")
    }
}

private struct Wallpaper: View {
    let store: CaseStore
    var dim = 0.0
    var body: some View {
        ZStack {
            Fill(name: store.pack.phone.wallpaper.image, side: 1600, focus: .init(x: store.pack.phone.wallpaper.x, y: store.pack.phone.wallpaper.y))
            LinearGradient(stops: [.init(color: .black.opacity(0.55), location: 0), .init(color: .black.opacity(0.08), location: 0.36),
                                   .init(color: .black.opacity(0.72), location: 1)], startPoint: .top, endPoint: .bottom)
            Color.black.opacity(dim)
        }
        .ignoresSafeArea()
    }
}

/// The big clock, and whatever came in while nobody was looking.
struct LockScreen: View {
    @ObservedObject var store: CaseStore
    @ObservedObject var place: PhonePlace
    @Environment(\.phoneWide) private var wide
    @Environment(\.phoneShort) private var short
    @Environment(\.accessibilityReduceMotion) private var still
    @State private var lift: CGFloat = 0

    /// New arrivals first. Before anything has been read, the people who wrote to her tonight.
    private var waiting: [Story.Item] {
        let fresh = place.fresh.compactMap(store.story.item).filter { !store.isRead($0.id) && store.isAvailable($0.id) }
        return fresh.isEmpty ? store.unread.filter { $0.app == .messages } : fresh
    }

    var body: some View {
        let shown = Array(waiting.prefix(short || wide ? 2 : 3)), more = waiting.count - shown.count
        let layout = wide ? AnyLayout(HStackLayout(alignment: .center, spacing: 26)) : AnyLayout(VStackLayout(spacing: 0))
        ZStack {
            Wallpaper(store: store)
            layout {
                VStack(spacing: -6) {
                    Text(verbatim: store.story.date).font(.system(size: 18, weight: .medium)).foregroundStyle(.white.opacity(0.92)).shadow(color: .black.opacity(0.8), radius: 5)
                    Text(verbatim: store.phoneClock)
                        .font(.system(size: short ? 82 : 100, weight: .light).monospacedDigit())
                        .foregroundStyle(Ink.hex(0xFFF4DF)).lineLimit(1).minimumScaleFactor(0.6)
                }
                .accessibilityElement(children: .combine)
                .padding(.top, wide ? 0 : short ? 44 : 62)
                if !wide { Spacer(minLength: 12) }
                VStack(spacing: 8) {
                    ForEach(shown) { item in Notice(store: store, item: item) { store.cue("unlock"); store.show(item.id) } }
                    if more > 0 {
                        Text(verbatim: "\(more) more").font(.footnote.weight(.medium)).foregroundStyle(.white.opacity(0.7)).padding(.top, 2)
                    }
                }
                .frame(maxWidth: 420)
                .padding(.horizontal, 12)
                Button(action: unlock) {
                    VStack(spacing: 9) {
                        Text("Swipe up to open").font(.footnote.weight(.medium)).foregroundStyle(.white.opacity(0.72))
                        Capsule().fill(.white.opacity(0.75)).frame(width: 128, height: 5)
                    }
                    .frame(maxWidth: wide ? 150 : .infinity, minHeight: 58, alignment: .bottom)
                    .padding(.bottom, 9)
                    .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .accessibilityLabel("Open the phone")
                .padding(.top, 10)
            }
            .padding(.horizontal, wide ? 22 : 0)
            .offset(y: lift)
        }
        .contentShape(Rectangle())
        .onTapGesture(perform: unlock)
        .gesture(DragGesture(minimumDistance: 10)
            .onChanged { if !still { lift = min(0, $0.translation.height * 0.6) } }
            .onEnded { v in
                if v.translation.height < -50 || v.predictedEndTranslation.height < -160 { unlock() }
                withAnimation(.spring(duration: 0.3)) { lift = 0 }
            })
    }

    private func unlock() {
        store.cue("unlock")
        place.screen = .home
    }
}

/// Six apps and one photograph.
struct HomeScreen: View {
    @ObservedObject var store: CaseStore
    @ObservedObject var place: PhonePlace
    @Environment(\.phoneWide) private var wide
    @Environment(\.phoneShort) private var short

    private var fresh: Story.Item? {
        place.fresh.lazy.compactMap(store.story.item).first { !store.isRead($0.id) && store.isAvailable($0.id) }
    }

    var body: some View {
        ZStack {
            Wallpaper(store: store, dim: 0.18)
            if wide {
                HStack(spacing: 30) {
                    VStack(spacing: 14) { widgets.frame(maxWidth: 360); notice }
                        .frame(maxWidth: .infinity)
                    VStack(spacing: 18) { row(Story.App.allCases.suffix(3)); row(Story.App.allCases.prefix(3)); search }
                        .frame(maxWidth: .infinity)
                }
                .padding(.horizontal, 26).padding(.top, 30).padding(.bottom, 20)
            } else {
                VStack(spacing: 0) {
                    widgets.padding(.horizontal, 20)
                    notice.padding(.horizontal, 12).padding(.top, 14)
                    Spacer(minLength: 10)
                    row(Story.App.allCases.suffix(3)).padding(.horizontal, 20)
                    Spacer(minLength: 10)
                    search
                    row(Story.App.allCases.prefix(3), dock: true)
                        .padding(.vertical, 14).padding(.horizontal, 10)
                        .background(Ink.hex(0x2A2329, 0.62), in: RoundedRectangle(cornerRadius: 30, style: .continuous))
                        .padding(.horizontal, 10).padding(.top, 14)
                }
                .padding(.top, short ? 46 : 58).padding(.bottom, 30)
            }
        }
    }

    private var widgets: some View {
        HStack(spacing: 16) {
            VStack(alignment: .leading, spacing: 0) {
                Text(verbatim: store.story.date.components(separatedBy: ", ").first ?? "").font(.footnote.weight(.semibold)).foregroundStyle(Ink.amber)
                Text(verbatim: store.story.date.components(separatedBy: " ").last ?? "").font(.system(size: short ? 40 : 52, weight: .light)).foregroundStyle(.white)
                Spacer(minLength: 0)
                let n = store.unread.count
                Text(verbatim: n == 0 ? "Nothing unread" : "\(n) unread").font(.footnote.weight(.medium)).foregroundStyle(.white.opacity(0.75))
            }
            .padding(15)
            .frame(maxWidth: .infinity, alignment: .leading)
            .frame(height: short || wide ? 112 : 150)
            .background(Ink.hex(0x17131A, 0.88), in: RoundedRectangle(cornerRadius: 24, style: .continuous))
            .accessibilityElement(children: .combine)
            if let photo = store.pack.phone.portrait, store.isAvailable(photo.record) {
                Button { store.cue("open"); store.show(photo.record) } label: {
                    Fill(name: photo.image, side: 900, focus: .init(x: photo.x, y: photo.y))
                        .frame(height: short || wide ? 112 : 150)
                        .clipShape(RoundedRectangle(cornerRadius: 24, style: .continuous))
                }
                .buttonStyle(Press(shrink: 0.97))
                .accessibilityLabel("Photo, \(store.story.item(photo.record)?.title ?? "")")
            }
        }
    }

    @ViewBuilder private var notice: some View {
        if let fresh { Notice(store: store, item: fresh) { store.cue("open"); store.show(fresh.id) } }
    }

    private var search: some View {
        Button { store.cue("tap"); place.screen = .search } label: {
            HStack(spacing: 6) { Image(systemName: "magnifyingglass"); Text("Search") }
                .font(.footnote.weight(.semibold)).foregroundStyle(.white.opacity(0.88))
                .padding(.horizontal, 15).frame(minHeight: 32)
                .background(Ink.hex(0x1A151B, 0.72), in: Capsule())
                .frame(minHeight: 44).contentShape(Rectangle())
        }
        .buttonStyle(Press())
    }

    private func row(_ apps: ArraySlice<Story.App>, dock: Bool = false) -> some View {
        HStack(spacing: 0) {
            ForEach(Array(apps)) { app in
                let unread = store.unread.filter { $0.app == app }.count
                Button { store.cue("open"); place.screen = .app(app) } label: {
                    VStack(spacing: 6) {
                        AppIcon(app: app, size: short ? 54 : 62)
                            .overlay(alignment: .topTrailing) {
                                if unread > 0 {
                                    Text(verbatim: "\(unread)").font(.system(size: 13, weight: .semibold).monospacedDigit()).foregroundStyle(.white)
                                        .padding(.horizontal, 6).frame(minWidth: 21, minHeight: 21)
                                        .background(Ink.hex(0xD64A48), in: Capsule()).offset(x: 8, y: -7)
                                }
                            }
                        Text(verbatim: app.name).font(.system(size: 12.5, weight: .medium)).foregroundStyle(.white.opacity(0.94))
                            .shadow(color: .black.opacity(0.7), radius: 3)
                    }
                    .frame(maxWidth: .infinity)
                    .contentShape(Rectangle())
                }
                .buttonStyle(Press(shrink: 0.92))
                .accessibilityLabel(app.name)
                .accessibilityValue(unread == 0 ? "" : "\(unread) unread")
            }
        }
    }
}

/// Looks through everything that has arrived, in every app.
struct SearchScreen: View {
    @ObservedObject var store: CaseStore
    @ObservedObject var place: PhonePlace
    @State private var words = ""
    @FocusState private var typing: Bool
    @Environment(\.phoneShort) private var short

    private static func plain(_ s: String) -> String { s.lowercased().replacingOccurrences(of: "’", with: "'").replacingOccurrences(of: "‘", with: "'") }

    private func hit(_ item: Story.Item, _ term: String) -> AttributedString? {
        let lines = [item.title, store.story.byline(item.from)] + (item.body ?? "").components(separatedBy: "\n") + (item.lines ?? []).map(\.text)
        guard let line = lines.first(where: { Self.plain($0).contains(term) }), let r = Self.plain(line).range(of: term) else { return nil }
        // Lowercasing keeps the length of everything written here, so positions carry over.
        let start = Self.plain(line).distance(from: Self.plain(line).startIndex, to: r.lowerBound)
        guard line.count == Self.plain(line).count else { return AttributedString(line) }
        let from = line.index(line.startIndex, offsetBy: max(0, start - 26)), at = line.index(line.startIndex, offsetBy: start), to = line.index(at, offsetBy: term.count)
        var found = AttributedString(String(line[at..<to]))
        found.foregroundColor = Ink.black
        found.backgroundColor = Ink.amber
        return AttributedString((from > line.startIndex ? "…" : "") + String(line[from..<at])) + found + AttributedString(String(line[to...]))
    }

    var body: some View {
        let term = Self.plain(words.trimmingCharacters(in: .whitespaces))
        let found = term.isEmpty ? store.available.sorted { $0.title.localizedCompare($1.title) == .orderedAscending }.map { ($0, AttributedString(store.preview($0))) }
            : store.available.compactMap { item in hit(item, term).map { (item, $0) } }
        VStack(spacing: 0) {
            HStack(spacing: 8) {
                HStack(spacing: 8) {
                    Image(systemName: "magnifyingglass").foregroundStyle(Ink.dim)
                    TextField("", text: $words, prompt: Text("A word, a name, a time").foregroundStyle(Ink.dim))
                        .focused($typing).autocorrectionDisabled().textInputAutocapitalization(.never).submitLabel(.search)
                        .foregroundStyle(Ink.text).tint(Ink.amber)
                    if !words.isEmpty {
                        Button { words = "" } label: { Image(systemName: "xmark.circle.fill").foregroundStyle(Ink.dim).frame(width: 34, height: 44) }
                            .accessibilityLabel("Clear")
                    }
                }
                .padding(.leading, 12).padding(.trailing, 4).frame(minHeight: 46)
                .background(Ink.panel, in: RoundedRectangle(cornerRadius: 14, style: .continuous))
                Button { store.cue("tap"); place.screen = .home } label: {
                    Text("Done").font(.body.weight(.medium)).foregroundStyle(Ink.cream).frame(minWidth: 48, minHeight: 44)
                }
            }
            .padding(.horizontal, 14).padding(.top, short ? 34 : 46).padding(.bottom, 6)
            ScrollView {
                VStack(spacing: 0) {
                    if found.isEmpty {
                        Text("Nothing on the phone says that.").font(.body).foregroundStyle(Ink.dim).padding(.top, 48)
                    }
                    ForEach(found, id: \.0.id) { item, line in
                        Button { typing = false; store.cue("open"); store.show(item.id) } label: {
                            HStack(alignment: .top, spacing: 12) {
                                AppIcon(app: item.app, size: 36)
                                VStack(alignment: .leading, spacing: 2) {
                                    Text(verbatim: item.title).font(.body.weight(.semibold)).foregroundStyle(Ink.text)
                                    Text(line).font(.subheadline).foregroundStyle(Ink.dim).lineLimit(2).multilineTextAlignment(.leading)
                                }
                                Spacer(minLength: 0)
                                Mark(unread: !store.isRead(item.id), pinned: store.isPinned(item.id))
                            }
                            .padding(.horizontal, 16).padding(.vertical, 11).contentShape(Rectangle())
                        }
                        .buttonStyle(Press())
                        .accessibilityLabel(store.spoken(item, "\(item.title), \(item.app.name)"))
                    }
                }
                .padding(.bottom, 36)
            }
            .scrollDismissesKeyboard(.immediately)
        }
        .background(Ink.black)
        .onAppear { typing = true }
    }
}
