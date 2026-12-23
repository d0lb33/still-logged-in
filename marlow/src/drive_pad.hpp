#pragma once
#include <algorithm>
#include <cmath>
#include "settings.hpp"

// Dimensions are in HUD points. Draw and hit testing must scale together.
struct PadLayout {
    static constexpr float reach=74;
    float width,height;
    bool wide=width>height;
    float left=wide?std::min(56.f,18.f+std::max(0.f,width-500)*.16f):16.f;
    float right=width-left, bottom=height-(wide?24:44);
    float gasWidth=wide?66:64,gasHeight=wide?122:128;
    float brakeWidth=wide?78:74,brakeHeight=wide?88:90;
    float split=right-gasWidth-6,edge=split-6-brakeWidth;
    bool pedal(float x,float y)const {
        return x>edge-14 && y>bottom-(x>split?gasHeight:brakeHeight)-10;
    }
    float buttonX(float side)const{return left+42+(side>0?83:0);}
    float buttonY()const{return bottom-38;}
    int direction(float x,float y)const{
        for(int d:{-1,1})if(std::hypot(x-buttonX(d),y-buttonY())<=37)return d;
        return 0;
    }
    bool slide(float x,float y)const {
        return x<width*(wide?.44f:.52f) && y>height*(wide?.38f:.60f);
    }
};

// Mirrors CityHud's default slide steering and pressure-sensitive pedals.
struct DrivePad {
    bool steering=false,pressing=false,onGas=false;
    float center=0,y=0,start=0,aim=0,pressure=0;
    float steer=0,gas=0,brake=0;
    float quiet[3]{},opacity[3]{1,1,1};
    void slide(float x) {
        float distance=std::clamp(x-center,-PadLayout::reach-14,PadLayout::reach+14);
        center=x-distance;
        aim=std::clamp(distance/PadLayout::reach,-1.f,1.f);
    }
    void press(bool accelerating,float point) {
        if(!pressing || accelerating!=onGas)start=point;
        pressing=true;
        onGas=accelerating;
        pressure=std::clamp(.58f+(start-point)/62,.08f,1.f);
        start=point+(pressure-.58f)*62;
    }
    void sample(float dt){
        auto toward=[dt](float& v,float target,float rate){
            v+=std::clamp(target-v,-rate*dt,rate*dt);
        };
        bool buttons=prefs::on(PrefSteering);
        float rate=buttons?(steer*aim<0?6.f:2.6f):9;
        toward(steer,steering?(buttons?aim:.42f*aim+.58f*aim*aim*aim):0,steering?rate*prefs::get(PrefFeel):9);
        toward(gas,pressing && onGas?pressure:0,7);
        toward(brake,pressing && !onGas?pressure:0,8);
        if(steering)quiet[0]=0;
        if(pressing)quiet[1]=0;
        constexpr float rest[]={.34f,.46f,.5f};
        for(int i=0;i<3;i++){
            quiet[i]+=dt;
            float target=quiet[i]<.6f?1:quiet[i]<5?.8f:rest[i];
            opacity[i]+=(target-opacity[i])*(1-std::exp(-dt*(target>opacity[i]?14:2.2f)));
        }
    }
};
