#pragma once
#include "boarding.hpp"
#include <random>
#include <vector>

// Sam on his own feet, as in city/Companion.swift: he waits, walks beside Jules,
// goes round to his own door, opens it, gets in and out, and goes away. While
// `bodied` he is a walker with his own face on; while he sits he is the passenger.
// The two never show at the same time, and neither is ever a head alone.
class Companion {
public:
    using V2=space::V2;
    using V3=space::V3;
    using Frame=space::Frame;
    enum class State { away, waiting, following, toCar, atDoor, gettingIn, seated, gettingOut, leaving };
    // What he has to know, once a picture. clear: how much room there is round a
    // point and which way to more of it, walls and traffic, not Jules and not the car.
    struct World {
        Frame car;
        V2 jules;
        V3 eye;
        float clock=0;
        bool driving=false;
        std::function<space::Clear(V2)> clear;
        std::function<float(V2)> height;
    };

    State state() const {return now;}
    static const char* name(State);
    float doorOpen() const {return open;}       // the passenger's door, 0...1
    bool done() const {return finished;}        // after getOut: he has gone
    // The walker draws him; else, when he is seated, the passenger does.
    bool bodied() const {return now!=State::away && now!=State::seated && body::samReady;}
    V2 at() const {return place;}
    float yaw() const {return heading;}         // he faces (sin, -cos)
    // "open", "close": the passenger's door. "step": a boot, with where it is.
    std::function<void(const char*,V3)> onSound;
    float seconds=2.5f;                         // it takes him to get in or out
    // Glances are thrown like dice: a number in a...b. A test may bring its own.
    std::function<float(float,float)> dice;

    // What he is told. All of these, and step(), leave him in body::sam.
    void wait(V3 at,float facing);
    void follow();
    void goToCar();                             // walks with Jules to the car, and round it to his own door
    void getIn();                               // as soon as he is at his door; on his way there he goes on first
    void getOut(bool leaveDoorOpen=false,bool thenWalkAway=true);
    // The way he goes when he walks off, point by point. After the last he goes straight on.
    void trail(std::vector<V2> points);
    void sit();
    void shut() {leaves.open=false;}            // somebody shuts the door that he left open
    void remove();
    void step(float dt,const World& w);         // once a picture
private:
    State now=State::away;
    float open=0;
    bool finished=false;
    V2 place,v;
    float heading=0,high=0,walked=0,clock=0,strode=0,u=0;
    bool boards=false,looks=true,turning=false,known=false;
    struct { bool open=false,away=true; } leaves;
    V2 was,pace,course;
    float side=0,alone=0,glance=0,tried=0,hop=12;
    std::vector<V2> path;
    std::optional<body::Pose> doing;
    std::minstd_rand chance{7};

    struct Goal { V2 at; float brisk,stop; };
    float thrown(float a,float b);
    void fresh(V2 p,float a);
    void show();
    void live(float dt,const World& w);
    Goal beside(const World& w);
    V2 route(const World& w,V2 door) const;
    V2 away(const World& w);
    void walk(float dt,const World& w,V2 goal,float brisk,float stop,const float* end);
    float room(const World& w,V2 p) const;
    void look(float dt,const World& w);
    void set(std::optional<V2> l);
    void board(float dt,const World& w);
};
