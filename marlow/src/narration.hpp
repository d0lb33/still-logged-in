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
void hold(bool);  // whoever is speaking, the line, the ring and the recording stand still, and go on from there. Any thread

// This is what sits against the ear: voices, the line, the ring and the recording. With a host, everything
// that belongs to the world (the score, the beds, doors, steps, things that are touched) is given to it
// instead, and the world is not ducked here: the host asks how far it should step back.
struct Host {
    bool (*take)(const story::Event&);  // false leaves the event here
    void (*stage)(int room);            // 0 street, 1 lobby, 2 stairs, 3 landing and booth
    void (*reset)();
};
void host(const Host*);
float hush();     // audio thread: 0 leaves the world alone, 1 silences it
bool speaking();  // any thread
}
