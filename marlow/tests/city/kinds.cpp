// Every kind of car in the traffic against a wall and against the player's:
// the counterpart of game3d/Bench/kinds.swift, line for line.
#include "../../src/ours.hpp"
#include <chrono>
#include <cstdio>
#include <map>
using namespace space;
using crash::Crush;
using crash::Smash;
namespace {
struct Wall:Floor {
    bool open;
    explicit Wall(bool o):open(o) {}
    float reach() const override {return 6;}
    float height(V2) const override {return 0;}
    V3 normal(V2) const override {return {0,0,1};}
    int surface(V2) const override {return 0;}
    Clear clear(V2 p) const override {return {open?6:clamp(p.y,0,6),{0,1}};}
};
double now() {return std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count();}
float cabin(const Crush& c) {float m=0;for(int i:c.bones.core)m=std::max(m,gap(c.rest[i].xyz(),c.bones.at[i]));return m;}
float depth(const Crush& c) {
    float m=0;
    const int nx=c.bones.columns;
    for(int i=0;i<nx;i++)m=std::max(m,std::abs(c.rest[nx+i].y-c.bones.at[nx+i].y));
    return m;
}
}
int main() {
    const Wall wall(false),open(true);
    int bad=0;
    const char* names[]={"bus","coupe","estate","hatch","lorry","pickup","police","sedan","taxi","van"};
    for(const char* k:names) {
        const auto* b=crash::bones(k);
        if(!b){std::printf("%s is missing\n",k);return 1;}
        const auto& s=b->shape;
        std::printf("%s %zu joints %zu bars\n",k,b->at.size(),b->beams.size());
        for(float mph:{15.f,30.f,60.f}) {
            const float v=mph*.447f;
            Smash w;
            Crush c(*b);
            w.cars={&c};
            c.stand({0,s.middle.y-s.rows[0]+.05f,s.middle.z},{},{0,-v,0},{});c.wake();
            int n=0;
            double all=0;
            while(c.awake && n<1200){const double a=now();w.tick(1/240.f,wall);all+=now()-a;n++;}
            std::string out;
            for(auto [way,name]:{std::pair<float,const char*>{pi/2,"side"},{pi,"nose"},{0.f,"back"}}) {
                Smash w;
                Crush me(crash::halden()),c(*b);
                const Quat turn=Quat::about(way,{0,0,1});
                w.cars={&me,&c};
                const bool side=way>1 && way<2;
                const float half=side?*std::max_element(s.half.begin(),s.half.end()):way>2?-s.rows[0]:s.rows.back();
                const V3 mid=turn.act({s.middle.x,s.middle.y,0});
                me.stand({0,half+2.7f,.53f},{},{0,-v,0},{});
                c.stand({mid.x+(side?.3f:.2f),mid.y,s.middle.z},turn,{},{});
                for(int n=1;n<=900;n++) {
                    if(!me.awake)me.stand(me.place+me.velocity/240,{},me.velocity,me.turning);
                    w.tick(1/240.f,open);
                    if(n>60 && !me.awake && !c.awake)break;
                }
                const bool good=c.fine() && me.fine() && !c.awake;
                bad+=!good;
                char line[200];
                std::snprintf(line,sizeof line,"  %s mine %.2f its cabin %.2f v %.1f/%.1f %s",name,depth(me),cabin(c),len(me.velocity),len(c.velocity),good?"":"BAD");
                out+=line;
            }
            std::printf("  %2.0f mph wall: %.2f m, cabin %.2f, back at %.1f, %.0f g, asleep after %.2f s, %.3f ms a tick; %s\n",mph,depth(c),cabin(c),c.velocity.y,c.peak/9.81f,n/240.f,all/n,out.c_str());
        }
    }
    return bad>0;
}
