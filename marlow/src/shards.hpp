#pragma once
#include "wreck.hpp"

// What a crash throws on the road: splinters of glass and lens, bits of trim
// and filler, and what runs out. A port of city/Shards.swift without the
// drawing.
namespace crash {
class Shards {
public:
    // light: a leaf, that sails
    struct Piece {int shape;V3 at;Quat q;V3 v,w;float high;bool flies=true;float age=0;bool light=false;};
    struct Pool {V3 at;float yaw,size,much,seed;bool wet;float grow;};
    std::vector<Piece> bits;
    std::vector<Pool> stains;
    int version=0;                                  // counts up while something flies or came
    Shards();
    const std::string& name(int shape) const {return shapes[shape].name;}
    // what: the beginning of the names ("deb.glass"), at: the car's own metal there, v: how fast that went.
    void spill(const char* what,int n,V3 at,V3 v,float spread=.12f,float burst=1.6f);
    void crumbs(V3 at,float size,float much);
    void leak(V3 at,float speed,float hard,float dt);
    void clear() {bits.clear();stains.clear();version++;}
    void step(float dt,const Floor&);
private:
    struct Shape {std::string name;float high;};
    std::vector<Shape> shapes;
    V3 home;
    float drip=0;
    void trim() {if(stains.size()>48)stains.erase(stains.begin(),stains.end()-48);}
};
}
