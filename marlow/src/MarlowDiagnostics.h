#pragma once

#if defined(__APPLE__)
#include <TargetConditionals.h>
#if TARGET_OS_IOS
#ifdef __OBJC__
@class NSString, UIView;
#endif

#ifdef __cplusplus
extern "C" {
#endif
// Main thread. Sample once per submitted frame immediately before sg_commit().
void MarlowDiagnosticsStart(void);
void MarlowDiagnosticsFrame(void);
void MarlowDiagnosticsStop(void);

#ifdef __OBJC__
NSString * _Nonnull MarlowDiagnosticsText(void);
void MarlowDiagnosticsShare(UIView * _Nonnull anchor);
#endif
#ifdef __cplusplus
}
#endif
#endif
#endif
