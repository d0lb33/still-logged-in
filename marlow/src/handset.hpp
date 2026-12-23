#pragma once
#include <algorithm>
#include <cmath>

// Both the close-up camera and the full-resolution type pass use this glass.
// The model's front plane is 64.3 by 139.6 mm, normal toward the eye.
namespace handset {
struct Thumb {
    float x=1,y=.74f,press=0,weight=0;
};
struct Motion {
    Thumb thumb[2];
    bool sideways=false,down=false;
    float x=0,y=0,linger=0;
    void touch(int phase,float u,float v){
        if(phase==3){down=false;linger=0;return;}
        x=std::clamp(u,0.f,1.f);
        y=std::clamp(v,0.f,1.f);
        down=phase<2;
        // Keep even a tap delivered entirely between display ticks visible.
        if(phase==0)linger=.135f;
    }
    void advance(float dt,bool wide){
        if(wide!=sideways){
            sideways=wide;
            for(auto& t:thumb)t={};
            down=false;linger=0;
        }
        bool active=down || linger>0;
        linger=std::max(0.f,linger-dt);
        for(int i=0;i<2;i++){
            auto& t=thumb[i];
            bool mine=active && (wide?(x>=.5f)==(i==0):i==0);
            bool reach=mine || (!wide && !i);
            if(wide && mine && !t.weight)t={.28f,.05f,0,0};
            t.weight+=((reach?1.f:0.f)-t.weight)*std::min(1.f,dt*14);
            if(t.weight<.002f){t={};continue;}
            if(reach){
                float u=mine?(wide?1-y:x):1;
                float v=mine?(wide?(i?x:1-x):1-y):.74f;
                t.x+=(u-t.x)*(1-std::exp(-dt*19));
                t.y+=(v-t.y)*(1-std::exp(-dt*19));
                t.press+=((mine?1.f:0.f)-t.press)*(1-std::exp(-dt*34));
            }
        }
    }
};
struct Glass {
    float x=0,y=0,w=0,h=0; // centre and span, from top left, in viewport units
    bool wide=false;
};
inline Glass place(float aspect,bool landscapePage,bool jules,float lift){
    constexpr float ratio=.0643f/.1396f;
    bool wide=landscapePage && aspect>1.44f;
    float shape=wide?1/ratio:ratio;
    float height=std::min(wide?.81f:aspect>1?.87f:.80f,(wide?.82f:.84f)*aspect/shape);
    float x=jules && aspect>1.22f?.69f:.5f;
    return {x,.5f+(1-lift)*.95f,height*shape/aspect,height,wide};
}
}
