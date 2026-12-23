#pragma once
#include <stdint.h>
#include "MarlowControls.h"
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
    int story, modal, indoors, rings, nativeHUD, parkedIntro, paused;
} MarlowState;

// The native overlay copies these UTF-8 strings on the UI thread before
// sending input or advancing the game. No string is owned by the caller.
typedef struct MarlowDialogue {
    const char *speaker, *words, *caption, *hint, *prompt;
    int phone, flashlight, lit, call, hangingUp, replies;
} MarlowDialogue;
typedef enum MarlowStoryAction {
    MarlowPause, MarlowPhone, MarlowFlashlight, MarlowCall, MarlowHangUp,
    MarlowLetGo, MarlowPress, MarlowPlayEvidence, MarlowInteract, MarlowResume, MarlowTitle
} MarlowStoryAction;
// Anchors use the entire drawable, including safe areas. A coordinate pair is
// normalized from the top left. Copy labels immediately on the game thread.
typedef struct MarlowDot {
    float x, y;
    int nearby;
    const char* label;
} MarlowDot;
int MarlowDots(MarlowDot* out, int capacity);
int MarlowTap(float nx, float ny);
int MarlowHolding(void);
void MarlowSpin(float dx, float dy);
int MarlowGrab(float nx, float ny);
void MarlowPull(float dx, float dy);
void MarlowReleaseDoor(void);
// Positive factors are relative to the previous span. Zero ends the pinch.
void MarlowPinch(float factor);
const char* MarlowObjective(void);
MarlowDialogue MarlowGetDialogue(void);
void MarlowChoose(MarlowStoryAction action);
MarlowState MarlowGetState(void);
int MarlowStoryHit(float nx, float ny);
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
void MarlowToggleGraphics(void);
void MarlowCancelControls(void);
#endif
void MarlowInstallControls(void);
void MarlowRefreshControls(MarlowState state);
void MarlowRemoveControls(void);
#endif
#ifdef __cplusplus
}
#endif
