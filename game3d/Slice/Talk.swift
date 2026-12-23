import Foundation

/// Who is speaking, and as part of what. Slice.say asks it whose turn it is.
enum Talk {
    /// none: by themselves. talk: inside one, a question and all that follows from it. remark: something said by the way. cry: what a crash gets out of him.
    enum Part: String { case none, talk, remark, cry }
    @TaskLocal static var part = Part.none
    /// A remark whose moment has passed.
    struct Dropped: Error {}
    /// For the tests. at: seconds into the line.
    struct Heard {
        enum What: String { case began, ended, cut, dropped, opened, closed }          // the last two: a whole talk
        let what: What, id: String, at: Double, part: Part
        init(_ w: What, _ i: String, _ a: Double, _ p: Part) { (what, id, at, part) = (w, i, a, p) }
    }
}
