#pragma once
#include "network.hpp"

// Knowing the way: which street this is, the quickest way to somewhere, and
// what to say about the next corner. Ports of CityStreets, CityWords and
// CityGuide in city/MapViews.swift. The file at the end keeps the player's
// place in the city, apart from the story's own.
namespace places {
using space::V2;
std::string distance(float metres,bool miles);
std::string byCar(float seconds);

struct Way {
    struct Corner {float at;std::string onto;int side;}; // -1 left, 1 right, 0 straight on
    std::vector<V2> points;
    std::vector<float> along;
    std::vector<Corner> turns;
    float seconds=0;
    float length() const {return along.empty()?0:along.back();}
    bool empty() const {return points.size()<2;}
    struct Spot {float along,off;};
    // How far along it a place is, and how far off it.
    Spot place(V2 p,float after=0,float within=1e30f) const;
};

class Streets {
public:
    void make(const Plan&);
    // The street somebody here would say they are on. Empty in yards and gardens.
    std::string road(V2 p,const std::string& now={}) const;
    // Pass which way the car points, or null for somebody on foot.
    Way route(V2 from,const float* heading,V2 to) const;
    // A way that passes these places first, one after the other, without turning round at any of them.
    Way route(V2 from,const float* heading,const std::vector<V2>& via,V2 to) const;
private:
    struct Edge {int road,a,b;float speed;std::vector<V2> points;std::vector<float> along;float length() const {return along.back();}};
    struct Street {std::string label;float half;std::vector<V2> line;};
    std::vector<Edge> edges;
    std::vector<V2> at;
    std::vector<bool> stops;
    std::vector<std::vector<int>> out;
    std::vector<Street> roads;
    struct Snap {int edge;float along;V2 at;};
    Snap snap(V2 p) const;
    static std::vector<V2> stretch(const Edge&,float from,float to);
};

struct Goal {V2 at;std::string name;int place=-1;}; // place: one of the plan's, or -1 for any spot

class Guide {
public:
    const Streets* streets=nullptr;
    bool active=false;
    Goal goal;
    Way route;
    std::string road,hint;               // either may be empty
    int side=0;                          // -1 left, 1 right, 2 straight on, 0 no corner
    bool about=false;                    // the way there is behind you
    float done=0;                        // metres of the route already behind you
    bool miles=true;
    bool driving=false;                  // on foot nobody is told to turn round
    // Places still to be passed on the way. Whoever leaves it once is led back to
    // it; whoever leaves it again wants to go their own way, and gets the short one.
    std::vector<V2> by;
    void head(const Goal&,V2 from,float heading,double now,std::vector<V2> via={});
    float left() const {return active && !route.empty()?std::max(0.f,route.length()-done):-1;} // metres still to drive, or less than none
    void stop() {active=false;route={};by.clear();hint.clear();side=0;about=false;}
    bool update(V2 p,float heading,double now); // true once, on getting there
private:
    double next=0,told=-100;
    int lost=0,strayed=0;
    void plan(V2 from,float heading,double now);
};

// Where the evening in the city was left.
struct Saved {
    space::V3 car;
    float carYaw=0;
    V2 at;
    float yaw=0;
    bool driving=false,shoulder=true;
    int view=0;
    std::vector<std::string> visited;
};
std::string words(const Saved&);
bool understand(const std::string&,Saved&); // false for anything damaged
bool keep(const std::string&);
std::string recall();
}
