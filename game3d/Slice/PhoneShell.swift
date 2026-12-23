import SwiftUI
import UIKit

/// A value that goes where it is sent the way a well-made drawer does: quick, soft at the end, never past it.
struct Glide {
    var at: CGFloat, goal: CGFloat, speed: CGFloat = 0, stiff: CGFloat
    init(_ v: CGFloat, stiff k: CGFloat = 17) { at = v; goal = v; stiff = k }
    var moves: Bool { at != goal || speed != 0 }
    mutating func step(_ dt: CGFloat) {
        guard moves else { return }
        let d = at - goal, b = speed + stiff * d, e = exp(-stiff * dt)
        at = goal + (d + b * dt) * e; speed = (speed - b * stiff * dt) * e
        if abs(at - goal) < 0.002, abs(speed) < 0.02 { at = goal; speed = 0 }
    }
    mutating func set(_ v: CGFloat) { at = v; goal = v; speed = 0 }
    /// Held by a finger: it is where the finger says.
    mutating func hold(_ v: CGFloat) { at = v; speed = 0 }
}

/// How one phone behaves: what is open, how it slides, and what a finger does to it. It knows nothing of the world the phone lies in; places are in points of its glass.
/// The pages draw what stands here and tell it, by `Key` and `Scroller`, what on them can be touched.
@MainActor final class Shell: ObservableObject {
    enum App: String, CaseIterable { case phone, messages, recorder, mail, clock, calendar, weather, photos, camera, maps, music, notes, sums, web, settings
        var name: String { self == .sums ? "Calculator" : rawValue.prefix(1).uppercased() + rawValue.dropFirst() }
    }
    enum Act { case tap(() -> Void), drag((CGPoint) -> Void, (CGPoint) -> Void, () -> Void), area }
    struct Spot { var id: String, name: String, layer: String, area: String?, on: Bool, rect: CGRect, act: Act }
    struct Banner { var app: App, title: String, text: String, go: (() -> Void)? }
    static let size = Handset.glass

    // where things are
    private(set) var app = App.phone { didSet { turnedTo() } }
    var front: Glide { didSet { turnedTo() } }                                        // 0 the home screen, 1 the app
    var drift = (x: Glide(0), y: Glide(0))                  // the app's card in the finger's hand
    var deep: [App: Glide] = [:] { didSet { turnedTo() } }                            // 0 an app's list, 1 what was opened from it
    var lock: Glide { didSet { turnedTo() } }
    var pad = Glide(0) { didSet { turnedTo() } }
    var sheet = Glide(0) { didSet { turnedTo() } }
    var call = Glide(0, stiff: 14) { didSet { turnedTo() } }
    var drop = Glide(0)
    var tab = "recents", thread = "", sum = Sum()
    private(set) var banner: Banner?, bannerLeft: CGFloat = 0
    /// The call goes on, but its page has been pushed aside.
    private(set) var aside = false
    private var scrolls: [String: (y: CGFloat, speed: CGFloat, most: CGFloat, seen: CGFloat)] = [:]

    // what it is told and what it tells
    var wide = false                                        // on its side: x runs along the long edge
    var still = false                                       // nothing slides
    var changed: () -> Void = {}, moved: (App, Bool) -> Void = { _, _ in }, opened: () -> Void = {}, leave: () -> Void = {}, shut: () -> Void = {}, click: (Bool) -> Void = { _ in }
    var spots: [Spot] = []
    private(set) var pressed: String?
    /// Touches that met nothing at all, one after another.
    private(set) var missed = 0
    /// Touches that did something. Who has managed that needs no second set of buttons.
    private(set) var worked = 0
    /// A grey button was pressed: the page shakes its head, and somebody may say why.
    private(set) var no: CGFloat = 0
    var refused: (String) -> Void = { _ in }
    /// What the last touch came down on, for the tests.
    private(set) var met = ""

    init(locked: Bool, app: App) { lock = Glide(locked ? 1 : 0); self.app = app; front = Glide(1) }

    /// Which page a finger meets.
    var layer: String {
        if wide { return "wide" }
        if call.goal > 0.5 { return "call" }
        if sheet.goal > 0.5 { return "sheet" }
        if lock.goal > 0.5 { return pad.goal > 0.5 ? "pad" : "lock" }
        return front.goal > 0.5 ? (depth(app).goal > 0.5 ? "deep " : "list ") + app.rawValue : "home"
    }
    func depth(_ a: App) -> Glide { deep[a] ?? Glide(0) }
    /// All of it that can be seen, for `Handset.want`.
    func sign(_ h: inout Hasher) {
        h.combine(app); h.combine(wide); h.combine(tab); h.combine(thread); h.combine(aside); h.combine(sum.shown); h.combine(pressed); h.combine(no); h.combine(layer); h.combine(banner?.title); h.combine(banner?.text)
        for g in [front, drift.x, drift.y, lock, pad, sheet, call, drop] { h.combine(g.at) }
        for a in App.allCases { h.combine(deep[a]?.at) }
        for k in scrolls.keys.sorted() { let s = scrolls[k]!; h.combine(k); h.combine(s.y); h.combine(s.most); h.combine(s.seen) }
    }
    /// Nothing on it slides, and no finger holds it.
    var rests: Bool { finger == nil && pressed == nil && no == 0 && ![front, drift.x, drift.y, lock, pad, sheet, call, drop].contains { $0.moves } && !deep.values.contains { $0.moves } && !scrolls.values.contains { $0.speed != 0 } }
    /// For the test: who turned the page.
    static var turned: ((String, String, [String]) -> Void)?
    private var shown = ""
    private func turnedTo() { guard let t = Self.turned else { return }; let l = layer; if l != shown { t(shown, l, Thread.callStackSymbols); shown = l } }

    // MARK: going somewhere

    func open(_ a: App, deep d: Bool? = nil, at once: Bool = false) {
        if a != app, front.at > 0.5, !once { front.set(0) }
        app = a; front.goal = 1; drift = (Glide(0), Glide(0))
        if let d { var g = depth(a); if front.at < 0.3 || once { g.set(d ? 1 : 0) } else { g.goal = d ? 1 : 0 }; deep[a] = g }
        if once || still { front.set(1) }
        told()
    }
    func go(_ d: Bool) { var g = depth(app); g.goal = d ? 1 : 0; if still { g.set(g.goal) }; deep[app] = g; told() }
    func home() { front.goal = 0; if still { front.set(0) }; told() }
    func hide(_ on: Bool) { aside = on; changed() }
    func notify(_ b: Banner, for seconds: CGFloat = 4) { banner = b; bannerLeft = seconds; drop.goal = 1; if still { drop.set(1) }; changed() }
    func unnotify() { bannerLeft = 0; drop.goal = 0; changed() }
    private func told() { moved(app, front.goal > 0.5 && depth(app).goal > 0.5); changed() }

    // MARK: lists

    func y(_ id: String) -> CGFloat { scrolls[id]?.y ?? 0 }
    func rolls(_ id: String) -> Bool { (scrolls[id]?.speed ?? 0) != 0 }
    func share(_ id: String) -> (CGFloat, CGFloat)? { guard let s = scrolls[id], s.most > s.seen + 2 else { return nil }; return (max(0, min(1, s.y / (s.most - s.seen))), s.seen / s.most) }
    func measured(_ id: String, _ most: CGFloat, _ seen: CGFloat) { var s = scrolls[id] ?? (0, 0, most, seen); s.most = most; s.seen = seen; scrolls[id] = s }
    func scroll(_ id: String, to v: CGFloat) { guard var s = scrolls[id] else { scrolls[id] = (v, 0, 9999, 0); return }; s.y = max(0, min(v, max(0, s.most - s.seen))); s.speed = 0; scrolls[id] = s; changed() }

    // MARK: time

    func step(_ dt: CGFloat) {
        var any = false
        func one(_ g: inout Glide) { if g.moves, !(finger != nil && driven) { if still { g.set(g.goal) } else { g.step(dt) }; any = true } }
        one(&front); one(&drift.x); one(&drift.y); one(&lock); one(&pad); one(&sheet); one(&call); one(&drop)
        for a in deep.keys { one(&deep[a]!) }
        if bannerLeft > 0 { bannerLeft -= dt; if bannerLeft <= 0 { drop.goal = 0; any = true } }
        for (k, s) in scrolls where finger == nil || area != k {
            var s = s; let end = max(0, s.most - s.seen), over = s.y < 0 ? s.y : s.y > end ? s.y - end : 0
            guard s.speed != 0 || over != 0 else { continue }
            if over != 0 { s.y -= over * (1 - exp(-dt * 13)); s.speed *= exp(-dt * 20) }
            s.y += s.speed * dt; s.speed *= exp(-dt * 2.6)
            if still { s.speed = 0 }
            if abs(s.speed) < 5 { s.speed = 0; if over != 0, abs(over) < 0.4 { s.y -= over } }
            scrolls[k] = s; any = true
        }
        if no > 0 { no = max(0, no - dt / 0.36); any = true }
        if any { changed() }
    }

    // MARK: a finger

    private enum Doing { case waiting(Spot?), scrolling, dragging((CGPoint) -> Void, () -> Void), homing, backing, unlocking, sheeting, banning, none }
    private(set) var finger: CGPoint?
    private var doing = Doing.none, start = CGPoint.zero, from: CGFloat = 0, area: String?, trail: [(CGPoint, Double)] = []
    private var driven: Bool { switch doing { case .homing, .backing, .unlocking, .sheeting, .banning: true; default: false } }
    private var room: CGSize { wide ? CGSize(width: Self.size.height, height: Self.size.width) : Self.size }
    private func turned(_ r: CGRect) -> CGRect { wide ? CGRect(x: r.minY, y: Self.size.width - r.maxX, width: r.height, height: r.width) : r }
    /// Upright page to what the reader sees.
    private func turned(_ p: CGPoint) -> CGPoint { wide ? CGPoint(x: p.y, y: Self.size.width - p.x) : p }

    private func spot(_ p: CGPoint, _ grow: CGFloat) -> Spot? {
        let l = layer, here = spots.filter { $0.layer == l || $0.layer == "bar" }
        func inside(_ s: Spot, _ g: CGFloat) -> Bool { guard s.on, turned(s.rect).insetBy(dx: -g, dy: -g).contains(p) else { return false }; if let a = s.area, let v = here.first(where: { $0.id == a }) { return turned(v.rect).contains(p) }; return true }
        func real(_ s: Spot) -> Bool { if case .area = s.act { return false }; return true }
        if let s = here.last(where: { real($0) && inside($0, 0) }) { return s }
        if let s = here.last(where: { real($0) && !$0.on && turned($0.rect).contains(p) }) { return s }                 // a grey one keeps its touch to itself, and answers
        // a thumb is wider than a small button: the nearest one within reach has it
        return here.filter { real($0) && inside($0, grow) }.min { a, b in let q = turned(a.rect), r = turned(b.rect); return hypot(q.midX - p.x, q.midY - p.y) < hypot(r.midX - p.x, r.midY - p.y) }
    }
    func down(_ raw: CGPoint, _ time: Double) {
        let p = turned(raw), l = layer
        finger = p; start = p; trail = [(p, time)]
        let here = spots.filter { $0.layer == l || $0.layer == "bar" }
        area = here.last { if case .area = $0.act { return turned($0.rect).contains(p) }; return false }?.id
        let rolling = area.map { abs(scrolls[$0]?.speed ?? 0) > 60 } ?? false
        if let a = area { scrolls[a]?.speed = 0; from = scrolls[a]?.y ?? 0 }
        let s = rolling ? nil : spot(p, 7)                                                   // the first touch on a running list only stops it
        doing = .waiting(s); pressed = nil; met = String(format: "%@ at %.0f, %.0f", s?.id ?? "nothing", p.x, p.y)
        if let s, s.on { if case .tap = s.act { pressed = s.id } else if case .drag(let a, let b, let c) = s.act, p.y < room.height - 18, p.x > 14 || wide { a(CGPoint(x: p.x - turned(s.rect).minX, y: p.y - turned(s.rect).minY)); let r = turned(s.rect); doing = .dragging({ b(CGPoint(x: $0.x - r.minX, y: $0.y - r.minY)) }, c) } }
        changed()
    }
    func move(_ raw: CGPoint, _ time: Double) {
        guard finger != nil else { return }
        let p = turned(raw), dx = p.x - start.x, dy = p.y - start.y, h = room.height
        finger = p; trail.append((p, time)); trail.removeAll { time - $0.1 > 0.09 }
        switch doing {
        case .waiting(let s):
            guard hypot(dx, dy) > 7 else { return }
            let l = layer, up = dy < 0 && abs(dy) > abs(dx)
            if start.y > h - 26, up, l == "wide" || l == "call" || l == "home" || l.hasPrefix("list") || l.hasPrefix("deep") { doing = .homing }
            else if start.x < 20, dx > abs(dy), l.hasPrefix("deep") { doing = .backing }
            else if l == "lock", up { doing = .unlocking }
            else if l == "sheet", dy > abs(dx) { doing = .sheeting }
            else if drop.goal > 0.5, start.y < 74, up { doing = .banning }
            else if area != nil, abs(dy) > abs(dx) * 0.8 { doing = .scrolling }
            else if let s, turned(s.rect).insetBy(dx: -12, dy: -12).contains(p) { return }                  // still on the button: a thumb rolls
            else { doing = .none }
            pressed = nil; move(raw, time)
        case .scrolling:
            guard let a = area, var s = scrolls[a] else { return }
            let end = max(0, s.most - s.seen), want = from - dy
            s.y = want < 0 ? want * 0.45 : want > end ? end + (want - end) * 0.45 : want; scrolls[a] = s
        case .dragging(let b, _): b(p)
        case .homing where layer == "wide" || layer == "home": break
        case .homing where layer == "call": call.hold(max(0, min(1, 1 + dy / h)))
        case .homing: front.hold(max(0.42, min(1, 1 + dy / h * 1.15))); drift.x.hold(dx * 0.55); drift.y.hold(dy * 0.30)
        case .backing: deep[app]?.hold(max(0, min(1, 1 - dx / room.width)))
        case .unlocking: lock.hold(max(0.35, min(1, 1 + dy / h)))
        case .sheeting: sheet.hold(max(0, min(1, 1 - dy / 260)))
        case .banning: drop.hold(max(0, min(1, 1 + dy / 60)))
        case .none: break
        }
        changed()
    }
    /// ok: the finger was lifted, not taken away.
    func up(_ raw: CGPoint?, _ time: Double, ok: Bool = true) {
        guard finger != nil else { return }
        if let raw { move(raw, time) }
        let p = finger!, was = doing, t0 = trail.first ?? (p, time), dt = max(0.012, time - t0.1), v = CGPoint(x: (p.x - t0.0.x) / dt, y: (p.y - t0.0.y) / dt), l = layer
        finger = nil; doing = .none; pressed = nil
        let sign: CGFloat = trail.count > 1 && time - (trail.last?.1 ?? time) < 0.08 ? 1 : 0, vy = v.y * sign, vx = v.x * sign
        switch was {
        case .waiting(let s):
            guard ok else { break }
            if let s, !s.on { missed = 0; no = 1; click(false); refused(s.id) }
            else if let s, case .tap(let go) = s.act { missed = 0; worked += 1; click(true); go() } else if area == nil { missed += 1 }
        case .scrolling: if ok, let a = area { scrolls[a]?.speed = abs(vy) > 40 ? -max(-2400, min(2400, vy)) : 0 }; missed = 0
        case .dragging(_, let end): end(); missed = 0; worked += 1
        case .homing:
            let far = p.y - start.y < -46 || vy < -320
            if ok, far { missed = 0; click(false) }
            if l == "home" { if ok, far { leave() } }
            else if l == "wide" { if ok, far { home() } }
            else if l == "call" { if ok, far { aside = true } }
            else { front.goal = ok && far ? 0 : 1; drift.x.goal = 0; drift.y.goal = 0; told() }
        case .backing: let back = ok && (p.x - start.x > 56 || vx > 320); deep[app]?.goal = back ? 0 : 1; if back { click(false); missed = 0 }; told()
        case .unlocking: lock.goal = 1; if ok, p.y - start.y < -40 || vy < -260 { missed = 0; opened() }
        case .sheeting: if ok, p.y - start.y > 60 || vy > 320 { shut() } else { sheet.goal = 1 }; missed = 0
        case .banning: if ok, p.y - start.y < -14 { unnotify() } else { drop.goal = 1 }
        case .none: if !ok { break }; missed += 1
        }
        area = nil; changed()
    }
    func forget() { missed = 0 }
}

/// The little calculator.
struct Sum {
    private(set) var shown = "0"
    private var first: Double?, sign = "", fresh = true
    static func text(_ v: Double) -> String { guard v.isFinite else { return "Error" }; return abs(v) < 1e9 && v == v.rounded() ? String(Int(v)) : String(String(format: "%.6g", v).prefix(9)) }
    mutating func press(_ k: String) {
        switch k {
        case "C": self = Sum()
        case "+", "−", "×", "÷", "=":
            let v = Double(shown) ?? 0
            if let a = first, !fresh || k == "=" { let r = sign == "+" ? a + v : sign == "−" ? a - v : sign == "×" ? a * v : sign == "÷" ? a / v : v; shown = Self.text(r) }
            first = k == "=" ? nil : Double(shown); sign = k == "=" ? "" : k; fresh = true
        default:
            if fresh { shown = k == "." ? "0." : k; fresh = false } else if shown.count < 8, k != "." || !shown.contains(".") { shown = shown == "0" && k != "." ? k : shown + k }
        }
    }
}

// MARK: - What pages say about themselves

struct SpotNote { var id: String, name: String, area: String?, on: Bool, act: Shell.Act, bounds: Anchor<CGRect>, layer: String }
struct SpotNotes: PreferenceKey { static let defaultValue: [SpotNote] = []; static func reduce(value: inout [SpotNote], nextValue: () -> [SpotNote]) { value += nextValue() } }
private struct LayerKey: EnvironmentKey { static let defaultValue = "bar" }
private struct AreaKey: EnvironmentKey { static let defaultValue: String? = nil }
extension EnvironmentValues {
    var glassLayer: String { get { self[LayerKey.self] } set { self[LayerKey.self] = newValue } }
    var glassArea: String? { get { self[AreaKey.self] } set { self[AreaKey.self] = newValue } }
}

/// Something on the glass that can be pressed. It answers the finger at once, on the glass itself.
struct Key<L: View>: View {
    @ObservedObject var shell: Shell
    let id: String, name: String, on: Bool, act: Shell.Act, label: L
    @Environment(\.glassLayer) private var layer
    @Environment(\.glassArea) private var area
    init(_ s: Shell, _ id: String, _ name: String, on: Bool = true, _ go: @escaping () -> Void, @ViewBuilder _ l: () -> L) { shell = s; self.id = id; self.name = name; self.on = on; act = .tap(go); label = l() }
    init(_ s: Shell, _ id: String, _ name: String, drag b: @escaping (CGPoint) -> Void, _ m: @escaping (CGPoint) -> Void, _ e: @escaping () -> Void, @ViewBuilder _ l: () -> L) { shell = s; self.id = id; self.name = name; on = true; act = .drag(b, m, e); label = l() }
    var body: some View {
        label.opacity(on ? 1 : 0.45).overlay { if shell.pressed == id { Color.white.opacity(0.16).blendMode(.plusLighter) } }
            .anchorPreference(key: SpotNotes.self, value: .bounds) { [SpotNote(id: id, name: name, area: area, on: on, act: act, bounds: $0, layer: layer)] }
    }
}
/// A list that a finger pulls and lets run.
struct Scroller<C: View>: View {
    @ObservedObject var shell: Shell
    let id: String, content: C
    init(_ s: Shell, _ id: String, @ViewBuilder _ c: () -> C) { shell = s; self.id = id; content = c() }
    @Environment(\.glassLayer) private var layer
    var body: some View {
        GeometryReader { box in
            content.frame(width: box.size.width).fixedSize(horizontal: false, vertical: true)
                .background(GeometryReader { b in let _ = shell.measured(id, b.size.height, box.size.height); Color.clear })
                .offset(y: -shell.y(id))
                .overlay(alignment: .topTrailing) { if let (at, part) = shell.share(id) { Capsule().fill(.white.opacity(0.28)).frame(width: 2, height: box.size.height * part).offset(x: -1.5, y: box.size.height * (1 - part) * at) } }
        }
        .clipped().environment(\.glassArea, id)
        .transformAnchorPreference(key: SpotNotes.self, value: .bounds) { $0.append(SpotNote(id: id, name: "", area: nil, on: true, act: .area, bounds: $1, layer: layer)) }        // added to what its rows said, not in place of it
    }
}
