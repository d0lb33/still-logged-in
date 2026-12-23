import UIKit

// The portable fragment shader draws the same two stops, rim and pressed
// scale. UIKit owns the hit area, accessibility and interruption handling.
extension UIColor {
    convenience init(marlow value: UInt32) {
        self.init(red: CGFloat(value >> 24) / 255, green: CGFloat(value >> 16 & 255) / 255,
                  blue: CGFloat(value >> 8 & 255) / 255, alpha: CGFloat(value & 255) / 255)
    }
}

final class ButtonSurface: CAGradientLayer {
    var fill: UIColor? { didSet { refresh() } }
    override init() {
        super.init()
        cornerCurve = .circular
        borderWidth = 0.85
        borderColor = UIColor(marlow: MARLOW_EDGE).cgColor
        shadowOpacity = 0.20
        shadowOffset = CGSize(width: 0, height: 2)
        shadowRadius = 4
        refresh()
    }
    override init(layer: Any) { super.init(layer: layer) }
    required init?(coder: NSCoder) { fatalError() }

    private func refresh() {
        let opaque = UIAccessibility.isReduceTransparencyEnabled || UIAccessibility.isDarkerSystemColorsEnabled
        let top = fill ?? UIColor(marlow: MARLOW_SURFACE_TOP)
        let base = fill ?? UIColor(marlow: MARLOW_SURFACE)
        colors = [top,base].map { opaque ? $0.withAlphaComponent(1).cgColor : $0.cgColor }
    }
    func fit(_ rect: CGRect) {
        guard !rect.isEmpty else { return }
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        frame = rect
        cornerRadius = rect.height / 2
        shadowPath = UIBezierPath(roundedRect: bounds, cornerRadius: cornerRadius).cgPath
        CATransaction.commit()
    }
    static func press(_ control: UIView, _ down: Bool) {
        let scale = CGFloat(MARLOW_PRESS)
        let motion = !UIAccessibility.isReduceMotionEnabled
        UIView.animate(withDuration: motion ? (down ? 0.075 : Double(MARLOW_RELEASE_SECONDS)) : 0,
                       delay: 0, options: [.allowUserInteraction, .beginFromCurrentState, .curveEaseOut]) {
            control.transform = down && motion ? CGAffineTransform(scaleX: scale, y: scale) : .identity
            control.alpha = down ? 0.81 : 1
        }
    }
}

final class MarlowButton: UIButton {
    private let plate = ButtonSurface()
    override init(frame: CGRect) {
        super.init(frame: frame)
        // UIButton.Configuration can reorder its content during layout.
        plate.zPosition = -1
        layer.insertSublayer(plate, at: 0)
        tintColor = UIColor(marlow: MARLOW_TYPE)
    }
    required init?(coder: NSCoder) { fatalError() }
    func caption(_ title: String, symbol: String, size: CGFloat) {
        accessibilityLabel = title
        setTitle(title, for: .normal)
        setImage(UIImage(systemName: symbol, withConfiguration: UIImage.SymbolConfiguration(pointSize: size, weight: .semibold))?
            .withTintColor(UIColor(marlow: MARLOW_TYPE), renderingMode: .alwaysOriginal), for: .normal)
        setTitleColor(UIColor(marlow: MARLOW_TYPE), for: .normal)
        setTitleColor(UIColor(marlow: MARLOW_ACCENT), for: .highlighted)
        titleLabel?.font = UIFontMetrics(forTextStyle: .body).scaledFont(for: .systemFont(ofSize: size, weight: .semibold), maximumPointSize: size + 3)
        titleLabel?.adjustsFontSizeToFitWidth = true
        titleLabel?.minimumScaleFactor = 0.78
        invalidateIntrinsicContentSize()
        setNeedsLayout()
    }
    override var intrinsicContentSize: CGSize {
        guard let title = currentTitle, !title.isEmpty, let icon = currentImage, let label = titleLabel else {
            return super.intrinsicContentSize
        }
        return CGSize(width: ceil((title as NSString).size(withAttributes: [.font: label.font!]).width + icon.size.width + 40),
                      height: max(48, ceil(label.font.lineHeight + 24)))
    }
    override func sizeThatFits(_ size: CGSize) -> CGSize { intrinsicContentSize }
    override func layoutSubviews() {
        super.layoutSubviews()
        plate.fit(bounds)
        imageView?.layer.zPosition = 1
        guard let title = currentTitle, !title.isEmpty, let icon = currentImage, let label = titleLabel else { return }
        let w = min(bounds.width - icon.size.width - 26, intrinsicContentSize.width - icon.size.width - 40)
        let x = (bounds.width - w - icon.size.width - 8) / 2
        imageView?.frame = CGRect(x: x, y: (bounds.height-icon.size.height)/2, width: icon.size.width, height: icon.size.height)
        label.frame = CGRect(x: x + icon.size.width + 8, y: 0, width: max(1,w), height: bounds.height)
    }
    override var isHighlighted: Bool {
        didSet { if isHighlighted != oldValue { ButtonSurface.press(self, isHighlighted) } }
    }
}
