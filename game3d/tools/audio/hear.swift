import AVFoundation
import Foundation
import Speech
// hear FILE...  -> one JSON line per file: what this Mac hears in it, with times. On this machine only.
@main struct Hear {
    static func main() async {
        do {
            guard let want = await SpeechTranscriber.supportedLocale(equivalentTo: Locale(identifier: "en_US")) else { exit(3) }
            let t0 = SpeechTranscriber(locale: want, transcriptionOptions: [], reportingOptions: [], attributeOptions: [.audioTimeRange])
            let status = await AssetInventory.status(forModules: [t0])
            FileHandle.standardError.write("speech model: \(status)\n".data(using: .utf8)!)
            
            for path in CommandLine.arguments.dropFirst() {
                let t = SpeechTranscriber(locale: want, transcriptionOptions: [], reportingOptions: [], attributeOptions: [.audioTimeRange])
                let a = SpeechAnalyzer(modules: [t])
                let f = try AVAudioFile(forReading: URL(fileURLWithPath: path))
                let r = Task { () -> [[String: Any]] in
                    var out: [[String: Any]] = []
                    for try await x in t.results { for run in x.text.runs { if let q = run.audioTimeRange { out.append(["w": String(x.text[run.range].characters), "a": q.start.seconds, "b": q.end.seconds]) } } }
                    return out
                }
                if let end = try await a.analyzeSequence(from: f) { try await a.finalizeAndFinish(through: end) } else { await a.cancelAndFinishNow() }
                let words = try await r.value
                let d = try JSONSerialization.data(withJSONObject: ["file": path, "seconds": Double(f.length) / f.processingFormat.sampleRate, "text": words.map { $0["w"] as! String }.joined(), "words": words])
                print(String(data: d, encoding: .utf8)!)
            }
        } catch { print("failed:", error); exit(1) }
    }
}
