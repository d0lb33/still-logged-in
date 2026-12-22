import SwiftUI

/// Halfway through, the player writes down a name. It changes nothing and is remembered.
struct TheoryView: View {
    @ObservedObject var store: CaseStore
    let inspect: (String) -> Void
    @State private var pick: String?
    @Environment(\.phoneWide) private var wide
    @Environment(\.phoneShort) private var short

    private var story: Story { store.story }

    var body: some View {
        if let pick, let person = story.person(pick), let lead = story.leads[pick], let chat = story.item(lead.chat) {
            close(person, lead, chat)
        } else { line }
    }

    private var line: some View {
        VStack(spacing: 0) {
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    VStack(alignment: .leading, spacing: 6) {
                        Text("Who do you suspect?").font(.serif(short ? 38 : 46, .largeTitle)).accessibilityAddTraits(.isHeader)
                        Text("Check their messages before you decide. You can still change your mind.").font(.body).foregroundStyle(Ink.cream.opacity(0.9))
                    }
                    let layout = wide ? AnyLayout(HStackLayout(alignment: .top, spacing: 16)) : AnyLayout(VStackLayout(spacing: 16))
                    layout {
                        ForEach(Array(story.suspects.enumerated()), id: \.element) { i, id in
                            if let person = story.person(id), let lead = story.leads[id] {
                                let read = store.isRead(lead.chat)
                                Mugshot(person: person, words: read ? lead.motive : "You haven’t read their messages.", quiet: !read, chosen: false, tall: wide, tilt: [-0.9, 0.7, -0.5][i % 3]) { store.cue("page"); pick = id }
                            }
                        }
                    }
                }
                .frame(maxWidth: 860)
                .padding(.horizontal, 20).padding(.top, 26).padding(.bottom, 26).frame(maxWidth: .infinity)
            }
            BoardDock { BoardButton(title: "Keep an open mind", strong: false) { store.cue("tap"); store.send(.theory("open")) } }
        }
    }

    private func close(_ person: Story.Person, _ lead: Story.Lead, _ chat: Story.Item) -> some View {
        let read = store.isRead(chat.id)
        return VStack(spacing: 0) {
            ScrollView {
                let layout = wide ? AnyLayout(HStackLayout(alignment: .top, spacing: 26)) : AnyLayout(VStackLayout(alignment: .leading, spacing: 20))
                layout {
                    Color.clear.aspectRatio(wide ? 1 : 1.35, contentMode: .fit).overlay { Fill(name: person.avatar ?? "", side: 1000, focus: .init(x: 0.5, y: 0.3)) }.clipped()
                        .padding(8).onPaper("card", dark: 0, tilt: -1.2)
                        .overlay(alignment: .top) { Pin(kind: "brass").offset(y: -16) }
                        .frame(maxWidth: wide ? 260 : 400).frame(maxWidth: wide ? 260 : .infinity)
                    VStack(alignment: .leading, spacing: 12) {
                        Text(verbatim: person.name).font(.serif(42, .largeTitle)).accessibilityAddTraits(.isHeader)
                        Text(verbatim: person.role).font(.subheadline).foregroundStyle(Ink.soft)
                        if read {
                            Text(verbatim: lead.motive).font(.title3).fixedSize(horizontal: false, vertical: true)
                            Text(verbatim: lead.complication).font(.title3).foregroundStyle(Ink.hex(0xF0D3A4)).fixedSize(horizontal: false, vertical: true)
                        } else {
                            Text(verbatim: "\(chat.lines?.count ?? 0) messages. The last one came at \(chat.time).").font(.title3)
                        }
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                }
                .frame(maxWidth: 760).padding(.horizontal, 22).padding(.top, 34).padding(.bottom, 26).frame(maxWidth: .infinity)
            }
            BoardDock {
                BoardButton(title: "Read the conversation", icon: "message", strong: !read) { inspect(chat.id) }
                HStack(spacing: 10) {
                    BoardButton(title: "Others", strong: false) { store.cue("page"); pick = nil }.frame(maxWidth: 120)
                    BoardButton(title: "Suspect \(person.first)", strong: read) { store.cue("pin"); store.send(.theory(person.id)) }
                }
            }
        }
    }
}

/// A print of somebody with a few words beside it.
struct Mugshot: View {
    let person: Story.Person
    let words: String
    var quiet = false
    let chosen: Bool
    let tall: Bool
    let tilt: Double
    let act: () -> Void
    @Environment(\.phoneShort) private var short
    var body: some View {
        let layout = tall ? AnyLayout(VStackLayout(alignment: .leading, spacing: 10)) : AnyLayout(HStackLayout(alignment: .center, spacing: 14))
        Button(action: act) {
            layout {
                Color.clear.aspectRatio(tall ? 1.35 : 1, contentMode: .fit).overlay { Fill(name: person.avatar ?? "", side: 700, focus: .init(x: 0.5, y: 0.25)) }.clipped()
                    .frame(maxWidth: tall ? .infinity : short ? 88 : 112)
                VStack(alignment: .leading, spacing: 4) {
                    Text(verbatim: person.name).font(.serif(27, .title2)).foregroundStyle(Ink.pen)
                    Text(verbatim: words).font(.callout).italic(quiet).foregroundStyle(Ink.pen.opacity(quiet ? 0.7 : 0.92)).multilineTextAlignment(.leading).fixedSize(horizontal: false, vertical: true)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.bottom, tall ? 8 : 0)
            }
            .padding(9)
            .onPaper("card", dark: chosen ? 0 : 0.10)
            .overlay { if chosen { RoundedRectangle(cornerRadius: 2).strokeBorder(Ink.amber, lineWidth: 3) } }
            .tilted(chosen ? 0 : tilt)
        }
        .buttonStyle(Press(shrink: 0.985))
        .accessibilityAddTraits(chosen ? .isSelected : [])
        .accessibilityLabel("\(person.name). \(words)")
    }
}

/// Set the photo booth's clock right, then send the file with a name on it. The clock never hints at who.
struct AccusationView: View {
    @ObservedObject var store: CaseStore
    let review: () -> Void
    @State private var choosing: Bool
    @State private var draft: String?
    @State private var help = 0
    @State private var answer: String?
    @State private var zoomed = false
    @Environment(\.phoneWide) private var wide
    @Environment(\.phoneShort) private var short
    @Environment(\.accessibilityReduceMotion) private var still

    init(store: CaseStore, review: @escaping () -> Void) {
        self.store = store
        self.review = review
        _choosing = State(initialValue: store.state.checkpoint == nil)
        _draft = State(initialValue: store.state.checkpoint?.suspect)
    }

    private var story: Story { store.story }
    private var receipt: Story.Receipt { story.receipt }
    private var minutes: Int { store.state.checkpoint?.adjustment ?? 0 }
    private var suspect: String { store.state.checkpoint?.suspect ?? draft ?? story.suspects[0] }
    private func note(_ suspect: String, _ minutes: Int) {
        store.send(.checkpoint(.init(scene: .accuse, suspect: suspect, adjustment: min(15, max(-15, minutes)), frame: 0)))
    }

    var body: some View { if choosing { choose } else { prove } }

    private var choose: some View {
        VStack(spacing: 0) {
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    VStack(alignment: .leading, spacing: 6) {
                        Text(verbatim: store.pack.phone.accuse.title).font(.serif(short ? 38 : 48, .largeTitle)).accessibilityAddTraits(.isHeader)
                        Text(verbatim: store.pack.phone.accuse.ask).font(.body).foregroundStyle(Ink.cream.opacity(0.9))
                    }
                    let layout = wide ? AnyLayout(HStackLayout(alignment: .top, spacing: 16)) : AnyLayout(VStackLayout(spacing: 16))
                    layout {
                        ForEach(Array(story.suspects.enumerated()), id: \.element) { i, id in
                            if let person = story.person(id) {
                                Mugshot(person: person, words: story.suspicion[id]?.first ?? "", chosen: draft == id, tall: wide, tilt: [-0.9, 0.7, -0.5][i % 3]) {
                                    store.cue("tap")
                                    withAnimation(still ? nil : .spring(duration: 0.3)) { draft = id }
                                }
                            }
                        }
                    }
                }
                .frame(maxWidth: 860).padding(.horizontal, 20).padding(.top, 26).padding(.bottom, 26).frame(maxWidth: .infinity)
            }
            BoardDock {
                Text(verbatim: draft.flatMap { story.suspicion[$0]?.last } ?? "You can change your mind before sending the files.").font(.body)
                    .foregroundStyle(draft == nil ? Ink.soft : Ink.hex(0xF0D3A4)).multilineTextAlignment(.center).fixedSize(horizontal: false, vertical: true)
                HStack(spacing: 10) {
                    BoardButton(title: "Look back", strong: false, act: review).frame(maxWidth: 130)
                    BoardButton(title: "Test my case", enabled: draft != nil) {
                        guard let draft else { return }
                        store.cue("message")
                        note(draft, minutes)
                        withAnimation(still ? nil : .easeOut(duration: 0.3)) { choosing = false }
                    }
                }
            }
        }
    }

    private var prove: some View {
        VStack(spacing: 0) {
            ScrollView {
                let layout = wide ? AnyLayout(HStackLayout(alignment: .top, spacing: 28)) : AnyLayout(VStackLayout(alignment: .leading, spacing: 24))
                layout {
                    letter
                    VStack(spacing: 18) { clock; prints; words }
                }
                .frame(maxWidth: 900).padding(.horizontal, 20).padding(.top, 24).padding(.bottom, 26).frame(maxWidth: .infinity)
            }
            dock
        }
        .overlay { if zoomed { Lightbox(name: store.pack.phone.photo?.image ?? "", label: store.pack.phone.photo?.label ?? "") { zoomed = false } } }
    }

    /// New mail from the photo booth people, with the slip they found.
    private var letter: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("One last receipt").font(.serif(short ? 36 : 42, .largeTitle)).accessibilityAddTraits(.isHeader)
            Text(verbatim: receipt.letter).font(.body).foregroundStyle(Ink.cream.opacity(0.94)).lineSpacing(3).fixedSize(horizontal: false, vertical: true)
            VStack(alignment: .leading, spacing: 13) {
                Text(verbatim: "BOOTH \(receipt.booth) / SESSION \(receipt.session) / CLOSE").font(.system(.footnote, design: .monospaced).weight(.semibold)).foregroundStyle(Ink.hex(0x6B2A1B))
                HStack(alignment: .top) {
                    stamp("CAMERA", receipt.camera)
                    Spacer()
                    stamp("BANK, LOCAL", receipt.terminal)
                }
            }
            .foregroundStyle(Ink.pen)
            .padding(.horizontal, 18).padding(.top, 20).padding(.bottom, 24)
            .background { Fill(name: "paper-letter", side: 1100, focus: .init(x: 0.5, y: 0.1)).clipShape(Torn()).shadow(color: .black.opacity(0.5), radius: 8, x: 4, y: 7) }
            .tilted(-0.8)
            .accessibilityElement(children: .combine)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
    private func stamp(_ name: String, _ time: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(verbatim: name).font(.system(.caption, design: .monospaced))
            Text(verbatim: time).font(.system(.title2, design: .monospaced).weight(.semibold))
        }
    }

    private var clock: some View {
        HStack(spacing: 14) {
            nudge("minus", "Take off a minute", -1)
            ClockDial(minutes: minutes, hour: Double(receipt.camera.prefix { $0 != ":" }) ?? 0, base: receipt.cameraMinute, time: receipt.adjust(receipt.camera, by: minutes)) { turn($0) }
                .frame(maxWidth: short || wide ? 160 : 196)
            nudge("plus", "Add a minute", 1)
        }
        .frame(maxWidth: .infinity)
    }
    private func nudge(_ icon: String, _ label: String, _ by: Int) -> some View {
        Button { turn(minutes + by) } label: {
            Image(systemName: icon).font(.system(size: 20, weight: .semibold)).foregroundStyle(Ink.cream).frame(width: 52, height: 52)
                .background(Ink.hex(0x0E0A0F, 0.55), in: Circle()).overlay(Circle().strokeBorder(Ink.line))
        }
        .buttonStyle(Press(shrink: 0.93)).accessibilityLabel(label)
    }
    private func turn(_ to: Int) {
        let next = min(15, max(-15, to))
        guard next != minutes else { return }
        store.cue("tap")
        answer = nil
        note(suspect, next)
    }

    private var prints: some View {
        VStack(spacing: 8) {
            Button { zoomed = true } label: {
                HStack(spacing: 5) {
                    ForEach(Array(receipt.exposures.enumerated()), id: \.offset) { i, t in
                        VStack(spacing: 5) {
                            Flash(image: store.pack.phone.photo?.image ?? "", number: i + 1)
                            Text(verbatim: receipt.adjust(t, by: minutes)).font(.system(size: 14, weight: .semibold, design: .monospaced)).foregroundStyle(Ink.pen).lineLimit(1).minimumScaleFactor(0.6)
                                .contentTransition(.numericText())
                        }
                    }
                }
                .padding(6).padding(.bottom, 2).onPaper("card", dark: 0)
            }
            .buttonStyle(Press())
            .accessibilityLabel("Contact sheet \(receipt.file). Flashes at " + receipt.exposures.map { receipt.adjust($0, by: minutes) }.joined(separator: ", "))
            .accessibilityHint("Opens it full screen")
        }
    }

    private var words: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(verbatim: store.pack.phone.accuse.clock.replacingOccurrences(of: "{fall}", with: receipt.fall)).font(.body).foregroundStyle(Ink.cream.opacity(0.94))
            if help > 0 { Text(verbatim: receipt.help[help - 1]).font(.body).foregroundStyle(Ink.hex(0xF0D3A4)) }
            if help < 2 {
                Button { store.cue("tap"); if help == 1 { turn(receipt.drift) }; withAnimation { help += 1 } } label: {
                    HStack(spacing: 7) { Image(systemName: "lightbulb").font(.system(size: 15, weight: .medium)); Text(help == 0 ? "A hint" : "Set the time for me").font(.subheadline.weight(.semibold)) }
                        .foregroundStyle(Ink.soft).frame(minHeight: 44).contentShape(Rectangle())
                }
                .buttonStyle(Press())
            }
        }
        .fixedSize(horizontal: false, vertical: true)
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private var dock: some View {
        BoardDock {
            if let answer {
                Text(verbatim: answer).font(.body).foregroundStyle(Ink.hex(0xF0B79B)).multilineTextAlignment(.leading).fixedSize(horizontal: false, vertical: true)
            }
            let layout = wide ? AnyLayout(HStackLayout(spacing: 14)) : AnyLayout(VStackLayout(spacing: 10))
            layout {
                HStack(spacing: 8) {
                    ForEach(story.suspects, id: \.self) { id in
                        let on = id == suspect
                        Button { store.cue("tap"); answer = nil; draft = id; note(id, minutes) } label: {
                            HStack(spacing: 7) {
                                Face(story: story, from: id, size: 30)
                                Text(verbatim: story.person(id)?.first ?? "").font(.body.weight(.semibold)).foregroundStyle(on ? Ink.amber : Ink.cream)
                            }
                            .frame(maxWidth: .infinity, minHeight: 48)
                            .background(Ink.hex(0x0E0A0F, 0.55), in: RoundedRectangle(cornerRadius: 12))
                            .overlay(RoundedRectangle(cornerRadius: 12).strokeBorder(on ? Ink.amber : Ink.line, lineWidth: on ? 1.6 : 1))
                            .contentShape(Rectangle())
                        }
                        .buttonStyle(Press()).accessibilityAddTraits(on ? .isSelected : [])
                    }
                }
                BoardButton(title: "Accuse \(story.person(suspect)?.name ?? "")") {
                    switch store.accuse(suspect) {
                    case .clockWrong: say(receipt.unset)
                    case .wrong(let why): say(why)
                    case .right: break
                    }
                }
            }
        }
    }
    private func say(_ line: String) {
        withAnimation(still ? nil : .easeOut(duration: 0.25)) { answer = line }
        UIAccessibility.post(notification: .announcement, argument: line)
    }
}

/// The photo booth's own clock. Take hold of the minute hand.
private struct ClockDial: View {
    let minutes: Int, hour: Double, base: Double, time: String
    let set: (Int) -> Void
    @State private var last: Double?
    @State private var carry = 0.0

    var body: some View {
        GeometryReader { box in
            let mid = CGPoint(x: box.size.width / 2, y: box.size.height / 2)
            ZStack {
                Circle().fill(RadialGradient(colors: [Ink.hex(0xDCC9A4), Ink.hex(0xB29A72)], center: .init(x: 0.36, y: 0.28), startRadius: 0, endRadius: box.size.width * 0.75))
                Canvas { g, size in
                    let r = size.width / 2, c = CGPoint(x: r, y: r)
                    for i in 0..<60 {
                        let a = Double(i) * .pi / 30, big = i % 5 == 0
                        var p = Path()
                        p.move(to: CGPoint(x: c.x + sin(a) * r * 0.86, y: c.y - cos(a) * r * 0.86))
                        p.addLine(to: CGPoint(x: c.x + sin(a) * r * (big ? 0.76 : 0.82), y: c.y - cos(a) * r * (big ? 0.76 : 0.82)))
                        g.stroke(p, with: .color(Ink.pen.opacity(big ? 0.95 : 0.55)), lineWidth: big ? 2 : 1)
                    }
                    for n in [12, 3, 6, 9] {
                        let a = Double(n) * .pi / 6
                        g.draw(Text(verbatim: "\(n)").font(.serif(size.width * 0.13)).foregroundStyle(Ink.pen), at: CGPoint(x: c.x + sin(a) * r * 0.61, y: c.y - cos(a) * r * 0.61))
                    }
                    // Where the hand started, so the change can be counted.
                    if minutes != 0 {
                        var arc = Path()
                        let a0 = Angle.degrees(base * 6 - 90), a1 = Angle.degrees((base + Double(minutes)) * 6 - 90)
                        arc.addArc(center: c, radius: r * 0.905, startAngle: a0, endAngle: a1, clockwise: minutes < 0)
                        g.stroke(arc, with: .color(Ink.hex(0xA8431F)), style: .init(lineWidth: 3.4, lineCap: .round))
                    }
                }
                hand(box.size.width, 0.25, 6, .degrees((hour + (base + Double(minutes)) / 60) * 30))
                hand(box.size.width, 0.385, 4, .degrees((base + Double(minutes)) * 6))
                Circle().fill(Ink.pen).frame(width: 13, height: 13).overlay(Circle().fill(Ink.hex(0xC08A3F)).frame(width: 6, height: 6))
                Text(verbatim: minutes == 0 ? time : "\(time)").font(.system(size: box.size.width * 0.082, weight: .semibold, design: .monospaced)).foregroundStyle(Ink.pen)
                    .padding(.horizontal, 6).padding(.vertical, 2).background(Ink.hex(0xE9D9B6), in: RoundedRectangle(cornerRadius: 3)).overlay(RoundedRectangle(cornerRadius: 3).strokeBorder(Ink.pen.opacity(0.5), lineWidth: 1))
                    .offset(y: box.size.width * 0.19)
                Circle().fill(LinearGradient(colors: [.white.opacity(0.20), .clear, .clear], startPoint: .topLeading, endPoint: .bottomTrailing))
                Circle().strokeBorder(AngularGradient(colors: [Ink.hex(0xE0AE62), Ink.hex(0x6B4620), Ink.hex(0xB9833F), Ink.hex(0x4E3216), Ink.hex(0xE0AE62)], center: .center), lineWidth: box.size.width * 0.045)
            }
            .shadow(color: .black.opacity(0.6), radius: 10, x: 5, y: 8)
            .contentShape(Circle())
            .gesture(DragGesture(minimumDistance: 1)
                .onChanged { v in
                    let a = atan2(v.location.x - mid.x, mid.y - v.location.y) * 30 / .pi
                    defer { last = a }
                    guard let last else { carry = 0; return }
                    var d = a - last
                    if d > 30 { d -= 60 } else if d < -30 { d += 60 }
                    carry += d
                    let whole = carry.rounded(.towardZero)
                    if whole != 0 { carry -= whole; set(minutes + Int(whole)) }
                }
                .onEnded { _ in last = nil })
        }
        .aspectRatio(1, contentMode: .fit)
        .accessibilityElement()
        .accessibilityLabel("Camera clock")
        .accessibilityValue("\(time), \(minutes == 0 ? "not adjusted" : "\(abs(minutes)) \(abs(minutes) == 1 ? "minute" : "minutes") \(minutes > 0 ? "added" : "taken off")")")
        .accessibilityAdjustableAction { set(minutes + ($0 == .increment ? 1 : -1)) }
    }

    private func hand(_ size: CGFloat, _ length: CGFloat, _ width: CGFloat, _ angle: Angle) -> some View {
        Capsule().fill(Ink.pen).frame(width: width, height: size * length)
            .offset(y: -size * length / 2 + 6)
            .rotationEffect(angle)
            .shadow(color: .black.opacity(0.35), radius: 1.5, x: 1.5, y: 2)
            .animation(.spring(duration: 0.2), value: minutes)
    }
}

/// A strip of paper torn off against a serrated edge.
private struct Torn: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path()
        p.move(to: CGPoint(x: r.minX, y: r.minY))
        p.addLine(to: CGPoint(x: r.maxX, y: r.minY))
        p.addLine(to: CGPoint(x: r.maxX, y: r.maxY - 5))
        let n = max(8, Int(r.width / 9)), w = r.width / CGFloat(n)
        for i in 0..<n {
            p.addLine(to: CGPoint(x: r.maxX - w * (CGFloat(i) + 0.5), y: r.maxY))
            p.addLine(to: CGPoint(x: r.maxX - w * CGFloat(i + 1), y: r.maxY - 5))
        }
        p.closeSubpath()
        return p
    }
}
