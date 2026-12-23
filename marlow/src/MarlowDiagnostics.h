#pragma once

#if defined(__APPLE__)
#include <TargetConditionals.h>
#if TARGET_OS_IOS

#ifdef __cplusplus
extern "C" {
#endif
// Main thread. Sample once per submitted frame immediately before sg_commit().
void MarlowDiagnosticsStart(void);
void MarlowDiagnosticsFrame(void);
void MarlowDiagnosticsRate(int fps);
void MarlowDiagnosticsStop(void);

#ifdef __cplusplus
}
#endif
#endif
#endif
