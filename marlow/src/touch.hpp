#pragma once
#include "MarlowBridge.h"
#include "drive.hpp"
#include "rooms.hpp"
#include <algorithm>
#include <cmath>
#include <unordered_map>

// Android and browser touch hosts use the same screen-space gesture thresholds
// as the UIKit surface. A gesture keeps its job until release or cancellation.
class TouchSurface {
    enum Job { walk, look, door, spin, steer, pedal };
    struct Finger { Job job; float x,y,startX,startY,began,moved=0; int side=0; };
    std::unordered_map<uintptr_t,Finger> fingers;
    float gap=0;
    // Each finger lets go of its own side only.
    void turn(DrivePad& pad){
        int sum=0;
        pad.steering=false;
        for(auto& f:fingers)if(f.second.job==steer){pad.steering=true;sum+=f.second.side;}
        pad.aim=float(std::clamp(sum,-1,1));
    }
    void holding(Drive& game){
        game.holding=false;
        if(game.driving)for(auto& f:fingers)game.holding|=f.second.job==look;
    }
public:
    bool touched()const {return !fingers.empty();}
    void clear(){fingers.clear();gap=0;MarlowReleaseDoor();}
    void input(Drive& game,uintptr_t id,int phase,float x,float y,float aspect,float time,bool indoor){
        contact(game,id,phase,x,y,aspect,time,indoor);
        holding(game);
    }
private:
    void contact(Drive& game,uintptr_t id,int phase,float x,float y,float aspect,float time,bool indoor){
        float sx=390*std::max(1.f,aspect),sy=390*std::max(1.f,1/aspect);
        const PadLayout layout=padLayout(aspect);
        float px=x*layout.width,py=y*layout.height;
        auto& pad=game.pad;
        if(!phase){
            bool walking=false;
            for(auto& entry:fingers)walking|=entry.second.job==walk;
            Job job=look;
            if(game.driving){
                if(layout.pedal(px,py)){
                    job=pedal;
                    pad.press(px>layout.split,py,id);
                }else if(prefs::on(PrefSteering)?layout.direction(px,py)!=0:!pad.steering && layout.slide(px,py)){
                    job=steer;pad.steering=true;pad.aim=0;
                    pad.center=std::max(px,layout.safe.left+40);pad.y=std::min(py,layout.height-std::max(layout.safe.bottom,10.f)-24);
                }
            }else if(indoor && rooms::holding())job=spin;
            else if(indoor && !prefs::on(PrefTapDoors) && MarlowGrab(x,y))job=door;
            else if(x<.45f && !walking)job=walk;
            fingers[id]={job,x,y,x,y,time};
            if(job==steer && prefs::on(PrefSteering)){fingers[id].side=layout.direction(px,py);turn(pad);}
            if(job==look && indoor)for(auto& entry:fingers){
                auto& other=entry.second;
                if(entry.first==id || other.job!=look)continue;
                gap=std::hypot((x-other.x)*sx,(y-other.y)*sy);
                fingers[id].moved=other.moved=100;
                break;
            }
            return;
        }
        auto it=fingers.find(id);
        if(it==fingers.end())return;
        Finger& f=it->second;
        float dx=x-f.x,dy=y-f.y;
        f.x=x;f.y=y;
        f.moved=std::max(f.moved,std::hypot((x-f.startX)*sx,(y-f.startY)*sy));
        if(phase>=2){
            if(f.job==walk)game.touch(id,2,x,y,aspect);
            if(f.job==door)MarlowReleaseDoor();
            if(f.job==pedal)pad.lift(id);
            const bool steered=f.job==steer;
            if(f.job==look && gap>0){MarlowPinch(0);gap=0;}
            bool tap=phase==2 && indoor && f.moved<12 && time-f.began<.45f;
            fingers.erase(it);
            if(steered)turn(pad);
            if(tap)MarlowTap(x,y);
            return;
        }
        if(f.job==walk){
            if(f.moved>9){
                if(!game.camera.stickActive)game.touch(id,0,f.startX,f.startY,aspect);
                game.touch(id,1,x,y,aspect);
            }
            return;
        }
        if(f.job==steer){
            if(prefs::on(PrefSteering)){f.side=layout.direction(px,py);turn(pad);}
            else pad.slide(px);
            return;
        }
        if(f.job==pedal){pad.press(px>layout.split,py,id);return;}
        if(f.job==spin){rooms::spin(game.camera,dx,dy);return;}
        if(f.job==door){MarlowPull(dx,dy);return;}
        if(indoor)for(auto& entry:fingers){
            auto& other=entry.second;
            if(entry.first==id || other.job!=look)continue;
            f.moved=other.moved=100;
            float span=std::hypot((x-other.x)*sx,(y-other.y)*sy);
            if(gap>0 && span>0)MarlowPinch(span/gap);
            gap=span;
            return;
        }
        float gain=2.24f*prefs::get(PrefLook);
        MarlowLook(dx*sx*gain,dy*sy*gain*(prefs::on(PrefInvert)?-1:1));
    }
};
