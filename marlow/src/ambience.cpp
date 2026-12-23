#include "narration.hpp"
#include "ambience.hpp"
#include "settings.hpp"
#include "assets.hpp"
#include "drive.hpp"
#include "roads.hpp"
#include "sokol_audio.h"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <sstream>
#include <vector>

namespace ambience {
namespace {
using std::clamp;
using Bytes = std::vector<unsigned char>;

float smooth(float from, float to, float value) {
    float t = clamp((value - from) / (to - from), 0.f, 1.f);
    return t * t * (3 - 2 * t);
}

enum Sound {
    IdleOff,
    IdleOn,
    LowOff,
    LowOn,
    MidOff,
    MidOn,
    HighOff,
    HighOn,
    RedOff,
    RedOn,
    Slow,
    Fast,
    Setts,
    Skid,
    Squeal,
    Scrape,
    Horn,
    Roof,
    Passing,
    Diesel,
    Start,
    Stop,
    Gear,
    Open,
    Close,
    Kerb,
    Thump,
    Dent,
    Crash,
    Glass,
    Splash,
    WipeOut,
    WipeBack,
    Pop,
    Asphalt,
    Pavement,
    Count
};
constexpr int loopCount = Start;
constexpr int rates[] = {820, 1500, 2500, 3500, 4800};
constexpr int turns[] = {28, 50, 84, 116, 160};
struct Source {
    const char* name;
    int takes = 1;
};
constexpr Source sources[] = {
    {"car_idle_off"},       {"car_idle_on"},   {"car_1500_off"},  {"car_1500_on"},
    {"car_2500_off"},       {"car_2500_on"},   {"car_3500_off"},  {"car_3500_on"},
    {"car_4800_off"},       {"car_4800_on"},   {"car_tyre_slow"}, {"car_tyre_fast"},
    {"car_setts"},          {"car_skid"},      {"car_squeal"},    {"car_scrape"},
    {"car_horn_hold"},      {"car_roof_rain"}, {"traffic_pass"},  {"traffic_bus"},
    {"car_start"},          {"car_stop"},      {"car_gear", 3},   {"car_door_open"},
    {"car_door_close"},     {"car_kerb", 3},   {"car_thump", 3},  {"car_crash_light", 3},
    {"car_crash_heavy", 3}, {"car_glass"},     {"car_splash", 3}, {"car_wipe_out", 3},
    {"car_wipe_back", 3},   {"car_pop", 3},    {"asphalt", 6},    {"pavement", 6}};
static_assert(sizeof(sources) / sizeof(Source) == Count);

float sample(const Bytes& data, size_t pos) {
    int value = data[pos] | (data[pos + 1] << 8);
    return float(value >= 32768 ? value - 65536 : value) / 32768.f;
}
struct Clip {
    Bytes data;
    int frames = 0, offset = 0;
    float gain = 1;
    void load(const char* filename, bool hasGain) {
        data = readAsset(filename);
        offset = hasGain ? 4 : 0;
        if (data.size() < size_t(offset + 32) || data.size() % 2) return;
        if (hasGain) std::memcpy(&gain, data.data(), 4);
        frames = int(data.size() - offset) / 2;
    }
    float at(double cursor) const {
        int i = int(cursor);
        float a = sample(data, offset + 2 * i), b = sample(data, offset + 2 * (i + 1 == frames ? 0 : i + 1));
        return (a + (b - a) * float(cursor - i)) * gain;
    }
};

// These buffers are immutable between saudio_setup and saudio_shutdown.
std::array<std::array<Clip, 6>, Count> clips;
Bytes rain, stations[2];
float mulaw[256];
constexpr int locationLimit = 24;
struct Emitter {
    int id;
    float x, y, z, radius, volume;
};
std::vector<Emitter> emitters;
Bytes locations[locationLimit];
int locationCount = 0;

void loadLocations() {
    const auto bytes = readAsset("emitters.dat");
    std::istringstream input(std::string(bytes.begin(), bytes.end()));
    int count;
    if (!(input >> count) || count < 1 || count > locationLimit) return;
    Emitter p{};
    while (input >> p.id >> p.x >> p.y >> p.z >> p.radius >> p.volume) {
        if (p.id >= 0 && p.id < count && p.radius > 0) emitters.push_back(p);
    }
    for (int i = 0; i < count; i++) {
        char name[40];
        std::snprintf(name, sizeof name, "location_%d.ulaw", i);
        locations[i] = readAsset(name);
    }
    locationCount = count;
}

float nextMono(const Bytes& clip, double& cursor, double dt, float volume) {
    if (clip.empty()) return 0;
    float sample = 0;
    if (volume > .00005f) {
        size_t pos = size_t(cursor);
        float a = mulaw[clip[pos]], b = mulaw[clip[pos + 1 == clip.size() ? 0 : pos + 1]];
        sample = (a + (b - a) * float(cursor - pos)) * volume;
    }
    cursor += dt;
    if (cursor >= clip.size()) cursor -= clip.size();
    return sample;
}

struct Tone {
    float volume = 0, rate = 1, pan = 0;
};
struct Hit {
    Sound sound;
    float level, speed, pan;
};
struct Frame {
    std::array<Tone, loopCount> tone;
    std::array<Tone, locationLimit> ambience;
    std::array<Hit, 12> events{};
    int count = 0;
    float rpm = 820, cabin = 0, radio[2] = {}, staticGain = 0;
    void hit(Sound sound, float gain, float speed = 1, float pan = 0) {
        if (count < int(events.size())) events[count++] = {sound, gain, speed, pan};
    }
};

// Single writer and single reader. The callback never waits for the game
// thread, allocates memory or touches the car and traffic simulations.
struct Mailbox {
    static constexpr unsigned capacity = 32;
    Frame frames[capacity];
    std::atomic<unsigned> head{0}, tail{0};
    void post(const Frame& frame) {
        unsigned w = head.load(std::memory_order_relaxed);
        if (w - tail.load(std::memory_order_acquire) == capacity) return;
        frames[w % capacity] = frame;
        head.store(w + 1, std::memory_order_release);
    }
    bool take(Frame& frame) {
        unsigned r = tail.load(std::memory_order_relaxed);
        if (r == head.load(std::memory_order_acquire)) return false;
        frame = frames[r % capacity];
        tail.store(r + 1, std::memory_order_release);
        return true;
    }
} mail;
std::atomic<bool> paused{false};
// Query Sokol only while configured. A final callback may overlap backend shutdown.
std::atomic<int> outputRate{44100};

struct Playing {
    const Clip* clip = nullptr;
    double cursor = 0;
    float volume = 0, speed = 1, pan = 0;
};
struct Mix {
    Frame target;
    Tone tone[loopCount], ambience[locationLimit];
    double locationAt[locationLimit] = {};
    double cursor[loopCount] = {}, stationAt[2] = {}, rainAt = 0;
    unsigned variation[Count] = {};
    Playing voices[12];
    unsigned next = 0, rng = 359;
    float rpm = 820, cabin = 0, radio[2] = {}, staticGain = 0, hiss = 0;
    float filterL = 0, filterR = 0, volume = 0;

    void play(const Hit& hit) {
        auto sound = hit.sound;
        unsigned take = variation[sound]++ % sources[sound].takes;
        auto& clip = clips[sound][take];
        if (!clip.frames) return;
        voices[next] = {&clip, 0, hit.level, hit.speed * (sound >= Asphalt ? 1.f : .5f), hit.pan};
        next = (next + 1) % 12;
    }
} mixState;

void mix(float* out, int frames, int channels) {
    auto& m = mixState;
    float* stereo=out;
    const bool muted = paused.load();
    while (mail.take(m.target)) {
        if (!muted)
            for (int i = 0; i < m.target.count; i++)
                m.play(m.target.events[i]);
    }
    if (channels != 2 || (muted && m.volume == 0)) {
        std::fill_n(out, frames * channels, 0.f);
        return;
    }
    // Some mobile backends negotiate a different hardware sample rate.
    const double dt = 1.0 / outputRate.load(std::memory_order_relaxed);
    const double step = 22050 * dt;
    const auto& target = m.target;
    for (int f = 0; f < frames; f++) {
        m.rpm += (target.rpm - m.rpm) * .0011f;
        m.cabin += (target.cabin - m.cabin) * .00036f;
        float l = 0, r = 0;
        for (int i = 0; i < loopCount; i++) {
            const auto& clip = clips[i][0];
            if (!clip.frames) continue;
            auto& tone = m.tone[i];
            const auto& goal = target.tone[i];
            tone.volume += (goal.volume - tone.volume) * (i == Horn ? .002f : .0008f);
            tone.pan += (goal.pan - tone.pan) * .001f;
            tone.rate += (goal.rate - tone.rate) * .0006f;
            double& at = m.cursor[i];
            if (tone.volume > .00005f) {
                float x = clip.at(at) * tone.volume;
                l += x * (1 - tone.pan);
                r += x * (1 + tone.pan);
            }
            // One four-stroke crank advances all ten loaded/coasting loops,
            // including muted pairs. Crossfades keep the firing pulses aligned.
            at += i < Slow ? m.rpm * dt * clip.frames / (120 * turns[i / 2]) : step * tone.rate;
            if (at >= clip.frames) at -= clip.frames;
        }

        for (int i = 0; i < locationCount; i++) {
            auto& sound = m.ambience[i];
            sound.volume += (target.ambience[i].volume - sound.volume) * .00045f;
            sound.pan += (target.ambience[i].pan - sound.pan) * .0008f;
            float value = nextMono(locations[i], m.locationAt[i], step * .5, sound.volume);
            l += value * (1 - sound.pan);
            r += value * (1 + sound.pan);
        }
        m.filterL += (l - m.filterL) * .16f;
        m.filterR += (r - m.filterR) * .16f;
        l += (m.filterL * .84f - l) * m.cabin;
        r += (m.filterR * .84f - r) * m.cabin;
        for (auto& voice : m.voices) {
            if (!voice.clip) continue;
            float x = voice.clip->at(voice.cursor) * voice.volume;
            l += x * (1 - voice.pan);
            r += x * (1 + voice.pan);
            voice.cursor += 2 * step * voice.speed;
            if (voice.cursor >= voice.clip->frames) voice.clip = nullptr;
        }

        // Both stations run continuously, even while the set is switched off.
        float fm = 0;
        for (int i = 0; i < 2; i++) {
            m.radio[i] += (target.radio[i] - m.radio[i]) * .00065f;
            fm += nextMono(stations[i], m.stationAt[i], step * .5, m.radio[i]);
        }
        m.staticGain += (target.staticGain - m.staticGain) * .0009f;
        if (m.staticGain > .00001f) {
            m.rng = m.rng * 1664525u + 1013904223u;
            m.hiss += (float(m.rng >> 8) / 8388608.f - 1 - m.hiss) * .45f;
            fm += m.hiss * m.staticGain;
        }
        const auto rainFrame = size_t(m.rainAt);
        const float fraction = float(m.rainAt - rainFrame);
        auto wet = [&](size_t channel) {
            size_t base = rainFrame * 4;
            size_t end = (base + 4 == rain.size() ? 0 : base + 4);
            float a = sample(rain, base + channel);
            return (a + (sample(rain, end + channel) - a) * fraction) * (.24f - .19f * m.cabin);
        };
        l += fm + wet(0);
        r += fm + wet(2);
        m.rainAt += step;
        if (m.rainAt >= rain.size() / 4) m.rainAt -= rain.size() / 4;
        m.volume = clamp(m.volume + (muted ? -.004f : .004f), 0.f, 1.f);
        *out++ = clamp(l, -1.f, 1.f) * m.volume;
        *out++ = clamp(r, -1.f, 1.f) * m.volume;
    }
    if (!muted) narration::mix(stereo,frames,outputRate.load(std::memory_order_relaxed));
    if(!prefs::audible.load(std::memory_order_relaxed))std::fill_n(stereo,frames*channels,0.f);
    if (muted)
        for (auto& voice : m.voices)
            voice = {};
}

bool active = false;
int station = 0;
struct Listener {
    bool known = false, seated = false, running = false, left = false;
    float x = 0, y = 0, gait = .5f, starter = 0, door = 0, knock = 0, splash = 0;
    float lastLoad = 0, lastWipe = -1, tune = 0, lastEdge = 0;
    int gear = 0;
} ear;

void footfalls(Frame& f, const Drive& drive, float dt) {
    const auto& p = drive.camera;
    float distance = std::hypot(p.x - ear.x, p.y - ear.y);
    if (!ear.known || ear.seated || distance > 4 * std::min(dt, .1f) + .08f) {
        ear.gait = .5f;
        return;
    }
    ear.gait += distance / (p.fast ? 1.14f : .79f);
    if (ear.gait < 1) return;
    ear.gait -= 1;
    ear.left = !ear.left;
    bool hard = drive.ground.surface(p.x, p.y) >= 2;
    f.hit(hard ? Pavement : Asphalt, p.fast ? .4f : .31f, 1, ear.left ? -.11f : .11f);
}

void motor(Frame& f, const Drive& drive, float dt, bool horn, float wipe) {
    const auto& car = drive.car;
    float speed = std::abs(car.speed);
    bool inside = drive.view == 1;
    // Keep the roof patter while the open window lets the rain, passing
    // traffic and street sounds through the cabin filter.
    f.cabin = inside ? 1.f - (.4f / .55f) * clamp(drive.window, 0.f, 1.f) : 0.f;
    f.tone[Roof].volume = inside ? .86f : 0.f;
    if (drive.cold) {
        ear.lastWipe = wipe;
        return;
    }
    f.rpm = clamp(car.rpm, 300.f, 7000.f);

    // The starter clip has its own few turns at idle.
    ear.starter = std::max(0.f, ear.starter - dt * (1 + car.load * 3));
    float gain = (drive.view == 0 ? .71f : 1.f) * (1 - smooth(0, .5f, ear.starter));
    int low = 0;
    while (low < 3 && f.rpm > rates[low + 1])
        low++;
    float t = clamp((f.rpm - rates[low]) / (rates[low + 1] - rates[low]), 0.f, 1.f);
    float load = clamp(car.load, 0.f, 1.f);
    for (int i = 0; i < 2; i++)
        for (int j = 0; j < 2; j++) {
            float weight = (i ? t : 1 - t) * (j ? load : 1 - load);
            f.tone[(low + i) * 2 + j].volume = gain * std::sqrt(weight);
        }
    if (ear.running && car.gear != ear.gear) f.hit(Gear, .55f);
    if (ear.running && ear.lastLoad > .25f && load <= .25f && f.rpm > 2400) f.hit(Pop, .52f);
    ear.gear = car.gear;
    ear.lastLoad = load;
    if (inside && wipe >= 0) {
        float pace = speed < 19 ? 1.f : .58f / .39f;
        if (wipe < 1 && ear.lastWipe >= 1) f.hit(WipeOut, .32f, pace);
        if (wipe >= 1 && wipe < 2 && ear.lastWipe >= 0 && ear.lastWipe < 1) f.hit(WipeBack, .31f, pace);
    }
    ear.lastWipe = wipe;
    f.tone[Horn].volume = horn ? .87f : 0.f;
    float slip = 0, spray = 0;
    for (auto& w : car.wheels) {
        slip = std::max(slip, w.slip);
        spray = std::max(spray, w.spray);
    }
    int surface = drive.ground.surface(car.x, car.y);
    const float stone[] = {0, 0, 1, .18f, .22f, .55f, .6f, .5f};
    float fast = smooth(6, 17, speed);
    f.tone[Slow] = {smooth(.3f, 6, speed) * (1 - .85f * fast), .72f + .045f * std::min(12.f, speed)};
    f.tone[Fast] = {fast * (.55f + .45f * smooth(12, 34, speed)), .78f + .0115f * std::min(40.f, speed)};
    f.tone[Setts] = {stone[surface] * smooth(.4f, 5, speed), clamp(speed / 8.3f, .4f, 1.9f)};
    f.tone[Skid] = {smooth(1.05f, 2.8f, slip) * (.35f + .65f * smooth(.5f, 7, speed)),
                    .88f + .012f * std::min(25.f, speed)};
    f.tone[Squeal].volume = car.braking ? smooth(.35f, 1.2f, speed) * (1 - smooth(2.5f, 7, speed)) * .6f : 0;
    f.tone[Scrape] = {smooth(.15f, 5, car.scrape), .8f + .03f * std::min(14.f, car.scrape)};

    float edge = drive.ground.edge(car.x, car.y);
    ear.knock -= dt;
    if (car.impact > .4f && ear.knock <= 0) {
        f.hit(car.impact > 5      ? Crash
              : car.impact > 1.6f ? Dent
                                  : Thump,
              std::min(1.f, .25f + .12f * car.impact));
        if (car.impact > 8) f.hit(Glass, .6f);
        ear.knock = .24f;
    } else if (ear.seated && ear.knock <= 0 && edge * ear.lastEdge < 0 && speed > .6f) {
        f.hit(Kerb, std::min(.65f, .06f * speed));
        ear.knock = .18f;
    }
    ear.lastEdge = edge;
    ear.splash -= dt;
    if (spray > .35f && ear.splash <= 0) {
        f.hit(Splash, .37f * spray);
        ear.splash = 1.1f + std::abs(std::sin(car.y * .5f + car.x)) * .9f;
    }

    ear.tune = std::max(0.f, ear.tune - dt);
    if (station) {
        // The local mast swamps the receiver. Reception also fades on the bridges.
        float poor = .85f * (1 - smooth(14, 85, std::hypot(car.x - 13.4f, car.y - 103.8f)));
        if (car.x > -226 && car.x < -198 && car.y > -60 && car.y < 176) poor = std::max(poor, .75f);
        float volume = inside ? .74f : .43f;
        f.radio[station - 1] = volume * (1 - .65f * poor) * (1 - smooth(0, .18f, ear.tune));
        f.staticGain = volume * (.06f * poor + .12f * smooth(0, .18f, ear.tune));
    }
}

void streetSounds(Frame& f, const Drive& drive) {
    const auto& eye = drive.camera;
    float sx = std::sin(eye.yaw), sy = std::cos(eye.yaw);
    for (auto& p : emitters) {
        float x = p.x - eye.x, y = p.y - eye.y, z = p.z - eye.z;
        float d2 = x * x + y * y + z * z;
        if (d2 > 45 * 45) continue;
        float distance = std::sqrt(d2);
        float gain = p.volume * p.radius / std::max(distance, p.radius);
        gain *= (1 - smooth(28, 45, distance)) * (1 - .8f * f.cabin);
        // Keep the strongest instance if neighbouring shops share the same loop.
        auto& sound = f.ambience[p.id];
        if (gain > sound.volume) {
            sound.volume = gain;
            sound.pan = .75f * (x * sy - y * sx) / std::max(distance, .5f);
        }
    }
}

void trafficSound(Frame& f, const Drive& drive, const Roads& roads) {
    const auto& p = drive.camera;
    float sx = std::sin(p.yaw), sy = std::cos(p.yaw);
    for (auto& other : roads.visible) {
        float x = other.x - p.x, y = other.y - p.y;
        float dist = std::hypot(x, y);
        if (dist > 38) continue;
        bool bus = other.model == "bus" || other.model == "lorry";
        auto& tone = f.tone[bus ? Diesel : Passing];
        float gain = clamp(1 - dist / 38, 0.f, 1.f) * std::min(1.f, 4 / std::max(.1f, dist));
        gain *= (bus ? .42f : .31f) * (.18f + .82f * smooth(.25f, 8, other.speed)) * (1 - .72f * f.cabin);
        if (gain < tone.volume) continue;
        float approach =
            -other.speed * (x * std::sin(other.yaw) + y * std::cos(other.yaw)) / std::max(.1f, dist);
        tone = {gain, clamp(.77f + other.speed * .02f + approach * .004f, .5f, 1.6f),
                .68f * (x * sy - y * sx) / std::max(1.f, dist)};
    }
}
} // namespace

void start() {
    if (active) return;
    rain = readAsset("rain.pcm");
    if (rain.size() < 12 || rain.size() % 4) return;
    for (int i = 0; i < Count; i++) {
        for (int j = 0; j < sources[i].takes; j++) {
            char path[80];
            if (i >= Asphalt)
                std::snprintf(path, sizeof path, "%s%d.pcm", sources[i].name, j + 1);
            else
                std::snprintf(path, sizeof path, "%s_%d.pcm", sources[i].name, j);
            clips[i][j].load(path, i < Asphalt);
        }
    }
    loadLocations();
    stations[0] = readAsset("slack_water.ulaw");
    stations[1] = readAsset("after_hours.ulaw");
    for (int i = 0; i < 256; i++) {
        int v = (~i) & 255;
        int amplitude = ((132 + 8 * (v & 15)) << ((v >> 4) & 7)) - 132;
        mulaw[i] = float((v & 128) ? -amplitude : amplitude) / 32768.f;
    }
    mixState = {};
    mail.head = 0;
    mail.tail = 0;
    station = 0;
    suspend(false);
    saudio_desc desc{};
    desc.sample_rate = 48000;
    desc.num_channels = 2;
#ifdef __EMSCRIPTEN__
    // WebAudio pulls on the main thread. Leave room for scene uploads.
    desc.buffer_frames = 2048;
#elif defined(__APPLE__)
    // Two Core Audio buffers. Give the callback headroom during streaming.
    desc.buffer_frames = 1024;
#else
    desc.buffer_frames = 512;
#endif
    desc.stream_cb = mix;
    outputRate = desc.sample_rate;
    saudio_setup(&desc);
    active = saudio_isvalid();
    if (active)
        outputRate = std::max(8000, saudio_sample_rate());
    else
        saudio_shutdown();
}

void update(float dt, const Drive& drive, bool horn, const Roads* traffic, float wipePhase, bool indoors) {
    if (!active || paused.load() || dt <= 0) return;
    Frame frame;
    if (ear.known && ear.seated != drive.driving) {
        frame.hit(Open, .8f);
        ear.door = .47f;
    }
    const bool running = drive.driving && !drive.cold;
    if (ear.known && ear.running != running) {
        if (running) {
            ear.starter = 1.62f;
            frame.hit(Start, .95f);
        } else
            frame.hit(Stop, .9f);
    }
    if (ear.door > 0 && (ear.door -= dt) <= 0) frame.hit(Close, .85f);
    if (drive.driving)
        motor(frame, drive, dt, horn, wipePhase);
    else if(!indoors)
        footfalls(frame, drive, dt);
    streetSounds(frame, drive);
    if (traffic) trafficSound(frame, drive, *traffic);
    ear.x = drive.camera.x;
    ear.y = drive.camera.y;
    ear.known = true;
    ear.seated = drive.driving;
    ear.running = running;
    mail.post(frame);
}

int cycleRadio() {
    station = (station + 1) % 3;
    ear.tune = .18f;
    return station;
}

void suspend(bool value) {
    paused.store(value);
    ear = {};
}

void stop() {
    if (active) saudio_shutdown();
    active = false;
    clips = {};
    locationCount = 0;
    emitters.clear();
    for (auto& clip : locations)
        clip = Bytes{};
    for (auto& clip : stations)
        clip = Bytes{};
    rain = Bytes{};
}
} // namespace ambience
