#include "roads.hpp"
#include <cmath>
#include <cstdio>
#include <cstdlib>

static void require(bool ok,const char* message){
    if(!ok){std::fprintf(stderr,"Traffic test: %s\n",message);std::exit(1);}
}

int main(){
    Drive d;
    require(d.load(),"could not load the city ground");
    Roads roads;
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
}
