#pragma once
#include "traffic.hpp"

// Cones, bins, crates, chairs: they stand still until somebody drives through
// them. A port of city/Loose.swift.
namespace loose {
using space::V2;
using space::V3;
using space::Quat;
enum class Sound:uint8_t {cone,bin,crate,sign,bag,crash};
struct Make {const char* name;V3 half;float mass;Sound sound;float rate,slide,bounce;};
constexpr int kinds=8;
extern const Make makes[kinds];
struct Thing {
    int kind=0;
    V3 middle;
    Quat turn;
    V3 velocity,spin;
    bool moving=false;
    float calm=0,quiet=0;
    const Make& make() const {return makes[kind];}
    V3 foot() const {return middle-turn.act({0,0,make().half.z});} // the model stands on its own origin
    motor::Mover solid() const;
};
struct Knock {const Make* make;V3 at;float hard;};

class Things {
public:
    std::vector<Thing> things;
    std::vector<Knock> knocks;           // what was heard since the last look
    void make(const std::vector<Plan::Loose>&);
    void near(V2 p,float far,std::vector<int>& out) const;
    void struck(int i,V3 now,float blow); // a blow from a car: now is how the light box moves after it
    void kicked(int i,V2 pace);           // a boot
    void step(float dt,const space::Floor&,V2 eye);
private:
    std::vector<Thing> homes;
    float bank=0;
    traffic::Dice dice{1984};
    void knock(int i,float k);
    void tick(int i,float h,const space::Floor&);
};
}
