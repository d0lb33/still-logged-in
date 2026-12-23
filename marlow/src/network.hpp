#pragma once
#include "plan.hpp"
#include <cstdint>
#include <unordered_map>

// Every lane, every curve that joins one lane to the next through a
// crossroads, and where people walk. A port of city/Route.swift. Headings
// here run from +X against the clock, as the native traffic's do.
namespace network {
using namespace space;
constexpr float forever=1e30f;
inline V2 dirOf(float a) {return {std::cos(a),std::sin(a)};}
inline V2 rightOf(V2 d) {return {d.y,-d.x};}
inline V2 leftOf(V2 d) {return {-d.y,d.x};}
inline float side(V2 a,V2 b) {return a.x*b.y-a.y*b.x;}

// Flat shapes with holes, sorted into rows so that asking is quick.
class Area {
public:
    Area()=default;
    explicit Area(const std::vector<Plan::Shape>&);
    explicit Area(const std::vector<Plan::Ring>& rings) {fill(rings);}
    bool holds(V2 p) const;
    float edge(V2 p,float reach) const;  // the nearest edge, no further than reach
    bool cuts(V2 a,V2 b) const;          // does anything of it stand between two places
private:
    struct Side {float x,y,z,w;};
    std::vector<std::vector<Side>> rows;
    float y0=0;
    static constexpr float row=4;
    void fill(const std::vector<Plan::Ring>&);
};

// A road's centre line, measured from its start.
struct Thread {
    std::vector<V2> p;
    std::vector<float> t;
    Thread()=default;
    explicit Thread(std::vector<V2> q);
    float length() const {return t.back();}
    V2 at(float s) const;                // runs on straight past either end
    V2 dir(float s) const {return unit(at(s+2)-at(s-2));}
    float near(V2 q) const;
    float far(V2 q) const;
};

enum class Turn:uint8_t {lane,straight,left,right,back};
enum class Rule:uint8_t {signal,sign,open};
struct Over {int zebra;float a,b;};
struct Cross {int other;float a0,a1,b0,b1;};
struct Way {
    int id=0;
    Turn turn=Turn::lane;
    int road=-1,out=-1;                  // for a turn: the road it leads into, and comes from
    int from=0,node=0,edge=0,way=1,index=0;
    bool shared=false,traffic=true;
    int first=0,count=0;
    float step=1,length=0,speed=0,time=0,off=0,half=0;
    std::vector<int> next,back;
    int beside=-1;
    std::vector<Over> over;
    std::vector<Cross> cross;
    float tight=forever;
};
struct Zebra {V2 at,along;int road;float half;int node;Rule rule;bool usable;};
struct Knot {V2 at;std::vector<int> roads;Rule rule;std::vector<int> ins,outs,turns;};
struct Spot {
    float x=0,y=0,z=0,w=0;               // w: the heading
    V2 plan() const {return {x,y};}
};

class Lanes {
public:
    std::vector<Way> ways;
    std::vector<Knot> nodes;
    std::vector<Zebra> zebras;
    std::vector<Spot> spot;
    std::vector<float> bend,cap;
    std::vector<std::string> key;        // of each road
    Area road;
    struct Stretch {int road,a,b;float s0,s1,width;int lanes;float speed;Thread z;std::vector<float> zs;};
    std::vector<Stretch> stretches;
    std::vector<Thread> threads;

    void make(const Plan&);
    Spot place(int i,float s) const {
        const Way& w=ways[i];
        const float u=std::max(0.f,s/w.step);
        const int k=std::min(int(u),w.count-2);
        const float t=std::min(u-k,1.f);
        const Spot &a=spot[w.first+k],&b=spot[w.first+k+1];
        return {a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,a.z+(b.z-a.z)*t,a.w+(b.w-a.w)*t};
    }
    float bendAt(int i,float s) const {
        const Way& w=ways[i];
        return bend[w.first+std::min(w.count-1,std::max(0,int(std::round(s/w.step))))];
    }
    float capAt(int i,float s) const {
        const Way& w=ways[i];
        return cap[w.first+std::min(w.count-1,std::max(0,int(s/w.step)))];
    }
    struct Near {float s,off;};
    Near near(int i,V2 p) const;
    int named(const char* road) const {
        for(size_t i=0;i<key.size();i++)if(key[i]==road)return int(i);
        return -2;
    }
private:
    float cut(const Stretch&,bool atB,bool arriving,const Plan&) const;
    float height(const Stretch&,V2) const;
    void lay(int i,const Plan&);
    int add(Way,const std::vector<V3>&);
    std::vector<V2> curve(V2 a,float ha,V2 b,float hb,Turn) const;
    void join(int n);
    void measure();
};

// Along the pavements, round the corners, over the zebras.
class Paths {
public:
    enum class Kind:uint8_t {pavement,zebra,mouth};
    // wall: +1 when the houses are on the left from a to b.
    struct Link {int id,a,b;Kind kind;int zebra,road,first,count;float step,length,wall;};
    struct Corner {V2 at;std::vector<int> links;};
    struct Step {
        float x=0,y=0,z=0;               // z: the heading
        V2 plan() const {return {x,y};}
    };
    std::vector<Link> links;
    std::vector<Corner> corners;
    std::vector<Step> spot;
    void make(const Lanes&,const Plan&);
    Step place(int i,float s) const {
        const Link& l=links[i];
        const float u=clamp(s,0,l.length)/l.step;
        const int k=std::min(int(u),l.count-2);
        const float t=u-k;
        const Step &a=spot[l.first+k],&b=spot[l.first+k+1];
        return {a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,a.z+(b.z-a.z)*t};
    }
private:
    std::vector<std::pair<int,std::vector<int>>> foot; // zebra, its ends; in the order of the zebras
    int corner(V2 p) {corners.push_back({p,{}});return int(corners.size())-1;}
    void link(int a,int b,Kind,int zebra,int road,const std::vector<V2>&,float wall);
};

// The traffic lights. Nothing moves in here: the time says it all.
class Signals {
public:
    static constexpr float cycle=66,amber=3,spare=2;
    void make(const Plan&);
    int light(int node,int road,float time) const; // 0 red, 1 amber, 2 green
    float walk(int node,float time) const;         // seconds left to cross; 0: wait
private:
    struct Set {std::vector<int> roads;std::vector<float> start,green;float walk=0,wide=0,shift=0;};
    std::vector<Set> sets;
    static float clock(const Set& p,float time) {
        const float t=(time-p.shift)/cycle;
        return (t-std::floor(t))*cycle;
    }
};
}
