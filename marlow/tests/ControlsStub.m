#include "ControlsStub.h"
#include <string.h>

static MarlowState current;
static MarlowDialogue line;
static int last = -1;
MarlowDialogue MarlowGetDialogue(void) { return line; }
void MarlowChoose(MarlowStoryAction action) { last = action; }
int StubChoice(void) { return last; }
void StubDialogue(int scene) {
    last = -1;
    line = (MarlowDialogue){0};
    if(scene == 1) {
        line.phone = line.flashlight = line.call = 1;
        line.speaker = "Jules";
        line.words = "People still ask me if I remember it.";
        line.prompt = "Read fire notice";
    } else if(scene == 2) {
        line.replies = 1;
        line.speaker = "Sam";
        line.words = "I thought you said we were going to drive up by the lookout.";
    } else if(scene == 3) {
        line.phone = 1;
        line.hint = "Get out and go to the Marlow’s doors.";
    }
}
static float values[MarlowRun+1];
static unsigned presses[MarlowRun+1];

void StubSetState(MarlowState state) {
    current = state;
    memset(presses, 0, sizeof presses);
}
float StubValue(MarlowAction action) { return values[action]; }
unsigned StubPresses(MarlowAction action) { return presses[action]; }

MarlowState MarlowGetState(void) { return current; }
void MarlowInput(MarlowAction action, float value) {
    values[action] = value;
    if (value > 0) ++presses[action];
}
void MarlowClearInput(void) { memset(values, 0, sizeof values); }
int MarlowStoryHit(float x, float y) { return 0; }
int MarlowOverMinimap(float x, float y) { return 0; }
void MarlowLook(float dx, float dy) {}
static int looking;
void MarlowLookHeld(int held) { looking = held; }
int StubLooking(void) { return looking; }
void MarlowDestination(float east, float north) {}
void MarlowTravel(int place) {}
static float bump;
void StubBump(float strength) { bump = strength; }
static int notice;
void StubNotice(int kind) { notice = kind; }
int MarlowTakeNotice(void) { int k = notice; notice = 0; return k; }
float MarlowTakeBump(void) { float b = bump; bump = 0; return b; }

static int holding, released, taps;
static float pull, spin, pinch;
void StubHolding(int value) { holding = value; }
int StubTaps(void) { return taps; }
int StubReleased(void) { return released; }
float StubPull(void) { return pull; }
float StubSpin(void) { return spin; }
float StubPinch(void) { return pinch; }
int MarlowDots(MarlowDot* out, int capacity) {
    if (!current.indoors || holding || capacity < 2) return 0;
    out[0] = (MarlowDot){0.5f, 0.5f, 1, "Read fire notice"};
    out[1] = (MarlowDot){0.1f, 0.6f, 0, "Door"};
    return 2;
}
static int keys, pressed = -1;
void StubKeys(int on) { keys = on; }
int StubPressed(void) { return pressed; }
int MarlowKeys(MarlowDot* out, int capacity) {
    if (!keys || capacity < 2) return 0;
    out[0] = (MarlowDot){0.1f, 0.8f, 0, "Wind the window down"};
    out[1] = (MarlowDot){0.9f, 0.9f, 1, "Put the phone away"};
    return 2;
}
void MarlowPressKey(int key) { pressed = key; }
static int listener, page, spoke = -1, listened = -1;
void StubPage(int n) { page = n; spoke = listened = -1; }
int StubSpoke(void) { return spoke; }
int StubListened(void) { return listened; }
void MarlowVoiceOver(int running) { listener = running; }
int MarlowSpokenList(MarlowSpoken* out, int capacity) {
    if (!listener || !page) return 0;
    int n = 0;
    out[n] = (MarlowSpoken){0.1f, 0.1f, 0.4f, 0.1f, n, 0, 1, "2 of 4 numbers"}; n++;
    if (page == 2) { out[n] = (MarlowSpoken){0.1f, 0.2f, 0.4f, 0.1f, n, 1, 1, "Home"}; n++; }
    out[n] = (MarlowSpoken){0.1f, 0.4f, 0.1f, 0.1f, n, 1, 1, "Put it away"}; n++;
    out[n] = (MarlowSpoken){0.3f, 0.4f, 0.1f, 0.1f, n, 1, 0, "Delete"}; n++;
    return n;
}
void MarlowPressSpoken(int key, const char* label) { if (!strcmp(label, "Put it away")) spoke = key; }
void MarlowListenSpoken(int key) { listened = key; }
int MarlowTap(float x, float y) { ++taps; last = MarlowInteract; return 1; }
int MarlowHolding(void) { return holding; }
void MarlowSpin(float dx, float dy) { spin = dx; }
int MarlowGrab(float x, float y) { return current.indoors && x < 0.15f && y > 0.5f; }
void MarlowPull(float dx, float dy) { pull = dy; }
void MarlowReleaseDoor(void) { ++released; }
void MarlowPinch(float factor) { pinch = factor; }
const char* MarlowObjective(void) { return "Check the Marlow’s fire notice."; }
