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
struct Run {
    Story game;
    World world;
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
    void tick(double seconds) { game.update(seconds, world); drain(); }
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
        world.driving = false;
        until("key", [&] { return heard("keys_1"); });
        CHECK(game.caption == "[Keys.]");
        until("key line", [&] { return heard("j.key") && game.voice.empty(); });
        act(Action::doorStuck);
        tick(6);
        CHECK(heard("j.lift"));
        CHECK(!game.act(Action::doorStuck));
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
    void street(bool reload) {
        act(Action::outside);
        world = {0, -3.6f};
        tick(.1);
        if (reload) checkpoint(Spawn::street);
        tick(8);
        CHECK(game.sam == Sam::waiting && game.ripples > 0);
        world = {samX + 1, samY + 4, 0, 0, 0, 0, true};
        tick(2);
        CHECK(game.sam == Sam::waiting);
        world.driving = false;
        tick(2);
        CHECK(game.sam == Sam::looking);
        until("get in", [&] { return game.s.beat == Beat::drive; });
        CHECK(heard("s.maya") && heard("s.jules") && heard("s.rang") && heard("j.upstairs"));
        CHECK(heard("s.message") && heard("j.soaked") && heard("s.walked") && heard("j.getin"));
        CHECK(game.black && events.back().kind == Kind::spawn && events.back().spawn == Spawn::drive);
        beforeDrive = game.serialize();
        world = {-8, -20, 0, 0, 0, 0, true};
        until("drive", [&] { return !game.black; });
        CHECK(game.sam == Sam::passenger && game.s.rode);
    }
    void choice(Statement expected) {
        until("reply", [&] { return game.choices; }, 130);
        CHECK(game.statement == expected && !game.standing.text.empty());
    }
    void show(Exhibit e) {
        act(Action::play);
        CHECK(game.showing && !game.act(Action::go) && !game.act(Action::show, 999));
        act(Action::show, int(e));
        CHECK(!game.choices && !game.showing);
    }
    void hill() {
        world = {hillX, hillY, 0, 0, 6, 0, true};
        tick(1);
        CHECK(!game.atHill());
        world.speed = 0;
        tick(1);
        CHECK(game.atHill());
    }
    void caught() {
        choice(Statement::message);
        CHECK(heard("s.lookout") && heard("s.anyway") && heard("s.quiet"));
        act(Action::go);
        choice(Statement::right);
        act(Action::go);
        choice(Statement::happy);
        act(Action::play);
        act(Action::cancel);
        show(Exhibit::speakers);
        until("recognition", [&] { return game.s.caught; });
        CHECK(clip(784.5,794.5));
        choice(Statement::desk);
        CHECK(heard("s.c.seven") && heard("s.c.spoon") && heard("j.c.mom") && heard("s.c.first"));
        act(Action::press);
        until("all four", [&] { return game.s.done.size() == 4; });
        tick(30);
        CHECK(!game.s.gone);
        hill();
        until("Sam leaves", [&] { return game.s.gone; });
        CHECK(heard("car_door_close") && heard("s.parked") && heard("s.walk2"));
        CHECK(game.sam == Sam::none && game.s.caught && !heard("s.early"));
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
        world.speed = 5;
        act(Action::go);
        until("pull over", [&] { return game.hint == "Pull over."; });
        CHECK(!game.s.gone);
        world.speed = 0;
        until("open door", [&] { return game.s.gone; });
        CHECK(!game.s.caught && game.windowGoal > .6f && !heard("car_door_close"));
        checkpoint(Spawn::drive);
        until("Thursday", [&] { return game.screen == Screen::maya && game.page == Page::messages; });
        CHECK(game.sam == Sam::none);
        act(Action::playSeven);
        tick(5);
        CHECK(game.subtitle.text == "All right, Kit." && !game.s.heard.count("seven"));
        until("third copy", [&] { return heard("j.three") && game.voice.empty(); });
        CHECK(game.s.heard.count("seven") && heard("j.find7"));
        act(Action::phone);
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
        CHECK(game.title && game.black);
        tick(3);
        CHECK(!game.black && !game.title && heard("score_end") && !game.still());
        checkpoint(Spawn::free);
        CHECK(!game.black && game.tapeOpen() && game.canPhone());
        std::cout << "Finished " << (game.s.caught ? "confrontation" : "early exit")
                  << " route, " << events.size() << " host cues.\n";
    }
    void exhibits(const std::string& driveSave) {
        CHECK(game.restore(driveSave));
        world = {-8, -20, 0, 0, 0, 0, true};
        choice(Statement::message);
        show(Exhibit::fall);
        choice(Statement::message);
        CHECK(clip(471,487) && heard("s.p912c"));
        show(Exhibit::back);
        choice(Statement::message);
        CHECK(clip(539,553) && clip(539,548) && heard("s.p913b"));
        show(Exhibit::messages);
        choice(Statement::message);
        CHECK(game.s.done.count(Statement::right) && heard("s.b.play3"));
        show(Exhibit::messages);
        choice(Statement::message);
        CHECK(heard("s.wrong"));
        show(Exhibit::speakers);
        until("interrupted reveal", [&] { return heard("s.c.seven"); });
        checkpoint(Spawn::drive);
        choice(Statement::message);
        CHECK(count("s.c.seven") == 2 && heard("s.c.first"));
        show(Exhibit::voicemail);
        choice(Statement::desk);
        CHECK(heard("vm") && heard("s.a.play") && game.s.done.size() == 3);
        // What only just marks the paint is not worth a word, in m/s.
        CHECK(knock(.2, 0) == 0 && knock(1, 0) < .4 && knock(3.2, 0) < .6 && knock(3.5, 0) > .6 && knock(20, 0) == 1);
        CHECK(knock(0, 1.9) < .6 && knock(0, 2.1) > .6 && knock(0, 9) == .8);
        CHECK(!game.act(Action::bump, knock(3.2, 1.9)));
        CHECK(!heard("s.hit"));
        act(Action::bump, .9);
        tick(6);
        CHECK(heard("s.hit"));
        world.speed = 30;
        tick(10);
        CHECK(heard("s.hard1"));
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
    std::cout << saves << " checkpoints restored, optional exhibits and interruption recovery passed.\n";
}
