import Foundation
import os

/// What this phone can afford, asked of the phone itself and never looked up by its name.
/// Speed and heat are the Governor's; this is memory.
enum Means {
    /// Bytes the game may still take before the system closes it. It changes from moment to moment.
    static var free: Int {
        let ram = Int(clamping: ProcessInfo.processInfo.physicalMemory)
        if let pretend { return pretend > 0 ? min(ram, max(0, pretend - held)) : max(0, unsaid - held) }
        if mac { return ram / 2 }                                   // no such limit there
        #if os(iOS)
        let n = Int(clamping: os_proc_available_memory())
        if n > 0 { return min(n, ram) }
        #endif
        return max(0, unsaid - held)
    }
    /// What the game goes by where the system names no limit, or none that can be true. It gives the small size.
    private static let unsaid = 3_000_000_000
    private static let mac = ProcessInfo.processInfo.isMacCatalystApp || ProcessInfo.processInfo.isiOSAppOnMac
    /// "-pretend MB": as if the system let the game have only so much; 0: as if it named no limit. For trying a small phone on a Mac.
    private static let pretend: Int? = UserDefaults.standard.object(forKey: "pretend") == nil ? nil : UserDefaults.standard.integer(forKey: "pretend") * 1_000_000
    /// What the game holds now, counted the way the system counts it.
    static var held: Int {
        var i = task_vm_info_data_t(), n = mach_msg_type_number_t(MemoryLayout<task_vm_info_data_t>.size / MemoryLayout<natural_t>.size)
        let k = withUnsafeMutablePointer(to: &i) { $0.withMemoryRebound(to: integer_t.self, capacity: Int(n)) { task_info(mach_task_self_, task_flavor_t(TASK_VM_INFO), $0, &n) } }
        return k == KERN_SUCCESS ? Int(i.phys_footprint) : 0
    }
    /// Kept back always, for the system's own bursts: a call, a picture being saved, a texture on its way in.
    static let spare = 350_000_000
    /// May this be loaded now?
    static func affords(_ bytes: Int) -> Bool { free - spare > bytes }
    /// Time to let the least needed thing go.
    static var tight: Bool { free < spare }

    enum Size: Int, Comparable { case small, middle, large; static func < (a: Size, b: Size) -> Bool { a.rawValue < b.rawValue } }
    /// How much of everything to carry, settled once from what the game was given: Stage.load asks before anything is read, or the title's own rooms would count against it.
    static let size: Size = { let n = free; return n > large ? .large : n > middle ? .middle : .small }()
    /// The least that must still be free at that moment. Middle is for 3.65 GB granted: at the theatre door it held up to 3.35 on a Mac, and 0.3 stay free. The app itself has taken about 70 MB by then.
    private static let large = 4_200_000_000, middle = 3_580_000_000

    /// How many of the other cars may be bent at one time. A bent one costs about 4.5 MB, the player's and what all of them share about 35.
    static var wrecks: Int { !affords(12_000_000) ? 0 : size == .large ? 4 : size == .middle ? 2 : 1 }

    static var words: String { "\(free / 1_000_000) MB free, \(size)" }
}
