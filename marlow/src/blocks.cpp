#include "blocks.hpp"
#include "assets.hpp"
#include "means.hpp"
#include "pixels.hpp"
#if defined(__APPLE__)
#include <pthread.h>
#endif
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
struct Block {Area box{}; Tile full,far; float dist=0; std::chrono::steady_clock::time_point broken{};}; // broken: would not open, when to try again
struct Payload {
    Bytes geo,tex,way,age,see;
    std::vector<std::pair<unsigned,Bytes>> maps;
};
using Loaded=std::bitset<512>;
Loaded shared,pinned; // pinned: asked for by name, so no block has to use it
bool spare=false;      // a block has gone, and perhaps the last user of a material with it
struct Material {sg_image image{}; sg_view view{};};
std::vector<Block> all;
std::vector<const Tile*> view;
std::vector<Material> materials;
Material level; // light from nowhere in particular, and neither old nor new
#if !defined(__EMSCRIPTEN__)
std::future<Payload> loading;
int pending=-1;
#endif
bool phone=false,sparing=false,bright=false,nearOnly=false; // bright: the chip reads the native game's own light

void check(bool ok,const char* reason){
    if(!ok) throw std::runtime_error(reason);
}
static uint32_t u32(const Bytes& data,size_t offset) {
    uint32_t v;
    check(data.size()>=offset+4,"Bad block header");
    std::memcpy(&v,data.data()+offset,4);
    return v;
}
// Only the leaves are cooked this large: smaller, their teeth and twigs are gone.
static unsigned materialLimit(const Bytes& bytes){return phone && u32(bytes,0)<2048?768:2048;}
static void texture(const Bytes& bytes,sg_image& image,sg_view& srv,unsigned limit) {
    auto w=u32(bytes,0),h=u32(bytes,4),n=u32(bytes,8);
    const auto form=pixels::squeezed(n);
    check(w && h && w<=4096 && h<=4096 && n && n<=13,"Bad city texture");
    size_t offset=12,end=12;
    for(unsigned i=0;i<n;i++)end+=pixels::bytes(std::max(1u,w>>i),std::max(1u,h>>i),form);
    check(bytes.size()==end,"Incomplete city texture");
    while(n>1 && !form.original && (w>limit || h>limit)){
        offset+=pixels::bytes(w,h,form);
        w=std::max(1u,w/2);h=std::max(1u,h/2);--n;
    }
    sg_image_desc desc{};
    desc.width=int(w);desc.height=int(h);desc.num_mipmaps=int(n);
    desc.pixel_format=pixels::format(form);
    desc.data={bytes.data()+offset,end-offset};
    image=sg_make_image(desc);
    sg_view_desc v{};v.texture.image=image;
    srv=sg_make_view(v);
    check(sg_query_view_state(srv)==SG_RESOURCESTATE_VALID,"City image allocation failed");
}

static Payload fetch(std::string name,Loaded residentMaps={}){
    auto geo=readAsset((name+".bin").c_str());
    Bytes tex;
    if(bright && name[0]=='t')tex=readAsset(("h"+name.substr(1)+".tex").c_str());
    if(tex.empty())tex=readAsset((name+".tex").c_str());
    if(geo.empty() || tex.empty()) throw std::runtime_error("Missing block "+name);
    // The browser may leave the w_ sheets out. The stones then look flatter.
    auto way=name[0]=='t'?readAsset(("w"+name.substr(1)+".tex").c_str()):Bytes{};
    auto age=name[0]=='t'?readAsset(("a"+name.substr(1)+".tex").c_str()):Bytes{};
    // Without it the whole block is drawn. Slower, but the same picture.
    auto see=name[0]=='t'?readAsset(("s"+name.substr(1)+".bin").c_str()):Bytes{};
    Payload result{std::move(geo),std::move(tex),std::move(way),std::move(age),std::move(see),{}};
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
} // namespace
Extent extent(const std::vector<unsigned char>& geo,bool small){
    Header h{u32(geo,0),u32(geo,4),u32(geo,8)};
    check(h.vertices && h.vertices<3000000 && h.indices<8000000 && h.parts && h.parts<4000,"Invalid tile header");
    Extent e{h.vertices,h.indices,h.parts,12+h.parts*sizeof(Surface),0};
    e.list=e.points+h.vertices*28u;
    const size_t end=e.list+h.indices*4u;
    check(geo.size()==end || geo.size()==end+12,"Truncated city geometry");
    if(small && geo.size()>end){
        e.parts=u32(geo,end);e.indices=u32(geo,end+4);e.vertices=u32(geo,end+8);
        check(e.parts && e.parts<=h.parts && e.indices<=h.indices && e.vertices && e.vertices<=h.vertices,"Invalid tile prefix");
    }
    return e;
}
namespace {
constexpr size_t sightHead=28; // counts, corner and cell of s_NAME.bin
static void upload(Tile& tile,const Payload& data,bool detailed) {
    auto& geo=data.geo;
    const auto h=extent(geo,sparing);
    const size_t vSize=h.vertices*28u,iSize=h.indices*4u;
    tile.parts.resize(h.parts);
    std::memcpy(tile.parts.data(),geo.data()+12,h.parts*sizeof(Surface));
    for(auto& part:tile.parts){
        check(part.first<=h.indices && part.count<=h.indices-part.first && part.color<512 && part.shape<512,"Invalid tile draw");
    }
    for(const auto& entry:data.maps){
        auto id=entry.first;
        if(shared.test(id))continue;
        texture(entry.second,materials[id].image,materials[id].view,materialLimit(entry.second));
        shared.set(id);
    }
    sg_buffer_desc b{};
    b.data={geo.data()+h.points,vSize};
    tile.verts=sg_make_buffer(b);
    b.usage.index_buffer=true;
    b.data={geo.data()+h.list,iSize};
    tile.indices=sg_make_buffer(b);
    check(sg_query_buffer_state(tile.verts)==SG_RESOURCESTATE_VALID &&
          sg_query_buffer_state(tile.indices)==SG_RESOURCESTATE_VALID,"City geometry allocation failed");
    texture(data.tex,tile.image,tile.light,phone && detailed ? 1024:2048);
    if(data.way.empty())tile.way=level.view;
    else texture(data.way,tile.lean,tile.way,1024);
    if(data.age.empty())tile.age=level.view;
    else texture(data.age,tile.worn,tile.age,1024);
    tile.detailed=detailed;
    if(!data.see.empty()){
        uint32_t count=u32(data.see,0),w=u32(data.see,4),h=u32(data.see,8),sets=u32(data.see,12);
        check(count>=tile.parts.size() && w && h && w<4096 && h<4096 && sets<0xffff &&
              data.see.size()==sightHead+size_t(w)*h*2+size_t(sets)*((count+7)/8),"Old sight sets. Run tools/cook_sight.py");
        tile.sight=data.see;
    }
}
// A set of bits per place, or null where nothing is known.
static const uint8_t* sightFrom(const Tile& t,float x,float y){
    if(t.sight.empty())return nullptr;
    float at[3];
    uint32_t w=u32(t.sight,4),h=u32(t.sight,8);
    std::memcpy(at,t.sight.data()+16,sizeof at);
    float u=(x-at[0])/at[2],v=(y-at[1])/at[2];
    if(!(u>=0 && v>=0 && u<float(w) && v<float(h)))return nullptr;
    const uint8_t* place=t.sight.data()+sightHead+2*(size_t(v)*w+size_t(u));
    unsigned row=place[0]|place[1]<<8;
    if(row>=u32(t.sight,12))return nullptr;
    return t.sight.data()+sightHead+size_t(w)*h*2+row*((u32(t.sight,0)+7)/8); // of all its parts, those left out too
}
static void discard(Tile& t){
    if(!t.verts.id)return;
    sg_destroy_view(t.light);sg_destroy_image(t.image);
    if(t.lean.id){sg_destroy_view(t.way);sg_destroy_image(t.lean);}
    if(t.worn.id){sg_destroy_view(t.age);sg_destroy_image(t.worn);}
    sg_destroy_buffer(t.verts);sg_destroy_buffer(t.indices); t={};
}
// A material goes with the last block that wears it, as from the native game's
// shelf. Never while a block is on its way: it counts on what was here when it left.
// The browser's files are let go of once they are here, so there they stay.
static void sweep(){
#if !defined(__EMSCRIPTEN__)
    if(!spare || pending>=0)return;
    spare=false;
    Loaded worn=pinned;
    for(auto& b:all)for(const Tile* t:{&b.full,&b.far})for(const auto& part:t->parts){worn.set(part.color);worn.set(part.shape);}
    for(unsigned id=1;id<materials.size();id++){
        if(!shared.test(id) || worn.test(id))continue;
        sg_destroy_view(materials[id].view);sg_destroy_image(materials[id].image);
        materials[id]={};shared.reset(id);
    }
#endif
}
} // namespace

void look(float ax,float ay,float bx,float by){
    for(auto& b:all){
        b.full.seen[0]=sightFrom(b.full,ax,ay);
        b.full.seen[1]=sightFrom(b.full,bx,by);
    }
}
void load(bool mobile){
    phone=mobile;nearOnly=false;
    sparing=means::size(mobile)==means::small;
    bright=sg_query_pixelformat(SG_PIXELFORMAT_ASTC_6x6_HDR).sample;
    auto index=readAsset("tiles.bin");
    auto count=u32(index,0);
    check(count>0 && count<100 && index.size()==4+count*sizeof(Area),"Invalid city index");
    all.resize(count);materials.resize(512);
    const unsigned char flat[16]={1,0,0,0,1,0,0,0,1,0,0,0,128,128,128,128};
    texture(Bytes(flat,flat+16),level.image,level.view,1);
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
void stream(const Drive& d,bool wait,bool deep){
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
        block.full.index=block.far.index=i;
        if(d.driving) block.dist=std::min(now,8+distance(p.x+1.6f*d.car.vx,p.y+1.6f*d.car.vy));
        block.full.distance=block.far.distance=now;
        order.push_back(i);
    }
    // Keep a few metres of hysteresis when two blocks contend for the last slot.
    auto score=[](int i){return all[i].dist-(all[i].full.verts.id?10.f:0.f);};
    std::sort(order.begin(),order.end(),[&](int a,int b){return score(a)<score(b);});
    // City.swift: everything within 75 m is fetched, everything beyond 105 m let go, and nobody counts.
    // A computer fetches it a little sooner. The browser, and an Android phone that is
    // not a large one, have a limit besides: no such phone was ever measured with more.
    const auto size=means::size(phone);
#if defined(__EMSCRIPTEN__)
    const bool counted=true;
#elif defined(__ANDROID__)
    const bool counted=size<means::large;
#else
    const bool counted=false;
#endif
    const int capacity=!counted?int(all.size()):phone?8:12;
    float radius=!phone?90:counted?72:75,keep=!phone?115:counted?97:105;
    // Once the memory has run short it stays with the nearest, or they would come and go for ever.
    static unsigned looks=0;
    if(!nearOnly && ++looks%60==0)nearOnly=means::tight();
    if(nearOnly){radius=48;keep=60;}
    // Deep inside, the far streets are let go. Down in the lobby they come back, long before the doors.
    deep=deep && size<means::large;
    if(deep)keep=std::min(keep,size==means::small?46.f:70.f);
#if defined(__EMSCRIPTEN__)
    // The browser fetches and inflates asynchronously. Upload the ready
    // starting blocks together, then budget one new detailed block per frame.
    const bool initial=resident()==0;
    bool uploaded=false;
#else
    if(pending>=0 && (wait || loading.wait_for(std::chrono::milliseconds(0))==std::future_status::ready)){
        int i=pending;pending=-1;
        // One that will not open is tried again later. The city goes on without it.
        try{
            auto result=loading.get();
            if(all[i].dist<=keep+1)upload(all[i].full,result,true);
        }catch(const std::exception& e){
            std::printf("Block %s: %s\n",all[i].box.name,e.what());
            discard(all[i].full);
            all[i].broken=std::chrono::steady_clock::now()+std::chrono::seconds(8);
        }
    }
    sweep();
#endif
    for(int rank=0;rank<int(order.size());rank++){
        int i=order[rank];
        auto& b=all[i];
        if(b.full.verts.id && (b.dist>keep || rank>=capacity)){discard(b.full);spare=true;}
        if(rank>=capacity || b.full.verts.id || b.dist>radius || (deep && !wait))continue;
#if defined(__EMSCRIPTEN__)
        if(uploaded && !initial && !wait)continue;
        auto name=std::string("t_")+b.box.name;
        if(prepareBlock(name.c_str())){
            upload(b.full,fetch(name,shared),true);
            uploaded=true;
        }
#else
        if(pending>=0 || (!wait && std::chrono::steady_clock::now()<b.broken))continue;
        auto name=std::string("t_")+b.box.name;
        if(wait || (b.dist<18 && !resident()))upload(b.full,fetch(name,shared),true);
        else {
            // File IO only on the worker. Sokol object creation and release stay on the render thread.
            pending=i;
            loading=std::async(std::launch::async,[name=std::move(name),here=shared]{
#if defined(__APPLE__)
                // As Swift's own queue for the blocks: a busy phone must not let it wait.
                pthread_set_qos_class_self_np(QOS_CLASS_USER_INITIATED,0);
#endif
                return fetch(name,here);
            });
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
std::vector<const Tile*> close(){
    std::vector<const Tile*> list;
    for(auto& b:all)if(b.full.verts.id)list.push_back(&b.full);
    return list;
}
sg_view material(unsigned id){return materials.at(id).view;}
void need(unsigned id){
    if(!id || id>=materials.size())return;
    pinned.set(id);
    if(shared.test(id))return;
    const auto bytes=readAsset(("c_"+std::to_string(id)+".tex").c_str());
    if(bytes.empty())return; // the browser has let it go: whoever wears it goes without
    texture(bytes,materials[id].image,materials[id].view,materialLimit(bytes));
    shared.set(id);
}
const char* name(int index){return all.at(size_t(index)).box.name;}
Box box(int index){const auto& a=all.at(size_t(index)).box;return {a.x0,a.y0,a.x1,a.y1};}
void release(){
#if !defined(__EMSCRIPTEN__)
    if(pending>=0){loading.wait();loading={};pending=-1;}
#endif
    for(auto& b:all){discard(b.full);discard(b.far);}
    for(auto& m:materials)if(m.view.id){sg_destroy_view(m.view);sg_destroy_image(m.image);}
    if(level.view.id){sg_destroy_view(level.view);sg_destroy_image(level.image);level={};}
    shared.reset();pinned.reset();spare=false;materials.clear();all.clear();view.clear();
}
}
