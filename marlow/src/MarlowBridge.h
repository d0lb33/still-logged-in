#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

// Native interfaces call on the game/UI thread. Values are copied, never borrowed.
typedef enum MarlowAction {
    MarlowEnterExit, MarlowCamera, MarlowHorn, MarlowRadio, MarlowReset,
    MarlowHandbrake, MarlowThrottle, MarlowBrake, MarlowSteer, MarlowMap,
    MarlowWalkForward, MarlowWalkRight, MarlowQuality, MarlowRun
} MarlowAction;
typedef struct MarlowState {
    int driving, canEnter, canLeave, view, station, mapOpen;
    float speedKmh, rpm;
    int gear, ultra;
    float x,y,yaw,carX,carY,waypointMetres;
    char street[64];
} MarlowState;

MarlowState MarlowGetState(void);
// Quality uses 0 for Balanced and 1 for Ultra. Buttons fire on positive value. Continuous inputs take 0..1, axes -1..1.
// Always send zero on release/cancel for held pedals, horn and axes.
void MarlowInput(MarlowAction action, float value);
void MarlowLook(float deltaX,float deltaY);
void MarlowDestination(float east,float north);
void MarlowClearInput(void);

#if defined(__APPLE__)
#include <TargetConditionals.h>
#if TARGET_OS_IOS
void MarlowSampleControls(float dt);
void MarlowCancelControls(void);
#endif
void MarlowInstallControls(void);
void MarlowRefreshControls(MarlowState state);
void MarlowRemoveControls(void);
#endif
#ifdef __cplusplus
}
#endif
