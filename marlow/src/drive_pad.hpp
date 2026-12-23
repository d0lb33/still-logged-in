#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include "edges.hpp"
#include "settings.hpp"

// Where CityHud (src/ios/DriveControls.swift) has them, in points.
struct PadLayout {
    static constexpr float reach=74;
    static constexpr float round=25;
    float width,height;
    Edges safe{};
    bool wide=width>height;
    float left=std::max(safe.left,16.f)+(wide?2:0);
    float right=width-std::max(safe.right,16.f)-(wide?2:0),bottom=height-std::max(safe.bottom,14.f)-(wide?4:10);
    float gasWidth=wide?66:64,gasHeight=wide?122:128;
    float brakeWidth=wide?78:74,brakeHeight=wide?88:90;
    float split=right-gasWidth-6,edge=split-6-brakeWidth;
    float stop=edge+brakeWidth*.5f,gas=right-gasWidth*.5f;
    // The round ones: the hand brake, the view, the horn, the door.
    float handY=bottom-brakeHeight-39,viewY=bottom-gasHeight-39;
    static int way(){return int(prefs::get(PrefSteering));} // 0 a slide, 1 two buttons, 2 the phone itself
    float hornY()const{return bottom-(way()==1?106:97);}
    float doorX=wide?edge-39:stop,doorY=wide?bottom-25:handY-62;
    bool pedal(float x,float y)const {
        return x>edge-14 && y>bottom-(x>split?gasHeight:brakeHeight)-10;
    }
    float buttonX(float side)const{return left+34+(side>0?82:0);}
    float buttonY()const{return bottom-34;}
    int direction(float x,float y)const{
        for(int d:{-1,1})if(std::hypot(x-buttonX(d),y-buttonY())<=37)return d;
        return 0;
    }
    // What the thumbs need, as left, top, right, bottom: nothing else may lie there.
    struct Rect {float x0,y0,x1,y1;};
    std::vector<Rect> taken()const {
        auto about=[](float x,float y,float r){return Rect{x-r,y-r,x+r,y+r};};
        std::vector<Rect> out{{split+6,bottom-gasHeight,right,bottom},{edge,bottom-brakeHeight,edge+brakeWidth,bottom},
            about(stop,handY,round),about(gas,viewY,round),about(left+27,hornY(),round),about(doorX,doorY,round)};
        if(way()==1)for(float side:{-1.f,1.f})out.push_back(about(buttonX(side),buttonY(),33));
        else if(!way())out.push_back({left,bottom-56,left+192,bottom-12});
        return out;
    }
    bool slide(float x,float y)const {
        return x<width*(wide?.44f:.52f) && y>height*(wide?.38f:.60f);
    }
};

// The controls of this picture. aspect: for a caller that has no picture yet.
inline PadLayout padLayout(float aspect=1){
    if(glassPoints.width>0)return {glassPoints.width,glassPoints.height,glassPoints.edge};
    return {416*std::max(1.f,aspect),416*std::max(1.f,1/aspect)};
}

// Mirrors CityHud's default slide steering and pressure-sensitive pedals.
struct DrivePad {
    bool steering=false,pressing=false,onGas=false;
    float center=0,y=0,aim=0,pressure=0;
    // One finger on each pedal: when one lets go the other counts, as hard as it presses.
    struct Foot {uintptr_t id;bool gas;float start,push;};
    std::vector<Foot> feet;
    float steer=0,gas=0,brake=0;
    float quiet[3]{},opacity[3]{1,1,1};
    void slide(float x) {
        float distance=std::clamp(x-center,-PadLayout::reach-14,PadLayout::reach+14);
        center=x-distance;
        aim=std::clamp(distance/PadLayout::reach,-1.f,1.f);
    }
    // The thumb may roll from one pedal to the other without lifting.
    void press(bool accelerating,float point,uintptr_t id=0) {
        auto f=std::find_if(feet.begin(),feet.end(),[&](auto& f){return f.id==id;});
        if(f==feet.end())f=feet.insert(f,{id,accelerating,point,0});
        else if(f->gas!=accelerating){f->gas=accelerating;f->start=point;}
        f->push=std::clamp(.58f+(f->start-point)/62,.08f,1.f);
        f->start=point+(f->push-.58f)*62;
        pressing=true;onGas=accelerating;pressure=f->push;
    }
    void lift(uintptr_t id=0) {
        feet.erase(std::remove_if(feet.begin(),feet.end(),[&](auto& f){return f.id==id;}),feet.end());
        pressing=!feet.empty();
        if(pressing){onGas=feet.front().gas;pressure=feet.front().push;}
    }
    // veil: there is something to watch, and the controls step aside until a
    // finger wants them. 2: even then, for the car may not move.
    void sample(float dt,int veil=0,bool touched=false){
        auto toward=[dt](float& v,float target,float rate){
            v+=std::clamp(target-v,-rate*dt,rate*dt);
        };
        bool buttons=prefs::on(PrefSteering);
        float rate=buttons?(steer*aim<0?6.f:2.6f):9;
        const float feel=prefs::get(PrefFeel),x=std::clamp(aim*(.7f+.3f*feel),-1.f,1.f); // fine in the middle, full at the end
        toward(steer,steering?(buttons?aim:.42f*x+.58f*x*x*x):0,steering?rate*feel:9);
        toward(gas,pressing && onGas?pressure:0,7);
        toward(brake,pressing && !onGas?pressure:0,8);
        if(steering)quiet[0]=0;
        if(pressing)quiet[1]=0;
        constexpr float rest[]={.34f,.46f,.5f};
        for(int i=0;i<3;i++){
            quiet[i]+=dt;
            float target=veil==2 || (veil==1 && !touched && !steering && !pressing)?0:quiet[i]<.6f?1:quiet[i]<5?.8f:rest[i];
            opacity[i]+=(target-opacity[i])*(1-std::exp(-dt*(target>opacity[i]?14:2.2f)));
        }
    }
};
