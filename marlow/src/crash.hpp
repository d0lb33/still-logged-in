#pragma once
#include "space.hpp"
#include <array>
#include <cstdint>
#include <map>
#include <string>
#include <vector>

// What a crash hands to the picture and to the ear. The simulation fills one
// Scene a frame (Crush, Wreck, Pileup, Posts and Shards of game3d/city); the
// renderers and the sound only read it. Nothing here draws or plays.
namespace crash {
using space::V2;
using space::V3;
using space::Quat;
struct V4 {
    float x=0,y=0,z=0,w=0;
    V4()=default;
    V4(float a,float b,float c,float d):x(a),y(b),z(c),w(d) {}
    V4(V3 p,float d):x(p.x),y(p.y),z(p.z),w(d) {}
    V3 xyz() const {return {x,y,z};}
    V4 operator+(V4 b) const {return {x+b.x,y+b.y,z+b.z,w+b.w};}
    V4 operator-(V4 b) const {return {x-b.x,y-b.y,z-b.z,w-b.w};}
    V4 operator*(float n) const {return {x*n,y*n,z*n,w*n};}
    V4& operator+=(V4 b) {x+=b.x;y+=b.y;z+=b.z;w+=b.w;return *this;}
    V4& operator-=(V4 b) {x-=b.x;y-=b.y;z-=b.z;w-=b.w;return *this;}
};

// How a kind of car is put together: city/Crush.swift, Bones. Model space:
// metres, Z up, nose toward -Y, +X the car's left. Made once per kind.
struct Shape {
    std::vector<float> rows,half,low,mid,top,crush; // a value for each row, front to back
    std::map<int,V3> roof;                          // row: y, z, half width
    int cell[2]={4,8};                              // rows of the part that must hold
    float across=1,mass=1300;
    V3 middle;
    int engine[2]={1,3};
    float engineMass=0;
    int columns=5;
    V3 hubs[4];                                     // fl fr rl rr
    float hubMass=34,cabin=.40f;
};
struct Beam {int32_t a,b;float k,c,press,pull,length,tear;};
struct Bones {
    Shape shape;
    std::vector<V3> at;
    std::vector<float> mass,reach;
    std::vector<Beam> beams;
    std::vector<std::array<uint16_t,8>> cells;      // x, then y, then z
    std::vector<std::vector<int32_t>> rings,inner;
    std::vector<int32_t> skin,core;
    V3 coreMiddle;
    float total=0,length=0;
    int columns=5;
};
// By model name: "halden", "sedan", "taxi"... Null when a kind cannot fold.
const Bones* bones(const std::string& model);

// What stands on the pavements and gives way: packs/city/uproot.json, in its
// order. Down::post, News::id and tools/cook_crash.py count the same way.
enum Kind:uint8_t {tall,old,signal,mast,sign,meter,box,bin,papers,hydrant,phone,chair,table,kinds};
extern const char* const kindNames[kinds];
struct Lift {                                       // what falls, from its foot
    std::vector<V3> touch;                          // the points that stick out
    V3 middle;
    float turn[6]{};                                // how it resists being turned, for each kilogram: xx yy zz xy xz yz
    float near=0;                                   // how much of it goes along where the bumper folds it
};
struct Entry {
    std::string block,look;                         // look: "", "red", "yellow"
    Kind kind;
    V3 at;                                          // its foot
    float r=0,high=0;
    int lamp=-1;                                    // number in city.json's posts
    std::vector<int> signals;
    Lift whole,broken;                              // broken: cut off at Make::open. Without points: it goes whole
    std::string name() const {return look.empty()?kindNames[kind]:std::string(kindNames[kind])+"."+look;}
};
const std::vector<Entry>& uproot();
// How each kind stands and falls. hold: newtons its foot takes; way: metres it
// is pushed before that; cut: where it breaks; mass: of what falls.
struct Make {
    float hold,way,cut,open,ragged,kink,mass,bounce;
    const char *sound,*lands;                       // lands null: as sound
    float rate;
};
const Make& make(Kind);

// Engine/Bent.swift, Harm.
struct Harm {
    int version=0;                                  // 0: as new
    std::vector<V4> joints;                         // how far each has gone from Bones::at; w: how much worked
    std::vector<float> rub;
    std::array<float,10> lamps;                     // 1 whole: head, front indicator, tail, brake, rear indicator, each left then right
    std::array<V4,4> cracks{};                      // where a pane was hit, and how badly: windscreen, left, right, back
    bool leaks=false;
    Harm() {lamps.fill(1);}
};
// How far the metal at p (model space, as it was new) has gone; w: worked.
V4 moved(const Bones&,const Harm&,V3 p);

// One car that is no longer new. id -1 is the player's; the rest are Auto::id.
struct Hurt {
    int id=-1;
    const Bones* bones=nullptr;
    Harm harm;
    float steam=0;
    std::array<V3,10> lamps;                        // where each is now, model space
    std::array<V3,4> wheelMove{};                   // added to the wheel's place
    std::array<float,4> wheelTurn{};                // and about the upright through its hub
    V3 pane;                                        // how far the windscreen has gone
    // The bay the crash brings to light: how far a place of it goes is moved(*bones,harm,p).
};

// A post that leans or lies: number in uproot.json. As it stood, turned by q
// about `middle` (from its foot) and put at `at`; see Posts.Down.matrix.
// Once it is loose it is cut, and folded at bumper height by `kink` metres
// along `way`: Room.Break. Until then it is whole.
struct Down {int post;V3 foot,middle,at;Quat q;bool loose=false;float lamp=1,kink=0;V2 way{0,1};};
// A piece of a broken car: name of a node of things/debris.
struct Bit {std::string shape;V3 at;Quat q;};
// On the ground. kind 10 crumbs, 11 coolant, 12 torn paving, as RoadMark.color.w.
struct Stain {V3 at;float yaw,size,much,seed;int kind;};
struct Spark {V3 at;float size;V3 color;};
struct Jet {V3 at;float hard,age;};
struct Steam {V3 at;float hard;};

struct Scene {
    std::vector<Hurt> cars;
    std::vector<Down> downs;
    std::vector<Bit> bits;
    int bitsVersion=0;                              // counts up when a bit moved or came
    std::vector<Stain> stains;
    std::vector<Spark> sparks;
    std::vector<Jet> jets;
    std::vector<Steam> steam;
    std::vector<std::string> soon;                  // models that may be hit within seconds: at most two
    std::vector<int> blindSignals;                  // numbers in city.json's signals
    std::vector<V4> deadLamps;                      // x: number in city.json's posts, y: 0 burns ... 1 dark
    const Hurt* car(int id) const {for(auto& c:cars)if(c.id==id)return &c;return nullptr;}
    void clear() {cars.clear();downs.clear();bits.clear();stains.clear();sparks.clear();jets.clear();steam.clear();soon.clear();blindSignals.clear();deadLamps.clear();}
};
extern Scene scene;                                 // game thread only
extern int wrecks;                                  // how many other cars may be bent: set by the governor

// city/Din.swift, News: for the ear, the phone's shake and Sam.
struct News {
    enum Kind:uint8_t {hit,headlight,lamp,windscreen,window,steam,post,other} kind;
    int side=0;                                     // hit: 0 front, 1 back, 2 left, 3 right. headlight: 0 left, 1 right
    float hard=0;
    bool both=false;                                // headlight: no light is left
    int id=0;                                       // other: Auto::id. post: number in uproot.json
    V3 at;
};

// What there is to hear of the metal. The simulation leaves it here and din.cpp
// takes it; when nobody listens it stays short.
struct One {                                        // a car as it is in this picture
    int id=-1;                                      // -1: the player's, the first in the list
    const Bones* bones=nullptr;
    bool own=false;
    V3 at,ahead,velocity;                           // at: 0.6 m over its foot. ahead: level for the traffic
    bool awake=false;
    float folded=0;                                 // J that went into bending
    int torn=0;
    float struck=0;V3 struckAt;                     // N s taken from outside, and where in the world
    float scraped=0;                                // m/s along something: the most since the last picture
    float steam=0;
    bool leaks=false;
};
struct Broke {                                      // a lamp or a pane, as the wreck reports it
    enum What:uint8_t {headlight,lamp,windscreen,pane} what;
    int id;
    int side;                                       // headlight: 0 left, 1 right
    bool both,known;                                // headlight: no light is left. known: at says where
    V3 at;
};
struct Knock {const char* sound;V3 at;float volume,rate;}; // of a post, before the closed cabin
struct Sounds {
    std::vector<One> cars;                          // filled anew each frame
    std::vector<Broke> broke;                       // these three are emptied by whoever plays them
    std::vector<Knock> knocks;
    std::vector<News> news;                         // posts that came down
    void clear() {cars.clear();broke.clear();knocks.clear();news.clear();}
};
extern Sounds sounds;
void felt(int id,float blow);                       // from the ear: how hard it was, m/s, once that is known
}
