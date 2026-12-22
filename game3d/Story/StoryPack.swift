import Foundation

/// One story, opened from any folder: `pack.json`, `story.json`, `evidence.json` and `phone/`.
/// The rooms, materials and audio beside them belong to the game.
struct StoryPack {
    let url: URL
    /// Names the save file. Lower case letters, digits and hyphens.
    let id: String
    let version: String
    let story: Story
    let phone: PhoneDressing

    enum Problem: LocalizedError {
        case badId(String), story(String)
        var errorDescription: String? {
            switch self {
            case .badId(let id): "“\(id)” cannot be used as a story id."
            case .story(let why): "This story could not be opened. \(why)"
            }
        }
    }

    init(url: URL) throws {
        func read<T: Decodable>(_ path: String, _ type: T.Type) throws -> T? {
            let file = url.appending(path: path)
            guard FileManager.default.fileExists(atPath: file.path) else { return nil }
            do { return try JSONDecoder().decode(type, from: Data(contentsOf: file)) }
            catch { throw Problem.story("\(path): \(error)") }
        }
        guard var story = try read("story.json", Story.self) else { throw Problem.story("story.json is missing.") }
        story.evidence = try read("evidence.json", Story.Evidence.self)
        story.waves = try read("phone/waveforms.json", [String: [Double]].self)
        let known = Set(story.items.map(\.id))
        if let stray = story.worldFirst.first(where: { !known.contains($0) }) { throw Problem.story("evidence.json names “\(stray)”, which is not a record.") }

        let head = try read("pack.json", Head.self)
        let id = head?.id ?? story.id
        guard !id.isEmpty, id.allSatisfy({ "abcdefghijklmnopqrstuvwxyz0123456789-".contains($0) }) else { throw Problem.badId(id) }
        self.url = url
        self.id = id
        version = head?.version ?? "0"
        self.story = story
        phone = try read("phone/phone.json", PhoneDressing.self) ?? PhoneDressing()
    }

    /// The two lines of `pack.json` needed here. The version may be text or a number.
    private struct Head: Decodable {
        let id: String, version: String
        enum Key: String, CodingKey { case id, version }
        init(from decoder: Decoder) throws {
            let c = try decoder.container(keyedBy: Key.self)
            id = try c.decode(String.self, forKey: .id)
            if let text = try? c.decode(String.self, forKey: .version) { version = text }
            else { version = String(describing: try c.decode(Decimal.self, forKey: .version)) }
        }
    }
}

/// Finds a picture, clip or font: the open story's own first, then what every story shares.
enum PhoneFiles {
    /// The open pack. Set when a `CaseStore` opens one, before anything is drawn.
    nonisolated(unsafe) static var pack: URL?
    static func url(_ name: String, _ ext: String) -> URL? {
        if let own = story(name, ext) { return own }
        return Bundle.main.url(forResource: name, withExtension: ext, subdirectory: "PhoneAssets") ?? Bundle.main.url(forResource: name, withExtension: ext)
    }
    /// Only the story's own.
    static func story(_ name: String, _ ext: String) -> URL? {
        guard let file = pack?.appending(path: "phone/\(name).\(ext)"), FileManager.default.fileExists(atPath: file.path) else { return nil }
        return file
    }
}

/// How this story's phone and board look and speak, beyond the records themselves. `phone/phone.json`.
/// Everything has a plain fallback, so a story only says what it needs to.
struct PhoneDressing: Decodable {
    struct Crop: Decodable { var image = "", x = 0.5, y = 0.5 }
    struct Portrait: Decodable { let record: String, image: String, x: Double, y: Double }
    struct Mark: Decodable { let at: Double, words: String }
    struct Accuse: Decodable { var title = "Who did it?", ask = "", clock = "" }

    var wallpaper = Crop()
    /// The photo on the home screen, and the record it opens.
    var portrait: Portrait?
    /// The phone's clock and battery after each deduction, and the clock once somebody has been named.
    var clock = [String](), battery = [Int](), late: String?
    /// When each described sound begins in a clip. The words must be the record's own.
    var marks = [String: [Mark]]()
    /// Records whose paper copy is not the usual kind: "letter", "card" or "ledger".
    var paper = [String: String]()
    /// Width over height for a record's print on the board.
    var shape = [String: Double]()
    /// What the player thinks when they tap the message field.
    var refusal = "Not my conversation."
    var accuse = Accuse()
    /// Shown once every record of the side story is found.
    var sideFound = ""
    var sync: Sync?, access: Access?, splice: Cut?, photo: Strip?

    /// Two recordings of one moment. Slide the second until they agree.
    struct Sync: Decodable {
        struct Track: Decodable { let record: String, name: String }
        let title: String, ask: String, still: Track, moving: Track
        /// Where it starts, in steps from true, how far it goes either way, and how long a step is.
        let start: Int, low: Int, high: Int, step: Double
        let hint: String, set: String, error: String, foot: String
    }
    /// A door's log to trace, then keys to hand out.
    struct Access: Decodable {
        struct Slip: Decodable { let contains: String, line: String }
        struct Route: Decodable { let title: String, ask: String, answer: [String], hint: String, slips: [Slip], error: String, foot: String }
        struct Keys: Decodable { let title: String, ask: String, record: String, words: [String], hint: String, errors: [String], symbols: [String] }
        /// The record whose lines read "time  IN or OUT  pass  name".
        let log: String, route: Route, keys: Keys
    }
    /// One line of a tape was put there later.
    struct Cut: Decodable { let title: String, ask: String, after: String, image: String, x: Double, y: Double, old: String, hint: String, errors: [String] }
    /// Four frames from a photo booth, two by two.
    struct Strip: Decodable {
        struct Faces: Decodable { let title: String, ask: String, answer: [String], hint: String, error: String, look: String }
        struct Told: Decodable { let record: String, contains: String, ask: String }
        struct Frames: Decodable { let title: String, ask: String, answer: [String], hint: String, error: String, told: Told? }
        let image: String, label: String, faces: Faces, frames: Frames
    }

    private enum Key: String, CodingKey {
        case wallpaper, portrait, clock, battery, late, marks, paper, shape, refusal, accuse, sideFound, sync, access, splice, photo
    }
    init() {}
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: Key.self)
        func take<T: Decodable>(_ key: Key, _ old: T) throws -> T { try c.decodeIfPresent(T.self, forKey: key) ?? old }
        wallpaper = try take(.wallpaper, wallpaper)
        portrait = try c.decodeIfPresent(Portrait.self, forKey: .portrait)
        clock = try take(.clock, clock)
        battery = try take(.battery, battery)
        late = try c.decodeIfPresent(String.self, forKey: .late)
        marks = try take(.marks, marks)
        paper = try take(.paper, paper)
        shape = try take(.shape, shape)
        refusal = try take(.refusal, refusal)
        accuse = try take(.accuse, accuse)
        sideFound = try take(.sideFound, sideFound)
        sync = try c.decodeIfPresent(Sync.self, forKey: .sync)
        access = try c.decodeIfPresent(Access.self, forKey: .access)
        splice = try c.decodeIfPresent(Cut.self, forKey: .splice)
        photo = try c.decodeIfPresent(Strip.self, forKey: .photo)
    }
}
