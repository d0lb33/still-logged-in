#include "ambience.hpp"
#include "assets.hpp"
#include "sokol_audio.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <vector>

namespace ambience {
namespace {
using Clip = std::vector<unsigned char>;
constexpr int variants = 6;
constexpr int sampleRate = 44100;

// All clips stay immutable from setup through shutdown. Only these two
// commands cross from the application thread to the audio callback.
Clip rain, steps[2][variants];
enum class Step { none, road, pavement, runRoad, runPavement };
std::atomic<Step> pending{Step::none};
std::atomic<bool> paused{false};

float sample(const Clip& clip, std::size_t offset) {
    const int value = clip[offset] | (clip[offset + 1] << 8);
    return float(value >= 32768 ? value - 65536 : value) / 32768.0f;
}

struct Foot {
    const Clip* clip = nullptr;
    std::size_t cursor = 0;
    float gain = 0;

    float next() {
        if (!clip || cursor + 1 >= clip->size()) return 0;
        const float value = sample(*clip, cursor);
        cursor += 2;
        return value * gain;
    }
};

// Playback cursors are owned by the callback. Each foot can ring out while
// the other lands. Keep the pan subtle since both are under the listener.
struct Mixer {
    std::size_t cursor = 0;
    Foot left, right;
    int variation = 0;
    bool onLeft = true;
    float volume = 0;
} mixer;

void mix(float* out, int frames, int channels) {
    const bool muted = paused.load();
    const Step step = pending.exchange(Step::none);
    if (channels != 2 || (muted && mixer.volume == 0)) {
        std::fill_n(out, frames * channels, 0.0f);
        return;
    }
    if (step != Step::none && !muted) {
        const bool pavement = step == Step::pavement || step == Step::runPavement;
        const bool fast = step == Step::runRoad || step == Step::runPavement;
        Foot& foot = mixer.onLeft ? mixer.left : mixer.right;
        foot = {&steps[pavement][mixer.variation], 0, fast ? 0.45f : 0.34f};
        mixer.onLeft = !mixer.onLeft;
        mixer.variation = (mixer.variation + 1) % variants;
    }
    for (int i = 0; i < frames; ++i) {
        const float left = mixer.left.next(), right = mixer.right.next();
        const float l = sample(rain, mixer.cursor) * 0.24f + left + 0.8f * right;
        const float r = sample(rain, mixer.cursor + 2) * 0.24f + right + 0.8f * left;
        mixer.cursor += 4;
        if (mixer.cursor == rain.size()) mixer.cursor = 0;
        mixer.volume = std::clamp(mixer.volume + (muted ? -0.004f : 0.004f), 0.0f, 1.0f);
        *out++ = std::clamp(l, -1.0f, 1.0f) * mixer.volume;
        *out++ = std::clamp(r, -1.0f, 1.0f) * mixer.volume;
    }
    if (muted) mixer.left = mixer.right = {};
}

bool active = false;
struct Gait {
    float x = 0, y = 0, phase = 0.5f;
    bool located = false;
} gait;
} // namespace

void start() {
    if (active) return;
    rain = readAsset("rain.pcm");
    if (rain.empty() || rain.size() % 4 != 0) return;
    for (int surface = 0; surface < 2; ++surface) {
        for (int i = 0; i < variants; ++i) {
            char name[32];
            std::snprintf(name, sizeof(name), "%s%d.pcm", surface ? "pavement" : "asphalt", i + 1);
            steps[surface][i] = readAsset(name);
        }
    }
    mixer = {};
    suspend(false);
    saudio_desc desc{};
    desc.sample_rate = sampleRate;
    desc.num_channels = 2;
    desc.buffer_frames = 1024;
    desc.stream_cb = mix;
    saudio_setup(&desc);
    active = saudio_isvalid();
    if (!active) saudio_shutdown();
}

void update(float dt, float x, float y, bool running) {
    if (!active || paused.load() || dt <= 0) return;
    const float distance = std::hypot(x - gait.x, y - gait.y);
    // Track real travel so walking into a wall stays quiet. Skip resets and jumps.
    if (!gait.located || distance > 4.0f * std::min(dt, 0.1f) + 0.08f) {
        gait = {x, y, 0.5f, true};
        return;
    }
    gait.x = x;
    gait.y = y;
    gait.phase += distance / (running ? 1.14f : 0.79f);
    if (gait.phase < 1.0f) return;
    gait.phase -= 1.0f;
    // Same pavement sheet as Walk, including the kerb overlap.
    if (y >= -5.05f && x < 8.6f)
        pending.store(running ? Step::runPavement : Step::pavement);
    else
        pending.store(running ? Step::runRoad : Step::road);
}

void suspend(bool value) {
    paused.store(value);
    pending.store(Step::none);
    gait = {};
}

void stop() {
    if (active) saudio_shutdown();
    active = false;
    rain = Clip{};
    for (auto& surface : steps)
        for (auto& clip : surface) clip = Clip{};
}
} // namespace ambience
