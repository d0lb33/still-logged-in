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
    func tick(_ dt: Float) {
        sinceRoad += dt
        let target: CGFloat = sinceRoad < 3.6 && !wasRoad.isEmpty ? 1 : 0
        let a = road.alpha + (target - road.alpha) * CGFloat(1 - exp(-dt * (target > road.alpha ? 9 : 3)))
        road.alpha = abs(target-a) < 0.004 ? target : a
        let b = hint.alpha + (shown - hint.alpha) * CGFloat(1 - exp(-dt * (shown > hint.alpha ? 9 : 3)))
        hint.alpha = abs(shown-b) < 0.004 ? shown : b
        sign.alpha = hint.alpha
    }
    func update(_ state: MarlowState) {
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
        let unitScale = min(bounds.width,bounds.height)/416
        let x = (wide ? 168 : 128) * unitScale + 14
        let y = max(safeAreaInsets.top + 4, (wide ? 16 : 67)*unitScale)
        let width = max(1, min(320, bounds.width - safeAreaInsets.right - 82 - x))
        road.frame = CGRect(x: x, y: y, width: width, height: road.font.lineHeight)
        sign.frame = CGRect(x: x, y: road.frame.maxY + 2, width: 17, height: hint.font.lineHeight + 4)
        hint.frame = CGRect(x: x + 23, y: road.frame.maxY + 2, width: max(1, width - 23), height: hint.font.lineHeight + 4)
        speed.sizeToFit(); unit.sizeToFit()
        speed.frame.origin = CGPoint(x: x, y: max(y+(wide ? 109 : 107)*unitScale-speed.bounds.height, hint.frame.maxY + 2))
        unit.frame.origin = CGPoint(x: speed.frame.maxX + 4, y: speed.frame.maxY-unit.bounds.height-3)
        plate.frame = speed.frame.union(unit.frame).insetBy(dx: -8, dy: -2)
    }
}
