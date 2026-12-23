#include "din.hpp"
#include "stage_sound.hpp"
#include <map>
#include <set>
#include <utility>

// city/Din.swift. The numbers are the ones over there.
namespace din {
namespace {
using std::clamp;
using std::max;
using std::min;
using space::V3;
using crash::News;
using crash::One;

struct Ear {
    V3 was;bool up=false;float age=0,blow=0;bool told=true,big=false;int side=0;
    float folded=0;int torn=0;float bank=0,wait=0,boom=0,rub=0;bool rubbing=false;
    std::vector<float> fall;float after=0;int ticks=0;bool hissing=false;float horn=0;bool leaked=false,heard=false;
};
std::map<int,Ear> ears;
std::set<int> jets;
std::vector<News> newsNow;
float hitNow=0;
V3 eye;float lid=1;bool inside=true;
uint32_t rng=88172645u;
float dice(float a,float b){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return a+(b-a)*(float(rng>>8)/16777216);}
void tell(const News& n){if(n.kind==News::hit)hitNow=max(hitNow,n.hard);if(newsNow.size()<256)newsNow.push_back(n);}
stagesound::At place(V3 p){return {p.x,p.y,p.z};}
std::string named(const char* what,int id){return std::string(what)+" "+std::to_string(id);}

void say(const char* n,const One& o,const V3* at,float volume,float rate=1){
    if(!(volume>.03f))return;
    if(o.own && inside){stagesound::car::hit(n,min(1.2f,volume),rate*dice(.93f,1.07f));return;}
    const V3 p=at?*at:o.at;
    if(space::len2(p-eye)>=120*120)return;
    const auto q=place(p);
    stagesound::play(n,&q,min(1.f,volume)*lid,rate*dice(.93f,1.07f));
}
void quiet(int k){
    ears.erase(k);
    for(auto* n:{"rub","hiss","stuck"})stagesound::stop(named(n,k),.6f);
}
void news(News::Kind kind,const One& c,float hard=0,int side=0,bool both=false){
    News n{};n.kind=kind;n.side=side;n.hard=hard;n.both=both;n.id=c.id;n.at=c.at;
    tell(n);
}

void hear(const One& c,float dt){
    if(!c.bones)return;
    const float weight=c.bones->total/1100,deep=clamp(std::pow(weight,-.22f),.6f,1.1f);     // a lorry folds an octave lower than a hatchback
    auto it=ears.find(c.id);
    if(it==ears.end()){
        Ear e;e.was=c.velocity;e.folded=c.folded;e.torn=c.torn;e.leaked=c.leaks;
        ears.emplace(c.id,std::move(e));return;
    }
    if(c.folded<it->second.folded){                                                         // mended
        quiet(c.id);
        it=ears.emplace(c.id,Ear{}).first;it->second.was=c.velocity;
    }
    Ear& e=it->second;
    e.age+=dt;e.wait-=dt;
    const V3* struck=c.struck>1?&c.struckAt:nullptr;

    // The blow itself.
    if(c.awake && !e.up){
        if(e.told)e.blow=0;
        e.age=0;e.told=e.heard=e.big=false;e.boom=0;e.side=0;
        // from where the first push came
        const V3 f=c.struckAt-c.at;const float a=dot(f,c.ahead),l=f.x*-c.ahead.y+f.y*c.ahead.x;const auto& s=c.bones->shape;
        if(c.struck>=1)e.side=std::abs(a)*(*std::max_element(s.half.begin(),s.half.end()))>std::abs(l)*(s.rows.back()-s.rows[0])/2?(a>0?0:1):(l>0?2:3);
    }
    e.up=c.awake;
    const float change=space::len(c.velocity-e.was);
    if(!e.told){
        e.blow+=change;
        if(!e.heard && (e.blow>.8f || c.folded-e.folded>1500)){
            e.heard=true;
            // Our own is started by the car, which feels light knocks too.
            if(!c.own)say("car_crash_light",c,struck,.35f+e.blow*.08f,deep);
        }
        if(!e.big && e.blow>4.5f){e.big=true;say("car_crash_heavy",c,struck,.45f+(e.blow+change*2)*.05f,deep);}
        if(e.age>.14f){
            e.told=true;
            if(e.blow>1.5f){crash::felt(c.id,e.blow);news(c.own?News::hit:News::other,c,e.blow,e.side);}
            if(e.blow>3.5f){
                static constexpr float after[]={.10f,.34f,.75f};
                e.fall.clear();
                for(int i=0;i<(e.blow>9?3:e.blow>6?2:1);i++)e.fall.push_back(after[i]*dice(.8f,1.3f));
            }
            if(e.blow>2.5f){e.after=1.6f;e.ticks=min(9,2+int(e.blow*.6f));}
            // Now and then somebody's horn sticks.
            if(!c.own && e.blow>7 && e.side==0 && dice(0,4)<1)e.horn=dice(3.5f,8);
        }
    }

    // Folding: crunch by crunch. What there is to hear of it goes with the cube root of the energy, as far as an ear can tell.
    e.bank+=max(0.f,c.folded-e.folded);e.folded=c.folded;
    if(e.wait<=0 && e.bank>260*weight){
        const float k=e.bank/weight,loud=clamp(std::pow(k/26000,.36f),0.f,1.1f);
        say("car_crunch",c,nullptr,loud,deep*(1.18f-.28f*min(1.f,loud)));
        e.boom+=k;
        if(e.boom>30000){e.boom-=42000;say("car_buckle",c,nullptr,.45f+.45f*loud,deep*dice(.85f,1.15f));}
        e.bank=0;e.wait=dice(.028f,.055f);
    }else if(!c.awake)e.bank=0;
    if(c.torn>e.torn+1){
        if(c.own || e.wait<=.03f)say("car_tear",c,nullptr,min(1.f,.35f+(c.torn-e.torn)*.10f),deep);
        e.torn=c.torn;
    }

    // Metal along metal, or along a wall.
    const float fast=c.scraped;
    e.rub+=((fast>.4f?min(1.f,fast/7):0)-e.rub)*min(1.f,dt*(fast>.4f?24:7));
    if(e.rub>.05f && !c.own){e.rubbing=true;stagesound::emit(named("rub",c.id),"car_scrape",place(c.at),e.rub*lid);}
    else if(e.rubbing){e.rubbing=false;stagesound::stop(named("rub",c.id),.2f);}

    // What was thrown up comes down, and then it creaks.
    for(size_t i=e.fall.size();i-->0;)if((e.fall[i]-=dt)<0){e.fall.erase(e.fall.begin()+i);say("car_debris",c,nullptr,min(.9f,.25f+e.blow*.05f));}
    if(e.ticks>0 && !c.awake && space::len(c.velocity)<.5f && (e.after-=dt)<0){
        e.ticks--;say("car_settle",c,nullptr,dice(.4f,.9f),deep);e.after=dice(1.2f,3.5f);
    }
    const V3 nose=c.at+c.ahead*(c.bones->length*.75f);
    if(c.steam>.03f){
        stagesound::emit(named("hiss",c.id),"car_hiss",place(nose),c.steam*(c.own?max(.45f,lid):lid));e.hissing=true;
        if(!e.leaked){e.leaked=true;if(c.own)news(News::steam,c);}
    }else if(e.hissing){e.hissing=false;stagesound::stop(named("hiss",c.id),1);}
    if(e.horn>0){
        e.horn-=dt;
        if(e.horn>0)stagesound::emit(named("stuck",c.id),"car_horn_hold",place(nose),.8f*lid);
        else stagesound::stop(named("stuck",c.id),.08f);
    }
    e.was=c.velocity;
}
}

void update(float dt,V3 from,bool within,float through){
    auto& cars=crash::sounds.cars;const auto& water=crash::scene.jets;
    if(!(dt>0))return;
    eye=from;lid=through;inside=within;
    std::vector<int> gone;
    for(auto& e:ears)if(std::none_of(cars.begin(),cars.end(),[&](auto& c){return c.id==e.first;}))gone.push_back(e.first);
    for(int k:gone)quiet(k);
    for(auto& c:cars){hear(c,dt);c.scraped=0;}         // heard once, should the street stand still
    for(size_t i=0;i<water.size();i++){
        const auto& w=water[i];const float d=space::len2(w.at-eye);
        if(d<70*70){jets.insert(int(i));stagesound::emit(named("jet",int(i)),"loop_jet",place(w.at+V3{0,0,.5f}),w.hard*lid);}
        else if(d>80*80 && jets.erase(int(i)))stagesound::stop(named("jet",int(i)),1);
    }
    for(auto i=jets.begin();i!=jets.end();)if(*i>=int(water.size())){stagesound::stop(named("jet",*i),1.5f);i=jets.erase(i);}else ++i;
}
void rest(){for(auto& e:ears)for(auto* n:{"rub","hiss","stuck"})stagesound::stop(named(n,e.first),.2f);}
void close(){
    while(!ears.empty())quiet(ears.begin()->first);
    for(int i:jets)stagesound::stop(named("jet",i));
    jets.clear();
}
float rub(int id){auto it=ears.find(id);return it==ears.end()?0:it->second.rub*7;}

void reports(){
    using crash::Broke;
    auto& s=crash::sounds;
    for(auto& b:s.broke){
        auto c=std::find_if(s.cars.begin(),s.cars.end(),[&](auto& c){return c.id==b.id;});
        if(c==s.cars.end())continue;
        const V3* at=b.known?&b.at:nullptr;
        switch(b.what){
        case Broke::headlight:say("car_lamp",*c,at,.85f);if(c->own)news(News::headlight,*c,0,b.side,b.both);break;
        case Broke::lamp:say("car_lamp",*c,at,.45f,1.25f);if(c->own)news(News::lamp,*c);break;
        case Broke::windscreen:say("car_screen",*c,at,.9f);if(c->own)news(News::windscreen,*c);break;
        case Broke::pane:say("car_glass",*c,at,.75f);if(c->own)news(News::window,*c);break;
        }
    }
    for(auto& k:s.knocks){const auto p=place(k.at);stagesound::play(k.sound,&p,k.volume*lid,k.rate);}
    for(auto& n:s.news)tell(n);
    s.broke.clear();s.knocks.clear();s.news.clear();
}
std::vector<News> takeNews(){return std::exchange(newsNow,{});}
float takeHit(){return std::exchange(hitNow,0.f);}
}
