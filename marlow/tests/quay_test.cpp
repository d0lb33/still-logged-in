#include "roads.hpp"
#include "story.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

namespace {
constexpr float step = 1.f/60, pi = 3.14159265f;
constexpr MapPoint sam{story::samX,story::samY}, hill{story::hillX,story::hillY};

void require(bool ok,const char* message) {
    if (!ok) { std::fprintf(stderr,"Quay: %s\n",message); std::exit(1); }
}

float gap(MapPoint a,MapPoint b) { return std::hypot(a.x-b.x,a.y-b.y); }

struct Parking { MapPoint at; float yaw; };

// Reference Roam.park(near:). roads.dat drops lane counts. Marlow Passage
// (4.7 m) is the only zero-lane edge in this plan and must be skipped.
Parking park(const Roads& roads,const CityGround& ground,MapPoint p) {
    float best=1e9f, width=0;
    MapPoint at{}, u{};
    for (const Road& road : roads.streets) {
        if (road.width==4.7f) continue;
        for (size_t i=1;i<road.points.size();++i) {
            auto a=road.points[i-1], b=road.points[i];
            float length=gap(a,b);
            if (length<=.1f) continue;
            MapPoint v{(b.x-a.x)/length,(b.y-a.y)/length};
            float t=std::clamp((p.x-a.x)*v.x+(p.y-a.y)*v.y,0.f,length);
            MapPoint q{a.x+t*v.x,a.y+t*v.y};
            if (gap(q,p)<best) { best=gap(q,p); at=q; u=v; width=road.width; }
        }
    }
    require(width>0,"no drivable street");
    if ((p.x-at.x)*u.y-(p.y-at.y)*u.x<0) u={-u.x,-u.y};
    float offset=width/2-1.35f;
    for (float k : {0,6,-6,12,-12,18,-18}) {
        MapPoint q{at.x+offset*u.y+k*u.x,at.y-offset*u.x+k*u.y};
        if (ground.clearance(q.x,q.y)>1 || k==-18) return {q,std::atan2(u.x,u.y)};
    }
    std::abort();
}

void exitCar(Drive& d) {
    require(d.canLeave() && d.toggleCar() && !d.driving,"blocked car exit");
    for (int i=0;i<180 && !d.canEnter();++i) d.update(step,{}); // Out of the seat, the door shut by hand: a little over a second.
    require(d.canEnter() && d.ground.clearance(d.camera.x,d.camera.y)>.29f,"unsafe exit");
}

Parking checkParking(Drive& d,const Roads& roads,MapPoint target,Parking expected) {
    const auto spot=park(roads,d.ground,target);
    const auto p=spot.at;
    require(gap(p,expected.at)<.02f && std::abs(spot.yaw-expected.yaw)<.002f,
            "kerb differs from Swift story placement");
    const float sx=std::sin(spot.yaw), sy=std::cos(spot.yaw);
    // A clear centre alone does not guarantee that both bumpers fit.
    for (int i=-10;i<=10;++i) for (int j=-4;j<=4;++j) {
        float along=2.375f*i/10, across=.86f*j/4;
        require(d.ground.clearance(p.x+sx*along+sy*across,p.y+sy*along-sx*across)>.15f,
                "parked car overlaps street furniture");
    }
    d.spawn(p.x,p.y,spot.yaw);
    exitCar(d);
    std::printf("Kerb (%.3f,%.3f) yaw %.5f, exit (%.2f,%.2f)\n",
                p.x,p.y,spot.yaw,d.camera.x,d.camera.y);
    return spot;
}

void walk(Drive& d,MapPoint to) {
    Controls input;
    input.forward=1;
    for (int frame=0;frame<25*60;++frame) {
        const auto& eye=d.camera;
        if (gap({eye.x,eye.y},to)<.18f) return;
        float turn=std::remainder(std::atan2(to.x-eye.x,to.y-eye.y)-eye.yaw,2*pi);
        d.look(400*std::clamp(turn,-.06f,.06f),0);
        d.update(step,std::abs(turn)<.3f ? input : Controls{});
    }
    std::fprintf(stderr,"Stuck walking at (%.2f,%.2f) towards (%.2f,%.2f)\n",
                 d.camera.x,d.camera.y,to.x,to.y);
    std::exit(1);
}

void driveHill(Drive& d,Roads& roads) {
    const auto& c=d.car;
    MapPoint start{c.x,c.y};
    roads.destination(hill,start);
    require(roads.navigating && roads.route.size()>1 && gap(roads.route.back(),hill)<9,
            "no road route from Sam to lookout");
    std::printf("Direct navigation %.1f m via (%.1f,%.1f)\n",roads.metres,roads.route[1].x,roads.route[1].y);

    // The shortest route heads west. Make a slow left U-turn on Harbour
    // from the east-facing kerb, then follow the road graph without traffic.
    std::vector<MapPoint> path{{-1,-21},{2,-17},{1,-12},{-4,-11}};
    path.insert(path.end(),roads.route.begin(),roads.route.end());
    size_t i=0;
    float distance=0;
    for (int frame=0;frame<180*60;++frame) {
        MapPoint at{c.x,c.y};
        while (i+1<path.size() && gap(at,path[i])<5.5f) ++i;
        auto q=path[i];
        float turn=std::remainder(std::atan2(q.x-c.x,q.y-c.y)-c.yaw,2*pi);
        float speed=std::min(6.f,.65f*gap(at,path.back()));
        if (i<5 || std::abs(turn)>.4f) speed=std::min(speed,4.f);
        Controls input;
        input.steer=std::clamp(2*turn-.18f*c.yawRate,-1.f,1.f);
        input.throttle=std::clamp((speed-c.speed)*.6f,0.f,1.f);
        input.brake=std::clamp((c.speed-speed)*.4f,0.f,1.f);
        d.update(step,input);
        distance+=gap(at,{c.x,c.y});
        if (c.impact>0 || c.scrape>0) {
            std::fprintf(stderr,"Collision at (%.2f,%.2f) towards (%.2f,%.2f)\n",c.x,c.y,q.x,q.y);
            std::exit(1);
        }
        if (i+1==path.size() && gap({c.x,c.y},path.back())<2 && std::abs(c.speed)<.4f) break;
    }
    Controls stop;
    stop.handbrake=1;
    for (int frame=0;frame<60;++frame) d.update(step,stop);
    std::printf("Drove %.1f m to (%.2f,%.2f), speed %.2f m/s\n",distance,c.x,c.y,c.speed);
    require(i+1==path.size() && gap({c.x,c.y},hill)<38 && std::abs(c.speed)<1.2f,
            "missed lookout arrival gate");
    exitCar(d);
}
} // namespace

int main() {
    Drive d;
    require(d.load(),"missing city ground");
    Roads roads;
    roads.load();
    const auto street=checkParking(d,roads,{6,-4.5f},{{6,-6.25f},-pi/2});
    const auto pickup=checkParking(d,roads,{-8,-20},{{-8,-22.15f},pi/2});
    checkParking(d,roads,hill,{{-95.629f,387.101f},-1.69351f});
    checkParking(d,roads,{3,-4.5f},{{3,-6.25f},-pi/2});
    walk(d,{-.6f,-7.8f}); // Round the front bumper before turning to the doors.
    walk(d,{0,-.6f});
    require(std::abs(d.camera.x)<3.2f && d.camera.y>-.95f,"missed Marlow handoff");
    std::printf("Marlow handoff (%.2f,%.2f)\n",d.camera.x,d.camera.y);

    // Slice.street starts on the pavement after the interior sequence.
    d.spawn(street.at.x,street.at.y,street.yaw,false);
    d.camera.x=0; d.camera.y=-3.6f; d.camera.yaw=pi;
    d.camera.z=d.ground.height(0,-3.6f)+1.60f;
    walk(d,{sam.x,-22});
    walk(d,sam);
    require(!d.driving && gap({d.camera.x,d.camera.y},sam)<9,"missed Sam");
    std::printf("Sam (%.2f,%.2f)\n",d.camera.x,d.camera.y);

    d.spawn(pickup.at.x,pickup.at.y,pickup.yaw);
    driveHill(d,roads);
}
