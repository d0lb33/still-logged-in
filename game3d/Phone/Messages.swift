import SwiftUI

struct MessageList: View {
    @ObservedObject var store: CaseStore
    let items: [Story.Item]
    let chosen: String?
    let open: (Story.Item) -> Void
    let home: () -> Void

    var body: some View {
        VStack(spacing: 0) {
            ListTop(store: store, app: .messages, title: "Messages", home: home) {}
            ScrollView {
                VStack(spacing: 0) {
                    ForEach(items) { item in
                        Button { open(item) } label: { row(item) }
                            .buttonStyle(Press())
                            .background(chosen == item.id ? Color.white.opacity(0.08) : .clear)
                            .accessibilityLabel(store.spoken(item, item.title))
                            .accessibilityHint(store.preview(item))
                    }
                }
                .padding(.bottom, 36)
            }
        }
    }

    private func row(_ item: Story.Item) -> some View {
        HStack(alignment: .center, spacing: 10) {
            Mark(unread: !store.isRead(item.id), pinned: store.isPinned(item.id))
            Faces(story: store.story, item: item, size: 54)
            VStack(alignment: .leading, spacing: 2) {
                HStack(alignment: .firstTextBaseline, spacing: 4) {
                    Text(verbatim: item.title).font(.body.weight(.semibold)).foregroundStyle(Ink.text).lineLimit(1)
                    Spacer(minLength: 4)
                    Text(verbatim: item.time).font(.subheadline).foregroundStyle(Ink.dim).lineLimit(1).layoutPriority(1)
                }
                Text(verbatim: store.preview(item)).font(.subheadline).foregroundStyle(Ink.dim).lineLimit(2)
                    .multilineTextAlignment(.leading).frame(maxWidth: .infinity, alignment: .leading)
            }
            .padding(.vertical, 12)
            .overlay(alignment: .bottom) { Rectangle().fill(Ink.rule).frame(height: 0.5).padding(.trailing, -16) }
        }
        .padding(.leading, 6).padding(.trailing, 16)
        .contentShape(Rectangle())
    }
}

/// One face, or two for a group.
struct Faces: View {
    let story: Story
    let item: Story.Item
    var size: CGFloat = 54
    var body: some View {
        let others = (item.lines ?? []).map(\.from).reduce(into: [String]()) { if $1 != story.owner, !$0.contains($1) { $0.append($1) } }
        if others.count > 1 {
            ZStack {
                Face(story: story, from: others[1], size: size * 0.62).frame(width: size, height: size, alignment: .topTrailing)
                Face(story: story, from: others[0], size: size * 0.66)
                    .overlay(Circle().strokeBorder(Story.App.messages.page, lineWidth: 2))
                    .frame(width: size, height: size, alignment: .bottomLeading)
            }
        } else { Face(story: story, from: item.from, fallback: item.title, size: size) }
    }
}

struct ThreadView: View {
    @ObservedObject var store: CaseStore
    let item: Story.Item
    let back: () -> Void
    @State private var contact = false
    @State private var refused = false
    @Environment(\.phoneWide) private var wide
    @Environment(\.phoneShort) private var short
    @Environment(\.accessibilityReduceMotion) private var still

    private var story: Story { store.story }
    private var lines: [Story.Line] { item.lines ?? [] }
    private var others: [String] { lines.map(\.from).reduce(into: []) { if $1 != story.owner, !$0.contains($1) { $0.append($1) } } }

    var body: some View {
        VStack(spacing: 0) {
            header
            ScrollView {
                VStack(spacing: 0) {
                    ForEach(Array(lines.enumerated()), id: \.offset) { i, line in
                        if let time = i == 0 ? line.time ?? (lines.contains { $0.time != nil } ? nil : item.time) : line.time { stamp(time) }
                        message(i, line)
                    }
                    if let body = item.body {
                        Text(verbatim: body).font(.footnote).foregroundStyle(Ink.dim).multilineTextAlignment(.center)
                            .padding(.top, 18).padding(.horizontal, 24)
                    }
                }
                .frame(maxWidth: 560)
                .padding(.horizontal, 14).padding(.bottom, 12)
                .frame(maxWidth: .infinity)
            }
            .defaultScrollAnchor(.bottom)
            composer
        }
        .background(Story.App.messages.page)
    }

    private var header: some View {
        VStack(spacing: 0) {
            AppBar(store: store, app: .messages, back: "Back", record: item.id, goBack: back) {
                if wide || short { name }
            }
            .padding(.top, wide || short ? 28 : 38)
            if !wide && !short {
                Button { withAnimation(still ? nil : .spring(duration: 0.3)) { contact.toggle() } } label: {
                    VStack(spacing: 3) { Faces(story: story, item: item, size: 56); name }
                        .padding(.horizontal, 20).contentShape(Rectangle())
                }
                .buttonStyle(Press())
                .accessibilityLabel(item.title)
                .accessibilityHint("Shows who is in this conversation")
                .padding(.top, -34).padding(.bottom, 8)
            }
            if contact { people }
        }
        .background(Ink.hex(0x131217))
        .overlay(alignment: .bottom) { Rectangle().fill(Ink.rule).frame(height: 0.5) }
    }

    private var name: some View {
        HStack(spacing: 3) {
            Text(verbatim: item.title).font(.subheadline.weight(.semibold)).foregroundStyle(Ink.text).lineLimit(1)
            if !wide && !short { Image(systemName: "chevron.right").font(.system(size: 10, weight: .bold)).foregroundStyle(Ink.dim).rotationEffect(.degrees(contact ? 90 : 0)) }
        }
    }

    private var people: some View {
        VStack(alignment: .leading, spacing: 10) {
            ForEach(others, id: \.self) { id in
                HStack(spacing: 11) {
                    Face(story: story, from: id, fallback: id, size: 40)
                    VStack(alignment: .leading, spacing: 1) {
                        Text(verbatim: story.byline(id)).font(.body.weight(.semibold)).foregroundStyle(Ink.text)
                        if let role = story.person(id)?.role { Text(verbatim: role).font(.subheadline).foregroundStyle(Ink.dim) }
                    }
                }
                .accessibilityElement(children: .combine)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 20).padding(.vertical, 12)
    }

    private func stamp(_ time: String) -> some View {
        Text(verbatim: time).font(.caption.weight(.medium)).foregroundStyle(Ink.dim).padding(.top, 16).padding(.bottom, 5)
    }

    @ViewBuilder private func message(_ i: Int, _ line: Story.Line) -> some View {
        let mine = line.from == story.owner
        let first = i == 0 || lines[i - 1].from != line.from || line.time != nil
        let last = i == lines.count - 1 || lines[i + 1].from != line.from || lines[i + 1].time != nil
        let parts = line.text.components(separatedBy: " • ")
        VStack(alignment: mine ? .trailing : .leading, spacing: 3) {
            if others.count > 1, first, !mine {
                Text(verbatim: story.byline(line.from)).font(.caption).foregroundStyle(Ink.dim).padding(.leading, 13)
            }
            if parts.count == 2, ["Emergency SOS", "Bank receipt"].contains(parts[0]) {
                Slip(kind: parts[0], detail: parts[1])
            } else {
                Text(verbatim: line.text)
                    .font(.body).lineSpacing(1.5)
                    .foregroundStyle(mine ? .white : Ink.text)
                    .fixedSize(horizontal: false, vertical: true)
                    .padding(.horizontal, 14).padding(.vertical, 8.5)
                    .background(mine ? Ink.hex(0x2C64B8) : Ink.hex(0x27262C), in: Bubble(mine: mine, tail: last))
            }
        }
        .frame(maxWidth: .infinity, alignment: mine ? .trailing : .leading)
        .padding(mine ? .leading : .trailing, 58)
        .padding(.top, first ? 8 : 2.5)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(story.person(line.from)?.first ?? line.from): \(line.text)")
    }

    /// It is somebody else's phone. The player will not write from it.
    private var composer: some View {
        Button {
            guard !refused else { return }
            store.cue("tap")
            withAnimation { refused = true }
            DispatchQueue.main.asyncAfter(deadline: .now() + 2.6) { withAnimation { refused = false } }
        } label: {
            HStack {
                Text(refused ? store.pack.phone.refusal : "Message").italic(refused)
                    .font(.body).foregroundStyle(refused ? Ink.cream : Ink.dim.opacity(0.75))
                Spacer()
            }
            .padding(.horizontal, 15).frame(minHeight: 40)
            .overlay(RoundedRectangle(cornerRadius: 20, style: .continuous).strokeBorder(.white.opacity(0.16), lineWidth: 1))
            .frame(minHeight: 44).contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .padding(.horizontal, 14).padding(.top, 5).padding(.bottom, 27)
        .background(Story.App.messages.page)
        .accessibilityLabel(refused ? store.pack.phone.refusal : "Message field")
    }
}

/// A receipt or an emergency call, sent into the thread by the phone itself.
private struct Slip: View {
    let kind: String, detail: String
    var body: some View {
        let sos = kind == "Emergency SOS"
        HStack(spacing: 11) {
            Image(systemName: sos ? "sos" : "building.columns.fill").font(.system(size: sos ? 13 : 16, weight: .bold)).foregroundStyle(.white)
                .frame(width: 38, height: 38)
                .background(sos ? Ink.hex(0xC23B39) : Ink.hex(0x3C5F53), in: RoundedRectangle(cornerRadius: 10, style: .continuous))
            VStack(alignment: .leading, spacing: 2) {
                Text(verbatim: kind).font(.subheadline.weight(.semibold)).foregroundStyle(sos ? Ink.hex(0xF39A92) : Ink.text)
                Text(verbatim: detail).font(.subheadline).foregroundStyle(Ink.text.opacity(0.85)).fixedSize(horizontal: false, vertical: true)
            }
            Spacer(minLength: 0)
        }
        .padding(11)
        .background(Ink.hex(0x1D1C21), in: RoundedRectangle(cornerRadius: 18, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 18, style: .continuous).strokeBorder(sos ? Ink.hex(0xC23B39, 0.55) : .white.opacity(0.1), lineWidth: 1))
    }
}

struct Bubble: Shape {
    let mine: Bool, tail: Bool
    func path(in r: CGRect) -> Path {
        let c = min(19, r.height / 2)
        var p = Path(roundedRect: r, cornerRadius: c, style: .continuous)
        guard tail else { return p }
        let x: (CGFloat) -> CGFloat = { mine ? r.maxX - $0 : r.minX + $0 }
        var t = Path()
        t.move(to: CGPoint(x: x(0), y: r.maxY - 18))
        t.addCurve(to: CGPoint(x: x(-5), y: r.maxY - 0.4), control1: CGPoint(x: x(0), y: r.maxY - 6), control2: CGPoint(x: x(-1.5), y: r.maxY - 2.5))
        t.addCurve(to: CGPoint(x: x(13), y: r.maxY - 2.2), control1: CGPoint(x: x(1), y: r.maxY + 1), control2: CGPoint(x: x(8), y: r.maxY + 0.4))
        t.addLine(to: CGPoint(x: x(20), y: r.maxY))
        t.addLine(to: CGPoint(x: x(20), y: r.maxY - 18))
        t.closeSubpath()
        p = p.union(t)
        return p
    }
}
