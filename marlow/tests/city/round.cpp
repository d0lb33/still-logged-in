// The other half of round/main.swift: rooms.cpp itself, without a GPU.
#define SOKOL_GFX_IMPL
#define SOKOL_DUMMY_BACKEND
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL
#include "rooms.cpp"
namespace prefs { bool calm(){return false;} }
int main(){
    using namespace rooms;
    sg_desc d{};sg_setup(&d);
    theatre.maps.resize(256);
    if(!readScene(theatre.halls[0],"room_lobby.bin") || !readScene(theatre.halls[1],"room_upstairs.bin") || !doorstep(theatre.halls[0]))return 1;
    player.front.at=player.stair.at=1;
    const float from[2][2]={{-1.6f,-.5f},{4.9f,4.7f}};
    for(int k=0;k<2;k++)for(int i=0;i<17;i++)for(int j=0;j<14;j++)for(int a=0;a<8;a++)for(int more=0;more<2;more++){
        V3 p{from[k][0]+i*.2f,from[k][1]+j*.2f,.16f};
        const float w=float(a)*space::pi/4+.1f;
        const Floor f=floorAt(p.x,p.y,p.z);
        if(f.clearance<radius)continue;
        p.z=f.z;
        Aside r;
        std::printf("%d %d %d %d %d ",k,i,j,a,more);
        if(!around(p,{std::sin(w),std::cos(w),0},more,r)){std::puts("none");continue;}
        std::printf("%zu through %.3f %.3f ",r.points.size(),r.through.x,r.through.y);
        for(size_t n=0;n<r.points.size();n++)std::printf("%s%.3f %.3f",n?", ":"",r.points[n].x,r.points[n].y);
        std::puts("");
    }
}
