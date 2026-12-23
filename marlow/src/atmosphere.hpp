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
    // What is to be drawn of the drops that land near you, for `struck` in
    // street.glsl: first `rings` of them that leave a ring, then all that flies.
    struct Hit {float x,y,age,what;};
    static constexpr int hitLimit=40000;
    std::vector<Hit> hits;
    int rings=0;
    // The lens, as vertex_frame in street.glsl has it.
    struct Lens {const float *eye,*right,*front,*up;};
    float velocity[2]={}; // camera velocity on foot
    float gust[4]={}; // accumulated displacement and velocity
    void load();
    void puddles(const std::vector<unsigned char>& water); // water.tex: where it stands
    float rainAt(float x,float y) const;
    void update(const Drive&,const Roads&,float now,float stepX,float stepY,float stepTime,bool ultra,const Lens& lens,int wanted);
private:
    void burst(const Walk& eye,float now);
    void land(const Drive&,const Roads&,const Lens&,float now,float dt,bool cut,int wanted);
    bool wet(const CityGround&,float x,float y) const;
    void show(const Lens&,float x,float y,float z,float age,float big,unsigned seed,int kind,float fine);
    // Where and when it lands, how big it is. kind: 0 damp stone, 1 standing
    // water, 2 a car, 3 the sea, 7 out of sight. What else it may meet the shader finds out.
    struct Drop {float x,y,z,when=-1e9f,big; unsigned seed; int kind=7;};
    static constexpr int most=16384;
    std::vector<Drop> drops;
    std::vector<Hit> flying;
    std::vector<unsigned char> low; // the puddles' picture, 256 by 256
    unsigned picture=0,first=0;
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
