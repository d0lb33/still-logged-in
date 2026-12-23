#pragma once
#include "space.hpp"
#include <array>
#include <cstdint>
#include <functional>
#include <optional>
#include <vector>

namespace crash {class Crush;class Smash;}

// The Halden and the eye that follows it, as in city/Car.swift and
// city/Rig.swift of the native game. No drawing, no sound: thumbs and a floor
// go in, and where everything is comes out. Model space has the nose toward
// -Y and the driver at +X. World yaw 0 looks along +Y and turns right.
namespace motor {
using namespace space;

struct Spec {
    float mass=1340,hub=34;                       // kg; one wheel with its share of the axle
    V3 inertia{2150,520,2250};                    // pitch, roll, yaw
    float wheelbase=2.65f,track=1.42f,radius=.31f,axle=-1.43f;
    V3 middle{0,-.13f,.53f};                      // centre of mass
    V3 body{1.72f,4.75f,1.44f};
    float belly=.17f;
    float spring[2]={25000,26500},bump[2]={1750,1800},rebound[2]={2900,2900},bar[2]={14000,5000};
    float up=.085f,down=.095f;                    // travel before the rubber
    float centre=.13f,dive=.12f;
    float tyreSpring=195000,tyreDamper=450;
    float idle=820,red=6200,flywheel=.17f;
    float gears[5]={3.65f,2.12f,1.42f,1,.82f},back=3.45f,final=3.55f,passed=.89f;
    float shift=.24f,lock=90;
    float brakes=4900,bias=.67f,handbrake=1700;
    float steer=.64f,column=15,wheelInertia=.95f;
    float grip=1,sag=.10f,peakAlong=.095f,peakAcross=.125f,rearPeak=.86f,slide=.88f;
    float relaxAlong=.20f,relaxAcross=.34f,drag=.90f,roll=.013f;
};
struct Hands {float steer=0,throttle=0,brake=0,handbrake=0;};

struct Wheel {
    float steer=0,turned=0,travel=0,speed=0,load=0;
    bool touching=true;
    int surface=0;
    float slip=0,along=0,across=0,spray=0;
    V3 ground;
    float lift=0,hold=1,shake=0;
    V2 bend,push;
};
// Another thing that can be run into. A step changes how it moves.
struct Mover {
    V3 at;
    float yaw=0;
    V3 half;
    V3 velocity;
    float spin=0,mass=1300,struck=0;
    bool trimmed=false;                           // and has been in a crash already
    bool soft=false;                              // a car that folds: a hard blow is not for boxes
};

class Car {
public:
    Spec spec;
    Hands controls;
    float wet=1;
    float brakeHelp=1,traction=.75f,steerHelp=.85f,stability=.6f;
    // The metal, and what it is breaking against. Without them the car is a
    // stiff box; with them it still is, until something hits it hard.
    crash::Crush* metal=nullptr;
    crash::Smash* smash=nullptr;
    std::function<void(float,V3)> onImpact;       // change of speed, m/s, and where
    std::function<void(float,int)> onKerb;
    std::function<void(float)> onLanding;
    std::function<void(int)> onShift;

    std::array<Wheel,4> wheels;
    V3 velocity,turning;
    float speed=0,rpm=820,load=0,ahead=0,aside=0,steering=0;
    int gear=1,rescues=0;
    bool braking=false,reversing=false,asleep=false;
    float slide=0,scrape=0,rough=0;
    float brushed=0;                              // how much of the car is among leaves, 0 to 1

    Car();
    bool occupied() const {return inside;}
    void occupy(bool v) {if(v!=inside){inside=v;wake();}}
    V3 forward() const {return -axisY;}
    V3 right() const {return -axisX;}
    V3 up() const {return axisZ;}
    V3 position() const {return base;}
    float yaw() const {const V3 f=forward();return std::atan2(f.x,f.y);}
    float yawRate() const {return -turning.z;}
    float road() const {return bearing;}
    int grounded() const {int n=0;for(auto& w:wheels)n+=w.touching;return n;}
    Frame frame() const {return {axisX,axisY,axisZ,base};}
    void mend();                                  // a whole car again
    V3 world(V3 p) const {return base+axisX*p.x+axisY*p.y+axisZ*p.z;}
    V3 shownWheel(int i) const {return shown[i];} // steer, turned, travel between ticks
    void put(V3 at,float yaw,const Floor* ground=nullptr);
    void launch(V3 v,float spin=0);
    void wake() {asleep=false;still=0;}
    void step(float dt,const Floor& ground,std::vector<Mover>& movers);
    void step(float dt,const Floor& ground) {std::vector<Mover> none;step(dt,ground,none);}
    float hit(Mover& o);
private:
    static constexpr float tickTime=1.f/240,g=9.81f;
    struct Pose {V3 at;Quat q;};
    Pose pose,last,safe;
    V3 axisX{1,0,0},axisY{0,1,0},axisZ{0,0,1},base,shown[4],lastWheels[4];
    bool inside=true;
    float bank=0,engine=86,shiftLeft=0,sinceShift=1,backWait=0;
    bool backing=false;
    float thumb=0,bearing=0,aid=0,cut=1,pedal=0,mood=0,stop=0,hand=0,pulled=0,sinceHand=9;
    float still=0,tipped=0,air=0,fall=0,sinceSafe=0,sinceHit=9,room=0;
    float rest[2]{},rubber=0;
    std::vector<V2> rings;                        // the outline, as small discs
    bool folding=false;
    float shaken=0;
    struct {V3 from;bool told=false;float t=0;} struck;
    V2 trim;                                      // how much shorter it has become, in front and behind

    static std::vector<V2> outline(const Spec&);
    void fold(float hard);
    void fit();
    void back();
    void show(float a);
    V3 hub(int i) const {
        return {i%2==0?spec.track/2:-spec.track/2,i<2?spec.axle:spec.axle+spec.wheelbase,spec.radius};
    }
    void idle();
    V3 turn(V3 torque) const;
    void tick(float dt,const Floor& ground);
    void spin(float dt,const float* forth,const float* across,const float* grips,const float* press);
    float slipOf(int i,float v) const;
    float ratio(int n) const {return n<0?-spec.back*spec.final:spec.gears[std::max(n,1)-1]*spec.final;}
    int pick(float v) const;
    void drive(float dt,float side);
    float ackermann(int i) const;
    void change(int n);
    void steadyHand(float dt,int contacts,V3 U,V3 F,V3& twist);
    void settle(const Floor& ground);
    float inverseMass(V3 r,V3 n) const {return 1/spec.mass+dot(cross(turn(cross(r,n)),r),n);}
    void shove(V3 j,V3 arm) {velocity+=j/spec.mass;turning+=turn(cross(arm,j));}
    void walls(const Floor& ground);
    float tried=0;
    struct {V2 by;float turn=0,left=0;} loose;    // left: metres still to go, 0 when it is not being worked out
    bool working(const Floor& ground,const V2* away,size_t many);
    void floor(const Floor& ground);
};

// The eye: behind the car, at the wheel, or over the bonnet.
class Rig {
public:
    V3 eye;
    float yaw=0,pitch=0,roll=0,fov=50;
    bool cut=false,tall=false,steady=false;
    int view=0;
    V2 look;
    void drag(V2 by) {
        look.x=turnOf(look.x+by.x);look.y=clamp(look.y+by.y,-.6f,.7f);looked=0;
    }
    void kick(float strength) {
        jolt=std::min(1.f,std::max(jolt*std::exp(-joltAge*7),strength/6));joltAge=0;
    }
    void reset() {fresh=true;}
    // A finger lies on the free part of the screen, moving or not: the view stays where it was turned.
    bool held=false;
    // Somewhere worth looking at, as radians right and up. The eye goes there by itself, and a finger always wins.
    std::optional<V2> toward;
    void step(float dt,const Car& car,const Floor& ground);
private:
    static constexpr float reach=6.2f,height=1.85f,aim=1;
    float looked=9,arm=0,armSpeed=0,back=0,backing=0,along=6.2f,shortened=1,lift=0,lead=0,wide=0;
    bool turned=false,stay=false,fresh=true;
    int seen=0;                                   // the view of the last picture: another one starts afresh
    float swerve=0,swerveSpeed=0,aside=0,shortSpeed=0,looking=0; // round the car, away from a wall behind it: now, and where to
    V2 push;
    V2 sink,tilt;
    V3 head,headSpeed;
    V3 thrown,thrownSpeed,before;
    bool known=false;
    V3 belt(float dt,const Car& car);
    float glance=0,time=0,jolt=0,joltAge=9,round=0,lastRise=0;
    float noise(float rate,float seed) const {
        return std::sin(time*rate+seed)*.6f+std::sin(time*rate*1.73f+seed*2.1f)*.4f;
    }
    V3 shake(const Car& car) const;
    void chase(float dt,const Car& car,const Floor& ground);
    void inside(float dt,const Car& car,V3 place,float loose);
};
}
