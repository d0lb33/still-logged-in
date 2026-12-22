import SwiftUI

/// The car radio: off, one station, the other, off. It says what is playing for a moment, and what is being said if captions are on.
struct RadioButton: View {
    let radio: Radio, words: Bool
    @State private var shown = false
    @State private var turn = 0
    private func press() {
        if !radio.on { radio.on = true } else if radio.tuned + 1 < radio.stations.count { radio.next() } else { radio.next(); radio.on = false }
        turn += 1; shown = true
        let mine = turn
        DispatchQueue.main.asyncAfter(deadline: .now() + 4) { if mine == turn { shown = false } }
    }
    var body: some View {
        TimelineView(.periodic(from: .now, by: 0.25)) { _ in
            HStack(alignment: .top, spacing: 12) {
                Spacer()
                VStack(alignment: .trailing, spacing: 3) {
                    if shown {
                        Text(radio.on ? radio.station?.name ?? "" : "Radio off").font(.system(.callout, weight: .semibold))
                        if radio.on, let r = radio.record { Text(r.title).font(.footnote) }
                    } else if radio.on, words, let l = radio.line { Text(l.text).font(.footnote).multilineTextAlignment(.trailing).frame(maxWidth: 250, alignment: .trailing) }
                }
                .foregroundStyle(Ink.cream).shadow(color: .black, radius: 3).padding(.top, 8).allowsHitTesting(false)
                Button(action: press) {
                    Image(systemName: radio.on ? "radio.fill" : "radio").font(.system(size: 17, weight: .medium)).foregroundStyle(Ink.cream.opacity(0.92)).frame(width: 50, height: 50).background(.black.opacity(0.38), in: Circle())
                }
                .accessibilityLabel("Radio").accessibilityValue(radio.on ? radio.station?.name ?? "On" : "Off")
            }
        }
        .frame(height: 50, alignment: .top)
    }
}
