#include "dark.hpp"
#include "assets.hpp"
#include "drive.hpp"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <map>
#include <stdexcept>

namespace dark {
namespace {
using space::V3;
struct Burner {V3 at,way;bool tall;};
std::vector<Burner> burners;        // in the order of city.json's posts
std::map<int,float> unlit;
Lamp out[most];
std::vector<V3> was,left;           // the air as it was baked, and as it is
int nx=0,ny=0,ix=0,iy=0,count=0;

template<class T> T read(const std::vector<unsigned char>& b,size_t at){
    if(at+sizeof(T)>b.size())throw std::runtime_error("Truncated lamps. Run tools/cook_felled.py");
    T v;std::memcpy(&v,b.data()+at,sizeof v);return v;
}
void load(){
    if(!burners.empty())return;
    const auto b=readAsset("posts.bin");
    if(b.size()<16 || std::memcmp(b.data(),"PST2",4))throw std::runtime_error("No posts.bin. Run tools/cook_felled.py");
    size_t at=16+size_t(read<uint32_t>(b,4))*16+size_t(read<uint32_t>(b,8))*16;
    burners.resize(read<uint32_t>(b,12));
    for(auto& l:burners){
        float v[8];
        for(float& x:v){x=read<float>(b,at);at+=4;}
        l={{v[0],v[1],v[2]},{v[4],v[5],v[6]},v[3]>.5f};
    }
}
void loadAir(){
    if(!was.empty())return;
    const auto b=readAsset("v-air.bin");
    nx=read<int>(b,0);ny=read<int>(b,4);ix=read<int>(b,8);iy=read<int>(b,12);
    if(nx<8 || ny<8 || nx>512 || ny>512 || b.size()!=16+size_t(nx)*ny*12*6)throw std::runtime_error("Invalid light in the air");
    was.resize(size_t(nx)*ny*12);
    float* to=&was[0].x;
    for(size_t i=0;i<was.size()*3;i++){
        const unsigned bits=b[16+i*2]+(b[17+i*2]<<8),e=bits>>10&31;
        to[i]=e==31 || bits>>15?0:std::ldexp(float((bits&1023)+(e?1024:0)),std::max(int(e),1)-25);
    }
    left=was;
}
// One lamp's share of the light in the air at a place, for one side of a cell.
V3 share(const Burner& l,V3 p,V3 n){
    const V3 d=l.at-p;
    const float r2=space::dot(d,d),r=std::sqrt(r2);
    if(r2>=900)return {};
    float e=std::max(0.f,space::dot(n,d)/std::max(r,.1f))/(r2+.5f);
    if(l.tall){const float k=space::clamp((space::dot(d*(-1/r),l.way)-.2588f)/(.7412f*.8f),0,1);e*=k*k*(3-2*k);}
    return (l.tall?V3(590,285,92):V3(80,25.5f,1.8f))*(e+.035f/(r2+9));
}
// Always worked out anew from what was baked, or a stutter would leave its mark.
void airless(const CityGround& ground,V3 at){
    loadAir();
    const float step=6,x0=ix*step,y0=iy*step;
    const int i0=std::max(0,int(std::floor((at.x-x0)/step))-3),j0=std::max(0,int(std::floor((at.y-y0)/step))-3);
    const int i1=std::min(nx,i0+8),j1=std::min(ny,j0+8),w=i1-i0,h=j1-j0;
    if(w<=0 || h<=0)return;
    const V3 sides[]={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}},lum(.3f,.5f,.2f);
    struct Near {const Burner* l;float gone,ground;};
    std::vector<Near> near;
    for(const auto& u:unlit){
        const auto& l=burners[size_t(u.first)];
        if(space::len2(l.at-at)<70*70)near.push_back({&l,u.second,ground.height(l.at.x,l.at.y)});
    }
    V3 rest[64];float part[64];
    for(int s=0;s<12;s++){
        V3 hue(1e-6f,1e-6f,1e-6f);
        for(int j=0;j<h;j++)for(int i=0;i<w;i++){
            const V3 e=was[(size_t(j0+j)*nx+i0+i)*12+s];
            V3 l;
            for(const auto& n:near)l+=share(*n.l,{x0+(i0+i)*step,y0+(j0+j)*step,n.ground+(s<6?.7f:2.6f)},sides[s%6])*n.gone;
            rest[j*w+i]={std::max(e.x-l.x,e.x*.12f),std::max(e.y-l.y,e.y*.12f),std::max(e.z-l.z,e.z*.12f)};
            part[j*w+i]=space::dot(l,lum)/std::max(space::dot(e,lum),1e-6f);
            if(part[j*w+i]<.15f)hue+=e;
        }
        // The small rest of two large numbers has no colour worth anything: it
        // takes that of the street round about.
        hue=hue/space::dot(hue,lum);
        for(int j=0;j<h;j++)for(int i=0;i<w;i++){
            const V3 r=rest[j*w+i];
            left[(size_t(j0+j)*nx+i0+i)*12+s]=space::mix(r,hue*space::dot(r,lum),std::min(1.f,part[j*w+i]*1.6f));
        }
    }
    count++;
}
} // namespace

void update(const CityGround& ground,V3 eye){
    const auto& dead=crash::scene.deadLamps;
    if(dead.empty() && unlit.empty() && !out[0].gone && std::none_of(out,out+most,[](auto& l){return l.post>=0;}))return;
    load();
    std::map<int,float> now;
    for(const auto& d:dead){
        const int i=int(d.x);
        if(i<0 || i>=int(burners.size()))continue;
        now[i]=d.y;
        auto* slot=std::find_if(out,out+most,[&](auto& l){return l.post==i;});
        if(slot==out+most && !unlit.count(i)){
            slot=std::find_if(out,out+most,[](auto& l){return l.post<0;});
            // The one furthest off gets its light back; nobody is there to see it.
            if(slot==out+most)slot=std::max_element(out,out+most,[&](auto& a,auto& b){return space::len2(a.at-eye)<space::len2(b.at-eye);});
            const auto& l=burners[size_t(i)];
            *slot={i,l.at,l.way,l.tall,true,0};
        }
        if(slot!=out+most)slot->gone=d.y;
    }
    for(auto& l:out)if(l.post>=0 && !now.count(l.post))l={};
    std::vector<int> changed;
    for(const auto& d:now){auto old=unlit.find(d.first);if(std::abs((old==unlit.end()?0:old->second)-d.second)>.01f)changed.push_back(d.first);}
    for(const auto& d:unlit)if(!now.count(d.first) && d.second>.01f)changed.push_back(d.first);
    unlit=std::move(now);
    for(int i:changed)airless(ground,burners[size_t(i)].at);
}
Lamp* lamps(){return out;}
bool any(){return std::any_of(out,out+most,[](auto& l){return l.gone>0;});}
bool reaches(float x0,float y0,float x1,float y1){
    for(const auto& l:out)if(l.gone>0){
        const float x=std::max({x0-l.at.x,l.at.x-x1,0.f}),y=std::max({y0-l.at.y,l.at.y-y1,0.f});
        if(x*x+y*y<28*28)return true;
    }
    return false;
}
bool off(float x,float y,float z){
    for(const auto& u:unlit)if(u.second>=.5f){
        const V3 d=burners[size_t(u.first)].at-V3(x,y,z);
        // The people's list has the tall ones at the post and lower than their arm.
        if(d.x*d.x+d.y*d.y<1.8f*1.8f && std::abs(d.z)<1.2f)return true;
    }
    return false;
}
const float* air(){return left.empty() || std::none_of(unlit.begin(),unlit.end(),[](auto& u){return u.second>.01f;})?nullptr:&left[0].x;}
int version(){return count;}
void release(){for(auto& l:out)l={};unlit.clear();burners.clear();was.clear();left.clear();count=0;}
}
