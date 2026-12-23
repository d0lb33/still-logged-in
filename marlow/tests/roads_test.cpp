#include "roads.hpp"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

static void require(bool ok,const char* message){
    if(!ok){std::fprintf(stderr,"Traffic test: %s\n",message);std::exit(1);}
}

// At about 223 s a taxi turning left from Park Street used to lock up
// against a westbound hatchback. Keep the player well away from the junction.
static void millStreet(Drive& d) {
    Roads roads;
    roads.load();
    d.spawn(3,-6.25f,-1.5707963f);
    d.camera.x=-100; d.camera.y=165;
    // Include the queues on both approaches. Moving the deadlock back
    // behind the stop lines would otherwise leave the intersection clear.
    struct Stop { MapPoint at; int seconds; };
    std::vector<Stop> waiting;
    int longest=0;
    bool east=false,west=false;
    constexpr int hz=60;
    for(int frame=0;frame<=360*hz;++frame) {
        roads.update(d,1.f/hz,frame*(1.f/hz));
        if(frame%hz) continue;
        std::vector<Stop> next;
        for(const auto& c:roads.visible) {
            float radius=std::hypot(c.x+112,c.y-150);
            if(radius>16) continue;
            if(frame>224*hz && radius<5 && c.speed>2) {
                east |= std::sin(c.yaw)>.8f;
                west |= std::sin(c.yaw)<-.8f;
            }
            if(c.speed>=.2f) continue;
            Stop stop{{c.x,c.y},1};
            for(const auto& prev:waiting) {
                if(std::hypot(c.x-prev.at.x,c.y-prev.at.y)<.5f)
                    stop={prev.at,prev.seconds+1};
            }
            next.push_back(stop);
            if(stop.seconds>longest) longest=stop.seconds;
            require(stop.seconds<56,"Mill and Park blocked for two signal cycles");
        }
        waiting.swap(next);
    }
    require(east && west,"missing Park Street traffic after 224 s");
    std::printf("Mill and Park: longest stationary queue position %d s, both directions moving\n",longest);
}

int main(){
    Drive d;
    require(d.load(),"could not load the city ground");
    Roads roads;
    roads.load();
    d.camera.x=0;d.camera.y=-5;
    roads.update(d,0,0);
    require(!roads.people.empty(),"no pedestrians by the Marlow");
    for(auto& car:roads.visible)require(car.driverId>0 && std::isfinite(car.lean),"traffic without a driver");
    for(int frame=1;frame<3600;++frame){
        roads.update(d,1.f/30,frame/30.f);
        for(auto& p:roads.people){
            require(d.ground.edge(p.x,p.y)>.1f && d.ground.clearance(p.x,p.y)>.25f,"walker left pavement");
            require(p.model>=0 && p.model<10 && p.speed>=0 && p.speed<2,"invalid pedestrian");
        }
    }
    roads.load();
    require(roads.trafficCount()>0,"no active drivers");
    // Every point of every authored road must be reachable from Maya's quay.
    int destinations=0;
    for(const auto& street:roads.streets) for(auto point:street.points){
        MapPoint from{d.car.x,d.car.y};
        if(std::hypot(point.x-from.x,point.y-from.y)<=20) continue;
        roads.destination(point,from);
        require(roads.navigating && roads.metres>0 && !roads.route.empty(),"unreachable road");
        require(std::hypot(roads.route.back().x-point.x,roads.route.back().y-point.y)<2.5f,"wrong route endpoint");
        ++destinations;
    }
    require(destinations>0,"no roads");
    roads.cancel();
    // Observe four separate districts without drawing. Sample body corners
    // along the turns and check that the moving models stay on the road.
    constexpr MapPoint eyes[]={{-8,-24},{37,71},{33,208},{-200,23}};
    int checks=0,moving=0,stopped=0,left=0,right=0,steering=0;
    int tick=0;
    for(auto eye:eyes){
        d.camera.x=eye.x;d.camera.y=eye.y;
        for(int frame=0;frame<120*60;frame++,tick++){
            roads.update(d,1.f/60,tick/60.f);
            if(frame%12)continue;
            for(const auto& c:roads.visible){
                require(std::isfinite(c.yaw) && std::isfinite(c.spin) && std::abs(c.steer)<=.56f,"invalid pose");
                float cx=std::cos(c.yaw),sx=std::sin(c.yaw);
                require(d.ground.clearance(c.x,c.y)>.87f,"center intersects obstacle");
                for(float a:{-1.8f,1.8f})for(float b:{-.8f,.8f}){
                    float gap=d.ground.clearance(c.x+sx*a+cx*b,c.y+cx*a-sx*b);
                    require(gap>.01f,"corner intersects obstacle");
                }
                ++checks;
                moving+=c.speed>3;stopped+=c.speed<.2f;
                left+=c.blink<0;right+=c.blink>0;steering+=std::abs(c.steer)>.1f;
            }
        }
    }
    require(moving && stopped && left && right && steering,"missing motion, brake, steering or signal behavior");
    std::printf("Roads: %d routes, %d drivers, %d visible poses, both indicators and steering verified\n",
                destinations,roads.trafficCount(),checks);
    millStreet(d);
}
