#pragma once
#include "../src/ios/ControlsBridge.h"

// Test-only entry points. The controls call the same C interface as the game.
void StubDialogue(int scene);
int StubChoice(void);
void StubSetState(MarlowState state);
float StubValue(MarlowAction action);
unsigned StubPresses(MarlowAction action);
void StubHolding(int holding);
int StubTaps(void);
int StubReleased(void);
float StubPull(void);
float StubSpin(void);
float StubPinch(void);
void StubBump(float strength);
void StubNotice(int kind);
