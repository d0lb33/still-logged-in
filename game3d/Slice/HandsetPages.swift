import SwiftUI

/// What is on the two phones. 172 points across: every size here is about what lands on the player's own screen.
/// The system is nobody's: its own icons, its own gestures' names. What moves is drawn from `Shell`, one still picture after another.
struct PhoneFace: View {
    let slice: Slice, set: Handset, kind: HeldScreen.Kind, far: Bool                    // far: in the cradle or low in the hand, so only what can be read from there
    private static let W = Handset.glass.width, H = Handset.glass.height
    private var shell: Shell { self.set.shell(kind) }
    @ObservedObject private var sh: Shell
    init(slice: Slice, set: Handset, kind: HeldScreen.Kind, far: Bool) { self.slice = slice; self.set = set; self.kind = kind; self.far = far; sh = set.shell(kind) }
    var body: some View {
        Group { if far { Glance(slice: slice, set: set, shell: shell, kind: kind) } else { near } }
            .foregroundStyle(Ink.text).offset(x: far || set.wide ? 0 : sin(shell.no * 19) * 5 * shell.no).frame(width: Self.W, height: Self.H).clipped()
            .overlayPreferenceValue(SpotNotes.self) { n in GeometryReader { g in let _ = set.learnt(kind, n.map { .init(id: $0.id, name: $0.name, layer: $0.layer, area: $0.area, on: $0.on, rect: g[$0.bounds], act: $0.act) }); Color.clear } }
            .overlayPreferenceValue(LiveNotes.self) { n in GeometryReader { g in let _ = set.lives(kind, n.filter { far || set.wide || shell.call.at < 1 || $0.layer == "call" }.map { .init(part: $0.part, rect: g[$0.bounds], turned: $0.turned) }); Color.clear } }
            .environment(\.colorScheme, .dark).environment(\.dynamicTypeSize, .large).transaction { $0.animation = nil }
    }
    @ViewBuilder private var near: some View {
        let s = shell
        if set.wide, kind == .maya {
            WideTape(slice: slice, set: set, shell: s).environment(\.glassLayer, "wide").rotationEffect(.degrees(90)).frame(width: Self.W, height: Self.H).background(tapeDark)
        } else {
            ZStack {
                Color.black
                if s.lock.at < 0.98 {
                    if s.front.at < 0.995 { Home(set: set, shell: s, kind: kind).scaleEffect(0.94 + 0.06 * (1 - s.front.at)).overlay(Color.black.opacity(0.35 * s.front.at)).environment(\.glassLayer, "home") }
                    if s.front.at > 0.005 { card }
                }
                if s.lock.at > 0.004 { LockFace(slice: slice, set: set, shell: s, kind: kind).offset(y: -Self.H * (1 - s.lock.at)) }
                if s.sheet.at > 0.004 { Exhibits(slice: slice, set: set, shell: s).environment(\.glassLayer, "sheet") }
                if s.call.at > 0.004 { CallFace(slice: slice, set: set, shell: s, kind: kind).environment(\.glassLayer, "call").offset(y: Self.H * (1 - s.call.at) * (set.ringing ? -1 : 1)) }
                Bar(slice: slice, set: set, shell: s, kind: kind)
                if s.drop.at > 0.004, let b = s.banner { BannerView(shell: s, b: b).offset(y: -80 * (1 - s.drop.at)) }
                if s.layer != "lock", s.layer != "pad", !(s.layer == "call" && set.ringing) { Capsule().fill(.white.opacity(0.62)).frame(width: 56, height: 3.4).position(x: Self.W / 2, y: Self.H - 6.5) }
            }
        }
    }
    /// The app as a card: it grows out of its icon, and hangs on the finger that sends it back there.
    private var card: some View {
        let s = shell, z = s.front.at, ic = Home.place(s.app, kind), w = ic.width + (Self.W - ic.width) * z, h = ic.height + (Self.H - ic.height) * z
        return AppPage(slice: slice, set: set, shell: s, kind: kind).frame(width: Self.W, height: Self.H).scaleEffect(w / Self.W, anchor: .top)
            .frame(width: w, height: h, alignment: .top)
            .overlay { if z < 0.4 { Icon(app: s.app, size: ic.width).scaleEffect(w / ic.width).opacity(1 - z / 0.4) } }
            .clipShape(RoundedRectangle(cornerRadius: z > 0.995 ? 0 : 10 + 12 * z, style: .continuous))
            .position(x: ic.midX + (Self.W / 2 - ic.midX) * z + s.drift.x.at, y: ic.midY + (Self.H / 2 - ic.midY) * z + s.drift.y.at)
    }
}
private let alarm = Color(red: 1, green: 0.42, blue: 0.36), green = Color(red: 0.16, green: 0.58, blue: 0.32), red = Color(red: 0.84, green: 0.18, blue: 0.16), tapeDark = Ink.hex(0x0B090D), page = Ink.hex(0x0C0D11), link = Ink.hex(0x7FB2F2)

// MARK: - The system

private struct Icon: View {
    let app: Shell.App, size: CGFloat
    private static let paint: [Shell.App: (UInt32, UInt32)] = [.phone: (0xF2B35A, 0xC8742B), .messages: (0x55B978, 0x237A52), .recorder: (0x35303B, 0x18151C), .mail: (0x6EA8E8, 0x2C5FAE), .clock: (0x3A3440, 0x1B181F), .calendar: (0xF6EFE2, 0xDCD0BC), .weather: (0x7E9CC4, 0x3E5682),
        .photos: (0xF3ECDF, 0xD9CDB9), .camera: (0x8D8792, 0x4E4954), .maps: (0xBFD3A8, 0x7E9C73), .music: (0xD86A7C, 0x8E3152), .notes: (0xF5DC93, 0xDFAE4B), .sums: (0x55505C, 0x2A2630), .web: (0x59B5B8, 0x23697A), .settings: (0x9A8F86, 0x5C534D)]
    var body: some View {
        let c = Self.paint[app]!, u = size / 44
        ZStack {
            LinearGradient(colors: [Ink.hex(c.0), Ink.hex(c.1)], startPoint: .top, endPoint: .bottom)
            glyph.frame(width: 44, height: 44).scaleEffect(u)
        }
        .frame(width: size, height: size).clipShape(RoundedRectangle(cornerRadius: size * 0.27, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: size * 0.27, style: .continuous).strokeBorder(LinearGradient(colors: [.white.opacity(0.42), .white.opacity(0.05)], startPoint: .top, endPoint: .bottom), lineWidth: 0.7))
    }
    private func line(_ p: [(CGFloat, CGFloat)]) -> Path { Path { q in q.move(to: CGPoint(x: p[0].0, y: p[0].1)); for k in p.dropFirst() { q.addLine(to: CGPoint(x: k.0, y: k.1)) } } }
    @ViewBuilder private var glyph: some View {
        let dark = Ink.hex(0x221E26)
        switch app {
        case .phone: // an old receiver, lying across
            Path { p in p.addArc(center: CGPoint(x: 22, y: 30), radius: 14, startAngle: .degrees(205), endAngle: .degrees(335), clockwise: false) }.stroke(.white, style: .init(lineWidth: 5.4, lineCap: .butt)).overlay { ForEach([-1.0, 1.0], id: \.self) { k in RoundedRectangle(cornerRadius: 2.6).fill(.white).frame(width: 10, height: 8).rotationEffect(.degrees(k * 14)).offset(x: k * 12.4, y: 5.6) } }.offset(y: -1)
        case .messages: ZStack { RoundedRectangle(cornerRadius: 7).fill(.white.opacity(0.55)).frame(width: 21, height: 14).offset(x: 5, y: 6); RoundedRectangle(cornerRadius: 7).fill(.white).frame(width: 23, height: 15).offset(x: -4, y: -4); HStack(spacing: 2.6) { ForEach(0..<3, id: \.self) { _ in Circle().fill(Ink.hex(0x237A52)).frame(width: 2.8, height: 2.8) } }.offset(x: -4, y: -4) }
        case .recorder: HStack(spacing: 2) { ForEach(Array([6.0, 12, 21, 9, 16, 28, 17, 10, 6].enumerated()), id: \.offset) { i, h in Capsule().fill(i > 2 && i < 7 ? Ink.hex(0xF0605C) : .white.opacity(0.88)).frame(width: 2, height: h) } }
        case .mail: ZStack { RoundedRectangle(cornerRadius: 3.4).fill(.white).frame(width: 27, height: 19); line([(10, 15), (22, 24), (34, 15)]).stroke(Ink.hex(0x2C5FAE), style: .init(lineWidth: 1.8, lineCap: .round, lineJoin: .round)) }
        case .clock: ZStack { Circle().fill(Ink.hex(0xF1E8D6)).frame(width: 31, height: 31); line([(22, 22), (17, 14.5)]).stroke(dark, style: .init(lineWidth: 2.4, lineCap: .round)); line([(22, 22), (32, 17.6)]).stroke(dark, style: .init(lineWidth: 1.8, lineCap: .round)); Circle().fill(Ink.hex(0xD9643A)).frame(width: 3.6, height: 3.6) }
        case .calendar: VStack(spacing: 0) { Ink.hex(0xC9503E).frame(height: 11); Text("2").font(.system(size: 24, weight: .semibold, design: .rounded)).foregroundStyle(dark).frame(maxHeight: .infinity) }
        case .weather: ZStack { Circle().fill(Ink.hex(0xF6E3A6)).frame(width: 14, height: 14).offset(x: 7, y: -9); Capsule().fill(.white).frame(width: 28, height: 11).offset(y: 1); Circle().fill(.white).frame(width: 15, height: 15).offset(x: -3, y: -4); ForEach(0..<3, id: \.self) { i in Capsule().fill(.white.opacity(0.9)).frame(width: 1.9, height: 6).rotationEffect(.degrees(18)).offset(x: CGFloat(i) * 8 - 8, y: 13) } }
        case .photos: ZStack { RoundedRectangle(cornerRadius: 3).fill(Ink.hex(0x7FA9C9)).frame(width: 29, height: 23); Circle().fill(Ink.hex(0xF5CE6C)).frame(width: 6.5, height: 6.5).offset(x: 7, y: -5); Path { p in p.move(to: CGPoint(x: 7.6, y: 33.4)); p.addLine(to: CGPoint(x: 17, y: 20)); p.addLine(to: CGPoint(x: 24, y: 28)); p.addLine(to: CGPoint(x: 28, y: 24)); p.addLine(to: CGPoint(x: 36.4, y: 33.4)); p.closeSubpath() }.fill(Ink.hex(0x3E6A58)) }
        case .camera: ZStack { RoundedRectangle(cornerRadius: 4.6).fill(dark).frame(width: 30, height: 21).offset(y: 2); RoundedRectangle(cornerRadius: 1.6).fill(dark).frame(width: 11, height: 5).offset(y: -10); Circle().stroke(Ink.hex(0xE9E2D8), lineWidth: 2).frame(width: 12.5, height: 12.5).offset(y: 2); Circle().fill(Ink.hex(0x6F8FB8)).frame(width: 5.6, height: 5.6).offset(y: 2) }
        case .maps: ZStack { line([(-2, 34), (16, 25), (24, 32), (48, 17)]).stroke(.white, lineWidth: 5); line([(13, -2), (17, 25), (10, 48)]).stroke(Ink.hex(0xF3D27A), lineWidth: 3.6); Circle().fill(Ink.hex(0xC9503E)).frame(width: 12, height: 12).offset(x: 7, y: -8); Circle().fill(.white).frame(width: 4.4, height: 4.4).offset(x: 7, y: -8) }
        case .music: ZStack { Circle().fill(dark).frame(width: 30, height: 30); Circle().stroke(.white.opacity(0.25), lineWidth: 0.8).frame(width: 22, height: 22); Circle().fill(Ink.hex(0xF3E6D2)).frame(width: 11, height: 11); Circle().fill(dark).frame(width: 2.6, height: 2.6) }
        case .notes: VStack(alignment: .leading, spacing: 4.4) { ForEach([24.0, 24, 14], id: \.self) { w in Capsule().fill(Ink.hex(0x6E4E17)).frame(width: w, height: 2.4) } }
        case .sums: VStack(spacing: 4) { ForEach(0..<3, id: \.self) { y in HStack(spacing: 4) { ForEach(0..<3, id: \.self) { x in RoundedRectangle(cornerRadius: 1.8).fill(x == 2 ? Ink.hex(0xE9A24A) : .white.opacity(0.85)).frame(width: 6.8, height: 6.8) } } } }
        case .web: ZStack { Circle().stroke(.white, lineWidth: 1.9).frame(width: 27, height: 27); Ellipse().stroke(.white, lineWidth: 1.7).frame(width: 12, height: 27); Rectangle().fill(.white).frame(width: 27, height: 1.7) }
        case .settings: VStack(spacing: 5.4) { ForEach([6.0, -5, 3], id: \.self) { x in Capsule().fill(.white.opacity(0.9)).frame(width: 26, height: 2.2).overlay { Circle().fill(.white).frame(width: 7, height: 7).offset(x: x) } } }
        }
    }
}
/// Time, signal and battery beside the little camera. What goes on elsewhere on the phone sits round the time, and leads back there.
private struct Bar: View {
    let slice: Slice, set: Handset
    @ObservedObject var shell: Shell
    let kind: HeldScreen.Kind
    var body: some View {
        let low = set.charge(kind) <= 10, talking = slice.line != .idle && kind == .jules && shell.aside, playing = kind == .maya && slice.playing && shell.layer != "deep recorder" && !set.ringing
        HStack(spacing: 4) {
            if talking || playing {
                Key(shell, "pill", talking ? "Back to the call" : "Back to the recording") { if talking { shell.hide(false) } else { shell.open(.recorder, deep: true) } } _: {
                    HStack(spacing: 3) { Image(systemName: talking ? "phone.fill" : "waveform").font(.system(size: 9, weight: .bold)); Text(set.time(kind)).font(.system(size: 12, weight: .semibold)) }.foregroundStyle(.white).padding(.horizontal, 7).frame(height: 19).background(talking ? green : Ink.hex(0xB9473F), in: Capsule())
                }.padding(.leading, -5)
            } else { Text(set.time(kind)).font(.system(size: 12.5, weight: .semibold)) }
            Spacer()
            HStack(alignment: .bottom, spacing: 1.3) { ForEach(0..<4, id: \.self) { i in RoundedRectangle(cornerRadius: 0.8).fill(.white.opacity(i < 3 ? 1 : 0.35)).frame(width: 2.4, height: 3.2 + CGFloat(i) * 1.9) } }
            Text("\(set.charge(kind))%").font(.system(size: 11.5, weight: .semibold)).foregroundStyle(low ? alarm : Ink.text)
            ZStack(alignment: .leading) { RoundedRectangle(cornerRadius: 2.4).stroke(low ? alarm : .white.opacity(0.75), lineWidth: 1).frame(width: 17, height: 9); RoundedRectangle(cornerRadius: 1.3).fill(low ? alarm : .white).frame(width: max(1.4, 14 * CGFloat(set.charge(kind)) / 100), height: 6).padding(.leading, 1.5) }
        }
        .padding(.leading, 16).padding(.trailing, 13).frame(height: 38).frame(maxHeight: .infinity, alignment: .top)
    }
}
private struct BannerView: View {
    @ObservedObject var shell: Shell
    let b: Shell.Banner
    var body: some View {
        Key(shell, "banner", b.title + ", " + b.text) { shell.unnotify(); b.go?() } _: {
            HStack(spacing: 7) {
                Icon(app: b.app, size: 25)
                VStack(alignment: .leading, spacing: 0) { Text(b.title).font(.system(size: 13, weight: .semibold)); Text(b.text).font(.system(size: 12)).foregroundStyle(Ink.soft).lineLimit(2) }
                Spacer(minLength: 0)
            }
            .padding(.horizontal, 9).padding(.vertical, 8).background(Ink.hex(0x2A2730), in: RoundedRectangle(cornerRadius: 16, style: .continuous)).overlay(RoundedRectangle(cornerRadius: 16, style: .continuous).strokeBorder(.white.opacity(0.12), lineWidth: 0.7))
        }
        .padding(.horizontal, 6).padding(.top, 33).frame(maxHeight: .infinity, alignment: .top)
    }
}
private struct Home: View {
    let set: Handset
    @ObservedObject var shell: Shell
    let kind: HeldScreen.Kind
    static func apps(_ k: HeldScreen.Kind) -> [Shell.App] { (k == .maya ? [.mail, .calendar, .clock] : [.calendar, .clock, .mail]) + [.photos, .camera, .weather, .maps, .music, .notes, .sums, .settings] }
    static func dock(_ k: HeldScreen.Kind) -> [Shell.App] { [.phone, .messages, k == .maya ? .recorder : .web] }
    static let side: CGFloat = 36
    /// Where an icon lies, for the way out of it and back.
    static func place(_ a: Shell.App, _ k: HeldScreen.Kind) -> CGRect {
        if let i = dock(k).firstIndex(of: a) { return CGRect(x: 86 - 18 + CGFloat(i - 1) * 50, y: 312, width: side, height: side) }
        let i = apps(k).firstIndex(of: a) ?? 0; return CGRect(x: 86 - 18 + CGFloat(i % 3 - 1) * 52, y: 82 + CGFloat(i / 3) * 55, width: side, height: side)
    }
    var body: some View {
        ZStack(alignment: .topLeading) {
            KeptLayer(key: KeptParts.home.key(kind, set), pieces: 6) { now in ZStack(alignment: .topLeading) {
            Fill(name: Wall.name(kind), side: 40).frame(width: Handset.glass.width, height: Handset.glass.height).scaleEffect(1.12).clipped().overlay(LinearGradient(colors: [.black.opacity(0.42), .black.opacity(0.10), .black.opacity(0.16)], startPoint: .top, endPoint: .bottom)) .piece(0, of: now)       // the lock screen's picture, out of focus
            HStack(alignment: .firstTextBaseline, spacing: 5) { Text("Friday").foregroundStyle(Ink.hex(0xFFD08A)); Text("October 2") }.font(.system(size: 17, weight: .semibold, design: .rounded)).shadow(color: .black.opacity(0.5), radius: 2).padding(.top, 50).frame(width: 172).piece(0, of: now)
            RoundedRectangle(cornerRadius: 22, style: .continuous).fill(.white.opacity(0.22)).frame(width: 158, height: 52).position(x: 86, y: 330).piece(0, of: now)
            ForEach(Array((Self.apps(kind) + Self.dock(kind)).enumerated()), id: \.element) { i, a in
                let r = Self.place(a, kind), n = set.waiting(a, kind), dock = Self.dock(kind).contains(a)
                    VStack(spacing: 2) {
                        Icon(app: a, size: Self.side).overlay(alignment: .topTrailing) { if n > 0 { Text("\(n)").font(.system(size: 11, weight: .bold)).padding(.horizontal, 4.5).frame(minWidth: 16.5, minHeight: 16.5).background(red, in: Capsule()).offset(x: 6, y: -5) } }
                        if !dock { Text(a.name).font(.system(size: 10, weight: .semibold)).lineLimit(1).minimumScaleFactor(0.8).frame(width: 52).shadow(color: .black.opacity(0.75), radius: 1.6) }
                    }
                    .frame(width: 52, height: dock ? 48 : 53, alignment: dock ? .center : .top)
                .position(x: r.midX, y: dock ? r.midY : r.minY + 26.5).piece(1 + i / 3, of: now)
            } } }
            ForEach(Self.apps(kind) + Self.dock(kind), id: \.self) { a in
                let r = Self.place(a, kind), n = set.waiting(a, kind), dock = Self.dock(kind).contains(a)
                Key(shell, "app " + a.rawValue, a.name + (n > 0 ? ", \(n)" : "")) { shell.open(a) } _: { Color.clear.frame(width: 52, height: dock ? 48 : 53) }
                .position(x: r.midX, y: dock ? r.midY : r.minY + 26.5)
            }
        }
    }
}
private struct Wall: View {
    let kind: HeldScreen.Kind, dim: Double
    static func name(_ k: HeldScreen.Kind) -> String { k == .maya ? "birthday" : "park" }
    var body: some View { KeptLayer(key: KeptParts.wall.key(kind, nil)) { _ in Fill(name: Self.name(kind), side: 900, focus: kind == .maya ? .center : UnitPoint(x: 0.42, y: 0.4)).frame(width: Handset.glass.width, height: Handset.glass.height).clipped().overlay(LinearGradient(stops: [.init(color: .black.opacity(0.5), location: 0), .init(color: .clear, location: 0.3)], startPoint: .top, endPoint: .bottom)) }.overlay(Color.black.opacity(dim)) }
}

/// The parts of the pages that are drawn once and kept: KeptLayer.swift.
@MainActor enum KeptParts {
    case wall, text, home
    static let lock: [KeptParts] = [.wall, .text]
    func key(_ k: HeldScreen.Kind, _ set: Handset?) -> String {
        switch self {
        case .wall: return "wall \(k)"
        case .text: return "lock \(k) \(set?.time(k) ?? "") \(set?.missed ?? 0)"
        case .home: return "home \(k) \((Home.apps(k) + Home.dock(k)).map { set?.waiting($0, k) ?? 0 })"
        }
    }
    func missing(_ k: HeldScreen.Kind, _ set: Handset, _ scale: CGFloat) -> Bool { !Kept.has(key(k, set), scale) }
    /// Laying the page out paints the next piece of the part.
    func draw(_ k: HeldScreen.Kind, _ set: Handset, _ slice: Slice, _ shell: Shell, _ scale: CGFloat) {
        Kept.scale = scale; Kept.stepping = true; defer { Kept.stepping = false }
        let v: AnyView
        switch self { case .wall: v = AnyView(Wall(kind: k, dim: 0)); case .text: v = AnyView(LockFace(slice: slice, set: set, shell: shell, kind: k)); case .home: v = AnyView(Home(set: set, shell: shell, kind: k)) }
        let p = ImageRenderer(content: v); p.proposedSize = .init(Handset.glass); p.render(rasterizationScale: scale) { _, _ in }
        if missing(k, set, scale), !Kept.has(begun: key(k, set), scale) { Kept.skip(key(k, set), scale) }          // the page does not show it now: not asked for again
    }
}

// MARK: - Locked

private struct LockFace: View {
    let slice: Slice, set: Handset
    @ObservedObject var shell: Shell
    let kind: HeldScreen.Kind
    var body: some View {
        let p = shell.pad.at
        ZStack {
            Wall(kind: kind, dim: 0.14 + 0.54 * p)
            if p < 0.98 {
                KeptLayer(key: KeptParts.text.key(kind, set), pieces: 4) { now in VStack(spacing: 6) {
                    Text("Friday, October 2").font(.system(size: 13, weight: .medium)).padding(.top, 48).piece(0, of: now)
                    Text(set.time(kind)).font(.system(size: 55, weight: .semibold, design: .rounded)).padding(.top, -6).piece(0, of: now)
                    Spacer()
                    if kind == .maya { notice("Jules 🐦", "\(set.missed) missed calls", "now").piece(1, of: now); notice("Missed call", "No name", "11:00 PM").piece(2, of: now) }
                    VStack(spacing: 5) { Text("Swipe up to unlock").font(.system(size: 12.5, weight: .medium)).foregroundStyle(.white.opacity(0.92)); Capsule().fill(.white.opacity(0.8)).frame(width: 56, height: 3.4) }.padding(.top, 6).padding(.bottom, 5).piece(3, of: now)
                }
                .shadow(color: .black.opacity(0.35), radius: 2).padding(.horizontal, 5) }.opacity(1 - p).offset(y: -26 * p)
            }
            // A tap anywhere does it too.
            Key(shell, "unlock", "Unlock") { shell.opened() } _: { Color.clear.contentShape(Rectangle()) }.environment(\.glassLayer, "lock")
            if p > 0.02 { pad.opacity(p).offset(y: 30 * (1 - p)).environment(\.glassLayer, "pad") }
        }
    }
    private func notice(_ a: String, _ b: String, _ c: String) -> some View {
        HStack(spacing: 7) {          // "Missed call" and "11:00 PM" beside each other just fit: wider, and it would push the whole page out over the glass
            Icon(app: .phone, size: 22)
            VStack(alignment: .leading, spacing: 0) { HStack(spacing: 0) { Text(a).font(.system(size: 12.5, weight: .semibold)).lineLimit(1).minimumScaleFactor(0.85); Spacer(minLength: 4); Text(c).font(.system(size: 10.5)).fixedSize().opacity(0.85) }; Text(b).font(.system(size: 12.5)) }
        }
        .padding(.horizontal, 7).padding(.vertical, 7).background(Ink.hex(0x382E33, 0.88), in: RoundedRectangle(cornerRadius: 15, style: .continuous))
    }
    private var pad: some View {
        VStack(spacing: 8) {
            Text(slice.knowing || slice.tries <= set.sour ? "Enter passcode" : "Wrong passcode").font(.system(size: 15.5, weight: .medium)).padding(.top, 52)
            HStack(spacing: 15) { ForEach(0..<4, id: \.self) { i in Circle().fill(i < slice.digits.count ? .white : .clear).overlay(Circle().stroke(.white, lineWidth: 1.4)).frame(width: 11, height: 11) } }.offset(x: set.shiver).padding(.bottom, 7)
            ForEach([["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["", "0", "⌫"]], id: \.self) { r in
                HStack(spacing: 5) { ForEach(r, id: \.self) { d in
                    if d.isEmpty { Color.clear.frame(width: 50, height: 48) }
                    else { Key(shell, "key " + d, d == "⌫" ? "Delete" : d, on: !slice.knowing) { d == "⌫" ? slice.rub() : slice.press(d) } _: { Text(d).font(.system(size: 25)).frame(width: 50, height: 48).background(.white.opacity(d == "⌫" ? 0 : 0.2), in: Circle()).contentShape(Circle()) } }
                } }
            }
            .padding(.top, -3)
            if slice.canGiveUp { Key(shell, "birthday", "Enter my birthday") { slice.enterBirthday() } _: { Text("Enter my birthday").font(.system(size: 14, weight: .semibold)).foregroundStyle(Ink.amber).frame(maxWidth: .infinity).frame(height: 40) }.padding(.horizontal, 8).padding(.top, -4) }
            Spacer(minLength: 0)
        }
        .frame(width: Handset.glass.width)
    }
}
/// What can be read from the dash, or from a hand that hangs low.
private struct Glance: View {
    let slice: Slice, set: Handset
    @ObservedObject var shell: Shell
    let kind: HeldScreen.Kind
    var body: some View {
        ZStack {
            Wall(kind: kind, dim: slice.line == .idle ? 0.35 : 0.8)
            if slice.line != .idle, kind == .jules {
                VStack(spacing: 2) {
                    Fill(name: "maya", side: 300).frame(width: 92, height: 92).clipShape(Circle())
                    Text("Maya").font(.system(size: 40, weight: .semibold))
                    CallFace.says(slice, 20, Ink.text)
                    Spacer()
                    Image(systemName: "phone.down.fill").font(.system(size: 38)).foregroundStyle(.white).frame(width: 96, height: 96).background(red, in: Circle()).opacity(slice.line == .declined ? 0 : 1)
                }
                .padding(.top, 40).padding(.bottom, 40)
            } else {
                VStack(spacing: 0) {
                    Text(set.time(kind)).font(.system(size: 60, weight: .semibold, design: .rounded)).shadow(color: .black.opacity(0.5), radius: 3).padding(.top, 62)
                    Spacer()
                    let n = set.waiting(.phone, kind) + set.waiting(.messages, kind)
                    if n > 0 { HStack(spacing: 10) { Icon(app: .phone, size: 46); Text("\(n)").font(.system(size: 34, weight: .bold)) }.padding(.horizontal, 16).padding(.vertical, 9).background(.black.opacity(0.45), in: Capsule()).padding(.bottom, 44) }
                }
            }
        }
    }
}

// MARK: - A call

private struct CallFace: View {
    let slice: Slice, set: Handset
    @ObservedObject var shell: Shell
    let kind: HeldScreen.Kind
    static func state(_ s: Slice) -> String { s.line == .declined ? "Call declined" : s.subtitle?.on == "voicemail" ? "Voicemail" : "calling..." }
    @ViewBuilder static func says(_ s: Slice, _ size: CGFloat, _ quiet: Color) -> some View { let t = Text(state(s)).font(.system(size: size, weight: .medium)); if s.line == .calling, s.subtitle?.on != "voicemail" { t.hidden().overlay { Live(.calling(size), s) } } else { t.foregroundStyle(s.line == .declined ? alarm : quiet) } }
    var body: some View {
        let ringing = kind == .maya, face = ringing ? "sam" : "maya"
        ZStack {
            Fill(name: face, side: 300).frame(width: Handset.glass.width, height: Handset.glass.height).clipped().scaleEffect(1.25).overlay(Ink.hex(ringing ? 0x141A25 : 0x10151F, 0.90))
            VStack(spacing: 4) {
                ZStack {
                    if !(ringing ? slice.picked : slice.line == .declined), !set.still { Live(.rings, slice).frame(width: 132, height: 132) }
                    Fill(name: face, side: 300).frame(width: 84, height: 84).clipShape(Circle())
                }.frame(height: 96)
                Text(ringing ? "Sam" : "Maya").font(.system(size: 27, weight: .semibold))
                Group { if ringing { Text(slice.picked ? "connected" : "is calling").font(.system(size: 15, weight: .medium)).foregroundStyle(Ink.soft) } else { Self.says(slice, 15, Ink.soft) } }.frame(width: 120)
                Spacer()
                if ringing {
                    if !slice.picked { Key(shell, "answer", "Answer") { set.answer() } _: { Label("Answer", systemImage: "phone.fill").font(.system(size: 18, weight: .semibold)).foregroundStyle(.white).frame(maxWidth: .infinity).frame(height: 58).background(green, in: Capsule()) }.padding(.horizontal, 14) }
                } else {
                    HStack(alignment: .top, spacing: 18) {
                        round("lower", set.atWheel ? "To the dash" : "Lower it", set.atWheel ? "steeringwheel" : "arrow.down", .white.opacity(0.18)) { set.lower() }
                        round("hang", "Hang up", "phone.down.fill", red) { slice.hangUp() }
                    }.opacity(slice.line == .declined ? 0 : 1)
                }
            }
            .padding(.top, 50).padding(.bottom, 34)
        }
    }
    private func round(_ id: String, _ name: String, _ icon: String, _ c: Color, _ go: @escaping () -> Void) -> some View {
        Key(shell, id, name, on: slice.line != .declined, go) { VStack(spacing: 5) { Image(systemName: icon).font(.system(size: 21, weight: .medium)).foregroundStyle(.white).frame(width: 58, height: 58).background(c, in: Circle()); Text(name).font(.system(size: 11.5, weight: .medium)).fixedSize() }.frame(width: 62) }
    }
}

// MARK: - The apps

private struct AppPage: View {
    let slice: Slice, set: Handset
    @ObservedObject var shell: Shell
    let kind: HeldScreen.Kind
    private let W = Handset.glass.width
    var body: some View {
        let d = shell.depth(shell.app).at
        ZStack {
            shell.app == .recorder ? tapeDark : page
            if d < 0.996 { list.environment(\.glassLayer, "list " + shell.app.rawValue).offset(x: -W * 0.3 * d).overlay(Color.black.opacity(0.35 * d)) }
            if d > 0.004 { deep.environment(\.glassLayer, "deep " + shell.app.rawValue).background(shell.app == .recorder ? tapeDark : page).offset(x: W * (1 - d)) }
        }
    }
    @ViewBuilder private var list: some View {
        switch shell.app {
        case .phone: PhoneApp(slice: slice, set: set, shell: shell, kind: kind)
        case .messages: Chats(set: set, shell: shell, kind: kind)
        case .recorder: Recordings(slice: slice, set: set, shell: shell)
        case .mail: if kind == .maya { Inbox(set: set, shell: shell) } else { Plain(set: set, shell: shell, kind: kind) }
        case .clock: ClockPage(set: set, shell: shell, kind: kind)
        default: Plain(set: set, shell: shell, kind: kind)
        }
    }
    @ViewBuilder private var deep: some View {
        switch shell.app {
        case .messages: Chat(set: set, shell: shell, kind: kind)
        case .recorder: Tape(slice: slice, set: set, shell: shell)
        case .mail: Letter(shell: shell)
        default: Color.clear
        }
    }
}
/// The head of a page: its name, or a way back.
private struct Head<R: View>: View {
    let name: String, back: Bool, right: R
    @ObservedObject var shell: Shell
    init(_ s: Shell, _ n: String, back b: Bool = false, @ViewBuilder _ r: () -> R) { shell = s; name = n; back = b; right = r() }
    var body: some View {
        HStack(spacing: 0) {
            if back { Key(shell, "back", "Back") { shell.go(false) } _: { Image(systemName: "chevron.left").font(.system(size: 16, weight: .semibold)).foregroundStyle(Ink.amber).frame(width: 34, height: 40) } }
            Text(name).font(.system(size: back ? 15 : 20, weight: back ? .semibold : .bold)).lineLimit(1).padding(.leading, back ? 0 : 13)
            Spacer(minLength: 0); right
        }
        .frame(height: 38).padding(.top, 34)
    }
}
extension Head where R == EmptyView { init(_ s: Shell, _ n: String, back b: Bool = false) { self.init(s, n, back: b) { EmptyView() } } }
private struct Line: View { var body: some View { Rectangle().fill(Ink.rule).frame(height: 0.7).padding(.leading, 13) } }

private struct PhoneApp: View {
    let slice: Slice, set: Handset
    @ObservedObject var shell: Shell
    let kind: HeldScreen.Kind
    var body: some View {
        VStack(spacing: 0) {
            Head(shell, shell.tab == "recents" ? "Recents" : shell.tab == "people" ? "Contacts" : "Voicemail")
            Scroller(shell, "phone " + shell.tab) { VStack(spacing: 0) { switch shell.tab { case "recents": recents; case "people": people; default: voicemail } } }
            if kind == .jules, shell.tab != "voicemail" { Key(shell, "call", "Call Maya", on: slice.canCall) { set.callMaya() } _: { Label("Call Maya", systemImage: "phone.fill").font(.system(size: 15.5, weight: .semibold)).foregroundStyle(.white).frame(maxWidth: .infinity).frame(height: 44).background(green, in: Capsule()) }.padding(.horizontal, 11).padding(.vertical, 5) }
            HStack(spacing: 0) { tab("recents", "Recents", "clock.fill"); tab("people", "Contacts", "person.fill"); tab("voicemail", "Voicemail", "recordingtape") }.overlay(alignment: .top) { Rectangle().fill(Ink.rule).frame(height: 0.7) }.padding(.bottom, 13)
        }
    }
    private func tab(_ id: String, _ name: String, _ icon: String) -> some View {
        Key(shell, "tab " + id, name) { shell.tab = id; shell.changed() } _: { VStack(spacing: 2) { Image(systemName: icon).font(.system(size: 14, weight: .medium)).frame(height: 16); Text(name).font(.system(size: 10.5, weight: .medium)).fixedSize() }.foregroundStyle(shell.tab == id ? Ink.amber : Ink.dim).frame(maxWidth: .infinity).frame(height: 42) }
    }
    private func call(_ who: String) { if kind == .jules, who == "Maya" { set.callMaya() } else { set.refuse() } }
    @ViewBuilder private var recents: some View {
        if kind == .jules {
            row("maya now", "Maya", slice.s.declined ? "Call declined" : "Outgoing", slice.s.rang ? (slice.s.beat == .car ? "now" : "11:09 PM") : "11:05 PM") { call("Maya") }
            row("maya", "Maya", "Outgoing", "11:02 PM") { call("Maya") }
            // Calls and messages stand in one list, the last first.
            row("pruitt", "Officer Pruitt", "I’m so sorry for your loss. Call me on this number at any hour.", "10:36 PM", icon: "message.fill") { shell.thread = "pruitt"; shell.open(.messages, deep: true) }
            row("mom", "Mom", "Missed call", "10:22 PM", red: true) { set.refuse() }
        } else {
            if slice.s.beat != .booth || set.ringing { row("sam", "Sam", "Incoming", set.samRang) { call("Sam") } }
            row("jules", "Jules 🐦", "\(set.missed) missed calls", "11:09 PM", red: true) { call("Jules") }
            row("nobody", "No name", "Missed call", "11:00 PM", red: true) { call("") }
        }
    }
    @ViewBuilder private var people: some View {
        ForEach(kind == .jules ? [("Maya", "maya"), ("Mom", ""), ("Officer Pruitt", "")] : [("Jules 🐦", ""), ("Sam", "sam")], id: \.0) { n, f in
            Key(shell, "person " + n, n) { call(n) } _: { HStack(spacing: 9) { Head2(face: f, name: n); Text(n).font(.system(size: 14.5, weight: .semibold)).lineLimit(1); Spacer(minLength: 0); Image(systemName: "phone.fill").font(.system(size: 13)).foregroundStyle(Ink.amber) }.padding(.horizontal, 12).frame(height: 48).overlay(alignment: .bottom) { Line() } }
        }
    }
    @ViewBuilder private var voicemail: some View {
        if kind == .maya { Key(shell, "greeting", "Her greeting", on: !set.speaking) { set.greeting() } _: { HStack(spacing: 9) { Image(systemName: set.speaking ? "speaker.wave.2.fill" : "play.fill").font(.system(size: 15)).foregroundStyle(Ink.amber).frame(width: 30); VStack(alignment: .leading, spacing: 1) { Text("Greeting").font(.system(size: 14.5, weight: .semibold)); Text("“Shh.”").font(.system(size: 12.5)).foregroundStyle(Ink.soft) }; Spacer() }.padding(.horizontal, 11).frame(height: 52).overlay(alignment: .bottom) { Line() } } }
        Text("No messages").font(.system(size: 13)).foregroundStyle(Ink.dim).frame(maxWidth: .infinity).padding(.top, 26)
    }
    private func row(_ id: String, _ who: String, _ what: String, _ when: String, red: Bool = false, icon: String = "", _ go: @escaping () -> Void) -> some View {
        Key(shell, "row " + id, "\(who), \(what), \(when)", go) {
            VStack(alignment: .leading, spacing: 1) {
                HStack(alignment: .firstTextBaseline) { Text(who).font(.system(size: 14.5, weight: .semibold)).foregroundStyle(red ? alarm : Ink.text).lineLimit(1).minimumScaleFactor(0.85); Spacer(minLength: 2); Text(when).font(.system(size: 11.5)).foregroundStyle(Ink.dim).fixedSize() }
                HStack(alignment: .firstTextBaseline, spacing: 4) { if !icon.isEmpty { Image(systemName: icon).font(.system(size: 9)).foregroundStyle(Ink.dim) }; Text(what).font(.system(size: 12.5)).foregroundStyle(Ink.soft).fixedSize(horizontal: false, vertical: true) }
            }
            .padding(.horizontal, 13).padding(.vertical, 5).frame(maxWidth: .infinity, alignment: .leading).overlay(alignment: .bottom) { Line() }
        }
    }
}
private struct Head2: View {
    let face: String, name: String; var size: CGFloat = 32
    var body: some View { Group { if face.isEmpty { Ink.hex(name.hasPrefix("Jules") ? 0x3F5560 : name == "Mom" ? 0x6A5747 : 0x4A4A5C).overlay(Text(String(name.prefix(1))).font(.system(size: size * 0.44, weight: .semibold, design: .rounded))) } else { Fill(name: face, side: 240) } }.frame(width: size, height: size).clipShape(Circle()) }
}

struct ChatText { var id: String, name: String, face: String, unread: Int, lines: [(mine: Bool, text: String, time: String?)] }
enum Chatter {
    private static let sisters: [(Bool, String, String?)] = [(false, "i’m sorry i can’t go in that building. i tried. got to the glass and saw the pictures from the fire", "5:28 PM"), (true, "i saw you. go put the soup on. i’ll come home to you", nil), (false, "i watched the end. did the whole town just hear your stupid little snort", "9:19 PM"), (false, "maya?", "9:20 PM")]
    /// Word for word what the story has. On Jules's phone the talk with Maya is the same one, seen from the other side.
    static func all(_ k: HeldScreen.Kind) -> [ChatText] {
        k == .maya ? [
            .init(id: "jules", name: "Jules 🐦", face: "", unread: 0, lines: sisters.map { ($0.0, $0.1, $0.2) }),
            .init(id: "sam", name: "Sam", face: "sam", unread: 0, lines: [(false, "Want me to check your balcony door? It still sticks.", "5:41 PM"), (true, "it’s fine. i’ve developed one hell of a left shoulder", nil), (true, "harbor sent me the release. you sold them the memorial audio?", nil), (false, "I mixed it. Half that money was coming to you.", nil), (true, "you signed my name. you even put the little star on the y", nil), (false, "Six weeks behind on rent, May. I’ll send it back.", nil), (true, "i’m still telling them who signed. i’m not losing the new job over this", "8:33 PM"), (false, "That photo of us kissing is still on the lobby wall. We split up in June. Can I take it down?", "8:47 PM")]),
        ] : [
            .init(id: "pruitt", name: "Officer Pruitt", face: "", unread: 0, lines: [(false, "I’m so sorry for your loss. Call me on this number at any hour.", "10:36 PM")]),
            .init(id: "maya", name: "Maya", face: "maya", unread: 0, lines: sisters.map { (!$0.0, $0.1, $0.2) }),
        ]
    }
    static let show = ("Run of show", "Sam Bell", "Fri, 4:22 PM", ["9:17  White leader. Ruth takes the stage. Maya calls lights from upstairs. Kit brings them up.", "Black for the upstairs mic. Red for Maya’s backup if the line dies. Same two buttons on Kit’s light board, at my sound desk and under Ruth’s lectern. First press locks the other two out."])
}
private struct Chats: View {
    let set: Handset
    @ObservedObject var shell: Shell
    let kind: HeldScreen.Kind
    var body: some View {
        VStack(spacing: 0) {
            Head(shell, "Messages")
            Scroller(shell, "chats") { VStack(spacing: 0) { ForEach(Chatter.all(kind), id: \.id) { c in
                let new = c.unread > 0 && !set.read.contains(c.id)
                Key(shell, "chat " + c.id, c.name + ", " + (c.lines.last?.text ?? "")) { shell.thread = c.id; shell.scroll("chat " + c.id, to: 0); set.read.insert(c.id); shell.go(true) } _: {
                    HStack(alignment: .top, spacing: 8) {
                        Head2(face: c.face, name: c.name, size: 34)
                        VStack(alignment: .leading, spacing: 1) {
                            HStack(alignment: .firstTextBaseline, spacing: 3) { Text(c.name).font(.system(size: 13.5, weight: new ? .bold : .semibold)).lineLimit(1).minimumScaleFactor(0.8); Spacer(minLength: 0); Text(c.lines.last?.time?.replacingOccurrences(of: " PM", with: "") ?? "").font(.system(size: 11)).foregroundStyle(Ink.dim).fixedSize() }
                            HStack(alignment: .top, spacing: 3) { Text(c.lines.last?.text ?? "").font(.system(size: 12.5)).foregroundStyle(new ? Ink.text : Ink.soft).lineLimit(2); Spacer(minLength: 0); if new { Circle().fill(link).frame(width: 8, height: 8).padding(.top, 4) } }
                        }
                    }
                    .padding(.horizontal, 9).padding(.vertical, 8).frame(maxWidth: .infinity, alignment: .leading).overlay(alignment: .bottom) { Line() }
                }
            } } }
        }.padding(.bottom, 14)
    }
}
private struct Chat: View {
    let set: Handset
    @ObservedObject var shell: Shell
    let kind: HeldScreen.Kind
    var body: some View {
        let c = Chatter.all(kind).first { $0.id == shell.thread } ?? Chatter.all(kind)[0]
        VStack(spacing: 0) {
            Head(shell, c.name, back: true) { if kind == .jules, c.id == "maya" { Key(shell, "chat call", "Call Maya", on: set.canCall) { set.callMaya() } _: { Image(systemName: "phone.fill").font(.system(size: 14)).foregroundStyle(Ink.amber).frame(width: 40, height: 40) } } else { Head2(face: c.face, name: c.name, size: 24).padding(.trailing, 11) } }.overlay(alignment: .bottom) { Rectangle().fill(Ink.rule).frame(height: 0.7) }
            Scroller(shell, "chat " + c.id) {
                VStack(spacing: 4) {
                    ForEach(Array(c.lines.enumerated()), id: \.offset) { _, m in
                        if let t = m.time { Text(t).font(.system(size: 11)).foregroundStyle(Ink.dim).padding(.top, 4) }
                        Text(m.text).font(.system(size: 13.5)).fixedSize(horizontal: false, vertical: true).padding(.horizontal, 10).padding(.vertical, 6).background(m.mine ? Ink.hex(0x4D3A68) : Ink.hex(0x2A2930), in: RoundedRectangle(cornerRadius: 14, style: .continuous)).frame(maxWidth: 142, alignment: m.mine ? .trailing : .leading).frame(maxWidth: .infinity, alignment: m.mine ? .trailing : .leading)
                    }
                }
                .padding(.horizontal, 8).padding(.top, 3).padding(.bottom, 10)
            }
        }.padding(.bottom, 14)
    }
}
private struct Inbox: View {
    let set: Handset
    @ObservedObject var shell: Shell
    var body: some View {
        VStack(spacing: 0) {
            Head(shell, "Inbox")
            Key(shell, "letter", "Run of show, from Sam Bell") { shell.go(true) } _: {
                VStack(alignment: .leading, spacing: 1) { HStack { Text(Chatter.show.1).font(.system(size: 14, weight: .semibold)); Spacer(); Text("4:22 PM").font(.system(size: 11)).foregroundStyle(Ink.dim) }; Text(Chatter.show.0).font(.system(size: 13)); Text(Chatter.show.3[0]).font(.system(size: 12.5)).foregroundStyle(Ink.soft).lineLimit(2) }.padding(.horizontal, 13).padding(.vertical, 7).overlay(alignment: .bottom) { Line() }
            }
            Spacer()
        }
    }
}
private struct Letter: View {
    @ObservedObject var shell: Shell
    var body: some View {
        VStack(spacing: 0) {
            Head(shell, "Inbox", back: true)
            Scroller(shell, "letter") { VStack(alignment: .leading, spacing: 8) { Text(Chatter.show.0).font(.system(size: 18, weight: .bold)); HStack(spacing: 7) { Head2(face: "sam", name: "Sam", size: 26); VStack(alignment: .leading, spacing: 0) { Text(Chatter.show.1).font(.system(size: 12.5, weight: .semibold)); Text(Chatter.show.2).font(.system(size: 11)).foregroundStyle(Ink.dim) } }; ForEach(Chatter.show.3, id: \.self) { Text($0).font(.system(size: 13.5)).lineSpacing(2).fixedSize(horizontal: false, vertical: true) } }.padding(.horizontal, 13).padding(.bottom, 14).frame(maxWidth: .infinity, alignment: .leading) }
        }.padding(.bottom, 14)
    }
}
private struct ClockPage: View {
    let set: Handset
    @ObservedObject var shell: Shell
    let kind: HeldScreen.Kind
    var body: some View {
        let t = set.minutes(kind)
        VStack(spacing: 14) {
            ZStack {
                Circle().fill(Ink.hex(0x17151B)).overlay(Circle().stroke(.white.opacity(0.16), lineWidth: 1))
                ForEach(0..<12, id: \.self) { i in Capsule().fill(.white.opacity(i % 3 == 0 ? 0.9 : 0.4)).frame(width: i % 3 == 0 ? 2.6 : 1.6, height: i % 3 == 0 ? 10 : 6).offset(y: -58).rotationEffect(.degrees(Double(i) * 30)) }
                Capsule().fill(Ink.cream).frame(width: 5, height: 36).offset(y: -16).rotationEffect(.degrees(Double(t % 720) * 0.5))
                Capsule().fill(Ink.cream).frame(width: 3.4, height: 54).offset(y: -25).rotationEffect(.degrees(Double(t % 60) * 6))
                Circle().fill(Ink.amber).frame(width: 9, height: 9)
            }
            .frame(width: 138, height: 138)
            VStack(spacing: 1) { Text(set.time(kind)).font(.system(size: 34, weight: .semibold, design: .rounded)); Text("Friday, October 2").font(.system(size: 13)).foregroundStyle(Ink.soft) }
        }.padding(.top, 12)
    }
}

/// The apps this night does not need. They open, and say honestly how things are: nothing in them is a clue, and nothing in them pretends to be one.
private struct Plain: View {
    let set: Handset
    @ObservedObject var shell: Shell
    let kind: HeldScreen.Kind
    var body: some View {
        VStack(spacing: 0) {
            if shell.app != .camera { Head(shell, shell.app == .calendar ? "October" : shell.app.name) }
            switch shell.app {
            case .calendar: month
            case .sums: sums
            case .settings: rows([("Network", "Calls only"), ("Sound", "On"), ("Vibration", "On"), ("Battery", "\(set.charge(kind))%"), ("Clock", set.time(kind))])
            case .weather: VStack(spacing: 3) { Icon(app: .weather, size: 74).padding(.bottom, 8); Text("Rain").font(.system(size: 30, weight: .semibold, design: .rounded)); Text("All night").font(.system(size: 14)).foregroundStyle(Ink.soft) }.frame(maxHeight: .infinity)
            case .camera: VStack { Spacer(); Text("Too dark for a picture").font(.system(size: 13.5)).foregroundStyle(Ink.soft); Spacer(); Circle().fill(.white).frame(width: 46, height: 46).padding(4).overlay(Circle().stroke(.white, lineWidth: 2)).opacity(0.5).padding(.bottom, 34) }.frame(maxWidth: .infinity).background(.black)
            default: VStack(spacing: 7) { Icon(app: shell.app, size: 48).saturation(0.3).opacity(0.7); Text("No data connection").font(.system(size: 15, weight: .semibold)); Text(shell.app == .photos || shell.app == .notes || shell.app == .mail ? "These are kept online. Calls still work." : "Calls still work.").font(.system(size: 12.5)).foregroundStyle(Ink.soft).multilineTextAlignment(.center).padding(.horizontal, 16) }.frame(maxHeight: .infinity).padding(.bottom, 30)
            }
            Spacer(minLength: 0)
        }
    }
    private func rows(_ r: [(String, String)]) -> some View { VStack(spacing: 0) { ForEach(r, id: \.0) { a, b in HStack { Text(a).font(.system(size: 14.5, weight: .medium)); Spacer(); Text(b).font(.system(size: 13.5)).foregroundStyle(Ink.soft) }.padding(.horizontal, 13).frame(height: 42).overlay(alignment: .bottom) { Line() } } } }
    private var month: some View {
        VStack(spacing: 6) {
            HStack(spacing: 0) { ForEach(Array("SMTWTFS".enumerated()), id: \.offset) { _, d in Text(String(d)).font(.system(size: 11, weight: .semibold)).foregroundStyle(Ink.dim).frame(width: 22.5) } }
            ForEach(0..<5, id: \.self) { w in HStack(spacing: 0) { ForEach(0..<7, id: \.self) { d in let n = w * 7 + d - 3; Text((1...31).contains(n) ? "\(n)" : "").font(.system(size: 12.5, weight: n == 2 ? .bold : .medium)).foregroundStyle(n == 2 ? .black : Ink.text).frame(width: 22.5, height: 26).background { if n == 2 { Circle().fill(Ink.amber).frame(width: 22, height: 22) } } } } }
        }.padding(.top, 8)
    }
    private var sums: some View {
        VStack(spacing: 6) {
            Text(shell.sum.shown).font(.system(size: 36, weight: .medium, design: .rounded)).lineLimit(1).minimumScaleFactor(0.5).frame(maxWidth: .infinity, alignment: .trailing).frame(height: 52).padding(.horizontal, 14)
            ForEach([["7", "8", "9", "÷"], ["4", "5", "6", "×"], ["1", "2", "3", "−"], ["C", "0", "=", "+"]], id: \.self) { r in HStack(spacing: 5) { ForEach(r, id: \.self) { k in Key(shell, "sum " + k, k) { shell.sum.press(k); shell.changed() } _: { Text(k).font(.system(size: 19, weight: .medium)).frame(width: 36, height: 44).background("÷×−+=".contains(k) ? Ink.hex(0xB5752C) : .white.opacity(0.16), in: RoundedRectangle(cornerRadius: 11, style: .continuous)) } } } }
        }.padding(.top, 14)
    }
}

// MARK: - The recorder

private struct Recordings: View {
    let slice: Slice, set: Handset
    @ObservedObject var shell: Shell
    var body: some View {
        VStack(spacing: 0) {
            Head(shell, "Recordings")
            Key(shell, "reel", "The last reel") { shell.go(true) } _: { row("The last reel", "9:04 PM  •  1:58:11", "Ended by incoming call", slice.playing ? "waveform" : "chevron.right") }
            Key(shell, "seven", "Kitchen floor, take 7", on: !set.speaking || set.seven) { if !set.seven { set.playSeven() } } _: { row("Kitchen floor, take 7", "Thu, 10:06 PM", nil, set.seven ? "waveform" : "play.fill") }
            Spacer()
        }
    }
    private func row(_ a: String, _ b: String, _ c: String?, _ icon: String) -> some View {
        HStack(spacing: 6) { VStack(alignment: .leading, spacing: 2) { Text(a).font(.system(size: 14, weight: .semibold)).lineLimit(1).minimumScaleFactor(0.8); Text(b).font(.system(size: 12)).foregroundStyle(Ink.soft); if let c { Text(c).font(.system(size: 12)).foregroundStyle(Ink.dim) } }; Spacer(minLength: 0); Image(systemName: icon).font(.system(size: 14, weight: .semibold)).foregroundStyle(Ink.amber).frame(width: 22) }
            .padding(.leading, 13).padding(.trailing, 9).padding(.vertical, 9).overlay(alignment: .bottom) { Line() }
    }
}
/// Both views of the recording can be pulled along: all of it for the long way, the close one for the fine way.
@MainActor private enum Pull {
    static var from: Double?, at: CGFloat = 0
    static func close<L: View>(_ slice: Slice, _ shell: Shell, @ViewBuilder _ l: () -> L) -> some View {
        Key(shell, "close", "The recording, close", drag: { from = slice.t; at = $0.x }, { if let f = from, slice.tapeOpen { if abs($0.x - at) > 1.5 || !slice.playing { slice.seek(f - Double($0.x - at) / ReelWave.scale) } } }, { from = nil; slice.tapeOpen ? slice.dropped() : slice.tryTape() }, l)
    }
    static func whole<L: View>(_ slice: Slice, _ shell: Shell, _ across: CGFloat, @ViewBuilder _ l: () -> L) -> some View {
        func to(_ p: CGPoint) { guard slice.tapeOpen else { return }; slice.seek(Double(p.x / across) * slice.maya.length) }
        return Key(shell, "whole", "The whole recording", drag: to, to, { slice.tapeOpen ? slice.dropped() : slice.tryTape() }, l)
    }
}
private struct Tape: View {
    let slice: Slice, set: Handset
    @ObservedObject var shell: Shell
    var body: some View {
        VStack(spacing: 0) {
            Head(shell, "The last reel", back: true)
            Text("1:58:11\nEnded by incoming call").font(.system(size: 11.5)).foregroundStyle(Ink.dim).multilineTextAlignment(.center)
            Text(slice.maya.clock(slice.t)).font(.system(size: 25, weight: .medium, design: .monospaced)).hidden().overlay { Live(.clock(25), slice) }.padding(.vertical, 7)
            Pull.close(slice, shell) { Live(.close, slice).frame(height: 84) }
            Spacer(minLength: 4)
            Pull.whole(slice, shell, 156) { Live(.whole, slice).frame(height: 46) }.padding(.horizontal, 8)
            HStack(spacing: 4) {
                Key(shell, "before", "Sound before") { set.skip(-1) } _: { Image(systemName: "backward.end.fill").frame(width: 48, height: 48) }
                Key(shell, "play", slice.playing ? "Pause" : "Play") { slice.tapeOpen ? slice.toggle() : slice.tryTape() } _: { Image(systemName: slice.playing ? "pause.fill" : "play.fill").font(.system(size: 23)).foregroundStyle(.black).frame(width: 56, height: 56).background(Ink.amber, in: Circle()) }
                Key(shell, "next", "Next sound") { set.skip(1) } _: { Image(systemName: "forward.end.fill").frame(width: 48, height: 48) }
            }
            .font(.system(size: 18)).padding(.top, 8).padding(.bottom, 26)
        }
    }
}
/// The same, with the phone on its side in both hands: here a point is one and a half on the player's screen. The thumbs lie over the ends, so everything is between them.
private struct WideTape: View {
    let slice: Slice, set: Handset
    @ObservedObject var shell: Shell
    private static let across: CGFloat = 238
    var body: some View {
        VStack(spacing: 0) {
            HStack(alignment: .center) {
                VStack(alignment: .leading, spacing: 0) { Text("The last reel").font(.system(size: 11.5, weight: .semibold)); Text("1:58:11  •  Ended by incoming call").font(.system(size: 8.6)).foregroundStyle(Ink.dim) }
                Spacer()
                Text(slice.maya.clock(slice.t)).font(.system(size: 17, weight: .medium, design: .monospaced)).hidden().overlay { Live(.clock(17), slice) }
            }
            .frame(width: 262, height: 32)
            Pull.close(slice, shell) { Live(.close, slice).frame(width: Self.across, height: 56) }
            Pull.whole(slice, shell, Self.across) { Live(.whole, slice).frame(width: Self.across, height: 33) }.padding(.top, 3)
            HStack(spacing: 6) {
                Key(shell, "wide back", "Recordings") { shell.go(false) } _: { Image(systemName: "chevron.left").font(.system(size: 12, weight: .bold)).foregroundStyle(Ink.amber).frame(width: 46, height: 37) }
                Key(shell, "before", "Sound before") { set.skip(-1) } _: { Image(systemName: "backward.end.fill").frame(width: 38, height: 37) }
                Key(shell, "play", slice.playing ? "Pause" : "Play") { slice.tapeOpen ? slice.toggle() : slice.tryTape() } _: { Image(systemName: slice.playing ? "pause.fill" : "play.fill").font(.system(size: 15)).foregroundStyle(.black).frame(width: 36, height: 36).background(Ink.amber, in: Circle()) }
                Key(shell, "next", "Next sound") { set.skip(1) } _: { Image(systemName: "forward.end.fill").frame(width: 38, height: 37) }
                Key(shell, "wide home", "Home") { shell.home() } _: { Image(systemName: "circle.grid.2x2.fill").font(.system(size: 12)).foregroundStyle(Ink.amber).frame(width: 46, height: 37) }
            }
            .font(.system(size: 12.5))
            Capsule().fill(.white.opacity(0.62)).frame(width: 86, height: 2.6).padding(.top, 2)
        }
        .foregroundStyle(Ink.text).frame(width: Handset.glass.height, height: Handset.glass.width)
    }
}

/// What there is to play him. It comes up over whatever was open.
private struct Exhibits: View {
    let slice: Slice, set: Handset
    @ObservedObject var shell: Shell
    var body: some View {
        ZStack(alignment: .bottom) {
            Color.black.opacity(0.55 * shell.sheet.at)
            VStack(spacing: 4) {
                Capsule().fill(.white.opacity(0.35)).frame(width: 34, height: 3.6).padding(.top, 7)
                Text("Play to Sam").font(.system(size: 14.5, weight: .bold)).padding(.vertical, 2)
                ForEach(slice.exhibits) { e in
                    Key(shell, "piece " + e.rawValue, e.words.0 + ", " + e.words.1) { set.show(e) } _: {
                        HStack(spacing: 8) { Icon(app: e == .messages ? .messages : e == .voicemail ? .phone : .recorder, size: 30); VStack(alignment: .leading, spacing: 0) { Text(e.words.0).font(.system(size: 14, weight: .semibold)).lineLimit(1).minimumScaleFactor(0.85); Text(e.words.1).font(.system(size: 12)).foregroundStyle(Ink.soft).lineLimit(2).lineSpacing(-1.5).fixedSize(horizontal: false, vertical: true) }; Spacer(minLength: 0) }
                            .padding(.horizontal, 7).frame(height: 50).background(Ink.hex(0x2B2932), in: RoundedRectangle(cornerRadius: 13, style: .continuous))
                    }
                }
                Key(shell, "not now", "Not now") { slice.showing = false } _: { Text("Not now").font(.system(size: 14, weight: .semibold)).foregroundStyle(Ink.cream).frame(maxWidth: .infinity).frame(height: 38) }.padding(.bottom, 9)
            }
            .padding(.horizontal, 6).background(Ink.hex(0x19171E), in: UnevenRoundedRectangle(topLeadingRadius: 22, topTrailingRadius: 22, style: .continuous)).offset(y: 340 * (1 - shell.sheet.at))
        }
    }
}
extension Slice.Exhibit {
    var words: (String, String) {
        switch self {
        case .fall: return ("9:12 PM", "The balcony")
        case .back: return ("9:13 PM", "Someone comes back in")
        case .speakers: return ("9:17 PM", "“All right, Kit.”")
        case .messages: return ("Their messages", "Tonight, before the show")
        case .voicemail: return ("Her voicemail", "“Shh.”")
        }
    }
}

// MARK: - In plain letters

/// The same buttons as on the glass, in plain letters beside it. For VoiceOver always, for everybody when the glass does not answer.
struct Ordinary: View {
    @ObservedObject var slice: Slice
    @ObservedObject var set: Handset
    let page: Handset.Page
    private func word(_ t: String, _ say: String? = nil, _ go: @escaping () -> Void) -> some View {
        Button(action: go) { Text(t).font(.system(.callout, weight: .semibold)).foregroundStyle(Ink.amber).lineLimit(1).minimumScaleFactor(0.75).shadow(color: .black, radius: 2).shadow(color: .black.opacity(0.85), radius: 8).frame(maxWidth: .infinity, minHeight: 46).contentShape(Rectangle()) }.accessibilityLabel(say ?? t).tried(t)
    }
    var body: some View {
        let shell = set.shell(set.kind)
        VStack(spacing: 0) {
            if page == .pad { Text("\(slice.digits.count) of 4 numbers").font(.footnote).foregroundStyle(Ink.cream.opacity(0.8)).shadow(color: .black, radius: 4) }
            if Tried.spoken, !set.reading.isEmpty { ScrollView { VStack(alignment: .leading, spacing: 6) { ForEach(Array(set.reading.enumerated()), id: \.offset) { _, t in Text(t).font(.callout).foregroundStyle(Ink.cream) } } }.frame(maxHeight: 130) }
            if page == .dash { word("Pick up the phone") { slice.phone() } } else {
                LazyVGrid(columns: page == .pad ? Array(repeating: GridItem(.flexible(minimum: 44), spacing: 0), count: 6) : [GridItem(.adaptive(minimum: 110), spacing: 2)], spacing: 0) {
                    ForEach(set.offered, id: \.id) { s in word(s.id == "key ⌫" ? "⌫" : s.name.components(separatedBy: ", ")[0], s.name) { if case .tap(let go) = s.act { go(); shell.changed() } }.disabled(!s.on) }
                    if shell.layer.hasPrefix("list") || shell.layer.hasPrefix("deep") { word("Home") { shell.home() } }
                    if !set.ringing { word(page == .pad ? "✕" : "Put it away", "Put it away") { set.lower() } }
                }
            }
        }
        .padding(.horizontal, 8).background(RoundedRectangle(cornerRadius: 22).fill(.black.opacity(0.5)).blur(radius: 14)).transition(.opacity)
    }
}
/// VoiceOver and Reduce Motion as the phone has them. On the Mac the touch test may pretend either, or that no hand could be read.
extension Tried {
    private static func says(_ k: String) -> Bool { on && UserDefaults.standard.bool(forKey: k) }
    static var spoken: Bool { UIAccessibility.isVoiceOverRunning || says("spoken") }
    static var calm: Bool { UIAccessibility.isReduceMotionEnabled || says("calm") }
    static var lost: Bool { says("lost") }
    static var late: Double { on ? UserDefaults.standard.double(forKey: "late") : 0 }
}
/// For the touch tests on the Mac: where the plain buttons stand. On a phone this is nothing at all.
@MainActor enum Tried { static let on = UserDefaults.standard.string(forKey: "try") != nil || UserDefaults.standard.string(forKey: "phoneTest") != nil; static let shut = on && UserDefaults.standard.bool(forKey: "shut"); static var frames: [String: CGRect] = [:] }
extension View {
    @ViewBuilder func tried(_ name: String) -> some View { if Tried.on { background(GeometryReader { b in let f = b.frame(in: .global); Color.clear.onAppear { Tried.frames[name] = f }.onChange(of: f) { Tried.frames[name] = f }.onDisappear { if Tried.frames[name] == f { Tried.frames[name] = nil } } }) } else { self } }
}
