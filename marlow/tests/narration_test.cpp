// Feed the production device-independent mixer silence as its background.
// Check the values that would reach the device, including exact stop frames.
#include "narration.hpp"
#include "assets.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <vector>

using namespace story;

#define CHECK(test) do { if (!(test)) { std::cerr << "line " << __LINE__ << ": " #test "\n"; std::exit(1); } } while (false)

namespace {
using Stereo = std::vector<float>;

Stereo render(int frames, int rate) {
    Stereo result(frames * 2);
    int n = 0;
    while (n < frames) {
        const int step = std::min(257, frames - n);
        narration::mix(result.data() + n * 2, step, rate);
        n += step;
    }
    for (float s : result) CHECK(std::isfinite(s) && std::abs(s) <= 1);
    return result;
}

float peak(const Stereo& buf, int side = 0) {
    float value = 0;
    for (size_t i = side; i < buf.size(); i += 2) value = std::max(value, std::abs(buf[i]));
    return value;
}

void silence(int rate = 48000) {
    const auto out = render(4096, rate);
    CHECK(peak(out) == 0 && peak(out, 1) == 0);
}

void pcm() {
    // Compare the exact decoded samples after panning the Sam voice channel.
    auto bank = readAsset("episode.pcm");
    CHECK(!std::memcmp(bank.data(),"MRV2",4));
    size_t offset = 12;
    while (offset + 56 <= bank.size()) {
        uint32_t count;
        std::memcpy(&count, &bank[offset + 48], 4);
        CHECK(count && offset + 56 + size_t(count) * 2 <= bank.size());
        if (std::strcmp(reinterpret_cast<const char*>(&bank[offset]), "s.maya") == 0) {
            Event voice{Kind::voice, "s.maya"};
            narration::send(voice);
            narration::stage(0, 1, 1, .75f);
            auto out = render(int(count) + 128, 48000);
            CHECK(peak(out) == 0 && peak(out, 1) > .01f);
            for (uint32_t i = 0; i < count; ++i) {
                int16_t sample;
                std::memcpy(&sample, &bank[offset + 56 + i*2], 2);
                CHECK(out[2*i+1] == .75f * sample / 32768);
            }
            for (size_t i = 2*count; i < out.size(); ++i) CHECK(out[i] == 0);
            narration::stage(0, 1, 0, 1);
            return;
        }
        offset += 56 + size_t(count) * 2;
    }
    CHECK(false);
}

Stereo reel(double a, double b, int rate) {
    Event e{Kind::tape, "recording"};
    e.start = a;
    e.end = b;
    narration::send(e);
    auto out = render(int(std::round((b-a)*rate)), rate);
    CHECK(peak(out) > .0001f);
    // At fractional output sample rates one buffer boundary can round by a frame.
    render(1, rate);
    silence(rate);
    return out;
}

void tape(const char* reference) {
    const auto original = reel(784.5, 785.5, 32000);
    reel(5819, 5827, 48000);
    reel(7089.95, 7090.5, 44100);
    reel(471, 487, 48000);
    reel(539, 553, 44100);
    CHECK(original == reel(784.5, 785.5, 32000));
    if (reference) {
        // Optional independent FFmpeg decode of the same 1 s of the IMA WAV.
        std::ifstream input(reference, std::ios::binary);
        int maxDelta = 0;
        for (size_t i = 0; i < original.size(); i += 2) {
            int16_t sample;
            CHECK(input.read(reinterpret_cast<char*>(&sample), sizeof(sample)));
            maxDelta = std::max(maxDelta, int(std::lround(std::abs(sample - original[i]*32768*std::sqrt(2.f)))));   // three decibels down in the middle
        }
        std::cout << "Maximum IMA difference from FFmpeg " << maxDelta << " PCM units.\n";
        CHECK(maxDelta <= 1);
    }
    Event e{Kind::tape, "recording"};
    e.start = 474;
    narration::send(e);
    CHECK(peak(render(12000, 48000)) > .001f);
    narration::send({Kind::pauseTape, {}});
    silence();
}

void interruptions() {
    narration::send({Kind::ring, "ring_4_booth"});
    narration::send({Kind::line, "line_ringing"});
    CHECK(peak(render(24000, 48000)) > .001f);
    narration::send({Kind::hangUp, {}});
    silence();
    narration::send({Kind::voice, "vm"});
    CHECK(peak(render(48000, 48000)) > .001f);
    narration::send({Kind::voice, {}});
    silence();
    Event s{Kind::score, "score_drive_broken"};
    s.fade = .2f;
    narration::send(s);
    CHECK(peak(render(96000, 48000)) > .001f);
    s.name.clear();
    narration::send(s);
    render(16000, 48000);
    silence();
    narration::stage(2, 0, 0, 1);
    CHECK(peak(render(48000, 48000)) > .0001f);
    narration::reset();
    silence();
}
}

int taken=0, room=-1;
bool take(const Event& e) { if (e.kind != Kind::score && e.name != "door_swing_1") return false; ++taken; return true; }
void stage(int n) { room = n; }
void hosted() {
    // A host is given what belongs to the world, and told how far the world should step back.
    static const narration::Host host{take, stage, []{}};
    narration::host(&host);
    Event e{Kind::score, "score_car"}; narration::send(e);
    e = {Kind::effect, "door_swing_1"}; narration::send(e);
    narration::stage(2, .5f, 0, 1);
    CHECK(taken == 2 && room == 2);
    silence();
    CHECK(narration::hush() == 0 && !narration::speaking());
    narration::send({Kind::voice, "s.maya"});
    // The street that is already in the buffer goes through as it is: the host has seen to it.
    Stereo world(512, .1f);
    render(1, 48000);
    narration::mix(world.data(), 256, 48000);
    CHECK(narration::hush() == .57f && narration::speaking());
    narration::send({Kind::voice, {}});
    world.assign(512, .1f);
    narration::mix(world.data(), 256, 48000);
    CHECK(world == Stereo(512, .1f) && narration::hush() == 0 && !narration::speaking());
    narration::send({Kind::voice, "vm"});
    render(256, 48000);
    CHECK(narration::hush() == .57f);
    narration::reset();
    silence();
    narration::host(nullptr);
}

int main(int argc, char** argv) {
    narration::load();
    silence();
    pcm();
    tape(argc > 1 ? argv[1] : nullptr);
    interruptions();
    hosted();
    narration::release();
    std::cout << "Episode mixer playback, voice pan, seek, clip ends, fade, silence and host passed.\n";
}
