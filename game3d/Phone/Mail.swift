import SwiftUI

struct MailList: View {
    @ObservedObject var store: CaseStore
    let items: [Story.Item]
    let chosen: String?
    let open: (Story.Item) -> Void
    let home: () -> Void

    var body: some View {
        VStack(spacing: 0) {
            ListTop(store: store, app: .mail, title: "Inbox", home: home) {}
            ScrollView {
                VStack(spacing: 0) {
                    ForEach(items) { item in
                        Button { open(item) } label: { row(item) }
                            .buttonStyle(Press())
                            .background(chosen == item.id ? Color.white.opacity(0.08) : .clear)
                            .accessibilityLabel(store.spoken(item, "\(store.story.byline(item.from)), \(item.title)"))
                    }
                }
                .padding(.bottom, 36)
            }
        }
    }

    private func row(_ item: Story.Item) -> some View {
        HStack(alignment: .top, spacing: 7) {
            Mark(unread: !store.isRead(item.id), pinned: store.isPinned(item.id), tint: Story.App.mail.accent).padding(.top, 7)
            VStack(alignment: .leading, spacing: 2.5) {
                HStack(alignment: .firstTextBaseline, spacing: 5) {
                    Text(verbatim: store.story.byline(item.from)).font(.body.weight(store.isRead(item.id) ? .medium : .bold)).foregroundStyle(Ink.text).lineLimit(1)
                    Spacer(minLength: 4)
                    Text(verbatim: item.time).font(.subheadline).foregroundStyle(Ink.dim).lineLimit(1).layoutPriority(1)
                }
                Text(verbatim: item.title).font(.subheadline).foregroundStyle(Ink.text.opacity(0.92)).lineLimit(1)
                Text(verbatim: store.preview(item)).font(.subheadline).foregroundStyle(Ink.dim).lineLimit(2).multilineTextAlignment(.leading)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.bottom, 13)
            .overlay(alignment: .bottom) { Rectangle().fill(Ink.rule).frame(height: 0.5).padding(.trailing, -16) }
        }
        .padding(.leading, 8).padding(.trailing, 16).padding(.top, 11)
        .contentShape(Rectangle())
    }
}

struct MailView: View {
    @ObservedObject var store: CaseStore
    let item: Story.Item
    let back: () -> Void
    @StateObject private var clip: Clip
    @Environment(\.phoneWide) private var wide

    init(store: CaseStore, item: Story.Item, back: @escaping () -> Void) {
        self.store = store
        self.item = item
        self.back = back
        _clip = StateObject(wrappedValue: Clip(item.id, store: store))
    }

    /// The last paragraph is the attachment when the mail carries a recording.
    private var parts: (letter: String, attached: [String]) {
        var all = (item.body ?? "").components(separatedBy: "\n\n")
        guard Clip.exists(item.id), all.count > 1 else { return (item.body ?? "", []) }
        let last = all.removeLast()
        return (all.joined(separator: "\n\n"), last.components(separatedBy: "\n"))
    }

    var body: some View {
        let sender = store.story.byline(item.from), parts = parts
        VStack(spacing: 0) {
            AppBar(store: store, app: .mail, back: "Inbox", record: item.id, goBack: back) {}
                .padding(.top, wide ? 28 : 38)
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    Text(verbatim: item.title).font(.title2.bold()).foregroundStyle(Ink.text).accessibilityAddTraits(.isHeader)
                    HStack(spacing: 11) {
                        Face(story: store.story, from: item.from, fallback: item.title, size: 42)
                        VStack(alignment: .leading, spacing: 1) {
                            Text(verbatim: sender).font(.body.weight(.semibold)).foregroundStyle(Ink.text)
                            Text(verbatim: "To: \(store.story.byline(store.story.owner))").font(.subheadline).foregroundStyle(Ink.dim)
                        }
                        Spacer(minLength: 4)
                        Text(verbatim: item.time).font(.subheadline).foregroundStyle(Ink.dim)
                    }
                    .accessibilityElement(children: .combine)
                    Rectangle().fill(Ink.rule).frame(height: 0.5)
                    Prose(text: parts.letter, accent: Story.App.mail.accent)
                    if let title = parts.attached.first { attachment(title, Array(parts.attached.dropFirst())) }
                }
                .frame(maxWidth: 620, alignment: .leading)
                .padding(.horizontal, 20).padding(.top, 6).padding(.bottom, 44)
                .frame(maxWidth: .infinity)
            }
        }
        .background(Story.App.mail.page)
        .onDisappear { clip.pause() }
    }

    private func attachment(_ title: String, _ rest: [String]) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(spacing: 8) {
                Image(systemName: "paperclip").font(.system(size: 14, weight: .semibold)).foregroundStyle(Story.App.mail.accent)
                Text(verbatim: title).font(.subheadline.weight(.semibold)).foregroundStyle(Ink.text)
                Spacer()
                SpeedButton(clip: clip)
            }
            if let bars = store.story.waves?[item.id] {
                HStack(spacing: 10) {
                    PlayButton(clip: clip, size: 50, tint: Story.App.mail.accent)
                    Wave(bars: bars, clip: clip, tint: Story.App.mail.accent, height: 54)
                }
            }
            Prose(text: rest.joined(separator: "\n"), font: .subheadline, lit: clip.lit, mark: Story.App.mail.accent)
        }
        .padding(14)
        .background(Ink.hex(0x16171D), in: RoundedRectangle(cornerRadius: 16, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 16, style: .continuous).strokeBorder(.white.opacity(0.09), lineWidth: 1))
    }
}
