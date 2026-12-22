import SwiftUI

/// Everything the first fifteen minutes put on the glass, over the rooms and over the city alike.
struct SliceView: View {
    @ObservedObject var slice: Slice
    let city: Bool
    @Environment(\.accessibilityReduceMotion) private var still
    @Environment(\.verticalSizeClass) private var tall
    private var wide: Bool { tall == .compact }

    var body: some View {
        ZStack {
            if slice.black { Color.black.ignoresSafeArea().transition(.opacity) }
            Ripples(count: slice.ripples, side: slice.side, still: still)
            if !slice.black || slice.subtitle != nil { words }
            if !slice.black, slice.screen == .none { corners }
            if slice.choices, slice.screen == .none, !slice.showing { answers }
            if slice.showing { Exhibits(slice: slice).transition(.opacity) }
            if slice.screen == .jules { JulesPhone(slice: slice).frame(maxWidth: .infinity, maxHeight: .infinity, alignment: wide ? .trailing : .bottom).padding(wide ? 14 : 10).transition(still ? .opacity : .move(edge: wide ? .trailing : .bottom).combined(with: .opacity)) }
            if slice.screen == .maya { MayaPhone(slice: slice, wide: wide).transition(still ? .opacity : .move(edge: .bottom).combined(with: .opacity)) }
            if slice.title {
                Text("STILL LOGGED IN").font(.serif(54, .largeTitle)).kerning(5).minimumScaleFactor(0.5).lineLimit(1).foregroundStyle(Ink.cream).padding(30).transition(.opacity)
            }
        }
        .animation(.easeInOut(duration: slice.black ? 0.25 : 1.1), value: slice.black)
        .animation(.easeInOut(duration: 1.6), value: slice.title)
        .animation(.spring(duration: 0.45, bounce: 0.1), value: slice.screen)
        .animation(.easeInOut(duration: 0.25), value: slice.choices)
        .animation(.easeInOut(duration: 0.25), value: slice.showing)
        .sheet(isPresented: $slice.menu) { SlicePause(slice: slice) }
    }

    private var words: some View {
        VStack(spacing: 8) {
            Spacer()
            if let c = slice.caption { Text(c).font(.footnote).foregroundStyle(Ink.cream.opacity(0.85)).padding(.horizontal, 10).padding(.vertical, 4).background(.black.opacity(0.5), in: Capsule()) }
            if let q = slice.subtitle ?? (slice.choices && !slice.showing ? slice.standing : nil), slice.screen != .maya { Said(q: q) }
            else if let h = slice.hint, slice.screen != .maya { Text(h).font(.system(.callout, weight: .medium)).foregroundStyle(Ink.cream.opacity(0.9)).shadow(color: .black, radius: 4).shadow(color: .black.opacity(0.8), radius: 10) }
        }
        .multilineTextAlignment(.center).frame(maxWidth: 520).padding(.horizontal, wide ? 150 : 28)
        .padding(.bottom, slice.choices ? (wide ? 142 : 400) : city ? (wide ? 26 : 168) : 84)
        .frame(maxWidth: .infinity)
        .offset(x: slice.screen == .jules && wide ? -130 : 0).padding(.bottom, slice.screen == .jules && !wide ? 330 : 0)
        .allowsHitTesting(false)
    }

    private var corners: some View {
        VStack {
            HStack {
                Spacer()
                if city { if slice.canPhone { key("iphone.gen1", "Phone") { slice.phone() }.padding(.trailing, wide ? 60 : 0).padding(.top, wide ? 0 : slice.s.beat == .after ? 122 : 62) } } else { key("pause", "Pause") { slice.menu = true } }
            }
            Spacer()
            HStack(alignment: .bottom, spacing: 12) {
                if slice.hasTorch { key(slice.game.hud.torch ? "flashlight.on.fill" : "flashlight.off.fill", slice.game.hud.torch ? "Torch off" : "Torch on") { slice.game.toggleTorch(); slice.objectWillChange.send() } }
                Spacer()
                if slice.line == .calling, slice.screen == .none {
                    key("phone.down.fill", "Hang up", Color(red: 0.72, green: 0.16, blue: 0.14)) { slice.hangUp() }
                } else if slice.canCall, slice.s.beat == .marlow { key("phone.fill", "Call Maya", Color(red: 0.16, green: 0.46, blue: 0.25)) { slice.call() } }
                if slice.canPhone, !city { key("iphone.gen1", "Phone") { slice.phone() } }
            }
            .padding(.bottom, city ? (wide ? 150 : 214) : 0)
        }
        .padding(.horizontal, 18).padding(.vertical, 10)
    }
    private func key(_ icon: String, _ name: String, _ back: Color = .black.opacity(0.38), _ go: @escaping () -> Void) -> some View {
        Button(action: go) { Image(systemName: icon).font(.system(size: 18, weight: .medium)).foregroundStyle(Ink.cream.opacity(0.94)).frame(width: 52, height: 52).background(back, in: Circle()) }.accessibilityLabel(name)
    }

    /// Three answers to anything. They wait.
    private var answers: some View {
        let row = Group {
            Reply("Let it go") { slice.choose(.go) }
            Reply("Press") { slice.choose(.press) }
            Reply("Play it to him") { slice.choose(.play) }
        }
        return Group { if wide { HStack(spacing: 8) { row }.frame(maxWidth: 456) } else { VStack(spacing: 8) { row }.frame(width: 210) } }      // clear of the wheel and of the pedals
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottom).padding(.bottom, wide ? 84 : 226).padding(.trailing, 6).transition(.opacity)
    }
}

private struct Reply: View {
    let text: String, go: () -> Void
    init(_ t: String, _ g: @escaping () -> Void) { (text, go) = (t, g) }
    var body: some View {
        Button(action: go) {
            Text(text).font(.system(.body, weight: .semibold)).foregroundStyle(Ink.cream).lineLimit(1).minimumScaleFactor(0.8).padding(.horizontal, 12).frame(maxWidth: .infinity, minHeight: 50)
                .background(.black.opacity(0.62), in: Capsule()).overlay(Capsule().stroke(Ink.cream.opacity(0.4)))
        }
    }
}

struct Said: View {
    let q: Slice.Subtitle
    var body: some View {
        (Text(q.who.isEmpty || q.who == "Jules" ? "" : q.who + "   ").font(.system(.footnote, weight: .bold)).foregroundColor(Ink.amber) + Text(q.text).font(.system(.title3, weight: .medium)).foregroundColor(Ink.cream))
            .shadow(color: .black, radius: 2).padding(.horizontal, 12).padding(.vertical, 6).background(.black.opacity(0.5), in: RoundedRectangle(cornerRadius: 8)).fixedSize(horizontal: false, vertical: true)
    }
}

/// What there is to play him.
private struct Exhibits: View {
    @ObservedObject var slice: Slice
    private func row(_ e: Slice.Exhibit) -> (String, String) {
        switch e {
        case .fall: return ("9:12 PM", "The balcony")
        case .back: return ("9:13 PM", "Someone comes back in")
        case .speakers: return ("9:17 PM", "“All right, Kit.”")
        case .messages: return ("Their messages", "Tonight, before the show")
        case .voicemail: return ("Her voicemail", "“Shh.”")
        }
    }
    var body: some View {
        ZStack {
            Color.black.opacity(0.55).ignoresSafeArea().onTapGesture { slice.showing = false }
            ScrollView {
                VStack(spacing: 8) {
                    ForEach(slice.exhibits) { e in
                        Button { slice.show(e) } label: {
                            HStack { VStack(alignment: .leading, spacing: 2) { Text(row(e).0).font(.system(.body, weight: .semibold)); Text(row(e).1).font(.footnote).foregroundStyle(Ink.dim) }; Spacer(); Image(systemName: e == .messages ? "message.fill" : "play.fill").foregroundStyle(Ink.amber) }
                                .foregroundStyle(Ink.text).padding(.horizontal, 16).frame(minHeight: 56).background(Ink.panel, in: RoundedRectangle(cornerRadius: 14))
                        }
                    }
                    Button("Not now") { slice.showing = false }.font(.system(.body, weight: .medium)).foregroundStyle(Ink.cream).frame(minHeight: 48)
                }
                .frame(maxWidth: 400).padding(20).frame(maxWidth: .infinity)
            }
            .scrollBounceBehavior(.basedOnSize).defaultScrollAnchor(.center)
        }
    }
}

// MARK: - Jules's phone, at six percent

private struct JulesPhone: View {
    @ObservedObject var slice: Slice
    private var clock: String { slice.s.declined ? "11:09" : slice.s.rang ? "11:08" : "11:07" }
    var body: some View {
        VStack(spacing: 0) {
            HStack { Text(clock); Spacer(); Text("\(slice.s.battery)%").foregroundStyle(Color(red: 1, green: 0.42, blue: 0.36)); Image(systemName: "battery.0percent").foregroundStyle(Color(red: 1, green: 0.42, blue: 0.36)) }
                .font(.system(.caption, weight: .semibold)).padding(.horizontal, 20).padding(.top, 12).padding(.bottom, 8)
            if slice.line == .idle { recents } else { calling }
        }
        .foregroundStyle(Ink.text).frame(maxWidth: 330).frame(height: 372)
        .background(LinearGradient(colors: [Color(red: 0.07, green: 0.08, blue: 0.11), .black], startPoint: .top, endPoint: .bottom), in: RoundedRectangle(cornerRadius: 34))
        .overlay(RoundedRectangle(cornerRadius: 34).stroke(Color(white: 0.24), lineWidth: 2)).shadow(color: .black.opacity(0.7), radius: 24)
    }
    private var recents: some View {
        VStack(spacing: 0) {
            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    item("Maya", slice.s.rang ? (slice.s.declined ? "Call declined" : "Outgoing") : "Outgoing", slice.s.rang ? "now" : "11:05 PM", "phone.arrow.up.right")
                    item("Maya", "Outgoing", "11:02 PM", "phone.arrow.up.right")
                    item("Officer Pruitt", "I’m so sorry for your loss. Call me on this number at any hour.", "10:36 PM", "message")
                    item("Mom", "Missed call", "10:22 PM", "phone.arrow.down.left", red: true)
                }
            }
            Button { slice.call() } label: {
                Label("Call Maya", systemImage: "phone.fill").font(.system(.title3, weight: .semibold)).foregroundStyle(.white).frame(maxWidth: .infinity, minHeight: 54).background(Color(red: 0.16, green: 0.52, blue: 0.28), in: Capsule())
            }
            .disabled(!slice.canCall).padding(.horizontal, 18).padding(.top, 8)
            HStack {
                if slice.window { Button(slice.wound ? "Close the window" : "Wind the window down") { slice.wind() } } else { Spacer() }
                Spacer()
                if slice.s.rang { Button("Put it away") { slice.screen = .none } }
            }
            .font(.system(.footnote, weight: .semibold)).foregroundStyle(Ink.amber).frame(minHeight: 44).padding(.horizontal, 22)
        }
    }
    private func item(_ who: String, _ what: String, _ when: String, _ icon: String, red: Bool = false) -> some View {
        HStack(alignment: .top, spacing: 12) {
            Image(systemName: icon).font(.footnote).foregroundStyle(Ink.dim).frame(width: 18).padding(.top, 3)
            VStack(alignment: .leading, spacing: 2) { Text(who).font(.system(.body, weight: .semibold)).foregroundStyle(red ? Color(red: 1, green: 0.42, blue: 0.36) : Ink.text); Text(what).font(.footnote).foregroundStyle(Ink.dim).fixedSize(horizontal: false, vertical: true) }
            Spacer()
            Text(when).font(.caption).foregroundStyle(Ink.dim).padding(.top, 3)
        }
        .padding(.horizontal, 18).padding(.vertical, 9).accessibilityElement(children: .combine)
    }
    private var calling: some View {
        VStack(spacing: 6) {
            Spacer()
            Fill(name: "maya", side: 300).frame(width: 92, height: 92).clipShape(Circle())
            Text("Maya").font(.system(.title, weight: .semibold))
            Text(slice.line == .declined ? "Call declined" : slice.subtitle?.who == "Maya" ? "Voicemail" : "calling…").font(.callout).foregroundStyle(slice.line == .declined ? Color(red: 1, green: 0.42, blue: 0.36) : Ink.dim)
            Spacer()
            Button { slice.hangUp() } label: { Image(systemName: "phone.down.fill").font(.title2).foregroundStyle(.white).frame(width: 66, height: 66).background(Color(red: 0.78, green: 0.17, blue: 0.15), in: Circle()) }
                .accessibilityLabel("Hang up").opacity(slice.line == .declined ? 0 : 1).padding(.bottom, 24)
        }
    }
}

// MARK: - Maya's

private struct MayaPhone: View {
    @ObservedObject var slice: Slice
    let wide: Bool
    var body: some View {
        ZStack {
            Color.black.opacity(slice.s.unlocked || slice.incoming ? 0.80 : 1).ignoresSafeArea()      // the room, or the city, stays there behind it
            if slice.incoming { ringing } else if !slice.s.unlocked { Lock(slice: slice, wide: wide) } else if slice.page == .tape { Tape(slice: slice, wide: wide) } else { Notes(slice: slice) }
        }
        .foregroundStyle(Ink.text)
        .overlay(alignment: .topTrailing) {
            if !slice.incoming { Button { slice.screen = .none } label: { Image(systemName: "chevron.down").font(.system(size: 17, weight: .semibold)).foregroundStyle(Ink.cream).frame(width: 50, height: 50) }.accessibilityLabel("Put the phone down").padding(.trailing, 10) }
        }
        .accessibilityAction(.escape) { if !slice.incoming { slice.screen = .none } }
    }
    private var ringing: some View {
        VStack(spacing: 8) {
            Spacer()
            Fill(name: "sam", side: 400).frame(width: 120, height: 120).clipShape(Circle())
            Text("Sam").font(.system(.largeTitle, weight: .semibold))
            Text(slice.picked ? "connected" : "is calling").foregroundStyle(Ink.dim)
            Spacer()
            if let q = slice.subtitle { Said(q: q).padding(.horizontal, 30) }
            if !slice.picked {
                Button { slice.answer() } label: { Label("Answer", systemImage: "phone.fill").font(.system(.title3, weight: .semibold)).foregroundStyle(.white).frame(width: 220, height: 58).background(Color(red: 0.16, green: 0.52, blue: 0.28), in: Capsule()) }.padding(.bottom, 30)
            }
        }
    }
}

private struct Lock: View {
    @ObservedObject var slice: Slice
    let wide: Bool
    @State private var asking = UserDefaults.standard.bool(forKey: "pad")
    var body: some View {
        ZStack {
            GeometryReader { b in
                ZStack {
                    if wide { Fill(name: "birthday", side: 400).frame(width: b.size.width, height: b.size.height).clipped().blur(radius: 40).overlay(Color.black.opacity(0.62)) }
                    Fill(name: "birthday", side: 1200).frame(width: wide ? min(430, b.size.width) : b.size.width, height: wide ? 640 : b.size.height, alignment: .top).frame(height: b.size.height, alignment: .top).clipped()
                }
                .frame(width: b.size.width, height: b.size.height).overlay(Color.black.opacity(asking ? 0.66 : 0.16))
            }.ignoresSafeArea()
            if asking { pad } else {
                VStack(spacing: 10) {
                    Text("11:21").font(.system(size: 74, weight: .semibold, design: .rounded)).padding(.top, wide ? 4 : 60)
                    Spacer()
                    let two = Group {
                        notice("Jules 🐦", "\(max(4, 3 + slice.s.calls)) missed calls", "now")
                        notice("Missed call", "No name", "11:00 PM")
                    }
                    if wide { HStack(spacing: 10) { two } } else { two }
                    Text("Tap to unlock").font(.footnote).foregroundStyle(.white.opacity(0.85)).padding(.vertical, 14)
                }
                .padding(.horizontal, 22).frame(maxWidth: wide ? 640 : 420)
                .contentShape(Rectangle()).onTapGesture { withAnimation { asking = true } }.accessibilityAction(named: "Unlock") { asking = true }
            }
        }
        .onAppear { if slice.tries > 0 { asking = true } }                              // back from looking for the number: straight to the numbers
    }
    private func notice(_ a: String, _ b: String, _ c: String) -> some View {
        HStack { VStack(alignment: .leading) { Text(a).font(.system(.body, weight: .semibold)); Text(b).font(.footnote) }; Spacer(); Text(c).font(.caption) }
            .padding(14).background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 18)).accessibilityElement(children: .combine)
    }
    private var pad: some View {
        let dots = VStack(spacing: 16) {
            Text(slice.knowing || slice.tries == 0 ? "Enter passcode" : "Wrong passcode").font(.system(.title3, weight: .medium))
            HStack(spacing: 20) { ForEach(0..<4, id: \.self) { i in Circle().fill(i < slice.digits.count ? .white : .clear).overlay(Circle().stroke(.white, lineWidth: 1.5)).frame(width: 14, height: 14) } }
                .accessibilityElement().accessibilityLabel("\(slice.digits.count) of 4 numbers")
            Group { if let q = slice.subtitle { Said(q: q) } else { Text(slice.hint ?? "").font(.callout) } }.multilineTextAlignment(.center).frame(maxWidth: 280, minHeight: 60)
            if slice.canGiveUp { Button("Enter my birthday") { slice.enterBirthday() }.font(.system(.body, weight: .semibold)).foregroundStyle(.white).padding(.horizontal, 20).frame(minHeight: 48).background(.white.opacity(0.2), in: Capsule()) }
        }
        let k: CGFloat = wide ? 58 : 74
        let keys = VStack(spacing: wide ? 8 : 14) {
            ForEach([["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["", "0", "⌫"]], id: \.self) { r in
                HStack(spacing: wide ? 14 : 22) { ForEach(r, id: \.self) { d in
                    if d.isEmpty { Color.clear.frame(width: k, height: k) }
                    else { Button { d == "⌫" ? slice.rub() : slice.press(d) } label: { Text(d).font(.system(size: 30, weight: .regular)).frame(width: k, height: k).background(.white.opacity(d == "⌫" ? 0 : 0.18), in: Circle()) }.accessibilityLabel(d == "⌫" ? "Delete" : d) }
                } }
            }
        }
        return Group { if wide { HStack(spacing: 60) { dots; keys } } else { VStack(spacing: 26) { dots; keys } } }.disabled(slice.knowing)
    }
}

private struct Tape: View {
    @ObservedObject var slice: Slice
    let wide: Bool
    var body: some View {
        VStack(spacing: wide ? 8 : 14) {
            VStack(spacing: 2) {
                Text("The last reel").font(.system(.headline))
                Text("1:58:11  •  Ended by incoming call").font(.footnote).foregroundStyle(Ink.dim)
            }
            if !wide { Spacer(minLength: 0) }
            Text(slice.maya.clock(slice.t)).font(.system(.title, design: .monospaced, weight: .medium)).monospacedDigit()
            ReelWave(maya: slice.maya, t: slice.t).frame(minHeight: 60, maxHeight: wide ? .infinity : 150)
            Group {
                if let q = slice.subtitle { Said(q: q) } else if let l = slice.maya.line(at: slice.t), slice.playing { Said(q: .init(who: l.who, text: l.text)) } else if let h = slice.hint { Text(h).font(.callout).foregroundStyle(Ink.cream) } else { Color.clear }
            }
            .multilineTextAlignment(.center).frame(height: wide ? 44 : 60)
            if !wide { Spacer(minLength: 0) }
            Whole(maya: slice.maya, t: slice.t, move: { slice.seek($0) }, end: { slice.dropped() }).frame(height: wide ? 46 : 54)
                .overlay(alignment: .trailing) { if slice.reach < slice.maya.length, slice.tapeOpen { GeometryReader { b in Rectangle().fill(.black.opacity(0.35)).frame(width: b.size.width * (1 - slice.reach / slice.maya.length)).frame(maxWidth: .infinity, alignment: .trailing) }.allowsHitTesting(false) } }
            ZStack {
                HStack(spacing: 34) {
                    Button { slice.jump(-1) } label: { Image(systemName: "backward.end.fill").frame(width: 50, height: 50) }.accessibilityLabel("The sound before")
                    Button { slice.tapeOpen ? slice.toggle() : slice.tryTape() } label: { Image(systemName: slice.playing ? "pause.fill" : "play.fill").font(.system(size: 26)).foregroundStyle(.black).frame(width: wide ? 60 : 70, height: wide ? 60 : 70).background(Ink.amber, in: Circle()) }.accessibilityLabel(slice.playing ? "Pause" : "Play")
                    Button { slice.jump(1) } label: { Image(systemName: "forward.end.fill").frame(width: 50, height: 50) }.accessibilityLabel("The next sound")
                }
                .font(.system(size: 20))
                if wide { messages.frame(maxWidth: .infinity, alignment: .trailing) }
            }
            if !wide { messages }
        }
        .padding(.horizontal, 22).padding(.vertical, wide ? 6 : 12).frame(maxWidth: 640)
        .onReceive(NotificationCenter.default.publisher(for: .nextSound)) { slice.jump($0.object as? Int ?? 1) }
    }
    private var messages: some View { Button("Messages") { slice.page = .messages }.font(.system(.footnote, weight: .semibold)).foregroundStyle(Ink.amber).frame(minHeight: 44) }
}

/// The parts of her phone that matter tonight.
private struct Notes: View {
    @ObservedObject var slice: Slice
    private struct Bubble: Identifiable { let id = UUID(), mine: Bool, text: String, time: String? }
    @State private var open = "sam"
    private static let threads: [(String, String, [(Bool, String, String?)])] = [
        ("sam", "Sam", [(false, "Want me to check your balcony door? It still sticks.", "5:41 PM"), (true, "it’s fine. i’ve developed one hell of a left shoulder", nil), (true, "harbor sent me the release. you sold them the memorial audio?", nil), (false, "I mixed it. Half that money was coming to you.", nil), (true, "you signed my name. you even put the little star on the y", nil), (false, "Six weeks behind on rent, May. I’ll send it back.", nil), (true, "i’m still telling them who signed. i’m not losing the new job over this", "8:33 PM"), (false, "That photo of us kissing is still on the lobby wall. We split up in June. Can I take it down?", "8:47 PM")]),
        ("jules", "Jules 🐦", [(false, "i’m sorry i can’t go in that building. i tried. got to the glass and saw the pictures from the fire", "5:28 PM"), (true, "i saw you. go put the soup on. i’ll come home to you", nil), (false, "i watched the end. did the whole town just hear your stupid little snort", "9:19 PM"), (false, "maya?", "9:20 PM")]),
        ("show", "Run of show", [(false, "9:17  White leader. Ruth takes the stage. Maya calls lights from upstairs. Kit brings them up.", "Fri, 4:22 PM"), (false, "Black for the upstairs mic. Red for Maya’s backup if the line dies. Same two buttons on Kit’s light board, at my sound desk and under Ruth’s lectern. First press locks the other two out.", nil)]),
    ]
    var body: some View {
        VStack(spacing: 10) {
            HStack(spacing: 8) { ForEach(Self.threads, id: \.0) { th in
                Button(th.1) { open = th.0 }.font(.system(.footnote, weight: .semibold)).foregroundStyle(open == th.0 ? .black : Ink.text).padding(.horizontal, 12).frame(minHeight: 44).background(open == th.0 ? Ink.amber : Ink.panel, in: Capsule())
            } }
            .padding(.trailing, 44)
            ScrollView {
                VStack(spacing: 7) {
                    ForEach(Array((Self.threads.first { $0.0 == open }?.2 ?? []).enumerated()), id: \.offset) { _, m in
                        if let time = m.2 { Text(time).font(.caption2).foregroundStyle(Ink.dim).padding(.top, 6) }
                        Text(m.1).font(.body).padding(.horizontal, 14).padding(.vertical, 9).background(m.0 ? Color(red: 0.24, green: 0.19, blue: 0.34) : Ink.panel, in: RoundedRectangle(cornerRadius: 18))
                            .frame(maxWidth: 420, alignment: m.0 ? .trailing : .leading).frame(maxWidth: .infinity, alignment: m.0 ? .trailing : .leading).fixedSize(horizontal: false, vertical: true)
                    }
                }
                .padding(.horizontal, 6)
            }
            if let q = slice.subtitle { Said(q: q) }
            Button { slice.playSeven() } label: {
                HStack { Image(systemName: "play.fill").foregroundStyle(Ink.amber); VStack(alignment: .leading) { Text("Kitchen floor, take 7").font(.system(.body, weight: .semibold)); Text("Thu, 10:06 PM").font(.footnote).foregroundStyle(Ink.dim) }; Spacer() }
                    .padding(.horizontal, 16).frame(minHeight: 56).background(Ink.panel, in: RoundedRectangle(cornerRadius: 14))
            }
            Button("The last reel") { slice.page = .tape }.font(.system(.footnote, weight: .semibold)).foregroundStyle(Ink.amber).frame(minHeight: 44)
        }
        .padding(.horizontal, 18).padding(.vertical, 8).frame(maxWidth: 620)
    }
}

// MARK: - Pause

struct SlicePause: View {
    @ObservedObject var slice: Slice
    @Environment(\.dismiss) private var dismiss
    @State private var settings = false
    var body: some View {
        NavigationStack {
            List {
                Section { Text(slice.what) } header: { Text("Now") }
                Section {
                    Button("Settings") { settings = true }
                    Button("Back to the title") { dismiss(); slice.stage?.leaveSlice() }
                } footer: { Text("Your place is saved as you go.") }
            }
            .navigationTitle("Paused").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
            .navigationDestination(isPresented: $settings) { if let g = slice.stage { SettingsForm(stage: g, game: slice.game) } }
        }
        .tint(Ink.amber).presentationDetents([.medium, .large])
    }
}

/// The rooms, with this story's screens over them.
struct SliceRooms: View {
    @ObservedObject var slice: Slice
    @ObservedObject var hud: Hud
    var body: some View {
        GeometryReader { box in
            ZStack {
                if slice.screen != .maya { Dots(hud: hud, box: box) { slice.game.tap($0) } }
                SliceView(slice: slice, city: false)
                if hud.loading { ProgressView().tint(Ink.cream) }
            }
        }
    }
}
