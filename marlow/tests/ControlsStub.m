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
void MarlowDestination(float east, float north) {}
NSString *MarlowDiagnosticsText(void) { return @"Controls test"; }
void MarlowDiagnosticsShare(UIView *anchor) {}
