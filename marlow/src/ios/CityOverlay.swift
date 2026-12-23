import UIKit

extension UIView {
    func shadow(radius: CGFloat) {
        layer.shadowColor = UIColor.black.cgColor
        layer.shadowOpacity = 0.9
        layer.shadowRadius = radius
        layer.shadowOffset = .zero
    }
}

// GameApp.Dots are projected on the full drawable. They don't take touches
// from the room. VoiceOver activates the same ray as a direct tap.
final class ObjectDots: UIView {
    private final class Dot: UIView {
        let label = UILabel(), rim = UIView(), light = UIView()
        var point = CGPoint.zero
        var nearby = false
        override init(frame: CGRect) {
            super.init(frame: frame)
            addSubview(light); addSubview(rim); addSubview(label)
            isAccessibilityElement = true
            accessibilityTraits = .button
            isUserInteractionEnabled = false
            shadow(radius: 4)
            rim.layer.cornerRadius = 12
            rim.layer.borderColor = CityInk.cream.withAlphaComponent(0.45).cgColor
            rim.layer.borderWidth = 1
            rim.frame = CGRect(x: 15, y: 15, width: 24, height: 24)
            label.font = UIFontMetrics(forTextStyle: .footnote).scaledFont(
                for: .systemFont(ofSize: 13, weight: .medium), maximumPointSize: 19)
            label.textColor = CityInk.cream
            label.adjustsFontSizeToFitWidth = true
            label.minimumScaleFactor = 0.75
        }
        required init?(coder: NSCoder) { fatalError() }
        override func accessibilityActivate() -> Bool {
            MarlowTap(Float(point.x), Float(point.y)) != 0
        }
        func update(_ dot: MarlowDot) {
            point = CGPoint(x: CGFloat(dot.x), y: CGFloat(dot.y))
            let text = dot.label.map { String(cString: $0) } ?? ""
            let near = dot.nearby != 0
            if text != accessibilityLabel || near != nearby {
                nearby = near
                accessibilityLabel = text
                label.text = text
                label.isHidden = !near
                rim.isHidden = !near
                let d: CGFloat = near ? 9 : 5
                light.frame = CGRect(x: 27-d/2, y: 27-d/2, width: d, height: d)
                light.layer.cornerRadius = d/2
                light.backgroundColor = CityInk.cream.withAlphaComponent(near ? 0.95 : 0.5)
            }
        }
    }
    private var buffer = [MarlowDot](repeating: MarlowDot(), count: 32)
    private var points: [Dot] = []
    private var count = 0
    var empty: Bool { count == 0 }

    override init(frame: CGRect) {
        super.init(frame: frame)
        isUserInteractionEnabled = false
    }
    required init?(coder: NSCoder) { fatalError() }
    func refresh() {
        let n = buffer.withUnsafeMutableBufferPointer { Int(MarlowDots($0.baseAddress, Int32($0.count))) }
        let old = count
        count = max(0, min(n, buffer.count))
        guard count > 0 || old > 0 else { return }
        while points.count < count {
            let item = Dot(frame: CGRect(x: 0, y: 0, width: 54, height: 54))
            addSubview(item)
            points.append(item)
        }
        for i in 0..<max(old,count) {
            if i < count { points[i].update(buffer[i]) }
            points[i].isHidden = i >= count
        }
        setNeedsLayout()
    }
    override func layoutSubviews() {
        super.layoutSubviews()
        for dot in points.prefix(count) {
            dot.center = CGPoint(x: dot.point.x * bounds.width, y: dot.point.y * bounds.height)
            if dot.nearby {
                let label = dot.label
                label.sizeToFit()
                let w = min(label.bounds.width, max(1, bounds.width - 50))
                label.bounds.size.width = w
                let x = max(w/2 + 12, min(bounds.width - w/2 - 12, dot.center.x))
                label.center = CGPoint(x: 27+x-dot.center.x, y: 53)
            }
        }
    }
}

// The window and the phone's own key are drawn in Metal. VoiceOver finds them here,
// under the names they have in SliceViews; a finger goes through to the picture.
final class DrawnKeys: UIView {
    private final class Key: UIView {
        var job: Int32 = 0
        override func accessibilityActivate() -> Bool { MarlowPressKey(job); return true }
    }
    // The phone in the hand: the words on it and beside it, and its buttons in
    // plain letters, as Ordinary has them in HandsetPages.swift.
    private final class Line: UIView {
        var job: Int32 = -1
        var acts = false
        override func accessibilityActivate() -> Bool {
            guard acts, let name = accessibilityLabel else { return false }
            name.withCString { MarlowPressSpoken(job, $0) }
            return true
        }
        override func accessibilityElementDidBecomeFocused() { super.accessibilityElementDidBecomeFocused(); if !acts { MarlowListenSpoken(job) } }
    }
    private var buffer = [MarlowDot](repeating: MarlowDot(), count: 4)
    private var heard = [MarlowSpoken](repeating: MarlowSpoken(), count: 64)
    private var keys: [Key] = []
    private var lines: [Line] = []
    private var offered: [String] = []
    override init(frame: CGRect) {
        super.init(frame: frame)
        isUserInteractionEnabled = false
        autoresizingMask = [.flexibleWidth, .flexibleHeight]
        for _ in buffer {
            let key = Key(frame: CGRect(x: 0, y: 0, width: 56, height: 56))
            key.isAccessibilityElement = true
            key.accessibilityTraits = .button
            key.isHidden = true
            addSubview(key)
            keys.append(key)
        }
    }
    required init?(coder: NSCoder) { fatalError() }
    func refresh() {
        let listening = UIAccessibility.isVoiceOverRunning || UIAccessibility.isSwitchControlRunning || always
        if listening != told { told = listening; MarlowVoiceOver(listening ? 1 : 0) }
        guard listening else { if !lines.isEmpty { speak() }; return }
        let n = buffer.withUnsafeMutableBufferPointer { Int(MarlowKeys($0.baseAddress, Int32($0.count))) }
        for (i, key) in keys.enumerated() {
            key.isHidden = i >= n
            guard i < n else { continue }
            let name = buffer[i].label.map { String(cString: $0) } ?? ""
            if key.accessibilityLabel != name { key.accessibilityLabel = name }
            key.job = buffer[i].nearby
            key.center = CGPoint(x: CGFloat(buffer[i].x) * bounds.width, y: CGFloat(buffer[i].y) * bounds.height)
        }
        speak()
    }
    // What stays keeps its view, so that the reader stays on it while others come and go.
    private func speak() {
        let n = heard.withUnsafeMutableBufferPointer { Int(MarlowSpokenList($0.baseAddress, Int32($0.count))) }
        var free = lines, now: [Line] = [], names: [String] = []
        for q in heard[..<n] {
            let name = q.label.map { String(cString: $0) } ?? "", acts = q.button != 0
            let at = free.firstIndex { $0.accessibilityLabel == name && $0.acts == acts }
            let line = at.map { free.remove(at: $0) } ?? Line(frame: .zero)
            if at == nil {
                line.isAccessibilityElement = true
                line.accessibilityLabel = name
                line.acts = acts
                addSubview(line)
            }
            let traits: UIAccessibilityTraits = !acts ? .staticText : q.enabled != 0 ? .button : [.button, .notEnabled]
            if line.accessibilityTraits != traits { line.accessibilityTraits = traits }
            line.job = q.key
            line.frame = CGRect(x: CGFloat(q.x) * bounds.width, y: CGFloat(q.y) * bounds.height, width: CGFloat(q.width) * bounds.width, height: CGFloat(q.height) * bounds.height)
            now.append(line)
            if acts { names.append(name) }
        }
        for line in free { line.removeFromSuperview() }
        lines = now
        if names != offered { offered = names; UIAccessibility.post(notification: .layoutChanged, argument: nil) } // another page
    }
    private var told = false
    var always = false      // for the test, where nobody is listening
}

// Match CityHud typography and timing. Only the map itself remains in Metal.
final class StreetLabels: UIView {
    private let road = UILabel(), sign = UIImageView(), speed = UILabel(), unit = UILabel(), hint = UILabel(), plate = UIView()
    private var sinceRoad: Float = 9
    private var wasRoad = ""
    private var wasHint = "", wasSide: Int32 = 9, wasAbout: Int32 = 9
    private var shown: CGFloat = 0
    override init(frame: CGRect) {
        super.init(frame: frame)
        isUserInteractionEnabled = false
        plate.backgroundColor = UIColor.black.withAlphaComponent(0.38)
        plate.layer.cornerRadius = 10; plate.layer.cornerCurve = .continuous
        addSubview(plate)
        for label in [road, speed, unit, hint] {
            label.textColor = CityInk.cream
            label.shadow(radius: 4)
            label.adjustsFontSizeToFitWidth = true
            label.minimumScaleFactor = 0.7
            addSubview(label)
        }
        speed.font = UIFontMetrics(forTextStyle: .title2).scaledFont(for: .monospacedDigitSystemFont(ofSize: 24, weight: .semibold), maximumPointSize: 34)
        unit.font = .systemFont(ofSize: 12, weight: .medium)
        unit.textColor = CityInk.cream.withAlphaComponent(0.8)
        let base = UIFont.systemFont(ofSize: 25)
        road.font = UIFont(name: "InstrumentSerif-Regular", size: 25) ?? UIFont(descriptor: base.fontDescriptor.withDesign(.serif) ?? base.fontDescriptor, size: 25)
        hint.font = .systemFont(ofSize: 15, weight: .medium)
        sign.contentMode = .center
        sign.tintColor = CityInk.amber
        sign.shadow(radius: 4)
        addSubview(sign)
        road.alpha = 0; hint.alpha = 0; sign.alpha = 0
    }
    required init?(coder: NSCoder) { fatalError() }
    /// The large phone lies over these words: they make room, and come back.
    private var hushed = false
    func tick(_ dt: Float) {
        sinceRoad += dt
        let target: CGFloat = sinceRoad < 3.6 && !wasRoad.isEmpty && !hushed ? 1 : 0
        let a = road.alpha + (target - road.alpha) * CGFloat(1 - exp(-dt * (target > road.alpha ? 9 : 3)))
        road.alpha = abs(target-a) < 0.004 ? target : a
        let shown = hushed ? 0 : self.shown
        let b = hint.alpha + (shown - hint.alpha) * CGFloat(1 - exp(-dt * (shown > hint.alpha ? 9 : 3)))
        hint.alpha = abs(shown-b) < 0.004 ? shown : b
        let back: CGFloat = hushed ? 0 : 1
        for v in [speed, unit, plate] {
            let c = v.alpha + (back - v.alpha) * CGFloat(1 - exp(-dt * (back > v.alpha ? 9 : 3)))
            v.alpha = abs(back-c) < 0.004 ? back : c
        }
        sign.alpha = hint.alpha
    }
    func update(_ state: MarlowState) {
        hushed = state.hushed != 0
        var chars = state.street
        let name = withUnsafeBytes(of: &chars) { String(decoding: $0.prefix(while: { $0 != 0 }), as: UTF8.self) }
        if name != wasRoad {
            wasRoad = name
            road.text = name
            sinceRoad = 0
        }
        let miles = ControlPreferences.miles
        let number = String(Int((state.speedKmh * (miles ? 0.621371 : 1)).rounded()))
        let units = miles ? "mph" : "km/h"
        var line = state.hint
        let words = withUnsafeBytes(of: &line) { String(decoding: $0.prefix(while: { $0 != 0 }), as: UTF8.self) }
        // The old words fade away as they were. New ones replace them at once.
        if words != wasHint || state.side != wasSide || state.about != wasAbout {
            wasHint = words; wasSide = state.side; wasAbout = state.about
            shown = words.isEmpty ? 0 : 1
            if !words.isEmpty {
                hint.text = words
                let name = state.side == -1 ? "arrow.turn.up.left" : state.side == 1 ? "arrow.turn.up.right" : state.about != 0 ? "arrow.uturn.down" : state.side == 2 ? "arrow.up" : "mappin"
                sign.image = UIImage(systemName: name, withConfiguration: UIImage.SymbolConfiguration(pointSize: 14, weight: .semibold))
            }
        }
        if speed.text != number || units != unit.text || speed.isHidden != (state.driving == 0) {
            speed.text = number; unit.text = units
            speed.isHidden = state.driving == 0; plate.isHidden = speed.isHidden; unit.isHidden = speed.isHidden
            setNeedsLayout()
        }
    }
    override func layoutSubviews() {
        super.layoutSubviews()
        let wide = bounds.width > bounds.height
        // Beside the map, which the engine draws at the same place (hud::size).
        let s = safeAreaInsets, x = max(s.left, 16) + (wide ? 2 : 0) + 112 + 14, y = wide ? max(s.top, 14) + 2 : max(s.top + 4, 16) + 6
        let width = max(1, min(320, bounds.width - max(s.right, 16) - 62 - x))
        road.frame = CGRect(x: x, y: y, width: width, height: road.font.lineHeight)
        sign.frame = CGRect(x: x, y: road.frame.maxY + 2, width: 17, height: hint.font.lineHeight + 4)
        hint.frame = CGRect(x: x + 23, y: road.frame.maxY + 2, width: max(1, width - 23), height: hint.font.lineHeight + 4)
        speed.sizeToFit(); unit.sizeToFit()
        speed.frame.origin = CGPoint(x: x, y: max(y + (wide ? 110 : 104) - speed.bounds.height, hint.frame.maxY + 2))
        unit.frame.origin = CGPoint(x: speed.frame.maxX + 4, y: speed.frame.maxY-unit.bounds.height-3)
        plate.frame = speed.frame.union(unit.frame).insetBy(dx: -8, dy: -2)
    }
}
