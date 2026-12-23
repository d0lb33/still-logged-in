#pragma once
#include "crush.hpp"
#include <functional>

// What a crash leaves of one car besides its shape: lamps, glass, steam. Reads
// the metal; the driving, the picture, the sound and the story read this.
// A port of city/Wreck.swift.
namespace crash {
class Dice {                                        // for what nobody has to be able to repeat
public:
    float roll() {s^=s<<13;s^=s>>7;s^=s<<17;return float(s>>40)/float(1<<24);}
    float roll(float a,float b) {return a+(b-a)*roll();}
private:
    uint64_t s=0x9E3779B97F4A7C15ull;
};
extern Dice dice;

// Where the lamps of a kind are, left side: head, front indicator, tail, brake, rear indicator.
using Lamps=std::array<V3,5>;
const Lamps& lampsOf(const std::string& model);

struct Event {
    enum What:uint8_t {hard,headlight,lamp,glass} what;
    float k=0;                                      // hard: a blow, m/s
    int i=0;                                        // headlight: 0 left, 1 right. lamp: its number. glass: 0 windscreen cracked, 1 left, 2 right, 3 back fell out
    bool both=false;
};
class Wreck {
public:
    Crush& metal;
    const Lamps& places;
    const bool own;
    Harm harm;
    std::function<void(Event)> onEvent;
    float steam=0;                                  // from the radiator, 0 to 1: after a moment it blows, and in a minute and a half it has boiled dry
    bool spare=false;                               // while the story runs one headlamp always goes on burning, weakly
    Wreck(Crush&,const Lamps&,bool own=true);
    bool untouched() const {return metal.version==0;}
    void felt(float k) {tell({Event::hard,k});}
    void mend();
    V3 side(int i) const {const V3 p=places[i/2];return {i%2?-p.x:p.x,p.y,p.z};}
    V3 lamp(int i) const {const V3 p=side(i);return p+metal.moved(p).xyz();} // where it is now, in the car's own space
    void update(float dt);
private:
    struct Pane {V3 middle;std::array<V3,4> corners;};
    std::array<Pane,4> panes;
    V3 core;
    float leak=-1;
    std::array<float,10> dying,life{};              // seconds since a lamp was hit; how long it still flickers
    void tell(Event e) {if(onEvent)onEvent(e);}
    void glass();
};
}
