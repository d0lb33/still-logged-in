#ifndef MARLOW_CONTROLS_BRIDGE_H
#define MARLOW_CONTROLS_BRIDGE_H
#include "../MarlowBridge.h"
#include "../MarlowDiagnostics.h"
#ifdef __cplusplus
extern "C" {
#endif
// The map is drawn by the renderer. Keep its hit area in one coordinate system.
int MarlowOverMinimap(float x, float y);
#ifdef __cplusplus
}
#endif
#endif
