import SwiftUI
import UIKit

// MARK: - Colour and type

/// Charcoal plum, warm amber and cream. The phone is plain; the board has the character.
enum Ink {
    static func hex(_ v: UInt32, _ a: Double = 1) -> Color {
        Color(.sRGB, red: Double(v >> 16 & 255) / 255, green: Double(v >> 8 & 255) / 255, blue: Double(v & 255) / 255, opacity: a)
    }
    static let black = hex(0x070609), plum = hex(0x171119), raised = hex(0x241B26), line = hex(0xF3E3C6, 0.13)
    static let cream = hex(0xEFE1C6), soft = hex(0xB9ABA6), amber = hex(0xE3A857), rust = hex(0xE08A68)
    /// Dark brown writing on paper.
    static let pen = hex(0x1F130E), faded = hex(0x463328)
    // Inside the phone.
    static let text = hex(0xECEAEF), dim = hex(0x9C99A5), rule = hex(0xFFFFFF, 0.10), panel = hex(0x1B1A1F)
}

extension Font {
    static func serif(_ size: CGFloat, _ style: Font.TextStyle = .title, italic: Bool = false) -> Font {
        PhoneFonts.ready
        return .custom(italic ? "InstrumentSerif-Italic" : "InstrumentSerif-Regular", size: size, relativeTo: style)
    }
    /// Loop has its own voice.
    static func loop(_ size: CGFloat, _ style: Font.TextStyle = .body, _ weight: Font.Weight = .regular) -> Font {
        let name = weight == .bold ? "AvenirNext-Bold" : weight == .semibold ? "AvenirNext-DemiBold" : weight == .medium ? "AvenirNext-Medium" : "AvenirNext-Regular"
        return .custom(name, size: size, relativeTo: style)
    }
    static func typed(_ size: CGFloat, _ style: Font.TextStyle = .body, bold: Bool = false) -> Font {
        .custom(bold ? "AmericanTypewriter-Bold" : "AmericanTypewriter", size: size, relativeTo: style)
    }
}

/// The serif travels with the phone, so the app's Info.plist needs no font list.
enum PhoneFonts {
    static let ready: Void = {
        for name in ["InstrumentSerif-Regular", "InstrumentSerif-Italic"] {
            if let url = PhoneFiles.url(name, "ttf") { CTFontManagerRegisterFontsForURL(url as CFURL, .process, nil) }
        }
    }()
}

// MARK: - Pictures

enum Art {
    private static let cache = NSCache<NSString, UIImage>()

    /// A picture no larger than it needs to be. The first look decodes it, after that it is instant.
    static func image(_ name: String, max side: CGFloat = 1600) -> UIImage {
        let key = "\(PhoneFiles.pack?.lastPathComponent ?? "")/\(name)@\(Int(side))" as NSString
        if let hit = cache.object(forKey: key) { return hit }
        guard !name.isEmpty, let url = PhoneFiles.url(name, "heic") ?? PhoneFiles.url(name, "png"),
              let source = CGImageSourceCreateWithURL(url as CFURL, nil),
              let picture = CGImageSourceCreateThumbnailAtIndex(source, 0, [
                  kCGImageSourceCreateThumbnailFromImageAlways: true, kCGImageSourceShouldCacheImmediately: true,
                  kCGImageSourceCreateThumbnailWithTransform: true, kCGImageSourceThumbnailMaxPixelSize: side,
              ] as CFDictionary)
        else { return UIImage() }
        let image = UIImage(cgImage: picture)
        cache.setObject(image, forKey: key)
        return image
    }

    /// Decode what the first screens need before they are asked for.
    static func warm(_ pack: StoryPack) {
        let first: [(String, CGFloat)] = [(pack.phone.wallpaper.image, 1600), ("felt", 2000)] + pack.story.people.compactMap(\.avatar).map { ($0, 240) }
        Task.detached(priority: .utility) {
            for (name, side) in first {
                _ = image(name, max: side)
            }
        }
    }
}

/// Fills its frame with a picture, cropped, without ever pushing the layout around.
struct Fill: View {
    let name: String
    var side: CGFloat = 1000
    var focus = UnitPoint.center
    var body: some View {
        GeometryReader { box in
            let image = Art.image(name, max: side)
            let scale = max(box.size.width / max(1, image.size.width), box.size.height / max(1, image.size.height))
            let size = CGSize(width: image.size.width * scale, height: image.size.height * scale)
            Image(uiImage: image).resizable()
                .frame(width: size.width, height: size.height)
                .offset(x: (box.size.width - size.width) * focus.x, y: (box.size.height - size.height) * focus.y)
        }
        .clipped()
        .accessibilityHidden(true)
        .allowsHitTesting(false)
    }
}

/// One of the four photo booth frames, 1 to 4.
struct Flash: View {
    let image: String, number: Int
    var body: some View {
        GeometryReader { box in
            Image(uiImage: Art.image(image, max: 1536)).resizable()
                .frame(width: box.size.width * 2, height: box.size.height * 2)
                .offset(x: number % 2 == 0 ? -box.size.width : 0, y: number > 2 ? -box.size.height : 0)
        }
        .aspectRatio(1.5, contentMode: .fit)
        .clipped()
        .accessibilityHidden(true)
    }
}

// MARK: - People and apps

struct Face: View {
    let story: Story
    let from: String?
    var fallback = ""
    var size: CGFloat = 46

    private var name: String { story.byline(from).isEmpty ? fallback : story.byline(from) }
    private var initials: String {
        name.components(separatedBy: "•")[0].split(separator: " ").prefix(2).compactMap(\.first).map(String.init).joined().uppercased()
    }
    var body: some View {
        Group {
            if let avatar = story.person(from)?.avatar {
                Fill(name: avatar, side: 240)
            } else {
                let tints: [UInt32] = [0x5B4A5C, 0x3F5560, 0x6A5747, 0x3E5A52, 0x6B474C]
                Ink.hex(tints[Int(name.unicodeScalars.first?.value ?? 0) % tints.count])
                    .overlay(Text(verbatim: initials).font(.system(size: size * 0.37, weight: .semibold, design: .rounded)).foregroundStyle(.white.opacity(0.9)))
            }
        }
        .frame(width: size, height: size)
        .clipShape(Circle())
        .accessibilityHidden(true)
    }
}

/// App icons in the phone's dark style: a charcoal tile and one lit shape.
struct AppIcon: View {
    let app: Story.App
    var size: CGFloat = 60
    var body: some View {
        ZStack {
            LinearGradient(colors: [Ink.hex(0x2B2730), Ink.hex(0x141217)], startPoint: .top, endPoint: .bottom)
            glyph
        }
        .frame(width: size, height: size)
        .clipShape(RoundedRectangle(cornerRadius: size * 0.235, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: size * 0.235, style: .continuous)
            .strokeBorder(LinearGradient(colors: [.white.opacity(0.22), .white.opacity(0.04)], startPoint: .top, endPoint: .bottom), lineWidth: 0.7))
        .accessibilityHidden(true)
    }

    @ViewBuilder private var glyph: some View {
        switch app {
        case .messages:
            BubbleMark().fill(LinearGradient(colors: [Ink.hex(0x7BE08C), Ink.hex(0x2FA861)], startPoint: .top, endPoint: .bottom))
                .frame(width: size * 0.62, height: size * 0.56)
        case .mail:
            ZStack {
                RoundedRectangle(cornerRadius: size * 0.085, style: .continuous)
                    .fill(LinearGradient(colors: [Ink.hex(0x86C6FF), Ink.hex(0x2F79DB)], startPoint: .top, endPoint: .bottom))
                Path { p in
                    p.move(to: CGPoint(x: size * 0.035, y: size * 0.05))
                    p.addQuadCurve(to: CGPoint(x: size * 0.595, y: size * 0.05), control: CGPoint(x: size * 0.315, y: size * 0.46))
                }
                .stroke(Ink.hex(0x16141A), style: .init(lineWidth: size * 0.036, lineCap: .round))
            }
            .frame(width: size * 0.63, height: size * 0.43)
        case .photos:
            let petals: [UInt32] = [0xF2C14B, 0xEE8A43, 0xDE5866, 0xB564B8, 0x6B74D6, 0x46A2D9, 0x4DBB94, 0x9CC554]
            ForEach(0..<8, id: \.self) { i in
                Capsule().fill(Ink.hex(petals[i], 0.86)).frame(width: size * 0.205, height: size * 0.335)
                    .offset(y: -size * 0.185).rotationEffect(.degrees(Double(i) * 45))
                    .blendMode(.screen)
            }
        case .notes:
            VStack(spacing: size * 0.082) {
                RoundedRectangle(cornerRadius: 1).fill(Ink.hex(0xF0BE4C)).frame(width: size * 0.54, height: size * 0.105)
                ForEach(0..<3, id: \.self) { i in
                    RoundedRectangle(cornerRadius: 1).fill(.white.opacity(0.62)).frame(width: size * (i == 2 ? 0.31 : 0.54), height: size * 0.034)
                        .frame(width: size * 0.54, alignment: .leading)
                }
            }
        case .feed:
            LoopMark().stroke(LinearGradient(colors: [Ink.hex(0xF07F9D), Ink.hex(0x9A7BF0)], startPoint: .leading, endPoint: .trailing),
                              style: .init(lineWidth: size * 0.095, lineCap: .round))
                .frame(width: size * 0.60, height: size * 0.29).rotationEffect(.degrees(-24))
        case .audio:
            HStack(spacing: size * 0.034) {
                ForEach(Array([0.13, 0.27, 0.46, 0.2, 0.36, 0.64, 0.4, 0.24, 0.5, 0.28, 0.14].enumerated()), id: \.offset) { i, h in
                    Capsule().fill(i > 2 && i < 8 ? Ink.hex(0xF0555A) : .white.opacity(0.8)).frame(width: size * 0.031, height: size * h)
                }
            }
        }
    }
}

private struct BubbleMark: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path(ellipseIn: CGRect(x: r.minX, y: r.minY, width: r.width, height: r.height * 0.9))
        p.move(to: CGPoint(x: r.minX + r.width * 0.16, y: r.minY + r.height * 0.70))
        p.addQuadCurve(to: CGPoint(x: r.minX + r.width * 0.07, y: r.maxY), control: CGPoint(x: r.minX + r.width * 0.20, y: r.maxY * 0.92))
        p.addQuadCurve(to: CGPoint(x: r.minX + r.width * 0.42, y: r.minY + r.height * 0.86), control: CGPoint(x: r.minX + r.width * 0.30, y: r.maxY))
        return p
    }
}

/// One ribbon that crosses itself.
struct LoopMark: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path()
        for i in 0...96 {
            let t = Double(i) / 96 * 2 * .pi, d = 1 + sin(t) * sin(t)
            let pt = CGPoint(x: r.midX + r.width / 2 * cos(t) / d, y: r.midY + r.height * 1.38 * sin(t) * cos(t) / d)
            if i == 0 { p.move(to: pt) } else { p.addLine(to: pt) }
        }
        return p
    }
}

extension Story.App {
    var accent: Color {
        switch self {
        case .messages: Ink.hex(0x6FA8F5)
        case .photos: Ink.hex(0xE7E4EC)
        case .mail: Ink.hex(0x6DB1F7)
        case .notes: Ink.hex(0xE9B94F)
        case .feed: Ink.hex(0xC9A6F2)
        case .audio: Ink.hex(0xF2686A)
        }
    }
    var page: Color {
        switch self {
        case .messages, .photos, .mail: Ink.hex(0x060608)
        case .notes: Ink.hex(0x12100D)
        case .feed: Ink.hex(0x16101D)
        case .audio: Ink.hex(0x0A0707)
        }
    }
}

// MARK: - Shared pieces

/// Every tap in the phone answers the finger the same quiet way.
struct Press: ButtonStyle {
    var shrink = 1.0
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .opacity(configuration.isPressed ? 0.6 : 1)
            .scaleEffect(configuration.isPressed ? shrink : 1)
            .animation(.easeOut(duration: 0.12), value: configuration.isPressed)
    }
}

private struct WideKey: EnvironmentKey { static let defaultValue = false }
private struct ShortKey: EnvironmentKey { static let defaultValue = false }
extension EnvironmentValues {
    /// The phone is on its side: lists and records sit next to each other.
    var phoneWide: Bool { get { self[WideKey.self] } set { self[WideKey.self] = newValue } }
    /// A small phone: tighten the big things, never the text.
    var phoneShort: Bool { get { self[ShortKey.self] } set { self[ShortKey.self] = newValue } }
}

/// The pin at the top of every record. The same amber pin in all six apps, because it belongs to the player, not to the phone's owner.
struct PinButton: View {
    @ObservedObject var store: CaseStore
    let id: String
    @Environment(\.accessibilityReduceMotion) private var still
    var body: some View {
        let on = store.isPinned(id)
        Button { withAnimation(still ? nil : .spring(duration: 0.3, bounce: 0.45)) { store.togglePin(id) } } label: {
            HStack(spacing: 5) {
                Image(systemName: on ? "pin.fill" : "pin").rotationEffect(.degrees(on ? 0 : 38)).font(.system(size: 17, weight: .medium))
                Text(on ? "Pinned" : "Pin").font(.subheadline.weight(.semibold))
            }
            .foregroundStyle(on ? Ink.amber : Ink.cream)
            .padding(.horizontal, 6)
            .frame(minWidth: 44, minHeight: 44)
            .contentShape(Rectangle())
        }
        .buttonStyle(Press(shrink: 0.92))
        .accessibilityLabel(on ? "Pinned to the board" : "Pin to the board")
        .accessibilityAddTraits(on ? .isSelected : [])
    }
}

/// The bar at the top of an app: a way back on the left, a pin on the right.
struct AppBar<Middle: View>: View {
    @ObservedObject var store: CaseStore
    let app: Story.App
    let back: String
    let record: String?
    let goBack: () -> Void
    @ViewBuilder var middle: Middle
    @Environment(\.phoneWide) private var wide
    var body: some View {
        ZStack {
            middle.padding(.horizontal, 86)
            HStack {
                if !wide || record == nil {
                    Button { store.cue("tap"); goBack() } label: {
                        HStack(spacing: 4) {
                            Image(systemName: "chevron.left").font(.system(size: 19, weight: .semibold))
                            Text(verbatim: back).font(.body).lineLimit(1)
                        }
                        .foregroundStyle(app.accent)
                        .frame(minWidth: 44, minHeight: 44, alignment: .leading)
                        .contentShape(Rectangle())
                    }
                    .buttonStyle(Press())
                    .accessibilityLabel("Back to \(back)")
                }
                Spacer()
                if let record { PinButton(store: store, id: record) }
            }
        }
        .padding(.horizontal, 12)
        .frame(minHeight: 48)
    }
}

/// Unread and pinned, in the smallest space that still reads.
struct Mark: View {
    let unread: Bool, pinned: Bool
    var tint = Ink.hex(0x6FA8F5)
    var body: some View {
        VStack(spacing: 5) {
            if unread { Circle().fill(tint).frame(width: 9, height: 9) }
            if pinned { Image(systemName: "pin.fill").font(.system(size: 11)).foregroundStyle(Ink.amber) }
        }
        .frame(width: 14)
        .accessibilityHidden(true)
    }
}

extension CaseStore {
    /// Whose phone this is.
    var phoneName: String { (story.person(story.owner)?.first ?? "") + "’s phone" }

    /// How a list describes a record to VoiceOver.
    func spoken(_ item: Story.Item, _ lead: String) -> String {
        [lead, item.time, isRead(item.id) ? nil : "unread", isPinned(item.id) ? "pinned" : nil].compactMap { $0 }.joined(separator: ", ")
    }

    /// The line a list or a notification shows under the name.
    func preview(_ item: Story.Item) -> String {
        let text = item.app == .messages ? item.lines?.last?.text ?? item.body : item.body ?? item.lines?.last?.text
        return (text ?? "").replacingOccurrences(of: #"\s+"#, with: " ", options: .regularExpression)
    }

    /// Brings a record up in its own app. This is the one road to a record on the phone.
    func show(_ id: String) {
        guard let item = story.item(id), isAvailable(id) else { return }
        place.board = false
        place.fresh.removeAll { $0 == id }
        place.records[item.app] = id
        place.screen = .app(item.app)
        open(record: id)
    }
}

// MARK: - Writing

/// Sets the story's plain text with care: columns stay columns, speakers and times get a margin of their own,
/// bullets hang, and sound descriptions lean. Not one character is changed.
struct Prose: View {
    let text: String
    var font = Font.body
    var color = Ink.text
    var quiet = Ink.dim
    var accent = Ink.dim
    /// Phrases to light up, as a recording reaches them.
    var lit = [String]()
    var mark = Ink.amber
    var spacing: CGFloat = 14

    private static func cells(_ line: String) -> [String] {
        line.replacingOccurrences(of: #"\s{3,}"#, with: "\u{1}", options: .regularExpression).components(separatedBy: "\u{1}").filter { !$0.isEmpty }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: spacing) {
            ForEach(Array(text.components(separatedBy: "\n\n").enumerated()), id: \.offset) { _, part in
                block(part.components(separatedBy: "\n"))
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    @ViewBuilder private func block(_ lines: [String]) -> some View {
        let rows = lines.map(Self.cells)
        if rows.contains(where: { $0.count > 2 && !($0[1].count > 3) }) {
            ViewThatFits(in: .horizontal) {
                table(rows)
                // Too narrow or too large for columns: one row to a line.
                VStack(alignment: .leading, spacing: 9) {
                    ForEach(Array(rows.enumerated()), id: \.offset) { _, row in line(row.joined(separator: "  ")).font(font.monospacedDigit()) }
                }
            }
        } else {
            VStack(alignment: .leading, spacing: 5) {
                ForEach(Array(rows.enumerated()), id: \.offset) { i, row in
                    if row.count > 1 { labelled(row) }
                    else if lines[i].hasPrefix("• ") {
                        HStack(alignment: .firstTextBaseline, spacing: 9) {
                            Text(verbatim: "•").foregroundStyle(accent)
                            line(String(lines[i].dropFirst(2)))
                        }
                        .font(font)
                    } else { line(lines[i]).font(font) }
                }
            }
        }
    }

    private func table(_ rows: [[String]]) -> some View {
        let most = rows.map(\.count).max() ?? 1
        return Grid(alignment: .leading, horizontalSpacing: 14, verticalSpacing: 8) {
            ForEach(Array(rows.enumerated()), id: \.offset) { _, row in
                GridRow {
                    ForEach(Array(row.enumerated()), id: \.offset) { i, cell in
                        Text(verbatim: cell).foregroundStyle(i == 0 || i == row.count - 1 ? color : quiet)
                            .gridCellColumns(i == row.count - 1 ? most - row.count + 1 : 1)
                    }
                }
                .accessibilityElement(children: .combine)
            }
        }
        .font(font.monospacedDigit())
        .fixedSize(horizontal: true, vertical: true)
    }

    @ViewBuilder private func labelled(_ row: [String]) -> some View {
        let label = row.dropLast().joined(separator: "  "), words = row.last!
        if label.count > 9 {
            VStack(alignment: .leading, spacing: 3) {
                Text(verbatim: label).font(.subheadline.weight(.semibold).monospacedDigit()).foregroundStyle(accent)
                line(words).font(font)
            }
            .accessibilityElement(children: .combine)
        } else {
            HStack(alignment: .firstTextBaseline, spacing: 12) {
                Text(verbatim: label).font(.subheadline.weight(.semibold).monospacedDigit()).foregroundStyle(accent)
                    .frame(minWidth: label.count < 3 ? 18 : 58, alignment: .leading)
                line(words).font(font)
            }
            .accessibilityElement(children: .combine)
        }
    }

    private func line(_ s: String) -> some View {
        var out = AttributedString()
        // Descriptions in brackets are things heard, not said.
        var rest = Substring(s)
        while let open = rest.firstIndex(of: "["), let close = rest[open...].firstIndex(of: "]") {
            out += AttributedString(String(rest[..<open]))
            var heard = AttributedString(String(rest[open...close]))
            heard.foregroundColor = quiet
            heard.font = font.italic()
            out += heard
            rest = rest[rest.index(after: close)...]
        }
        out += AttributedString(String(rest))
        for phrase in lit {
            if let r = out.range(of: phrase) {
                out[r].foregroundColor = Ink.black
                out[r].backgroundColor = mark
            }
        }
        return Text(out).foregroundStyle(color).lineSpacing(3.5).fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
    }
}
