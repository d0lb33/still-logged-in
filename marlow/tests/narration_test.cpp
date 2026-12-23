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

struct Kept { const unsigned char* data=nullptr; uint32_t count=0, hz=0, wide=0, form=0; };
Kept find(const std::vector<unsigned char>& bank, const std::string& name) {
    CHECK(!std::memcmp(bank.data(),"MRV3",4));
    for (size_t at = 12; at + 64 <= bank.size();) {
        Kept k;
        std::memcpy(&k.count, &bank[at + 48], 16);
        k.data = &bank[at + 64];
        const size_t size = k.wide * (k.form == 0 ? k.count * size_t(2) : k.form == 1 ? (k.count + size_t(2040)) / 2041 * 1024 : (k.count + size_t(125)) / 126 * 128);
        CHECK(k.count && at + 64 + size <= bank.size());
        if (name == reinterpret_cast<const char*>(&bank[at])) return k;
        at += 64 + size;
    }
    return {};
}
float spoken(const Kept& k, uint32_t i) {
    int16_t sample;
    std::memcpy(&sample, k.data + i*2, 2);
    return sample / 32768.f;
}
float around(const Kept& k, uint32_t i, int side) {
    const unsigned char* p = k.data + (i / 126 * 2 + side) * 128;
    return static_cast<signed char>(p[2 + i % 126]) * float(p[0] | p[1] << 8) / (254 * 32768.f);
}

void pcm(const std::vector<unsigned char>& bank) {
    // Compare the exact decoded samples after panning the Sam voice channel. This one has no room of its own.
    const auto k = find(bank, "s.breath");
    CHECK(k.data && !find(bank, "s.breath_air").data && k.hz == 48000 && k.wide == 1 && k.form == 0);
    narration::send({Kind::voice, "s.breath"});
    narration::stage(0, 1, 1, .75f);
    auto out = render(int(k.count) + 128, 48000);
    CHECK(peak(out) == 0 && peak(out, 1) > .01f);
    for (uint32_t i = 0; i < k.count; ++i) CHECK(out[2*i+1] == .75f * spoken(k, i));
    for (size_t i = 2*k.count; i < out.size(); ++i) CHECK(out[i] == 0);
    narration::stage(0, 1, 0, 1);
}

// The room or the car around a voice: in time with it to the sample, from both sides wherever the voice is, and less
// of it goes with the distance than of the voice.
void rooms(const std::vector<unsigned char>& bank) {
    const auto v = find(bank, "s.maya"), air = find(bank, "s.maya_air");
    CHECK(v.data && air.data && air.wide == 2 && air.form == 2 && air.hz == 24000 && air.count * 2 > v.count);
    Event e{Kind::voice, "s.maya"};
    e.pan = 1; e.gain = .4f;
    narration::send(e);
    const float far = std::pow(.4f, .6f);
    const auto out = render(int(air.count) * 2 + 512, 48000);
    float most = 0, rung = 0;
    for (uint32_t i = 0; i < air.count; ++i) {
        const float voice = i*2 < v.count ? .4f * spoken(v, i*2) : 0;
        most = std::max({most, std::abs(out[4*i] - far * around(air, i, 0)), std::abs(out[4*i+1] - voice - far * around(air, i, 1))});
        if (i*2 > v.count) rung = std::max(rung, std::abs(out[4*i]));
    }
    CHECK(most < 1e-4f);
    CHECK(rung > 1e-5f);             // it goes on for a moment after the last word
    // The head turns: the voice goes across, the room stays.
    narration::send(e);
    narration::stage(0, 1, -1, .4f);
    const auto turned = render(48000, 48000);
    float right = 0;
    for (uint32_t i = 0; i < 24000; ++i) right = std::max(right, std::abs(turned[4*i+1] - far * around(air, i, 1)));
    CHECK(right < 1e-4f);
    narration::reset();
    silence();
}

// One line cuts another short: thirty milliseconds, and the new one begins at once.
void cut(const std::vector<unsigned char>& bank) {
    const auto next = find(bank, "s.breath");
    Event a{Kind::voice, "s.jules"}, b{Kind::voice, "s.breath"};
    a.pan = -1; b.pan = 1;
    // What the first one would have been, had nobody cut it short.
    narration::send(a);
    const auto whole = render(24000 + 2880, 48000);
    narration::reset(); render(64, 48000);
    narration::send(a);
    CHECK(find(bank, "s.jules").count > 28800);
    const auto before = render(24000, 48000);
    CHECK(std::equal(before.begin(), before.end(), whole.begin()));
    narration::send(b);
    const auto after = render(2880, 48000);
    CHECK(narration::hush() == .57f && narration::speaking());
    for (int i = 0; i < 2880; ++i) {
        const float k = std::max(0.f, 1 - (i + 1) / 1440.f);
        CHECK(std::abs(after[2*i] - k * whole[48000 + 2*i]) < 1e-3f);       // the first one's own side
        if (i > 1440) CHECK(after[2*i] == 0 && after[2*i+1] == spoken(next, i));
    }
    narration::reset();
    silence();
    // Done with its last word, it is not cut: its room rings out under the next.
    const auto v = find(bank, "s.jules"), air = find(bank, "s.jules_air");
    a.gain = b.gain = 1;
    narration::send(a);
    render(int(v.count) + 1, 48000);
    CHECK(!narration::speaking() && narration::hush() == 0);
    narration::send(b);
    const auto tail = render(9600, 48000);
    float most = 0;
    for (int i = 1; i < 4800; ++i) {
        const uint32_t at = v.count + 1 + i*2 - 1;
        if (at % 2 == 0 && at / 2 < air.count) most = std::max(most, std::abs(tail[2*(i*2 - 1)] - around(air, at / 2, 0)));
    }
    CHECK(most < 1e-4f);
    narration::reset();
    silence();
}

// Behind a menu whoever speaks stands still in the middle of a word, and goes on from there. A knock goes on.
void held() {
    narration::send({Kind::voice, "s.maya"});
    const auto whole = render(36000, 48000);
    narration::reset(); render(64, 48000);
    narration::send({Kind::voice, "s.maya"});
    auto first = render(12000, 48000);
    narration::hold(true);
    CHECK(peak(render(24000, 48000)) == 0 && narration::speaking());
    narration::send({Kind::effect, "door_swing_1"});
    CHECK(peak(render(9600, 48000)) > .0001f);
    render(480000, 48000);
    narration::hold(false);
    const auto second = render(24000, 48000);
    first.insert(first.end(), second.begin(), second.end());
    CHECK(first == whole);
    narration::reset();
    silence();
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
    render(1441, 48000);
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
    CHECK(narration::hush() == 0 && !narration::speaking());         // at once, though the last of it still fades
    render(1441, 48000);
    world.assign(512, .1f);
    narration::mix(world.data(), 256, 48000);
    CHECK(world == Stereo(512, .1f));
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
    {
        const auto bank = readAsset("episode.pcm");
        pcm(bank);
        rooms(bank);
        cut(bank);
    }
    held();
    tape(argc > 1 ? argv[1] : nullptr);
    interruptions();
    hosted();
    narration::release();
    std::cout << "Episode mixer playback, voice pan, rooms, cuts, hold, seek, clip ends, fade, silence and host passed.\n";
}
