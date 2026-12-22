#pragma once
#include "../src/ios/ControlsBridge.h"

// Test-only entry points. The controls call the same C interface as the game.
void StubSetState(MarlowState state);
float StubValue(MarlowAction action);
unsigned StubPresses(MarlowAction action);
