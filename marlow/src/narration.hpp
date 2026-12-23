#pragma once
#include "story.hpp"

namespace narration {
// Load before starting the device, release only after stopping it.
void load();
void release();
void reset();
void send(const story::Event&);
void stage(int room, float window, float pan, float gain);
void mix(float* stereo, int frames, int rate);
}
