import SwiftUI

struct NoteList: View {
    @ObservedObject var store: CaseStore
    let items: [Story.Item]
    let chosen: String?
    let open: (Story.Item) -> Void
    let home: () -> Void

    /// The way a notes app files things: today, this week, before that.
    private var groups: [(String, [Story.Item])] {
        let today = items.filter { $0.time.hasPrefix("Fri") }, week = items.filter { $0.time.prefix(3).allSatisfy(\.isLetter) && $0.time.contains(", ") && !$0.time.hasPrefix("Fri") }
        let rest = items.filter { item in !today.contains(item) && !week.contains(item) }
        return [("Today", today), ("Previous 7 Days", week), ("Earlier", rest)].filter { !$0.1.isEmpty }
    }

    var body: some View {
        VStack(spacing: 0) {
            ListTop(store: store, app: .notes, title: "Notes", home: home) {}
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    ForEach(groups, id: \.0) { name, notes in
                        VStack(alignment: .leading, spacing: 8) {
                            Text(verbatim: name).font(.title3.weight(.semibold)).foregroundStyle(Ink.text).padding(.leading, 6).accessibilityAddTraits(.isHeader)
                            VStack(spacing: 0) {
                                ForEach(notes) { note in
                                    Button { open(note) } label: { row(note, last: note.id == notes.last?.id) }
                                        .buttonStyle(Press())
                                        .background(chosen == note.id ? Story.App.notes.accent.opacity(0.16) : .clear)
                                        .accessibilityLabel(store.spoken(note, note.title))
                                }
                            }
                            .background(Ink.hex(0x1F1C17), in: RoundedRectangle(cornerRadius: 14, style: .continuous))
                            .clipShape(RoundedRectangle(cornerRadius: 14, style: .continuous))
                        }
                    }
                }
                .padding(.horizontal, 14).padding(.top, 8).padding(.bottom, 40)
            }
        }
    }

    private func row(_ note: Story.Item, last: Bool) -> some View {
        HStack(spacing: 8) {
            VStack(alignment: .leading, spacing: 3) {
                Text(verbatim: note.title).font(.body.weight(.semibold)).foregroundStyle(Ink.text).lineLimit(2).multilineTextAlignment(.leading)
                (Text(verbatim: note.time + "  ").foregroundStyle(Ink.hex(0xD6CDBB)) + Text(verbatim: store.preview(note)).foregroundStyle(Ink.hex(0x9B9284)))
                    .font(.subheadline).lineLimit(1)
            }
            Spacer(minLength: 0)
            Mark(unread: !store.isRead(note.id), pinned: store.isPinned(note.id), tint: Story.App.notes.accent)
        }
        .padding(.horizontal, 15).padding(.vertical, 12)
        .frame(maxWidth: .infinity, alignment: .leading)
        .overlay(alignment: .bottom) { if !last { Rectangle().fill(Ink.rule).frame(height: 0.5).padding(.leading, 15) } }
        .contentShape(Rectangle())
    }
}

struct NoteView: View {
    @ObservedObject var store: CaseStore
    let item: Story.Item
    let back: () -> Void
    @Environment(\.phoneWide) private var wide

    var body: some View {
        VStack(spacing: 0) {
            AppBar(store: store, app: .notes, back: "Notes", record: item.id, goBack: back) {}
                .padding(.top, wide ? 28 : 38)
            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    Text(verbatim: item.time).font(.footnote).foregroundStyle(Ink.hex(0x9B9284)).frame(maxWidth: .infinity)
                    Text(verbatim: item.title).font(.title.bold()).foregroundStyle(Ink.text).fixedSize(horizontal: false, vertical: true).accessibilityAddTraits(.isHeader)
                    if (item.body ?? "").hasPrefix("Scan • ") { scan }
                    else { Prose(text: item.body ?? "", color: Ink.hex(0xEAE4D8), quiet: Ink.hex(0xB2A894), accent: Story.App.notes.accent) }
                }
                .frame(maxWidth: 600, alignment: .leading)
                .padding(.horizontal, 22).padding(.top, 4).padding(.bottom, 44)
                .frame(maxWidth: .infinity)
            }
        }
        .background(Story.App.notes.page)
    }

    /// A page photographed out of the payroll book.
    @ViewBuilder private var scan: some View {
        let parts = (item.body ?? "").components(separatedBy: "\n\n")
        Text(verbatim: parts[0]).font(.subheadline).foregroundStyle(Ink.hex(0xB2A894))
        VStack(alignment: .leading, spacing: 20) {
            ForEach(Array(parts.dropFirst().enumerated()), id: \.offset) { _, part in
                let lines = part.components(separatedBy: "\n")
                VStack(alignment: .leading, spacing: 9) {
                    ForEach(Array(lines.enumerated()), id: \.offset) { i, line in
                        let cells = line.components(separatedBy: "   ")
                        if cells.count == 2 {
                            HStack(alignment: .firstTextBaseline, spacing: 10) {
                                Text(verbatim: cells[0]).foregroundStyle(Ink.faded).frame(minWidth: 88, alignment: .leading)
                                entry(cells[1], correction: cells[0] == "Correction")
                                Spacer(minLength: 0)
                            }
                            .font(.typed(16))
                            .padding(.bottom, 5)
                            .overlay(alignment: .bottom) { Rectangle().fill(Ink.faded.opacity(0.32)).frame(height: 0.7) }
                            .accessibilityElement(children: .combine)
                        } else {
                            Text(verbatim: line).font(lines.count > 1 ? .typed(15, bold: true) : .typed(15)).foregroundStyle(Ink.pen)
                                .fixedSize(horizontal: false, vertical: true)
                        }
                    }
                }
            }
        }
        .padding(.horizontal, 18).padding(.vertical, 26)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background { Fill(name: "paper-ledger", side: 1400).brightness(0.09) }
        .clipShape(RoundedRectangle(cornerRadius: 2))
        .shadow(color: .black.opacity(0.7), radius: 14, y: 8)
        .tilted(-0.7)
        .padding(.vertical, 8)
    }

    private func entry(_ words: String, correction: Bool) -> some View {
        // Crossed out in ink, and still legible.
        let struck = words.components(separatedBy: "  [crossed out]")
        let name = Text(verbatim: struck[0]).foregroundStyle(correction ? Ink.hex(0x23305E) : Ink.pen)
        return Group {
            if struck.count > 1 {
                let gone = name.fixedSize()
                    .overlay { Stroke().stroke(Ink.hex(0x6B1A17), style: .init(lineWidth: 2.2, lineCap: .round, lineJoin: .round)).padding(.horizontal, -5) }
                let note = Text(verbatim: "[crossed out]").font(.typed(12, .footnote)).foregroundStyle(Ink.hex(0x5E1B18)).fixedSize()
                ViewThatFits(in: .horizontal) {
                    HStack(alignment: .firstTextBaseline, spacing: 9) { gone; note }
                    VStack(alignment: .leading, spacing: 3) { gone; note }
                }
            } else { name.fixedSize(horizontal: false, vertical: true) }
        }
    }
}

/// Two quick passes of a pen.
private struct Stroke: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path()
        p.move(to: CGPoint(x: r.minX, y: r.midY + 3))
        p.addCurve(to: CGPoint(x: r.maxX, y: r.midY - 2), control1: CGPoint(x: r.width * 0.3, y: r.midY - 3), control2: CGPoint(x: r.width * 0.6, y: r.midY + 4))
        p.addCurve(to: CGPoint(x: r.width * 0.06, y: r.midY + 5), control1: CGPoint(x: r.width * 0.7, y: r.midY + 6), control2: CGPoint(x: r.width * 0.4, y: r.midY + 1))
        return p
    }
}
