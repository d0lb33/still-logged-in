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
struct Gap { const char* after; double seconds; };
struct Spoken {
    std::string who;
    double seconds, spoken;
    std::vector<Word> words;
    std::vector<float> mouth;
    std::vector<Gap> gaps;  // see Script::after
    std::string where;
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

    // A list of steps, and lists within lists: what a step adds while it runs is
    // done before whatever stood behind it, as when a function calls another.
    // leave: always done when such a list ends, also when it is broken off (true).
    struct Track {
        Script& p;
        explicit Track(Script& script) : p(script) {}
        using Step = std::function<bool()>;
        struct List {
            std::deque<Step> steps;
            Part part = Part::none;
            std::function<void(bool)> leave;
        };
        std::vector<List> stack;
        List* fresh = nullptr;              // while a step runs: what it adds
        int broken = 0;                     // counts up when all of it is thrown away
        bool busy() const { return !stack.empty(); }
        Part part() const { return fresh ? fresh->part : stack.empty() ? Part::none : stack.back().part; }
        void tick() {
            while (!stack.empty()) {
                if (stack.back().steps.empty()) {
                    auto leave = std::move(stack.back().leave);
                    stack.pop_back();
                    if (leave) leave(false);
                    continue;
                }
                List more;
                more.part = part();
                Step step = std::move(stack.back().steps.front());
                stack.back().steps.pop_front();
                const int was = broken;
                List* before = fresh;
                fresh = &more;
                const bool done = step();
                fresh = before;
                if (was != broken) return;
                if (!done) { stack.back().steps.push_front(std::move(step)); return; }
                if (more.steps.empty() && !more.leave) continue;
                if (stack.back().steps.empty() && !stack.back().leave) stack.pop_back();
                stack.push_back(std::move(more));
            }
        }
        void until(Step ready) {
            if (fresh) { fresh->steps.push_back(std::move(ready)); return; }
            if (stack.empty()) stack.emplace_back();
            stack.front().steps.push_back(std::move(ready));
        }
        void then(std::function<void()> f) {
            until([f = std::move(f)] { f(); return true; });
        }
        // A list of its own, with something that is always done at its end.
        void within(Part part, std::function<void()> body, std::function<void(bool)> leave) {
            until([this, part, body = std::move(body), leave = std::move(leave)] {
                fresh->part = part;
                fresh->leave = leave;
                body();
                return true;
            });
        }
        void wait(double seconds) {
            until([this, seconds, end = -1.]() mutable {
                if (end < 0) end = p.v.now + seconds;
                return p.v.now >= end;
            });
        }
        void say(const char* id, double after = .35, double early = 0) {
            then([this, id = std::string(id), after, early] { p.say(*this, id, after, early); });
        }
        void once(const char* id) {
            then([this, id = std::string(id)] {
                if (p.s.said.count(id)) return;
                p.s.said.insert(id);
                p.keep();
                p.say(*this, id, .35, 0);
            });
        }
        // Several, one after the other. Between two that were acted together the
        // pause is the one that was acted; else it is the one given here.
        void lines(std::vector<std::pair<const char*, double>> run) {
            within(part(), [this, run] {
                for (size_t i = 0; i < run.size(); ++i) {
                    const auto gap = i + 1 < run.size() ? after(run[i + 1].first, run[i].first) : std::nullopt;
                    say(run[i].first, gap ? 0 : run[i].second, std::max(0., -gap.value_or(0)));
                    if (gap) then([this, gap] { p.due = p.v.now + std::max(0., *gap); });
                }
            }, [this](bool) { p.due.reset(); });
        }
        // Broken off, together with the line it was in the middle of.
        void stop() {
            ++broken;
            auto old = std::move(stack);
            stack.clear();
            if (p.speech && p.speaker == this) { p.told(Heard::dropped, p.v.voice, 0, old.empty() ? Part::none : old.back().part); p.silence(); }
            while (!old.empty()) {
                auto leave = std::move(old.back().leave);
                old.pop_back();
                if (leave) leave(true);
            }
        }
    };
    // Calls, remarks and answers share one track, as in Slice.aside: a new one
    // takes the place of the last. The scene goes on underneath.
    Track scene{*this}, aside{*this};
    const Track* speaker = nullptr;
    const Spoken* speech = nullptr;             // from the breath before a line to its end
    bool sentVoice = false, entered = false, ending = false;
    double voiceStart = 0, noteEnd = 0, lastRing = 0, settle = -10, accentAt = -1;
    int accent = 0;
    float glowGoal = 0, lampGoal = 0;
    double seven = -1, listened = 0, refused = -99;
    bool across = false, held = false;          // Sam has been gone over to; the car is held
    std::string touched;
    std::array<double, std::size(places)> along{};
    std::string cue;

    // The talk: whose turn it is, what a blow broke into, what he said last.
    std::optional<double> due, jolt;            // when the next line's sound is due; when he was thrown about
    std::function<bool()> only;
    int uttered = 0;
    bool overlap = false;                       // the last line's tail goes on under the next one
    bool exchanging = false;                    // somebody is in the middle of a talk: nobody else gets a word in, not even in its silences
    bool asking = false, broken = false, parting = false, voiced = false, chosen = false;
    std::optional<Subtitle> said;
    std::optional<Statement> asked;
    std::optional<Action> answer;
    std::optional<Exhibit> exhibit;
    std::map<std::string, std::pair<double, double>> tipped; // for how long it stood on the glass, and when last

    // The ride.
    double hard = 0, soft = 0, stopped = 0, stood = 0, walks = 0, spoke = 0, tense = 0, away = 0, blow = -100, cried = -100;
    float cruise = 0, nearest = std::numeric_limits<float>::infinity(), before = 0, struckBy = 0;
    int upset = 0, cries = 0;
    bool saidStop = false, rolled = false, belongs = false;
    std::optional<std::string> wasHint;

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
    void note(const std::string& text, double seconds = 3) { v.caption = text; noteEnd = v.now + seconds; }
    void unnote(const char* text) { if (v.caption == text) v.caption.clear(); }
    // Words over the black, before there is anywhere to put a caption.
    void shown(const char* text) { v.subtitle = {"", text}; }
    // Room for a new aside. A call that was still ringing is over.
    Track& fresh() {
        aside.stop();
        if (v.line != Line::idle) { v.line = Line::idle; emit(Kind::hangUp); }
        v.knowing = false;
        return aside;
    }
    static const char* through(const std::string& id) {
        return id == "vm" ? "voicemail" : id == "s.breath" ? "on the phone" : "";
    }
    double distance(float x, float y) const { return std::hypot(x-world.x, y-world.y); }
    bool soundBusy() const { return speech || v.clipping || seven >= 0; }
    bool small() const { return aside.busy() || seven >= 0; }
    bool talking() const { return speech || exchanging || small(); }
    // What is to be done now. Said again after a while, it may be shown again.
    void advise(const std::string& h) {
        if (v.hint == h) return;
        v.hint = h;
        if (h.empty() || h.compare(0, 5, "Drive") == 0) return;
        const auto k = tipped.find(h);
        if (k != tipped.end() && v.now - k->second.second > 25) tipped.erase(k);
    }
    void tips(double dt) {
        std::string tip;
        if (!v.hint.empty() && v.subtitle.text.empty() && v.caption.empty() && !v.choices && !speech && (!v.playing || v.screen != Screen::maya)) {
            auto k = tipped.emplace(v.hint, std::make_pair(0., v.now)).first;
            auto& [seen, last] = k->second;
            // On foot somebody may have lost the thread.
            if (seen >= 7 && s.beat != Beat::drive && s.beat != Beat::lookout && v.now - last > 45) seen = 0;
            if (seen < 7) { tip = v.hint; seen += dt; last = v.now; }
        }
        if (v.tip != tip) v.tip = tip;
    }

    // Talking. Says a line and waits for the end of it. One at a time, whoever it
    // is. What belongs to a talk waits only for its own turn; everybody else waits
    // until the whole talk is over. A line of the talk in the car that is broken
    // off, by a crash or because Jules gets out, is taken up again where that piece
    // of it began.
    void told(Heard::What what, const std::string& id, double at, Part part) { if (v.heard) v.heard({what, id, at, part}); }
    // Seconds from the end of an earlier line's sound to the beginning of this one's, as it was acted.
    static std::optional<double> after(const char* id, const char* last) {
        const auto it = voices.find(id);
        if (it == voices.end()) return {};
        const Gap* any = nullptr;
        for (const auto& g : it->second.gaps) {
            if (!std::strcmp(g.after, last)) return std::max(-.35, g.seconds);
            if (!std::strcmp(g.after, "*")) any = &g;
        }
        return any ? std::optional<double>(std::max(-.35, any->seconds)) : std::nullopt;
    }
    struct Saying {
        std::string id;
        double early = 0, from = 0, was = 0;
        std::optional<double> sounds, cut;
        bool firm = false;
    };
    // Is he heard from the seat or from the pavement? His face starts before his voice.
    bool present(const Spoken& l) const { return l.who == "Sam" && (v.sam != Sam::none || (v.street && v.street->samAt())); }
    void say(Track& t, const std::string& id, double after, double early) {
        const auto it = voices.find(id);
        if (it == voices.end()) return;
        auto k = std::make_shared<Saying>();
        k->id = id;
        k->early = early;
        k->sounds = due;
        due.reset();
        const Part part = t.part();
        if (k->sounds) t.until([this, d = *k->sounds - (present(it->second) ? .35 : 0)] { return v.now >= d || jolt; });
        t.then([this, &t, k, part] {
            if (part == Part::none || !jolt) return;
            const double j = *jolt;
            jolt.reset();
            if (v.now - j < 2.5) { k->sounds.reset(); outcry(t); }
        });
        t.then([this, &t, k] { again(t, k); });
        t.wait(after);
    }
    void again(Track& t, std::shared_ptr<Saying> k) {
        const Part part = t.part();
        k->was = v.now;
        t.then([this, &t, part] { floor(t, part); });
        t.then([this, &t, k] {
            if (v.now - k->was > .5) k->sounds.reset();
            utter(t, k);
        });
        t.then([this, &t, k, part] {
            if (!k->cut) return;
            k->sounds.reset();
            if (part == Part::remark) {
                told(Heard::dropped, k->id, *k->cut, part);
                if (jolt) { jolt.reset(); outcry(t); }
                t.then([&t] { t.stop(); });
                return;
            }
            k->from = *k->cut;
            if (jolt) { jolt.reset(); outcry(t); }
            t.then([this, &t, k] { again(t, k); });
        });
    }
    // Until it is this one's turn. In the car also until both of them sit in it.
    void floor(Track& t, Part part) {
        auto more = [this, &t, part] { floor(t, part); };
        if (part != Part::none && !aboard()) {
            if (part == Part::remark) { t.stop(); return; }
            t.until([this] { return aboard(); });
            t.wait(1.5);
            t.then(more);
        } else if (part == Part::talk && only && !only()) {
            t.until([this] { return !only || only(); });
            t.wait(.4);
            t.then(more);
        } else if (speech || (part == Part::none && exchanging)) {
            // Two may have waited for the same silence. Whoever comes second finds it taken and waits again.
            t.until([this, part] { return !speech && (part != Part::none || !exchanging); });
            t.then(more);
        }
    }
    // The line itself, from there on. k->cut: nothing when it was said to its end, else where to take it up again.
    void utter(Track& t, std::shared_ptr<Saying> k) {
        const Spoken& l = voices.at(k->id);
        const Part part = t.part(), as = k->firm ? Part::cry : part;
        const int mine = ++uttered;
        const double lead = std::max(0., k->sounds ? *k->sounds - v.now : present(l) ? .35 : 0);
        k->cut.reset();
        told(Heard::began, k->id, k->from, as);
        if (l.who == "Sam" && s.beat == Beat::drive && !k->firm && !asking) said = last(l);
        speech = &l;
        speaker = &t;
        v.voice = k->id;
        sentVoice = false;
        voiceStart = v.now + lead - k->from;
        if (present(l)) v.lips = {k->id, voiceStart, k->from, -1};
        t.until([this, k, &l, mine, part, as, sounds = v.now + lead, end = -1.]() mutable {
            if (end < 0) {
                if (v.now < sounds) return false;
                if (uttered != mine) { told(Heard::ended, k->id, l.spoken - k->early, as); return true; }
                aim();
                auto& e = emit(Kind::voice, k->id, v.loud, v.pan);
                e.start = k->from;
                e.end = l.seconds;
                e.over = overlap;
                sentVoice = true;
                overlap = k->early > 0;
                end = v.now + l.spoken - k->from - k->early;
            }
            const bool off = part != Part::none && end - v.now > .4 && (!inside() || (!k->firm && jolt));
            if (v.now < end && !off) return false;
            if (v.now < end) {                                          // broken off
                const double u = l.spoken - k->early - (end - v.now);
                double piece = 0;
                for (const auto& w : l.words) if (w.at <= u && !w.text.empty()) piece = w.at;
                piece = std::max(k->from, piece - .08);
                k->cut = l.spoken < 1.2 || u < .4 || piece < .3 ? 0 : piece;
                if (uttered == mine) silence();
                told(Heard::cut, k->id, u, as);
                overlap = false;
                return true;
            }
            if (uttered == mine) hushed();
            told(Heard::ended, k->id, l.spoken - k->early, as);
            return true;
        });
    }
    static std::optional<Subtitle> last(const Spoken& l) {
        for (auto i = l.words.rbegin(); i != l.words.rend(); ++i)
            if (!i->text.empty()) return Subtitle{"Sam", i->text};
        return {};
    }
    // Somebody is in the middle of a talk: a question, what is answered, and all that follows from it.
    void exchange(std::function<void()> body) {
        scene.until([this] { return !exchanging && !speech; });
        scene.within(Part::talk, [this, body = std::move(body)] {
            exchanging = true;
            told(Heard::opened, "", 0, Part::talk);
            body();
        }, [this](bool) {
            exchanging = false;
            spoke = v.now;
            jolt.reset();
            told(Heard::closed, "", 0, Part::talk);
        });
    }
    static const char* cry(int n) { return n % 3 == 2 ? "s.hard2" : "s.hit"; }
    // He says so, and there is a moment before anybody goes on.
    void outcry(Track& t) {
        const char* id = cry(++cries);
        if (!aboard()) return;
        t.until([this] { return !speech; });
        auto k = std::make_shared<Saying>();
        k->id = id;
        k->firm = true;
        t.then([this, &t, k] { utter(t, k); });
        t.until([this, from = -1.]() mutable {
            if (from < 0) from = v.now;
            return (v.now - blow > 1.6 && v.now - from > 1) || v.now - from > 6;
        });
    }

    void hushed() {
        speech = nullptr;
        speaker = nullptr;
        v.voice.clear();
        v.jaw = v.round = 0;
        v.subtitle = {};
        // Where the voice was stays as it is: the room it was in may still ring.
    }
    // Cut short. In the breath before it, a line leaves the last one's room alone.
    void silence() {
        const bool sent = sentVoice;
        if (v.lips.id == v.voice && !v.voice.empty()) v.lips.cut = v.now;
        hushed();
        if (sent) emit(Kind::voice);
    }
    // Where he is, for the ear: beside the driver, across the road, on the pavement.
    void aim() {
        v.pan = 0;
        v.loud = 1;
        if (!speech || speech->who != "Sam" || !v.street) return;
        const auto at = v.street->samAt();
        if (world.driving && !at) {
            if (v.street->outside()) { v.pan = v.street->seatBearing() * .35f; v.loud = .85f; }
            else v.pan = .55f * std::sin(1.2f - world.look);
            return;
        }
        if (!at && v.sam != Sam::waiting && v.sam != Sam::looking) return;
        const float x = at ? at->x : samX, y = at ? at->y : samY;
        v.pan = .65f * std::sin(std::atan2(x-world.x, y-world.y) - world.yaw);
        v.loud = float(std::clamp(5.5 / std::max(3.5, distance(x, y)), .25, 1.));
    }
    void talk() {
        if (!speech) return;
        const double u = v.now - voiceStart;
        aim();
        v.jaw = v.round = 0;
        if (speech->who == "Sam" && u >= 0) {
            size_t i = size_t(u * 30) * 2;
            if (i + 1 < speech->mouth.size()) {
                v.jaw = speech->mouth[i] * .2f;
                v.round = speech->mouth[i + 1];
            }
        }
        const Word* word = nullptr;
        if (sentVoice) for (const auto& w : speech->words)
            if (w.at <= u + .05 && u < w.to + .45) word = &w;
        if (word) {
            if (v.subtitle.text != word->text) v.subtitle = {speech->who, word->text, through(v.voice)};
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
            else if (s.caught || broken) music("score_drive_broken", 9);
            else if (v.now < tense) music("score_drive_pressed", 6);
            else if (soft > 12) music("score_drive_calm", 10);
            else music("score_drive_floor", 8);
        }
    }

    void begin() {
        if (v.street) v.street->own(s.beat != Beat::after);
        switch (s.beat) {
        case Beat::car: spawn(Spawn::car); car(); break;
        case Beat::marlow:
            spawn(s.dark ? Spawn::landing : Spawn::entrance);
            entered = true;
            marlow(false);
            break;
        case Beat::booth:
            spawn(Spawn::booth);
            entered = true;
            booth(false);
            break;
        case Beat::street:
            if (s.down) { spawn(Spawn::street); street(); break; }
            spawn(Spawn::booth);                                // still upstairs: the way down belongs to it
            entered = true;
            scene.wait(.6);
            scene.then([this] { v.black = false; advise("Go down to the street."); });
            break;
        case Beat::drive: spawn(Spawn::drive); drive(); break;
        case Beat::lookout: spawn(Spawn::lookout); lookout(); break;
        case Beat::after: spawn(Spawn::free); v.black = false; break;
        }
    }

    void car() {
        if (!s.rang) {
            // Black. The line rings, and she answers the only way she can.
            scene.wait(1.6);
            scene.then([this] { shown("[You are calling Maya.]"); emit(Kind::line, "line_ringing"); });
            scene.wait(4.4);
            scene.then([this] { v.subtitle = {}; });
            scene.say("vm", .2);
            scene.then([this] { shown("[Beep.]"); emit(Kind::line, "line_beep"); });
            scene.wait(1.9);
            scene.then([this] { v.subtitle = {}; emit(Kind::hangUp); v.black = false; });
            scene.wait(2.4);
            scene.then([this] { v.screen = Screen::jules; });
            scene.wait(1);
        } else { v.black = false; v.screen = Screen::jules; }
        if (!s.declined) {
            scene.then([this] { advise("Call her."); });
            scene.until([this] { return s.declined; });
            scene.then([this] { advise({}); });
            scene.wait(1.4);
            scene.then([this] { v.screen = Screen::jules; });   // with "Call declined" in front of them
            scene.say("j.who");
            scene.wait(.8);
        }
        scene.then([this] { v.screen = Screen::none; advise("Get out and go to the Marlow’s doors."); });
        // The key is talked about when it comes out of the pocket.
        scene.until([this] { return !world.driving && world.room == Room::street && !speech; });
        scene.then([this] {
            if (s.said.count("j.key")) return;
            scene.wait(.7);
            scene.then([this] { emit(Kind::effect, "keys_1", .8f); note("[Keys.]", 1.6); });
            scene.wait(1);
            scene.once("j.key");
        });
    }

    // The call from the car is heard ringing inside, and then somebody turns it
    // off. In the Marlow it rings long enough to be found.
    void call() {
        auto& t = fresh();
        v.line = Line::calling;
        s.battery = std::max(1, s.battery - 1);
        ++s.calls;
        keep();
        const bool declines = s.beat == Beat::car && !s.declined;
        const int rings = s.beat == Beat::marlow ? 10 : 4;
        t.wait(.9);
        t.then([this, rings, declines] { ringing(0, rings, declines); });
    }
    void ringing(int n, int rings, bool declines) {
        auto& t = aside;
        if (n == rings) { unanswered(); return; }
        if (declines && n == 3) {
            emit(Kind::hangUp);
            emit(Kind::line, "line_declined");
            v.line = Line::declined;
            v.feel = Feel::error;
            s.declined = true;
            keep();
            t.wait(3.2);
            t.then([this] { v.line = Line::idle; });
            return;
        }
        emit(Kind::line, "line_ringing", v.screen == Screen::none ? .35f : .8f);
        if (declines && n == 1) {
            t.wait(.7);
            t.then([this] {
                ring();
                note("[A phone is ringing inside the Marlow.]");
                v.window = s.rang = true;
                if (v.wound) advise({}); else advise("Wind the window down.");
                keep();
            });
            t.wait(1.3);
            t.say("j.inside", .9);
        } else if (s.beat == Beat::marlow && n > 0 && world.room == Room::upstairs && !s.said.count("j.where")) {
            t.wait(.7);                                         // they ask her, while she rings
            t.then([this] { ring(); });
            t.wait(2.2);
            t.once("j.where");
            t.wait(.7);
        } else if (s.beat != Beat::car || n > 0) {
            t.wait(.7);
            t.then([this] { ring(); });
            t.wait(3.7);
        } else t.wait(4.4);
        t.then([this, n, rings, declines] { ringing(n + 1, rings, declines); });
    }
    void unanswered() {
        auto& t = aside;
        // Once in this building is enough. After that they do what everybody does.
        if (s.beat == Beat::marlow && s.said.count("vm.marlow")) {
            emit(Kind::line, "line_declined", .4f);
            note("[Her voicemail. You hang up before she speaks.]");
            t.wait(1.2);
        } else {
            if (s.beat == Beat::marlow) { s.said.insert("vm.marlow"); keep(); }
            t.say("vm", .1);
            t.then([this] { emit(Kind::line, "line_beep"); });
            t.wait(.9);
        }
        t.then([this] {
            v.line = Line::idle;
            if (s.battery <= 1 && s.beat == Beat::marlow) advise("One percent. It’s upstairs.");
        });
    }
    void hangUp() {
        if (v.line != Line::calling) return;
        fresh();
        if (s.beat == Beat::car && !s.declined) advise("Call her.");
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
        emit(Kind::ring, name, gain, float(std::sin(angle)));
        ++v.ripples;
        v.feel = Feel::soft;
        if (world.room == Room::upstairs && !s.dark) {
            accent = world.z < 2 ? 1 : world.z < 4.6 ? 2 : world.z < 6.9 ? 3 : 4;
            accentAt = v.now + 2.45;
        }
    }

    // walked: with their own hand on the door. Otherwise the front doors are
    // heard, and when it is light again they are on the carpet.
    void marlow(bool walked) {
        scene.wait(.4);
        if (!s.dark) {
            if (!s.crossed && !walked) {
                scene.then([this] { emit(Kind::effect, "door_front_stuck_1", .8f); });
                scene.wait(1.1);
                scene.then([this] { emit(Kind::effect, "door_front_stuck_2", .8f); });
                scene.wait(.7);
                scene.once("j.lift");
                scene.then([this] { emit(Kind::effect, "door_front_open_1", .8f); });
                scene.wait(.9);
                scene.then([this] { v.black = false; });
                scene.wait(.7);
                scene.then([this] { emit(Kind::effect, "door_front_close", .7f); });
            } else scene.then([this] { v.black = false; });
            scene.then([this] {
                v.torch = true;
                if (s.crossed) advise("Light, or a call. Not both."); else advise({});
            });
            scene.until([this] { return world.room == Room::lobby; });
            if (!s.crossed) {
                // One of the doors to the seats is still moving. It can be seen,
                // and just heard, and it is what makes them call out.
                scene.then([this] {
                    settle = v.now;
                    double way = std::atan2(2.6 - world.x, 11.1 - world.y) - world.yaw;
                    emit(Kind::effect, "door_swing_1", .6f, .8f * float(std::sin(way)));
                });
                scene.wait(4.6);
                scene.then([this] { note("[Across the lobby, a door swings shut.]"); });
                scene.wait(.9);
                scene.say("j.hello");
                scene.wait(1.2);
                scene.then([this] { s.crossed = true; keep(); });
            }
            scene.then([this] { advise("Call her, and follow the ring."); });
            scene.until([this] { return world.room == Room::upstairs; });
            scene.then([this] { if (s.battery > 1) advise("Higher. Call again if you lose it."); });
            // The corridor beyond the landing counts too, for anybody who runs.
            scene.until([this] {
                return world.room == Room::upstairs && world.z > 6.9 &&
                       (distance(5.85f, 6.78f) < 1.9 || world.x < 5.85f);
            });
            // It dies in the middle of the ring.
            scene.then([this] {
                if (v.line != Line::idle) { scene.wait(1.6); scene.then([this] { hangUp(); }); }
                scene.then([this] { dies(); });
            });
            return;
        }
        scene.then([this] { v.black = false; });
        scene.then([this] { buzzes(); });
    }
    // The last one percent. Then the only light is hers.
    void dies() {
        hangUp();
        v.screen = Screen::none;
        advise({});
        v.torch = false;
        emit(Kind::effect, "phone_down_1", .6f);
        s.dark = true;
        s.battery = 0;
        note("[Your phone dies.]");
        keep();
        scene.wait(1.2);
        scene.say("j.battery");
        scene.wait(2.2);
        scene.then([this] { buzzes(); });
    }
    void buzzes() {
        glowGoal = 1;
        emit(Kind::effect, "phone_buzz", .25f);
        note("[A phone buzzes on wood, further in.]");
        scene.wait(1.6);
        scene.then([this] { advise("One light left. Go to it."); });
    }

    void open() {
        v.digits.clear();
        v.knowing = false;
        emit(Kind::effect, "ui_unlock", .4f);
        s.unlocked = true;
        glowGoal = 0;
        keep();
    }
    // The fourth number is the answer. Nothing here is ever typed for the
    // player, and the tries never run out.
    void digit(char d) {
        v.digits += d;
        emit(Kind::effect, "ui_key", .3f);
        if (v.digits.size() != 4) return;
        const bool right = v.digits == passcode;
        auto& t = fresh();
        t.wait(.25);
        t.then([this, right] {
            if (right) { open(); return; }
            ++v.tries;
            v.feel = Feel::error;
            v.digits.clear();
            if (v.tries == 1) {
                advise("Somebody’s birthday, but not hers.");
                aside.say("j.pass", .6);
                aside.say("j.hers");
            } else {
                advise("Your own birthday. It’s chalked on the door frame by the balcony: month, then day.");
                aside.wait(.4);
                aside.once("j.mine");
            }
        });
    }
    void pickUp() {
        if (!v.knowing) v.digits.clear();
        emit(Kind::effect, "phone_up_1", .7f);
        v.screen = Screen::maya;
        v.page = Page::tape;
    }
    void booth(bool pickup) {
        v.black = false;
        v.page = Page::tape;
        if (pickup) {
            pickUp();
            advise({});
            scene.wait(1);
            scene.say("j.name");
        }
        if (!s.unlocked) {
            glowGoal = 1;
            scene.then([this] { if (v.hint.empty() || !v.tries) advise("It’s locked. Four numbers."); });
            scene.until([this] { return s.unlocked; });
            scene.then([this] { advise({}); });
            scene.wait(.5);
            scene.then([this] {
                scene.once(v.tries ? "j.mine" : "j.right");
                scene.then([this] { v.screen = Screen::maya; v.page = Page::tape; });
                scene.wait(1.3);
                scene.once("j.left");                           // it is on the glass in front of them, still open
                scene.then([this] { reel(); });
            });
        } else reel();
    }
    void reel() {
        scene.then([this] {
            v.screen = Screen::maya;
            if (v.t < 1) v.t = 440;
            advise("Drag along the recording. Something happens in it.");
        });
        scene.until([this] { return s.heard.count("fall") != 0; });
        scene.then([this] { pauseTape(); });
        scene.wait(.5);
        scene.once("j.slip");
        scene.then([this] { advise("It goes on after that. Keep going along it."); });
        scene.until([this] {
            return s.heard.count("speakers") && (s.heard.count("back") || v.t > 830 || v.screen != Screen::maya);
        });
        scene.then([this] { if (s.heard.count("back") && !s.said.count("j.stood")) scene.once("j.stood"); });
        scene.then([this] { advise({}); });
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
                v.feel = Feel::warning;
                lastRing = v.now;
            }
            return false;
        });
        scene.then([this] {
            emit(Kind::hangUp);
            emit(Kind::effect, "rain_line", .5f);
        });
        scene.wait(.8);
        scene.then([this] { note("[Rain, and somebody breathing.]"); });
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
        scene.then([this] { advise("Go down to the street."); });
    }

    static Subtitle onTape(double at) {
        auto line = maya.line(at);
        if (!line.who.empty()) line.on = "on the recording";
        return line;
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
        if (!soundBusy()) v.subtitle = onTape(v.t);
        if (v.t >= v.reach() - .05) pauseTape();
    }

    // 4. The street.
    Street& road() { return *v.street; }
    space::V3 spot() { return {samX, samY, road().height({samX, samY})}; }
    static constexpr float facing = float(pi) - .38f;
    // Somebody belongs in the seat beside the wheel, or nobody does any more.
    void carry(bool there) { v.sam = there ? Sam::passenger : Sam::none; road().passenger(there); }
    void hold(bool on) { held = on; road().hold(on); }
    void street() {
        across = true;
        lastRing = -10;
        scene.until([this] { return road().dark() < .5f; });
        if (s.said.count("j.getin")) {                          // they were on their way to the car already
            scene.then([this] {
                v.black = false;
                carry(true);
                road().sam().wait(spot(), facing);
                together();
            });
            return;
        }
        v.sam = Sam::waiting;
        scene.then([this] { road().sam().remove(); v.black = false; body::callSam = true; }); // his body is fetched while he is still far away
        scene.wait(2.6);
        scene.then([this] { advise("Somebody is standing across the road. Go over to him."); });
        scene.until([this] {
            if (world.room != Room::street) return false;
            if (!world.driving && distance(samX, samY) <= 9) return true;
            if (v.now - lastRing >= 4.2) {
                emit(Kind::ring, "ring_4_booth", .55f);
                ++v.ripples;
                v.feel = Feel::warning;
                v.side = Side::ahead;
                lastRing = v.now;
            }
            return false;
        });
        scene.then([this] {
            emit(Kind::hangUp);
            advise({});
            v.sam = Sam::looking;
        });
        scene.wait(.9);
        scene.lines({{"s.maya", 1.6}, {"j.reply", .17}, {"s.jules", .9}, {"s.rang", .8}, {"j.upstairs", .9},
                     {"s.message", 1.4}, {"j.soaked", .5}, {"s.walked", 1.1}, {"j.getin", .7}});
        scene.then([this] {
            music("", 1.5f);
            s.said.insert("j.getin");
            keep();
            together();
        });
    }

    // Back to the car, side by side. Jules gets in at one door and Sam at the
    // other, and then they drive.
    static constexpr const char *beside = "Walk back to the car with him.",
        *locked = "He is waiting at his door. Get in.", *waiting = "Sam is still in the car.",
        *tight = "His door is blocked. Pull forward a little.",
        *pull = "Pull in by the wall. The whole city is down there.";
    struct Back {
        double sat = -1, shut = 0, idle = 0;
        float nearest = std::numeric_limits<float>::infinity();
    };
    void together() {
        scene.until([this, from = -1.]() mutable {
            if (from < 0) from = v.now;
            return road().friendly() || v.now - from > 4;
        });
        scene.then([this] {
            if (road().friendly()) {
                // The standing figure becomes the one that walks, in this very picture.
                if (v.sam != Sam::passenger) { road().sam().wait(spot(), facing); carry(true); }
                scene.wait(.3);
                scene.then([this] { road().sam().goToCar(); advise(beside); road().shutDoors(); });
                scene.then([this] { walkBack(std::make_shared<Back>()); });
            } else {                                            // no body to walk with
                v.black = true;
                scene.wait(.9);
                scene.then([this] {
                    carry(true);
                    road().sam().sit();
                    road().shutDoors();
                    road().park({-8, -20});
                    road().sit();
                });
            }
        });
        scene.then([this] {
            hold(false);
            advise({});
            s.beat = Beat::drive;
            keep();
        });
        scene.wait(.6);
        scene.then([this] { drive(); });
    }
    void darkened(std::function<void()> meanwhile) {
        v.black = true;
        scene.wait(.9);
        scene.then([this, meanwhile = std::move(meanwhile)] { meanwhile(); v.black = false; });
    }
    void walkBack(std::shared_ptr<Back> k) {
        using State = Companion::State;
        auto& r = road();
        auto& sam = r.sam();
        if (sam.state() == State::seated && r.seated()) return;
        hold(world.driving);
        if (world.driving && r.blend() > .5f) {
            if (k->sat < 0) k->sat = v.now;
            sam.getIn();
            advise({});
        } else if (!world.driving) {
            k->sat = -1;
            advise(sam.state() == State::atDoor ? locked : sam.state() == State::seated ? waiting : beside);
        }
        // On its side, or with a wall or a wreck against the door: nobody could
        // get in. A moment in the dark, and it stands free at the kerb.
        k->shut = r.boardable() || sam.state() == State::gettingIn || sam.state() == State::seated ? 0 : k->shut + .1;
        if (k->shut > 3) { k->shut = 0; darkened([this] { road().right(); }); }
        scene.then([this, k] {
            // He cannot get there, through a wreck or a wall: nobody waits for
            // ever. A moment in the dark, and he sits.
            auto& r = road();
            auto& sam = r.sam();
            const auto car = r.car();
            const auto q = car.point({-1.25f, .1f, 0});
            const float left = std::hypot(sam.at().x - q.x, sam.at().y - q.y);
            const bool here = r.seated() || distance(car.at.x, car.at.y) < 6, going = sam.state() == State::toCar;
            if (left < k->nearest - .3f || !here || !going) {
                k->nearest = going && here ? left : std::numeric_limits<float>::infinity();
                k->idle = 0;
            } else k->idle += .1;
            if (going && (k->idle > 7 || (k->sat >= 0 && v.now - k->sat > 30))) {
                if (r.seated()) {
                    v.black = true;
                    scene.wait(.9);
                    scene.then([this] { road().sam().sit(); if (!road().seated()) road().sit(); });
                    return;
                }
                k->idle = 0;
                k->nearest = std::numeric_limits<float>::infinity();
                darkened([this] { road().right(); });
            }
            scene.wait(.1);
            scene.then([this, k] { walkBack(k); });
        });
    }

    // 5. The drive.
    // Both of them sit in the car and there is a street to be seen. Only then is
    // anything said in it. inside: the same, and it may be dark for a moment.
    bool inside() const {
        if (s.beat != Beat::drive || !v.street) return true;
        return world.room == Room::street && v.street->samSits() && v.street->seated();
    }
    bool aboard() const { return inside() && (s.beat != Beat::drive || !v.street || v.street->dark() < .5f); }
    bool slow() const { return std::abs(world.speed) < .6f; }
    void drive() {
        scene.then([this] {
            if (!s.gone) {
                carry(true);
                if (road().sam().state() != Companion::State::seated) road().sam().sit();
            }
            s.rode = true;
            keep();
        });
        scene.until([this] { return road().dark() < .5f; });    // nobody speaks before there is a street to see
        scene.wait(.7);
        scene.then([this] {
            v.black = false;
            emit(Kind::route).scenic = !s.gone && !(s.said.count("s.lookout") && far() < 260);
            if (s.said.count("s.lookout") || s.gone) return;
            scene.wait(1.6);
            scene.then([this] {
                if (far() > 120) exchange([this] { scene.once("s.lookout"); scene.wait(.8); scene.once("s.anyway"); });
            });
            scene.then([this] { direct(); });
            scene.until([this] { return (aboard() && v.now - spoke > 9 && !small()) || far() < 160; });
            scene.then([this] {
                if (far() > 200 && v.now - spoke > 6) exchange([this] { scene.once("s.quiet"); });
            });
        });
        scene.then([this] { nextStatement(); });
    }
    void direct() {
        advise(v.atHill() ? "" : s.done.empty() ? "Drive to the lookout. It’s marked, and any road will do."
                                                : "Drive on to the lookout. Any road will do.");
    }
    // Metres still to drive, roughly.
    float far() const {
        const float crow = float(distance(hillX, hillY));
        return crow < 60 || !v.street ? crow : std::max(crow * 1.15f, v.street->left());
    }
    // Nothing is being thrown about.
    bool settled() const { return hard < 1 && v.now - blow > 3; }
    // The road between two things he says. What is left to say is spread over what
    // is left to drive: long silences on a long way round, short ones when the hill
    // is near or the car stands. Never while he is being thrown about, or with
    // somebody still talking.
    void stretch(int topics) {
        scene.until([this, topics, from = -1.]() mutable {
            if (from < 0) from = v.now;
            if (!aboard() || exchanging || speech || small()) return false;
            const double left = far(), spare = left / std::max(9.f, cruise) - topics * 22.;
            const double gap = left < 90 || stopped > 8 ? 3.5 : std::min(22., std::max(3.5, spare / topics));
            const double quiet = v.now - std::max(from, spoke);
            return (quiet > gap && (settled() || v.now - from > 60)) || (v.now - from > 45 && quiet > 3 && settled());
        });
    }
    void calm(double seconds) {
        scene.until([this, seconds, from = -1.]() mutable {
            if (from < 0) from = v.now;
            return aboard() && !exchanging && !speech && !small() && settled() && v.now - std::max(from, spoke) > seconds;
        });
    }
    void nextStatement() {
        if (!s.gone) for (int i = 0; i < 4; ++i) {
            const auto st = Statement(i);
            if (s.done.count(st)) continue;
            stretch(4 - int(s.done.size()));
            exchange([this, st] {
                state(st);
                scene.then([this, st] { s.done.insert(st); keep(); });
            });
            scene.then([this] { direct(); });
            scene.then([this] { nextStatement(); });
            return;
        }
        goodbye();
    }
    static const char* first(Statement st) {
        static constexpr const char* all[] = {"s.a", "s.b", "s.c", "s.d"};
        return all[int(st)];
    }
    void state(Statement st) {
        scene.within(scene.part(), [this, st] {
            asked = v.statement = st;
            voiced = false;
            if (st == Statement::desk) scene.lines({{"j.d", .7}, {first(st), .35}});
            else scene.say(first(st));
            scene.then([this, st] { ask(st, false); });
        }, [this](bool) { asked.reset(); });
    }
    // He has said something. It stays said until somebody answers.
    void ask(Statement st, bool pressed) {
        said = last(voices.at(first(st)));                      // whatever came between, this is what is being answered
        answer.reset();
        exhibit.reset();
        scene.within(scene.part(), [this] { asking = true; await(); },
                     [this](bool) { asking = v.choices = v.showing = false; });
        scene.wait(.15);
        scene.then([this, st, pressed] { reply(st, pressed); });
    }
    void await() {
        scene.until([this] { return answer || jolt; });
        scene.then([this] {
            if (answer) return;
            jolt.reset();
            outcry(scene);
            scene.then([this] { await(); });
        });
    }
    void reply(Statement st, bool pressed) {
        const auto way = *answer;
        if (way == Action::play) {
            // A quarrel about something else does not end in "Me too."
            if (!played(*exhibit, st)) scene.then([this, st, pressed] { ask(st, pressed); });
            return;
        }
        const bool press = way == Action::press;
        switch (st) {
        case Statement::message:
            if (press) scene.lines({{"j.a.press", .5}, {"s.a.press", 1}});
            else scene.lines({{"j.a.go", 1.2}, {"s.a.go1", .5}, {"j.a.wait", .5}, {"s.a.go2", 1}});
            break;
        case Statement::right:
            if (press) scene.lines({{"j.b.press", .5}, {"s.b.press", .35}});
            else scene.lines({{"j.b.go", .9}, {"s.b.go", .35}});
            break;
        case Statement::happy:
            if (press && !pressed) {
                scene.lines({{"j.c.press", .6}, {"s.c.press", .35}});
                scene.then([this, st] { ask(st, true); });
            } else scene.lines({{"j.c.go", .9}, {"s.c.go", .35}});
            break;
        case Statement::desk:
            if (press) scene.lines({{"j.d.press", .7}, {"s.d.press", .35}});
            else { scene.wait(1.2); scene.say("s.d.go"); }
            break;
        }
    }
    // Something is held up to him. True when nothing more is to be said to what he
    // said.
    bool played(Exhibit e, Statement st) {
        switch (e) {
        case Exhibit::voicemail:
            voiced = true;
            scene.lines({{"vm", .8}, {"s.a.play", .35}});
            return st == Statement::message;
        case Exhibit::messages:
            scene.lines({{"j.b.play", 1.4}, {"s.b.play1", .8}, {"s.b.play2", .6}, {"j.b.fair", 1.2}, {"s.b.play3", 1.6}});
            scene.then([this] { s.said.insert("j.b.play"); s.done.insert(Statement::right); keep(); });
            return st != Statement::happy;
        case Exhibit::fall:
            clip(471, 487);
            if (st == Statement::desk) { scene.wait(.6); scene.say("s.d.play"); return true; }
            scene.lines({{"s.p912", 1.4}, {"s.p912b", .5}, {"j.p912", .6}, {"s.p912c", 1.2}});
            scene.then([this] { s.said.insert("s.p912"); keep(); });
            return st != Statement::happy;
        case Exhibit::back:
            clip(539, 553);
            scene.say("s.p913", .6);
            clip(539, 548);
            scene.say("s.p913b", 1);
            scene.then([this] { s.said.insert("s.p913"); keep(); });
            return st != Statement::happy;
        case Exhibit::speakers:
            clip(784.5, 794.5);
            scene.within(scene.part(), [this] {
                broken = true;
                due = v.now + after("s.c.seven", "").value_or(2.6);
                scene.lines({{"s.c.seven", 2.2}, {"s.c.spoon", 1.8}, {"j.c.knew", 1.2}, {"s.c.mic", 1},
                             {"s.c.time", .8}, {"j.c.police", .9}, {"s.c.no", 1.6}, {"j.c.who", .6},
                             {"s.c.three", .7}, {"j.c.mom", .6}, {"s.c.first", 1}});
                // Kept only now. Whoever stops in the middle of it hears it from its beginning.
                scene.then([this] { s.caught = true; s.done.insert(Statement::happy); keep(); });
            }, [this](bool) { broken = false; });
            return true;
        }
        return false;
    }
    // A piece of the recording, out loud in the car.
    void clip(double a, double b) {
        scene.within(scene.part(), [this, a, b] { clipping(std::make_shared<double>(a), a, b); }, [this](bool) {
            if (v.clipping) emit(Kind::pauseTape);
            v.clipping = false;
            v.subtitle = {};
        });
    }
    void clipping(std::shared_ptr<double> at, double a, double b) {
        if (*at >= b) return;
        if (!aboard()) {
            scene.until([this] { return aboard(); });
            scene.wait(1.2);
            scene.then([at, a] { *at = std::max(a, *at - 2); });
        }
        scene.until([this, at, b, began = -1., from = 0.]() mutable {
            if (began < 0) {
                began = v.now;
                from = *at;
                v.clipping = true;
                playTape(from, b, .9f);
            }
            if (inside()) *at = from + v.now - began;
            if (*at < b && inside()) { v.subtitle = onTape(*at); return false; }
            v.clipping = false;
            emit(Kind::pauseTape);
            v.subtitle = {};
            return true;
        });
        scene.then([this, at, a, b] { clipping(at, a, b); });
    }

    void goodbye() {
        if (!s.gone && s.caught) {
            scene.until([this] { return v.atHill() && aboard(); });
            calm(1.5);
            exchange([this] {
                advise({});
                scene.once("s.parked");
                scene.wait(4);
                scene.until([this] { return v.atHill() && aboard(); });
                scene.lines({{"s.walk", .5}, {"j.walk", .6}, {"s.walk2", 1.2}});
                scene.then([this] { leave(); });
            });
        } else if (!s.gone) {
            stretch(1);
            exchange([this] {
                scene.say("s.early", .4);
                scene.then([this] { if (!slow()) advise("Pull over."); });
                scene.until([this] { return aboard() && slow(); });
                scene.within(scene.part(), [this] {
                    // Said while the car stands, and only then, whatever comes between.
                    only = [this] {
                        if (world.room != Room::street) return true;
                        const bool ok = slow();
                        if (!ok && v.hint.empty()) advise("Pull over.");
                        else if (ok && v.hint == "Pull over.") advise({});
                        return ok;
                    };
                    scene.lines({{"j.early", .4}, {"s.early2", .8}});
                }, [this](bool) { only = nullptr; });
                scene.then([this] { advise({}); leave(); });
            });
        }
        scene.then([this] {
            if (s.caught) return;
            scene.wait(1);
            scene.then([this] { if (road().farDoor() > .2f) note("[He has left the door open.]"); alone(); });
            scene.then([this] {
                v.screen = Screen::maya;
                v.page = Page::messages;
                advise("There is something of Thursday’s on her phone.");
            });
            scene.until([this] { return s.heard.count("seven") != 0; });
            scene.then([this] { advise({}); });
            scene.wait(.8);
            scene.once("j.find7");
            scene.wait(1);
            scene.once("j.three");
        });
        scene.then([this] {
            if (v.atHill()) return;
            advise("Go on up to the lookout.");
            emit(Kind::route);
            scene.until([this] { return v.atHill(); });
        });
        scene.then([this] {
            s.beat = Beat::lookout;
            music("", 5);
            keep();
            lookout();
        });
    }
    // He turns in his seat, gets out and walks away. Jules looks after him, unless
    // a finger wants to look elsewhere.
    void leave() {
        scene.until([this] { return inside() && slow(); });
        // Against a wall his door does not open.
        scene.until([this, from = -1.]() mutable {
            if (from < 0) from = v.now;
            if (road().farDoorFree() || v.now - from >= 25) return true;
            advise(tight);
            return false;
        });
        scene.then([this] {
            if (v.hint != tight) return;
            advise({});
            scene.until([this] { return inside() && slow(); });
        });
        scene.within(scene.part(), [this] {
            parting = true;
            hold(true);
            lampGoal = 1;
            if (!road().friendly() || !road().farDoorFree()) unseen(); else walksOff();
        }, [this](bool) { hold(false); road().toward({}); });
    }
    void unseen() {
        v.black = true;
        scene.wait(.9);
        scene.then([this] { emit(Kind::effect, "car_door_open", .9f); });
        scene.wait(1.1);
        scene.then([this] {
            carry(false);
            road().sam().remove();
            parting = false;
            if (!s.caught) { v.windowGoal = .7f; return; }
            emit(Kind::effect, "car_door_close", .9f);
            scene.wait(1.2);
            scene.then([this] { lampGoal = 0; });
        });
        scene.then([this] { s.gone = true; keep(); v.black = false; });
    }
    void walksOff() {
        using State = Companion::State;
        auto& sam = road().sam();
        if (sam.state() != State::seated) sam.sit();
        // From the terrace on the hill the way ahead ends at a wall: he goes through
        // the light of the headlamps, round the end of the low wall, and down the road.
        const auto m = road().car();
        const space::V2 c = m.at.plan();
        if (std::hypot(c.x - hillX, c.y - hillY) < 16) {
            const float a = std::hypot(m.y.x, m.y.y), b = std::hypot(m.x.x, m.x.y);
            const space::V2 near{c.x - m.y.x / a * 8 - m.x.x / b * .5f, c.y - m.y.y / a * 8 - m.x.y / b * .5f};
            std::vector<space::V2> way;
            if (road().clear(near) > .5f) way.push_back(near);
            for (auto p : {space::V2{-97, 374}, {-107, 378}, {-122, 384}, {-140, 385}}) way.push_back(p);
            sam.trail(std::move(way));
        }
        sam.getOut(!s.caught, true);
        scene.until([this] {
            if (road().sam().state() != State::gettingOut) return true;
            lookAfter(1.45f);
            return false;
        });
        scene.then([this] {
            if (!s.caught) v.windowGoal = .7f;
            s.gone = true;
            keep();
        });
        // As long as he can be seen, or until Jules drives.
        scene.until([this, from = -1.]() mutable {
            if (from < 0) from = v.now;
            const double u = v.now - from;
            if (u >= 16 || !road().samAt() || (road().throttle() >= .1f && u >= 2.2)) return true;
            if (u > 2.2) hold(false);
            lookAfter(2.3f);
            return false;
        });
        scene.then([this] { if (s.caught) lampGoal = 0; });
    }
    void lookAfter(float most) {
        const auto at = road().samAt();
        if (road().outside() || !world.driving || !at) { road().toward({}); return; }
        const auto eye = road().eye();
        const float a = float(std::remainder(std::atan2(at->x - eye.x, at->y - eye.y) - world.yaw, 2*pi));
        road().toward(space::V2{std::clamp(a, -most, most), -.05f});
    }
    bool distant() {
        const auto at = road().samAt();
        const auto eye = road().eye();
        return !at || std::hypot(at->x - eye.x, at->y - eye.y) > 34;
    }
    // Only when he is far down the road does anything else begin.
    void alone() {
        scene.until([this, from = -1.]() mutable {
            if (from < 0) from = v.now;
            return v.now - from > 40 || distant();
        });
        scene.wait(2);
    }

    // The answers stand there while they can be given: not with nobody in the car
    // to hear them. They come back when Jules does.
    void offer(double dt) {
        const bool can = asking && !answer && inside();
        v.choices = can;
        // Not between the lines of something else.
        const auto q = can && !speech && !small() && !v.playing && v.screen != Screen::maya ? said : std::nullopt;
        if (v.standing.text != (q ? q->text : "")) v.standing = q.value_or(Subtitle{});
        if (asking && !can) v.showing = false;
        if (s.beat != Beat::drive || world.room != Room::street || v.sam != Sam::passenger || parting) { away = 0; wasHint.reset(); return; }
        if (world.driving && !v.atHill() && !v.hint.empty()) {
            const double d = distance(hillX, hillY);
            if (d < 34 && (v.hint.compare(0, 5, "Drive") == 0 || v.hint.compare(0, 8, "Go on up") == 0)) advise(pull);
            else if (d > 60 && v.hint == pull) advise("Go on up to the lookout.");
        }
        if (!world.driving) {
            away += dt;
            if (away > 5 && !wasHint) { wasHint = v.hint; advise(waiting); }
        } else {
            away = 0;
            if (wasHint) {
                if (v.hint == waiting) advise(*wasHint);
                wasHint.reset();
            }
        }
    }

    struct Sight { const char* id; float x, y, far; const char* name; };
    static constexpr Sight sights[] = {
        {"s.tv", 13.4f, 103.8f, 70, "[Harbor TV]"}, {"s.clock", 20, 71, 60, "[The clock on the Flatiron]"},
        {"s.garden", -10, 175, 70, "[The gardens]"}, {"s.hospital", -143, 165, 75, "[St Brannoc’s hospital]"},
        {"s.quay", -60, -25, 60, "[The quay]"}, {"s.market", 54, 26, 55, "[Bell Street market, and its diner]"},
        {"s.fair", 215, 60, 90, "[The funfair]"}
    };
    // Something said by the way. It takes the word at once or not at all, and what
    // breaks it off ends it.
    void remark(const std::string& id, const char* more = nullptr) {
        if (exchanging || speech || small()) return;
        fresh();
        exchanging = true;
        aside.within(Part::remark, [this, id, more] {
            aside.say(id.c_str());
            if (!more) return;
            aside.wait(1.4);
            aside.then([this, more] { if (stopped > 7 && lampGoal > 0) aside.say(more); });
        }, [this, id](bool dropped) {
            exchanging = false;
            spoke = v.now;
            jolt.reset();
            if (dropped) for (const auto& r : sights) if (id == r.id) { s.said.erase(id); keep(); }
        });
    }
    // The conversation has a pedal: how he sits, what he puts up with, and what he
    // says about the places going by.
    void ride(double dt) {
        if ((s.beat != Beat::drive && s.beat != Beat::lookout) || world.room != Room::street || !v.street) return;
        v.lamp += (lampGoal - v.lamp) * float(std::min(1., dt*5));
        const float speed = std::abs(world.speed);
        stood = speed < .4f ? stood + dt : 0;
        v.watching = parting && world.driving && (held || (!distant() && speed < 1));
        // In a corner between walls he may walk for ever: after a while he goes when nobody looks.
        auto& sam = road().sam();
        walks = parting && s.gone && sam.state() == Companion::State::leaving ? walks + dt : 0;
        if (walks > 40 && road().samUnseen()) sam.remove();
        if (parting && s.gone && (sam.done() || sam.state() == Companion::State::away)) { carry(false); parting = false; } // out of sight, and only now
        if (v.sam != Sam::passenger) return;
        const double jerk = std::abs(world.speed - before) / std::max(dt, .001);
        before = world.speed;
        hard = std::max(0., hard + dt * (speed > 23 || jerk > 9 ? 1.6 : -.5));
        soft = speed > 4 && hard < .1 ? soft + dt : 0;
        stopped = speed < .4 ? stopped + dt : 0;
        cruise += (speed - cruise) * float(std::min(1., dt / 6));
        if (speed > 5) rolled = true;
        if (!parting) lampGoal = stopped > 1.2 && world.driving ? 1 : 0;
        // He looks at the road, at the glass, and at Jules when it matters.
        float yaw = 0, pitch = -.08f;
        if (v.clipping) { yaw = .1f; pitch = -.22f; }
        else if (lampGoal > 0) { yaw = .75f; pitch = -.05f; }
        else if (speech && speech->who == "Jules") { yaw = .6f; pitch = 0; }
        else if (speech && speech->who == "Sam") { yaw = .22f; pitch = -.04f; }
        else if (std::fmod(v.now, 17) < 9) { yaw = -.8f; pitch = -.03f; }
        v.faceYaw += (yaw - v.faceYaw) * float(std::min(1., dt*1.6));
        v.facePitch += (pitch - v.facePitch) * float(std::min(1., dt*1.6));
        // What he hears on the recording goes through him, and stays a while.
        if (v.clipping) { v.heardAt = v.now; struckBy = 1; }
        else if (v.now - v.heardAt > 6) struckBy = v.heardAt < 0 ? 0 : std::max(asking || exchanging ? .45f : .25f, struckBy - float(dt) / 30);
        v.grief += (struckBy - v.grief) * float(std::min(1., dt * (struckBy > v.grief ? 1.1 : .5)));
        // Whatever he has to say by the way waits for a silence that belongs to
        // nobody, and is let go if its moment passes.
        if (s.beat != Beat::drive || !aboard() || parting || exchanging || speech || small() || v.now - blow <= 2) return;
        if (hard > 2.2) {
            hard = 0;
            if (upset < 3 && v.now - spoke > 4) {
                static constexpr const char* all[] = {"s.hard1", "s.hard2", "s.hard3"};
                remark(all[upset++]);
            }
            return;
        }
        if (v.now - spoke <= 7) return;
        auto mark = [this](const char* id) { s.said.insert(id); keep(); remark(id); };
        const float left = far();
        if (stopped > 7 && rolled && !saidStop && left > 90 && !road().queuing()) {
            saidStop = true;
            remark("s.stop", "s.light");
            return;
        }
        if (soft > 50 && !s.said.count("s.gentle")) { mark("s.gentle"); return; }
        nearest = std::min(nearest, left);
        if (left > nearest + 320 && left > 300 && speed > 6 && !s.said.count("s.away")) { mark("s.away"); return; }
        // Only what is in the windscreen, and the screen says what it is.
        for (const auto& r : sights) {
            const double d = distance(r.x, r.y);
            const double way = std::remainder(std::atan2(r.x-world.x, r.y-world.y) - world.yaw - world.look, 2*pi);
            if (s.said.count(r.id) || d <= 6 || d >= r.far || std::abs(way) >= .5) continue;
            note(r.name, 4);
            mark(r.id);
            return;
        }
    }
    // The car was in a crash, m/s. Hard enough, and it breaks into whatever is being
    // said; then that goes on.
    bool struck(double k) {
        if (s.beat != Beat::drive || k <= 4 || !aboard() || parting) return false;
        blow = v.now;
        hard = std::max(hard, 1.);
        if (exchanging) {
            if (k <= 7 || v.now - cried <= 14) return false;
            cried = v.now;
            jolt = v.now;
            return true;
        }
        if (speech || small() || v.now - cried <= 10) return false;
        cried = v.now;
        remark(cry(++cries));
        return true;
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
                v.subtitle = {m.who, m.text, m.who.empty() ? "" : "take 7"};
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
    // 6. The lookout.
    void lookout() {
        scene.then([this] { if (!parting) carry(false); v.black = false; });
        scene.wait(1);
        scene.then([this] { alone(); });
        scene.then([this] {
            if (v.t < 1000) v.t = 1000;
            v.screen = Screen::maya;
            v.page = Page::tape;
        });
        scene.wait(1.4);
        scene.once("j.alone");                                  // the rest of it is what they are looking at
        scene.then([this] { advise("Two hours. The rest of it is nearly flat."); });
        scene.until([this] { return s.heard.count("chair") != 0; });
        scene.then([this] { advise({}); });
        scene.until([this] { return !v.dragging && v.t >= maya.ring + .55; });
        scene.then([this] {                                     // out, in the middle of the ring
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
        scene.then([this] { chosen = false; v.closing = true; });
        scene.until([this] { return chosen; });
        scene.then([this] {
            v.closing = false;
            music("", .5f);
            if (parting) { carry(false); parting = false; }
            road().whole();
        });
        scene.wait(.8);
        scene.then([this] {
            music("score_end", .1f);
            ending = v.black = false;
            road().own(false);
            advise("The city stays open. Drive anywhere.");
        });
        scene.wait(9);
        scene.then([this] { advise({}); });
    }

    bool act(Action action, double value) {
        if (action == Action::goOn) { if (v.closing) chosen = true; return v.closing; }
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
            if (v.hint == "Wind the window down.") advise({});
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
            if(aside.busy() || exchanging || soundBusy() || v.line!=Line::idle || v.black || v.incoming || v.choices ||
               v.playing || v.knowing || v.screen==Screen::maya)return false;
            if(s.beat==Beat::car && !s.said.count("x.horn")){
                aside.wait(.5);aside.once("x.horn");return true;
            }
            if(s.beat==Beat::drive && v.sam==Sam::passenger && !s.said.count("s.horn")){
                s.said.insert("s.horn");keep();
                remark("s.horn");return true;
            }
            return false;
        case Action::doorStuck: {
            // The door takes the place of whatever else is said by the way, and ends a call; a line of the scene is let finish.
            if (s.beat == Beat::after) return false;
            const bool news = !s.said.count("j.lift");
            fresh().once("j.lift");
            return news;
        }
        case Action::fire:
        case Action::marks:
        case Action::seats: {
            if (s.beat == Beat::after || v.line != Line::idle || aside.busy() || exchanging || soundBusy()) return false;
            if (action == Action::seats) aside.say("j.seats");
            else {
                auto id = action == Action::fire ? "j.fire" : "j.marks";
                if (s.said.count(id)) return false;
                fresh().once(id);
            }
            return true;
        }
        case Action::enter:
            if (entered || (!s.declined && s.beat != Beat::after)) return false;
            entered = true;
            v.screen = Screen::none;
            advise({});
            if (s.beat == Beat::car) {
                v.window = false;
                hangUp();
                s.beat = Beat::marlow;
                keep();
            }
            if (s.beat == Beat::marlow) { scene.stop(); marlow(true); }
            return true;
        case Action::outside:
            if (!entered) return false;
            entered = false;
            v.torch = false;
            if (s.beat == Beat::marlow) {
                scene.stop();
                advise("The Marlow is where her phone is.");
            } else if (s.beat == Beat::after) advise({});
            // Somebody who has had enough of the booth walks on into the street, whatever they heard of the recording.
            if (s.beat == Beat::booth) s.beat = Beat::street;
            if (s.beat == Beat::street) {
                s.down = true;
                keep();
                if (!across) {
                    // Left somewhere else in the city, it waits where the two of them come out.
                    const auto c = road().car().at;
                    if (std::hypot(c.x, c.y + 4.5f) > 30) road().park({6, -4.5f});
                    scene.stop();
                    street();
                }
            }
            return true;
        case Action::pickup:
            if (s.beat == Beat::booth && world.room == Room::upstairs) { pickUp(); return true; }
            if (s.beat != Beat::marlow || !s.dark || world.room != Room::upstairs) return false;
            scene.stop();
            s.beat = Beat::booth;
            keep();
            booth(true);
            return true;
        case Action::birthday:
            if(v.screen!=Screen::maya || !v.canGiveUp())return false;
            fresh();
            v.knowing=true; v.digits.clear();
            aside.wait(.5);
            for(char c:std::string(passcode)){
                aside.then([this,c]{v.digits+=c;emit(Kind::effect,"ui_key",.3f);});
                aside.wait(.42);
            }
            aside.then([this]{open();});
            return true;
        case Action::digit:
        case Action::erase:
            // In the booth, or later, for whoever took it along still locked.
            if (v.screen != Screen::maya || s.unlocked || v.knowing) return false;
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
            if (!s.unlocked || v.screen != Screen::maya || talking() || v.clipping) return false;
            pauseTape();
            emit(Kind::line, "take_spoken").end = 11;
            seven = v.now;
            takeSeven();
            return true;
        case Action::seek:
        case Action::drop:
        case Action::jump:
        case Action::toggle:
            if (!s.unlocked || v.screen != Screen::maya || seven >= 0) return false;
            if (!v.tapeOpen()) {
                if (action == Action::toggle && !talking()) aside.say("j.notnow");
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
            if (!v.choices || v.screen == Screen::jules || (v.screen != Screen::none && (action == Action::go || action == Action::press))) return false;
            if (action == Action::play && !v.showing) { v.showing = true; return true; }
            if (action == Action::cancel && v.showing) { v.showing = false; return true; }
            if (action == Action::show && v.showing) {
                for (auto e : v.exhibits()) {
                    if (int(e) != value) continue;
                    exhibit = e;
                    answer = Action::play;
                    v.choices = v.showing = false;
                    return true;
                }
            } else if (!v.showing && (action == Action::go || action == Action::press)) {
                answer = action;
                v.choices = false;
                return true;
            }
            return false;
        // A kerb, a landing, somebody's bumper: nothing to say about, but nobody
        // begins to speak just then.
        case Action::bump:
            if (s.beat != Beat::drive || value <= .6) return false;
            blow = v.now;
            return true;
        case Action::struck: return struck(value);
        case Action::refuse:                                    // it is not the time
            if (talking() || v.now - refused < 5) return false;
            refused = v.now;
            aside.say("j.notnow");
            return true;
        case Action::greeting:                                  // her voicemail's own words
            if (talking()) return false;
            pauseTape();
            aside.say("vm");
            return true;
        case Action::goOn:
        case Action::answer: return false;
        }
        return false;
    }

    void tick(double dt) {
        v.now += dt;
        if (v.now >= noteEnd) v.caption.clear();
        aside.tick();
        scene.tick();
        offer(dt);
        tips(dt);
        talk();
        takeSeven();
        tape(dt);
        v.speaking = talking();
        ride(dt);
        score();
        v.glow += (glowGoal - v.glow) * float(std::min(1., dt*1.6));
        v.swing = .62f * float(std::pow(std::max(0., 1 - (v.now-settle)/4.6), 1.7));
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
        // The thing answers at once. Then Jules, if there is anything left to say
        // about it and nobody else is talking.
        if(!script->touched.empty())script->unnote(script->touched.c_str());
        script->touched=item.caption;
        const bool quiet=s.beat!=Beat::after && !script->aside.busy() && !script->exchanging && !script->soundBusy() &&
            line==Line::idle && !incoming && !playing && !black && !knowing && !choices && screen!=Screen::maya;
        const char* id="";
        if(quiet)id=*item.after && s.heard.count(item.after)?item.late:
                    *item.first && !s.said.count(item.first)?item.first:item.second;
        if(!*id || s.said.count(id)){
            if(!script->speech)script->note(item.caption,2.4);
            return;
        }
        script->aside.wait(item.pause);
        // The story may have had something to say first. This will keep.
        script->aside.then([this,id]{if(!script->soundBusy() && !script->exchanging)script->aside.once(id);});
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
// Her phone, while it is locked, is picked up off the desk like anything else.
bool Story::canPhone() const {
    return !black && !incoming && (s.beat == Beat::car || (s.beat == Beat::marlow && !s.dark) || s.unlocked);
}
bool Story::canGiveUp() const { return tries >= 4 && !s.unlocked && !knowing; }
bool Story::hasTorch() const {
    return script && script->world.room != Room::street &&
           ((s.beat == Beat::marlow && !s.dark) || s.unlocked || s.beat == Beat::after);
}
bool Story::still() const { return screen == Screen::maya || menu || black || showing; }
// By the wall, where the whole city lies below. Whoever stays on the road up there
// is told of it once, and is not made to.
bool Story::atHill() const {
    if (!script || script->world.room != Room::street) return false;
    const auto& w = script->world;
    const double d = script->distance(hillX, hillY);
    if (!w.driving) return d < 38;
    return (d < 16 && w.y < 378 && std::abs(w.speed) < 1.2f) || (d < 38 && script->stood > 14);
}
double Story::reach() const {
    if (s.beat == Beat::booth) return 1000;
    return s.beat == Beat::lookout || s.beat == Beat::after ? maya.length : 0;
}
// What there is to hold up to him. What he has answered already is not offered again.
std::vector<Exhibit> Story::exhibits() const {
    std::vector<Exhibit> all;
    if (!s.said.count("s.p912") || (script && script->asked == Statement::desk)) all.push_back(Exhibit::fall);
    if (s.heard.count("back") && !s.said.count("s.p913")) all.push_back(Exhibit::back);
    if (!s.caught) all.push_back(Exhibit::speakers);
    if (!s.said.count("j.b.play")) all.push_back(Exhibit::messages);
    if (!script || !script->voiced) all.push_back(Exhibit::voicemail);
    return all;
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
                            "It’s locked with four numbers: a birthday, but not hers. Yours is chalked on the door frame by the balcony, month and day. Put the phone down and look.";
    case Beat::street: return "Sam is across the road from the Marlow.";
    case Beat::drive:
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
    out << "Voicemail2 " << int(s.beat) << ' ' << s.battery << ' ' << s.calls << ' '
        << s.rang << ' ' << s.declined << ' ' << s.crossed << ' ' << s.dark << ' ' << s.unlocked << ' '
        << s.caught << ' ' << s.gone << ' ' << s.rode << ' ' << s.down << ' ' << std::setprecision(17) << t;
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
          >> state.rode) || (id != "Voicemail1" && id != "Voicemail2") ||
        // The first kind of save did not say whether they were out of the cinema again.
        !(id == "Voicemail2" ? bool(in >> state.down) : (state.down = beat >= int(Beat::street), true)) ||
        !(in >> state.t) || beat < 0 || beat > int(Beat::after) ||
        state.battery < 0 || state.battery > 6 || state.calls < 0 || state.calls > 1000000 ||
        !std::isfinite(state.t) || state.t < 0 || state.t > maya.length) return false;
    state.beat = Beat(beat);
    if (!(in >> n) || n < 0 || n > 5) return false;
    for (int i = 0; i < n; ++i) {
        if (!(in >> id) || (id != "fall" && id != "back" && id != "speakers" && id != "chair" && id != "seven") ||
            !state.heard.insert(id).second) return false;
    }
    if (!(in >> n) || n < 0 || size_t(n) > voices.size() + 1) return false;
    for (int i = 0; i < n; ++i) {
        if (!(in >> id) || (!voices.count(id) && id != "vm.marlow") || !state.said.insert(id).second) return false;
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
        (state.beat < Beat::drive && (state.rode || state.caught || state.gone || !state.done.empty())) ||
        (state.beat < Beat::street && state.down) || (state.beat > Beat::street && !state.down) ||
        (state.beat < Beat::lookout && (state.t > 1000 || state.heard.count("chair"))) ||
        (state.beat >= Beat::lookout && !state.gone)) return false;
    start(std::move(state));
    return true;
}

} // namespace story
