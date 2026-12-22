import SwiftUI

struct PhotoGrid: View {
    @ObservedObject var store: CaseStore
    let items: [Story.Item]
    let chosen: String?
    let open: (Story.Item) -> Void
    let home: () -> Void
    @Environment(\.phoneWide) private var wide

    var body: some View {
        ScrollView {
            VStack(spacing: 0) {
                ListTop(store: store, app: .photos, title: "Library", home: home) {}
                // One large, then pairs, so it reads as somebody's roll and not a table.
                VStack(spacing: 2) {
                    if let first = items.first { tile(first, ratio: wide ? 1.5 : 1.12) }
                    ForEach(Array(stride(from: 1, to: items.count, by: 2)), id: \.self) { i in
                        HStack(spacing: 2) {
                            tile(items[i], ratio: i + 1 < items.count ? 0.86 : 1.7)
                            if i + 1 < items.count { tile(items[i + 1], ratio: 0.86) }
                        }
                    }
                }
                Text(verbatim: "\(items.count) photos").font(.footnote).foregroundStyle(Ink.dim).padding(.top, 14).padding(.bottom, 40)
            }
        }
    }

    private func tile(_ item: Story.Item, ratio: CGFloat) -> some View {
        Button { open(item) } label: {
            Color.clear.aspectRatio(ratio, contentMode: .fit)
                .overlay { Fill(name: item.image ?? "", side: 900, focus: .init(x: 0.5, y: 0.3)) }
                .overlay(alignment: .bottomLeading) {
                    HStack(spacing: 5) {
                        if !store.isRead(item.id) { Circle().fill(.white).frame(width: 8, height: 8) }
                        if store.isPinned(item.id) { Image(systemName: "pin.fill").font(.system(size: 13)).foregroundStyle(Ink.amber) }
                    }
                    .shadow(color: .black, radius: 3).padding(9)
                }
                .overlay { if chosen == item.id { Rectangle().strokeBorder(.white, lineWidth: 2) } }
                .clipped()
                .contentShape(Rectangle())
        }
        .buttonStyle(Press())
        .accessibilityLabel(store.spoken(item, "Photo, \(item.title)"))
    }
}

struct PhotoView: View {
    @ObservedObject var store: CaseStore
    let item: Story.Item
    let items: [Story.Item]
    let back: () -> Void
    let open: (Story.Item) -> Void
    @State private var bare = false
    @Environment(\.phoneWide) private var wide
    @Environment(\.phoneShort) private var short

    private func turn(_ by: Int) {
        guard let i = items.firstIndex(of: item), items.indices.contains(i + by) else { return }
        open(items[i + by])
    }

    var body: some View {
        ZStack(alignment: .top) {
            Color.black
            VStack(spacing: 0) {
                Zoom(name: item.image ?? "", label: item.title, turn: turn) { withAnimation(.easeOut(duration: 0.2)) { bare.toggle() } }
                    .padding(.top, bare ? 0 : wide || short ? 74 : 84)
                if !bare { caption }
            }
            if !bare {
                AppBar(store: store, app: .photos, back: "Library", record: item.id, goBack: back) {
                    Text(verbatim: item.time).font(.subheadline.weight(.semibold)).foregroundStyle(Ink.text).lineLimit(1)
                }
                .padding(.top, wide || short ? 28 : 38)
            }
        }
    }

    private var caption: some View {
        ViewThatFits(in: .vertical) {
            words
            ScrollView { words }
        }
        .frame(maxHeight: wide ? 130 : short ? 170 : 230, alignment: .top)
        .fixedSize(horizontal: false, vertical: !wide && !short)
    }
    private var words: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(verbatim: item.title).font(.title3.weight(.semibold)).foregroundStyle(Ink.text).accessibilityAddTraits(.isHeader)
            Prose(text: item.body ?? "", color: Ink.text.opacity(0.86), spacing: 9)
        }
        .frame(maxWidth: 600, alignment: .leading)
        .padding(.horizontal, 20).padding(.top, 14).padding(.bottom, 34)
        .frame(maxWidth: .infinity)
    }
}

/// Pinch, drag, double tap. At rest a sideways swipe turns to the next picture.
struct Zoom: View {
    let name: String
    let label: String
    var turn: ((Int) -> Void)?
    var tap: () -> Void = {}
    @State private var scale: CGFloat = 1
    @State private var from: CGFloat = 1
    @State private var move = CGSize.zero
    @State private var start = CGSize.zero
    @State private var slide: CGFloat = 0
    @Environment(\.accessibilityReduceMotion) private var still

    private func hold(_ v: CGSize, _ scale: CGFloat, _ box: CGSize, _ image: CGSize) -> CGSize {
        let fit = min(box.width / max(1, image.width), box.height / max(1, image.height)) * scale
        let x = max(0, image.width * fit - box.width) / 2, y = max(0, image.height * fit - box.height) / 2
        return CGSize(width: min(x, max(-x, v.width)), height: min(y, max(-y, v.height)))
    }

    var body: some View {
        GeometryReader { box in
            let image = Art.image(name, max: 1700)
            Image(uiImage: image).resizable().scaledToFit()
                .frame(width: box.size.width, height: box.size.height)
                .scaleEffect(scale).offset(move).offset(x: slide)
                .contentShape(Rectangle())
                .gesture(MagnifyGesture()
                    .onChanged { v in
                        scale = min(5, max(1, from * v.magnification))
                        // Keep what is under the fingers under the fingers.
                        let at = CGSize(width: v.startLocation.x - box.size.width / 2, height: v.startLocation.y - box.size.height / 2)
                        let k = scale / from
                        move = hold(CGSize(width: at.width - (at.width - start.width) * k, height: at.height - (at.height - start.height) * k), scale, box.size, image.size)
                    }
                    .onEnded { _ in from = scale; start = move })
                .simultaneousGesture(DragGesture(minimumDistance: 8)
                    .onChanged { v in
                        if scale > 1.01 { move = hold(CGSize(width: start.width + v.translation.width, height: start.height + v.translation.height), scale, box.size, image.size) }
                        else if turn != nil, !still { slide = v.translation.width * 0.8 }
                    }
                    .onEnded { v in
                        if scale > 1.01 { start = move; return }
                        if abs(v.translation.width) > 60, abs(v.translation.width) > abs(v.translation.height) { turn?(v.translation.width < 0 ? 1 : -1) }
                        withAnimation(.spring(duration: 0.3)) { slide = 0 }
                    })
                .onTapGesture(count: 2) { at in
                    withAnimation(still ? nil : .spring(duration: 0.35, bounce: 0)) {
                        if scale > 1.01 { scale = 1; move = .zero } else {
                            scale = 2.6
                            move = hold(CGSize(width: (box.size.width / 2 - at.x) * 1.6, height: (box.size.height / 2 - at.y) * 1.6), 2.6, box.size, image.size)
                        }
                    }
                    from = scale
                    start = move
                }
                .onTapGesture(perform: tap)
        }
        .clipped()
        .accessibilityElement()
        .accessibilityLabel(label)
        .accessibilityAddTraits(.isImage)
        .accessibilityZoomAction { scale = min(5, max(1, scale * ($0.direction == .zoomIn ? 1.6 : 0.6))); from = scale; if scale == 1 { move = .zero; start = .zero } }
    }
}

/// A single picture over everything, from any app or the board.
struct Lightbox: View {
    let name: String, label: String
    let close: () -> Void
    var body: some View {
        ZStack(alignment: .topTrailing) {
            Color.black.opacity(0.97)
            Zoom(name: name, label: label)
            Button(action: close) {
                Image(systemName: "xmark").font(.system(size: 17, weight: .bold)).foregroundStyle(Ink.cream)
                    .frame(width: 44, height: 44).background(.black.opacity(0.6), in: Circle())
            }
            .padding(14)
            .accessibilityLabel("Close picture")
        }
        .accessibilityAddTraits(.isModal)
        .accessibilityAction(.escape, close)
    }
}
