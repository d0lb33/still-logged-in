// Use the scene's safe content, including asymmetric side insets. Keep the
// division between panes centered on the full window when it has room.
export function caseLayout(
  width: number,
  height: number,
  insets: { top: number; bottom: number; left: number; right: number },
) {
  const usableWidth = width - insets.left - insets.right
  const usableHeight = height - insets.top - insets.bottom
  const wide = usableWidth >= 720 && usableHeight >= 475
  const desk = wide && usableWidth >= 1040 && usableHeight >= 690
  const gap = desk ? 28 : 40
  const margin = desk ? 32 : 10
  const half = width / 2 - insets.left - margin - gap / 2
  const phoneWidth = Math.max(326, Math.min(half, usableWidth - margin * 2 - gap - 334))
  return { width: usableWidth, height: usableHeight, wide, desk, gap, margin, phoneWidth }
}
