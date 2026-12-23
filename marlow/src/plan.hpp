#pragma once
#include "space.hpp"
#include <string>
#include <vector>

// The city on paper, as city.json holds it. tools/cook_plan.py writes it.
struct Plan {
    using V2=space::V2;
    using V3=space::V3;
    using Ring=std::vector<V2>;
    struct Shape {std::vector<Ring> rings;}; // the outline first, then its holes
    struct Street {std::string key,label;float width=0;int lanes=0;float speed=0;Ring line;};
    struct Node {V2 at;bool signals=false;std::vector<int> roads;};
    // lanes: how many each way. 0 is one narrow lane that both ways share.
    struct Edge {int road=0,a=0,b=0;float width=0;int lanes=0;float speed=0;std::vector<V3> points;};
    // A painted stop line: metres along the road, and the way of whoever stops there.
    struct Stop {int road=0;float s=0;int way=1;};
    struct Block {std::string name;std::vector<Shape> lots;};
    struct Loose {std::string kind;V3 at;float yaw=0;};
    struct Beacon {V3 at,color;float size=0,every=1;std::string kind;float phase=0;};
    struct Signal {int node=0,road=0;};
    struct Place {std::string id;int kind=0;V2 at;float facing=0;bool landmark=true;std::string name,line;};

    std::vector<Street> roads;
    std::vector<Node> nodes;
    std::vector<Edge> edges;
    std::vector<Stop> stops;
    std::vector<Shape> road;
    Ring land,canal,water;
    std::vector<Block> blocks;
    std::vector<Loose> loose;
    std::vector<Beacon> beacons;
    std::vector<Signal> signals;
    std::vector<Place> places;

    void load(); // throws when the file is missing or damaged
    int named(const std::string& key) const {
        for(size_t i=0;i<roads.size();i++)if(roads[i].key==key)return int(i);
        return -1;
    }
    const std::string& key(int road) const {return roads[road].key;}
};
