#include "assets.hpp"
#include <sstream>
#include <stdexcept>

void Plan::load() {
    *this=Plan{};
    const auto data=readAsset("plan.dat");
    std::istringstream in(std::string(data.begin(),data.end()));
    auto bad=[] {throw std::runtime_error("Missing city plan. Run tools/cook_plan.py");};
    auto count=[&](int most) {
        int n=-1;
        if(!(in>>n) || n<0 || n>most)bad();
        return n;
    };
    auto within=[&](int i,size_t n) {if(!in || i<0 || size_t(i)>=n)bad();return i;};
    auto ring=[&](Ring& r) {r.resize(count(20000));for(auto& p:r)in>>p.x>>p.y;if(!in)bad();};
    auto shapes=[&](std::vector<Shape>& all) {
        all.resize(count(2000));
        for(auto& s:all){s.rings.resize(count(500));for(auto& r:s.rings)ring(r);}
    };
    std::string word;
    int version=0;
    if(!(in>>word>>version) || word!="plan" || version!=1)bad();
    roads.resize(count(100));
    for(auto& r:roads) {
        in>>r.key>>r.label>>r.width>>r.lanes>>r.speed;
        for(char& c:r.label)if(c=='_')c=' ';
        ring(r.line);
        if(r.line.size()<2)bad();
    }
    nodes.resize(count(1000));
    for(auto& n:nodes) {
        in>>n.at.x>>n.at.y>>n.signals;
        n.roads.resize(count(12));
        for(int& r:n.roads){in>>r;within(r,roads.size());}
    }
    edges.resize(count(2000));
    for(auto& e:edges) {
        in>>e.road>>e.a>>e.b>>e.width>>e.lanes>>e.speed;
        within(e.road,roads.size());within(e.a,nodes.size());within(e.b,nodes.size());
        e.points.resize(count(5000));
        if(e.points.size()<2)bad();
        for(auto& p:e.points)in>>p.x>>p.y>>p.z;
    }
    stops.resize(count(2000));
    for(auto& s:stops){in>>s.road>>s.s>>s.way;within(s.road,roads.size());}
    shapes(road);
    ring(land);ring(canal);ring(water);
    blocks.resize(count(500));
    for(auto& b:blocks){in>>b.name;shapes(b.lots);}
    loose.resize(count(2000));
    for(auto& l:loose)in>>l.kind>>l.at.x>>l.at.y>>l.at.z>>l.yaw;
    beacons.resize(count(500));
    for(auto& b:beacons)in>>b.at.x>>b.at.y>>b.at.z>>b.color.x>>b.color.y>>b.color.z>>b.size>>b.every>>b.kind>>b.phase;
    signals.resize(count(2000));
    for(auto& s:signals){in>>s.node>>s.road;within(s.node,nodes.size());within(s.road,roads.size());}
    places.resize(count(100));
    for(auto& p:places) {
        in>>p.id>>p.kind>>p.at.x>>p.at.y>>p.facing>>p.landmark>>std::ws;
        std::getline(in,p.name);std::getline(in,p.line);
    }
    if(!in || places.empty())bad();
}
