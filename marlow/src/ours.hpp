#pragma once
#include "smash.hpp"
#include "wreck.hpp"
#include "posts.hpp"
#include "shards.hpp"

// The metal of the player's car, what stands on the pavements, and what a
// crash throws about: the part of city/Roam.swift that ties them together and
// hands the pictures and the sounds what they need. Drive owns it; Roads adds
// everybody else's cars.
namespace crash {
// Everybody else's metal, for who has it: Pileup.
struct Others {
    virtual ~Others()=default;
    virtual void after(float dt)=0;                 // the cars have moved: the traffic learns where the metal took its own
    virtual void update(float dt)=0;                // lamps, glass, steam
    virtual void hulls(V2 near,std::vector<Posts::Pusher>&)=0;
    virtual void tell(Scene&,Sounds&)=0;
    virtual void felt(int id,float blow)=0;
};
class Ours {
public:
    struct Now {Frame body;V3 at,ahead,velocity,half;float speed=0,turning=0;};
    Crush metal{halden()};
    Smash smash;
    Wreck wreck{metal,lampsOf("halden")};
    Posts posts;
    Shards shards;
    Others* others=nullptr;
    explicit Ours(const Floor&);
    Ours(const Ours&)=delete;
    ~Ours();
    // Once a picture, when every car has moved.
    void step(float dt,const Now&);
    // What flies off a car, and where it broke.
    void broke(Event,const Wreck&,int id,const Frame&,V3 velocity);
    void clear();                                   // nothing lies about any more, everything stands
private:
    const Floor& ground;
    Now now;
    std::vector<Posts::Pusher> push;
    int shown=-1;
    void tell();
};
// The hull and the roof of a car. nose: how far it has been pushed back.
void hull(const Frame&,V3 half,V3 velocity,V3 turning,float nose,std::vector<Posts::Pusher>&);
// A car that is no longer new, for the picture.
void show(Hurt&,const Wreck&,int id);
One hear(Crush&,const Wreck&,int id,V3 at,V3 ahead,V3 velocity);
}
