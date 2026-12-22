// Apple backends in the portable platform layer require Objective-C.
#include "sokol.c"

#if TARGET_OS_IOS
// Sokol's native interop API exposes its command queue but not the in-flight
// Metal buffer. Observe that buffer before sg_commit; never submit it here.
const void* MarlowMetalCommandBuffer(void) {
    return (__bridge const void*)_sg.mtl.cmd_buffer;
}
#endif
