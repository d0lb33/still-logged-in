#pragma once
#include "crash.hpp"

// The metal of one car: joints, and the bars between them. A port of
// city/Crush.swift. Asleep it is a shape and costs nothing. In a crash every
// joint has a place and a speed of its own, and the bars bend, stay bent,
// harden and tear.
namespace crash {
using space::dot;
using space::cross;
using space::len;
using space::len2;
using space::gap;
using space::unit;
using space::clamp;
using space::Floor;
using space::Clear;
constexpr int looks=8;                              // small steps in one tick of 1/240 s
constexpr float rate=240.f*looks;                   // looks a second at the metal while it folds

Bones assemble(const Shape&,float rate);
const Bones& halden();                              // the player's car
// The cars of the traffic, as city/frames.py measured them.
std::map<std::string,Shape> traffic(const std::vector<unsigned char>& frames);

class Crush {
public:
    const Bones& bones;
    std::vector<V4> rest;                           // where each joint is in the car's own space; w: how much worked
    std::vector<float> rub;                         // how hard each has been rubbed and struck from outside
    int version=0;                                  // counts up whenever the shape changes. 0: as new
    bool awake=false;
    // The car as a stiff thing, read back from the part that holds.
    Quat pose;
    V3 place,velocity,turning;
    const int n,count;

    // What happened, since somebody last asked.
    float folded=0;                                 // J that went into bending
    float struck=0;                                 // N s taken from outside; where, in the world
    V3 struckAt;
    float scraped=0;                                // m/s of metal dragged along something
    float peak=0;                                   // hardest slowing down of this crash, m/s2
    int torn=0;
    // How stubborn the metal is this time. A knock at town speed leaves dents, not a folded nose; from about 26 mph on it is 1 and everything goes as it goes.
    float tough=1;
    static float toughness(float v) {
        const float t=clamp((v-8.9f)/2.7f,0,1);
        return t>=1?1:1+2.2f*(1-t*t*(3-2*t));
    }

    explicit Crush(const Bones&);
    void mend();                                    // as it left the factory
    // at: the centre of mass, in the world. hard: how fast it runs into something, m/s.
    void wake(V3 at,Quat q,V3 velocity,V3 turning,float hard=99);
    void wake(float hard=99) {if(!awake)wake(place,pose,velocity,turning,hard);else loosen(hard);}
    void loosen(float v) {tough=std::min(tough,toughness(v));}
    void settle() {awake=false;velocity=turning={};} // enough: it keeps the shape it has now. For a car that is put somewhere else in the middle of it.
    void stand(V3 at,Quat q,V3 u,V3 w) {if(!awake){pose=q;place=at;velocity=u;turning=w;}}
    void push(V3 du,V3 dw);                         // what wheels, wind and weight did in this tick
    void read(float dt);
    void ease(float dt);
    void felt(int i,float j,float l);
    V4 moved(V3 p) const;
    float rubbed(V3 p) const;
    void again() {age=0;}                           // hit again, hard: let it move
    bool old() const {return age>.5f;}
    V2 pushed(V2 p) const;                          // of the outline at half height
    V2 shorter() const;                             // in front and behind
    bool fine() const;
    void strain(float h);
    void move(float h) {for(int i=0;i<n;i++){x[i].x+=v[i].x*h;x[i].y+=v[i].y*h;x[i].z+=v[i].z*h;}}

    void give(int i,V3 j) {const float w=v[i].w;v[i].x+=j.x*w;v[i].y+=j.y*w;v[i].z+=j.z*w;}
    V3 speed(int i) const {return v[i].xyz();}
    V3 spot(int i) const {return x[i].xyz();}
    V3 point(int i) const {return home+spot(i);}
    float light(int i) const {return v[i].w;}       // 1 / mass
    V3 origin() const {return home;}
    float stored() const;                           // held in bent springs, J, for the measurements
    float energy() const;                           // of movement, J
private:
    struct Live {int a,b;float k,c,press,pull,length,tear,now;bool split;}; // now: how long it wants to be
    std::vector<V4> x,v,f;                          // x.w: worked; v.w: 1 / mass
    std::vector<Live> bars;
    V3 home;                                        // while awake, places are counted from here
    float calm=0,age=0,up=0;
    void lay();
    void note();
};
}
