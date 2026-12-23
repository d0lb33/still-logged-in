#pragma once
#include "body.hpp"
#include <functional>

// Getting into a seat of the Halden and out of it again, for whoever does it, as
// in city/Boarding.swift: where the body is, what the hands and the boots do, how
// far the door stands open. One movement from 0 (on the pavement, before the shut
// door) to 1 (in the seat, the door shut); played backwards it is the way out.
// Nothing in here knows about time or the player. The car's own space: its nose
// is at -y, the driver at +x. Written for the driver's side, mirrored for the other.
struct Boarding {
    using V2=space::V2;
    using V3=space::V3;
    using Frame=space::Frame;
    static constexpr float swing=1.08f;     // radians, the door wide open
    bool left;                              // the driver's side
    V3 seat;                                // the middle between the eyes once seated, in the car
    struct Start { V2 at; float yaw; };
    struct Doing { V3 at; float yaw; body::Pose pose; };
    struct Eye { V3 at,toward; };

    // Something fixed to the door, given with the door shut, when it stands open by d (0...1).
    static V3 onDoor(V3 p,float d);
    // The next corner on the way round the car to its door, all in the car's own
    // space. free: whether somebody can stand there.
    static V2 route(V2 a,V2 b,const std::function<bool(V2)>& free);
    // Where to stand before it begins, and which way to face (body::Folk::yaw).
    Start start(const Frame& car) const;
    static float door(float u);             // how far it is open
    // ground: how high it is there. outer, inner: where the hands end, in the
    // car, on the driver's side: the lap or the wheel.
    Doing pose(float u,const Frame& car,float ground,V3 outer,V3 inner) const;
    // The eye of whoever does it, for a lens that goes along: the middle between
    // the eyes, and where they look, in the world.
    Eye eye(float u,const Frame& car,float ground,float tall) const;
private:
    float side() const {return left?1.f:-1.f;}
    V3 stands(float u) const;               // hips over the ground, and how far turned to the car
};
