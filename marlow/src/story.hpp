#pragma once

#include <algorithm>
#include <memory>
#include <set>
#include <string>
#include <vector>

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
    go, press, play, show, cancel, bump, horn
};

// Coordinates of player (car when driving), metres. yaw=0 faces +Y, look is
// the driver's relative yaw. Room changes are reported by the host.
struct World {
    float x = 0, y = 0, z = 0, yaw = 0, speed = 0, look = 0;
    bool driving = false;
    Room room = Room::street;
    bool paused = false;
};
constexpr float samX = -11.4f, samY = -26.2f, hillX = -95.9f, hillY = 389.3f;

struct Saved {
    Beat beat = Beat::car;
    int battery = 6, calls = 0;
    bool rang = false, declined = false, crossed = false, dark = false, unlocked = false;
    std::set<std::string> heard, said;
    std::set<Statement> done;
    bool caught = false, gone = false, rode = false;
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
};

// Host reads the current view after update/act, then drains takeEvents().
// All times use gameplay seconds. Empty caption/subtitle.text = no text.
struct View {
    Saved s;
    Screen screen = Screen::none;
    Page page = Page::tape;
    Line line = Line::idle;
    Subtitle subtitle, standing;
    std::string caption, hint, digits;
    int ripples = 0, tries = 0;
    Feel feel = Feel::none; // for the host to take
    Side side = Side::ahead;
    bool window = false, wound = false, black = true, title = false;
    bool incoming = false, picked = false, choices = false, showing = false;
    Statement statement = Statement::message;
    bool playing = false, knowing = false, menu = false, dragging = false, racing = false;
    double now = 0, t = 0, clipTime = 0, clipEnd = 0;
    bool torch = false;
    float glow = 0, swing = 0, lamp = 0, windowGoal = 0;
    Sam sam = Sam::none;
    std::string voice; // speaker ID, Sam starts at voiceTime=-.35 in the car
    double voiceTime = 0;
    std::string broken; // the line a player cut short, whose face still has to settle
    double brokenAt = 0, brokenTime = 0;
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
    // After four wrong tries the player may hand the passcode to Jules.
    bool canGiveUp() const;

private:
    struct Script;
    std::unique_ptr<Script> script;
    void start(Saved state);
};

} // namespace story
