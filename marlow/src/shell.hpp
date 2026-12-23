#pragma once
// How one phone behaves: what is open, how it slides, and what a finger does to
// it, after Slice/PhoneShell.swift. It knows nothing of the world the phone lies
// in; places are in points of its glass. The pages (phone_pages.inl) draw what
// stands here and tell it what on them can be touched.
#include "handset.hpp"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <map>
#include <optional>
#include <string>
#include <utility>
#include <vector>

namespace handset {
struct P2 { float x=0,y=0; };
struct Box {
    float x=0,y=0,w=0,h=0;
    bool has(P2 p,float grow=0) const {return p.x>=x-grow && p.x<x+w+grow && p.y>=y-grow && p.y<y+h+grow;}
    P2 mid() const {return {x+w/2,y+h/2};}
};
// A value that goes where it is sent the way a well-made drawer does: quick,
// soft at the end, never past it.
struct Glide {
    float at=0,goal=0,speed=0,stiff=17;
    Glide(float v=0,float k=17):at(v),goal(v),stiff(k){}
    bool moves() const {return at!=goal || speed!=0;}
    void step(float dt){
        if(!moves())return;
        float d=at-goal,b=speed+stiff*d,e=std::exp(-stiff*dt);
        at=goal+(d+b*dt)*e;speed=(speed-b*stiff*dt)*e;
        if(std::abs(at-goal)<.002f && std::abs(speed)<.02f){at=goal;speed=0;}
    }
    void set(float v){at=goal=v;speed=0;}
    void hold(float v){at=v;speed=0;} // by a finger: it is where the finger says
};
enum class App { phone,messages,recorder,mail,clock,calendar,weather,photos,camera,maps,music,notes,sums,web,settings,count };
inline const char* key(App a){
    static const char* all[]={"phone","messages","recorder","mail","clock","calendar","weather","photos","camera","maps","music","notes","sums","web","settings"};
    return all[int(a)];
}
inline std::string name(App a){
    if(a==App::sums)return "Calculator";
    std::string s=key(a);
    s[0]=char(s[0]-32);
    return s;
}
// The little calculator.
struct Sum {
    std::string shown="0";
    std::optional<double> first;
    std::string sign;
    bool fresh=true;
    static std::string text(double v){
        if(!std::isfinite(v))return "Error";
        char s[40];
        if(std::abs(v)<1e9 && v==std::round(v)){std::snprintf(s,sizeof s,"%lld",(long long)v);return s;}
        std::snprintf(s,sizeof s,"%.6g",v);
        return std::string(s).substr(0,9);
    }
    void press(const std::string& k){
        if(k=="C"){*this={};return;}
        if(k=="+" || k=="−" || k=="×" || k=="÷" || k=="="){
            double v=shown=="Error"?0:std::atof(shown.c_str());
            if(first && (!fresh || k=="="))
                shown=text(sign=="+"?*first+v:sign=="−"?*first-v:sign=="×"?*first*v:sign=="÷"?*first/v:v);
            if(k=="=")first.reset();else first=shown=="Error"?0:std::atof(shown.c_str());
            sign=k=="="?"":k;fresh=true;
        }else if(fresh){shown=k;fresh=false;}
        else if(shown.size()<8)shown=shown=="0"?k:shown+k;
    }
};

struct Act {
    enum Kind { tap,drag,area } kind=tap;
    std::function<void()> go,end;           // tap; the end of a drag
    std::function<void(P2)> begin,pull;     // from the corner of the thing
};
struct Spot { std::string id,name,layer,area; bool on=true; Box rect; Act act; };
struct Banner { App app=App::phone; std::string title,text; std::function<void()> go; };

class Shell {
public:
    static constexpr float W=pageW,H=pageH;
    // where things are
    App app=App::phone;
    Glide front{1},driftX,driftY;           // 0 the home screen, 1 the app; the app's card in the finger's hand
    Glide deep[int(App::count)];            // 0 an app's list, 1 what was opened from it
    Glide lock,pad,sheet,call{0,14},drop;
    std::string tab="recents",thread;
    Sum sum;
    std::optional<Banner> banner;
    float bannerLeft=0;
    bool aside=false;                       // the call goes on, but its page has been pushed aside
    // what it is told and what it tells
    bool wide=false;                        // on its side: x runs along the long edge
    bool still=false;                       // nothing slides
    std::function<void()> opened,leave,shut,refused;
    std::function<void(bool)> click;
    std::vector<Spot> spots;
    std::string pressed,met;                // what the last touch came down on, for the tests
    int missed=0,worked=0;                  // touches that met nothing, one after another; touches that did something
    float no=0;                             // a grey button was pressed: the page shakes its head

    Shell(bool locked,App a):app(a),lock(locked?1.f:0.f){}
    Glide& depth(App a){return deep[int(a)];}
    const Glide& depth(App a) const {return deep[int(a)];}
    // Which page a finger meets.
    std::string layer() const {
        if(wide)return "wide";
        if(call.goal>.5f)return "call";
        if(sheet.goal>.5f)return "sheet";
        if(lock.goal>.5f)return pad.goal>.5f?"pad":"lock";
        return front.goal>.5f?std::string(depth(app).goal>.5f?"deep ":"list ")+key(app):"home";
    }
    bool layerIs(const char* begin) const {return layer().rfind(begin,0)==0;}
    bool rests() const {
        if(finger || !pressed.empty() || no!=0)return false;
        for(auto* g:{&front,&driftX,&driftY,&lock,&pad,&sheet,&call,&drop})if(g->moves())return false;
        for(auto& g:deep)if(g.moves())return false;
        for(auto& s:scrolls)if(s.second.speed!=0)return false;
        return true;
    }

    // ---- going somewhere
    void open(App a,int d=-1,bool once=false){
        if(a!=app && front.at>.5f && !once)front.set(0);
        app=a;front.goal=1;driftX={};driftY={};
        if(d>=0){auto& g=depth(a);if(front.at<.3f || once)g.set(d);else g.goal=d;}
        if(once || still)front.set(1);
    }
    void go(bool d){auto& g=depth(app);g.goal=d;if(still)g.set(g.goal);}
    void home(){front.goal=0;if(still)front.set(0);}
    void notify(Banner b,float seconds=4){banner=std::move(b);bannerLeft=seconds;drop.goal=1;if(still)drop.set(1);}
    void forget(){missed=0;}
    void unnotify(){bannerLeft=0;drop.goal=0;}

    // ---- lists
    struct Roll { float y=0,speed=0,most=9999,seen=0; };
    std::map<std::string,Roll> scrolls;
    float y(const std::string& id) const {auto i=scrolls.find(id);return i==scrolls.end()?0:i->second.y;}
    // How far down it is and how much of it is seen, for the thin bar beside it.
    bool share(const std::string& id,float& at,float& part) const {
        auto i=scrolls.find(id);
        if(i==scrolls.end() || i->second.most<=i->second.seen+2)return false;
        at=std::clamp(i->second.y/(i->second.most-i->second.seen),0.f,1.f);part=i->second.seen/i->second.most;
        return true;
    }
    void measured(const std::string& id,float most,float seen){auto& s=scrolls[id];s.most=most;s.seen=seen;}
    void scroll(const std::string& id,float v){auto& s=scrolls[id];s.y=std::clamp(v,0.f,std::max(0.f,s.most-s.seen));s.speed=0;}

    // ---- time
    void step(float dt){
        for(auto* g:{&front,&driftX,&driftY,&lock,&pad,&sheet,&call,&drop})one(*g,dt);
        for(auto& g:deep)one(g,dt);
        if(bannerLeft>0){bannerLeft-=dt;if(bannerLeft<=0)drop.goal=0;}
        for(auto& [k,s]:scrolls){
            if(finger && area==k)continue;
            float end=std::max(0.f,s.most-s.seen),over=s.y<0?s.y:s.y>end?s.y-end:0;
            if(s.speed==0 && over==0)continue;
            if(over!=0){s.y-=over*(1-std::exp(-dt*13));s.speed*=std::exp(-dt*20);}
            s.y+=s.speed*dt;s.speed*=std::exp(-dt*2.6f);
            if(still)s.speed=0;
            if(std::abs(s.speed)<5){s.speed=0;if(over!=0 && std::abs(over)<.4f)s.y-=over;}
        }
        if(no>0)no=std::max(0.f,no-dt/.36f);
    }

    // ---- a finger. Places on the upright glass, seconds of any clock.
    std::optional<P2> finger;
    void down(P2 raw,double time){
        P2 p=turned(raw);
        finger=p;start=p;trail={{p,time}};
        const std::string l=layer();
        area.clear();
        for(auto& s:spots)if((s.layer==l || s.layer=="bar") && s.act.kind==Act::area && turned(s.rect).has(p))area=s.id;
        bool rolling=false;
        if(!area.empty()){auto& s=scrolls[area];rolling=std::abs(s.speed)>60;s.speed=0;from=s.y;}
        held.reset();
        if(!rolling)held=spot(p,l,7); // the first touch on a running list only stops it
        doing=waiting;pressed.clear();
        met=held?held->id:"nothing";
        if(!held || !held->on)return;
        if(held->act.kind==Act::tap)pressed=held->id;
        else if(held->act.kind==Act::drag && p.y<room().y-18 && (p.x>14 || wide)){
            Box r=turned(held->rect);
            corner={r.x,r.y};
            if(held->act.begin)held->act.begin({p.x-r.x,p.y-r.y});
            doing=dragging;
        }
    }
    void move(P2 raw,double time){
        if(!finger)return;
        P2 p=turned(raw);
        float dx=p.x-start.x,dy=p.y-start.y,h=room().y;
        finger=p;trail.push_back({p,time});
        size_t old=0;
        while(old<trail.size() && time-trail[old].second>.09)old++;
        trail.erase(trail.begin(),trail.begin()+old);
        switch(doing){
        case waiting:{
            if(std::hypot(dx,dy)<=7)return;
            const std::string l=layer();
            const bool rising=dy<0 && std::abs(dy)>std::abs(dx),list=l.rfind("list",0)==0,opened_=l.rfind("deep",0)==0;
            if(start.y>h-26 && rising && (l=="wide" || l=="call" || l=="home" || list || opened_))doing=homing;
            else if(start.x<20 && dx>std::abs(dy) && opened_)doing=backing;
            else if(l=="lock" && rising)doing=unlocking;
            else if(l=="sheet" && dy>std::abs(dx))doing=sheeting;
            else if(drop.goal>.5f && start.y<74 && rising)doing=banning;
            else if(!area.empty() && std::abs(dy)>std::abs(dx)*.8f)doing=scrolling;
            else if(held && turned(held->rect).has(p,12))return; // still on the button: a thumb rolls
            else doing=none;
            pressed.clear();move(raw,time);
            return;}
        case scrolling:{
            auto& s=scrolls[area];
            float end=std::max(0.f,s.most-s.seen),want=from-dy;
            s.y=want<0?want*.45f:want>end?end+(want-end)*.45f:want;
            break;}
        case dragging:if(held && held->act.pull)held->act.pull({p.x-corner.x,p.y-corner.y});break;
        case homing:{
            const std::string l=layer();
            if(l=="wide" || l=="home")break;
            if(l=="call"){call.hold(std::clamp(1+dy/h,0.f,1.f));break;}
            front.hold(std::max(.42f,std::min(1.f,1+dy/h*1.15f)));driftX.hold(dx*.55f);driftY.hold(dy*.30f);
            break;}
        case backing:depth(app).hold(std::clamp(1-dx/room().x,0.f,1.f));break;
        case unlocking:lock.hold(std::max(.35f,std::min(1.f,1+dy/h)));break;
        case sheeting:sheet.hold(std::clamp(1-dy/260,0.f,1.f));break;
        case banning:drop.hold(std::clamp(1+dy/60,0.f,1.f));break;
        case none:break;
        }
    }
    // ok: the finger was lifted, not taken away.
    void up(P2 raw,double time,bool ok=true){
        if(!finger)return;
        move(raw,time);
        const P2 p=*finger;
        const auto was=doing;
        const auto t0=trail.empty()?std::pair<P2,double>{p,time}:trail.front();
        const float dt=float(std::max(.012,time-t0.second));
        const float sign=trail.size()>1 && time-trail.back().second<.08?1.f:0.f;
        const float vx=(p.x-t0.first.x)/dt*sign,vy=(p.y-t0.first.y)/dt*sign;
        const std::string l=layer(),a=area;
        const auto on=held;             // what it does may draw the page anew
        finger.reset();doing=none;pressed.clear();area.clear();held.reset();
        auto say=[&](bool key){if(click)click(key);};
        switch(was){
        case waiting:
            if(!ok)break;
            if(on && !on->on){missed=0;no=1;say(false);if(refused)refused();}
            else if(on && on->act.kind==Act::tap){missed=0;worked++;say(true);if(on->act.go)on->act.go();}
            else if(a.empty())missed++;
            break;
        case scrolling:if(ok)scrolls[a].speed=std::abs(vy)>40?-std::clamp(vy,-2400.f,2400.f):0;missed=0;break;
        case dragging:if(on && on->act.end)on->act.end();missed=0;worked++;break;
        case homing:{
            const bool far=ok && (p.y-start.y<-46 || vy<-320);
            if(far){missed=0;say(false);}
            if(l=="home"){if(far && leave)leave();}
            else if(l=="wide"){if(far)home();}
            else if(l=="call"){if(far)aside=true;}
            else{front.goal=far?0:1;driftX.goal=driftY.goal=0;}
            break;}
        case backing:{
            const bool back=ok && (p.x-start.x>56 || vx>320);
            depth(app).goal=back?0:1;
            if(back){say(false);missed=0;}
            break;}
        case unlocking:lock.goal=1;if(ok && (p.y-start.y<-40 || vy<-260)){missed=0;if(opened)opened();}break;
        case sheeting:if(ok && (p.y-start.y>60 || vy>320)){if(shut)shut();}else sheet.goal=1;missed=0;break;
        case banning:if(ok && p.y-start.y<-14)unnotify();else drop.goal=1;break;
        case none:if(ok)missed++;break;
        }
    }
    // Upright page to what the reader sees, and back.
    P2 turned(P2 p) const {return wide?P2{p.y,W-p.x}:p;}
    P2 upright(P2 p) const {return wide?P2{W-p.y,p.x}:p;}

private:
    enum Doing { none,waiting,scrolling,dragging,homing,backing,unlocking,sheeting,banning } doing=none;
    std::optional<Spot> held;
    P2 start,corner;
    float from=0;
    std::string area;
    std::vector<std::pair<P2,double>> trail;
    bool driven() const {return doing>=homing;}
    void one(Glide& g,float dt){if(g.moves() && !(finger && driven())){if(still)g.set(g.goal);else g.step(dt);}}
    P2 room() const {return wide?P2{H,W}:P2{W,H};}
    Box turned(const Box& r) const {return wide?Box{r.y,W-r.x-r.w,r.h,r.w}:r;}
    std::optional<Spot> spot(P2 p,const std::string& l,float grow) const {
        std::vector<const Spot*> here;
        for(auto& s:spots)if(s.layer==l || s.layer=="bar")here.push_back(&s);
        auto inside=[&](const Spot& s,float g){
            if(!s.on || !turned(s.rect).has(p,g))return false;
            if(!s.area.empty())for(auto* v:here)if(v->id==s.area)return turned(v->rect).has(p);
            return true;
        };
        auto real=[](const Spot& s){return s.act.kind!=Act::area;};
        for(auto i=here.rbegin();i!=here.rend();++i)if(real(**i) && inside(**i,0))return **i;
        for(auto i=here.rbegin();i!=here.rend();++i) // a grey one keeps its touch to itself, and answers
            if(real(**i) && !(*i)->on && turned((*i)->rect).has(p))return **i;
        // a thumb is wider than a small button: the nearest one within reach has it
        const Spot* best=nullptr;
        float most=1e9f;
        for(auto* s:here)if(real(*s) && inside(*s,grow)){
            P2 m=turned(s->rect).mid();
            float d=std::hypot(m.x-p.x,m.y-p.y);
            if(d<most){most=d;best=s;}
        }
        return best?std::optional<Spot>(*best):std::nullopt;
    }
};
}
