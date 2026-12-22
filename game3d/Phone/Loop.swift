import SwiftUI

/// The local feed. Its own type, its own colour, pictures from edge to edge.
struct LoopFeed: View {
    @ObservedObject var store: CaseStore
    let items: [Story.Item]
    let chosen: String?
    let open: (Story.Item) -> Void
    let home: () -> Void
    @Environment(\.phoneShort) private var short

    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 10) {
                LoopMark().stroke(LinearGradient(colors: [Ink.hex(0xF07F9D), Ink.hex(0x9A7BF0)], startPoint: .leading, endPoint: .trailing), style: .init(lineWidth: 5, lineCap: .round))
                    .frame(width: 34, height: 16).rotationEffect(.degrees(-24))
                Text(verbatim: "loop").font(.loop(32, .largeTitle, .bold)).foregroundStyle(Ink.hex(0xF1E9F5)).accessibilityAddTraits(.isHeader)
                Spacer()
                Button { store.cue("tap"); store.place.screen = .search } label: {
                    Image(systemName: "magnifyingglass").font(.system(size: 19, weight: .medium)).foregroundStyle(Story.App.feed.accent).frame(width: 44, height: 44)
                }
                .buttonStyle(Press()).accessibilityLabel("Search the phone")
            }
            .padding(.leading, 20).padding(.trailing, 10).padding(.top, short ? 32 : 44).padding(.bottom, 4)
            ScrollView {
                VStack(spacing: 0) {
                    ForEach(items) { item in
                        Button { open(item) } label: { post(item) }
                            .buttonStyle(Press())
                            .background(chosen == item.id ? Color.white.opacity(0.05) : .clear)
                            .accessibilityLabel(store.spoken(item, "\(store.story.byline(item.from)), \(item.title)"))
                        Rectangle().fill(Ink.hex(0x0B070F)).frame(height: 7)
                    }
                }
                .padding(.bottom, 36)
            }
        }
    }

    private func post(_ item: Story.Item) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(spacing: 10) {
                LoopAuthor(store: store, item: item)
                Spacer(minLength: 4)
                Mark(unread: !store.isRead(item.id), pinned: store.isPinned(item.id), tint: Ink.hex(0xF07F9D))
            }
            .padding(.horizontal, 16)
            if let image = item.image {
                Color.clear.aspectRatio(Clip.exists(item.id) ? 1.6 : 1.15, contentMode: .fit)
                    .overlay { Fill(name: image, side: 1200, focus: .init(x: 0.5, y: 0.32)) }
                    .overlay {
                        if Clip.exists(item.id) {
                            Image(systemName: "play.fill").font(.system(size: 24)).foregroundStyle(.white).offset(x: 2)
                                .frame(width: 62, height: 62).background(.black.opacity(0.62), in: Circle()).overlay(Circle().strokeBorder(.white.opacity(0.75), lineWidth: 1.5))
                        }
                    }
                    .clipped()
            }
            VStack(alignment: .leading, spacing: 4) {
                Text(verbatim: item.title).font(.loop(18, .headline, .semibold)).foregroundStyle(Ink.hex(0xF1E9F5))
                Text(verbatim: store.preview(item)).font(.loop(16)).foregroundStyle(Ink.hex(0xC3B7CC)).lineLimit(item.image == nil ? 5 : 2).lineSpacing(2)
                let n = item.lines?.count ?? 0
                HStack(spacing: 6) {
                    Image(systemName: "bubble").font(.system(size: 15))
                    Text(verbatim: n == 0 ? "No comments" : n == 1 ? "1 comment" : "\(n) comments").font(.loop(14.5, .subheadline, .medium))
                }
                .foregroundStyle(Ink.hex(0xA08DB0)).padding(.top, 5)
            }
            .multilineTextAlignment(.leading)
            .padding(.horizontal, 16)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.vertical, 14)
        .contentShape(Rectangle())
    }
}

private struct LoopAuthor: View {
    @ObservedObject var store: CaseStore
    let item: Story.Item
    var body: some View {
        Face(story: store.story, from: item.from, fallback: item.title, size: 40)
            .padding(2.5)
            .overlay(Circle().strokeBorder(LinearGradient(colors: [Ink.hex(0xF07F9D), Ink.hex(0x9A7BF0)], startPoint: .topLeading, endPoint: .bottomTrailing), lineWidth: 1.6))
        VStack(alignment: .leading, spacing: 0) {
            Text(verbatim: store.story.byline(item.from)).font(.loop(16.5, .headline, .semibold)).foregroundStyle(Ink.hex(0xF1E9F5)).lineLimit(1)
            Text(verbatim: item.time).font(.loop(14, .footnote)).foregroundStyle(Ink.hex(0xA08DB0))
        }
    }
}

struct LoopPost: View {
    @ObservedObject var store: CaseStore
    let item: Story.Item
    let back: () -> Void
    @StateObject private var clip: Clip
    @State private var zoomed = false
    @Environment(\.phoneWide) private var wide

    init(store: CaseStore, item: Story.Item, back: @escaping () -> Void) {
        self.store = store
        self.item = item
        self.back = back
        _clip = StateObject(wrappedValue: Clip(item.id, store: store))
    }

    var body: some View {
        VStack(spacing: 0) {
            AppBar(store: store, app: .feed, back: "Loop", record: item.id, goBack: back) {}
                .padding(.top, wide ? 28 : 38)
            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    HStack(spacing: 10) { LoopAuthor(store: store, item: item); Spacer(minLength: 0) }
                        .padding(.horizontal, 18).accessibilityElement(children: .combine)
                    if let image = item.image { Clip.exists(item.id) ? AnyView(replay(image)) : AnyView(picture(image)) }
                    VStack(alignment: .leading, spacing: 10) {
                        Text(verbatim: item.title).font(.loop(24, .title2, .bold)).foregroundStyle(Ink.hex(0xF1E9F5)).accessibilityAddTraits(.isHeader)
                        Prose(text: item.body ?? "", font: .loop(17), color: Ink.hex(0xE4DAEA), quiet: Ink.hex(0xA99BB4), accent: Story.App.feed.accent, lit: clip.lit, mark: Ink.hex(0xF0A3B5))
                    }
                    .padding(.horizontal, 18)
                    if let lines = item.lines, !lines.isEmpty { comments(lines) }
                }
                .frame(maxWidth: 620)
                .padding(.top, 4).padding(.bottom, 44)
                .frame(maxWidth: .infinity)
            }
        }
        .background(Story.App.feed.page)
        .overlay { if zoomed, let image = item.image { Lightbox(name: image, label: item.title) { zoomed = false } } }
        .onDisappear { clip.pause() }
    }

    private func picture(_ image: String) -> some View {
        Button { store.cue("tap"); zoomed = true } label: {
            let size = Art.image(image, max: 1400).size
            // Edge to edge. A tall picture is trimmed here and whole when opened.
            Color.clear.aspectRatio(max(wide ? 1.5 : 0.86, size.width / max(1, size.height)), contentMode: .fit)
                .overlay { Fill(name: image, side: 1400, focus: .init(x: 0.5, y: 0.35)) }.clipped()
        }
        .buttonStyle(Press())
        .accessibilityLabel("Picture, \(item.title)")
        .accessibilityHint("Opens it full screen")
    }

    /// The end of the live stream, with its real sound.
    private func replay(_ image: String) -> some View {
        VStack(spacing: 0) {
            Color.clear.aspectRatio(1.55, contentMode: .fit)
                .overlay { Fill(name: image, side: 1400).scaleEffect(clip.playing ? 1.035 : 1).animation(.easeInOut(duration: 4), value: clip.playing) }
                .overlay(Color.black.opacity(clip.playing ? 0 : 0.32))
                .overlay(alignment: .topLeading) {
                    Text(verbatim: "Live replay").font(.loop(13, .footnote, .semibold)).foregroundStyle(.white)
                        .padding(.horizontal, 8).padding(.vertical, 4).background(.black.opacity(0.62), in: RoundedRectangle(cornerRadius: 5)).padding(12)
                        .accessibilityHidden(true)
                }
                .overlay { PlayButton(clip: clip, size: 72).background(.black.opacity(clip.playing ? 0.2 : 0.62), in: Circle()).overlay(Circle().strokeBorder(.white.opacity(0.75), lineWidth: 1.5)).opacity(clip.playing ? 0.5 : 1) }
                .clipped()
            if let bars = store.story.waves?[item.id] {
                HStack(spacing: 10) {
                    Wave(bars: bars, clip: clip, tint: Ink.hex(0xF07F9D), height: 42)
                    Text(verbatim: Wave.stamp(clip.time)).font(.loop(14, .footnote, .medium).monospacedDigit()).foregroundStyle(Ink.hex(0xC3B7CC)).frame(width: 46, alignment: .trailing)
                    SpeedButton(clip: clip, tint: Ink.hex(0xC3B7CC))
                }
                .padding(.leading, 16).padding(.trailing, 6).padding(.vertical, 8).background(Ink.hex(0x0E0914))
            }
        }
    }

    private func comments(_ lines: [Story.Line]) -> some View {
        VStack(alignment: .leading, spacing: 15) {
            Rectangle().fill(Ink.rule).frame(height: 0.5)
            Text(verbatim: lines.count == 1 ? "1 comment" : "\(lines.count) comments").font(.loop(15, .subheadline, .semibold)).foregroundStyle(Ink.hex(0xA08DB0))
            ForEach(Array(lines.enumerated()), id: \.offset) { _, line in
                HStack(alignment: .top, spacing: 11) {
                    Face(story: store.story, from: line.from, fallback: line.from, size: 34)
                    VStack(alignment: .leading, spacing: 1) {
                        Text(verbatim: store.story.byline(line.from)).font(.loop(15, .subheadline, .semibold)).foregroundStyle(Ink.hex(0xF1E9F5))
                        Text(verbatim: line.text).font(.loop(16.5)).foregroundStyle(Ink.hex(0xD9CEE0)).lineSpacing(2).fixedSize(horizontal: false, vertical: true)
                    }
                }
                .accessibilityElement(children: .combine)
            }
        }
        .padding(.horizontal, 18)
    }
}
