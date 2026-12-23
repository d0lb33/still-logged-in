#pragma once
#include "boarding.hpp"

// Jules getting into their own car and out of it, step by step, as in
// city/Seating.swift: the last steps to the door, the hand on it, the body, and the
// eye that goes along. The drive keeps `blend`, 0...1 from the one way of being to
// the other, and asks here what that looks like.
class Seating {
public:
    using V2=space::V2;
    using V3=space::V3;
    using Frame=space::Frame;
    bool on=false;          // the hands do it; else nothing is going on, or there was no room at the door and the eye only glides
    bool nearing=false;     // the last steps to the door; `blend` waits meanwhile
    bool into=true;
    // Seconds for one way. It gets shorter with practice.
    float seconds() const {return std::max(.80f,1.05f-.05f*float(times));}

    // at, front: where Jules stands and which way they face (0 is north, clockwise).
    void goIn(V2 at,float front);
    // Out by their own door. Gives the place where they will stand, or nothing
    // when that place is not free.
    std::optional<V2> goOut(const Frame& car,const std::function<float(V2)>& clear);
    void end() {if(on)++times;on=nearing=false;}
    // Somebody who has the door open already may walk off: it falls shut behind them.
    void letGo() {free=true;}
    // One picture nearer to the door. True: they are there.
    bool near(float dt,const Frame& car,V2& at,float& front,const std::function<space::Clear(V2)>& clear);

    float door(float blend) const {return on && !nearing && blend<1?Boarding::door(along(blend)):0;}
    // When the latch opens and when the door falls shut, for the sounds.
    float opens() const {return on?(into?.13f:.02f):0;}
    float shuts() const {return on?(into?.98f:.87f):.80f;}
    float loose() const {return on?.64f:.6f;}       // from here on the player may walk away
    // The lens behind them waits until the door is open, or the hand on it would
    // never be seen; on the way out it is there before the body.
    float held(float blend) const {
        return !on?blend:into?std::max(0.f,(blend-.42f)/.58f):std::min(1.f,blend/.62f);
    }
    // The body and what it does, for body::jules. head: where the eyes are.
    struct Body { body::Folk folk; body::Pose pose; V3 head; };
    std::optional<Body> body(float blend,const Frame& car,float clock,const std::function<float(V2)>& height) const;
    // Their own eyes. from, to: the lens before and after.
    struct Eye { V3 at; float yaw=0,pitch=0; };
    std::optional<Eye> eye(float blend,const Frame& car,const std::function<float(V2)>& height,Eye from,Eye to) const;
private:
    int times=0;
    bool free=false;
    float waited=0,wasYaw=0;
    V2 was;
    float along(float blend) const {return into?blend:1-blend;}
};
