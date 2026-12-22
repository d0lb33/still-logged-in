#include "ControlsStub.h"
#include <string.h>

static MarlowState current;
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
int MarlowOverMinimap(float x, float y) { return 0; }
void MarlowLook(float dx, float dy) {}
void MarlowDestination(float east, float north) {}
NSString *MarlowDiagnosticsText(void) { return @"Controls test"; }
void MarlowDiagnosticsShare(UIView *anchor) {}
