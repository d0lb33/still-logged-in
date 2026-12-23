#include "story.hpp"
#include "things.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <deque>
#include <functional>
#include <iomanip>
#include <locale>
#include <map>
#include <sstream>
#include <utility>

namespace story {
namespace {
struct Word { double at, to; std::string text; };
struct Spoken {
    std::string who;
    double seconds, spoken;
    std::vector<Word> words;
    std::vector<float> mouth;
};
#include "story_data.hpp"

struct Place { const char* name; double start, end, need; };
constexpr Place places[] = {
    {"fall", 474, 490, 9}, {"back", 540, 566, 12},
    {"speakers", 784, 801, 11}, {"chair", 5819, 5827, 4}
};
constexpr const char* passcode = "0928";
constexpr double pi = 3.141592653589793;
}

const Recording& recording() { return maya; }

const std::vector<Thread>& threads() {
    static const std::vector<Thread> all = {
        {"Sam", {
            {false, "Want me to check your balcony door? It still sticks.", "5:41 PM"},
            {true, "it’s fine. i’ve developed one hell of a left shoulder", ""},
            {true, "harbor sent me the release. you sold them the memorial audio?", ""},
            {false, "I mixed it. Half that money was coming to you.", ""},
            {true, "you signed my name. you even put the little star on the y", ""},
            {false, "Six weeks behind on rent, May. I’ll send it back.", ""},
            {true, "i’m still telling them who signed. i’m not losing the new job over this", "8:33 PM"},
            {false, "That photo of us kissing is still on the lobby wall. We split up in June. Can I take it down?", "8:47 PM"}
        }},
        {"Jules 🐦", {
            {false, "i’m sorry i can’t go in that building. i tried. got to the glass and saw the pictures from the fire", "5:28 PM"},
            {true, "i saw you. go put the soup on. i’ll come home to you", ""},
            {false, "i watched the end. did the whole town just hear your stupid little snort", "9:19 PM"},
            {false, "maya?", "9:20 PM"}
        }},
        {"Run of show", {
            {false, "9:17  White leader. Ruth takes the stage. Maya calls lights from upstairs. Kit brings them up.", "Fri, 4:22 PM"},
            {false, "Black for the upstairs mic. Red for Maya’s backup if the line dies. Same two buttons on Kit’s light board, at my sound desk and under Ruth’s lectern. First press locks the other two out.", ""}
        }}
    };
    return all;
}

std::string Recording::clock(double t) const {
    int s = int(start + std::clamp(t, 0., length));
    char text[32];
    std::snprintf(text, sizeof(text), "%d:%02d:%02d PM", (s / 3600 + 11) % 12 + 1, s / 60 % 60, s % 60);
    return text;
}

Subtitle Recording::line(double t) const {
    for (auto i = subtitles.rbegin(); i != subtitles.rend(); ++i)
        if (i->at <= t && t < i->to) return {i->who, i->text};
    return {};
}

// Scenes and asides are small lists of timed steps, like the suspending functions
// in Slice.swift. Both use the same pausable game clock. Dialogue waits for the
// voice channel to be free, even if an aside starts between two scripted lines.
struct Story::Script {
    Story& v;
    Saved& s;
    World world;
    std::vector<Event> events;
    explicit Script(Story& view) : v(view), s(v.s) {}

    struct Track {
        Script& p;
        explicit Track(Script& script) : p(script) {}
        std::deque<std::function<bool()>> steps;
        bool busy() const { return !steps.empty(); }
        void tick() {
            while (!steps.empty() && steps.front()()) steps.pop_front();
        }
        void until(std::function<bool()> ready) { steps.push_back(std::move(ready)); }
        void then(std::function<void()> f) {
            until([f = std::move(f)] { f(); return true; });
        }
        void wait(double seconds) {
            until([this, seconds, end = -1.]() mutable {
                if (end < 0) end = p.v.now + seconds;
                return p.v.now >= end;
            });
        }
        void say(const char* id, double after = .35, bool once = false) {
            until([this, id, after, once, end = -1.]() mutable {
                if (end >= 0) return p.v.now >= end;
                if (once && p.s.said.count(id)) return true;
                if (p.soundBusy()) return false;
                if (once) { p.s.said.insert(id); p.keep(); }
                end = p.speak(id) + after;
                return false;
            });
        }
        void once(const char* id) { say(id, .35, true); }
        void clear() { steps.clear(); }
    };
    Track scene{*this}, aside{*this}, phone{*this};
    const Spoken *speech = nullptr;
    bool sentVoice = false, entered = false, leaving = false, ending = false;
    double voiceStart = 0, noteEnd = 0, lastRing = 0, settle = -10, accentAt = -1;
    int accent = 0;
    float glowGoal = 0, lampGoal = 0;
    double seven = -1, listened = 0;
    std::array<double, std::size(places)> along{};
    double hard = 0, soft = 0, stopped = 0, spoke = 0, tense = 0;
    float before = 0;
    int upset = 0;
    bool saidStop = false, rolled = false;
    std::string cue;

    Event& emit(Kind kind, const std::string& name = {}, float gain = 1, float pan = 0) {
        events.push_back({kind, name});
        auto& e = events.back();
        e.gain = gain;
        e.pan = pan;
        return e;
    }
    void spawn(Spawn where) { emit(Kind::spawn).spawn = where; }
    void keep() {
        s.t = v.t;
        if (events.empty() || events.back().kind != Kind::save) emit(Kind::save);
    }
    void note(const char* text) { v.caption = text; noteEnd = v.now + 3; }
    double distance(float x, float y) const { return std::hypot(x-world.x, y-world.y); }
    bool soundBusy() const { return speech || v.clipEnd > 0 || seven >= 0; }

    double speak(const char* id) {
        auto it = voices.find(id);
        if (it == voices.end()) return v.now;
        speech = &it->second;
        v.voice = id;
        sentVoice = false;
        bool passenger = speech->who == "Sam" && v.sam == Sam::passenger;
        voiceStart = v.now + (passenger ? .35 : 0);
        if (passenger) {
            for (auto i = speech->words.rbegin(); i != speech->words.rend(); ++i)
                if (!i->text.empty()) { v.standing = {"Sam", i->text}; break; }
        }
        talk();
        return voiceStart + speech->spoken;
    }

    void hush() {
        speech = nullptr;
        v.voice.clear();
        v.voiceTime = 0;
        v.jaw = v.round = 0;
        v.subtitle = {};
        v.pan = 0;
        v.loud = 1;
    }
    void talk() {
        if (!speech) return;
        const double u = v.voiceTime = v.now - voiceStart;
        if (u >= speech->spoken) { hush(); return; }
        v.pan = 0;
        v.loud = 1;
        v.jaw = v.round = 0;
        if (speech->who == "Sam") {
            if (world.driving)
                v.pan = std::clamp(.8f * std::sin(1.2f - world.look), -.75f, .75f);
            else if (v.sam == Sam::looking || v.sam == Sam::waiting) {
                v.pan = .8f * std::sin(std::atan2(samX-world.x, samY-world.y) - world.yaw);
                v.loud = float(std::clamp(5.5 / std::max(3.5, distance(samX, samY)), .25, 1.));
            }
            if (u >= 0) {
                size_t i = size_t(u * 30) * 2;
                if (i + 1 < speech->mouth.size()) {
                    v.jaw = speech->mouth[i] * .2f;
                    v.round = speech->mouth[i + 1];
                }
            }
        }
        if (u >= 0 && !sentVoice) {
            sentVoice = true;
            // The audio thread applies the moving listener's attenuation in stage().
            emit(Kind::voice, v.voice, 1.f, v.pan).end = speech->seconds;
        }
        const Word* word = nullptr;
        for (const auto& w : speech->words)
            if (w.at <= u + .05 && u < w.to + .45) word = &w;
        if (word) {
            if (v.subtitle.text != word->text) v.subtitle = {speech->who, word->text};
        } else v.subtitle = {};
    }

    void music(const std::string& name, float fade) {
        if (cue == name) return;
        cue = name;
        emit(Kind::score, name).fade = fade;
    }
    void score() {
        if (s.beat == Beat::car) {
            if (s.declined && !v.black) music("score_car", 8);
        } else if (s.beat == Beat::marlow) {
            if (s.crossed && !s.dark && world.room == Room::upstairs) {
                music(world.z < 2.6 ? "score_stairs_1" : world.z < 5.4 ? "score_stairs_2" : "score_stairs_3",
                      world.z < 2.6 ? 5 : 8);
                if (accentAt >= 0 && v.now >= accentAt) {
                    emit(Kind::effect, "score_ring_" + std::to_string(accent));
                    accentAt = -1;
                }
            } else { music("", cue == "score_car" ? 3 : 1.2f); accentAt = -1; }
        } else if (s.beat == Beat::drive && !v.black) {
            if (hard > 1 || v.choices) tense = v.now + 14;
            if (s.gone) music("score_drive_floor", 8);
            else if (s.caught) music("score_drive_broken", 9);
            else if (v.now < tense) music("score_drive_pressed", 6);
            else if (soft > 12) music("score_drive_calm", 10);
            else music("score_drive_floor", 8);
        }
    }

    void begin() {
        switch (s.beat) {
        case Beat::car: spawn(Spawn::car); car(); break;
        case Beat::marlow:
            spawn(s.dark ? Spawn::landing : Spawn::entrance);
            entered = true;
            marlow();
            break;
        case Beat::booth:
            spawn(Spawn::booth);
            entered = true;
            booth(false);
            break;
        case Beat::street: spawn(Spawn::street); music("score_booth", .1f); street(); break;
        case Beat::drive: spawn(Spawn::drive); drive(); break;
        case Beat::lookout: spawn(Spawn::lookout); lookout(); break;
        case Beat::after: spawn(Spawn::free); v.black = false; break;
        }
    }

    void car() {
        if (!s.rang) {
            scene.wait(1.6);
            scene.then([this] { emit(Kind::line, "line_ringing"); });
            scene.wait(4.4);
            scene.say("vm", .2);
            scene.then([this] { emit(Kind::line, "line_beep"); });
            scene.wait(1.9);
            scene.then([this] { emit(Kind::hangUp); v.black = false; });
            scene.wait(2.4);
        } else v.black = false;
        scene.then([this] { v.screen = Screen::jules; });
        if (!s.rang) scene.wait(1);
        if (!s.declined) {
            scene.then([this] { if (v.line == Line::idle) v.hint = "Call her."; });
            scene.until([this] { return s.declined; });
            scene.then([this] { v.hint.clear(); });
            scene.wait(1.4);
            scene.say("j.who");
            scene.wait(1.6);
        }
        scene.then([this] { v.screen = Screen::none; });
        scene.once("j.key");
        scene.then([this] { v.hint = "Get out and go to the Marlow’s doors."; });
    }

    void call() {
        v.line = Line::calling;
        v.hint.clear();
        s.battery = std::max(1, s.battery - 1);
        ++s.calls;
        keep();
        const bool declines = s.beat == Beat::car && !s.declined;
        phone.wait(.9);
        for (int i = 0; i < (s.beat == Beat::marlow ? 10 : 4); ++i) {
            if (declines && i == 3) {
                phone.then([this] {
                    emit(Kind::hangUp);
                    emit(Kind::line, "line_declined");
                    v.line = Line::declined;
                    s.declined = true;
                    keep();
                });
                phone.wait(3.2);
                phone.then([this] { v.line = Line::idle; });
                return;
            }
            phone.then([this] { emit(Kind::line, "line_ringing", v.screen == Screen::none ? .35f : .8f); });
            if (s.beat == Beat::car && i == 0) { phone.wait(4.4); continue; }
            phone.wait(.7);
            phone.then([this] { ring(); });
            if (declines && i == 1) {
                phone.then([this] {
                    v.window = s.rang = true;
                    if (!v.wound) v.hint = "Wind the window down.";
                    keep();
                });
                phone.wait(1.3);
                phone.say("j.inside", .9);
            } else phone.wait(3.7);
        }
        phone.say("vm", .1);
        phone.then([this] { emit(Kind::line, "line_beep"); });
        phone.wait(.9);
        phone.then([this] {
            v.line = Line::idle;
            if (s.battery <= 1 && s.beat == Beat::marlow) v.hint = "One percent. It’s upstairs.";
        });
    }
    void hangUp() {
        if (v.line == Line::idle) return;
        phone.clear();
        if (v.voice == "vm" || v.voice == "j.inside") { hush(); emit(Kind::voice); }
        emit(Kind::hangUp);
        v.line = Line::idle;
        if (s.beat == Beat::car && !s.declined) v.hint = "Call her.";
    }
    void ring() {
        const char* name = "ring_0_street";
        float x = -7.8f, y = 9.95f, gain = 1;
        if (world.room == Room::street) {
            if (distance(0, 0) > 45) return;
            if (!v.wound && world.driving) gain = .42f;
        } else if (world.room == Room::lobby) {
            name = "ring_1_lobby"; x = 6.3f; y = 4.9f;
        } else if (world.z < 5.2) {
            name = "ring_2_stairs"; x = 6.2f; y = 6.7f;
        } else if (world.x > 2) {
            name = "ring_3_landing"; x = 1.35f; y = 6.75f;
        } else name = "ring_4_booth";
        double angle = std::remainder(std::atan2(x-world.x, y-world.y) - world.yaw - world.look, 2*pi);
        v.side = std::abs(angle) < .5 ? Side::ahead : angle < 0 ? Side::left : Side::right;
        emit(Kind::ring, name, gain, .85f * float(std::sin(angle)));
        ++v.ripples;
        if (world.room == Room::upstairs && !s.dark) {
            accent = world.z < 2 ? 1 : world.z < 4.6 ? 2 : world.z < 6.9 ? 3 : 4;
            accentAt = v.now + 2.45;
        }
    }

    void marlow() {
        scene.wait(.4);
        scene.then([this] { v.black = false; });
        if (!s.dark) {
            scene.then([this] {
                v.torch = true;
                if (!s.crossed) {
                    settle = v.now; note("[Across the lobby, a door swings shut.]");
                    emit(Kind::effect,"door_swing_1",.6f);
                }
                else v.hint = "Light, or a call. Not both.";
            });
            if (!s.crossed) {
                scene.wait(3.4);
                scene.say("j.hello");
                scene.wait(2.6);
                scene.then([this] { s.crossed = true; keep(); });
            }
            scene.then([this] { v.hint = "Call her, and follow the ring."; });
            scene.until([this] { return world.room == Room::upstairs; });
            scene.then([this] { v.hint.clear(); });
            scene.wait(5);
            scene.once("j.where");
            // Walking quickly can carry the player through the landing while
            // Jules is still speaking. The corridor beyond it also counts.
            scene.until([this] {
                return world.room == Room::upstairs && world.z > 6.9 &&
                       (distance(5.85f, 6.78f) < 1.9 || world.x < 5.85f);
            });
            scene.until([this, cut = -1.]() mutable {
                if (v.line == Line::idle) return true;
                if (cut < 0) cut = v.now + 1.6;
                return v.now >= cut;
            });
            scene.then([this] {
                hangUp();
                v.screen = Screen::none;
                v.hint.clear();
                v.torch = false;
                emit(Kind::effect, "phone_down_1", .6f);
                s.dark = true;
                s.battery = 0;
                note("[Your phone dies.]");
                keep();
            });
            scene.wait(1.2);
            scene.say("j.battery");
            scene.wait(2.2);
        }
        scene.then([this] {
            glowGoal = 1;
            emit(Kind::effect, "phone_buzz", .25f);
            note("[A phone buzzes on wood, further in.]");v.hint="One light left. Go to it.";
        });
    }

    void open() {
        v.hint.clear();
        v.digits.clear();
        v.knowing = false;
        emit(Kind::effect, "ui_unlock", .4f);
        s.unlocked = true;
        glowGoal = 0;
        if (v.t < 1) v.t = 440;
        keep();
    }
    void digit(char d) {
        v.digits += d;
        emit(Kind::effect, "ui_key", .3f);
        if (v.digits.size() != 4) return;
        v.knowing = true;
        phone.wait(.25);
        if (v.digits == passcode) {
            phone.then([this] { open(); });
        } else {
            phone.then([this] { ++v.tries; v.digits.clear(); });
            if (v.tries == 0) {
                phone.then([this]{ v.hint="Somebody’s birthday, but not hers."; });
                phone.say("j.pass", .6);
                phone.say("j.hers");
                phone.then([this] { v.knowing = false; });
            } else {
                phone.then([this] { v.hint="Your own birthday. Check the chalk on the balcony door frame. Month, then day."; });
                phone.wait(.4);
                phone.once("j.mine");
                phone.then([this] { v.knowing=false; });
            }
        }
    }
    void booth(bool pickup) {
        v.black = false;
        v.screen = Screen::maya;
        v.page = Page::tape;
        if (pickup) {
            emit(Kind::effect, "phone_up_1", .7f);
            scene.wait(1);
            scene.say("j.name");
        }
        if (!s.unlocked) {
            glowGoal = 1;
            v.hint="It’s locked. Four numbers.";
            scene.until([this] { return s.unlocked; });
            scene.wait(.5);
            scene.then([this] { if(!s.said.count("j.mine") && !v.tries && !soundBusy())speak("j.right"); });
            scene.until([this]{return !soundBusy();});
            scene.wait(1.3);
            scene.once("j.left");
        }
        scene.then([this] {
            v.screen = Screen::maya;
            if (v.t < 1) v.t = 440;
            v.hint = "Drag along the recording. Something happens in it.";
        });
        scene.until([this] { return s.heard.count("fall") != 0; });
        if (!s.said.count("j.slip")) {
            scene.then([this] { pauseTape(); });
            scene.wait(.5);
            scene.once("j.slip");
        }
        scene.until([this] {
            return s.heard.count("speakers") && (s.heard.count("back") || v.t > 830 || v.screen != Screen::maya);
        });
        scene.until([this, end = -1.]() mutable {
            if (end < 0) {
                if (s.heard.count("back") && !s.said.count("j.stood")) {
                    if (soundBusy()) return false;
                    s.said.insert("j.stood");
                    keep();
                    end = speak("j.stood") + .35;
                } else return true;
            }
            return v.now >= end;
        });
        scene.then([this] { v.hint.clear(); });
        scene.until([this, end = -1.]() mutable {
            if (end < 0) end = v.now + 7;
            return v.now >= end || v.t > 980 || v.screen != Screen::maya;
        });
        scene.then([this] { pauseTape(); });
        scene.wait(.5);
        scene.until([this] { return !soundBusy(); });
        scene.then([this] {
            pauseTape();
            v.incoming = true;
            v.picked = false;
            v.screen = Screen::maya;
            lastRing = -10;
        });
        scene.until([this] {
            if (v.picked) return true;
            if (v.now - lastRing >= 4) {
                emit(Kind::ring, "ring_4_booth", .7f);
                ++v.ripples;
                lastRing = v.now;
            }
            return false;
        });
        scene.then([this] {
            emit(Kind::hangUp);
            emit(Kind::effect, "rain_line", .5f);
        });
        scene.wait(.8);
        scene.say("s.breath", .5);
        scene.say("j.sam", 1.2);
        scene.then([this] {
            emit(Kind::line, "line_declined", .4f);
            note("[He hangs up.]");
            v.incoming = false;
            v.screen = Screen::none;
        });
        scene.wait(1.6);
        scene.then([this] {
            pauseTape();
            s.beat = Beat::street;
            music("score_booth", .1f);
            keep();
        });
        scene.once("j.rain");
        scene.then([this] { v.hint = "Go down to the street."; });
        scene.until([this] { return world.room == Room::street; });
        scene.then([this] { street(); });
    }

    void playTape(double from, double to, float gain = 1) {
        auto& e = emit(Kind::tape, "recording", gain);
        e.start = from;
        e.end = to;
    }
    void pauseTape() {
        if (v.playing) emit(Kind::pauseTape);
        v.playing = v.dragging = v.racing = false;
        if (!soundBusy()) v.subtitle = {};
    }
    void seek(double to) {
        const bool resume = v.playing || v.dragging;
        pauseTape();
        v.dragging = resume;
        v.t = std::clamp(to, 0., v.reach());
        s.t = v.t;
        listened = 0;
    }
    void toggle() {
        v.dragging = false;
        if (v.playing) pauseTape();
        else if (v.t < v.reach() - .5) {
            v.playing = true;
            playTape(v.t, v.reach());
        }
    }
    void drop() { if (v.dragging) toggle(); }
    void jump(bool forward) {
        double mark = -1;
        for (const auto& m : maya.subtitles) {
            if (m.at > v.reach()) break;
            if (forward && m.at > v.t + 1) { mark = m.at; break; }
            if (!forward && m.at < v.t - 1) mark = m.at;
        }
        if (mark >= 0) { seek(mark - 1); drop(); }
    }
    void tape(double dt) {
        if (!v.playing) return;
        double old = v.t;
        if (v.racing) {
            v.t = std::min(maya.ring - 9, v.t + dt * 90);
            if (v.t >= maya.ring - 9.01) {
                v.racing = false;
                playTape(v.t, v.reach());
            }
        } else {
            v.t = std::min(v.reach(), v.t + dt);
            // Credit time actually played in each interval, never a scrub or
            // the silent fast-forward. Partial listens can be revisited.
            for (size_t i = 0; i < along.size(); ++i) {
                const auto& p = places[i];
                if (old >= p.end || v.t <= p.start || s.heard.count(p.name)) continue;
                along[i] += std::min(v.t, p.end) - std::max(old, p.start);
                if (along[i] >= p.need) { s.heard.insert(p.name); keep(); }
            }
            if (s.beat == Beat::lookout && s.heard.count("chair") && v.t > 5822 && v.t < maya.ring - 12) {
                listened += dt;
                if (listened > 26) { v.racing = true; emit(Kind::pauseTape); }
            }
        }
        s.t = v.t;
        if (!soundBusy()) v.subtitle = maya.line(v.t);
        if (v.t >= v.reach() - .05) pauseTape();
    }

    void street() {
        v.sam = Sam::waiting;
        v.black = false;
        v.hint.clear();
        lastRing = -10;
        scene.wait(2.6);
        scene.then([this] { v.hint = "Somebody is standing across the road."; });
        scene.until([this] {
            if (world.room != Room::street) return false;
            if (!world.driving && distance(samX, samY) <= 9) return true;
            if (v.now - lastRing >= 4.2) {
                emit(Kind::ring, "ring_4_booth", .55f);
                ++v.ripples;
                v.side = Side::ahead;
                lastRing = v.now;
            }
            return false;
        });
        scene.then([this] {
            emit(Kind::hangUp);
            v.hint.clear();
            v.sam = Sam::looking;
        });
        scene.wait(.9);
        scene.say("s.maya", 1.6);
        scene.say("s.jules", .9);
        scene.say("s.rang", .8);
        scene.say("j.upstairs", .9);
        scene.say("s.message", 1.4);
        scene.say("j.soaked", .5);
        scene.say("s.walked", 1.1);
        scene.say("j.getin", .7);
        scene.then([this] {
            music("", 1.5f);
            v.black = true;
            v.screen = Screen::none;
        });
        scene.wait(.9);
        scene.then([this] {
            v.sam = Sam::none;
            s.beat = Beat::drive;
            s.rode = true;
            keep();
            spawn(Spawn::drive);
        });
        scene.wait(.6);
        scene.then([this] { drive(); });
    }

    void quiet(double duration) {
        scene.until([this, duration, from = -1.]() mutable {
            if (from < 0) from = v.now;
            return (v.now - std::max(from, spoke) > duration && !aside.busy()) || v.now - from > 40;
        });
    }
    void drive() {
        if (!s.gone) v.sam = Sam::passenger;
        else if (!s.caught) { lampGoal = 1; v.windowGoal = .7f; }
        scene.wait(.7);
        scene.then([this] { v.black = false; emit(Kind::route); });
        if (!s.said.count("s.lookout")) {
            scene.wait(1.6);
            scene.once("s.lookout");
            scene.wait(.8);
            scene.once("s.anyway");
            scene.then([this] { v.hint = "The lookout is marked. Any road will do."; });
            scene.wait(9);
            scene.then([this] { v.hint.clear(); });
            scene.once("s.quiet");
            scene.wait(6);
        }
        // A pause/quit can land between his recognition of the recording
        // and the last line. Reprise the exchange before resuming questions.
        if (s.caught && !s.done.count(Statement::happy)) confession();
        scene.then([this] { nextStatement(); });
    }
    void nextStatement() {
        if (!s.gone) {
            const char* first[] = {"s.a", "s.b", "s.c", "s.d"};
            for (int i = 0; i < 4; ++i) {
                Statement st = Statement(i);
                if (s.done.count(st)) continue;
                v.statement = st;
                quiet(4);
                if (st == Statement::desk) scene.say("j.d", .7);
                scene.say(first[i]);
                scene.then([this] { v.choices = true; });
                return;
            }
        }
        finishDrive();
    }
    void reply(Action way, Exhibit e) {
        v.choices = v.showing = false;
        spoke = v.now;
        bool resolved = true;
        if (way == Action::show) resolved = exhibit(e);
        else {
            const bool press = way == Action::press;
            switch (v.statement) {
            case Statement::message:
                if (press) {
                    scene.say("j.a.press", .5); scene.say("s.a.press", 1);
                } else {
                    scene.say("j.a.go", 1.2); scene.say("s.a.go1", .5);
                    scene.say("j.a.wait", .5); scene.say("s.a.go2", 1);
                }
                break;
            case Statement::right:
                if (press) { scene.say("j.b.press", .5); scene.say("s.b.press"); }
                else { scene.say("j.b.go", .9); scene.say("s.b.go"); }
                break;
            case Statement::happy:
                if (press) {
                    scene.say("j.c.press", .6); scene.say("s.c.press");
                    resolved = false;
                } else { scene.say("j.c.go", .9); scene.say("s.c.go"); }
                break;
            case Statement::desk:
                if (press) { scene.say("j.d.press", .7); scene.say("s.d.press"); }
                else { scene.wait(1.2); scene.say("s.d.go"); }
                break;
            }
        }
        if (!resolved) {
            scene.then([this] { v.choices = true; });
            return;
        }
        scene.then([this] {
            s.done.insert(v.statement);
            v.hint.clear();
            keep();
        });
        scene.wait(v.statement == Statement::desk ? 5 : 9);
        scene.then([this] { nextStatement(); });
    }
    void clip(double a, double b) {
        scene.until([this, a, b, start = -1.]() mutable {
            if (start < 0) {
                if (soundBusy()) return false;
                start = v.now;
                v.clipEnd = b;
                playTape(a, b, .9f);
            }
            v.clipTime = a + v.now - start;
            if (v.clipTime < b) {
                v.subtitle = maya.line(v.clipTime);
                return false;
            }
            emit(Kind::pauseTape);
            v.clipTime = v.clipEnd = 0;
            v.subtitle = {};
            return true;
        });
    }
    // Return true only when this exhibit settles the current statement.
    // Showing evidence out of order can also settle one still to come.
    bool exhibit(Exhibit e) {
        switch (e) {
        case Exhibit::voicemail:
            scene.say("vm", .8);
            scene.say("s.a.play");
            return v.statement == Statement::message;
        case Exhibit::messages:
            if (s.said.count("j.b.play")) { scene.say("s.wrong"); return false; }
            scene.say("j.b.play", 1.4); scene.say("s.b.play1", .8);
            scene.say("s.b.play2", .6); scene.say("j.b.fair", 1.2); scene.say("s.b.play3", 1);
            scene.then([this] {
                s.said.insert("j.b.play");
                s.done.insert(Statement::right);
                keep();
            });
            return v.statement == Statement::right;
        case Exhibit::fall:
            clip(471, 487);
            if (s.said.count("s.p912")) { scene.say("s.a.play"); return false; }
            scene.then([this] { s.said.insert("s.p912"); keep(); });
            scene.say("s.p912", 1.4); scene.say("s.p912b", .5);
            scene.say("j.p912", .6); scene.say("s.p912c", 1.2);
            return false;
        case Exhibit::back:
            clip(539, 553);
            if (s.said.count("s.p913")) scene.say("s.p913b", .6);
            else {
                scene.say("s.p913", .6);
                scene.then([this] { s.said.insert("s.p913"); keep(); });
                clip(539, 548);
                scene.say("s.p913b");
            }
            return false;
        case Exhibit::speakers:
            if (s.caught) { scene.say("s.wrong"); return false; }
            clip(784.5, 794.5);
            scene.wait(2.6);
            scene.then([this] { s.caught = true; });
            confession();
            return v.statement == Statement::happy;
        }
        return false;
    }
    void confession() {
        scene.say("s.c.seven", 2.2); scene.say("s.c.spoon", 1.8);
        scene.say("j.c.knew", 1.2); scene.say("s.c.mic", 1); scene.say("s.c.time", .8);
        scene.say("j.c.police", .9); scene.say("s.c.no", 1.6); scene.say("j.c.who", .6);
        scene.say("s.c.three", .7); scene.say("j.c.mom", .6); scene.say("s.c.first", 1);
        // Commit after the exchange so a mid-reveal interruption can recover.
        scene.then([this] { s.done.insert(Statement::happy); keep(); });
    }
    void finishDrive() {
        if (!s.gone) {
            if (s.caught) {
                scene.until([this] { return v.atHill(); });
                quiet(1);
                scene.once("s.parked");
                scene.wait(5);
                scene.say("s.walk", .5); scene.say("j.walk", .6); scene.say("s.walk2", 1.2);
            } else {
                quiet(2);
                scene.say("s.early", .4);
                scene.then([this] { v.hint = "Pull over."; });
                scene.until([this] { return std::abs(world.speed) < .6; });
                scene.then([this] { v.hint.clear(); });
                scene.say("j.early", .4); scene.say("s.early2", .8);
            }
            scene.then([this] {
                emit(Kind::effect, "car_door_open", .9f);
                leaving = true;
                lampGoal = 1;
            });
            scene.wait(1.1);
            scene.then([this] {
                v.sam = Sam::none;
                if (s.caught) emit(Kind::effect, "car_door_close", .9f);
                else v.windowGoal = .7f;
            });
            if (s.caught) scene.wait(1.2);
            scene.then([this] {
                if (s.caught) lampGoal = 0;
                s.gone = true;
                keep();
            });
        }
        if (!s.caught) {
            scene.wait(3);
            scene.then([this] { note("[He has left the door open.]"); });
            scene.wait(4);
            scene.then([this] {
                v.screen = Screen::maya;
                v.page = Page::messages;
                v.hint = "There is something of Thursday’s on her phone.";
            });
            scene.until([this] { return s.heard.count("seven") != 0; });
            scene.then([this] { v.hint.clear(); });
            scene.wait(.8);
            scene.once("j.find7");
            scene.wait(1);
            scene.once("j.three");
        }
        scene.then([this] {
            if (!v.atHill()) {
                v.hint = "Go on up to the lookout.";
                emit(Kind::route);
            }
        });
        scene.until([this] { return v.atHill(); });
        scene.then([this] {
            v.hint.clear();
            s.beat = Beat::lookout;
            music("", 5);
            keep();
            lookout();
        });
    }
    void remark(const char* id, const char* more = nullptr) {
        aside.say(id);
        if (more) { aside.wait(1.4); aside.say(more); }
        aside.then([this] { spoke = v.now; });
    }
    void ride(double dt) {
        v.lamp += (lampGoal - v.lamp) * float(std::min(1., dt*5));
        if (v.sam != Sam::passenger || leaving) return;
        const float speed = std::abs(world.speed);
        double jolt = std::abs(world.speed - before) / std::max(dt, .001);
        before = world.speed;
        hard = std::max(0., hard + dt * (speed > 23 || jolt > 9 ? 1.6 : -.5));
        soft = speed > 4 && hard < .1 ? soft + dt : 0;
        stopped = speed < .4 ? stopped + dt : 0;
        lampGoal = stopped > 1.2 && world.driving ? 1 : 0;
        float yaw = 0, pitch = -.08f;
        if (lampGoal > 0) { yaw = .75f; pitch = -.05f; }
        else if (speech && speech->who == "Jules") { yaw = .6f; pitch = 0; }
        else if (speech && speech->who == "Sam") { yaw = .22f; pitch = -.04f; }
        else if (std::fmod(v.now, 17) < 9) { yaw = -.8f; pitch = -.03f; }
        v.faceYaw += (yaw - v.faceYaw) * float(std::min(1., dt*1.6));
        v.facePitch += (pitch - v.facePitch) * float(std::min(1., dt*1.6));
        if (soundBusy() || aside.busy() || v.black || (v.choices && stopped <= 6 && hard <= 2)) return;
        if (hard > 2.2) {
            hard = 0;
            ++upset;
            remark(upset == 1 ? "s.hard1" : upset == 2 ? "s.hard2" : "s.hard3");
            return;
        }
        if (speed > 5) rolled = true;
        if (stopped > 6 && rolled && !saidStop && !v.atHill()) {
            saidStop = true;
            remark("s.stop", "s.light");
            return;
        }
        if (soft > 50 && !s.said.count("s.gentle")) {
            s.said.insert("s.gentle");
            keep();
            remark("s.gentle");
            return;
        }
        if (v.choices || v.now - spoke <= 7 || !world.driving) return;
        static constexpr struct { const char* id; float x, y, radius; } sights[] = {
            {"s.tv", 13.4f, 103.8f, 70}, {"s.clock", 20, 71, 60}, {"s.garden", -10, 175, 70},
            {"s.hospital", -143, 165, 75}, {"s.quay", -60, -25, 60}, {"s.market", 54, 26, 55},
            {"s.fair", 215, 60, 90}
        };
        for (const auto& r : sights) {
            float dist=distance(r.x,r.y);
            double rel=std::remainder(std::atan2(r.x-world.x,r.y-world.y)-world.yaw-world.look,2*pi);
            if (dist>6 && dist<r.radius && std::abs(rel)<.5 && !s.said.count(r.id)) {
                static constexpr const char* names[]={"[Harbor TV]","[The clock on the Flatiron]","[The gardens]",
                    "[St Brannoc’s hospital]","[The quay]","[Bell Street market, and its diner]","[The funfair]"};
                note(names[&r-sights]);
                s.said.insert(r.id);
                keep();
                remark(r.id);
                return;
            }
        }
    }

    void takeSeven() {
        if (seven < 0) return;
        static const Mark lines[] = {
            {0, 3.6, "Maya", "For the spare button. Sam, cut everything before the click."},
            {3.9, 4.4, "", "[Click.]"},
            {4.8, 6.1, "Maya", "All right, Kit."},
            {6.4, 8.9, "", "[A spoon skitters across tile. A cat. A snort.]"},
            {9, 11, "Maya", "Let’s see who stayed."}
        };
        double elapsed = v.now - seven;
        for (const auto& m : lines) {
            if (m.at <= elapsed && elapsed < m.to) {
                v.subtitle = {m.who, m.text};
                return;
            }
        }
        v.subtitle = {};
        if (elapsed >= 11) {
            seven = -1;
            s.heard.insert("seven");
            keep();
        }
    }
    void lookout() {
        v.black = false;
        v.sam = Sam::none;
        scene.wait(3);
        scene.once("j.alone");
        scene.then([this] {
            v.screen = Screen::maya;
            v.page = Page::tape;
            if (v.t < 1000) v.t = 1000;
            v.hint = "Two hours. The rest of it is nearly flat.";
        });
        scene.until([this] { return s.heard.count("chair") != 0; });
        scene.then([this] { v.hint.clear(); });
        scene.until([this] { return !v.dragging && v.t >= maya.ring + .55; });
        scene.then([this] {
            ending = true;
            pauseTape();
            v.screen = Screen::none;
            v.black = true;
            emit(Kind::hangUp);
        });
        scene.wait(2.6);
        scene.then([this] {
            v.title = true;
            music("score_title", .9f);
            s.beat = Beat::after;
            keep();
        });
        scene.wait(10);
        scene.then([this] { v.title = false; });
        scene.wait(1.4);
        scene.then([this] {
            music("score_end", .1f);
            ending = v.black = false;
            v.hint = "The city stays open. Drive anywhere.";
        });
        scene.wait(9);
        scene.then([this] { v.hint.clear(); });
    }

    bool act(Action action, double value) {
        if (v.black || v.menu || world.paused || ending || !std::isfinite(value)) return false;
        if (v.incoming) {
            if (action != Action::answer || v.picked) return false;
            v.picked = true;
            return true;
        }
        switch (action) {
        case Action::phone:
            if (v.screen != Screen::none) {
                if (v.dragging) drop();
                v.screen = Screen::none;
            } else {
                if (!v.canPhone() || v.showing) return false;
                v.screen = s.beat <= Beat::marlow ? Screen::jules : Screen::maya;
            }
            return true;
        case Action::wind:
            if (!v.window || s.beat != Beat::car) return false;
            v.wound = !v.wound;
            if (v.hint == "Wind the window down.") v.hint.clear();
            emit(Kind::effect, "car_door_open", .18f);
            return true;
        case Action::call:
            if (!v.canCall()) return false;
            call();
            return true;
        case Action::hangUp:
            if (v.line != Line::calling) return false;
            hangUp();
            return true;
        case Action::torch:
            if (!v.hasTorch()) return false;
            v.torch = !v.torch;
            return true;
        case Action::horn:
            if(aside.busy() || soundBusy() || v.line!=Line::idle || v.black || v.incoming || v.choices)return false;
            if(s.beat==Beat::car && !s.said.count("x.horn")){
                aside.wait(.5);aside.once("x.horn");return true;
            }
            if(s.beat==Beat::drive && v.sam==Sam::passenger && !s.said.count("s.horn")){
                aside.once("s.horn");return true;
            }
            return false;
        case Action::doorStuck:
        case Action::fire:
        case Action::marks:
        case Action::seats: {
            if (s.beat == Beat::after || aside.busy() || soundBusy()) return false;
            if (action == Action::seats) aside.say("j.seats");
            else {
                auto id = action == Action::doorStuck ? "j.lift" : action == Action::fire ? "j.fire" : "j.marks";
                if (s.said.count(id)) return false;
                aside.once(id);
            }
            return true;
        }
        case Action::enter:
            if (entered || (!s.declined && s.beat != Beat::after)) return false;
            entered = true;
            v.screen = Screen::none;
            v.hint.clear();
            if (s.beat == Beat::car) {
                v.window = false;
                hangUp();
                s.beat = Beat::marlow;
                keep();
            }
            if (s.beat == Beat::marlow) { scene.clear(); marlow(); }
            return true;
        case Action::outside:
            if (!entered) return false;
            entered = false;
            v.torch = false;
            if (s.beat == Beat::marlow) {
                scene.clear();
                v.hint = "The Marlow is where her phone is.";
            } else if (s.beat == Beat::after) v.hint.clear();
            // A player can backtrack here without skipping the recording.
            return true;
        case Action::pickup:
            if (s.beat == Beat::booth) { v.screen = Screen::maya; return true; }
            if (s.beat != Beat::marlow || !s.dark || world.room != Room::upstairs) return false;
            scene.clear();
            s.beat = Beat::booth;
            keep();
            booth(true);
            return true;
        case Action::birthday:
            if(s.beat!=Beat::booth || v.screen!=Screen::maya || v.tries<4 || v.knowing || s.unlocked)return false;
            v.knowing=true; v.digits.clear();
            phone.wait(.5);
            for(char c:std::string(passcode)){
                phone.then([this,c]{v.digits+=c;emit(Kind::effect,"ui_key",.3f);});
                phone.wait(.42);
            }
            phone.then([this]{open();});
            return true;
        case Action::digit:
        case Action::erase:
            if (s.beat != Beat::booth || v.screen != Screen::maya || s.unlocked || v.knowing) return false;
            if (action == Action::erase) {
                if (v.digits.empty()) return false;
                v.digits.pop_back();
            } else {
                if (value < 0 || value > 9 || value != std::floor(value) || v.digits.size() >= 4) return false;
                digit(char('0' + int(value)));
            }
            return true;
        case Action::messages:
        case Action::tape:
            if (!s.unlocked || v.screen != Screen::maya) return false;
            if (v.dragging) drop();
            v.page = action == Action::messages ? Page::messages : Page::tape;
            return true;
        case Action::playSeven:
            if (!s.unlocked || v.screen != Screen::maya || v.page != Page::messages || soundBusy()) return false;
            pauseTape();
            emit(Kind::line, "take_spoken").end = 11;
            seven = v.now;
            takeSeven();
            return true;
        case Action::seek:
        case Action::drop:
        case Action::jump:
        case Action::toggle:
            if (!s.unlocked || v.screen != Screen::maya || v.page != Page::tape || seven >= 0) return false;
            if (!v.tapeOpen()) {
                if (action == Action::toggle && !soundBusy() && !aside.busy()) aside.say("j.notnow");
                return false;
            }
            if (action == Action::seek) seek(value);
            if (action == Action::drop) drop();
            if (action == Action::jump) jump(value > 0);
            if (action == Action::toggle) toggle();
            return true;
        case Action::play:
        case Action::show:
        case Action::cancel:
        case Action::go:
        case Action::press:
            if (!v.choices || v.screen != Screen::none) return false;
            if (action == Action::play && !v.showing) { v.showing = true; return true; }
            if (action == Action::cancel && v.showing) { v.showing = false; return true; }
            if (action == Action::show && v.showing) {
                for (auto e : v.exhibits()) {
                    if (int(e) == value) { reply(action, e); return true; }
                }
            } else if (!v.showing && (action == Action::go || action == Action::press)) {
                reply(action, Exhibit::fall);
                return true;
            }
            return false;
        case Action::bump:
            if (s.beat != Beat::drive || v.sam != Sam::passenger || value <= .6 || soundBusy() || aside.busy()) return false;
            hard = std::max(hard, 1.);
            remark("s.hit");
            return true;
        case Action::answer: return false;
        }
        return false;
    }

    void tick(double dt) {
        v.now += dt;
        if (v.now >= noteEnd) v.caption.clear();
        talk();
        takeSeven();
        tape(dt);
        phone.tick();
        aside.tick();
        scene.tick();
        ride(dt);
        score();
        v.glow += (glowGoal - v.glow) * float(std::min(1., dt*1.6));
        v.swing = .62f * float(std::pow(std::max(0., 1 - (v.now-settle)/6.5), 1.7));
        s.t = v.t;
    }
};

Story::Story() = default;
Story::~Story() = default;
void Story::start(Saved state) {
    static_cast<View&>(*this) = View{};
    s = std::move(state);
    t = s.t;
    script = std::make_unique<Script>(*this);
    script->begin();
}
void Story::begin() { start({}); }
void Story::update(double dt, const World& world) {
    if (!script) return;
    script->world = world;
    if (menu || world.paused || !std::isfinite(dt) || dt < 0) return;
    // Keep timers and cue boundaries stable across variable frame rates.
    double remaining = std::min(dt, 3600.);
    while (remaining > .05) { script->tick(.05); remaining -= .05; }
    script->tick(remaining);
}
bool Story::act(Action action, double value) {
    return script && script->act(action, value);
}
void Story::examine(const char* key) {
    if(!script || !key)return;
    for(const auto& item:props::all)if(std::string(key)==item.key){
        if(!script->speech)script->note(item.caption);
        if(s.beat==Beat::after || script->aside.busy() || script->soundBusy() ||
           line!=Line::idle || incoming || playing || black || knowing || choices || screen==Screen::maya)return;
        const char* id=*item.after && s.heard.count(item.after)?item.late:
                       *item.first && !s.said.count(item.first)?item.first:item.second;
        if(*id && !s.said.count(id)){
            script->aside.wait(item.pause);
            script->aside.then([this,id]{
                if(!script->soundBusy() && line==Line::idle && !incoming && !playing && !black && !knowing &&
                   !choices && screen!=Screen::maya && s.said.insert(id).second){
                    script->speak(id);script->keep();
                }
            });
        }
        return;
    }
}
std::vector<Event> Story::takeEvents() {
    std::vector<Event> out;
    if (script) out.swap(script->events);
    return out;
}
bool Story::canCall() const {
    return !black && line == Line::idle && !s.dark && (s.beat == Beat::car || s.beat == Beat::marlow);
}
bool Story::canPhone() const {
    return !black && !incoming && (s.beat == Beat::car || (s.beat == Beat::marlow && !s.dark) ||
                                  s.beat == Beat::booth || s.unlocked);
}
bool Story::hasTorch() const {
    return script && script->world.room != Room::street &&
           ((s.beat == Beat::marlow && !s.dark) || s.unlocked || s.beat == Beat::after);
}
bool Story::still() const { return screen == Screen::maya || menu || black || showing; }
bool Story::atHill() const {
    return script && script->world.room == Room::street && script->distance(hillX, hillY) < 38 &&
           (!script->world.driving || std::abs(script->world.speed) < 1.2f);
}
double Story::reach() const {
    if (s.beat == Beat::booth) return 1000;
    return s.beat == Beat::lookout || s.beat == Beat::after ? maya.length : 0;
}
std::vector<Exhibit> Story::exhibits() const {
    std::vector<Exhibit> result{Exhibit::fall};
    if (s.heard.count("back")) result.push_back(Exhibit::back);
    result.insert(result.end(), {Exhibit::speakers, Exhibit::messages, Exhibit::voicemail});
    return result;
}
std::string Story::what() const {
    switch (s.beat) {
    case Beat::car:
        if (s.declined) return "Somebody in the Marlow declined your call. Go to the doors.";
        return s.rang ? "Her phone rang somewhere close. Call again." : "Call Maya.";
    case Beat::marlow:
        return s.dark ? "The only light is in the booth. Go to it." :
                        "Her phone is ringing somewhere above. Call, and follow it up the stairs.";
    case Beat::booth:
        return s.unlocked ? "Listen to the recording. Three places in it stand out." :
                            "It’s locked with four numbers. The door frame might help.";
    case Beat::street: return "Sam is across the road from the Marlow.";
    case Beat::drive:
        if (s.gone && !s.caught && !s.heard.count("seven")) return "Listen to Thursday’s message on Maya’s phone.";
        return s.gone ? "Go up to the lookout." : "Drive Sam to the lookout. Answer him when you like.";
    case Beat::lookout: return "Listen to the rest of the recording. It is almost flat, but not quite.";
    case Beat::after: return "The first fifteen minutes are over. The city is open.";
    }
    return {};
}

// The save is checkpoint data, never queued lambdas, audio handles or pointers.
// Reload re-enters the current room/beat with acquired evidence and replies.
std::string Story::serialize() const {
    std::ostringstream out;
    out.imbue(std::locale::classic());
    out << "Voicemail1 " << int(s.beat) << ' ' << s.battery << ' ' << s.calls << ' '
        << s.rang << ' ' << s.declined << ' ' << s.crossed << ' ' << s.dark << ' ' << s.unlocked << ' '
        << s.caught << ' ' << s.gone << ' ' << s.rode << ' ' << std::setprecision(17) << t;
    out << ' ' << s.heard.size();
    for (const auto& id : s.heard) out << ' ' << id;
    out << ' ' << s.said.size();
    for (const auto& id : s.said) out << ' ' << id;
    out << ' ' << s.done.size();
    for (const auto st : s.done) out << ' ' << int(st);
    return out.str();
}

bool Story::restore(const std::string& saved) {
    if (saved.empty() || saved.size() > 8192) return false;
    std::istringstream in(saved);
    in.imbue(std::locale::classic());
    std::string id;
    int beat, n;
    Saved state;
    if (!(in >> id >> beat >> state.battery >> state.calls >> state.rang >> state.declined
          >> state.crossed >> state.dark >> state.unlocked >> state.caught >> state.gone
          >> state.rode >> state.t) || id != "Voicemail1" || beat < 0 || beat > int(Beat::after) ||
        state.battery < 0 || state.battery > 6 || state.calls < 0 || state.calls > 1000000 ||
        !std::isfinite(state.t) || state.t < 0 || state.t > maya.length) return false;
    state.beat = Beat(beat);
    if (!(in >> n) || n < 0 || n > 5) return false;
    for (int i = 0; i < n; ++i) {
        if (!(in >> id) || (id != "fall" && id != "back" && id != "speakers" && id != "chair" && id != "seven") ||
            !state.heard.insert(id).second) return false;
    }
    if (!(in >> n) || n < 0 || size_t(n) > voices.size()) return false;
    for (int i = 0; i < n; ++i) {
        if (!(in >> id) || !voices.count(id) || !state.said.insert(id).second) return false;
    }
    if (!(in >> n) || n < 0 || n > 4) return false;
    for (int i = 0, st; i < n; ++i) {
        if (!(in >> st) || st < 0 || st > 3 || !state.done.insert(Statement(st)).second) return false;
    }
    if (in >> id) return false;
    if ((state.declined && !state.rang) || (state.dark != (state.battery == 0)) ||
        (state.dark && (!state.crossed || state.beat < Beat::marlow)) ||
        (state.unlocked && state.beat < Beat::booth) ||
        (state.beat > Beat::car && !state.declined) ||
        (state.beat >= Beat::booth && !state.dark) ||
        (state.beat >= Beat::street && (!state.unlocked || !state.heard.count("fall") || !state.heard.count("speakers"))) ||
        (state.beat < Beat::drive && (state.rode || state.caught || state.gone || !state.done.empty())) ||
        (state.beat < Beat::lookout && (state.t > 1000 || state.heard.count("chair"))) ||
        (state.beat >= Beat::lookout && !state.gone)) return false;
    start(std::move(state));
    return true;
}

} // namespace story
