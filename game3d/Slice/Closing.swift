import SwiftUI

/// After the title: the end of the part, said quietly, and what one may do now.
struct Closing: View {
    @ObservedObject var slice: Slice
    var body: some View {
        VStack(spacing: 0) {
            Spacer()
            Text("End of part one").font(.serif(34, .title)).foregroundStyle(Ink.cream)
            Spacer()
            HStack(spacing: 14) {
                Button { slice.goOn() } label: { Text("Drive around the city").font(.system(.body, weight: .semibold)).frame(maxWidth: .infinity, minHeight: 52).foregroundStyle(Ink.black).background(Ink.cream, in: RoundedRectangle(cornerRadius: 14)) }
                Button { slice.stage?.leaveSlice() } label: { Text("Back to the title").font(.system(.body, weight: .medium)).frame(maxWidth: .infinity, minHeight: 52).foregroundStyle(Ink.cream).overlay(RoundedRectangle(cornerRadius: 14).stroke(Ink.cream.opacity(0.35))).contentShape(Rectangle()) }
            }
            .frame(maxWidth: 520)
        }
        .padding(.horizontal, 30).padding(.vertical, 24).frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}
