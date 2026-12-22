import SwiftUI

/// What is on the two phones. 172 points across: every size here is about what lands on the player's own screen.
struct PhoneFace: View {
    @ObservedObject var slice: Slice
    @ObservedObject var set: Handset
    let kind: HeldScreen.Kind, far: Bool                                     // far: in the cradle or low in the hand, so only what can be read from there
    var body: some View {
        Group {
            if kind == .jules { JulesFace(slice: slice, set: set, far: far) } else { MayaFace(slice: slice, set: set, far: far) }
        }
        .foregroundStyle(Ink.text).buttonStyle(Bare()).frame(width: Handset.glass.width, height: Handset.glass.height).clipped()
        .environment(\.colorScheme, .dark).environment(\.dynamicTypeSize, .large).transaction { $0.animation = nil }
    }
}
private struct Bare: ButtonStyle { func makeBody(configuration c: Configuration) -> some View { c.label.contentShape(Rectangle()).opacity(c.isPressed ? 0.6 : 1) } }
private let alarm = Color(red: 1, green: 0.42, blue: 0.36), green = Color(red: 0.16, green: 0.54, blue: 0.29), red = Color(red: 0.80, green: 0.17, blue: 0.15)

/// The line beside the little camera.
private struct Top<R: View>: View {
    let time: String, right: R
    init(_ t: String, @ViewBuilder _ r: () -> R) { time = t; right = r() }
    var body: some View { HStack { Text(time); Spacer(); right }.font(.system(size: 12, weight: .semibold)).padding(.horizontal, 15).frame(height: 38) }
}
/// Somebody on the line.
private struct OnLine: View {
    let picture: String, name: String, state: String, bad: Bool, far: Bool
    var body: some View {
        VStack(spacing: far ? 2 : 5) {
            Fill(name: picture, side: 300).frame(width: far ? 92 : 84, height: far ? 92 : 84).clipShape(Circle())
            Text(name).font(.system(size: far ? 40 : 28, weight: .semibold))
            Text(state).font(.system(size: far ? 20 : 15, weight: .medium)).foregroundStyle(bad ? alarm : Ink.dim)
        }
    }
}

// MARK: Jules's: old, cracked, at six percent

private struct JulesFace: View {
    @ObservedObject var slice: Slice
    @ObservedObject var set: Handset
    let far: Bool
    private var clock: String { slice.s.declined ? "11:09" : slice.s.rang ? "11:08" : "11:07" }
    var body: some View {
        VStack(spacing: 0) {
            Top(clock) { Text("\(slice.s.battery)%").foregroundStyle(alarm); Image(systemName: "battery.0percent").foregroundStyle(alarm) }
            if slice.line != .idle { calling } else if far { Spacer(); Text(clock).font(.system(size: 54, weight: .light)); Spacer(); Spacer() } else { recents }
        }
        .background(LinearGradient(colors: [Color(red: 0.10, green: 0.13, blue: 0.19), Color(red: 0.03, green: 0.04, blue: 0.06)], startPoint: .top, endPoint: .bottom))
    }
    private var recents: some View {
        VStack(spacing: 0) {
            VStack(alignment: .leading, spacing: 0) {
                item("Maya", slice.s.rang ? (slice.s.declined ? "Call declined" : "Outgoing") : "Outgoing", slice.s.rang ? "now" : "11:05 PM")
                item("Maya", "Outgoing", "11:02 PM")
                item("Officer Pruitt", "I’m so sorry for your loss. Call me on this number at any hour.", "10:36 PM")
                item("Mom", "Missed call", "10:22 PM", red: true)
            }
            Spacer(minLength: 0)
            Button { set.callMaya() } label: { Label("Call Maya", systemImage: "phone.fill").font(.system(size: 16, weight: .semibold)).foregroundStyle(.white).frame(maxWidth: .infinity).frame(height: 48).background(green, in: Capsule()) }
                .disabled(!slice.canCall).padding(.horizontal, 12)
            Group { if slice.s.rang { Button { slice.putAway() } label: { Text("Put it away").font(.system(size: 14, weight: .semibold)).foregroundStyle(Ink.amber).frame(maxWidth: .infinity).frame(height: 44) } } else { Color.clear.frame(height: 14) } }
        }
    }
    private func item(_ who: String, _ what: String, _ when: String, red: Bool = false) -> some View {
        VStack(alignment: .leading, spacing: 1) {
            HStack(alignment: .firstTextBaseline) { Text(who).font(.system(size: 14.5, weight: .semibold)).foregroundStyle(red ? alarm : Ink.text).lineLimit(1).minimumScaleFactor(0.85); Spacer(minLength: 2); Text(when).font(.system(size: 11.5)).foregroundStyle(Ink.dim).fixedSize() }
            Text(what).font(.system(size: 12.5)).foregroundStyle(Ink.soft).fixedSize(horizontal: false, vertical: true)
        }
        .padding(.horizontal, 13).padding(.vertical, 6).frame(maxWidth: .infinity, alignment: .leading).overlay(alignment: .bottom) { Rectangle().fill(Ink.rule).frame(height: 0.7).padding(.leading, 13) }.accessibilityElement(children: .combine)
    }
    private var calling: some View {
        VStack(spacing: 0) {
            OnLine(picture: "maya", name: "Maya", state: slice.line == .declined ? "Call declined" : slice.subtitle?.who == "Maya" ? "Voicemail" : "calling…", bad: slice.line == .declined, far: far).padding(.top, far ? 0 : 34)
            Spacer()
            Button { slice.hangUp() } label: { Image(systemName: "phone.down.fill").font(.system(size: far ? 38 : 24)).foregroundStyle(.white).frame(width: far ? 96 : 66, height: far ? 96 : 66).background(red, in: Circle()) }.accessibilityLabel("Hang up").opacity(slice.line == .declined ? 0 : 1).padding(.bottom, far ? 40 : 34)
        }
    }
}

// MARK: Maya's: bright, whole, warm

private struct MayaFace: View {
    @ObservedObject var slice: Slice
    @ObservedObject var set: Handset
    let far: Bool
    var body: some View {
        ZStack(alignment: .top) {
            if far { ZStack { photo; Color.black.opacity(0.35); Text("11:21").font(.system(size: 54, weight: .semibold, design: .rounded)) } }
            else if slice.showing { Exhibits(slice: slice) }
            else if slice.incoming { ringing }
            else if !slice.s.unlocked { lock }
            else if slice.page == .tape { if set.wide { WideTape(slice: slice).rotationEffect(.degrees(90)).frame(width: Handset.glass.width, height: Handset.glass.height) } else { Tape(slice: slice) } } else { Notes(slice: slice, set: set) }
            if !far, !set.wide { Top("") { if !slice.incoming { Button { slice.putAway() } label: { Image(systemName: "chevron.down").font(.system(size: 15, weight: .bold)).foregroundStyle(Ink.cream).frame(width: 44, height: 44) }.accessibilityLabel("Put the phone down").padding(.trailing, -10) } } }
        }
        .background(Color(red: 0.075, green: 0.06, blue: 0.085))
    }
    private var photo: some View { Fill(name: "birthday", side: 1200).frame(width: Handset.glass.width, height: Handset.glass.height).clipped() }
    private var ringing: some View {
        VStack(spacing: 0) {
            OnLine(picture: "sam", name: "Sam", state: slice.picked ? "connected" : "is calling", bad: false, far: false).padding(.top, 72)
            Spacer()
            if !slice.picked { Button { slice.answer() } label: { Label("Answer", systemImage: "phone.fill").font(.system(size: 18, weight: .semibold)).foregroundStyle(.white).frame(maxWidth: .infinity).frame(height: 58).background(green, in: Capsule()) }.padding(.horizontal, 14).padding(.bottom, 34) }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity).background(LinearGradient(colors: [Color(red: 0.13, green: 0.17, blue: 0.24), Color(red: 0.05, green: 0.05, blue: 0.09)], startPoint: .top, endPoint: .bottom))
    }
    private var lock: some View {
        ZStack {
            photo.overlay(Color.black.opacity(set.asking ? 0.66 : 0.16))
            if set.asking { pad } else {
                VStack(spacing: 7) {
                    Text("11:21").font(.system(size: 56, weight: .semibold, design: .rounded)).padding(.top, 40)
                    Spacer()
                    notice("Jules 🐦", "\(max(4, 3 + slice.s.calls)) missed calls", "now"); notice("Missed call", "No name", "11:00 PM")
                    Text("Tap to unlock").font(.system(size: 13, weight: .medium)).foregroundStyle(.white.opacity(0.9)).padding(.vertical, 12)
                }
                .padding(.horizontal, 9).contentShape(Rectangle()).onTapGesture { set.asking = true }.accessibilityAction(named: "Unlock") { set.asking = true }
            }
        }
    }
    private func notice(_ a: String, _ b: String, _ c: String) -> some View {
        VStack(alignment: .leading, spacing: 1) { HStack { Text(a).font(.system(size: 13.5, weight: .semibold)).fixedSize(); Spacer(minLength: 2); Text(c).font(.system(size: 11.5)).fixedSize().opacity(0.85) }; Text(b).font(.system(size: 13)) }
            .padding(.horizontal, 11).padding(.vertical, 8).background(Color(red: 0.22, green: 0.18, blue: 0.20).opacity(0.86), in: RoundedRectangle(cornerRadius: 14)).accessibilityElement(children: .combine)
    }
    private var pad: some View {
        VStack(spacing: 9) {
            Text(slice.knowing || slice.tries == 0 ? "Enter passcode" : "Wrong passcode").font(.system(size: 16, weight: .medium)).padding(.top, 58)
            HStack(spacing: 15) { ForEach(0..<4, id: \.self) { i in Circle().fill(i < slice.digits.count ? .white : .clear).overlay(Circle().stroke(.white, lineWidth: 1.4)).frame(width: 12, height: 12) } }.accessibilityElement().accessibilityLabel("\(slice.digits.count) of 4 numbers").padding(.bottom, 8)
            ForEach([["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["", "0", "⌫"]], id: \.self) { r in
                HStack(spacing: 5) { ForEach(r, id: \.self) { d in
                    if d.isEmpty { Button { slice.putAway() } label: { Image(systemName: "chevron.down").font(.system(size: 19, weight: .semibold)).frame(width: 50, height: 48) }.accessibilityLabel("Put the phone down") }
                    else { Button { d == "⌫" ? slice.rub() : slice.press(d) } label: { Text(d).font(.system(size: 25)).frame(width: 50, height: 48).background(.white.opacity(d == "⌫" ? 0 : 0.2), in: Capsule()) }.accessibilityLabel(d == "⌫" ? "Delete" : d) }
                } }
            }
            .padding(.top, -3)
            if slice.canGiveUp { Button { slice.enterBirthday() } label: { Text("Enter my birthday").font(.system(size: 14.5, weight: .semibold)).foregroundStyle(Ink.amber).frame(maxWidth: .infinity).frame(height: 44) }.padding(.horizontal, 8).padding(.top, -5) }
            Spacer(minLength: 0)
        }
        .disabled(slice.knowing)
    }
}

private struct Tape: View {
    @ObservedObject var slice: Slice
    @State private var from: Double?
    var body: some View {
        VStack(spacing: 0) {
            VStack(spacing: 1) { Text("The last reel").font(.system(size: 15, weight: .semibold)); Text("1:58:11\nEnded by incoming call").font(.system(size: 11.5)).foregroundStyle(Ink.dim).multilineTextAlignment(.center) }.padding(.top, 36)
            Text(slice.maya.clock(slice.t)).font(.system(size: 25, weight: .medium, design: .monospaced)).padding(.vertical, 5)
            // the close view can be pulled along too: the fine way to go
            ReelWave(maya: slice.maya, t: slice.t).frame(height: 78).contentShape(Rectangle())
                .gesture(DragGesture(minimumDistance: 2).onChanged { if from == nil { from = slice.t }; slice.seek(from! - $0.translation.width / ReelWave.scale) }.onEnded { _ in from = nil; slice.dropped() })
            Spacer(minLength: 4)
            Whole(maya: slice.maya, t: slice.t, move: { slice.seek($0) }, end: { slice.dropped() }).frame(height: 44)
                .overlay(alignment: .trailing) { if slice.reach < slice.maya.length, slice.tapeOpen { Rectangle().fill(.black.opacity(0.35)).frame(width: 156 * (1 - slice.reach / slice.maya.length)).allowsHitTesting(false) } }
                .padding(.horizontal, 8)
            HStack(spacing: 4) {
                Button { slice.jump(-1) } label: { Image(systemName: "backward.end.fill").frame(width: 48, height: 48) }.accessibilityLabel("The sound before")
                Button { slice.tapeOpen ? slice.toggle() : slice.tryTape() } label: { Image(systemName: slice.playing ? "pause.fill" : "play.fill").font(.system(size: 23)).foregroundStyle(.black).frame(width: 56, height: 56).background(Ink.amber, in: Circle()) }.accessibilityLabel(slice.playing ? "Pause" : "Play")
                Button { slice.jump(1) } label: { Image(systemName: "forward.end.fill").frame(width: 48, height: 48) }.accessibilityLabel("The next sound")
            }
            .font(.system(size: 18)).padding(.top, 5)
            Button { slice.page = .messages } label: { Text("Messages").font(.system(size: 14, weight: .semibold)).foregroundStyle(Ink.amber).frame(maxWidth: .infinity).frame(height: 44) }
        }
        .onReceive(NotificationCenter.default.publisher(for: .nextSound)) { slice.jump($0.object as? Int ?? 1) }
    }
}

/// The same, with the phone on its side in both hands: here a point is one and a half on the player's screen. The thumbs lie over the ends, so everything is between them.
private struct WideTape: View {
    @ObservedObject var slice: Slice
    @State private var from: Double?
    private static let across: CGFloat = 238
    var body: some View {
        VStack(spacing: 0) {
            HStack(alignment: .center) {
                VStack(alignment: .leading, spacing: 0) { Text("The last reel").font(.system(size: 11.5, weight: .semibold)); Text("1:58:11  •  Ended by incoming call").font(.system(size: 8.2)).foregroundStyle(Ink.dim) }
                Spacer()
                Text(slice.maya.clock(slice.t)).font(.system(size: 17, weight: .medium, design: .monospaced))
            }
            .frame(width: 262, height: 32)
            ReelWave(maya: slice.maya, t: slice.t).frame(width: Self.across, height: 58).contentShape(Rectangle())
                .gesture(DragGesture(minimumDistance: 2).onChanged { if from == nil { from = slice.t }; slice.seek(from! - $0.translation.width / ReelWave.scale) }.onEnded { _ in from = nil; slice.dropped() })
            Whole(maya: slice.maya, t: slice.t, move: { slice.seek($0) }, end: { slice.dropped() }).frame(width: Self.across, height: 34)
                .overlay(alignment: .trailing) { if slice.reach < slice.maya.length, slice.tapeOpen { Rectangle().fill(.black.opacity(0.35)).frame(width: Self.across * (1 - slice.reach / slice.maya.length)).allowsHitTesting(false) } }
                .padding(.top, 4)
            HStack(spacing: 6) {
                Button { slice.putAway() } label: { Image(systemName: "chevron.down").font(.system(size: 11, weight: .bold)).foregroundStyle(Ink.cream).frame(width: 46, height: 38) }.accessibilityLabel("Put the phone down")
                Button { slice.jump(-1) } label: { Image(systemName: "backward.end.fill").frame(width: 38, height: 38) }.accessibilityLabel("The sound before")
                Button { slice.tapeOpen ? slice.toggle() : slice.tryTape() } label: { Image(systemName: slice.playing ? "pause.fill" : "play.fill").font(.system(size: 15)).foregroundStyle(.black).frame(width: 37, height: 37).background(Ink.amber, in: Circle()) }.accessibilityLabel(slice.playing ? "Pause" : "Play")
                Button { slice.jump(1) } label: { Image(systemName: "forward.end.fill").frame(width: 38, height: 38) }.accessibilityLabel("The next sound")
                Button { slice.page = .messages } label: { Text("Messages").font(.system(size: 9.5, weight: .semibold)).foregroundStyle(Ink.amber).frame(width: 52, height: 38) }
            }
            .font(.system(size: 12.5))
        }
        .frame(width: Handset.glass.height, height: Handset.glass.width)
        .onReceive(NotificationCenter.default.publisher(for: .nextSound)) { slice.jump($0.object as? Int ?? 1) }
    }
}

/// The parts of her phone that matter tonight.
fileprivate struct Notes: View {
    @ObservedObject var slice: Slice
    @ObservedObject var set: Handset
    @State private var from: CGFloat?
    private static let room: CGFloat = 200
    static let threads: [(String, String, [(Bool, String, String?)])] = [
        ("sam", "Sam", [(false, "Want me to check your balcony door? It still sticks.", "5:41 PM"), (true, "it’s fine. i’ve developed one hell of a left shoulder", nil), (true, "harbor sent me the release. you sold them the memorial audio?", nil), (false, "I mixed it. Half that money was coming to you.", nil), (true, "you signed my name. you even put the little star on the y", nil), (false, "Six weeks behind on rent, May. I’ll send it back.", nil), (true, "i’m still telling them who signed. i’m not losing the new job over this", "8:33 PM"), (false, "That photo of us kissing is still on the lobby wall. We split up in June. Can I take it down?", "8:47 PM")]),
        ("jules", "Jules 🐦", [(false, "i’m sorry i can’t go in that building. i tried. got to the glass and saw the pictures from the fire", "5:28 PM"), (true, "i saw you. go put the soup on. i’ll come home to you", nil), (false, "i watched the end. did the whole town just hear your stupid little snort", "9:19 PM"), (false, "maya?", "9:20 PM")]),
        ("show", "Run of show", [(false, "9:17  White leader. Ruth takes the stage. Maya calls lights from upstairs. Kit brings them up.", "Fri, 4:22 PM"), (false, "Black for the upstairs mic. Red for Maya’s backup if the line dies. Same two buttons on Kit’s light board, at my sound desk and under Ruth’s lectern. First press locks the other two out.", nil)]),
    ]
    private func scroll(_ y: CGFloat) { set.scrolled = max(0, min(y, max(0, set.longest - Self.room))) }
    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 9) { ForEach(Self.threads, id: \.0) { th in
                Button { set.thread = th.0; set.scrolled = 0 } label: { Text(th.1).font(.system(size: 12.5, weight: .semibold)).fixedSize().foregroundStyle(set.thread == th.0 ? Ink.amber : Ink.text).frame(minWidth: 30).frame(height: 44).overlay(alignment: .bottom) { Rectangle().fill(set.thread == th.0 ? Ink.amber : .clear).frame(height: 2).padding(.bottom, 7) } }.accessibilityAddTraits(set.thread == th.0 ? .isSelected : [])
            } }
            .padding(.top, 34)
            Color.clear.frame(height: Self.room).overlay(alignment: .top) {
                VStack(spacing: 5) {
                    ForEach(Array((Self.threads.first { $0.0 == set.thread }?.2 ?? []).enumerated()), id: \.offset) { _, m in
                        if let time = m.2 { Text(time).font(.system(size: 11)).foregroundStyle(Ink.dim).padding(.top, 3) }
                        Text(m.1).font(.system(size: 13.5)).padding(.horizontal, 10).padding(.vertical, 6).background(m.0 ? Color(red: 0.30, green: 0.22, blue: 0.40) : Color(red: 0.17, green: 0.16, blue: 0.19), in: RoundedRectangle(cornerRadius: 13)).frame(maxWidth: 146, alignment: m.0 ? .trailing : .leading).frame(maxWidth: .infinity, alignment: m.0 ? .trailing : .leading)
                    }
                }
                .padding(.horizontal, 7).padding(.bottom, 8).fixedSize(horizontal: false, vertical: true)
                .background(GeometryReader { b in Color.clear.onAppear { set.longest = b.size.height }.onChange(of: b.size.height) { set.longest = b.size.height } })
                .offset(y: -set.scrolled)
            }
            .clipped().contentShape(Rectangle())
            .gesture(DragGesture(minimumDistance: 4).onChanged { if from == nil { from = set.scrolled }; scroll(from! - $0.translation.height) }.onEnded { v in from = nil; scroll(set.scrolled - (v.predictedEndTranslation.height - v.translation.height) * 0.6) })
            .accessibilityScrollAction { e in scroll(set.scrolled + (e == .bottom ? 150 : e == .top ? -150 : 0)) }
            Button { slice.playSeven() } label: {
                HStack(spacing: 9) { Image(systemName: "play.fill").foregroundStyle(Ink.amber); VStack(alignment: .leading, spacing: 0) { Text("Kitchen floor, take 7").font(.system(size: 12.5, weight: .semibold)); Text("Thu, 10:06 PM").font(.system(size: 11.5)).foregroundStyle(Ink.dim) }; Spacer(minLength: 0) }.padding(.horizontal, 10).frame(height: 46).background(Ink.panel, in: RoundedRectangle(cornerRadius: 12))
            }
            .padding(.horizontal, 6)
            Button { slice.page = .tape } label: { Text("The last reel").font(.system(size: 14, weight: .semibold)).foregroundStyle(Ink.amber).frame(maxWidth: .infinity).frame(height: 44) }
        }
    }
}

/// The same buttons as on the glass, in plain letters beside it. For VoiceOver always, for everybody when the glass does not answer.
struct Ordinary: View {
    @ObservedObject var slice: Slice
    @ObservedObject var set: Handset
    let page: Handset.Page
    private func word(_ t: String, _ go: @escaping () -> Void) -> some View {
        Button(action: go) { Text(t).font(.system(.callout, weight: .semibold)).foregroundStyle(Ink.amber).lineLimit(1).minimumScaleFactor(0.75).shadow(color: .black, radius: 2).shadow(color: .black.opacity(0.85), radius: 8).frame(maxWidth: .infinity, minHeight: 46).contentShape(Rectangle()) }.tried(t)
    }
    private func grid<V: View>(_ least: CGFloat, @ViewBuilder _ v: () -> V) -> some View { LazyVGrid(columns: [GridItem(.adaptive(minimum: least), spacing: 2)], spacing: 0, content: v) }
    var body: some View {
        Group {
            switch page {
            case .dash: grid(130) { word("Pick up the phone") { slice.phone() } }
            case .call: grid(130) { word("Call Maya") { set.callMaya() }.disabled(!slice.canCall); if slice.s.rang { word("Put it away") { slice.putAway() } } }
            case .line: grid(130) { word("Hang up") { slice.hangUp() } }
            case .lock: grid(130) { word("Unlock") { set.asking = true }; word("Put it away") { slice.putAway() } }
            case .pad: VStack(spacing: 0) {
                if slice.canGiveUp { word("Enter my birthday") { slice.enterBirthday() } }
                Text("\(slice.digits.count) of 4 numbers").font(.footnote).foregroundStyle(Ink.cream.opacity(0.8)).shadow(color: .black, radius: 4)
                LazyVGrid(columns: Array(repeating: GridItem(.flexible(minimum: 44), spacing: 0), count: 6), spacing: 0) {
                    ForEach(["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"], id: \.self) { d in word(d) { slice.press(d) } }
                    word("⌫") { slice.rub() }.accessibilityLabel("Delete"); word("✕") { slice.putAway() }.accessibilityLabel("Put it away")
                }.disabled(slice.knowing)
            }
            case .ring: grid(130) { word("Answer") { slice.answer() } }
            case .tape: grid(96) {
                word(slice.playing ? "Pause" : "Play") { slice.tapeOpen ? slice.toggle() : slice.tryTape() }; word("Sound before") { slice.jump(-1) }; word("Next sound") { slice.jump(1) }
                word("Messages") { slice.page = .messages }; word("Put it away") { slice.putAway() }
            }
            case .notes: VStack(spacing: 0) {
                if Tried.spoken {
                    ScrollView { VStack(alignment: .leading, spacing: 6) { ForEach(Array((Notes.threads.first { $0.0 == set.thread }?.2 ?? []).enumerated()), id: \.offset) { _, m in Text((m.0 ? "Maya: " : "") + m.1 + (m.2.map { ", " + $0 } ?? "")).font(.callout).foregroundStyle(Ink.cream) } } }.frame(maxHeight: 150)
                }
                grid(96) {
                    ForEach(Notes.threads, id: \.0) { th in word(th.1) { set.thread = th.0; set.scrolled = 0 } }
                    word("Take 7") { slice.playSeven() }; word("The last reel") { slice.page = .tape }; word("Put it away") { slice.putAway() }
                }
            }
            case .pieces: grid(140) { ForEach(slice.exhibits) { e in word(e.words.0) { slice.show(e) }.accessibilityLabel(e.words.0 + ", " + e.words.1) }; word("Not now") { slice.showing = false } }
            }
        }
        .padding(.horizontal, 8).background(RoundedRectangle(cornerRadius: 22).fill(.black.opacity(0.5)).blur(radius: 14)).transition(.opacity)
    }
    /// How much of the picture's foot they take.
    static func high(_ p: Handset.Page) -> CGFloat { switch p { case .pad: 112; case .tape, .notes: 96; case .pieces: 142; default: 50 } }
}
/// VoiceOver and Reduce Motion as the phone has them. On the Mac the touch test may pretend either, or that no hand could be read.
extension Tried {
    private static func says(_ k: String) -> Bool { on && UserDefaults.standard.bool(forKey: k) }
    static var spoken: Bool { UIAccessibility.isVoiceOverRunning || says("spoken") }
    static var calm: Bool { UIAccessibility.isReduceMotionEnabled || says("calm") }
    static var lost: Bool { says("lost") }
}
/// For the touch test on the Mac: where the plain buttons stand. On a phone this is nothing at all.
@MainActor enum Tried { static let on = UserDefaults.standard.string(forKey: "try") != nil; static let look = on && UserDefaults.standard.bool(forKey: "look") ? 0.55 : 0.011, shut = on && UserDefaults.standard.bool(forKey: "shut"); static var frames: [String: CGRect] = [:] }
extension View {
    @ViewBuilder func tried(_ name: String) -> some View { if Tried.on { background(GeometryReader { b in let f = b.frame(in: .global); Color.clear.onAppear { Tried.frames[name] = f }.onChange(of: f) { Tried.frames[name] = f }.onDisappear { Tried.frames[name] = nil } }) } else { self } }
}

/// What there is to play him.
private struct Exhibits: View {
    @ObservedObject var slice: Slice
    private func row(_ e: Slice.Exhibit) -> (String, String) { e.words }
    var body: some View {
        VStack(spacing: 5) {
            Color.clear.frame(height: 32)
            ForEach(slice.exhibits) { e in
                Button { slice.show(e) } label: {
                    HStack(spacing: 6) { VStack(alignment: .leading, spacing: 1) { Text(row(e).0).font(.system(size: 14, weight: .semibold)).lineLimit(1).minimumScaleFactor(0.85); Text(row(e).1).font(.system(size: 12)).foregroundStyle(Ink.soft).lineLimit(1).minimumScaleFactor(0.78) }; Spacer(minLength: 0); Image(systemName: e == .messages ? "message.fill" : "play.fill").font(.system(size: 12)).foregroundStyle(Ink.amber) }
                        .padding(.horizontal, 8).frame(height: 51).background(Ink.panel, in: RoundedRectangle(cornerRadius: 12))
                }
            }
            Spacer(minLength: 0)
            Button { slice.showing = false } label: { Text("Not now").font(.system(size: 14, weight: .semibold)).foregroundStyle(Ink.cream).frame(maxWidth: .infinity).frame(height: 44) }
        }
        .padding(.horizontal, 6)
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
