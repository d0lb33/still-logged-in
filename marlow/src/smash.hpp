#pragma once
#include "crush.hpp"
#include <functional>

// Everything that is being broken just now: cars that fold, against walls,
// against each other, against what stands on the street. Nothing in it,
// nothing to do. A port of city/Smash.swift.
namespace crash {
class Smash {
public:
    static constexpr float from=1.7f;               // m/s into something: below this a car only bumps
    // Something that stands with its foot in the ground. hold: N its foot can take; way: metres it bends before it goes.
    struct Post {
        V2 at;
        float r=0,low=0,high=0,hold=0,way=0;
        V2 gone;
        float given=0;
        bool broken=false;
        float left=0;
    };
    std::vector<Crush*> cars;
    std::vector<Post> posts;
    std::function<void(int)> onTouch;               // it has begun to give
    std::function<void(int,V2)> onBreak;            // which post, and how fast the metal went that broke it
    std::function<void(float)> before;              // whoever moves cars of his own puts them where they are
    void tick(float dt,const Floor& ground);
private:
    // gap: how far off it is, less where the joint was when that was measured, so that it can be followed without asking again
    struct Wall {int i;V3 n;float gap;};
    struct Edge {int a,b;float t;V3 n;float gap;int post;};
    struct Meet {int i,a,b;float t;V3 n;float gap;};
    struct Pair {Crush *c,*d;std::vector<Meet> list;};
    // Kept from tick to tick, so that a crash does not ask for memory all the time.
    std::vector<Crush*> live;
    std::vector<std::vector<Wall>> walls;
    std::vector<std::vector<Edge>> edges;
    std::vector<Pair> pairs;
    std::vector<V3> was;
    std::vector<const Post*> close;
    void meet(float dt);
    void look(const Crush&,const Floor&,float dt,std::vector<Wall>&);
    void look(const Crush&,float dt,std::vector<Edge>&);
    static void look(const Crush&,const Crush&,float dt,std::vector<Meet>&);
    static void against(Crush&,const std::vector<Wall>&,float h);
    void against(Crush&,const std::vector<Edge>&,float h);
    static void against(Crush&,Crush&,const std::vector<Meet>&,float h);
};
}
