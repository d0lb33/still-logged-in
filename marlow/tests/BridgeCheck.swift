// Type-check against the public interface on both Apple SDKs.
func driveFromSwift() {
    let state = MarlowGetState()
    if state.canEnter != 0 { MarlowInput(MarlowEnterExit, 1) }
    MarlowInput(MarlowThrottle, 0.4)
    MarlowInput(MarlowSteer, -0.3)
    MarlowLook(1, 2)
    MarlowDestination(0, -2.4)
    MarlowClearInput()
}
