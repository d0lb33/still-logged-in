import simd
import UIKit

// The same floating stick as LensView in game3d/App/Stage.swift. Touch
// distances are UIKit points, independent of the Metal render resolution.
struct WalkStick {
    var start: CGPoint
    private(set) var active = false

    mutating func move(to p: CGPoint) -> SIMD2<Float> {
        var v = SIMD2(Float(p.x - start.x), Float(p.y - start.y))
        let distance = simd_length(v)
        active = active || distance > 9
        if distance > 58 {
            v *= 58 / distance
            start = CGPoint(x: p.x - CGFloat(v.x), y: p.y - CGFloat(v.y))
        }
        return active ? SIMD2(v.x, -v.y) / 52 : .zero
    }
}

@objc(MRFreeRoamControls) final class FreeRoamControls: UIView {
    private let dialogue = StoryOverlay(frame: .zero)
    private let street = StreetLabels(frame: .zero)
    private let drive = DriveControls(frame: .zero)
    private let enter = UIButton(configuration: .filled())
    private let sprint = RoundButton("figure.run", "Sprint")
    private let walkCamera = RoundButton("video", "Change walking camera")
    private let radio = RoundButton("radio", "Radio")
    private let settings = RoundButton("pause", "Pause", small: true)
    private var previousSize = CGSize.zero
    private enum Job { case walk, look, door, spin }
    private struct Finger {
        var start: CGPoint, last: CGPoint, began: TimeInterval, job: Job
        var moved: CGFloat = 0
        var pinched = false
    }
    private var fingers: [ObjectIdentifier: Finger] = [:]
    private var gap: CGFloat = 0
    private let station = UILabel()
    private let ring = CAShapeLayer(), knob = CAShapeLayer()
    private var walker: ObjectIdentifier?
    private var stick = WalkStick(start: .zero)
    private var state = MarlowState()
    private var needsBegin = true
    private var sprintHeld = false
    private var stationTime: Float = 0
    override init(frame: CGRect) {
        super.init(frame: frame)
        autoresizingMask = [.flexibleWidth, .flexibleHeight]
        isMultipleTouchEnabled = true
        for (layer, r, alpha) in [(ring, 46.0, 0.10), (knob, 20.0, 0.22)] {
            layer.path = CGPath(ellipseIn: CGRect(x: -r, y: -r, width: 2 * r, height: 2 * r), transform: nil)
            layer.fillColor = CityInk.cream.withAlphaComponent(alpha).cgColor
            layer.opacity = 0
            self.layer.addSublayer(layer)
        }
        for view in [drive, street, enter, sprint, radio, walkCamera, settings, station] { addSubview(view) }
        addSubview(dialogue)
        dialogue.onLeave = { [weak self] in self?.changeSeat(entering: false) }
        settings.go = { MarlowChoose(MarlowPause) }
        reloadPreferences()
        drive.onCamera = { MarlowInput(MarlowCamera, 1) }
        drive.onHorn = { MarlowInput(MarlowHorn, $0 ? 1 : 0) }
        drive.onMap = { MarlowInput(MarlowMap, 1) }
        drive.onGetOut = { [weak self] in self?.changeSeat(entering: false) }
        walkCamera.go = { MarlowInput(MarlowCamera, 1) }
        station.font = .systemFont(ofSize: 16, weight: .semibold)
        station.textColor = CityInk.cream
        station.textAlignment = .right
        station.adjustsFontSizeToFitWidth = true
        station.shadow(radius: 3)
        station.alpha = 0
        radio.go = { [weak self] in
            guard let self else { return }
            MarlowInput(MarlowRadio, 1)
            let index = MarlowGetState().station
            self.station.text = index == 1 ? "Slack Water" : index == 2 ? "After Hours" : "Radio off"
            self.stationTime = 4
            self.station.alpha = 1
        }
        var c = UIButton.Configuration.filled()
        c.baseBackgroundColor = UIColor.black.withAlphaComponent(0.55); c.baseForegroundColor = CityInk.cream; c.cornerStyle = .capsule; c.image = UIImage(systemName: "car.side", withConfiguration: UIImage.SymbolConfiguration(pointSize: 18, weight: .medium)); c.imagePadding = 10
        c.contentInsets = .init(top: 14, leading: 20, bottom: 14, trailing: 22); c.title = "Get in"
        c.titleTextAttributesTransformer = .init { var a = $0; a.font = UIFontMetrics(forTextStyle: .body).scaledFont(for: .systemFont(ofSize: 17, weight: .semibold), maximumPointSize: 28); return a }
        enter.configuration = c; enter.addAction(UIAction { [weak self] _ in self?.changeSeat(entering: true) }, for: .touchUpInside); enter.alpha = 0; enter.isHidden = true
        enter.isUserInteractionEnabled = false
        enter.accessibilityLabel = "Get in"
        sprint.accessibilityHint = "Hold while moving, or push the left stick all the way."
        sprint.addAction(UIAction { [weak self] _ in self?.setSprint(true) }, for: [.touchDown, .touchDragEnter])
        sprint.addAction(UIAction { [weak self] _ in self?.setSprint(false) },
                         for: [.touchDragExit, .touchUpInside, .touchUpOutside, .touchCancel])
        NotificationCenter.default.addObserver(self, selector: #selector(resign), name: UIApplication.willResignActiveNotification, object: nil)
    }

    required init?(coder: NSCoder) { fatalError() }

    private func changeSeat(entering: Bool) {
        let now = MarlowGetState()
        guard now.mapOpen == 0, entering ? now.canEnter != 0 : now.canLeave != 0 else { return }
        MarlowInput(MarlowEnterExit, 1)
        refresh(MarlowGetState())
        if ControlPreferences.vibration { UIImpactFeedbackGenerator(style: .light).impactOccurred() }
    }

    private func setSprint(_ down: Bool) {
        guard sprintHeld != down, !down || (state.driving == 0 && state.mapOpen == 0) else { return }
        sprintHeld = down
        sprint.isSelected = down
        MarlowInput(MarlowRun, down ? 1 : 0)
    }

    @objc var tiltAvailable: Bool { drive.supportsTilt }

    @objc func reloadPreferences() {
        ControlPreferences.refresh()
        drive.lookSpeed = ControlPreferences.look
        drive.invert = ControlPreferences.invert
        var choices = CityChoices.now
        if choices.steering == .tilt && !drive.supportsTilt { choices.steering = .slide }
        drive.choices = choices
    }

    override func layoutSubviews() {
        super.layoutSubviews()
        if previousSize != bounds.size {
            if previousSize != .zero { releaseInputs() }
            previousSize = bounds.size
        }
        let s = safeAreaInsets
        let right = bounds.width - s.right - 18
        let top = s.top + 10
        drive.frame = bounds
        street.frame = bounds
        dialogue.frame = bounds
        dialogue.insets = s
        settings.center = CGPoint(x: right - 25, y: top + 25)
        radio.center = CGPoint(x: right - 25, y: top + 91)
        walkCamera.center = radio.center
        let labelWidth = min(210, max(0, radio.frame.minX - s.left - 130))
        station.frame = CGRect(x: radio.frame.minX - 12 - labelWidth, y: radio.frame.minY + 8, width: labelWidth, height: 24)
        let bottom = bounds.height - s.bottom - 10
        let fit = enter.sizeThatFits(CGSize(width: 260, height: 90))
        enter.bounds.size = CGSize(width: min(bounds.width * 0.53, max(120, fit.width)), height: max(52, fit.height))
        enter.center = CGPoint(x: right - enter.bounds.width / 2, y: bottom - 64 - enter.bounds.height / 2)
        sprint.center = CGPoint(x: right - 25, y: bottom - 25)
    }

    override func safeAreaInsetsDidChange() { super.safeAreaInsetsDidChange(); setNeedsLayout() }

    // Let Sokol handle its illustrated minimap and full-screen map exclusively.
    override func hitTest(_ point: CGPoint, with event: UIEvent?) -> UIView? {
        if MarlowStoryHit(Float(point.x / max(1,bounds.width)), Float(point.y / max(1,bounds.height))) != 0 { return nil }
        guard let hit = super.hitTest(point, with: event) else { return nil }
        if (hit === self || hit === drive) && MarlowOverMinimap(Float(point.x / max(1,bounds.width)),
                                                               Float(point.y / max(1,bounds.height))) != 0 { return nil }
        return hit
    }

    @objc(refresh:) func refresh(_ next: MarlowState) {
        let changed = state.driving != next.driving || state.mapOpen != next.mapOpen || state.paused != next.paused || state.modal != next.modal || state.parkedIntro != next.parkedIntro || state.indoors != next.indoors || state.story != next.story
        let stationChanged = next.station != state.station || changed
        if next.story != 0 && next.rings > state.rings && ControlPreferences.vibration {
            UINotificationFeedbackGenerator().notificationOccurred(.warning)
        }
        if changed { releaseInputs() }
        state = next
        let hide = next.mapOpen != 0 || next.modal != 0 || next.paused != 0
        if isHidden != hide { isHidden = hide }
        guard !isHidden else { return }
        dialogue.isHidden = next.nativeHUD == 0
        if !dialogue.isHidden { dialogue.update(next, MarlowGetDialogue()) }
        street.isHidden = next.indoors != 0 || next.parkedIntro != 0
        if !street.isHidden { street.update(next) }
        let driving = next.driving != 0 && next.parkedIntro == 0
        drive.fixedView = next.story != 0
        walkCamera.isHidden = next.driving != 0 || next.indoors != 0 || next.story != 0
        if next.indoors != 0 && sprintHeld { setSprint(false) }
        sprint.isHidden = next.driving != 0 || next.indoors != 0 || (next.story != 0 && !ControlPreferences.sprint)
        if needsBegin {
            drive.isHidden = !driving
            radio.isHidden = !driving || next.story != 0
            if radio.isHidden { station.alpha = 0; stationTime = 0 }
            if driving { drive.begin() }
            needsBegin = false
            setNeedsLayout()
        }
        if driving {
            if drive.canLeave != (next.canLeave != 0) || changed { drive.canLeave = next.canLeave != 0 }
            if stationChanged {
                radio.symbol(next.station == 0 ? "radio" : "radio.fill")
                radio.accessibilityValue = next.station == 1 ? "Slack Water" : next.station == 2 ? "After Hours" : "Off"
            }
        }
        let offered = next.driving == 0 && next.canEnter != 0
        if offered != enter.isUserInteractionEnabled {
            enter.isUserInteractionEnabled = offered
            if offered {
                enter.isHidden = false
                if !UIAccessibility.isReduceMotionEnabled { enter.transform = CGAffineTransform(translationX: 0, y: 8) }
            } else { enter.cancelTracking(with: nil) }
            UIView.animate(withDuration: UIAccessibility.isReduceMotionEnabled ? 0 : 0.25,
                           delay: 0, options: [.beginFromCurrentState, .allowUserInteraction]) {
                self.enter.alpha = offered ? 1 : 0
                self.enter.transform = .identity
            } completion: { _ in
                if !self.enter.isUserInteractionEnabled { self.enter.isHidden = true }
            }
        }
    }

    @objc(sample:) func sample(_ dt: Float) {
        if stationTime > 0 {
            stationTime -= dt
            if stationTime <= 0 { UIView.animate(withDuration: 0.25) { self.station.alpha = 0 } }
        }
        street.tick(dt)
        dialogue.tick(dt)
        guard !needsBegin, state.mapOpen == 0, state.driving != 0, state.parkedIntro == 0 else { return }
        let wheel = drive.tick(dt, speed: state.speedKmh / 3.6)
        MarlowInput(MarlowSteer, wheel.steer)
        MarlowInput(MarlowThrottle, wheel.throttle)
        MarlowInput(MarlowBrake, wheel.brake)
        MarlowInput(MarlowHandbrake, wheel.handbrake)
        // The bridge takes mouse units, 0.0025 radians per unit.
        MarlowLook(wheel.look.x / 0.0025, -wheel.look.y / 0.0025)
    }

    @objc private func resign() { releaseInputs(); MarlowClearInput() }

    @objc func releaseInputs() {
        needsBegin = true
        drive.end()
        for control in [enter, sprint, radio] as [UIControl] { control.cancelTracking(with: nil) }
        setSprint(false)
        if fingers.values.contains(where: { $0.job == .door }) { MarlowReleaseDoor() }
        if fingers.values.contains(where: { $0.pinched }) { MarlowPinch(0) }
        fingers.removeAll()
        gap = 0
        stopWalking()
        for action in [MarlowSteer, MarlowThrottle, MarlowBrake, MarlowHandbrake, MarlowHorn] { MarlowInput(action, 0) }
    }

    private func displayStick(_ p: CGPoint) {
        CATransaction.begin()
        CATransaction.setDisableActions(stick.active || UIAccessibility.isReduceMotionEnabled)
        if stick.active { ring.position = stick.start; knob.position = p }
        ring.opacity = stick.active ? 1 : 0
        knob.opacity = ring.opacity
        CATransaction.commit()
    }

    private func stopWalking() {
        walker = nil
        stick = WalkStick(start: .zero)
        displayStick(.zero)
        MarlowInput(MarlowWalkRight, 0)
        MarlowInput(MarlowWalkForward, 0)
    }

    private func relative(_ p: CGPoint) -> SIMD2<Float> {
        SIMD2(Float(p.x/max(1,bounds.width)), Float(p.y/max(1,bounds.height)))
    }
    func startFinger(_ id: ObjectIdentifier, at p: CGPoint, time: TimeInterval) {
        guard state.driving == 0 || state.parkedIntro != 0, state.mapOpen == 0, state.modal == 0 else { return }
        var job = Job.look
        let q = relative(p)
        if MarlowHolding() != 0 { job = .spin }
        else if !ControlPreferences.tapsOnly && !fingers.values.contains(where: { $0.job == .door }) && MarlowGrab(q.x,q.y) != 0 { job = .door }
        else if state.parkedIntro == 0 && p.x < bounds.width * 0.45 && walker == nil {
            job = .walk
            walker = id
            stick = WalkStick(start: p)
        }
        fingers[id] = Finger(start: p, last: p, began: time, job: job)
        if job == .look { pinch() }
    }
    private func pinch() {
        guard state.indoors != 0 else { return }
        let looks = fingers.filter { $0.value.job == .look }
        guard looks.count == 2 else { return }
        let points = looks.values.map(\.last)
        let span = hypot(points[0].x - points[1].x, points[0].y - points[1].y)
        for id in looks.keys { fingers[id]?.pinched = true }
        if gap > 1, span > 1 { MarlowPinch(Float(span/gap)) }
        gap = span
    }
    func moveFinger(_ id: ObjectIdentifier, to p: CGPoint) {
        guard var f = fingers[id] else { return }
        f.moved = max(f.moved, hypot(p.x-f.start.x, p.y-f.start.y))
        let d = CGPoint(x: p.x-f.last.x, y: p.y-f.last.y)
        f.last = p
        fingers[id] = f
        switch f.job {
        case .walk:
            let v = stick.move(to: p)
            MarlowInput(MarlowWalkRight, v.x)
            MarlowInput(MarlowWalkForward, v.y)
            displayStick(p)
        case .look:
            if state.indoors != 0 && fingers.values.filter({ $0.job == .look }).count > 1 { pinch(); return }
            let speed = ControlPreferences.look * 2.24
            MarlowLook(Float(d.x)*speed, Float(d.y)*speed*(ControlPreferences.invert ? -1 : 1))
        case .door: MarlowPull(relative(d).x,relative(d).y)
        case .spin: MarlowSpin(relative(d).x,relative(d).y)
        }
    }
    func finishFinger(_ id: ObjectIdentifier, at p: CGPoint, time: TimeInterval, tap: Bool) {
        guard let f = fingers.removeValue(forKey: id) else { return }
        if f.job == .walk { stopWalking() }
        if f.job == .door { MarlowReleaseDoor() }
        if f.job == .look && f.pinched {
            gap = 0
            if !fingers.values.contains(where: { $0.job == .look }) { MarlowPinch(0) }
        }
        if tap && !f.pinched && max(f.moved,hypot(p.x-f.start.x,p.y-f.start.y)) < 12 && time-f.began < 0.45 {
            let q = relative(p)
            if MarlowTap(q.x,q.y) != 0 && ControlPreferences.vibration {
                UIImpactFeedbackGenerator(style: .light).impactOccurred(intensity: 0.25)
            }
        }
    }
    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) {
        for t in touches { startFinger(ObjectIdentifier(t), at: t.location(in: self), time: t.timestamp) }
    }
    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) {
        for t in touches { moveFinger(ObjectIdentifier(t), to: t.location(in: self)) }
    }
    private func finish(_ touches: Set<UITouch>, tap: Bool) {
        for t in touches { finishFinger(ObjectIdentifier(t), at: t.location(in: self), time: t.timestamp, tap: tap) }
    }
    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) { finish(touches, tap: true) }
    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) { finish(touches, tap: false) }
}
