#pragma once
#include <cstdint>
#if defined(__APPLE__)
#include <TargetConditionals.h>
#if TARGET_OS_IPHONE && !TARGET_OS_SIMULATOR
#include <os/proc.h>
#define MARLOW_ASKS_MEMORY 1
#endif
#elif defined(__ANDROID__)
#include <unistd.h>
#endif

// What this phone can afford, as in Engine/Means.swift. Speed and heat are the
// governor's; this is memory, asked of the phone itself.
namespace means {
enum Size {small,middle,large};
inline int pretend=-1; // a test's: as if it were this size
// Settled once at the start. A browser on a touchscreen counts as small: it
// closes a page that grows, and doesn't say when.
inline Size size(bool mobile){
    if(pretend>=0)return Size(pretend);
    auto from=[](uint64_t n){return n>4200000000u?large:n>2500000000u?middle:small;};
    (void)from;
#if defined(MARLOW_ASKS_MEMORY)
    (void)mobile;
    static const Size first=from(os_proc_available_memory());
    return first;
#elif defined(__EMSCRIPTEN__)
    return mobile?small:large;
#elif defined(__ANDROID__)
    (void)mobile; // nobody says what a game may take: half, as the native one supposes where it is not told
    static const Size first=from(uint64_t(sysconf(_SC_PHYS_PAGES))*uint64_t(sysconf(_SC_PAGESIZE))/2);
    return first;
#else
    return mobile?middle:large;
#endif
}
inline int pinch=-1; // a test's: as if it were tight, or not
// Time to let the least needed thing go: less left than the system's own bursts take.
inline bool tight(){
    if(pinch>=0)return pinch>0;
#if defined(MARLOW_ASKS_MEMORY)
    return os_proc_available_memory()<350000000u;
#else
    return false;
#endif
}
}
