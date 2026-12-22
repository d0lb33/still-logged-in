import SwiftUI

struct MemoList: View {
    @ObservedObject var store: CaseStore
    let items: [Story.Item]
    let chosen: String?
    let open: (Story.Item) -> Void
    let home: () -> Void

    var body: some View {
        VStack(spacing: 0) {
            ListTop(store: store, app: .audio, title: "Voice Memos", home: home) {}
            ScrollView {
                VStack(spacing: 0) {
                    ForEach(items) { item in
                        Button { open(item) } label: { row(item) }
                            .buttonStyle(Press())
                            .background(chosen == item.id ? Color.white.opacity(0.08) : .clear)
                            .accessibilityLabel(store.spoken(item, item.title))
                    }
                }
                .padding(.bottom, 36)
            }
        }
    }

    private func row(_ item: Story.Item) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(spacing: 6) {
                Text(verbatim: item.title).font(.body.weight(.semibold)).foregroundStyle(Ink.text).multilineTextAlignment(.leading)
                Spacer(minLength: 4)
                Mark(unread: !store.isRead(item.id), pinned: store.isPinned(item.id), tint: Story.App.audio.accent)
            }
            HStack(spacing: 12) {
                Text(verbatim: item.time).font(.subheadline).foregroundStyle(Ink.dim)
                Spacer(minLength: 0)
                if let bars = store.story.waves?[item.id] {
                    Canvas { g, size in
                        let step = size.width / CGFloat(bars.count)
                        for (i, v) in bars.enumerated() {
                            let h = max(1.5, size.height * v / 100)
                            g.fill(Path(roundedRect: CGRect(x: step * CGFloat(i), y: (size.height - h) / 2, width: step * 0.55, height: h), cornerRadius: 1), with: .color(Story.App.audio.accent.opacity(0.85)))
                        }
                    }
                    .frame(width: 118, height: 24)
                    Text(verbatim: "0:0\(Int((Double(bars.count) / 10).rounded()))").font(.subheadline.monospacedDigit()).foregroundStyle(Ink.dim)
                } else {
                    Text("Transcript").font(.subheadline).foregroundStyle(Ink.dim)
                }
            }
        }
        .padding(.leading, 20).padding(.trailing, 14).padding(.vertical, 13)
        .overlay(alignment: .bottom) { Rectangle().fill(Ink.rule).frame(height: 0.5).padding(.leading, 20) }
        .contentShape(Rectangle())
    }
}

struct MemoView: View {
    @ObservedObject var store: CaseStore
    let item: Story.Item
    let back: () -> Void
    @StateObject private var clip: Clip
    @Environment(\.phoneWide) private var wide
    @Environment(\.phoneShort) private var short

    init(store: CaseStore, item: Story.Item, back: @escaping () -> Void) {
        self.store = store
        self.item = item
        self.back = back
        _clip = StateObject(wrappedValue: Clip(item.id, store: store))
    }

    var body: some View {
        VStack(spacing: 0) {
            AppBar(store: store, app: .audio, back: "Memos", record: item.id, goBack: back) {}
                .padding(.top, wide || short ? 28 : 38)
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    VStack(alignment: .leading, spacing: 3) {
                        Text(verbatim: item.title).font(.title2.bold()).foregroundStyle(Ink.text).fixedSize(horizontal: false, vertical: true).accessibilityAddTraits(.isHeader)
                        Text(verbatim: [store.story.byline(item.from), item.time].filter { !$0.isEmpty }.joined(separator: "  ·  ")).font(.subheadline).foregroundStyle(Ink.dim)
                    }
                    if let bars = store.story.waves?[item.id], Clip.exists(item.id) { deck(bars) }
                    HStack(spacing: 7) {
                        Image(systemName: "text.quote").font(.system(size: 15, weight: .semibold))
                        Text("Transcript").font(.subheadline.weight(.semibold))
                    }
                    .foregroundStyle(Story.App.audio.accent)
                    Prose(text: item.body ?? "", quiet: Ink.hex(0xAAA3A8), accent: Story.App.audio.accent, lit: clip.lit, mark: Story.App.audio.accent, spacing: 16)
                }
                .frame(maxWidth: 600, alignment: .leading)
                .padding(.horizontal, 20).padding(.top, 4).padding(.bottom, 44)
                .frame(maxWidth: .infinity)
            }
        }
        .background(Story.App.audio.page)
        .onDisappear { clip.pause() }
    }

    private func deck(_ bars: [Double]) -> some View {
        VStack(spacing: 12) {
            Wave(bars: bars, clip: clip, height: short || wide ? 84 : 132)
                .padding(.vertical, 14)
                .background { Rectangle().fill(Ink.hex(0x151011)).padding(.horizontal, -20) }
            ZStack {
                Text(verbatim: Wave.stamp(clip.time)).font(.system(size: 34, weight: .light).monospacedDigit()).foregroundStyle(Ink.text)
                    .frame(maxWidth: .infinity, alignment: .leading).accessibilityHidden(true)
                PlayButton(clip: clip, size: 60)
                SpeedButton(clip: clip).frame(maxWidth: .infinity, alignment: .trailing)
            }
        }
    }
}
