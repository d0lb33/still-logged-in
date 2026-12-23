#pragma once
#include "roads.hpp"
#include <array>

// The GPU draws one screen-facing quad per entry. World-space spray keeps its
// point of origin when the car turns or brakes.
class Atmosphere {
public:
    struct Instance {
        float x, y, z, kind;
        float a, b, c, seed;
        float dx, dy, dz, floor;
    };
    static constexpr int capacity=4800;
    std::vector<Instance> instances;
    // Steam of a burst radiator and water of a broken hydrant, as Rain.swift has them.
    struct Cloud {float at[4],go[4],how[4];};
    static constexpr int cloudLimit=1000;
    std::vector<Cloud> clouds;
    float velocity[2]={}; // camera velocity on foot
    float gust[4]={}; // accumulated displacement and velocity
    void load();
    float rainAt(float x,float y) const;
    void update(const Drive&,const Roads&,float now,float stepX,float stepY,float stepTime,bool ultra);
private:
    void burst(const Walk& eye,float now);
    struct Source {float x,y,z,rate;};
    struct Group {float x,y; unsigned start,end;};
    std::vector<Source> sources;
    std::vector<Group> groups;
    std::vector<unsigned char> roof;
    std::array<Instance,3000> particles{};
    unsigned write=0;
    float owed[4]={}; // mist each tyre has still to let go
    float previous=-1,oldX=0,oldY=0;
};
