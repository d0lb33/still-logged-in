#pragma once
// What somebody does with their body, said once a picture by whoever moves them
// and drawn by characters. As Folk and Jules.Pose in the native game.
#include "space.hpp"
#include <optional>
#include <string>

namespace body {
using space::V2;
using space::V3;
// World space throughout; each part fades with its own weight.
struct Pose {
    // A hand on something: the middle of what it holds, which way the fingers
    // and its back point, how far it is closed, how much it is there (0:
    // hanging), and where the elbow would like to be.
    struct Hold { V3 at,fingers,back; float shut=0,w=1; std::optional<V3> elbow; };
    struct Step { V3 ankle; float yaw=0,w=1,tilt=0; };      // a boot that is put somewhere
    struct Eyes { V3 at; float w=0; };
    std::optional<Hold> hands[2];       // left, right
    std::optional<Step> steps[2];
    std::optional<V3> knees;
    V3 bend;                            // from the hips: forward, to their left, turned to their left
    std::optional<V2> look;             // to their left and down; none: about them, as people do
    std::optional<Eyes> eyes;           // the whole body goes there, as when somebody sits down
    bool rooted=false;                  // the legs stand, however the body is moved
};
// Somebody on foot. yaw: they face (sin, -cos).
struct Folk { V3 at; float yaw=0,walked=0,still=1,time=0; };
struct Stand { bool there=false; Folk folk; bool posed=false; Pose pose; bool headless=false; }; // headless: the eye is inside that head

// Written by the story and the drive, read by characters.
inline Stand sam;           // on his own feet; never at the same time as in the seat
inline Stand jules;         // posed only while they get in or out; on foot otherwise as before
// Jules's own right hand on the door of a building (Game/DoorHand.swift). The story
// asks for it once a picture; hands.inl draws it.
struct DoorWork {
    enum Clip { none, push, pull };     // none: let it go (HandModel.stop)
    Clip clip=none;                     // "door_push", "handle_pull"
    float frame=0;                      // HandModel.scrub: which picture of the movement, 60 a second
    space::Frame at;                    // HandModel.moves: x to their right along the door, y into it, z up; the world, metres
};
inline DoorWork door;
inline bool handFree=false; // written by hands.inl: in memory, and holding nothing but, maybe, this door
inline bool callSam=false;  // written by the story: he will be wanted, read him now
inline bool samReady=false; // written by characters: his walking body is in memory
}
