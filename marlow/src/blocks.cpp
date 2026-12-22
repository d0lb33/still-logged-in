#include "blocks.hpp"
#include "assets.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#if !defined(__EMSCRIPTEN__)
#include <future>
#endif
#include <bitset>
#include <stdexcept>
#include <string>

namespace blocks {
namespace {
using Bytes=std::vector<unsigned char>;
struct Header {uint32_t vertices,indices,parts;};
struct Area {char name[24]; float x0,y0,x1,y1;};
static_assert(sizeof(Area)==40 && sizeof(Surface)==88);
struct Block {Area box{}; Tile full,far; float dist=0;};
struct Payload {
    Bytes geo,tex;
    std::vector<std::pair<unsigned,Bytes>> maps;
};
using Loaded=std::bitset<512>;
Loaded shared;
struct Material {sg_image image{}; sg_view view{};};
std::vector<Block> all;
std::vector<const Tile*> view;
std::vector<Material> materials;
#if !defined(__EMSCRIPTEN__)
std::future<Payload> loading;
int pending=-1;
#endif
bool phone=false;

void check(bool ok,const char* reason){
    if(!ok) throw std::runtime_error(reason);
}
static uint32_t u32(const Bytes& data,size_t offset) {
    uint32_t v;
    check(data.size()>=offset+4,"Bad block header");
    std::memcpy(&v,data.data()+offset,4);
    return v;
}
static void texture(const Bytes& bytes,sg_image& image,sg_view& srv,unsigned limit) {
    auto w=u32(bytes,0),h=u32(bytes,4),n=u32(bytes,8);
    check(w && h && w<=4096 && h<=4096 && n && n<=13,"Bad city texture");
    size_t offset=12,end=12;
    for(unsigned i=0;i<n;i++)end+=4u*std::max(1u,w>>i)*std::max(1u,h>>i);
    check(bytes.size()==end,"Incomplete city texture");
    while(n>1 && (w>limit || h>limit)){
        offset+=4*w*h;
        w=std::max(1u,w/2);h=std::max(1u,h/2);--n;
    }
    sg_image_desc desc{};
    desc.width=int(w);desc.height=int(h);desc.num_mipmaps=int(n);
    desc.pixel_format=SG_PIXELFORMAT_RGBA8;
    desc.data={bytes.data()+offset,end-offset};
    image=sg_make_image(desc);
    sg_view_desc v{};v.texture.image=image;
    srv=sg_make_view(v);
    check(sg_query_view_state(srv)==SG_RESOURCESTATE_VALID,"City image allocation failed");
}

static Payload fetch(std::string name,Loaded residentMaps={}){
    auto geo=readAsset((name+".bin").c_str());
    auto tex=readAsset((name+".tex").c_str());
    if(geo.empty() || tex.empty()) throw std::runtime_error("Missing block "+name);
    Payload result{std::move(geo),std::move(tex),{}};
    auto count=u32(result.geo,8);
    check(count<=4000 && result.geo.size()>=12+sizeof(Surface)*count,"Incomplete material table");
    for(unsigned i=0;i<count;++i){
        auto from=12+sizeof(Surface)*i;
        for(auto id:{u32(result.geo,from+8),u32(result.geo,from+12)}){
            check(id<residentMaps.size(),"Material index out of range");
            if(id && !residentMaps.test(id)){
                residentMaps.set(id);
                auto path="c_"+std::to_string(id)+".tex";
                auto bytes=readAsset(path.c_str());
                if(bytes.empty())throw std::runtime_error("Missing material "+path);
                result.maps.emplace_back(id,std::move(bytes));
            }
        }
    }
    return result;
}
static void upload(Tile& tile,const Payload& data,bool detailed) {
    auto& geo=data.geo;
    Header h{u32(geo,0),u32(geo,4),u32(geo,8)};
    check(h.vertices && h.vertices<1600000 && h.indices<5000000 && h.parts && h.parts<4000,"Invalid tile header");
    size_t base=12+h.parts*sizeof(Surface),vSize=h.vertices*28u,iSize=h.indices*4u;
    check(geo.size()==base+vSize+iSize,"Truncated city geometry");
    tile.parts.resize(h.parts);
    std::memcpy(tile.parts.data(),geo.data()+12,base-12);
    for(auto& part:tile.parts){
        check(part.first<=h.indices && part.count<=h.indices-part.first && part.color<512 && part.shape<512,"Invalid tile draw");
    }
    for(const auto& entry:data.maps){
        auto id=entry.first;
        if(shared.test(id))continue;
        texture(entry.second,materials[id].image,materials[id].view,phone?768:2048);
        shared.set(id);
    }
    sg_buffer_desc b{};
    b.data={geo.data()+base,vSize};
    tile.verts=sg_make_buffer(b);
    b.usage.index_buffer=true;
    b.data={geo.data()+base+vSize,iSize};
    tile.indices=sg_make_buffer(b);
    check(sg_query_buffer_state(tile.verts)==SG_RESOURCESTATE_VALID &&
          sg_query_buffer_state(tile.indices)==SG_RESOURCESTATE_VALID,"City geometry allocation failed");
    texture(data.tex,tile.image,tile.light,phone && detailed ? 1024:2048);
    tile.detailed=detailed;
}
static void discard(Tile& t){
    if(!t.verts.id)return;
    sg_destroy_view(t.light);sg_destroy_image(t.image);
    sg_destroy_buffer(t.verts);sg_destroy_buffer(t.indices); t={};
}
} // namespace

void load(bool mobile){
    phone=mobile;
    auto index=readAsset("tiles.bin");
    auto count=u32(index,0);
    check(count>0 && count<100 && index.size()==4+count*sizeof(Area),"Invalid city index");
    all.resize(count);materials.resize(512);
    for(unsigned i=0;i<count;i++){
        auto& b=all[i];
        std::memcpy(&b.box,index.data()+4+i*sizeof(Area),sizeof(Area));
        check(!b.box.name[23] && std::strspn(b.box.name,"abcdefghijklmnopqrstuvwxyz_")==std::strlen(b.box.name),"Invalid tile name");
        upload(b.far,fetch(std::string("f_")+b.box.name,shared),false);
    }
    std::printf("City: %u blocks ready for streaming\n",count);
}
int resident(){
    int n=0;
    for(auto& b:all)if(b.full.verts.id)n++;
    return n;
}
void stream(const Drive& d,bool wait){
    const auto& p=d.camera;
    std::vector<int> order;
    auto sq=[](float a){return a*a;};
    for(int i=0;i<int(all.size());++i){
        auto& block=all[i];
        auto& b=block.box;
        auto distance=[&](float x,float y){
            return std::sqrt(sq(std::clamp(x,b.x0,b.x1)-x)+sq(std::clamp(y,b.y0,b.y1)-y));
        };
        float now=distance(p.x,p.y);
        block.dist=now;
        if(d.driving) block.dist=std::min(now,8+distance(p.x+1.6f*d.car.vx,p.y+1.6f*d.car.vy));
        block.full.distance=block.far.distance=now;
        order.push_back(i);
    }
    // Keep a few metres of hysteresis when two blocks contend for the last slot.
    auto score=[](int i){return all[i].dist-(all[i].full.verts.id?10.f:0.f);};
    std::sort(order.begin(),order.end(),[&](int a,int b){return score(a)<score(b);});
    int capacity=phone ? 8:12;
    float radius=phone ? 72:90;
#if defined(__EMSCRIPTEN__)
    // The browser fetches and inflates asynchronously. Upload the ready
    // starting blocks together, then budget one new detailed block per frame.
    const bool initial=resident()==0;
    bool uploaded=false;
#else
    if(pending>=0 && (wait || loading.wait_for(std::chrono::milliseconds(0))==std::future_status::ready)){
        int i=pending;pending=-1;
        auto result=loading.get();
        if(all[i].dist<radius+26)upload(all[i].full,result,true);
    }
#endif
    for(int rank=0;rank<int(order.size());rank++){
        int i=order[rank];
        auto& b=all[i];
        if(b.dist>radius+25 || rank>=capacity)discard(b.full);
        if(rank>=capacity || b.full.verts.id || b.dist>radius)continue;
#if defined(__EMSCRIPTEN__)
        if(uploaded && !initial && !wait)continue;
        auto name=std::string("t_")+b.box.name;
        if(prepareBlock(name.c_str())){
            upload(b.full,fetch(name,shared),true);
            uploaded=true;
        }
#else
        if(pending>=0)continue;
        auto name=std::string("t_")+b.box.name;
        if(wait || (b.dist<18 && !resident()))upload(b.full,fetch(name,shared),true);
        else {
            // File IO only on the worker. Sokol object creation and release stay on the render thread.
            pending=i;
            loading=std::async(std::launch::async,fetch,std::move(name),shared);
        }
#endif
    }
    float x=std::sin(p.yaw),y=std::cos(p.yaw);
    view.clear();
    for(int id:order){
        auto& b=all[id];
        auto& box=b.box;
        float ahead=(x>0 ? box.x1-p.x:box.x0-p.x)*x+(y>0 ? box.y1-p.y:box.y0-p.y)*y;
        if(ahead < -22 && std::abs(p.pitch)<.52f)continue;
        view.push_back(b.full.verts.id ? &b.full:&b.far);
    }
}
const std::vector<const Tile*>& visible(){return view;}
sg_view material(unsigned id){return materials.at(id).view;}
void release(){
#if !defined(__EMSCRIPTEN__)
    if(pending>=0){loading.wait();loading={};pending=-1;}
#endif
    for(auto& b:all){discard(b.full);discard(b.far);}
    for(auto& m:materials)if(m.view.id){sg_destroy_view(m.view);sg_destroy_image(m.image);}
    shared.reset();materials.clear();all.clear();view.clear();
}
}
