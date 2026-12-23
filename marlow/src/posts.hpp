#pragma once
#include "smash.hpp"
#include "wreck.hpp"
#include <set>

// What stands on the pavements and gives way: lamp posts, signals, signs,
// meters, bins, hydrants. Until something hits it hard, each is a part of its
// block and costs nothing. A port of city/Posts.swift without the drawing.
namespace crash {
using space::Frame;
// Resists being turned, and the other way round.
struct Turn {
    V3 x,y,z;                                       // columns; it is symmetric
    V3 act(V3 v) const {return x*v.x+y*v.y+z*v.z;}
    Turn back() const;
    Turn turned(Quat q) const;
};
class Posts {
public:
    struct Fallen {                                 // off the ground, or leaning
        int post;
        Kind kind;
        V3 foot;
        std::vector<V3> touch;
        V3 middle;
        Turn turnIn;                                // the inverse of how it resists turning, whole
        float mass;
        V3 at;                                      // of its middle
        Quat q;
        V3 v,w;
        bool loose=false,moving=false;
        float calm=0,quiet=0,age=0,lamp=1,dying=-1,kink=0;
        V2 way{0,1};
    };
    // A box that pushes: the hull and the roof of a car.
    struct Pusher {Frame m;V3 lo,hi,v,w;};
    struct Litter {V2 at,along,half;};
    struct Flying {V3 at,v;float left,life;};
    struct Water {V3 at;float age;};

    std::vector<Fallen> downs;
    std::vector<Flying> sparks;
    std::vector<Water> jets;                        // broken hydrants
    std::vector<int> blind;                         // signals that are out
    std::vector<Litter> litter;                     // what lies across the road and cannot be driven over
    std::function<void(V2,float)> forget;           // the ground, where something stood
    std::function<void(int)> onDown;
    std::function<void(const char*,V3,float,float)> onKnock; // which sound, where, how loud, how fast

    Posts(Smash&,const Floor&);
    void stand();                                   // everything as it was
    void step(float dt,const std::vector<Pusher>& push);
private:
    Smash& smash;
    const Floor& ground;
    const std::vector<Entry>& entries;
    std::set<int> bare;                             // lanterns whose glass is gone
    float bank=0;
    Fallen* find(int k);
    void lean(int k);
    void snap(int k,V2 v);
    void spark(V3 p,int n,float v);
    void pose(Fallen&) const;
    static bool near(const Pusher&,const Fallen&);
    void tick(Fallen&,float h,const std::vector<Pusher>&);
    void lie();
};
}
