// Apple backends in the portable platform layer require Objective-C.
#include "sokol.c"

#if TARGET_OS_IOS
// Change the actual Metal display cadence. Skipping work in frame() still
// wakes the app and acquires drawables at the panel's maximum refresh rate.
void MarlowDisplayRate(int fps) {
    CADisplayLink *link = _sapp.mtl.display_link;
    if (link && link.preferredFrameRateRange.preferred != fps)
        link.preferredFrameRateRange = CAFrameRateRangeMake(fps, fps, fps);
}
// Sokol's native interop API exposes its command queue but not the in-flight
// Metal buffer. Observe that buffer before sg_commit; never submit it here.
const void* MarlowMetalCommandBuffer(void) {
    return (__bridge const void*)_sg.mtl.cmd_buffer;
}
#endif
