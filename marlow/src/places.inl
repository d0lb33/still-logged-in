#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <sstream>
#if defined(__EMSCRIPTEN__)
#include <emscripten.h>
#elif defined(__ANDROID__)
#include <android/native_activity.h>
#include "sokol_app.h"
#endif

namespace places {
using namespace network;
std::string distance(float metres,bool miles) {
    char s[32];
    if(miles) {
        const float feet=metres*3.28084f;
        if(feet<1000)std::snprintf(s,sizeof s,"%d ft",std::max(1,int(std::round(feet/50)))*50);
        else std::snprintf(s,sizeof s,"%.1f mi",double(metres/1609.34f));
    } else if(metres<950)std::snprintf(s,sizeof s,"%d m",std::max(1,int(std::round(metres/10)))*10);
    else std::snprintf(s,sizeof s,"%.1f km",double(metres/1000));
    return s;
}
std::string byCar(float seconds) {
    return seconds<50?"under a minute by car":seconds<90?"about a minute by car":
        "about "+std::to_string(int(std::round(seconds/60)))+" minutes by car";
}
namespace {
struct Close {V2 at;float t;};
Close nearest(V2 p,V2 a,V2 b) {
    const V2 d=b-a;
    const float l=len2(d),t=l>0?clamp(dot(p-a,d)/l,0,1):0;
    return {a+d*t,t};
}
float alongOf(const std::vector<V2>& line,V2 p) {
    float s=0,best=forever,at=0;
    for(size_t i=1;i<line.size();i++) {
        const auto q=nearest(p,line[i-1],line[i]);
        const float l=gap(line[i-1],line[i]),d=gap(p,q.at);
        if(d<best){best=d;at=s+l*q.t;}
        s+=l;
    }
    return at;
}
std::vector<float> measured(const std::vector<V2>& p) {
    std::vector<float> out;
    float s=0;
    for(size_t i=0;i<p.size();i++){if(i)s+=gap(p[i-1],p[i]);out.push_back(s);}
    return out;
}
}
Way::Spot Way::place(V2 p,float after,float within) const {
    Spot best{0,forever};
    for(size_t i=1;i<points.size();i++)if(along[i]>=after-30 && along[i-1]<=after+within) {
        const auto q=nearest(p,points[i-1],points[i]);
        const float d=gap(p,q.at);
        if(d<best.off)best={along[i-1]+(along[i]-along[i-1])*q.t,d};
    }
    return best;
}

void Streets::make(const Plan& plan) {
    *this=Streets{};
    for(auto& n:plan.nodes){at.push_back(n.at);stops.push_back(n.signals);}
    for(auto& r:plan.roads)roads.push_back({r.label,r.width/2,r.line});
    auto add=[&](int road,int a,int b,float speed,std::vector<V2> p) {
        auto along=measured(p);
        edges.push_back({road,a,b,speed/3.6f*.72f,std::move(p),std::move(along)});
    };
    for(auto& e:plan.edges)if(e.lanes>0) {
        std::vector<V2> p;
        for(auto& q:e.points)p.push_back(q.plan());
        add(e.road,e.a,e.b,e.speed,p);
    }
    // Where a street runs on past its last crossroads and stops just short of
    // another, a driver would simply keep going.
    for(int k=0;k<int(plan.roads.size());k++) {
        const auto& r=plan.roads[k];
        if(r.lanes<=0 || r.line.empty())continue;
        const V2 end=r.line.back();
        int last=-1,n=-1;
        float far=-1,close=forever;
        for(auto& e:edges)if(e.road==k){const float s=alongOf(r.line,at[e.b]);if(s>far){far=s;last=e.b;}}
        if(last<0)continue;
        const float s0=far,s1=alongOf(r.line,end);
        if(!(s1-s0>20))continue;
        for(int i=0;i<int(at.size());i++)if(i!=last && gap(at[i],end)<close){close=gap(at[i],end);n=i;}
        if(n<0 || close>=18)continue;
        float s=0;
        std::vector<V2> p{at[last]};
        for(size_t i=0;i<r.line.size();i++){if(i)s+=gap(r.line[i-1],r.line[i]);if(s>s0+1)p.push_back(r.line[i]);}
        p.push_back(at[n]);
        add(k,last,n,r.speed,p);
    }
    out.resize(at.size());
    for(int k=0;k<int(edges.size());k++){out[edges[k].a].push_back(k);if(edges[k].b!=edges[k].a)out[edges[k].b].push_back(k);}
}
std::string Streets::road(V2 p,const std::string& now) const {
    const Street* best=nullptr;
    float close=forever;
    for(auto& r:roads) {
        float d=forever;
        for(size_t i=1;i<r.line.size();i++)d=std::min(d,gap(p,nearest(p,r.line[i-1],r.line[i]).at));
        d-=r.half;
        if(r.label==now)d-=4;            // no flicker in the middle of a crossroads
        if(d<5.5f && d<close){close=d;best=&r;}
    }
    return best?best->label:std::string{};
}
Streets::Snap Streets::snap(V2 p) const {
    Snap best{0,0,p};
    float far=forever;
    for(int k=0;k<int(edges.size());k++) {
        const Edge& e=edges[k];
        for(size_t i=1;i<e.points.size();i++) {
            const auto q=nearest(p,e.points[i-1],e.points[i]);
            const float d=gap(p,q.at);
            if(d<far){far=d;best={k,e.along[i-1]+(e.along[i]-e.along[i-1])*q.t,q.at};}
        }
    }
    return best;
}
std::vector<V2> Streets::stretch(const Edge& e,float s0,float s1) {
    auto at=[&](float s) {
        size_t i=std::lower_bound(e.along.begin(),e.along.end(),s)-e.along.begin();
        i=std::max<size_t>(1,std::min(i,e.along.size()-1));
        const float l=e.along[i]-e.along[i-1];
        return e.points[i-1]+(e.points[i]-e.points[i-1])*(l>0?(s-e.along[i-1])/l:0);
    };
    const float lo=std::min(s0,s1),hi=std::max(s0,s1);
    std::vector<V2> p{at(lo)};
    for(size_t i=0;i<e.points.size();i++)if(e.along[i]>lo+.5f && e.along[i]<hi-.5f)p.push_back(e.points[i]);
    p.push_back(at(hi));
    if(s0>s1)std::reverse(p.begin(),p.end());
    return p;
}
// The quickest way by car. A driver already facing one way is not sent back
// without a good reason.
Way Streets::route(V2 p,const float* heading,V2 q) const {
    Way result;
    if(edges.empty())return result;
    const Snap a=snap(p),b=snap(q);
    const Edge& ea=edges[a.edge];
    auto backwards=[&](bool ahead) {
        if(!heading)return 0.f;
        const auto l=stretch(ea,std::max(0.f,a.along-2),std::min(ea.length(),a.along+2));
        const V2 d=(l.back()-l.front())*(ahead?1.f:-1.f);
        return dot(d,{std::sin(*heading),std::cos(*heading)})<-.3f?16.f:0.f;
    };
    // Which edge, from where to where. The search goes over stretches with a
    // direction, so nobody is told to turn round at a crossroads.
    struct Leg {int edge;float from,to;};
    float best=forever;
    std::vector<Leg> legs;
    if(a.edge==b.edge){best=std::abs(b.along-a.along)/ea.speed+backwards(b.along>=a.along);legs={{a.edge,a.along,b.along}};}
    const int n=int(edges.size())*2;     // 2k: from a to b, 2k+1: from b to a
    std::vector<float> cost(n,forever);
    std::vector<int> from(n,-1);
    std::vector<bool> closed(n,false);
    cost[a.edge*2]=(ea.length()-a.along)/ea.speed+backwards(true);
    cost[a.edge*2+1]=a.along/ea.speed+backwards(false);
    for(;;) {
        int s=-1;
        for(int i=0;i<n;i++)if(!closed[i] && cost[i]<forever && (s<0 || cost[i]<cost[s]))s=i;
        if(s<0)break;
        closed[s]=true;
        const Edge& e=edges[s/2];
        const int node=s%2?e.a:e.b;
        for(int k:out[node])if(k!=s/2) {
            const Edge& f=edges[k];
            const bool ahead=f.a==node;
            const float here=cost[s]+(stops[node]?2.5f:0)+(f.road==e.road?0:3);
            const int m=k*2+(ahead?0:1);
            if(k==b.edge) {
                const float c=here+(ahead?b.along:f.length()-b.along)/f.speed;
                if(c<best) {
                    best=c;
                    legs={{k,ahead?0:f.length(),b.along}};
                    int i=s;
                    for(;from[i]>=0;i=from[i]){const float l=edges[i/2].length();legs.push_back({i/2,i%2?l:0,i%2?0:l});}
                    legs.push_back({a.edge,a.along,i%2?0:ea.length()});
                    std::reverse(legs.begin(),legs.end());
                }
            }
            const float c=here+f.length()/f.speed;
            if(!closed[m] && c<cost[m]){cost[m]=c;from[m]=s;}
        }
    }
    if(best>=forever)return result;
    float length=0;
    int road=-1;
    V2 way;
    for(auto& leg:legs)if(std::abs(leg.to-leg.from)>.5f) {
        const Edge& e=edges[leg.edge];
        const auto line=stretch(e,leg.from,leg.to);
        const V2 first=unit(line[1]-line[0]);
        const float bend=std::atan2(network::side(way,first),dot(way,first)); // positive to the left
        if(road>=0 && (e.road!=road || std::abs(bend)>.9f))
            result.turns.push_back({length,roads[e.road].label,bend>.45f?-1:bend<-.45f?1:0});
        result.points.insert(result.points.end(),line.begin()+(result.points.empty()?0:1),line.end());
        length+=std::abs(leg.to-leg.from);road=e.road;way=unit(line.back()-line[line.size()-2]);
    }
    if(result.points.size()<2)result.points={a.at,b.at+V2{.01f,0}};
    result.along=measured(result.points);
    result.seconds=best;
    return result;
}

Way Streets::route(V2 p,const float* heading,const std::vector<V2>& via,V2 q) const {
    Way all;
    V2 at=p;
    float way=heading?*heading:0;
    bool known=heading;
    for(size_t i=0;i<=via.size();i++) {
        const Way r=route(at,known?&way:nullptr,i<via.size()?via[i]:q);
        if(r.empty())return {};
        if(all.points.empty())all=r;
        else {
            const float before=all.length();
            all.points.insert(all.points.end(),r.points.begin()+1,r.points.end());
            for(auto c:r.turns){c.at+=before;all.turns.push_back(c);}
            all.seconds+=r.seconds;
            all.along=measured(all.points);
        }
        at=r.points.back();
        const V2 d=at-r.points[r.points.size()-2];
        if(space::len(d)>.05f){way=std::atan2(d.x,d.y);known=true;}
    }
    return all;
}

void Guide::head(const Goal& to,V2 from,float heading,double now,std::vector<V2> via) {
    goal=to;active=streets!=nullptr;by=std::move(via);strayed=0;
    plan(from,heading,now);
}
void Guide::plan(V2 from,float heading,double now) {
    const float* way=driving?&heading:nullptr;
    route=!active?Way{}:by.empty()?streets->route(from,way,goal.at):streets->route(from,way,by,goal.at);
    done=0;lost=0;told=now;next=0;about=false;
}
bool Guide::update(V2 p,float heading,double now) {
    if(now+1<next)next=0;                // the clock was set back
    if(now<next || !streets)return false;
    next=now+.25;
    road=streets->road(p,road);
    if(!active || route.empty())return false;
    if(gap(p,goal.at)<17){stop();return true;}
    while(!by.empty() && gap(p,by.front())<22)by.erase(by.begin());
    const auto here=route.place(p,done,by.empty() && strayed==0?1e30f:90);
    lost=here.off>26?lost+1:0;
    if(lost>3) {
        if(++strayed>1)by.clear();
        plan(p,heading,now-100);
        return false;
    }
    if(here.off<26)done=here.along;
    const float left=route.length()-done;
    size_t i=1;
    while(i<route.points.size()-1 && !(route.along[i]>done+1))i++;
    const V2 way=unit(route.points[i]-route.points[i-1]);
    // Only a road user needs telling, and only when they have plainly gone the wrong way.
    about=driving && left>25 && dot(way,{std::sin(heading),std::cos(heading)})<(about?-.3f:-.75f);
    side=0;hint.clear();
    if(about){hint="Turn round when you can";return false;}
    for(auto& t:route.turns)if(t.at>done+4) {
        const float far=t.at-done;
        // Said when it matters, and just after you asked. Otherwise the road is yours.
        if(far<130 || now-told<7){hint=t.onto+(far>22?", "+distance(far,miles):", now");side=t.side?t.side:2;}
        return false;
    }
    if(left<130 || now-told<7) {
        const V2 a=route.points[route.points.size()-2],b=route.points.back();
        const std::string name=goal.name.empty()?"There":goal.name;
        hint=name+(left<60?(network::side(b-a,goal.at-b)>0?", on your left":", on your right"):", "+distance(left,miles));
    }
    return false;
}

std::string words(const Saved& s) {
    std::ostringstream o;
    o<<"MARLOWCITY1\n"<<s.car.x<<' '<<s.car.y<<' '<<s.car.z<<' '<<s.carYaw<<'\n'
     <<s.at.x<<' '<<s.at.y<<' '<<s.yaw<<'\n'<<int(s.driving)<<' '<<s.view<<' '<<int(s.shoulder)<<'\n'<<s.visited.size();
    for(auto& v:s.visited)o<<' '<<v;
    o<<" end\n";
    return o.str();
}
bool understand(const std::string& text,Saved& out) {
    std::istringstream in(text);
    std::string head,end;
    Saved s;
    int driving=0,shoulder=0,count=-1;
    if(!(in>>head) || head!="MARLOWCITY1")return false;
    if(!(in>>s.car.x>>s.car.y>>s.car.z>>s.carYaw>>s.at.x>>s.at.y>>s.yaw>>driving>>s.view>>shoulder>>count) || count<0 || count>99)return false;
    for(float v:{s.car.x,s.car.y,s.car.z,s.carYaw,s.at.x,s.at.y,s.yaw})if(!std::isfinite(v) || std::abs(v)>2000)return false;
    if(s.view<0 || s.view>2)return false;
    s.driving=driving!=0;s.shoulder=shoulder!=0;
    s.visited.resize(size_t(count));
    for(auto& v:s.visited)in>>v;
    if(!(in>>end) || end!="end")return false;
    out=s;
    return true;
}

#ifdef __EMSCRIPTEN__
EM_JS(int,keepCity,(const char* text),{
    try {localStorage.setItem('marlow.city.1',UTF8ToString(text));return 1;}catch(e){return 0;}
});
EM_JS(void,recallCity,(char* text),{
    try {stringToUTF8(localStorage.getItem('marlow.city.1')||'',text,2049);}catch(e){}
});
bool keep(const std::string& text) {return keepCity(text.c_str())!=0;}
std::string recall() {char data[2049]{};recallCity(data);return data;}
#else
// Beside the story's own file, by the same rules.
static std::filesystem::path file() {
    namespace fs=std::filesystem;
    if(auto p=std::getenv("MARLOW_SAVE_DIR"))return fs::path(p)/"city.sav";
#if defined(__ANDROID__)
    auto a=static_cast<const ANativeActivity*>(sapp_android_get_native_activity());
    if(a && a->internalDataPath)return fs::path(a->internalDataPath)/"city.sav";
#elif defined(_WIN32)
    if(auto p=std::getenv("LOCALAPPDATA"))return fs::path(p)/"Marlow"/"city.sav";
#else
    if(auto p=std::getenv("HOME"))return fs::path(p)/"Library/Application Support/Marlow/city.sav";
#endif
    return {};
}
bool keep(const std::string& text) {
    const auto dest=file();
    if(dest.empty())return false;
    std::error_code ec;
    std::filesystem::create_directories(dest.parent_path(),ec);
    if(ec)return false;
    auto tmp=dest;tmp+=".tmp";
    {
        std::ofstream f(tmp,std::ios::binary|std::ios::trunc);
        f<<text;
        f.close();
        if(!f)return false;
    }
    std::filesystem::rename(tmp,dest,ec);
    return !ec;
}
std::string recall() {
    const auto from=file();
    if(from.empty())return {};
    std::ifstream f(from,std::ios::binary);
    char text[2049]{};
    f.read(text,sizeof text);
    return f.gcount()>2048?std::string{}:std::string(text,size_t(f.gcount()));
}
#endif
}
