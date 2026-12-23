#pragma once
#include <algorithm>

namespace performance {
// Same frame budgets and hysteresis as App/Governor.swift. UI is always
// composited at drawable resolution, independent of the world and mirror.
struct Effort { float scale,mirror; int drops,fps; };
inline constexpr Effort tiers[]={
    {1.f,.50f,12000,60},{.85f,.50f,11000,60},{.74f,.45f,11000,60},
    {.64f,.42f,9000,60},{.55f,.40f,7000,60},{.64f,.40f,7000,30}
};
struct Governor {
    int mode=-1,tier=1,calm=0,hot=0,wait=0,patience=8;
    Effort effort() const {return tiers[tier];}
    void review(int picture,int thermal,bool lowPower,double gpu=0,int missed=0){
        int floor=lowPower || thermal>=3?5:thermal==2?3:thermal==1?1:0;
        int before=tier;
        if(picture!=mode){
            mode=picture;tier=1;patience=8;calm=hot=wait=0;
        }
        switch(mode){
        case 1: tier=floor==5?5:thermal==2?2:0;break;
        case 2: tier=std::max(3,floor);break;
        case 3: tier=5;break;
        default:tier=std::max(tier,floor);break;
        }
        if(tier!=before || mode!=0){calm=hot=0;return;}
        if(!(gpu>0))return;
        if(wait){--wait;return;}
        auto now=effort();
        double frame=1000./now.fps;
        hot=gpu>.82*frame || (missed>now.fps/12 && gpu>.55*frame)?hot+1:0;
        if(hot>=2 && tier<5){
            ++tier;calm=hot=0;wait=2;patience=std::min(120,patience*2);
            return;
        }
        if(tier<=floor){calm=0;return;}
        auto next=tiers[tier-1];
        double ratio=next.scale/now.scale;
        calm=gpu*ratio*ratio<.68*1000/next.fps && missed<=1?calm+1:0;
        if(calm>=patience){--tier;calm=hot=0;wait=3;}
    }
};
// Inactive until the host supplies real GPU timings and power state.
inline Governor governor;
}
