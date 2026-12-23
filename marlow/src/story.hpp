#pragma once

#include <algorithm>
#include <functional>
#include <memory>
#include <optional>
#include <set>
#include <string>
#include <vector>
#include "companion.hpp"

namespace story {

enum class Beat { car, marlow, booth, street, drive, lookout, after };
enum class Screen { none, jules, maya };
enum class Page { tape, messages };
enum class Line { idle, calling, declined };
// How hard a knock is felt in the car, 0 to 1: from a blow and a landing, in m/s.
inline double knock(double blow, double landing) {
    return std::max(blow > .25 ? std::min(1., .2 + blow * .12) : 0., std::min(.8, landing * .3));
}
enum class Feel { none, soft, warning, error }; // how the phone in the hand shakes
enum class Side { left = -1, ahead = 0, right = 1 };
enum class Statement { message, right, happy, desk };
enum class Exhibit { fall, back, speakers, messages, voicemail };
enum class Room { street, lobby, upstairs };
enum class Sam { none, waiting, looking, passenger };
enum class Spawn { car, entrance, landing, booth, street, drive, lookout, free };
enum class Action {
    phone, call, wind, hangUp, torch, doorStuck, enter, seats, fire, marks, pickup, outside,
    digit, erase, birthday, seek, drop, toggle, jump, answer, messages, tape, playSeven,
    go, press, play, show, cancel, bump, struck, horn, goOn, refuse, greeting
};

// Coordinates of player (car when driving), metres. yaw=0 faces +Y, look is
// the driver's relative yaw. Room changes are reported by the host.
struct World {
    float x = 0, y = 0, z = 0, yaw = 0, speed = 0, look = 0;
    bool driving = false;
    Room room = Room::street;
    bool paused = false;
};
// The street and the car around the story, as it asks them in Slice.swift. The
// host answers for the real city; what is told here happens at once.
struct Street {
    virtual ~Street() = default;
    virtual Companion& sam() = 0;
    virtual void passenger(bool there) = 0;     // somebody belongs in the seat beside the wheel
    virtual bool friendly() const { return body::samReady; } // his walking body is there
    virtual float dark() const { return 0; }    // 1: nothing to be seen of the city yet
    virtual float blend() const { return 1; }   // from the pavement into the seat
    virtual bool seated() const = 0;            // behind the wheel, with the door shut
    virtual bool samSits() const = 0;
    virtual std::optional<space::V3> samAt() const = 0; // while he is on his feet
    virtual bool samUnseen() const = 0;
    virtual bool outside() const { return false; }      // the car is looked at from behind
    virtual float seatBearing() const { return 0; }     // where his seat is then, radians to the right
    virtual space::V3 eye() const = 0;
    virtual space::Frame car() const = 0;
    virtual float throttle() const { return 0; }
    virtual float farDoor() const { return 0; }
    virtual bool farDoorFree() const { return true; }
    virtual bool boardable() const { return true; }
    virtual bool queuing() const { return false; }      // a reason to stand still
    virtual float left() const { return 0; }            // metres on the marked way to the lookout, 0 without one
    virtual float clear(space::V2) const { return 5; }
    virtual void hold(bool) = 0;                // the car stands, whatever the feet do
    virtual float height(space::V2) const { return 0; }
    virtual void sit() = 0;                     // Jules, at the wheel
    virtual void park(space::V2 near) = 0;      // the car, at the kerb there
    virtual void right() = 0;                   // to a free place at the kerb, on its wheels
    virtual void toward(std::optional<space::V2>) {}    // where Jules looks: from the way ahead to the right, and up
    virtual void whole() = 0;                   // the car mended, its doors shut, at the lookout, with Jules in it
    virtual void shutDoors() {}                 // of the theatre, behind them
    virtual void own(bool) {}                   // only through Jules's own eyes
};

// Who is speaking, and as part of what (Talk.swift). none: by themselves. talk:
// inside one, a question and all that follows from it. remark: something said by
// the way. cry: what a crash gets out of him.
enum class Part { none, talk, remark, cry };
// For the tests. at: seconds into the line. opened, closed: a whole talk.
struct Heard {
    enum What { began, ended, cut, dropped, opened, closed } what;
    std::string id;
    double at;
    Part part;
};
// They have a lot to say: past the clock and Harbor TV, down through the market to
// the water, along the coast by the funfair, and up the hill from its far side.
constexpr space::V2 scenic[] = {{-45, 24}, {105, 150}, {140, 105}, {92, 62}, {48, 20}, {100, -15}, {262, 110}, {100, 349}};
constexpr float samX = -11.4f, samY = -26.2f, hillX = -95.9f, hillY = 389.3f;

struct Saved {
    Beat beat = Beat::car;
    int battery = 6, calls = 0;
    bool rang = false, declined = false, crossed = false, dark = false, unlocked = false;
    std::set<std::string> heard, said;
    std::set<Statement> done;
    bool caught = false, gone = false, rode = false;
    bool down = false;          // out of the cinema again, with the phone
    double t = 0;
};
struct Subtitle {
    std::string who, text;
    // What the voice comes out of when it is not the person: a phone, a recording.
    std::string on = {};
    std::string name() const { return who.empty() || on.empty() ? who : who + ", " + on; }
};
struct Mark { double at, to; std::string who, text; };
struct Recording {
    double start, length, ring;
    std::vector<Mark> subtitles;
    std::vector<float> wave;
    std::string clock(double t) const;
    Subtitle line(double t) const;
};
const Recording& recording();
struct Bubble { bool mine; std::string text, time; };
struct Thread { std::string title; std::vector<Bubble> bubbles; };
const std::vector<Thread>& threads();

enum class Kind { spawn, route, save, voice, effect, score, line, ring, hangUp, tape, pauseTape };
struct Event {
    Kind kind;
    std::string name; // audio stem, empty score fades to silence; tape = "recording"
    Spawn spawn = Spawn::car;
    double start = 0, end = 0; // seconds, end=0 plays to EOF
    float gain = 1, pan = 0, fade = 0;
    bool scenic = false;        // a route: the long way round, by the places in `scenic`
    bool over = false;          // a voice: the last line's tail goes on under this one
};

// Host reads the current view after update/act, then drains takeEvents().
// All times use gameplay seconds. Empty caption/subtitle.text = no text.
struct View {
    Saved s;
    Screen screen = Screen::none;
    Page page = Page::tape;
    Line line = Line::idle;
    Subtitle subtitle, standing;
    std::string caption, digits;
    std::string hint;           // what is to be done now
    std::string tip;            // the same as the glass shows it: once, for a while, and never over anything said
    int ripples = 0, tries = 0;
    Feel feel = Feel::none; // for the host to take
    Side side = Side::ahead;
    bool window = false, wound = false, black = true, title = false;
    bool closing = false;       // the last card, with its two ways on
    bool watching = false;      // he gets out and goes, and there is nothing to do but look after him
    bool incoming = false, picked = false, choices = false, showing = false;
    Statement statement = Statement::message;
    bool playing = false, knowing = false, menu = false, dragging = false, racing = false;
    double now = 0, t = 0;
    bool torch = false;
    float glow = 0, swing = 0, lamp = 0, windowGoal = 0;
    Sam sam = Sam::none;
    std::string voice; // who speaks now: the line's ID
    // His face: which line, when its sound began or would have, had it been said
    // from the start, where it was taken up, and when it was broken off (Lips.Talk).
    struct Lips { std::string id; double zero = 0, from = 0, cut = -1; } lips;
    float grief = 0;    // what he heard on the recording, still in his face
    bool clipping = false;      // a piece of the recording, out loud in the car
    bool speaking = false;      // somebody talks, or is in the middle of it
    double heardAt = -99;
    float pan = 0, loud = 1, jaw = 0, round = 0, faceYaw = 0, facePitch = 0;
};

class Story : public View {
public:
    Story();
    ~Story();
    Story(const Story&) = delete;
    Story& operator=(const Story&) = delete;

    void begin();
    bool restore(const std::string& saved);
    std::string serialize() const;
    void update(double dt, const World& world);
    // digit=0..9, seek=seconds (then drop), jump=+/-1, show=int(Exhibit), bump=severity.
    // enter/outside report actual doorway crossings, pickup is the booth phone.
    // struck=m/s, a crash of our own car.
    bool act(Action action, double value = 0);
    void examine(const char* key);
    std::vector<Event> takeEvents();
    bool canCall() const;
    bool canPhone() const;
    bool hasTorch() const;
    bool still() const;
    bool atHill() const;
    double reach() const;
    bool tapeOpen() const { return reach() > 0; }
    std::vector<Exhibit> exhibits() const;
    std::string what() const;
    Street* street = nullptr;       // set before begin() or restore()
    std::function<void(const Heard&)> heard;
    // After four wrong tries the player may hand the passcode to Jules.
    bool canGiveUp() const;

private:
    struct Script;
    std::unique_ptr<Script> script;
    void start(Saved state);
};

} // namespace story
