import CoreMotion
import SwiftUI
import UIKit
import simd

// What lies over the picture in the city: the small map, a few words, and at the wheel two thumbs' worth of controls.
// `CityHud` is one UIView. Give it the moment once a frame with `tick`; it gives back the `Wheel`. SwiftUI only holds it (`CityHudView`).

/// What the hands are doing. steer: -1 left, 1 right. Pedals and handbrake 0 to 1. look: radians since the last frame, right and up.
struct Wheel: Equatable { var steer: Float = 0, throttle: Float = 0, brake: Float = 0, handbrake: Float = 0, look = SIMD2<Float>(), holding = false }      // holding: a finger lies on the part one looks round with

// MARK: - Choices

/// The player's own way of driving. Kept in the defaults; `CitySettings` changes it, `CityHud` follows at once.
struct CityChoices: Equatable {
    enum Steering: String, CaseIterable { case slide, tilt, buttons
        var name: String { switch self { case .slide: "Slide your thumb"; case .tilt: "Tilt the phone"; case .buttons: "Two buttons" } }
    }
    static let steeringKey = "city.steering", feelKey = "city.feel", northKey = "city.north", milesKey = "city.miles"
    var steering = Steering.slide, feel: Float = 1, northUp = false, miles = true
    static var now: CityChoices {
        let d = UserDefaults.standard
        return CityChoices(steering: d.string(forKey: steeringKey).flatMap(Steering.init) ?? .slide, feel: (d.object(forKey: feelKey) as? Double).map { Float($0) } ?? 1, northUp: d.bool(forKey: northKey), miles: d.object(forKey: milesKey) as? Bool ?? true)
    }
}

/// The city's part of the settings form.
struct CitySettings: View {
    @AppStorage(CityChoices.steeringKey) private var steering = CityChoices.Steering.slide
    @AppStorage(CityChoices.feelKey) private var feel = 1.0
    @AppStorage(CityChoices.northKey) private var north = false
    @AppStorage(CityChoices.milesKey) private var miles = true
    var body: some View {
        Section {
            Picker("Steering", selection: $steering) { ForEach(CityChoices.Steering.allCases, id: \.self) { Text($0.name) } }
            VStack(alignment: .leading) { Text("Steering speed"); Slider(value: $feel, in: 0.5...1.8) { Text("Steering speed") } }
        } header: { Text("Driving") } footer: { if steering == .tilt { Text("Hold the phone the way you like as you get in. That is straight ahead.") } }
        Section("Map") {
            Toggle("Keep north at the top", isOn: $north)
            Picker("Distances", selection: $miles) { Text("Miles").tag(true); Text("Kilometres").tag(false) }
        }
    }
}

// MARK: - At the wheel

/// A round button that looks like the others in the game, and is never smaller than a thumb.
final class RoundButton: UIControl {
    private let icon = UIImageView(), plate = UIView()
    var go: (() -> Void)?, held: ((Bool) -> Void)?
    /// It is on, and says so until it is off.
    var lit = false { didSet { guard lit != oldValue else { return }; look(false); accessibilityValue = lit ? "On" : "Off" } }
    init(_ symbol: String, _ name: String, side: CGFloat = 50) {
        super.init(frame: CGRect(x: 0, y: 0, width: side, height: side))
        plate.frame = bounds; plate.layer.cornerRadius = side / 2; plate.backgroundColor = UIColor.black.withAlphaComponent(0.38); plate.isUserInteractionEnabled = false
        icon.image = UIImage(systemName: symbol, withConfiguration: UIImage.SymbolConfiguration(pointSize: 18, weight: .medium)); icon.tintColor = CityInk.cream.withAlphaComponent(0.92)
        icon.contentMode = .center; icon.frame = bounds
        addSubview(plate); addSubview(icon)
        isAccessibilityElement = true; accessibilityLabel = name; accessibilityTraits = .button
        addAction(UIAction { [weak self] _ in self?.press(true) }, for: .touchDown)
        addAction(UIAction { [weak self] _ in self?.press(false); self?.go?() }, for: .touchUpInside)
        addAction(UIAction { [weak self] _ in self?.press(false) }, for: [.touchUpOutside, .touchCancel])
    }
    required init?(coder: NSCoder) { fatalError() }
    private func press(_ on: Bool) {
        held?(on); look(on)
    }
    private func look(_ on: Bool) {
        let on = on || lit
        plate.backgroundColor = on ? CityInk.cream.withAlphaComponent(0.85) : UIColor.black.withAlphaComponent(0.38)
        icon.tintColor = on ? CityInk.night : CityInk.cream.withAlphaComponent(0.92)
    }
    override func accessibilityActivate() -> Bool { held?(true); go?(); held?(false); return true }
    override func point(inside p: CGPoint, with e: UIEvent?) -> Bool { bounds.insetBy(dx: min(0, (bounds.width - 54) / 2), dy: min(0, (bounds.height - 54) / 2)).contains(p) }
}

/// A pedal seen from above: ribbed rubber in a thin frame, that fills as it goes down.
private final class Pedal: CALayer {
    private let ribs = CAShapeLayer(), fill = CALayer(), edge = CAShapeLayer(), clip = CAShapeLayer(), lit = CAShapeLayer()
    var amount: Float = -1 { didSet { guard abs(amount - oldValue) > 0.004 else { return }; press() } }
    init(_ colour: UIColor) {
        super.init()
        masksToBounds = false
        fill.backgroundColor = colour.withAlphaComponent(0.62).cgColor
        for l in [ribs, edge, lit] { l.fillColor = nil; l.lineCap = .round }
        ribs.strokeColor = CityInk.cream.withAlphaComponent(0.42).cgColor; ribs.lineWidth = 2
        edge.strokeColor = CityInk.cream.withAlphaComponent(0.6).cgColor; edge.lineWidth = 1.2; edge.fillColor = UIColor.black.withAlphaComponent(0.34).cgColor
        let hold = CALayer(); hold.addSublayer(fill); hold.mask = clip; hold.name = "hold"
        addSublayer(edge); addSublayer(hold); addSublayer(ribs)
    }
    override init(layer: Any) { super.init(layer: layer) }
    required init?(coder: NSCoder) { fatalError() }
    override func layoutSublayers() {
        super.layoutSublayers()
        CATransaction.begin(); CATransaction.setDisableActions(true)
        // A little narrower at the foot, like the real thing.
        let w = bounds.width, h = bounds.height, r: CGFloat = 13, n = w * 0.07, p = CGMutablePath(), pts = [CGPoint(x: 0, y: 0), CGPoint(x: w, y: 0), CGPoint(x: w - n, y: h), CGPoint(x: n, y: h)]
        p.move(to: CGPoint(x: w / 2, y: 0)); for i in 1...4 { p.addArc(tangent1End: pts[i % 4], tangent2End: pts[(i + 1) % 4], radius: r) }; p.closeSubpath()
        edge.path = p; clip.path = p
        for l in [ribs, edge, clip] as [CALayer] { l.frame = bounds }
        sublayers?.first { $0.name == "hold" }?.frame = bounds
        let q = CGMutablePath(), rows = Int((h - 26) / 11)
        for i in 0..<rows { let y = h / 2 + (CGFloat(i) - CGFloat(rows - 1) / 2) * 11, inset = 14 + n * y / h; q.move(to: CGPoint(x: inset, y: y)); q.addLine(to: CGPoint(x: w - inset, y: y)) }
        ribs.path = q
        press()
        CATransaction.commit()
    }
    private func press() {
        CATransaction.begin(); CATransaction.setDisableActions(true)
        let a = CGFloat(max(0, amount))
        fill.frame = CGRect(x: 0, y: bounds.height * (1 - a), width: bounds.width, height: bounds.height * a)
        setAffineTransform(CGAffineTransform(scaleX: 1 - 0.03 * a, y: 1 - 0.03 * a))
        CATransaction.commit()
    }
}

/// Two thumbs at the wheel. The left one steers wherever it lands; the right one has two pedals and everything above them to look round with.
final class DriveControls: UIView {
    var onCamera: (() -> Void)?, onGetOut: (() -> Void)?, onHorn: ((Bool) -> Void)?, onMap: (() -> Void)?
    /// Set to show a small phone button; leave empty when the phone's own button stays on the screen.
    var onPhone: (() -> Void)? { didSet { phone.isHidden = onPhone == nil } }
    var choices = CityChoices.now { didSet { if choices != oldValue { arrange() } } }
    /// Settings.look and Settings.invert, for the free part of the screen.
    var lookSpeed: Float = 1, invert = false

    private enum Job { case steer, pedals, look }
    private struct Finger { var job: Job, start: CGPoint, last: CGPoint, push: Float = 0 }
    private var fingers: [ObjectIdentifier: Finger] = [:]
    private let track = CAShapeLayer(), centre = CAShapeLayer(), knob = CAShapeLayer(), gas = Pedal(CityInk.amber), stop = Pedal(CityInk.rust), panel = CALayer()
    private let horn = RoundButton("horn", "Horn"), hand = RoundButton("parkingsign.brakesignal", "Parking brake"), camera = RoundButton("video", "Change the view"), door = RoundButton("figure.walk", "Get out"), phone = RoundButton("iphone.gen1", "Phone")
    private let left = RoundButton("chevron.left", "Steer left", side: 66), right = RoundButton("chevron.right", "Steer right", side: 66)
    private var wheel = Wheel(), aim: Float = 0, foot = (gas: Float(0), stop: Float(0)), turns = SIMD2<Float>(), hauling = false, looked = SIMD2<Float>()
    private var turning: Float { turns.x + turns.y }                                // each button lets go of its own side only
    private var held = Set<UIKeyboardHIDUsage>(), keyed = false
    /// The parking brake. A tap sets it, a tap or a foot that goes down afresh on the gas lets it go. Held down it is the brake for a turn, as long as the finger lies there.
    var parked = false { didSet { hand.lit = parked; if parked != oldValue { eased = false } } }
    private var eased = false, since = 0.0, still = true            // eased: the gas has been let go since it was set
    /// There is something to watch: the controls step aside until a finger wants them. 2: even then, for the car may not move.
    var veil = 0
    private var quiet: [Float] = [0, 0, 0], shown: [Float] = [-1, -1, -1], exit: Float = 0            // seconds without a touch, and what is drawn: steering, pedals, buttons
    private let motion = CMMotionManager()
    private var level: Double?
    private var laid = CGSize.zero
    private var home = CGPoint.zero                                                 // where the track rests

    override init(frame: CGRect) {
        super.init(frame: frame)
        isMultipleTouchEnabled = true
        track.path = CGPath(roundedRect: CGRect(x: -Self.reach - 22, y: -22, width: 2 * Self.reach + 44, height: 44), cornerWidth: 22, cornerHeight: 22, transform: nil)
        track.fillColor = UIColor.black.withAlphaComponent(0.30).cgColor; track.strokeColor = CityInk.cream.withAlphaComponent(0.42).cgColor; track.lineWidth = 1
        let c = CGMutablePath(); c.move(to: CGPoint(x: 0, y: -8)); c.addLine(to: CGPoint(x: 0, y: 8))
        for s in [-1.0, 1.0] { let x = s * (Self.reach + 5); c.move(to: CGPoint(x: x - s * 4, y: -5)); c.addLine(to: CGPoint(x: x + s * 1, y: 0)); c.addLine(to: CGPoint(x: x - s * 4, y: 5)) }
        centre.path = c; centre.fillColor = nil; centre.strokeColor = CityInk.cream.withAlphaComponent(0.55).cgColor; centre.lineWidth = 1.6; centre.lineCap = .round; centre.lineJoin = .round
        knob.path = CGPath(ellipseIn: CGRect(x: -17, y: -17, width: 34, height: 34), transform: nil); knob.fillColor = CityInk.cream.withAlphaComponent(0.82).cgColor
        for l in [track, centre, knob] { panel.addSublayer(l) }
        layer.addSublayer(panel); layer.addSublayer(stop); layer.addSublayer(gas)
        for b in [horn, hand, camera, door, phone, left, right] { addSubview(b) }
        phone.isHidden = true
        horn.held = { [weak self] on in self?.touch(2); self?.onHorn?(on) }
        hand.held = { [weak self] on in self?.touch(1); self?.hauling = on; if on { self?.since = CACurrentMediaTime() } }
        hand.go = { [weak self] in guard let me = self, CACurrentMediaTime() - me.since < 0.4 else { return }; me.parked.toggle(); UIImpactFeedbackGenerator(style: .rigid).impactOccurred() }
        camera.go = { [weak self] in self?.touch(2); self?.onCamera?() }
        door.go = { [weak self] in self?.onGetOut?() }
        phone.go = { [weak self] in self?.onPhone?() }
        left.held = { [weak self] on in self?.touch(0); self?.turns.x = on ? -1 : 0 }
        right.held = { [weak self] on in self?.touch(0); self?.turns.y = on ? 1 : 0 }
        isAccessibilityElement = false
        accessibilityElements = [door, camera, horn, hand, left, right, phone]
    }
    required init?(coder: NSCoder) { fatalError() }
    private static let reach: CGFloat = 74
    /// What the thumbs need, in this view's points: nothing else may lie there.
    var taken: [CGRect] {
        [gas.frame, stop.frame, hand.frame, door.frame, camera.frame, horn.frame] + (choices.steering == .buttons ? [left.frame, right.frame] : choices.steering == .tilt ? [] : [CGRect(x: home.x - Self.reach - 22, y: home.y - 22, width: 2 * Self.reach + 44, height: 44)])
    }

    /// The phone's own button, where it really lies: not in every shape at the same height.
    var ownButton: CGRect { CGRect(x: phone.center.x - 25, y: phone.center.y - 25, width: 50, height: 50) }
    /// The large phone is in the hand, and beside it stands what is said: no horn and no way out there meanwhile.
    var full = false
    /// Only through one's own eyes: no other view to change to.
    var fixedView = false
    /// The player has just sat down, or got out.
    func begin() {
        quiet = [0, 0, 0]; wheel = Wheel(); aim = 0; foot = (0, 0); level = nil; keyed = false; turns = .zero; hauling = false; parked = false
        choices = .now; arrange()
    }
    func end() {
        motion.stopDeviceMotionUpdates(); fingers = [:]; held = []; hauling = false; turns = .zero; foot = (0, 0); aim = 0; wheel = Wheel(); onHorn?(false)
    }

    // MARK: Where things are

    override func layoutSubviews() { super.layoutSubviews(); arrange() }
    override func safeAreaInsetsDidChange() { super.safeAreaInsetsDidChange(); setNeedsLayout() }
    private func arrange() {
        guard bounds.width > 1 else { return }
        // The phone was turned, opened or folded: what the thumbs held is somewhere else now, and so is level.
        if bounds.size != laid { laid = bounds.size; fingers = [:]; aim = 0; foot = (0, 0); level = nil }
        CATransaction.begin(); CATransaction.setDisableActions(true)
        let s = safeAreaInsets, wide = bounds.width > bounds.height, l = max(s.left, 16) + (wide ? 2 : 0), r = bounds.width - max(s.right, 16) - (wide ? 2 : 0), b = bounds.height - max(s.bottom, 14) - (wide ? 4 : 10)
        let g = wide ? CGSize(width: 66, height: 122) : CGSize(width: 64, height: 128), k = wide ? CGSize(width: 78, height: 88) : CGSize(width: 74, height: 90)
        gas.bounds.size = g; gas.position = CGPoint(x: r - g.width / 2, y: b - g.height / 2)
        stop.bounds.size = k; stop.position = CGPoint(x: r - g.width - 12 - k.width / 2, y: b - k.height / 2)
        // On its side one column over the gas: over the brake is where the phone stands in its holder.
        let step: CGFloat = wide ? min(62, max(53, (b - g.height - 14 - 25 - 90) / 2)) : 62
        hand.center = wide ? CGPoint(x: gas.position.x, y: b - g.height - 14 - 25) : CGPoint(x: stop.position.x, y: b - k.height - 14 - 25)
        camera.center = CGPoint(x: gas.position.x, y: wide ? hand.center.y - step : b - g.height - 14 - 25)
        door.center = wide ? .zero : CGPoint(x: hand.center.x, y: hand.center.y - 62)
        // Under the pause there is room for three on a square screen; on a long low one the phone stands beside the brake it lies over, well clear of the holder.
        let fits = !wide || camera.center.y - step > s.top + 10 + 50 + 6 + 25
        phone.center = fits ? CGPoint(x: r - 25, y: camera.center.y - step) : CGPoint(x: stop.position.x, y: b - k.height - 14 - 25)
        home = CGPoint(x: l + Self.reach + 22, y: b - 34)
        horn.center = CGPoint(x: l + 27, y: home.y - 22 - 14 - 27)
        let two = choices.steering == .buttons
        left.isHidden = !two; right.isHidden = !two; panel.isHidden = two
        left.center = CGPoint(x: l + 34, y: b - 34); right.center = CGPoint(x: l + 34 + 82, y: b - 34)
        if two { horn.center.y = left.center.y - 33 - 14 - 25 }
        if wide { door.center = CGPoint(x: horn.center.x, y: horn.center.y - 60) }        // at the foot of the picture stands what is said
        if choices.steering == .tilt { startTilt() } else { motion.stopDeviceMotionUpdates(); level = nil }
        if !fingers.values.contains(where: { $0.job == .steer }) { slide(home) }
        CATransaction.commit()
    }
    private func slide(_ p: CGPoint) { for l in [track, centre] { l.position = p }; knob.position = CGPoint(x: p.x + CGFloat(aim) * Self.reach, y: p.y) }
    private func touch(_ n: Int) { quiet[n] = 0; keyed = false }

    // MARK: Thumbs

    private func pedal(_ p: CGPoint, wide by: CGFloat = 1) -> Bool { p.x > stop.frame.minX - 14 * by && p.y > min(gas.frame.minY, stop.frame.minY) - 10 * by }
    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) {
        for t in touches {
            let p = t.location(in: self), wide = bounds.width > bounds.height
            var job = Job.look
            if pedal(p), !(p.x < gas.frame.minX - 6 && p.y < stop.frame.minY - 10) { job = .pedals }
            else if choices.steering == .slide, p.x < bounds.width * (wide ? 0.44 : 0.52), p.y > bounds.height * (wide ? still ? 0.62 : 0.38 : still ? 0.72 : 0.6), !fingers.values.contains(where: { $0.job == .steer }) { job = .steer }
            fingers[ObjectIdentifier(t)] = Finger(job: job, start: p, last: p)
            switch job {
            case .steer:
                // It starts under the thumb, straight ahead, and never half off the screen.
                CATransaction.begin(); CATransaction.setAnimationDuration(0.12); aim = 0
                slide(CGPoint(x: max(p.x, safeAreaInsets.left + 40), y: min(p.y, bounds.height - max(safeAreaInsets.bottom, 10) - 24))); CATransaction.commit()
                touch(0)
            case .pedals: press(p, begin: true, t); touch(1)
            case .look: break
            }
        }
    }
    private func press(_ p: CGPoint, begin: Bool, _ t: UITouch) {
        guard var f = fingers[ObjectIdentifier(t)] else { return }
        // The thumb may roll from one pedal to the other without lifting.
        let onGas = p.x > (gas.frame.minX + stop.frame.maxX) / 2, was = f.last.x > (gas.frame.minX + stop.frame.maxX) / 2
        if !begin, onGas != was { f.start = p }
        // Lands at a bit over half. Up for more, down for less.
        var v = 0.58 + (f.start.y - p.y) / 62
        if v > 1 { f.start.y -= (v - 1) * 62; v = 1 } else if v < 0.08 { f.start.y += (0.08 - v) * 62; v = 0.08 }
        f.last = p; f.push = Float(v); fingers[ObjectIdentifier(t)] = f
        foot = onGas ? (Float(v), 0) : (0, Float(v))
    }
    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) {
        for t in touches {
            let k = ObjectIdentifier(t), p = t.location(in: self)
            guard let f = fingers[k] else { continue }
            switch f.job {
            case .steer:
                var x = p.x - track.position.x
                if abs(x) > Self.reach + 14 {                   // the track follows a thumb that wanders
                    let over = x - (x > 0 ? 1 : -1) * (Self.reach + 14); track.position.x += over; x -= over
                }
                aim = Float(min(1, max(-1, x / Self.reach)))
                CATransaction.begin(); CATransaction.setDisableActions(true); slide(track.position); CATransaction.commit()
                fingers[k]!.last = p; touch(0)
            case .pedals: press(p, begin: false, t); touch(1)
            case .look:
                let s = lookSpeed * 0.0056
                looked += SIMD2(Float(p.x - f.last.x) * s, Float(p.y - f.last.y) * s * (invert ? 1 : -1))
                fingers[k]!.last = p
            }
        }
    }
    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) { finish(touches) }
    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) { finish(touches) }
    private func finish(_ touches: Set<UITouch>) {
        for t in touches {
            guard let f = fingers.removeValue(forKey: ObjectIdentifier(t)) else { continue }
            // Another finger may still be on the other pedal: then that one counts, as hard as it presses.
            if f.job == .pedals {
                if let o = fingers.values.first(where: { $0.job == .pedals }) { foot = o.last.x > (gas.frame.minX + stop.frame.maxX) / 2 ? (o.push, 0) : (0, o.push) } else { foot = (0, 0) }
            }
            if f.job == .steer { aim = 0; CATransaction.begin(); CATransaction.setAnimationDuration(UIAccessibility.isReduceMotionEnabled ? 0 : 0.3); slide(home); CATransaction.commit() }
        }
    }

    /// Holds the thumbs still, for photographs of the screen (tools/tour.sh).
    func pose(steer: Float, throttle: Float, brake: Float = 0) {
        aim = steer; foot = (throttle, brake); wheel = Wheel(steer: steer, throttle: throttle, brake: brake); quiet = [0, 0, 9]; slide(home)
    }

    // MARK: Tilt and keys

    private func startTilt() {
        guard motion.isDeviceMotionAvailable, !motion.isDeviceMotionActive else { return }
        motion.deviceMotionUpdateInterval = 1 / 60
        motion.startDeviceMotionUpdates()
    }
    /// Gravity in the phone's own axes to the angle its picture is turned clockwise. The picture's right is +x upright, -y with the top to the left, +y with the top to the right.
    static func lean(_ x: Double, _ y: Double, _ o: UIInterfaceOrientation) -> Double {
        switch o {
        case .landscapeRight: atan2(-y, -x)
        case .landscapeLeft: atan2(y, x)
        default: atan2(x, -y)
        }
    }
    /// How far the phone is turned like a wheel from where it was held at the start.
    private func tilt() -> Float? {
        guard let g = motion.deviceMotion?.gravity else { return nil }
        let a = Self.lean(g.x, g.y, window?.windowScene?.interfaceOrientation ?? .portrait)
        // Lying flat there is nothing to read.
        guard hypot(g.x, g.y) > 0.25 else { return 0 }
        if level == nil { level = abs(a) < 0.5 ? a : 0 }
        let d = Float(a - level!), dead: Float = 0.03
        return abs(d) < dead ? 0 : simd_clamp((d - (d > 0 ? dead : -dead)) / 0.42, -1, 1)
    }

    /// WASD or arrows, space, C, E, H, M. True when the key was one of ours.
    @discardableResult func key(_ k: UIKeyboardHIDUsage, down: Bool) -> Bool {
        let ours: Set<UIKeyboardHIDUsage> = [.keyboardW, .keyboardA, .keyboardS, .keyboardD, .keyboardUpArrow, .keyboardDownArrow, .keyboardLeftArrow, .keyboardRightArrow, .keyboardSpacebar, .keyboardC, .keyboardE, .keyboardH, .keyboardM]
        guard ours.contains(k) else { return false }
        let new = down ? held.insert(k).inserted : held.remove(k) != nil
        keyed = true
        guard new else { return true }
        switch k {
        case .keyboardC where down: onCamera?()
        case .keyboardE where down: onGetOut?()
        case .keyboardM where down: onMap?()
        case .keyboardH: onHorn?(down)
        default: break
        }
        return true
    }
    func dropKeys() { if held.contains(.keyboardH) { onHorn?(false) }; held = [] }

    // MARK: Once a frame

    /// speed in m/s decides what is worth showing. Returns the hands, and forgets how far the view was dragged.
    func tick(_ dt: Float, speed: Float) -> Wheel {
        func on(_ a: UIKeyboardHIDUsage, _ b: UIKeyboardHIDUsage) -> Float { held.contains(a) || held.contains(b) ? 1 : 0 }
        let feel = choices.feel, side = simd_clamp(on(.keyboardD, .keyboardRightArrow) - on(.keyboardA, .keyboardLeftArrow) + turning, -1, 1)
        func toward(_ a: Float, _ b: Float, _ rate: Float) -> Float { a + simd_clamp(b - a, -rate * dt, rate * dt) }
        if fingers.values.contains(where: { $0.job == .steer }) {
            let x = simd_clamp(aim * (0.7 + 0.3 * feel), -1, 1)
            wheel.steer = toward(wheel.steer, 0.42 * x + 0.58 * x * x * x, 9 * feel)            // fine in the middle, full at the end
        } else if side != 0 { wheel.steer = toward(wheel.steer, side, (wheel.steer * side < 0 ? 6 : 2.6) * feel) }
        else if choices.steering == .tilt, let t = tilt() { let x = simd_clamp(t * feel, -1, 1); wheel.steer = toward(wheel.steer, 0.6 * x + 0.4 * x * x * x, 8) }
        else { wheel.steer = toward(wheel.steer, 0, 9) }
        wheel.throttle = toward(wheel.throttle, max(foot.gas, on(.keyboardW, .keyboardUpArrow)), foot.gas > 0 || wheel.throttle > foot.gas ? 7 : 3)
        wheel.brake = toward(wheel.brake, max(foot.stop, on(.keyboardS, .keyboardDownArrow)), 8)
        still = abs(speed) < 0.6                                                              // then there is more of the screen to look round with
        let push = max(foot.gas, on(.keyboardW, .keyboardUpArrow)); if push < 0.02 { eased = true } else if parked, eased, push > 0.1 { parked = false }
        wheel.handbrake = hauling || parked || held.contains(.keyboardSpacebar) ? 1 : 0
        gas.amount = wheel.throttle; stop.amount = wheel.brake
        var w = wheel; w.look = looked; looked = .zero; w.holding = fingers.values.contains { $0.job == .look }
        fade(dt, abs(speed))
        return w
    }
    /// What has not been touched for a while steps back. On a keyboard it all goes.
    private func fade(_ dt: Float, _ speed: Float) {
        let veiled = veil == 2 || veil == 1 && fingers.isEmpty && !UIAccessibility.isVoiceOverRunning
        let strong = UIAccessibility.isDarkerSystemColorsEnabled || UIAccessibility.isVoiceOverRunning
        for i in 0..<3 {
            if i < 2, fingers.values.contains(where: { $0.job == (i == 0 ? .steer : .pedals) }) { quiet[i] = 0 }
            quiet[i] += dt
            let rest: Float = strong ? 0.85 : [0.34, 0.46, 0.5][i]
            var want: Float = keyed || veiled ? 0 : quiet[i] < 0.6 ? 1 : quiet[i] < 5 ? 0.8 : rest
            if i == 0, choices.steering == .tilt { want = 0 }
            if shown[i] < 0 { shown[i] = want } else { shown[i] += (want - shown[i]) * (1 - exp(-dt * (want > shown[i] ? 14 : 2.2))) }
        }
        CATransaction.begin(); CATransaction.setDisableActions(true)
        func set(_ l: CALayer, _ a: Float) { if abs(l.opacity - a) > 0.01 || a == 0 && l.opacity != 0 { l.opacity = a } }
        func set(_ v: UIView, _ a: Float) { if abs(v.alpha - CGFloat(a)) > 0.01 || a == 0 && v.alpha != 0 { v.alpha = CGFloat(a) } }
        set(panel, shown[0]); set(left, shown[0]); set(right, shown[0])
        set(gas, shown[1]); set(stop, shown[1]); set(hand, shown[1])
        set(phone, shown[2]); set(horn, full ? 0 : shown[2])
        set(camera, fixedView ? 0 : shown[2]); camera.isUserInteractionEnabled = !fixedView; camera.isAccessibilityElement = !fixedView
        // The way out only when you could take it.
        let out: Float = keyed || veiled || full || speed > 2.2 ? 0 : max(0.85, shown[2])
        exit += (out - exit) * (1 - exp(-dt * 9)); set(door, exit < 0.02 ? 0 : exit)
        door.isUserInteractionEnabled = out > 0 || UIAccessibility.isVoiceOverRunning
        CATransaction.commit()
    }
}

// MARK: - Everything over the city

@MainActor final class CityHud: UIView {
    enum Mode { case hidden, walking, driving }
    var mode = Mode.hidden { didSet { if mode != oldValue { change(from: oldValue) } } }

    let map: MiniMap, drive = DriveControls(), guide: CityGuide
    /// A tap on the small map, or M.
    var onMap: (() -> Void)?
    /// The "Get in" button, or E beside the car.
    var onGetIn: (() -> Void)?
    /// Who hears the keyboard on foot: the LensView. It gets it back when you step out.
    weak var walker: UIResponder?
    /// The car is close enough to get into. `car` names it: "Get in" alone when empty.
    /// Where it stands while you walk, for the map.
    var car: SIMD2<Float>? { didSet { map.car = car } }
    var nearCar = false { didSet { if nearCar != oldValue { offer() } } }

    private let plate = UIView()                             // dark glass behind the speed: the car has things of its own back there
    private let speed = UILabel(), unit = UILabel(), gear = UILabel(), road = UILabel(), hint = UILabel(), way = UIImageView(), enter = UIButton(configuration: .filled()), veil = CAGradientLayer()
    private var choices = CityChoices.now, wrote = -1, said = "", sinceRoad = 9.0, wasRoad = "", watch: NSObjectProtocol?, low = false

    init(streets: CityStreets, places: [CityPlace] = CityPlace.all) {
        map = MiniMap(places: places); guide = CityGuide(streets)
        super.init(frame: CGRect(x: 0, y: 0, width: 400, height: 400))
        veil.type = .radial; veil.colors = [UIColor.black.withAlphaComponent(0.5).cgColor, UIColor.clear.cgColor]; veil.startPoint = .zero; veil.endPoint = CGPoint(x: 1, y: 1)
        layer.addSublayer(veil)
        addSubview(drive)
        for (l, c) in [(speed, CityInk.cream), (unit, CityInk.cream.withAlphaComponent(0.8)), (road, CityInk.cream), (hint, CityInk.cream), (gear, CityInk.amber)] {
            l.textColor = c; l.layer.shadowColor = UIColor.black.cgColor; l.layer.shadowOpacity = 0.95; l.layer.shadowRadius = 4; l.layer.shadowOffset = .zero; l.adjustsFontSizeToFitWidth = true; l.minimumScaleFactor = 0.7
            addSubview(l)
        }
        way.tintColor = CityInk.amber; way.contentMode = .scaleAspectFit; way.layer.shadowOpacity = 0.9; way.layer.shadowRadius = 3; way.layer.shadowOffset = .zero
        addSubview(way); addSubview(map)
        road.alpha = 0; hint.alpha = 0; way.alpha = 0; gear.textAlignment = .center; gear.accessibilityIdentifier = "gear"
        speed.isAccessibilityElement = false; unit.isAccessibilityElement = false
        plate.backgroundColor = UIColor.black.withAlphaComponent(0.38); plate.layer.cornerRadius = 10; plate.layer.cornerCurve = .continuous; plate.isUserInteractionEnabled = false
        insertSubview(plate, belowSubview: speed)
        var c = UIButton.Configuration.filled()
        c.baseBackgroundColor = UIColor.black.withAlphaComponent(0.55); c.baseForegroundColor = CityInk.cream; c.cornerStyle = .capsule; c.image = UIImage(systemName: "car.side", withConfiguration: UIImage.SymbolConfiguration(pointSize: 18, weight: .medium)); c.imagePadding = 10
        c.contentInsets = .init(top: 14, leading: 20, bottom: 14, trailing: 22); c.title = "Get in"
        c.titleTextAttributesTransformer = .init { var a = $0; a.font = UIFontMetrics(forTextStyle: .body).scaledFont(for: .systemFont(ofSize: 17, weight: .semibold), maximumPointSize: 28); return a }
        enter.configuration = c; enter.addAction(UIAction { [weak self] _ in self?.onGetIn?() }, for: .touchUpInside); enter.alpha = 0; enter.isHidden = true
        addSubview(enter)
        map.onTap = { [weak self] in self?.onMap?() }
        drive.onMap = { [weak self] in self?.onMap?() }
        fonts(); follow()
        registerForTraitChanges([UITraitPreferredContentSizeCategory.self]) { (h: CityHud, _: UITraitCollection) in h.fonts(); h.setNeedsLayout() }
        watch = NotificationCenter.default.addObserver(forName: UserDefaults.didChangeNotification, object: nil, queue: .main) { [weak self] _ in MainActor.assumeIsolated { self?.follow() } }
        change(from: .walking)
    }
    required init?(coder: NSCoder) { fatalError() }
    deinit { if let watch { NotificationCenter.default.removeObserver(watch) } }

    private func follow() {
        let c = CityChoices.now
        guard c != choices || wrote < 0 else { return }
        choices = c; drive.choices = c; map.northUp = c.northUp; guide.miles = c.miles; wrote = -1; unit.text = c.miles ? "mph" : "km/h"; setNeedsLayout()
    }
    private func fonts() {
        func scaled(_ f: UIFont, _ s: UIFont.TextStyle, _ most: CGFloat) -> UIFont { UIFontMetrics(forTextStyle: s).scaledFont(for: f, maximumPointSize: most, compatibleWith: traitCollection) }
        _ = PhoneFonts.ready
        speed.font = scaled(.monospacedDigitSystemFont(ofSize: 24, weight: .semibold), .title2, 34)
        gear.font = scaled(.systemFont(ofSize: 22, weight: .heavy), .title2, 32)
        unit.font = scaled(.systemFont(ofSize: 12, weight: .medium), .caption1, 18)
        road.font = scaled(UIFont(name: "InstrumentSerif-Regular", size: 25) ?? .systemFont(ofSize: 22), .title2, 38)
        hint.font = scaled(.systemFont(ofSize: 15, weight: .medium), .subheadline, 24)
    }

    private func change(from old: Mode) {
        isHidden = mode == .hidden
        drive.isHidden = mode != .driving
        guide.driving = mode == .driving
        speed.isHidden = mode != .driving; unit.isHidden = speed.isHidden; gear.isHidden = speed.isHidden; plate.isHidden = speed.isHidden
        if mode == .driving { drive.begin(); becomeFirstResponder() }
        else if old == .driving { drive.end(); if isFirstResponder { resignFirstResponder(); walker?.becomeFirstResponder() } }
        offer(); setNeedsLayout()
    }
    private func offer() {
        let on = nearCar && mode == .walking
        guard on == enter.isHidden || (on ? 1 : 0) != enter.alpha else { return }
        if on { enter.isHidden = false }
        let still = UIAccessibility.isReduceMotionEnabled
        if on, !still { enter.transform = CGAffineTransform(translationX: 0, y: 8) }
        UIView.animate(withDuration: 0.25, delay: 0, options: [.beginFromCurrentState, .allowUserInteraction]) { self.enter.alpha = on ? 1 : 0; self.enter.transform = .identity } completion: { _ in if !(self.nearCar && self.mode == .walking) { self.enter.isHidden = true } }
    }

    // On foot everything but the map and the button belongs to the LensView underneath.
    override func hitTest(_ p: CGPoint, with e: UIEvent?) -> UIView? { let v = super.hitTest(p, with: e); return v === self ? nil : v }

    override func safeAreaInsetsDidChange() { super.safeAreaInsetsDidChange(); setNeedsLayout() }
    override func layoutSubviews() {
        super.layoutSubviews()
        let s = safeAreaInsets, wide = bounds.width > bounds.height, D = MiniMap.side
        let x = max(s.left, 16) + (wide ? 2 : 0), y = wide ? max(s.top, 14) : max(s.top + 4, 16)
        drive.frame = bounds
        map.frame = CGRect(x: x, y: y, width: D, height: D)
        // On its side the phone is short: the words stand beside the map, clear of the thumb.
        speed.sizeToFit(); unit.sizeToFit()
        let sw = speed.bounds.width, h = speed.bounds.height
        let tx = map.frame.maxX + 14, room = bounds.width - max(s.right, 16) - 62 - tx
        if wide {
            road.frame = CGRect(x: tx, y: y + 2, width: min(room, 320), height: road.font.lineHeight)
            hint.frame = CGRect(x: tx, y: road.frame.maxY + 2, width: min(room, 340), height: hint.font.lineHeight + 4)
            speed.frame = CGRect(x: tx, y: max(map.frame.maxY - h, hint.frame.maxY + 2), width: sw, height: h)
        } else {
            road.frame = CGRect(x: tx, y: y + 6, width: room, height: road.font.lineHeight)
            let needs = hint.intrinsicContentSize.width + hint.font.lineHeight + 6
            low = needs > room / 0.82                       // large letters: under the map, where there is a whole line to have
            hint.frame = low ? CGRect(x: x, y: map.frame.maxY + 10, width: bounds.width - 2 * x, height: hint.font.lineHeight + 4) : CGRect(x: tx, y: road.frame.maxY + 2, width: room, height: hint.font.lineHeight + 4)
            speed.frame = CGRect(x: tx, y: max(map.frame.maxY - h - 2, (low ? road : hint).frame.maxY + 2), width: sw, height: h)
        }
        unit.frame.origin = CGPoint(x: speed.frame.minX + sw + 4, y: speed.frame.maxY - unit.bounds.height - (speed.font.lineHeight - speed.font.ascender) / 2)
        gear.sizeToFit(); gear.frame.origin = CGPoint(x: unit.frame.maxX + 9, y: speed.frame.midY - gear.bounds.height / 2)
        plate.frame = speed.frame.union(unit.frame).union(gear.text == nil ? unit.frame : gear.frame).insetBy(dx: -8, dy: -2)
        indent()
        let e = enter.sizeThatFits(CGSize(width: 260, height: 90))
        enter.bounds.size = CGSize(width: max(120, e.width), height: max(52, e.height))
        // Above the phone's button, where the right thumb already is.
        enter.center = CGPoint(x: bounds.width - max(s.right, 0) - 18 - enter.bounds.width / 2, y: bounds.height - max(s.bottom, 0) - 10 - 50 - 14 - enter.bounds.height / 2)
        CATransaction.begin(); CATransaction.setDisableActions(true)
        veil.frame = CGRect(x: 0, y: 0, width: map.frame.maxX + 230, height: map.frame.maxY + 90)
        CATransaction.commit()
    }
    private func indent() {
        let on = way.image != nil, side = hint.font.lineHeight * 0.95
        way.frame = CGRect(x: hint.frame.minX, y: hint.frame.midY - side / 2, width: side, height: side)
        let x = on ? way.frame.maxX + 6 : hint.frame.minX
        hint.frame = CGRect(x: x, y: hint.frame.minY, width: max(40, hint.frame.maxX - x), height: hint.frame.height)
    }

    // MARK: Once a frame

    /// Where you are (or the car is), which way you face, how fast. In the car the answer is what your hands do; on foot it is empty.
    @discardableResult func tick(_ dt: Float, position: SIMD2<Float>, heading: Float, speed v: Float) -> Wheel {
        guard mode != .hidden else { return Wheel() }
        let now = CACurrentMediaTime()
        guide.update(position, heading: heading, now: now)
        map.road = guide.road
        map.update(position: position, heading: heading, speed: mode == .driving ? v : 0, route: guide.route, done: guide.done, destination: guide.destination)
        words(Double(dt))
        guard mode == .driving else { return Wheel() }
        let n = Int((abs(v) * (choices.miles ? 2.23694 : 3.6)).rounded())
        if n != wrote { let grew = String(n).count != speed.text?.count; wrote = n; speed.text = "\(n)"; if grew { setNeedsLayout() } }
        let g = reversing ? "R" : drive.parked ? "P" : nil
        if g != gear.text { gear.text = g; gear.textColor = reversing ? CityInk.amber : CityInk.rust; gear.accessibilityLabel = reversing ? "Reverse" : "Parked"; setNeedsLayout() }
        return drive.tick(dt, speed: v)
    }
    /// The car is in reverse: the glass says so.
    var reversing = false
    /// The large phone lies over the words beside the map: they make room, and come back.
    var hushed = false
    /// What is to be done stands in the same line as the name of the street: the name waits until that has gone.
    var told = false { didSet { if told { road.alpha = 0 } } }
    private func words(_ dt: Double) {
        if guide.road != wasRoad { wasRoad = guide.road; if !wasRoad.isEmpty { road.text = wasRoad; sinceRoad = 0; road.accessibilityLabel = wasRoad } }
        if !told { sinceRoad += dt }
        func ease(_ v: UIView, _ want: CGFloat) { let a = v.alpha + (want - v.alpha) * CGFloat(1 - exp(-dt * (want > v.alpha ? 9 : 3))); if abs(a - v.alpha) > 0.004 { v.alpha = a } else if v.alpha != want { v.alpha = want } }
        ease(road, sinceRoad < 3.6 && !wasRoad.isEmpty && !hushed && !told ? 1 : 0); for v in [speed, unit, gear, plate] { ease(v, hushed ? 0 : 1) }
        let h = guide.hint
        if h != said {
            // The old words fade with the ones they were; new ones replace them at once.
            said = h
            if !h.isEmpty {
                hint.text = h
                let name = guide.side < 0 ? "arrow.turn.up.left" : guide.side == 1 ? "arrow.turn.up.right" : guide.about ? "arrow.uturn.down" : guide.side == 2 ? "arrow.up" : "mappin.and.ellipse"
                way.image = UIImage(systemName: name, withConfiguration: UIImage.SymbolConfiguration(pointSize: 16, weight: .semibold))
                hint.accessibilityLabel = (guide.side < 0 ? "Left onto " : guide.side == 1 ? "Right onto " : guide.side == 2 ? "Straight on along " : "") + h
                setNeedsLayout()
            }
        }
        ease(hint, h.isEmpty || hushed ? 0 : 1); ease(way, h.isEmpty || hushed ? 0 : 1)
    }

    // MARK: Keys

    override var canBecomeFirstResponder: Bool { true }
    override func pressesBegan(_ presses: Set<UIPress>, with e: UIPressesEvent?) { if !presses.reduce(false, { key($1.key?.keyCode, down: true) || $0 }) { super.pressesBegan(presses, with: e) } }
    override func pressesEnded(_ presses: Set<UIPress>, with e: UIPressesEvent?) { if !presses.reduce(false, { key($1.key?.keyCode, down: false) || $0 }) { super.pressesEnded(presses, with: e) } }
    override func pressesCancelled(_ presses: Set<UIPress>, with e: UIPressesEvent?) { drive.dropKeys(); super.pressesCancelled(presses, with: e) }
    /// The LensView may pass its keys here first on foot: E gets into a car that is near, M opens the map. True when it was used.
    @discardableResult func key(_ k: UIKeyboardHIDUsage?, down: Bool) -> Bool {
        guard let k else { return false }
        switch mode {
        case .hidden: return false
        case .driving: return drive.key(k, down: down)
        case .walking:
            if k == .keyboardE, nearCar { if down { onGetIn?() }; return true }
            if k == .keyboardM { if down { onMap?() }; return true }
            return false
        }
    }
}

/// Puts the one `CityHud` into SwiftUI. Lay it between `Lens3D` and the rest of the words, `.ignoresSafeArea()`.
struct CityHudView: UIViewRepresentable {
    let hud: CityHud
    func makeUIView(context: Context) -> CityHud { hud }
    func updateUIView(_ v: CityHud, context: Context) {}
}
