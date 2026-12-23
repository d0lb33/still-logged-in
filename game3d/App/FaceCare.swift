import Foundation

/// Which form Sam's face has. Memory chooses between full and lean (Means.size), heat and the level ask for light, and this is the net under a small phone that is slow as well:
/// pictures late for two seconds with his face in view, and it is light at once, without waiting for the levels to go down one by one.
struct FaceCare {
    private(set) var light = false
    private var slips = 0, well = 0
    /// Once a second. late: seconds in a row in which the chip was behind. It comes back while nobody looks, after a minute without trouble, and only once: a phone that slips twice keeps the light one.
    mutating func second(small: Bool, late: Int, inView: Bool) {
        guard small else { light = false; return }
        if !light { if late >= 2, inView { light = true; slips += 1; well = 0 }; return }
        well = late > 0 ? 0 : well + 1
        if well >= 60, !inView, slips < 2 { light = false }
    }
}
