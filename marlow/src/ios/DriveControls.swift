// The original game's two-thumb driving UI (game3d/city/CityHud.swift).
// This target feeds its sampled Wheel to the portable engine through MarlowBridge.
import CoreMotion
import UIKit
import simd

enum CityInk {
    static let cream = UIColor(red: 0.937, green: 0.882, blue: 0.776, alpha: 1), amber = UIColor(red: 0.890, green: 0.659, blue: 0.341, alpha: 1)
    static let soft = UIColor(red: 0.725, green: 0.671, blue: 0.651, alpha: 1), rust = UIColor(red: 0.878, green: 0.541, blue: 0.408, alpha: 1), night = UIColor(red: 0.027, green: 0.024, blue: 0.035, alpha: 1)
}

/// What the hands are doing. steer: -1 left, 1 right. Pedals and handbrake 0 to 1. look: radians since the last frame, right and up.
struct Wheel: Equatable { var steer: Float = 0, throttle: Float = 0, brake: Float = 0, handbrake: Float = 0, look = SIMD2<Float>(), holding = false }      // holding: a finger lies on the part one looks round with

// MARK: - Choices

/// The player's own way of driving. Saved by the settings menu.
struct CityChoices: Equatable {
    enum Steering: String, CaseIterable { case slide, tilt, buttons
        var name: String { switch self { case .slide: "Slide your thumb"; case .tilt: "Tilt the phone"; case .buttons: "Two buttons" } }
    }
    static let steeringKey = "city.steering", feelKey = "city.feel"
    var steering = Steering.slide, feel: Float = 1
    static var now: CityChoices {
        let d = UserDefaults.standard
        let steering = d.string(forKey: steeringKey).flatMap(Steering.init) ?? .slide
        let feel = (d.object(forKey: feelKey) as? Double).map { Float($0) } ?? 1
        return CityChoices(steering: steering, feel: min(max(0.5, feel), 1.8))
    }
}

// MARK: - At the wheel

/// A round button that looks like the others in the game, and is never smaller than a thumb.
final class RoundButton: UIControl {
    private let icon = UIImageView(), plate = UIView()
    var go: (() -> Void)?, held: ((Bool) -> Void)?
    private let small: Bool
    init(_ symbol: String, _ name: String, side: CGFloat = 50, small: Bool = false) {
        self.small = small
        super.init(frame: CGRect(x: 0, y: 0, width: side, height: side))
        plate.frame = bounds; plate.layer.cornerRadius = side / 2; plate.backgroundColor = UIColor.black.withAlphaComponent(small ? 0.32 : 0.38); plate.isUserInteractionEnabled = false
        self.symbol(symbol)
        icon.tintColor = CityInk.cream.withAlphaComponent(small ? 1 : 0.92)
        if small { icon.shadow(radius: 3); icon.layer.shadowOpacity = 0.7 }
        icon.contentMode = .center; icon.frame = bounds
        addSubview(plate); addSubview(icon)
        isAccessibilityElement = true; accessibilityLabel = name; accessibilityTraits = .button
        addAction(UIAction { [weak self] _ in self?.press(true) }, for: .touchDown)
        addAction(UIAction { [weak self] _ in self?.press(false); self?.go?() }, for: .touchUpInside)
        addAction(UIAction { [weak self] _ in self?.press(false) }, for: [.touchUpOutside, .touchCancel])
    }
    required init?(coder: NSCoder) { fatalError() }
    func symbol(_ name: String) {
        icon.image = UIImage(systemName: name, withConfiguration: UIImage.SymbolConfiguration(pointSize: small ? 17 : 18, weight: .medium))
    }
    func releaseInput() { press(false) }
    private func press(_ on: Bool) {
        held?(on)
        plate.backgroundColor = on ? CityInk.cream.withAlphaComponent(0.85) : UIColor.black.withAlphaComponent(small ? 0.32 : 0.38)
        icon.tintColor = on ? CityInk.night : CityInk.cream.withAlphaComponent(small ? 1 : 0.92)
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
    var choices = CityChoices.now { didSet { if choices != oldValue { arrange() } } }
    /// Settings.look and Settings.invert, for the free part of the screen.
    var lookSpeed: Float = 1, invert = false

    private enum Job { case steer, pedals, look }
    private struct Finger { var job: Job, start: CGPoint, last: CGPoint, push: Float = 0 }
    private var fingers: [ObjectIdentifier: Finger] = [:]
    private let track = CAShapeLayer(), centre = CAShapeLayer(), knob = CAShapeLayer(), gas = Pedal(CityInk.amber), stop = Pedal(CityInk.rust), panel = CALayer()
    private let horn = RoundButton("horn", "Horn"), hand = RoundButton("parkingsign.brakesignal", "Handbrake"), camera = RoundButton("video", "Change the view"), door = RoundButton("figure.walk", "Get out")
    private let left = RoundButton("chevron.left", "Steer left", side: 66), right = RoundButton("chevron.right", "Steer right", side: 66)
    private var wheel = Wheel(), aim: Float = 0, foot = (gas: Float(0), stop: Float(0)), turns = SIMD2<Float>(), hauling = false, looked = SIMD2<Float>()
    private var turning: Float { turns.x + turns.y }                                // each button lets go of its own side only
    /// There is something to watch: the controls step aside until a finger wants them. 2: even then, for the car may not move.
    var veil = 0
    private var held = Set<UIKeyboardHIDUsage>(), keyed = false
    private var quiet: [Float] = [0, 0, 0], shown: [Float] = [-1, -1, -1], exit: Float = 0            // seconds without a touch, and what is drawn: steering, pedals, buttons
    private let motion = CMMotionManager()
    var supportsTilt: Bool { motion.isDeviceMotionAvailable }
    private var level: Double?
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
        for b in [horn, hand, camera, door, left, right] { addSubview(b) }
        horn.held = { [weak self] on in self?.touch(2); self?.onHorn?(on) }
        hand.held = { [weak self] on in self?.touch(1); self?.hauling = on }
        camera.go = { [weak self] in self?.touch(2); self?.onCamera?() }
        door.go = { [weak self] in self?.onGetOut?() }
        left.held = { [weak self] on in self?.touch(0); self?.turns.x = on ? -1 : 0 }
        right.held = { [weak self] on in self?.touch(0); self?.turns.y = on ? 1 : 0 }
        isAccessibilityElement = false
        accessibilityElements = [door, camera, horn, hand, left, right]
    }
    required init?(coder: NSCoder) { fatalError() }
    private static let reach: CGFloat = 74

    /// What the thumbs need, in this view's points: nothing else may lie there.
    var taken: [CGRect] {
        [gas.frame, stop.frame, hand.frame, door.frame, camera.frame, horn.frame] + (choices.steering == .buttons ? [left.frame, right.frame] : choices.steering == .tilt ? [] : [CGRect(x: home.x - Self.reach - 22, y: home.y - 22, width: 2 * Self.reach + 44, height: 44)])
    }
    /// How plainly the pedals are seen, for the test.
    var shownPedal: CGFloat { CGFloat(gas.opacity) }
    // Also guard against blocked doors and delayed releases after changing modes.
    var canLeave = false { didSet {
        door.isUserInteractionEnabled = canLeave
        door.isAccessibilityElement = canLeave
        door.isHidden = !canLeave
    } }
    /// The player has just sat down, or got out.
    private var active = false
    func begin() {
        active = true
        quiet = [0, 0, 0]; wheel = Wheel(); aim = 0; foot = (0, 0); level = nil; keyed = false; turns = .zero; hauling = false
        choices = .now
        if choices.steering == .tilt && !supportsTilt { choices.steering = .slide }
        arrange()
    }
    func end() {
        active = false
        motion.stopDeviceMotionUpdates()
        level = nil
        fingers.removeAll()
        held.removeAll()
        for case let button as RoundButton in subviews { button.cancelTracking(with: nil); button.releaseInput() }
        hauling = false; turns = .zero; aim = 0; foot = (0, 0); looked = .zero
        wheel = Wheel(); gas.amount = 0; stop.amount = 0
        slide(home)
        onHorn?(false)
    }

    // MARK: Where things are

    override func layoutSubviews() { super.layoutSubviews(); arrange() }
    override func safeAreaInsetsDidChange() { super.safeAreaInsetsDidChange(); setNeedsLayout() }
    private func arrange() {
        guard bounds.width > 1 else { return }
        CATransaction.begin(); CATransaction.setDisableActions(true)
        let s = safeAreaInsets, wide = bounds.width > bounds.height, l = max(s.left, 16) + (wide ? 2 : 0), r = bounds.width - max(s.right, 16) - (wide ? 2 : 0), b = bounds.height - max(s.bottom, 14) - (wide ? 4 : 10)
        let g = wide ? CGSize(width: 66, height: 122) : CGSize(width: 64, height: 128), k = wide ? CGSize(width: 78, height: 88) : CGSize(width: 74, height: 90)
        gas.bounds.size = g; gas.position = CGPoint(x: r - g.width / 2, y: b - g.height / 2)
        stop.bounds.size = k; stop.position = CGPoint(x: r - g.width - 12 - k.width / 2, y: b - k.height / 2)
        hand.center = CGPoint(x: stop.position.x, y: b - k.height - 14 - 25)
        camera.center = CGPoint(x: gas.position.x, y: b - g.height - 14 - 25)
        door.center = wide ? CGPoint(x: stop.position.x - k.width / 2 - 14 - 25, y: b - 25) : CGPoint(x: hand.center.x, y: hand.center.y - 62)
        home = CGPoint(x: l + Self.reach + 22, y: b - 34)
        horn.center = CGPoint(x: l + 27, y: home.y - 22 - 14 - 27)
        let two = choices.steering == .buttons
        left.isHidden = !two; right.isHidden = !two; panel.isHidden = two
        left.center = CGPoint(x: l + 34, y: b - 34); right.center = CGPoint(x: l + 34 + 82, y: b - 34)
        if two { horn.center.y = left.center.y - 33 - 14 - 25 }
        if active && choices.steering == .tilt { startTilt() } else { motion.stopDeviceMotionUpdates(); level = nil }
        if !fingers.values.contains(where: { $0.job == .steer }) { slide(home) }
        CATransaction.commit()
    }
    private func slide(_ p: CGPoint) { for l in [track, centre] { l.position = p }; knob.position = CGPoint(x: p.x + CGFloat(aim) * Self.reach, y: p.y) }
    private func touch(_ n: Int) { quiet[n] = 0; keyed = false }

    // MARK: Thumbs

    private func pedal(_ p: CGPoint, wide by: CGFloat = 1) -> Bool { p.x > stop.frame.minX - 14 * by && p.y > min(gas.frame.minY, stop.frame.minY) - 10 * by }
    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) {
        for touch in touches { startFinger(ObjectIdentifier(touch), at: touch.location(in: self)) }
    }
    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) {
        for touch in touches { moveFinger(ObjectIdentifier(touch), to: touch.location(in: self)) }
    }
    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) {
        for touch in touches { endFinger(ObjectIdentifier(touch)) }
    }
    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) {
        for touch in touches { endFinger(ObjectIdentifier(touch)) }
    }

    func startFinger(_ id: ObjectIdentifier, at p: CGPoint) {
        guard active else { return }
        let wide = bounds.width > bounds.height
        var job = Job.look
        if pedal(p), !(p.x < gas.frame.minX - 6 && p.y < stop.frame.minY - 10) { job = .pedals }
        else if choices.steering == .slide, p.x < bounds.width * (wide ? 0.44 : 0.52), p.y > bounds.height * (wide ? 0.38 : 0.6), !fingers.values.contains(where: { $0.job == .steer }) { job = .steer }
        fingers[id] = Finger(job: job, start: p, last: p)
        switch job {
        case .steer:
            // It starts under the thumb, straight ahead, and never half off the screen.
            CATransaction.begin(); CATransaction.setAnimationDuration(0.12); aim = 0
            slide(CGPoint(x: max(p.x, safeAreaInsets.left + 40), y: min(p.y, bounds.height - max(safeAreaInsets.bottom, 10) - 24))); CATransaction.commit()
            touch(0)
        case .pedals: press(p, begin: true, id); touch(1)
        case .look: break
        }
    }
    private func press(_ p: CGPoint, begin: Bool, _ id: ObjectIdentifier) {
        guard var f = fingers[id] else { return }
        // The thumb may roll from one pedal to the other without lifting.
        let onGas = p.x > (gas.frame.minX + stop.frame.maxX) / 2, was = f.last.x > (gas.frame.minX + stop.frame.maxX) / 2
        if !begin, onGas != was { f.start = p }
        // Lands at a bit over half. Up for more, down for less.
        var v = 0.58 + (f.start.y - p.y) / 62
        if v > 1 { f.start.y -= (v - 1) * 62; v = 1 } else if v < 0.08 { f.start.y += (0.08 - v) * 62; v = 0.08 }
        f.last = p; f.push = Float(v); fingers[id] = f
        foot = onGas ? (Float(v), 0) : (0, Float(v))
    }
    func moveFinger(_ k: ObjectIdentifier, to p: CGPoint) {
        guard let f = fingers[k] else { return }
        switch f.job {
        case .steer:
            var x = p.x - track.position.x
            if abs(x) > Self.reach + 14 {                   // the track follows a thumb that wanders
                let over = x - (x > 0 ? 1 : -1) * (Self.reach + 14); track.position.x += over; x -= over
            }
            aim = Float(min(1, max(-1, x / Self.reach)))
            CATransaction.begin(); CATransaction.setDisableActions(true); slide(track.position); CATransaction.commit()
            fingers[k]!.last = p; touch(0)
        case .pedals: press(p, begin: false, k); touch(1)
        case .look:
            let s = lookSpeed * 0.0056
            looked += SIMD2(Float(p.x - f.last.x) * s, Float(p.y - f.last.y) * s * (invert ? 1 : -1))
            fingers[k]!.last = p
        }
    }
    func endFinger(_ id: ObjectIdentifier) {
        guard let f = fingers.removeValue(forKey: id) else { return }
        // Another finger may still be on the other pedal: then that one counts, as hard as it presses.
        if f.job == .pedals {
            if let o = fingers.values.first(where: { $0.job == .pedals }) { foot = o.last.x > (gas.frame.minX + stop.frame.maxX) / 2 ? (o.push, 0) : (0, o.push) } else { foot = (0, 0) }
        }
        if f.job == .steer {
            aim = 0
            CATransaction.begin()
            CATransaction.setAnimationDuration(UIAccessibility.isReduceMotionEnabled ? 0 : 0.3)
            slide(home)
            CATransaction.commit()
        }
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
        wheel.handbrake = hauling || held.contains(.keyboardSpacebar) ? 1 : 0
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
        set(horn, shown[2])
        set(camera, shown[2])
        // The way out only when you could take it.
        let out: Float = !canLeave || keyed || veiled || speed > 2.2 ? 0 : max(0.85, shown[2])
        exit += (out - exit) * (1 - exp(-dt * 9)); set(door, exit < 0.02 ? 0 : exit)
        door.isUserInteractionEnabled = canLeave && (out > 0 || UIAccessibility.isVoiceOverRunning)
        CATransaction.commit()
    }
}
