import Foundation

/// The first story exactly as `tools/story.mjs` exported it. Text is never written here.
struct Story: Codable, Equatable {
    enum App: String, Codable, CaseIterable, Identifiable {
        case messages, photos, mail, notes, feed, audio
        var id: String { rawValue }
        var name: String {
            switch self {
            case .messages: "Messages"
            case .photos: "Photos"
            case .mail: "Mail"
            case .notes: "Notes"
            case .feed: "Loop"
            case .audio: "Memos"
            }
        }
    }
    struct Person: Codable, Equatable, Identifiable {
        let id: String, name: String, role: String
        var avatar: String?
        var first: String { name.split(separator: " ").first.map(String.init) ?? name }
    }
    struct Line: Codable, Equatable {
        let from: String, text: String
        var time: String?, image: String?
    }
    struct Item: Codable, Equatable, Identifiable {
        let id: String, app: App, title: String, time: String
        var from: String?, body: String?, lines: [Line]?, image: String?, label: String?
        var unlock = 0
        /// Everything readable in the record, the way an excerpt is searched for.
        var text: String { ([body ?? ""] + (lines ?? []).map(\.text)).joined(separator: "\n") }
        var short: String { label ?? title }
    }
    enum Rebuild: String, Codable { case sync, access, splice, photo }
    struct Question: Codable, Equatable {
        let title: String, prompt: String, hints: [String], solutions: [[String]], reveal: String
        var excerpts: [String: String]?, reconstruction: Rebuild?
        var required: Int { solutions[0].count }
    }
    struct Ending: Codable, Equatable { let choice: String, title: String, paragraphs: [String] }
    /// The late mail that ties the photo booth's clock to the bank's.
    struct Receipt: Codable, Equatable {
        var file = "", booth = "", session = "", camera = "", terminal = "", exposures = [String](), fall = ""
        var drift = 0, letter = "", unset = "", help = [String]()
    }
    struct Direction: Codable, Equatable { let missing: String, found: [String: String], distractions: [String: String] }
    struct Casework: Codable, Equatable { var directions = [String: Direction](), fallback = "" }
    struct Lead: Codable, Equatable { let chat: String, motive: String, complication: String }
    struct Bio: Codable, Equatable { let text: String, record: String }
    struct NightShift: Codable, Equatable {
        var title = "", ids = [String](), prompt = "", hints = [String](), reveal = "", codas = [[String]]()
    }
    struct Splice: Codable, Equatable { let speaker: String, words: String; var original: String? }
    struct Staff: Codable, Equatable, Identifiable { let id: String, name: String, job: String }
    struct Key: Codable, Equatable, Identifiable { let id: String, answer: String }
    struct Face: Codable, Equatable, Identifiable { let id: String, name: String, look: String }

    let id: String, title: String
    var teaser = "", intro = [String](), owner: String
    var people: [Person], items: [Item], questions: [Question]
    var suspects: [String], culprit: String, rebuttals = [String: String]()
    var solution = [String](), incoming = [String](), dilemma = "", endings: [Ending]
    var clock = "", date = ""
    var suspicion = [String: [String]](), receipt = Receipt(), casework = Casework()
    var leads = [String: Lead](), bios = [String: Bio](), nightShift = NightShift()
    var splice = [Splice](), staff = [Staff](), keys = [Key](), faces = [Face](), poses = [String]()
    var waves = [String: [Double]]()

    static func load(_ url: URL) throws -> Story { try JSONDecoder().decode(Story.self, from: Data(contentsOf: url)) }

    /// The story in the app. A build without it cannot run at all, so say so plainly.
    static let main: Story = {
        guard let url = PhoneFiles.url("story", "json") else { fatalError("story.json is not in the app") }
        do { return try load(url) } catch { fatalError("story.json could not be read: \(error)") }
    }()

    func item(_ id: String) -> Item? { items.first { $0.id == id } }
    func person(_ id: String?) -> Person? { id.flatMap { id in people.first { $0.id == id } } }
    /// A person's name, or the sender exactly as written.
    func byline(_ from: String?) -> String { person(from)?.name ?? from ?? "" }
}

/// Finds a bundled file whether the folder was added as a group or as a folder reference.
enum PhoneFiles {
    static func url(_ name: String, _ ext: String) -> URL? {
        for folder in [nil, "PhoneAssets", "Story"] as [String?] {
            if let url = Bundle.main.url(forResource: name, withExtension: ext, subdirectory: folder) { return url }
        }
        return nil
    }
}

extension Story.Receipt {
    private func seconds(_ stamp: String) -> Int {
        let p = stamp.split(separator: ":").compactMap { Int($0) }
        return p.count == 3 ? p[0] * 3600 + p[1] * 60 + p[2] : 0
    }
    /// A camera stamp moved by whole minutes, as `h:mm:ss`.
    func adjust(_ stamp: String, by minutes: Int) -> String {
        let t = seconds(stamp) + minutes * 60
        return String(format: "%d:%02d:%02d", t / 3600, t / 60 % 60, t % 60)
    }
    /// Minutes past the hour on the camera's own clock, for the dial.
    var cameraMinute: Double { Double(seconds(camera) % 3600) / 60 }
}
