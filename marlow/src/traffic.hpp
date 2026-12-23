#pragma once
#include "network.hpp"
#include "motor.hpp"
#include <functional>
#include <memory>

// Cars and people in the streets round the player: a port of
// city/Traffic.swift. No drawing, no sound. The same seed and the same eye
// give the same evening as the native game.
namespace traffic {
using namespace network;

class Dice {
public:
    explicit Dice(uint64_t seed=0):s((seed*0x9E3779B97F4A7C15ull)|1) {}
    float roll() {s^=s<<13;s^=s>>7;s^=s<<17;return float(s>>40)/float(1<<24);}
    float roll(float a,float b) {return a+(b-a)*roll();}
    int pick(int n) {return std::min(n-1,int(roll()*n));}
private:
    uint64_t s;
};

using Solid=motor::Mover;
struct Touch {V2 at,normal;float depth;}; // normal: the way out for the first
bool touch(V2 ca,V2 ua,V2 ha,V2 cb,V2 ub,V2 hb,Touch& t);
bool touch(const Solid& a,const Solid& b,Touch& t);
bool meet(V2 ca,V2 ua,V2 ha,V2 cb,V2 ub,V2 hb);

struct Walker {
    enum class State:uint8_t {walking,standing,kerb,bus};
    int id=0,figure=0;
    V3 at;
    float heading=0,walked=0,speed=0;
    State state=State::walking;
    bool startled=false,crossing=false;
    float yaw() const {return space::pi/2-heading;}

    int link=0;
    float way=1,s=0,off=0,pace=1.4f,side=0,rest=0,face=0,fright=0,waited=0,turned=0;
    bool going=false;
    int next=-1,stop=-1;
    V2 push;
};

enum Kind {sedan,hatch,estate,taxi,coupe,pickup,van,bus,lorry,police,kinds};
extern const char* const kindNames[kinds];
struct Make {
    float length,width,height,base,front,wheel,mass,weight,pull;
    float nose() const {return length/2-front;}
};
extern const Make makes[kinds];

enum Lamp:uint8_t {head=1,brake=2,left=4,right=8,reverse=16,sign=32};
// sliding: knocked; hurt: stopped with the hazards on; shuffling: turning itself
// round; dead: stays; folding: its metal has it.
enum class State:uint8_t {driving,sliding,hurt,shuffling,dead,folding};

struct Auto {
    int id;
    Kind kind;
    Make make;
    V3 paint;
    State state=State::driving;
    V2 at;
    float z=0,heading=0,speed=0,pull=0,steer=0,wheel=0;
    uint8_t lamps=head;
    bool horn=false;
    float knock=0,held=0;
    V2 lean;                             // pitch and roll of the body on its springs
    V3 across{1,0,0},along{0,1,0},up{0,0,1};
    float yaw() const {return space::pi/2-heading;}
    V2 half() const {return {make.width/2,make.length/2};}
    V2 ahead() const {return {std::cos(heading),std::sin(heading)};}
    // How it moves over the ground, and turns, anticlockwise.
    bool loose() const {return state==State::sliding || state==State::folding;}
    V2 going() const {return loose()?velocity:ahead()*speed;}
    float turning() const {return loose()?spin:speed*std::sin(steer)/make.base;}
    // What a crash did to it.
    V2 cut;                              // how much shorter it is, in front and behind
    bool wrecked=false;                  // it does not go any more
    bool lies=false;
    Quat over;                           // how a crash left it standing: that settles
    Frame body;                          // on its springs, or as the metal has it
    bool tumbled() const {return state==State::folding || lies || !(std::abs(over.w)>=.99999f);}
    bool dwelling() const {return dwell>0;}

    struct Hold {int way;float start;};
    struct Shift {float from=0,in=0,to=0,out=1,size=0;};
    struct Claim {int way;float a,b;};
    std::vector<int> path;
    std::vector<Hold> holds;
    std::vector<Claim> claims;
    float s=0,odo=0,habit=0,hurry=1,room=2,time=1.3f;
    Shift shift;
    V2 front;
    float halted=-1,asked=0;
    int blocker=-1000000;
    float block=0,gap=100,honk=4,toot=0,shut=0,dodge=0,blow=0;
    float struck=0,shock=0,pinned=0;     // the hardest blow lately, m/s; seconds of braking because of what happened in front; caught against somebody
    int angry=0;                         // how often it still leans on the horn
    V2 velocity;
    float spin=0,rest=0;
    int tries=0;
    float gear=1,went=0;
    V2 leaning;
    float blink=0;
    bool settled=false;
    int stop=-1,served=-1;
    float dwell=0;
    Dice dice;
    Auto(int id,Kind kind,V3 paint,uint64_t seed);
};
using Autos=std::vector<std::unique_ptr<Auto>>;

class City {
public:
    int most=14,people=16;
    float fov=1.8f;
    float patience=60;
    // Some people are slower than others: 0 leaves the pace alone.
    std::function<float(int)> paceOf;
    Autos autos;
    std::vector<Walker> walkers;
    // Told by whoever has the metal of a car: is there any, for this one?
    std::function<bool(int)> metal;
    // What the traffic must not drive over, besides cars: a lamp post across the road.
    struct Litter {V2 at,along,half;};
    std::vector<Litter> litter;
    // The metal has the car: this is where it is now.
    void carry(Auto&,const Frame& m,V3 v,float spin);
    // It has come to rest inside: a stiff car again, shorter, and perhaps one that will not go. hard: m/s it was struck.
    void release(Auto&,V2 cut,bool wrecked,float hard);
    // An empty street, and a car put somewhere, for a test run: standing for good, or on its way and out of hand.
    void clear(V2 round,float within);
    int put(Kind,V2 at,float heading,float speed=0);
    struct Stop {std::string name;V2 at,facing;int road,way=0;float s=0;int link=-1;float linkS=0;};
    std::vector<Stop> stops;
    Lanes roads;
    Paths paths;
    Signals signals;
    float time=0;

    void make(const Plan&,const Floor&,uint64_t seed=1984);
    void solids(V2 p,float r,std::vector<Solid>& out,std::vector<int>& ids) const;
    Solid solid(const Auto&) const;
    void pushed(int id,const Solid& s,float blow);
    void settle(float t,V3 eye,V3 look,const Solid* car,const V2* foot);
    void step(float dt,float t,V3 eye,V3 look,const Solid* car,const V2* foot);
private:
    static constexpr int playerCar=-2,playerSoon=-3,onFoot=-4,person=-5,thing=-6,nobody=-1000000;
    struct Box {V2 at,u,h,v;int tag;};
    struct Post {int way;float s;};
    struct Stroll {int link;float s,many;};
    const Floor* ground=nullptr;
    Area walls;
    std::vector<Post> posts;
    std::vector<Stroll> strolls;
    float strollSum=0;
    Dice dice{1984};
    int number=0,beat=0;
    std::vector<float> busy;
    std::vector<Box> boxes,close;
    V3 eye;
    V2 look{1,0};
    float wide=0;
    bool hasCar=false,hasFoot=false;
    Solid car;
    V2 foot;
    struct {int harbour,ferry,park,exchange,cannery,hill;} street{};

    Lanes::Near nearest(int link,V2 p) const;
    const Auto* find(int id) const;
    static V2 blow(Solid& a,Solid& b,const Touch& t);
    void knock(Auto&,V2 v,float spin);
    void alarm(const Auto&);
    void aim(V3 e,V3 l);
    bool seen(V2 p,float near=30) const;
    void tick(float dt);
    void gather();
    struct Track {V2 p;float h;};
    Track track(const Auto&,float d) const;
    static float swerve(const Auto&,float o);
    int choose(Auto&,int lane,int before);
    void plan(Auto&);
    static bool passed(const Auto&,const Auto::Hold&,float b1);
    bool lasts(const Auto&,int k) const;
    bool free(const Auto&,int k,float need) const;
    static bool holds(const Auto&,int t);
    void take(Auto&,int k);
    void drive(Auto&,float dt);
    bool gives(int tag) const;
    bool yields(const Auto&) const;
    void goRound(Auto&);
    float serve(Auto&,float dt,const std::function<float(float)>& halt);
    void slide(Auto&,float dt);
    void crash(float dt);
    void recover(Auto&,float dt);
    void shuffle(Auto&,float dt);
    void show(Auto&,float dt);
    void level(Auto&,float dt,bool now);
    bool hidden(V2 p,V2 u) const {return !seen(p) && !seen(p+u*5) && !seen(p-u*5);}
    void enter(float least);
    void leave();
    void stroll(float least);
    int onward(const Walker&);
    bool safe(const Walker&,const Paths::Link&) const;
    void walk(float dt);
    bool feet(Walker&,int me,float dt);
};
}
