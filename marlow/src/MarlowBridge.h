#pragma once
#include <stdint.h>
#include "MarlowControls.h"
#include "preferences.h"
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
    // One line about the next corner. side: -1 left, 1 right, 2 straight on, 0 none.
    char hint[96];
    int side, about;
    // What the car radio plays and says, or empty. Good until the next frame.
    const char *record, *radioWords;
    int found, places; // of the city, for the pause page
    // There is something to watch: 1 the driving controls step aside until a
    // finger wants them, 2 even then. hushed: no words beside the map either.
    int veil, hushed;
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
// The small keys the game draws itself (the window, the phone), for a reader of
// the screen: where they are, what they are called, and in nearby what to press.
int MarlowKeys(MarlowDot* out, int capacity);
void MarlowPressKey(int key);
// What the game draws over the picture around a phone in the hand, for VoiceOver:
// words and buttons under the names of the native game. It is empty until the
// host has said that somebody listens. key and label together name a button;
// labels are good until the next frame.
typedef struct MarlowSpoken {
    float x, y, width, height;
    int key, button, enabled;
    const char* label;
} MarlowSpoken;
void MarlowVoiceOver(int running);
int MarlowSpokenList(MarlowSpoken* out, int capacity);
void MarlowPressSpoken(int key, const char* label);
void MarlowListenSpoken(int key); // the reader has come to this one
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
// A finger lies on the part one looks round with, moving or not.
void MarlowLookHeld(int held);
void MarlowDestination(float east,float north);
// Straight to a place that was found before, by its number on the map.
void MarlowTravel(int place);
// How hard the phone should be shaken, 0 to 1, for what the car met or the hand
// met since the last call. Taken once: none is lost between two frames and none comes twice.
float MarlowTakeBump(void);
// The other ways the phone shakes, taken once as well: 0 not at all, 1 a soft
// knock (her phone, somewhere), 2 a warning (a phone rings here), 3 an error
// (she declined, a wrong code).
int MarlowTakeNotice(void);
void MarlowClearInput(void);

#if defined(__APPLE__)
#include <TargetConditionals.h>
#if TARGET_OS_IOS
void MarlowSampleControls(float dt);
void MarlowCancelControls(void);
// What the window's edges take at this moment: top, right, bottom, left, in
// points. 0 while there is no window.
int MarlowSafeArea(float edges[4]);
#endif
void MarlowInstallControls(void);
void MarlowRefreshControls(MarlowState state);
void MarlowRemoveControls(void);
#endif
#ifdef __cplusplus
}
#endif
