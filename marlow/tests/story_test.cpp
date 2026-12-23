// Exercise only the inputs and view a real host can use. No injected beats or
// unlocked flags. Every automatic checkpoint encountered must be loadable.
#include "story.hpp"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <functional>
#include <iostream>
#include <limits>
#include <vector>

using namespace story;
#define CHECK(test) do { if (!(test)) { std::cerr << "line " << __LINE__ << ": " #test "\n"; std::exit(1); } } while (false)

namespace {
int saves = 0;
// A flat, empty town with the car in it, and Sam himself, as he walks in the game.
struct Town : Street {
    const World& world;
    Companion him;
    space::Frame place{{1, 0, 0}, {0, 1, 0}, {0, 0, 1}, {6, -20, 0}};
    std::vector<std::string> doors;
    bool aboard = false, friends = true, free = true;
    double sat = 0;
    int put = 0, whole_ = 0;
    std::optional<space::V2> way;
    explicit Town(const World& w) : world(w) {
        him.onSound = [this](const char* n, space::V3) { if (std::string(n) != "step") doors.push_back(n); };
    }
    Companion& sam() override { return him; }
    void passenger(bool there) override { aboard = there; }
    bool friendly() const override { return friends; }
    float blend() const override { return float(std::min(1., sat)); }
    bool seated() const override { return world.driving && sat >= 1; }
    bool samSits() const override { return aboard && (him.state() == Companion::State::seated || him.state() == Companion::State::away); }
    std::optional<space::V3> samAt() const override {
        if (!him.bodied()) return {};
        return space::V3{him.at().x, him.at().y, 0};
    }
    bool samUnseen() const override { return false; }
    space::V3 eye() const override { return {world.x, world.y, 1.6f}; }
    space::Frame car() const override { return place; }
    float farDoor() const override { return him.doorOpen(); }
    bool farDoorFree() const override { return free; }
    void hold(bool) override {}
    void sit() override { sat = 1; }
    void park(space::V2) override { ++put; }
    void right() override { ++put; }
    void toward(std::optional<space::V2> w) override { way = w; }
    void whole() override { ++whole_; }
    void step(float dt) {
        if (world.driving) {
            const float c = std::cos(world.yaw), n = std::sin(world.yaw);
            place = {{c, -n, 0}, {n, c, 0}, {0, 0, 1}, {world.x, world.y, 0}};
        }
        sat = world.driving ? sat + dt : 0;
        Companion::World w;
        w.car = place;
        w.jules = {world.x, world.y};
        w.eye = eye();
        w.clock = clock += dt;
        w.driving = world.driving;
        w.clear = [](space::V2) { return space::Clear{5, {}}; };
        w.height = [](space::V2) { return 0.f; };
        him.step(dt, w);
    }
    float clock = 0;
};
struct Run {
    Story game;
    World world;
    Town town{world};
    std::vector<Heard> lines;
    std::string talking;
    int depth = 0;
    Run() {
        body::samReady = true;
        game.street = &town;
        // One voice at a time, whatever happens; and a talk is closed before the next is opened.
        game.heard = [this](const Heard& h) {
            lines.push_back(h);
            if (h.what == Heard::began) { CHECK(talking.empty()); talking = h.id; }
            else if (h.what == Heard::opened) { CHECK(depth == 0); ++depth; }
            else if (h.what == Heard::closed) { CHECK(depth == 1); --depth; }
            else if (h.id == talking) talking.clear();
        };
    }
    int times(Heard::What what, const std::string& id) const {
        return int(std::count_if(lines.begin(), lines.end(), [&](const auto& h) { return h.what == what && h.id == id; }));
    }
    std::vector<Event> events;
    std::string beforeDrive;
    double frame = .05;

    void drain() {
        for (const auto& e : game.takeEvents()) {
            if (e.kind == Kind::save) {
                Story check;
                CHECK(check.restore(game.serialize()));
                CHECK(check.s.beat == game.s.beat);
                CHECK(check.s.said == game.s.said);
                CHECK(check.serialize() == game.serialize());
                CHECK(check.s.heard == game.s.heard);
                CHECK(check.s.done == game.s.done);
                ++saves;
            }
            events.push_back(e);
        }
    }
    void tick(double seconds) {
        for (double left = seconds; left > 1e-9; left -= .05) {
            const double dt = std::min(.05, left);
            if (!world.paused && !game.menu) town.step(float(dt));
            game.update(dt, world);
        }
        drain();
    }
    void until(const char* label, const std::function<bool()>& ready, double seconds = 80) {
        for (double t = 0; !ready() && t < seconds; t += frame) tick(frame);
        if (!ready()) {
            std::cerr << "Timed out waiting for " << label << " at " << game.now << "s"
                      << " beat " << int(game.s.beat) << ", hint " << game.hint << ", voice " << game.voice
                      << ", tape " << game.t << ", last event " << events.back().name << "\n";
            std::exit(1);
        }
    }
    void act(Action a, double value = 0) {
        if (!game.act(a, value)) {
            std::cerr << "Action " << int(a) << " rejected at " << game.now << "s\n";
            std::exit(1);
        }
        drain();
    }
    bool heard(const std::string& name) const {
        return std::any_of(events.begin(), events.end(), [&](const auto& e){ return e.name == name; });
    }
    int count(const std::string& name) const {
        return int(std::count_if(events.begin(), events.end(), [&](const auto& e){ return e.name == name; }));
    }
    bool clip(double a, double b) const {
        return std::any_of(events.begin(), events.end(), [&](const auto& e){
            return e.kind == Kind::tape && e.start == a && e.end == b;
        });
    }
    void checkpoint(Spawn spawn) {
        const auto save = game.serialize();
        CHECK(!game.restore(save + " trailing-garbage"));
        CHECK(!game.restore(save.substr(0, save.size() - 1)));
        CHECK(game.serialize() == save);
        talking.clear(); depth = 0; // a game that is put away does not say that it stops
        town.him.remove();
        CHECK(game.restore(save));
        const size_t n = events.size();
        drain();
        CHECK(n < events.size() && events[n].kind == Kind::spawn && events[n].spawn == spawn);
        tick(.1);
    }

    void opening(bool reload) {
        world = {3, -4.5f, 1, 0, 0, 0, true};
        game.begin();
        drain();
        CHECK(game.black && game.still());
        CHECK(!game.act(Action::call));
        CHECK(events.front().kind == Kind::spawn && events.front().spawn == Spawn::car);
        tick(2);
        CHECK(heard("line_ringing") && game.subtitle.text == "[You are calling Maya.]" && game.subtitle.name().empty());
        world.paused = true;
        const auto frozen = game.now;
        tick(200);
        CHECK(game.now == frozen && !heard("vm"));
        world.paused = false;
        until("her greeting", [&] { return !game.subtitle.who.empty(); });
        CHECK(game.subtitle.name() == "Maya, voicemail");
        until("Jules's phone", [&] { return game.hint == "Call her."; });
        CHECK(heard("vm") && heard("line_beep"));
        CHECK(game.canPhone() && game.screen == Screen::jules && game.canCall());
        CHECK(!game.act(Action::enter));
        act(Action::call);
        CHECK(game.s.calls == 1 && game.s.battery == 5);
        CHECK(!game.act(Action::call));
        if (reload) {
            tick(7);
            CHECK(game.window && game.s.rang);
            act(Action::hangUp);
            CHECK(game.canCall());
            checkpoint(Spawn::car);
            act(Action::call);
        }
        until("window", [&] { return game.window; });
        CHECK(heard("ring_0_street") && game.caption == "[A phone is ringing inside the Marlow.]");
        act(Action::wind);
        CHECK(game.wound);
        until("declined", [&] { return game.s.declined; });
        CHECK(game.line == Line::declined && heard("j.inside") && game.feel == Feel::error);
        until("doors", [&] { return game.hint.find("doors") != std::string::npos; });
        tick(5);
        CHECK(heard("j.who") && !heard("j.key") && heard("score_car") && game.screen == Screen::none);
        // The horn gets a word out of Jules, but not with her phone before their eyes.
        until("quiet", [&] { return game.voice.empty() && !game.speaking; });
        for (bool* busy : {&game.playing, &game.knowing}) { *busy = true; CHECK(!game.act(Action::horn)); *busy = false; }
        game.screen = Screen::maya; CHECK(!game.act(Action::horn)); game.screen = Screen::none;
        if (reload) { act(Action::horn); CHECK(!game.act(Action::horn)); tick(4); CHECK(heard("x.horn")); }
        world.driving = false;
        until("key", [&] { return heard("keys_1"); });
        CHECK(game.caption == "[Keys.]");
        until("key line", [&] { return heard("j.key") && game.voice.empty(); });
        act(Action::doorStuck);
        tick(6);
        CHECK(heard("j.lift"));
        CHECK(!game.act(Action::doorStuck));
    }
    // The door is tried while she rings: that ends the call, and Jules says it all the same.
    void tried() {
        act(Action::phone); act(Action::call); tick(2);
        CHECK(game.line == Line::calling);
        act(Action::doorStuck);
        CHECK(game.line == Line::idle);
        tick(6);
        CHECK(heard("j.lift") && game.canCall());
    }
    void rooms(bool reload) {
        world = {0, 1.5f, 1.6f};
        world.room = Room::lobby;
        act(Action::enter);
        tick(.7);
        CHECK(game.s.beat == Beat::marlow && game.torch && game.hasTorch() && game.swing > 0 && !game.window);
        CHECK(!game.act(Action::pickup));
        until("lobby hello", [&] { return game.s.crossed; });
        CHECK(heard("j.hello") && game.swing == 0);
        if (reload) {
            checkpoint(Spawn::entrance);
            tick(1);
            CHECK(!game.black && game.hint == "Call her, and follow the ring.");
            act(Action::outside); world.room = Room::street; tick(1);
            CHECK(!game.hasTorch() && game.s.beat == Beat::marlow);
            act(Action::enter); world.room = Room::lobby; tick(1);
            act(Action::fire);
            tick(8);
            CHECK(!game.act(Action::fire));
            act(Action::seats);
            tick(4);
            CHECK(heard("j.seats") && heard("j.fire"));
        }
        act(Action::torch);
        CHECK(!game.torch);
        act(Action::phone); act(Action::call); tick(2);
        CHECK(game.side == Side::right && heard("ring_1_lobby"));
        act(Action::phone);
        CHECK(game.screen == Screen::none);
        world = {6.6f, 4, 3, 0, 0, 0, false, Room::upstairs};
        tick(9);
        CHECK(heard("ring_2_stairs") && heard("score_stairs_2") && heard("j.where"));
        CHECK(game.hint == "Higher. Call again if you lose it.");
        world.z = 6;
        tick(6);
        CHECK(heard("ring_3_landing") && heard("score_stairs_3"));
        world = {5.85f, 6.78f, 7.6f, 0, 0, 0, false, Room::upstairs};
        until("battery", [&] { return game.s.dark; });
        CHECK(!game.canPhone() && !game.hasTorch() && game.s.battery == 0 && game.line == Line::idle);
        CHECK(!game.act(Action::call));
        until("glow", [&] { return game.glow > .8; });
        CHECK(heard("j.battery") && heard("phone_buzz"));
        if (reload) { checkpoint(Spawn::landing); tick(2); }
        act(Action::marks);
        tick(10);
        CHECK(heard("j.marks"));
        world.x = -7.8f;
        tick(.2);
        act(Action::pickup);
        CHECK(game.screen == Screen::maya && game.still() && game.s.beat == Beat::booth);
        until("name", [&] { return heard("j.name") && game.voice.empty(); });
    }
    void pass(bool assisted) {
        if (assisted) {
            checkpoint(Spawn::booth);
            CHECK(game.screen == Screen::none && game.hint == "It’s locked. Four numbers.");
        } else act(Action::phone);
        // Locked, it is a thing on the desk, not a phone in the pocket.
        CHECK(!game.canPhone());
        act(Action::pickup);
        CHECK(!game.act(Action::digit, -1));
        CHECK(!game.act(Action::digit, .6));
        act(Action::digit, 8);
        act(Action::erase);
        CHECK(!game.act(Action::erase));
        for (int n : {1, 2, 3, 4}) act(Action::digit, n);
        CHECK(!game.act(Action::digit, 8));
        until("retry", [&] { return heard("j.hers"); });
        // The next try cuts Jules off, as in Swift.
        CHECK(game.tries == 1 && !game.s.unlocked && heard("j.pass") && heard("j.hers"));
        for (int n : {0, 9, 2, assisted ? 7 : 8}) act(Action::digit, n);
        if(assisted){
            until("retry two",[&]{return game.tries==2;});
            CHECK(game.hint.find("month, then day")!=std::string::npos);
            CHECK(!game.act(Action::birthday));
            for(int i=3;i<=4;i++){
                for(int n:{0,0,0,0})act(Action::digit,n);
                until("still locked",[&]{return game.tries==i;});
                CHECK(game.feel==Feel::error);game.feel=Feel::none;
                CHECK(!game.s.unlocked && game.tries==i);
            }
            act(Action::birthday);
        }
        until("passcode", [&] { return game.s.unlocked; });
        until("reel", [&] { return game.hint.find("Drag") == 0; });
        CHECK(game.t == 440 && game.reach() == 1000 && game.digits.empty() && heard("j.left") && heard("j.mine") && !heard("j.right"));
        CHECK(game.hasTorch());
    }
    void hear(const char* id, double t) {
        act(Action::seek, t);
        act(Action::drop);
        if (!game.playing) act(Action::toggle);
        until(id, [&] { return game.s.heard.count(id); }, 25);
    }
    void booth(bool optional) {
        act(Action::seek, 5819);
        CHECK(game.t == 1000 && !game.playing && !game.s.heard.count("chair"));
        act(Action::jump, -1);
        CHECK(game.t < 1000);
        act(Action::seek, 474);
        act(Action::toggle);
        tick(2);
        CHECK(game.playing && game.s.heard.empty());
        game.menu = true;
        double t = game.t;
        tick(30);
        CHECK(t == game.t && !game.act(Action::seek, 789));
        game.menu = false;
        act(Action::seek, 486);
        tick(20);
        CHECK(game.dragging && !game.playing && game.t == 486 && game.s.heard.empty());
        act(Action::drop);
        CHECK(game.playing);
        hear("fall", 474);
        tick(.1);
        CHECK(!game.playing && clip(474,1000));
        until("slip", [&] { return heard("j.slip") && game.voice.empty(); });
        if (optional) {
            tick(.5);
            CHECK(game.hint == "It goes on after that. Keep going along it.");
            checkpoint(Spawn::booth);
            hear("back", 540);
        }
        hear("speakers", 784);
        if (!optional) {
            tick(8);
            CHECK(!game.incoming);
            act(Action::phone);
        }
        until("incoming", [&] { return game.incoming; });
        CHECK(heard("j.stood") == optional);
        CHECK(!game.act(Action::phone));
        const int rings = game.ripples;
        tick(8.5);
        CHECK(game.ripples == rings + 2 && !game.playing && game.feel == Feel::warning);
        act(Action::answer);
        CHECK(!game.act(Action::answer));
        until("Sam hangs up", [&] { return game.s.beat == Beat::street; });
        CHECK(heard("s.breath") && heard("j.sam") && heard("rain_line"));
        until("downstairs", [&] { return !game.hint.empty(); });
        CHECK(heard("j.rain") && !game.incoming && game.screen == Screen::none);
        CHECK(game.exhibits().size() == (optional ? 5 : 4));
        CHECK(game.sam == Sam::none);
    }
    // Out of the building in the middle of the booth, with the phone still locked or its recording half heard.
    void walksOut(bool locked) {
        act(Action::phone);
        CHECK(game.s.beat == Beat::booth);
        if (!locked) {
            act(Action::pickup);
            for (int n : {0, 9, 2, 8}) act(Action::digit, n);
            until("reel", [&] { return game.hint.find("Drag") == 0; });
            hear("fall", 474);
            act(Action::phone);
        }
        act(Action::outside);
        world = {0, -3.6f};
        CHECK(game.s.beat == Beat::street && game.s.down && game.s.unlocked == !locked);
        tick(5);
        CHECK(game.hint == "Somebody is standing across the road. Go over to him." && !heard("j.rain") && !heard("j.sam") && game.ripples > 0);
        CHECK(game.canPhone() == !locked);
        checkpoint(Spawn::street);                              // and it is a place to go on from
        tick(5);
        CHECK(game.s.unlocked == !locked && !game.s.heard.count("speakers") && game.ripples > 0);
        CHECK(offers(Exhibit::fall) && offers(Exhibit::speakers) && !offers(Exhibit::back));
    }
    void street(bool reload) {
        if (reload) {
            // Upstairs with the way down still to go.
            checkpoint(Spawn::booth);
            tick(1);
            CHECK(!game.black && game.hint == "Go down to the street." && !game.s.down);
        }
        if (!game.s.down) act(Action::outside);
        world = {0, -3.6f};
        tick(.1);
        CHECK(game.s.down);
        if (reload) checkpoint(Spawn::street);
        tick(8);
        CHECK(game.sam == Sam::waiting && game.ripples > 0);
        world = {samX + 1, samY + 4, 0, 0, 0, 0, true};
        tick(2);
        CHECK(game.sam == Sam::waiting);
        world.driving = false;
        tick(2);
        CHECK(game.sam == Sam::looking);
        until("get in", [&] { return game.s.said.count("j.getin") != 0; });
        CHECK(heard("s.maya") && heard("s.jules") && heard("s.rang") && heard("j.upstairs"));
        CHECK(heard("s.message") && heard("j.soaked") && heard("s.walked") && heard("j.getin"));
        until("side by side", [&] { return game.hint == "Walk back to the car with him."; });
        CHECK(game.sam == Sam::passenger && town.aboard && !game.black && town.him.state() == Companion::State::toCar);
        if (reload) {
            checkpoint(Spawn::street);
            until("side by side again", [&] { return game.hint == "Walk back to the car with him."; });
            CHECK(count("s.maya") == 1);
        }
        world = {town.place.at.x + 2, town.place.at.y};
        until("at his door", [&] { return game.hint == "He is waiting at his door. Get in."; });
        CHECK(game.s.beat == Beat::street);
        world = {town.place.at.x, town.place.at.y, 0, 0, 0, 0, true};
        until("both in", [&] { return game.s.beat == Beat::drive; });
        CHECK(town.samSits() && !game.black && town.put == 0);
        CHECK((town.doors == std::vector<std::string>{"open", "close"}));
        beforeDrive = game.serialize();
        CHECK(!game.s.rode);
        world.speed = 10;
        until("drive", [&] { return game.s.rode; });
        CHECK(std::any_of(events.begin(), events.end(), [](const auto& e) { return e.kind == Kind::route && e.scenic; }) || (tick(1), true));
    }
    void choice(Statement expected) {
        until("reply", [&] { return game.choices; }, 200);
        CHECK(game.statement == expected && !game.standing.text.empty());
    }
    void show(Exhibit e) {
        act(Action::play);
        CHECK(game.showing && !game.act(Action::go) && !game.act(Action::show, 999));
        act(Action::show, int(e));
        CHECK(!game.choices && !game.showing);
    }
    bool offers(Exhibit e) const {
        const auto all = game.exhibits();
        return std::find(all.begin(), all.end(), e) != all.end();
    }
    void hill() {
        world = {-96, 375, 0, 0, 6, 0, true};
        tick(1);
        CHECK(!game.atHill());
        world.speed = 0;
        tick(1);
        CHECK(game.atHill());
    }
    // A line of the talk is broken off, and taken up again where that piece began.
    void interrupted() {
        until("a long line", [&] { return game.voice == "s.a.go1" && game.now - game.lips.zero > 4; });
        const double at = game.now - game.lips.zero;
        CHECK(!game.act(Action::struck, 3));                    // not worth a word
        act(Action::struck, 9);
        tick(.1);
        CHECK(times(Heard::cut, "s.a.go1") == 1 && game.voice == "s.hit");
        CHECK(!game.act(Action::struck, 9));                    // and not again at once
        until("again", [&] { return times(Heard::began, "s.a.go1") == 2; });
        tick(.5);
        CHECK(game.lips.from > 0 && game.lips.from < at && events.back().name == "s.a.go1" && events.back().start == game.lips.from);
        // Out of the car in the middle of it: nothing is said to an empty seat.
        tick(1);
        world.driving = false; world.speed = 0;
        tick(1);
        CHECK(times(Heard::cut, "s.a.go1") == 2 && game.voice.empty());
        tick(10);
        CHECK(game.voice.empty() && game.hint == "Sam is still in the car.");
        world.driving = true;
        tick(1.5);
        CHECK(game.voice.empty() && game.hint != "Sam is still in the car.");
        world.speed = 10;
        until("a third time", [&] { return times(Heard::ended, "s.a.go1") == 1; });
        CHECK(times(Heard::dropped, "s.a.go1") == 0);
    }
    void caught() {
        choice(Statement::message);
        CHECK(heard("s.lookout") && heard("s.anyway") && heard("s.quiet"));
        act(Action::go);
        interrupted();
        choice(Statement::right);
        // They come and go with somebody to hear them.
        world.driving = false; world.speed = 0;
        tick(1);
        CHECK(!game.choices);
        world.driving = true;
        tick(1.2);
        world.speed = 10;
        choice(Statement::right);
        act(Action::go);
        choice(Statement::happy);
        act(Action::play);
        act(Action::cancel);
        show(Exhibit::speakers);
        until("recognition", [&] { return heard("s.c.seven"); });
        CHECK(!game.s.caught && clip(784.5,794.5) && game.grief > .5);
        choice(Statement::desk);
        CHECK(game.s.caught && !offers(Exhibit::speakers));
        CHECK(heard("s.c.seven") && heard("s.c.spoon") && heard("j.c.mom") && heard("s.c.first"));
        act(Action::press);
        until("all four", [&] { return game.s.done.size() == 4; });
        tick(30);
        CHECK(!game.s.gone);
        hill();
        until("Sam leaves", [&] { return game.s.gone; });
        CHECK(heard("s.parked") && heard("s.walk2") && !game.black && game.watching);
        CHECK((town.doors == std::vector<std::string>{"open", "close", "open", "close"}));
        CHECK(town.him.state() == Companion::State::leaving && game.s.caught && !heard("s.early"));
        until("looking after him", [&] { return game.s.beat == Beat::lookout; });
        CHECK(!town.way);
        until("far down the road", [&] { return !game.watching; });
    }
    void early() {
        choice(Statement::message);
        act(Action::play);
        CHECK(!game.act(Action::show, int(Exhibit::back)));
        act(Action::cancel);
        act(Action::press);
        choice(Statement::right);
        act(Action::press);
        choice(Statement::happy);
        act(Action::press);
        choice(Statement::happy);
        CHECK(heard("s.c.press"));
        act(Action::go);
        choice(Statement::desk);
        act(Action::go);
        until("pull over", [&] { return game.hint == "Pull over."; });
        CHECK(!game.s.gone);
        world.speed = 0;
        until("the last words", [&] { return heard("j.early"); });
        world.speed = 8;                                        // off again, and he waits with it
        tick(4);
        CHECK(!heard("s.early2") && game.hint == "Pull over.");
        world.speed = 0;
        until("open door", [&] { return game.s.gone; });
        CHECK(!game.s.caught && game.windowGoal > .6f && town.doors.size() == 3 && town.him.doorOpen() > .9f);
        until("the door", [&] { return game.caption == "[He has left the door open.]"; });
        checkpoint(Spawn::drive);
        until("Thursday", [&] { return game.screen == Screen::maya && game.page == Page::messages; });
        CHECK(game.sam == Sam::none);
        if (!game.s.unlocked) {                                 // taken along locked: it still wants its four numbers
            CHECK(!game.act(Action::playSeven));
            for (int n : {0, 9, 2, 8}) act(Action::digit, n);
            until("opened at last", [&] { return game.s.unlocked; });
            act(Action::messages);
        }
        act(Action::playSeven);
        tick(5);
        CHECK(game.subtitle.text == "All right, Kit." && !game.s.heard.count("seven"));
        until("third copy", [&] { return heard("j.three") && game.voice.empty(); });
        CHECK(game.s.heard.count("seven") && heard("j.find7"));
        act(Action::phone);
        world.speed = 6;
        until("the hill", [&] { return game.hint == "Go on up to the lookout."; });
        hill();
    }
    void ending(bool reload) {
        until("lookout", [&] { return game.s.beat == Beat::lookout; });
        if (reload) checkpoint(Spawn::lookout);
        until("full reel", [&] { return game.screen == Screen::maya && game.page == Page::tape; });
        CHECK(game.reach() == recording().length && game.t >= 1000);
        hear("chair", 5817);
        until("time-lapse", [&] { return game.racing; });
        until("last ring", [&] { return !game.racing; });
        CHECK(clip(recording().ring - 9, recording().length));
        until("cut", [&] { return game.black; });
        CHECK(!game.playing && !game.title && game.t >= recording().ring + .55);
        until("title", [&] { return game.title; });
        CHECK(heard("score_title") && game.s.beat == Beat::after);
        tick(9);
        CHECK(game.title && game.black && !game.closing);
        CHECK(!game.act(Action::goOn));
        until("the last card", [&] { return game.closing; });
        CHECK(game.black && !game.title);
        tick(60);
        CHECK(game.closing && !heard("score_end"));
        act(Action::goOn);
        tick(1);
        CHECK(!game.black && !game.closing && town.whole_ == 1 && heard("score_end") && !game.still());
        CHECK(game.hint == "The city stays open. Drive anywhere.");
        checkpoint(Spawn::free);
        CHECK(!game.black && game.tapeOpen() && game.canPhone() && game.sam == Sam::none);
        std::cout << "Finished " << (game.s.caught ? "confrontation" : "early exit")
                  << " route, " << events.size() << " host cues.\n";
    }
    void exhibits(const std::string& driveSave) {
        CHECK(game.restore(driveSave));
        world = {-8, -20, 0, 0, 10, 0, true};
        choice(Statement::message);
        CHECK(offers(Exhibit::fall) && offers(Exhibit::back));
        show(Exhibit::fall);
        choice(Statement::right);                               // that quarrel was the answer
        CHECK(clip(471,487) && heard("s.p912c") && !offers(Exhibit::fall));
        show(Exhibit::back);
        choice(Statement::happy);
        CHECK(clip(539,553) && clip(539,548) && heard("s.p913b") && !offers(Exhibit::back));
        show(Exhibit::voicemail);
        choice(Statement::happy);
        CHECK(heard("vm") && heard("s.a.play") && !offers(Exhibit::voicemail));
        show(Exhibit::messages);
        choice(Statement::happy);
        CHECK(game.s.done.count(Statement::right) && heard("s.b.play3") && !offers(Exhibit::messages));
        show(Exhibit::speakers);
        until("interrupted reveal", [&] { return heard("s.c.seven"); });
        checkpoint(Spawn::drive);
        choice(Statement::happy);                               // whoever stops in the middle of it hears it from its beginning
        CHECK(!game.s.caught);
        show(Exhibit::speakers);
        choice(Statement::desk);
        CHECK(count("s.c.seven") == 2 && heard("s.c.first") && game.s.done.size() == 3 && offers(Exhibit::fall));
        show(Exhibit::fall);
        until("all four", [&] { return game.s.done.size() == 4; });
        CHECK(heard("s.d.play") && !heard("s.wrong"));
        // What only just marks the paint is not worth a word, in m/s.
        CHECK(knock(.2, 0) == 0 && knock(1, 0) < .4 && knock(3.2, 0) < .6 && knock(3.5, 0) > .6 && knock(20, 0) == 1);
        CHECK(knock(0, 1.9) < .6 && knock(0, 2.1) > .6 && knock(0, 9) == .8);
        CHECK(!game.act(Action::bump, knock(3.2, 1.9)));
        act(Action::bump, .9);                                  // felt, and nothing to say about
        tick(3);
        CHECK(!heard("s.hit") && !heard("s.hard2"));
        act(Action::struck, 5);
        tick(6);
        CHECK(heard("s.hit"));
        // A remark takes the word at once or not at all, and what breaks it off ends it.
        world.speed = 30;
        until("slow down", [&] { return game.voice == "s.hard1" && game.now > game.lips.zero + .1; }, 30);
        world.driving = false;
        tick(.2);
        CHECK(times(Heard::dropped, "s.hard1") == 1 && game.voice.empty());
        world.driving = true;
        tick(5);
        CHECK(times(Heard::began, "s.hard1") == 1);
        // On its side in a corner: his door is not to be opened, and the picture goes dark instead.
        world.speed = 0;
        town.free = false;
        world = {-96, 375, 0, 0, 0, 0, true};
        until("no room", [&] { return game.hint == "His door is blocked. Pull forward a little."; }, 120);
        until("in the dark", [&] { return game.black; }, 40);
        until("gone", [&] { return game.s.gone; });
        CHECK(heard("car_door_open") && heard("car_door_close") && !town.aboard);
    }
};
}

int main() {
    CHECK(!recording().wave.empty() && recording().subtitles.size() == 41);
    CHECK(recording().clock(0) == "9:04:00 PM");
    CHECK(recording().line(recording().ring).text == "[A phone rings, very close.]");
    CHECK(threads().size() == 3 && threads()[0].bubbles.size() == 8);
    Run full;
    CHECK(!full.game.restore(""));
    CHECK(!full.game.restore("Voicemail1 6 0 0 0 0 0 0 0 0 0 0 0 0 0 0"));
    CHECK(!full.game.restore("Voicemail2 2 0 1 1 1 1 1 1 0 0 0 0 nan 0 0 0"));
    CHECK(!full.game.restore("Voicemail1 2 0 1 1 1 1 1 1 0 0 0 nan 0 0 0"));
    CHECK(!full.game.restore("Voicemail1 0 6 0 0 0 0 0 0 0 0 0 0 1 bad 0 0"));
    full.opening(true); full.rooms(true); full.pass(false);
    full.booth(true); full.street(false); full.caught(); full.ending(false);

    Run alternate;
    alternate.frame = 1. / 60;
    alternate.opening(false); alternate.rooms(false); alternate.pass(true);
    alternate.booth(false); alternate.street(true); alternate.early(); alternate.ending(true);

    Run cross;
    cross.exhibits(full.beforeDrive);

    for (bool locked : {true, false}) {
        Run away;
        away.opening(false); away.rooms(false); away.walksOut(locked);
        away.street(false); away.early();
    }
    {
        Run door;
        door.opening(false);
        door.game.s.said.erase("j.lift");
        door.tried();
    }
    {
        // The recording stops where something happened in it, also when Jules has nothing new to say to that.
        Run again;
        again.opening(false); again.rooms(false);
        again.game.s.said.insert("j.slip");
        again.pass(false);
        again.hear("fall", 474);
        again.tick(.2);
        CHECK(!again.game.playing);
    }
    // A car left at the other end of the city waits at the kerb when they come out; one close by stays where it is.
    for (float x : {6.f, 120.f}) {
        Run left;
        left.opening(false); left.rooms(false);
        left.town.place.at.x = x;
        left.walksOut(true);
        CHECK(left.town.put == (x > 30 ? 1 : 0));
    }
    std::cout << saves << " checkpoints restored, optional exhibits and interruption recovery passed.\n";
}
