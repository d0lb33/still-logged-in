#include "body.hpp"
#include "rooms.hpp"
#include "MarlowBridge.h"
#include "settings.hpp"
#include "things.hpp"
#include <string>
#include "assets.hpp"
#include "pixels.hpp"
#include "drive.hpp"
#include "rooms.glsl.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <array>
#include <utility>
#include <vector>

namespace rooms {
namespace {
using U = std::uint32_t;
using Bytes = std::vector<unsigned char>;
constexpr float radius = .21f, walking = 1.75f;
constexpr float eyeHeight = 1.60f;
constexpr float rad = .01745329252f;

// Binary schemas shared with tools/cook_rooms.py. Mesh vertices retain the
// pack's native 28-byte layout (position, normal/probe, UV, lightmap UV).
struct Header {
    char magic[4];
    U maps[8], vertices, indices, materials, parts, doors, uses, sheets, bytes;
};
struct Probe { float at[3], lo[3], hi[3]; };
struct Material { U diffuse, shape; float tint[4], finish[4], layers[4]; };
struct Part { U first, count, material, node; float lo[3], hi[3]; };
struct Door {
    char name[24];
    float x, y, z, dx, dy, degrees;
    bool is(const char* key) const { return std::strcmp(name,key)==0; }
    bool front() const { return !std::strncmp(name,"front1.",7); }
};
struct Point { char name[24]; float x,y,z,reach,size[3]; };
struct Sheet { U w,h,offset; float x,y,cell,reach,a,b,c; };
struct Wheel { float pivot[3],axis[3],rpm; };   // what turns while the projector runs: nodes 252 and down
static_assert(sizeof(Header)==68 && sizeof(Probe)==36 && sizeof(Material)==56 &&
    sizeof(Part)==40 && sizeof(Door)==48 && sizeof(Point)==52 && sizeof(Sheet)==40 && sizeof(Wheel)==28);

struct Reader {
    Bytes data;
    size_t pos=0;
    size_t left() const { return data.size()-pos; }
    const unsigned char* take(size_t size) {
        if (size>left()) return nullptr;
        const auto* p=data.data()+pos;
        pos+=size;
        return p;
    }
    template<class T> bool read(T& v) {
        const auto* p=take(sizeof v);
        if (!p) return false;
        std::memcpy(&v,p,sizeof v);
        return true;
    }
    template<class T> bool array(std::vector<T>& v,U count) {
        if (count>left()/sizeof(T)) return false;
        v.resize(count);
        if (count) std::memcpy(v.data(),take(count*sizeof(T)),count*sizeof(T));
        return true;
    }
};

struct Map { sg_image image{}; sg_view view{}; };
struct Scene {
    Header header{};
    Probe probes[4]{};
    std::vector<Material> materials;
    std::vector<Part> parts;
    std::vector<Door> doors;
    std::vector<Point> uses;
    std::vector<Sheet> sheets;
    std::vector<Wheel> wheels;
    Bytes nav;
    sg_buffer vertices{}, indices{};
};

// Every room was graded on film of its own. These rows, fitted to the packs'
// film tables, make the city's film answer as theirs do (within .002).
constexpr float films[3][9]={
    {1,0,0, 0,1,0, 0,0,1},
    {.9772f,-.1015f,-.0181f, .0056f,1.0713f,-.0060f, .0086f,.0300f,1.3711f},
    {1.8646f,-.1219f,-.0182f, .0058f,1.9733f,-.0060f, .0098f,.0332f,2.3047f}};
struct Film {
    float now[9]={1,0,0, 0,1,0, 0,0,1},film[9]={1,0,0, 0,1,0, 0,0,1},was[9]{},lit=0; // lit: the mains are on
    int place=0;
    float t=1,open=1;
    void tend(int where,float dt){
        // Eyes take a second or two to get used to the lobby.
        open+=((where==1?1.6f+.1f*(1-lit):1.f)-open)*std::min(1.f,dt*.9f);
        if(where!=place){std::copy_n(film,9,was);place=where;t=0;}
        t=std::min(1.f,t+dt/1.1f);
        for(int i=0;i<9;i++)now[i]=(film[i]=was[i]+(films[place][i]-was[i])*t)*open;
    }
} film_;

// A leaf on its hinge: 0 shut, 1 open, and where it is on its way to. After Leaf in Game/World.swift.
struct Hinge {
    float at=0,speed=0,goal=-1;
    bool move(float dt){
        const float was=at;
        if(goal>=0){
            speed+=((goal-at)*9-speed*5.2f)*dt;
            at+=speed*dt;
            if(std::abs(goal-at)<.002f && std::abs(speed)<.02f){at=goal;speed=0;goal=-1;}
        }else if(std::abs(speed)>.001f){
            speed*=std::exp(-dt*2.4f);
            at+=speed*dt;
        }
        if(at<0)at=speed=0;
        if(at>1){at=1;speed=0;}
        return at!=was;
    }
    bool shut() const {return at<.5f && goal<=0;}
};
// They stay as they were left, whoever has the player meanwhile.
struct Doors {
    Hinge front,stair,booth;
    bool tried=false,freed=false,dark=false,stands=false;
};
struct Play:Doors {
    bool playing=false, entered=false, picked=false;
    float swing=0;
    float x=0,y=0,z=.16f;
    float glow=0, lamp=0, power=1, house=0, mains=-1, projector=-1, ear=0, lampYaw=0, lampPitch=0, clock=0, pace=0, going=0;
    bool phone=false;
    Event offer=Event::none;
    const props::Thing *item=nullptr,*used=nullptr;
    Point target{};
    U liftedNode=0;
    float amount=0, center[3]{},to[3]{},turn[4]{0,0,0,1},size=0;
    bool lowering=false;
    const Door* drag=nullptr;
    float lift=0,dragged=0,pinch=1;
    float bump=0,stride=0,bob=0; // what the hand feels: doors, things, steps
    float level=0;              // the eyes above the sea, without the step in them
    bool foot=false;
    float lens=1,hold=0,align=0,zoom=1,flash=0,lastYaw=0,lastPitch=0;
    struct Gaze { float yaw=0,pitch=0,left=0; bool on=false; } gaze; // the eyes go to a door that is taken hold of, and back
    const Door* leaf=nullptr;   // the one under the finger
} player;
bool tall=false,steady=false;
float wide(){return tall?58.f:60.f;}      // the lens in the rooms, a little wider than out in the street
void feel(float k){player.bump=std::max(player.bump,k);}
struct Lamp {
    sg_shader shader{};
    sg_pipeline pipe{};
    sg_image color{}, depth{};
    sg_view target{}, z{}, view{};
    bool valid=false;

    bool create(bool mobile) {
        sg_image_desc d{};
        d.width=d.height=mobile?1024:1536;
        d.sample_count=1;
        d.pixel_format=SG_PIXELFORMAT_RGBA8;
        d.usage.color_attachment=true;
        color=sg_make_image(d);
        d.usage={}; d.usage.depth_stencil_attachment=true;
        d.pixel_format=SG_PIXELFORMAT_DEPTH;
        depth=sg_make_image(d);
        sg_view_desc v{};
        v.color_attachment.image=color; target=sg_make_view(v);
        v={}; v.depth_stencil_attachment.image=depth; z=sg_make_view(v);
        v={}; v.texture.image=color; view=sg_make_view(v);
        sg_pipeline_desc p{};
        p.shader=shader=sg_make_shader(torch_depth_shader_desc(sg_query_backend()));
        p.sample_count=1;
        p.colors[0].pixel_format=SG_PIXELFORMAT_RGBA8;
        p.depth.pixel_format=SG_PIXELFORMAT_DEPTH;
        p.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;
        p.depth.write_enabled=true;
        p.index_type=SG_INDEXTYPE_UINT32;
        p.layout.buffers[0].stride=28;
        p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
        pipe=sg_make_pipeline(p);
        return sg_query_pipeline_state(pipe)==SG_RESOURCESTATE_VALID &&
               sg_query_view_state(view)==SG_RESOURCESTATE_VALID &&
               sg_query_view_state(target)==SG_RESOURCESTATE_VALID &&
               sg_query_view_state(z)==SG_RESOURCESTATE_VALID;
    }
    void clear() {
        if (pipe.id) sg_destroy_pipeline(pipe);
        if (shader.id) sg_destroy_shader(shader);
        if (view.id) sg_destroy_view(view);
        if (target.id) sg_destroy_view(target);
        if (z.id) sg_destroy_view(z);
        if (color.id) sg_destroy_image(color);
        if (depth.id) sg_destroy_image(depth);
    }
};

struct Theatre {
    Lamp lamp;
    float plane=.16f;
    Scene halls[2];
    std::vector<Map> maps;
    sg_sampler clamp{}, tile{};
    sg_shader shader{}, cutShader{};
    sg_pipeline opaque{}, cut{}, glass{}; // cut: what has holes in it
    sg_shader hazeShader[2]{};
    sg_pipeline haze[2]{};      // the projector's beam, and dust
    U age[2]{};
    bool ready=false;
} theatre;

bool upload(const sg_image_desc& d) {
    auto& map=theatre.maps.emplace_back();
    map.image=sg_make_image(d);
    if (sg_query_image_state(map.image)!=SG_RESOURCESTATE_VALID) return false;
    sg_view_desc view{};
    view.texture.image=map.image;
    map.view=sg_make_view(view);
    return sg_query_view_state(map.view)==SG_RESOURCESTATE_VALID;
}

#include "laptop.inl"

// ASTC on Apple family 6 and later can sample the original HDR bakes.
// Light layers have their own dimensions and partial mip chains.
bool nativeMap(const char* name) {
    Reader r{readAsset(name)};
    U w,h,n,kind;
    if (!r.read(w) || !r.read(h) || !r.read(n) || !r.read(kind) ||
        !w || !h || w>4096 || h>4096 || !n || n>13 || !(std::max(w,h)>>(n-1))) return false;
    sg_image_desc d{};
    switch(kind) {
        case 0x93b4: d.pixel_format=SG_PIXELFORMAT_ASTC_6x6_RGBA; break;
        case 0x93d4: d.pixel_format=SG_PIXELFORMAT_ASTC_6x6_SRGBA; break;
        case 0x193b4: d.pixel_format=SG_PIXELFORMAT_ASTC_6x6_HDR; break;
        case 0x93d2: d.pixel_format=SG_PIXELFORMAT_ASTC_5x5_SRGBA; break; // small cloths
        default: return false;
    }
    size_t bytes=0;
    const U side=kind==0x93d2?5:6;
    for (U i=0;i<n;++i)
        bytes+=16*((std::max(1u,w>>i)+side-1)/side)*((std::max(1u,h>>i)+side-1)/side);
    if (bytes!=r.left()) return false;
    d.label=name;
    d.width=int(w); d.height=int(h); d.num_mipmaps=int(n);
    d.data={r.take(bytes),bytes};
    return upload(d);
}

bool portableMap(Reader& reader) {
    U w,h,n;
    if (!reader.read(w) || !reader.read(h) || !reader.read(n)) return false;
    const auto form=pixels::squeezed(n);
    if (!w || !h || w>4096 || h>4096 || !n || n>13 || !(std::max(w,h)>>(n-1))) return false;
    size_t bytes=0;
    for (U i=0;i<n;++i) bytes+=pixels::bytes(std::max(1u,w>>i),std::max(1u,h>>i),form);
    const auto* p=reader.take(bytes);
    if (!p) return false;
    sg_image_desc d{};
    d.width=int(w); d.height=int(h); d.num_mipmaps=int(n);
    d.pixel_format=pixels::format(form);
    d.data={p,bytes};
    return upload(d);
}

bool readMaps() {
    theatre.maps.emplace_back(); // Index zero is a missing texture.
    if (sg_query_pixelformat(SG_PIXELFORMAT_ASTC_6x6_HDR).sample) {
        Reader index{readAsset("metal/rooms.bin")};
        if (index.left()) {
            U count;
            if (!index.read(count) || !count || count>256) return false;
            theatre.maps.reserve(count+3);
            Reader probes{readAsset("metal/probes.bin")};
            for (U id=1;id<=count;++id) {
                U native;
                if (!index.read(native) || native>1) return false;
                if (native) {
                    char name[40];
                    std::snprintf(name,sizeof name,"metal/room%u.astc",id);
                    if (!nativeMap(name)) return false;
                } else if (!portableMap(probes)) return false;
            }
            if (index.left() || probes.left() || !nativeMap("metal/lobby.astc") ||
                !nativeMap("metal/upstairs.astc")) return false;
            theatre.age[0]=count+1;
            theatre.age[1]=count+2;
            std::printf("Marlow: %u interior maps, original ASTC materials and HDR lighting\n",count);
            return true;
        }
    }
    U total=1, expected=0;
    for (U chunk=0;chunk<total;++chunk) {
        char name[40];
        std::snprintf(name,sizeof name,"room_maps%u.bin",chunk);
        Reader reader{readAsset(name)};
        char magic[4];
        U chunks,count;
        if (!reader.read(magic) || std::memcmp(magic,"MTX1",4) ||
            !reader.read(chunks) || !reader.read(count) || !chunks || chunks>32 || count>256) return false;
        if (!chunk) {
            total=chunks;
            expected=count;
            theatre.maps.reserve(count+1);
        } else if (total!=chunks || expected!=count) return false;
        while (reader.left()) if (theatre.maps.size()>expected || !portableMap(reader)) return false;
    }
    theatre.age[0]=expected-1; // the last two, as they are above
    theatre.age[1]=expected;
    return expected>2 && theatre.maps.size()==expected+1;
}

bool readScene(Scene& room,const char* filename) {
    Reader reader{readAsset(filename)};
    auto& h=room.header;
    if (!reader.read(h) || std::memcmp(h.magic,"MRM2",4) || !h.vertices || !h.indices ||
        h.vertices>reader.left()/28 || h.indices>reader.left()/4 ||
        !reader.read(room.probes) || !reader.array(room.materials,h.materials) ||
        !reader.array(room.parts,h.parts) || !reader.array(room.doors,h.doors) ||
        !reader.array(room.uses,h.uses) || !reader.array(room.sheets,h.sheets)) return false;
    for (auto id:h.maps) if (id>=theatre.maps.size()) return false;
    for (const auto& m:room.materials)
        if (m.diffuse>=theatre.maps.size() || m.shape>=theatre.maps.size()) return false;
    for (const auto& p:room.parts)
        if (p.material>=h.materials || p.first>h.indices || p.count>h.indices-p.first ||
            (p.node>h.doors && (p.node<250 || p.node>255))) return false;
    for (const auto& q:room.sheets)
        if (q.offset>h.bytes || !q.w || !q.h || q.w>(h.bytes-q.offset)/q.h || !(q.cell>0)) return false;
    for (auto& d:room.doors) d.name[23]=0;
    for (auto& p:room.uses) p.name[23]=0;
    sg_buffer_desc v{},i{};
    v.data={reader.take(h.vertices*28),size_t(h.vertices)*28};
    i.usage.index_buffer=true;
    i.data={reader.take(h.indices*4),size_t(h.indices)*4};
    if (!v.data.ptr || !i.data.ptr || !reader.array(room.nav,h.bytes) ||
        !reader.array(room.wheels,U(reader.left()/sizeof(Wheel))) || reader.left()) return false;
    for (const auto& p:room.parts) if (p.node>h.doors && p.node<253 && 252-p.node>=room.wheels.size()) return false;
    room.vertices=sg_make_buffer(v); room.indices=sg_make_buffer(i);
    return sg_query_buffer_state(room.vertices)==SG_RESOURCESTATE_VALID &&
           sg_query_buffer_state(room.indices)==SG_RESOURCESTATE_VALID;
}

// The pavement before the doors, as the street has it (tools/cook_doorstep.py).
bool doorstep(Scene& room){
    const auto data=readAsset("doorstep.bin");
    Sheet s{};
    if(data.size()<sizeof s)return false;
    std::memcpy(&s,data.data(),sizeof s);
    if(!s.w || !s.h || !(s.cell>0) || size_t(s.w)*s.h!=data.size()-sizeof s)return false;
    s.offset=U(room.nav.size());
    room.nav.insert(room.nav.end(),data.begin()+sizeof s,data.end());
    room.sheets.push_back(s);
    return true;
}

bool makePipelines(sg_pixel_format hdr,int samples) {
    sg_sampler_desc s{};
    s.min_filter=s.mag_filter=s.mipmap_filter=SG_FILTER_LINEAR;
    s.wrap_u=s.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
    s.max_anisotropy=4; // both as the native game has them
    theatre.clamp=sg_make_sampler(s);
    s.wrap_u=s.wrap_v=SG_WRAP_REPEAT;
    s.max_anisotropy=8;
    theatre.tile=sg_make_sampler(s);
    theatre.shader=sg_make_shader(interior_shader_desc(sg_query_backend()));
    if (sg_query_shader_state(theatre.shader)!=SG_RESOURCESTATE_VALID) return false;
    sg_pipeline_desc d{};
    d.shader=theatre.shader;
    d.colors[0].pixel_format=hdr;
    d.sample_count=samples;
    d.depth.pixel_format=SG_PIXELFORMAT_DEPTH;
    d.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;
    d.depth.write_enabled=true;
    d.index_type=SG_INDEXTYPE_UINT32;
    d.layout.buffers[0].stride=28;
    d.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
    d.layout.attrs[1].format=SG_VERTEXFORMAT_BYTE4N; d.layout.attrs[1].offset=12;
    d.layout.attrs[2].format=SG_VERTEXFORMAT_FLOAT2; d.layout.attrs[2].offset=16;
    d.layout.attrs[3].format=SG_VERTEXFORMAT_USHORT2N; d.layout.attrs[3].offset=24;
    theatre.opaque=sg_make_pipeline(d);
    theatre.cutShader=sg_make_shader(interior_cut_shader_desc(sg_query_backend()));
    d.shader=theatre.cutShader;
    theatre.cut=sg_make_pipeline(d);
    d.shader=theatre.shader;
    d.depth.write_enabled=false;
    auto& blend=d.colors[0].blend;
    blend.enabled=true;
    blend.src_factor_rgb=SG_BLENDFACTOR_ONE; // what shines in a pane comes on top of what is behind it
    blend.dst_factor_rgb=SG_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
    theatre.glass=sg_make_pipeline(d);
    blend.dst_factor_rgb=SG_BLENDFACTOR_ONE;
    d.index_type=SG_INDEXTYPE_NONE;
    d.primitive_type=SG_PRIMITIVETYPE_TRIANGLE_STRIP;
    d.layout={};
    int n=0;
    for (auto desc:{beam_shader_desc,mote_shader_desc}) {
        d.shader=theatre.hazeShader[n]=sg_make_shader(desc(sg_query_backend()));
        theatre.haze[n]=sg_make_pipeline(d);
        if (sg_query_pipeline_state(theatre.haze[n++])!=SG_RESOURCESTATE_VALID) return false;
    }
    return sg_query_pipeline_state(theatre.opaque)==SG_RESOURCESTATE_VALID &&
           sg_query_pipeline_state(theatre.cut)==SG_RESOURCESTATE_VALID &&
           sg_query_pipeline_state(theatre.glass)==SG_RESOURCESTATE_VALID;
}

float shaken(const Door& d);
float angle(const Door& d) {
    float t=shaken(d);
    if (d.front()) t+=player.front.at;
    else if (d.is("stair")) t+=player.stair.at;
    else if (d.is("booth")) t+=player.booth.at;
    else if (d.is("stalls_east.r")) t+=player.swing;
    return t*d.degrees*rad;
}

bool visible(const Part& part,const room_camera_t& c) {
    // A door's stored bounds represent the closed position.
    if (part.node && part.node!=255) return true;
    for (auto axis:{c.roomRight,c.roomUp}) for (float side:{-1.f,1.f}) {
        float edge=0;
        for (int i=0;i<3;i++) {
            float n=c.roomForward[i]+side*axis[i]*(axis==c.roomRight?c.roomRight[3]:c.roomForward[3]);
            edge+=n*((n>0?part.hi[i]:part.lo[i])-c.roomEye[i]);
        }
        if (edge<-.03f) return false;
    }
    return true;
}

template<class T> void uniforms(int slot,const T& block) {
    sg_apply_uniforms(slot,{&block,sizeof block});
}

room_camera_t camera(const Walk& w,float time,float aspect) {
    float sx=player.lens/(std::tan(w.fov*rad*.5f)*std::max(1.f,aspect));
    float sy=std::sin(w.yaw),cy=std::cos(w.yaw),sp=std::sin(w.pitch),cp=std::cos(w.pitch);
    float cr=std::cos(w.roll),sr=std::sin(w.roll);
    return {{w.x,w.y,w.z,time},{cy*cr-sy*sp*sr,-sy*cr-cy*sp*sr,cp*sr,sx},
            {sy*cp,cy*cp,sp,sx*aspect},{-sy*sp*cr-cy*sr,-cy*sp*cr+sy*sr,cp*cr,1},
            {0,0,1,0}};
}

// The phone's lamp in the hand, a little behind where the eyes go; at the ear
// it looks at the floor. With it out, the light of a phone that lies there.
// The projection encloses the full cone, independent of display aspect.
room_camera_t lampCamera(room_camera_t c,float* power=nullptr) {
    const auto& p=player;
    float at[3],to[3],strength=0;
    if(p.lamp>.01f){
        float tilt=p.lampPitch+(-1.25f-p.lampPitch)*p.ear;
        float sy=std::sin(p.lampYaw),cy=std::cos(p.lampYaw),f[3]={sy*std::cos(tilt),cy*std::cos(tilt),std::sin(tilt)},r[3]={cy,-sy,0};
        float sway=prefs::calm()?0:.012f+.03f*p.pace,a=sway*std::sin(p.clock*1.7f),b=sway*std::cos(p.clock*1.3f);
        for(int i=0;i<3;i++){
            at[i]=c.roomEye[i]+r[i]*.17f+f[i]*.08f-(i==2?.24f:0);
            to[i]=f[i]*3.2f+r[i]*(a-.14f)+(i==2?.18f+b:0);
        }
        strength=10.5f*p.power*p.lamp*(1-.72f*p.ear);
    }else{
        bool hall=c.roomEye[0]>1.65f;
        const float phone[3][7]={
            {-1.2f,8.3f,8.53f,4.2f,-1.7f,-.5f,2.6f*(1+.12f*std::sin(p.clock*2.1f))},
            {-7.8f,9.93f,8.45f,.12f,.1f,1,1.1f},
            {-7.45f,8.45f,9.01f,-1,.05f,-.1f,.55f}}; // held up to the marks on the door frame
        const auto& q=phone[hall?0:reading()?2:1];
        std::copy_n(q,3,at);std::copy_n(q+3,3,to);
        strength=5*q[6]*p.glow;
    }
    float n=1/std::sqrt(to[0]*to[0]+to[1]*to[1]+to[2]*to[2]);
    for(auto& v:to)v*=n;
    float r[3]={to[1],-to[0],0};
    if(std::abs(to[2])>.95f){r[0]=-to[2];r[1]=0;r[2]=to[0];}
    n=1/std::sqrt(r[0]*r[0]+r[1]*r[1]+r[2]*r[2]);
    for(int i=0;i<3;i++){c.roomEye[i]=at[i];c.roomForward[i]=to[i];c.roomRight[i]=r[i]*n;}
    for(int i=0;i<3;i++){int j=(i+1)%3,k=(i+2)%3;c.roomUp[i]=c.roomRight[j]*to[k]-c.roomRight[k]*to[j];}
    c.roomRight[3]=c.roomForward[3]=1.376f;
    if(power)*power=strength;
    return c;
}

void nodePose(const Scene& r,U node,room_camera_t& cam) {
    cam.lift[3]=0;
    if(node && node==player.liftedNode){
        float t=player.amount*player.amount*(3-2*player.amount);
        cam.lift[3]=t;
        float sign=player.turn[3]<0?-1.f:1.f;
        for(int i=0;i<3;i++){
            cam.lift[i]=player.center[i];
            cam.destination[i]=player.to[i];
            cam.rotation[i]=sign*t*player.turn[i];
        }
        cam.rotation[3]=1-t+t*std::abs(player.turn[3]);
    }
    if (node<253 && 252-node<r.wheels.size()) {
        // Machinery turns for as long as the lamp behind it burns.
        if (player.projector>.05f && upstairs() && !prefs::calm()) {
            const auto& q=r.wheels[252-node];
            // Faster than a film camera can follow, so it is shown the way one would catch it.
            const float turn=std::abs(q.rpm)>600?std::floor(player.clock*24)*.7f:player.clock*q.rpm/60*6.2831853f;
            const float a=std::remainder(turn,12.5663706f)*.5f,n=std::hypot(q.axis[0],q.axis[1],q.axis[2]);
            for(int i=0;i<3;i++){cam.lift[i]=cam.destination[i]=q.pivot[i];cam.rotation[i]=std::sin(a)*q.axis[i]/n;}
            cam.rotation[3]=std::cos(a);
            cam.lift[3]=.001f; // turned, not held
        }
        cam.hinge[0]=cam.hinge[1]=cam.hinge[3]=0;
        cam.hinge[2]=1;
    } else if (node && node<253) {
        const auto& d=r.doors[node-1];
        float a=angle(d);
        cam.hinge[0]=d.x; cam.hinge[1]=d.y;
        cam.hinge[2]=std::cos(a); cam.hinge[3]=std::sin(a);
    } else {
        cam.hinge[0]=cam.hinge[1]=cam.hinge[3]=0;
        cam.hinge[2]=1;
    }
    uniforms(UB_room_camera,cam);
}

struct Floor { float z=0, clearance=-1; };
Floor floorAt(float x,float y,float z);

// What shines into the lobby from the street, and the openings it comes by.
// The leaves that swing show their glass narrower and narrower.
void street(room_light_t& u){
    float pane[9][4]={{-2.954f,-2.248f,.57f,2.305f},{-2.f,-1.294f,.57f,2.305f},{-.834f,-.128f,.57f,2.305f},
        {.128f,.834f,.57f,2.305f},{1.286f,1.992f,.57f,2.305f},{2.248f,2.954f,.57f,2.305f},
        {-3.07f,-1.06f,2.56f,3.02f},{-.95f,.95f,2.56f,3.02f},{1.06f,3.07f,2.56f,3.02f}};
    constexpr float hinge=.962f;
    float shut[2]={1,1};
    for(const auto& d:theatre.halls[0].doors)if(d.front())shut[d.x>0]=std::clamp(std::abs(std::cos(angle(d))),0.f,1.f);
    for(int i=0;i<2;i++){pane[2][i]=(pane[2][i]+hinge)*shut[0]-hinge;pane[3][i]=(pane[3][i]-hinge)*shut[1]+hinge;}
    auto set=[](float* v,float x,float y,float z,float w){v[0]=x;v[1]=y;v[2]=z;v[3]=w;};
    set(u.door,.75f,.74f,3,.026f*(1+.6f*(2-shut[0]-shut[1])));
    set(u.gap,-hinge+hinge*shut[0],hinge-hinge*shut[1],.17f,2.45f);
    set(u.band,.57f,2.305f,2.56f,3.02f);
    for(int i=0;i<9;i++){u.from[i/3][i%3]=pane[i][0];u.to[i/3][i%3]=pane[i][1];}
    set(u.roof,-4.375f,4.375f,-3.35f,-.25f);
    set(u.ground,-5,5,-4.6f,-.4f);
    constexpr float bulb[3]={8.5f,3.655f,.9775f},neon[3]={.20f,.018f,.010f};
    set(u.bulbs,bulb[0],bulb[1],bulb[2],3.7f);
    set(u.wet,bulb[0]*.05f+neon[0],bulb[1]*.05f+neon[1],bulb[2]*.05f+neon[2],.17f);
    set(u.post[0],6.1f,-4.45f,3.61f,34);
    set(u.post[1],-10.6f,-4.45f,3.61f,34);
    set(u.post[2],17.6f,-4.45f,3.61f,34);
}

void cast(const Scene& r,room_camera_t cam) {
    sg_bindings b{};
    b.vertex_buffers[0]=r.vertices;
    b.index_buffer=r.indices;
    sg_apply_bindings(b);
    U prior=~U(0);
    for (const auto& p:r.parts) {
        // Glass and translucent film transmit the torch. A lifted phone is
        // absent from both the depth pass and the visible room.
        if (r.materials[p.material].tint[3]!=0 || (p.node==255 && player.picked) ||
            !visible(p,cam)) continue;
        if (prior!=p.node) { nodePose(r,p.node,cam); prior=p.node; }
        sg_draw(int(p.first),int(p.count),1);
    }
}

// Where the beam lands, roughly, so the room catches some of it back.
void thrownBack(const room_camera_t& lamp,float power,float* back){
    if(power<=.001f)return;
    if(player.lamp>.01f){
        float d=.6f;
        for(;d<7;d+=.25f){
            float at[3];
            for(int i=0;i<3;i++)at[i]=lamp.roomEye[i]+lamp.roomForward[i]*d;
            if(at[2]<player.z+.03f || at[2]>player.z+3.6f)break;
            auto floor=floorAt(at[0],at[1],player.z);
            if(floor.clearance<0 || (floor.clearance<.06f && at[2]<player.z+1.8f))break;
        }
        for(int i=0;i<3;i++)back[i]=lamp.roomEye[i]+lamp.roomForward[i]*std::max(.5f,d-.4f);
        back[3]=power*.13f/(d*d+1.6f)*1.8f;
    }else{
        std::copy_n(lamp.roomEye,3,back);
        back[2]+=.19f;back[3]=power/5;
    }
}

// A picture of what shines round about holds two lights, or three, one below the other.
float bands(U map){
    const auto d=sg_query_image_desc(theatre.maps[map?map:1].image);
    return d.height>d.width?3.f:2.f;
}

// Light comes as light, but for the browser on a phone that reads no such blocks:
// there it is its logarithm (tools/squeeze_web.py).
bool linear(U map){
    const auto f=sg_query_image_desc(theatre.maps[map?map:1].image).pixel_format;
    return f==SG_PIXELFORMAT_RGB9E5 || f==SG_PIXELFORMAT_ASTC_6x6_HDR;
}

// The projector's beam through the smoke, and what floats in the air. Pack.beam, Shot.dust.
void drawHaze(const room_camera_t& cam,const room_camera_t& lamp,float yaw,float height){
    const bool upper=upstairs();
    const float level=upper?std::max(0.f,player.projector):0;
    room_haze_t u{};
    if(level>.01f){
        constexpr float lens[3]={0,11.655f,8.792f},colour[3]={5,5.6f,6.2f};
        constexpr float to[4][3]={{-.239f,12.758f,8.692f},{.239f,12.758f,8.692f},{-.239f,12.758f,8.466f},{.239f,12.758f,8.466f}};
        const float k=level*(prefs::calm()?1:.94f+.06f*std::sin(player.clock*31)*std::sin(player.clock*7.3f));
        for(int i=0;i<3;i++){u.lens[i]=lens[i];u.glow[i]=colour[i]*k;for(int j=0;j<4;j++)u.corner[j][i]=to[j][i];}
        beam_light_t light{};
        std::copy_n(cam.roomEye,4,light.eyeTime);std::copy_n(u.lens,3,light.source);std::copy_n(u.glow,3,light.bright);
        sg_apply_pipeline(theatre.haze[0]);
        uniforms(UB_room_camera,cam);uniforms(UB_room_haze,u);uniforms(UB_beam_light,light);
        sg_draw(0,4,40);
    }
    constexpr float air[2][3]={{.012f,.009f,.007f},{.010f,.012f,.015f}};
    const float caught=.5f*(upper?.3f+std::max(0.f,player.mains)+.4f*level:.7f+player.house);
    for(int i=0;i<3;i++)u.still[i]=air[upper][i]*caught;
    u.still[3]=cam.roomForward[3]/cam.roomRight[3];
    u.middle[0]=cam.roomEye[0]+2.6f*std::sin(yaw);u.middle[1]=cam.roomEye[1]+2.6f*std::cos(yaw);
    u.middle[2]=cam.roomEye[2];u.middle[3]=height;
    float power=0;
    lampCamera(cam,&power);
    std::copy_n(lamp.roomEye,3,u.from);u.from[3]=theatre.lamp.valid?1.f:0.f;
    std::copy_n(lamp.roomForward,3,u.way);u.way[3]=power;
    std::copy_n(lamp.roomRight,4,u.across);
    std::copy_n(lamp.roomUp,3,u.upward);u.upward[3]=lamp.roomForward[3];
    u.rows[0]=sg_query_features().origin_top_left?-1.f:1.f;
    sg_bindings b{};
    b.views[VIEW_dustOccluders]=theatre.lamp.valid?theatre.lamp.view:theatre.maps[1].view;
    b.samplers[SMP_dustClamp]=theatre.clamp;
    sg_apply_pipeline(theatre.haze[1]);
    sg_apply_bindings(b);
    uniforms(UB_room_camera,cam);uniforms(UB_room_haze,u);
    sg_draw(0,4,900);
}

void drawHall(const Scene& r,bool upper,bool glass,room_camera_t cam,
              const room_camera_t& lamp,bool mirrorPass,sg_view reflection) {
    sg_bindings b{};
    b.vertex_buffers[0]=r.vertices;
    b.index_buffer=r.indices;
    b.samplers[SMP_linearClamp]=theatre.clamp;
    b.samplers[SMP_linearTile]=theatre.tile;
    auto image=[](U id){return theatre.maps[id?id:1].view;};
    for (int i=0;i<8;++i) b.views[i]=image(r.header.maps[i]);

    b.views[VIEW_roomAge]=image(theatre.age[upper]);
    b.views[VIEW_roomOccluders]=theatre.lamp.valid?theatre.lamp.view:image(1);
    b.views[VIEW_roomFloor]=reflection.id?reflection:image(1);
    room_light_t light{};
    light.encoding[0]=linear(r.header.maps[0])?1.f:0.f;
    light.encoding[1]=mirrorPass?-1.f:reflection.id?1.f:0.f;
    light.encoding[2]=theatre.plane;
    light.encoding[3]=sg_query_features().origin_top_left?-1.f:1.f;
    float power=0;
    lampCamera(cam,&power);
    std::copy_n(lamp.roomEye,3,light.handset);
    light.handset[3]=theatre.lamp.valid?1.f:0.f;
    std::copy_n(lamp.roomRight,4,light.beamX);
    std::copy_n(lamp.roomUp,3,light.beamY);
    light.beamY[3]=lamp.roomForward[3];
    std::copy_n(cam.roomEye,4,light.viewer);
    std::copy_n(lamp.roomForward,3,light.torch);
    light.torch[3]=power;
    light.state[0]=upper?1.f:0.f;
    light.state[1]=player.glow;
    // Tried while the power is off, the switches light the way up for a moment.
    light.state[2]=upper?std::max(0.f,player.mains):player.house;
    light.state[3]=upper?std::max(0.f,player.projector):0;
    thrownBack(lamp,power,light.bounce);
    if(!upper)street(light);
    for (int i=0;i<4;++i) {
        std::copy_n(r.probes[i].at,3,light.origin[i]);
        std::copy_n(r.probes[i].lo,3,light.lower[i]);
        light.lower[i][3]=bands(r.header.maps[4+i]);
        std::copy_n(r.probes[i].hi,3,light.upper[i]);
    }
    sg_apply_pipeline(glass?theatre.glass:theatre.opaque);
    uniforms(UB_room_light,light);
    U prior=~U(0), material=~U(0);
    // What has holes comes after all that has none: only the plain shader lets
    // the GPU leave out what is hidden.
    for (int holes=0;holes<(glass?1:2);++holes) {
    if (holes) {
        sg_apply_pipeline(theatre.cut);
        uniforms(UB_room_light,light);
        prior=material=~U(0);
    }
    for (const auto& p:r.parts) {
        const auto& m=r.materials[p.material];
        if (!glass && (m.tint[3]==1)!=(holes==1)) continue;
        if (glass!=(m.tint[3]==2) || (p.node==255 && player.picked) || !visible(p,cam)) continue;
        if (mirrorPass && p.hi[2]<theatre.plane+.007f) continue;
        if (prior!=p.node) { nodePose(r,p.node,cam); prior=p.node; }
        if (material!=p.material) {
            b.views[VIEW_roomColor]=!upper && p.material==laptop_.material && laptop_.map.view.id?laptop_.map.view:image(m.diffuse);
            b.views[VIEW_roomShape]=image(m.shape);
            sg_apply_bindings(b);
            room_material_t u{};
            std::copy_n(m.tint,4,u.tint);
            std::copy_n(m.finish,4,u.finish);
            std::copy_n(m.layers,4,u.layers);
            u.maps[0]=m.diffuse?1.f:0.f; u.maps[1]=m.shape?1.f:0.f;
            uniforms(UB_room_material,u);
            material=p.material;
        }
        sg_draw(int(p.first),int(p.count),1);
    }
    }
}

Floor floorAt(float x,float y,float z) {
    Floor best;
    for (const auto& r:theatre.halls) for (const auto& s:r.sheets) {
        float gx=(x-s.x)/s.cell, gy=(y-s.y)/s.cell;
        if (gx<0 || gy<0 || gx>=s.w || gy>=s.h) continue;
        float level=s.a*x+s.b*y+s.c;
        if (std::abs(level-z)>.45f) continue;
        const auto* grid=r.nav.data()+s.offset;
        float here=grid[U(gy)*s.w+U(gx)];
        if (here==0) continue;
        auto at=[&](int i,int j) {
            if (U(i)>=s.w || U(j)>=s.h) return here;
            float value=grid[U(j)*s.w+U(i)];
            return value?value:here;
        };
        gx-=.5f; gy-=.5f;
        int i=int(std::floor(gx)), j=int(std::floor(gy));
        float fx=gx-i, fy=gy-j;
        float a=(1-fx)*at(i,j)+fx*at(i+1,j);
        float b=(1-fx)*at(i,j+1)+fx*at(i+1,j+1);
        float c=((1-fy)*a+fy*b-1)*(s.reach/254);
        // At the seam of a landing and inclined sheet, prefer a walkable
        // higher surface. Never snap up to another flight overhead.
        bool overlap=std::min(best.clearance,c)>.198f && std::abs(level-best.z)>.08f;
        if (overlap?level>best.z:c>best.clearance) best={level,c};
    }
    return best;
}

void doorPush(float& x,float& y,float z) {
    for (const auto& r:theatre.halls) for (const auto& d:r.doors) {
        if (std::abs(d.z-z)>1.2f || std::abs(x-d.x)>1.4f || std::abs(y-d.y)>1.4f) continue;
        float a=angle(d), c=std::cos(a), s=std::sin(a);
        float dx=c*d.dx-s*d.dy,dy=s*d.dx+c*d.dy;
        float t=std::clamp(((x-d.x)*dx+(y-d.y)*dy)/(dx*dx+dy*dy),0.f,1.f);
        float u=x-d.x-t*dx, v=y-d.y-t*dy;
        float dist=std::hypot(u,v);
        if (dist<radius+.05f && dist>.00001f) {
            x+=u*((radius+.05f-dist)/dist);
            y+=v*((radius+.05f-dist)/dist);
        }
    }
}

bool settle(float dx,float dy) {
    auto& p=player;
    float x=p.x+dx, y=p.y+dy;
    auto clearance=[&](float u,float v){ return std::max(0.f,floorAt(u,v,p.z).clearance); };
    for (int pass=0;pass<4;++pass) {
        doorPush(x,y,p.z);
        Floor f=floorAt(x,y,p.z);
        if (f.clearance<0) return false;
        if (f.clearance>=radius-.001f) {
            p.x=x; p.y=y; p.z=f.z;
            return true;
        }
        float gx=clearance(x+.05f,y)-clearance(x-.05f,y);
        float gy=clearance(x,y+.05f)-clearance(x,y-.05f);
        float n=std::hypot(gx,gy);
        if (n<.0001f) break;
        x+=gx*(radius+.002f-f.clearance)/n;
        y+=gy*(radius+.002f-f.clearance)/n;
    }
    return false;
}

void findOffer(const Walk& w) {
    auto& p=player;
    p.lastYaw=w.yaw;p.lastPitch=w.pitch;
    p.offer=Event::none;p.item=nullptr;
    float best=-1.f;
    auto target=[&](Event e,float x,float y,float range,float bias) {
        float u=x-w.x,v=y-w.y,dist=std::hypot(u,v);
        float facing=(u*std::sin(w.yaw)+v*std::cos(w.yaw))/std::max(.01f,dist);
        if (dist>range || (facing<.13f && dist>.86f)) return;
        float weight=bias+facing*.65f-dist/range;
        if (weight>best) { best=weight; p.offer=e; }
    };
    if (p.z<.7f) {
        if (p.front.shut()) target(p.tried?Event::frontLift:Event::doorStuck,0,.75f,2.75f,.8f);
        if (p.stair.shut() && w.y<6.3f) target(Event::stairOpen,6.6f,6.07f,2.3f,1.2f);
        if (w.y>8.3f) {
            target(Event::seats,2.6f,11.1f,2.2f,.5f);
            target(Event::seats,-2.6f,11.1f,2.2f,.5f);
        }
    }
    if (p.z>7.f && p.booth.at<.9f && p.booth.goal<=0) target(Event::boothOpen,2.05f,6.7f,2.f,.9f);
    auto item=[&](const Scene& room,const Point& point)->const props::Thing*{
        std::string key=(&room==&theatre.halls[0]?"lobby/":"upstairs/")+std::string(point.name);
        for(auto& t:props::all)if(key==t.key)return &t;
        return nullptr;
    };
    for (const auto& r:theatre.halls) for (const auto& point:r.uses) {
        if (std::abs(point.z-w.z)>1.75f) continue;
        if (!std::strcmp(point.name,"booth.phone")) {
            if (p.dark && !p.picked) target(Event::phone,point.x,point.y,2.1f,.85f);
        } else if(auto t=item(r,point)){
            const auto before=best;
            if(!std::strcmp(point.name,"jamb")){
                target(Event::jamb,point.x,point.y,2.05f,.8f);
            }else if(!std::strncmp(point.name,"fire.",5)){
                target(!std::strcmp(point.name,"fire.front")?Event::fire:Event::paper,
                       point.x,point.y,std::max(1.8f,point.reach),.8f);
            }else if(p.entered){
                float x=point.x-w.x,y=point.y-w.y,z=point.z-w.z;
                float dist=std::sqrt(x*x+y*y+z*z);
                float aim=((x*std::sin(w.yaw)+y*std::cos(w.yaw))*std::cos(w.pitch)+z*std::sin(w.pitch))/std::max(.01f,dist);
                float score=(aim-.82f)*3.2f+.32f-.23f*dist/point.reach;
                if(aim>.82f && score>best && dist<point.reach+.38f){
                    best=score;p.offer=Event::examine;
                }
            }
            if(best>before){p.item=t;p.target=point;}
        }
    }
}

#include "door_hand.inl"
float shaken(const Door& d){return hand.leaf==&d?hand.shake:0;}

// Once a step: every leaf goes on its way. Whoever stands in it is moved aside, and
// where there is no room for that the leaf waits. World.swing.
unsigned shuts=0;   // which of them have just fallen to
void hinges(float dt,bool someone){
    auto& p=player;
    int k=0;
    for(Hinge* h:{&p.front,&p.stair,&p.booth}){
        const unsigned bit=1u<<k;
        const bool held=p.drag && &hinge(*p.drag)==h;
        ++k;
        if(held)continue;
        const float was=h->at;
        if(!h->move(dt))continue;
        if(someone){
            float x=p.x,y=p.y;
            doorPush(x,y,p.z);
            if(std::hypot(x-p.x,y-p.y)>.001f && !settle(0,0)){h->at=was;h->speed=0;continue;}
        }
        if(h->at==0){h->goal=-1;shuts|=bit;}
    }
}
Event fell(){
    for(int k=0;k<3;k++)if(shuts&1u<<k){shuts&=~(1u<<k);return k==0?Event::frontShut:k==1?Event::stairShut:Event::boothShut;}
    return Event::none;
}

} // namespace

bool load(sg_pixel_format hdr,int samples,bool mobile) {
    if (theatre.ready) return true;
    if (!readMaps() || !readScene(theatre.halls[0],"room_lobby.bin") ||
        !readScene(theatre.halls[1],"room_upstairs.bin") || !doorstep(theatre.halls[0]) || !makePipelines(hdr,samples) ||
        !theatre.lamp.create(mobile)) {
        std::fprintf(stderr,"Marlow interior load failed. Check room assets and GPU configuration.\n");
        release();
        return false;
    }
    theatre.ready=true;
    return true;
}

void release() {
    laptop_.close();
    theatre.lamp.clear();
    if (theatre.opaque.id) sg_destroy_pipeline(theatre.opaque);
    if (theatre.glass.id) sg_destroy_pipeline(theatre.glass);
    if (theatre.cut.id) sg_destroy_pipeline(theatre.cut);
    if (theatre.cutShader.id) sg_destroy_shader(theatre.cutShader);
    if (theatre.shader.id) sg_destroy_shader(theatre.shader);
    for (auto p:theatre.haze) if (p.id) sg_destroy_pipeline(p);
    for (auto q:theatre.hazeShader) if (q.id) sg_destroy_shader(q);
    if (theatre.tile.id) sg_destroy_sampler(theatre.tile);
    if (theatre.clamp.id) sg_destroy_sampler(theatre.clamp);
    for (auto& m:theatre.maps) {
        if (m.view.id) sg_destroy_view(m.view);
        if (m.image.id) sg_destroy_image(m.image);
    }
    for (auto& r:theatre.halls) {
        if (r.vertices.id) sg_destroy_buffer(r.vertices);
        if (r.indices.id) sg_destroy_buffer(r.indices);
    }
    theatre={};
    player={};
}

void prepare(const Walk& w,float time,float aspect) {
    auto& lamp=theatre.lamp;
    float power=0;
    const auto cam=lampCamera(camera(w,time,aspect),&power);
    lamp.valid=theatre.ready && active() && power>.001f;
    if (!lamp.valid) return;
    sg_pass pass{};
    pass.attachments.colors[0]=lamp.target;
    pass.attachments.depth_stencil=lamp.z;
    pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;
    pass.action.colors[0].clear_value={1,1,1,1};
    pass.action.depth.load_action=SG_LOADACTION_CLEAR;
    pass.action.depth.clear_value=1;
    pass.action.depth.store_action=SG_STOREACTION_DONTCARE;
    sg_begin_pass(pass);
    sg_apply_pipeline(lamp.pipe);
    if (w.z<4.6f) cast(theatre.halls[0],cam);
    if (w.z>2.5f || player.stair.at>0 || (w.x>3.5f && w.y>3)) cast(theatre.halls[1],cam);
    sg_end_pass();
}

void mirror(const Walk& w,float time,float aspect,float plane) {
    if (!theatre.ready || w.z>=4.6f) return;
    theatre.plane=plane;
    auto c=camera(w,time,aspect);
    const auto lamp=lampCamera(c);
    // Reflect the camera only. The flashlight and door hinges remain on
    // their physical side of the floor, sharing this frame's shadow map.
    c.roomEye[2]=2.f*plane-w.z;
    c.roomRight[2]*=-1; c.roomForward[2]*=-1; c.roomUp[2]*=-1;
    for (bool glass:{false,true}) {
        drawHall(theatre.halls[0],false,glass,c,lamp,true,{});
    }
}

void draw(const Walk& w,float time,float aspect,sg_view reflection,const Sight* other,int height) {
    if (!theatre.ready) return;
    auto c=camera(w,time,aspect);
    if(other){
        std::copy_n(other->eye,4,c.roomEye);std::copy_n(other->right,4,c.roomRight);
        std::copy_n(other->front,4,c.roomForward);std::copy_n(other->up,3,c.roomUp);
    }
    const auto lamp=lampCamera(c);
    bool lobby=w.z<4.6f || !active();
    bool stair=active() && (w.z>2.5f || player.stair.at>0 || (w.x>3.5f && w.y>3));
    for (bool glass:{false,true}) {
        if (lobby) drawHall(theatre.halls[0],false,glass,c,lamp,false,reflection);
        if (stair) drawHall(theatre.halls[1],true,glass,c,lamp,false,{});
    }
    if (height && inside()) drawHaze(c,lamp,w.yaw,float(height));
}

void begin(Walk& w,Spawn where) {
    if (!theatre.ready) return;
    const Doors was=player;
    end();
    auto& p=player;
    p.playing=true;
    p.lampYaw=w.yaw;p.lampPitch=w.pitch;
    bool high=where==Spawn::landing || where==Spawn::booth;
    p.z=high?7.6f:.16f;
    p.entered=where!=Spawn::approach;
    if(p.entered){
        p.freed=p.tried=true;p.dark=high;p.stands=where==Spawn::booth;
        p.front.at=1;
        p.stair.at=high || where==Spawn::stairs?1.f:0.f;
        p.booth.at=p.stands?1.f:high?.55f:0.f;
    }else static_cast<Doors&>(p)=was;
    if (where!=Spawn::approach) {
        w.clearInput();
        w.roll=0; w.pitch=-.03f;
        switch (where) {
            case Spawn::entrance: w.x=0; w.y=1.5f; w.yaw=0; break;
            case Spawn::stairs: w.x=6.5f; w.y=6.6f; w.yaw=.18f; w.pitch=.2f; break;
            case Spawn::landing: w.x=5.85f; w.y=6.78f; w.yaw=-1.6f; w.pitch=-.14f; break;
            case Spawn::booth: w.x=1.35f; w.y=6.75f; w.yaw=-.41f; w.pitch=-.065f; break;
            default: break;
        }
    }
    p.x=w.x; p.y=w.y;
    p.going=std::min(walking,std::hypot(w.paceX,w.paceY)); // somebody who walks in keeps walking
    p.level=w.z;
    if(where!=Spawn::approach){w.z=p.level=p.z+eyeHeight;w.fov=wide();}
    film_.tend(!inside()?0:upstairs()?2:1,9);
    findOffer(w);
}
void end() {
    hand={};around_={};given=Event::none;body::door.clip=body::DoorWork::none;
    player={}; theatre.lamp.valid=false;
}
void leave() {
    const Doors was=player;
    end();
    static_cast<Doors&>(player)=was;
}
Event settleDoors(float dt) {
    if(active())return Event::none;
    film_.tend(0,dt);
    hinges(std::clamp(dt,0.f,.1f),false);
    return fell();
}
void shut() { player.front={}; }
void boothStands(bool on) {
    if(on && !player.stands)player.booth={1};
    player.stands=on;
}
float frontOpening() { return player.front.at; }
float zoom() { return player.lens; }
void picture(float aspect,bool still) { tall=aspect<1; steady=still; }
bool active() { return player.playing; }
bool inside() { return active() && player.entered; }
bool upstairs() { return inside() && (player.z>.6f || (player.y>6.07f && player.x>5.46f)); }
float height() { return player.z; }

Event tick(Walk& w,float dt,const Controls& input,bool torch,bool dark,bool picked,float glow,float swing,float power) {
    if (!active()) return Event::none;
    auto& p=player;
    dt=std::clamp(dt,0.f,.1f);
    if(dark && !p.dark)p.booth={.55f};      // it stands ajar, and what light there is comes out of it
    p.dark=dark; p.picked=picked;
    if(p.drag){auto& d=hinge(*p.drag);d.speed+=(p.dragged/std::max(dt,.004f)-d.speed)*.35f;}
    p.dragged=0;
    p.glow=dark && !picked?std::clamp(glow,0.f,1.f):0;
    p.swing=swing; p.power=power;
    p.lamp+=((torch?1.f:0.f)-p.lamp)*std::min(1.f,dt*24);
    float right=input.right, forward=input.forward;
    if (!right && !forward) { right=w.rightAxis(); forward=w.forwardAxis(); }
    if(p.liftedNode){
        right=forward=0;
        auto c=camera(w,0,1);
        for(int j=0;j<3;j++)p.to[j]=c.roomEye[j]+c.roomForward[j]*std::max(.34f,p.size*1.5f)-.02f*c.roomUp[j];
        p.amount=std::clamp(p.amount+dt*(p.lowering?-3.f:3.f),0.f,1.f);
        if(p.lowering && p.amount<=0)p.liftedNode=0;
    }
    // Nobody runs in here, however far the stick goes. The pace comes and goes; the way is the stick's at once.
    const float length=std::hypot(right,forward),l=std::min(1.f,length);
    p.going+=((l<.08f?0:l*walking)-p.going)*std::min(1.f,dt*8);
    const bool goes=p.going>.02f && l>.02f;
    w.fast=false;
    float c=std::cos(w.yaw),s=std::sin(w.yaw);
    const float speed=goes?p.going/length:0;
    float vx=(right*c+forward*s)*speed,vy=(forward*c-right*s)*speed;
    hand.step(dt);
    // On the way round a door that stands open, as long as they still want to go through.
    auto& r=around_;
    const V3 way=goes?space::unit(V3{vx,vy,0}):V3{};
    const float asked=std::hypot(vx,vy)*dt;
    r.tired-=dt;
    if(!goes)r.on=false,r.held=0;
    const bool rounding=r.on && space::dot(way,r.way.through)>.2f;
    if(!rounding)r.on=false;
    const float fromX=p.x,fromY=p.y;
    float meantX=0,meantY=0;
    int steps=std::max(1,int(std::ceil(dt*120)));
    float h=dt/steps;
    for (int i=0;i<steps;++i) {
        hinges(h,true);
        float toX=vx,toY=vy;
        if(rounding){
            auto& way=r.way.points;
            while(!way.empty() && std::hypot(way[0].x-p.x,way[0].y-p.y)<.09f)way.erase(way.begin());
            if(!way.empty()){
                const float x=way[0].x-p.x,y=way[0].y-p.y,n=std::hypot(x,y),v=std::min(std::hypot(vx,vy),n/h);
                w.paceX=toX=x/n*v;w.paceY=toY=y/n*v;
            }else r.on=false;
        }
        w.paceX=toX; w.paceY=toY;
        float dx=w.paceX*h,dy=w.paceY*h;
        meantX+=dx;meantY+=dy;
        const float wasX=p.x,wasY=p.y;
        if (!settle(dx,dy) && dx && dy && !settle(dx,0)) settle(0,dy);
        const float gone=std::hypot(p.x-wasX,p.y-wasY);
        p.bob+=(std::min(1.f,gone/h/1.4f)-p.bob)*std::min(1.f,h*6); // and comes to rest as fast
        p.stride+=gone;
        if(p.stride>.66f){
            p.stride-=.66f;
            p.foot=!p.foot;
            if(p.bob>.4f)feel(.12f);
        }
        p.level+=(p.z+eyeHeight-p.level)*(1-std::exp(-14*h));
        w.fov+=(wide()-w.fov)*(1-std::exp(-5*h));
    }
    if(goes){
        const float x=p.x-fromX,y=p.y-fromY;
        if(rounding){
            r.held=std::hypot(x,y)<asked*.3f?r.held+dt:0;
            if(r.held>.25f){r.on=false;r.held=0;r.tired=.2f;}
        }else{
            r.held=std::hypot(x-meantX,y-meantY)>std::hypot(meantX,meantY)*.4f?r.held+dt:0; // stopped, or put off to one side
            if(r.held>.08f && r.tired<=0){
                r.on=around({p.x,p.y,p.z},way,r.held>.25f,r.way);
                r.tired=.1f;
                if(r.on)r.held=0;
            }
        }
    }
    if(p.gaze.on){
        const float moved=std::hypot(std::remainder(w.yaw-p.lastYaw,6.2831853f),w.pitch-p.lastPitch);
        if(moved>.004f)p.gaze.on=false;
        else{
            const float k=std::min(1.f,dt*3.2f/std::max(.3f,p.gaze.left))*1.4f;
            w.yaw+=std::remainder(p.gaze.yaw-w.yaw,6.2831853f)*k;w.pitch+=(p.gaze.pitch-w.pitch)*k;
            p.gaze.left-=dt;
            p.gaze.on=p.gaze.left>=-.6f;
        }
    }
    p.flash=std::max(0.f,p.flash-dt);
    p.clock+=dt;
    // The step and the breath, as Game.shot has them, and as it is outside.
    const float t=(p.stride/.66f+(p.foot?1:0))*space::pi,sway=steady?0:p.bob,side=std::sin(t)*.018f*sway;
    w.x=p.x+std::cos(w.yaw)*side;w.y=p.y-std::sin(w.yaw)*side;
    w.z=p.level-std::abs(std::cos(t))*.03f*sway+(steady?0:std::sin(p.clock*1.25f)*.0035f);
    w.roll+=(std::sin(t)*.0035f*sway-w.roll)*(1-std::exp(-12*dt));
    p.pace=std::min(1.f,std::hypot(w.paceX,w.paceY)/walking);
    float follow=std::min(1.f,dt*9);
    p.lampYaw+=std::remainder(w.yaw-p.lampYaw,6.2831853f)*follow;
    p.lampPitch+=(w.pitch-p.lampPitch)*follow;
    p.ear+=((p.phone?1.f:0.f)-p.ear)*std::min(1.f,dt*5);
    float mains=p.house>0 || p.flash>0?1.f:0.f;
    p.mains=p.mains<0?mains:p.mains+std::clamp(mains-p.mains,-.8f*dt,.8f*dt);
    p.projector=p.projector<0?p.house:p.projector+std::clamp(p.house-p.projector,-.8f*dt,.8f*dt);
    film_.tend(!inside()?0:upstairs()?2:1,dt);
    if(p.hold>0){
        const auto& t=p.target;
        float yaw=std::atan2(t.x-w.x,t.y-w.y);
        float pitch=std::atan2(t.z-w.z,std::hypot(t.x-w.x,t.y-w.y));
        float dy=std::remainder(yaw-w.yaw,6.2831853f),dp=pitch-w.pitch;
        p.hold-=dt;
        const float manual=std::hypot(std::remainder(w.yaw-p.lastYaw,6.2831853f),w.pitch-p.lastPitch);
        if(manual>.045f || length>.05f || (p.align<=0 && std::hypot(dy,dp)>.32f))p.hold=0;
        else if(p.align>0){
            p.align-=dt;
            float blend=1-std::exp(-8*dt);
            w.yaw+=dy*blend;w.pitch+=dp*blend;
        }
    }
    p.lastYaw=w.yaw;p.lastPitch=w.pitch;
    p.lens+=((p.hold>0?p.zoom:p.pinch)-p.lens)*(1-std::exp((p.hold>0?-7:-9)*dt));
    if(p.hold<=0 && !p.liftedNode)findOffer(w);else p.offer=Event::none;
    if (!p.entered && p.y>.92f) {
        p.entered=true;
        return Event::frontOpen;
    }
    if (p.y<-1.4f || (std::abs(p.x)>3.7f && p.y<.45f)) return Event::exit;
    return given!=Event::none?std::exchange(given,Event::none):fell();
}

#include "room_touch.inl"

void laptop(int minute){if(theatre.ready && inside() && !upstairs())laptop_.shows(minute);}
void house(bool on){player.house=film_.lit=on?1.f:0.f;}
void calling(bool on){player.phone=on;}
const float* response(){return film_.now;}
const float* film(){return films[0];}
void torch(const float* eye,float* at,float* way,float* back){
    std::fill_n(at,4,0.f);std::fill_n(way,4,0.f);
    if(back)std::fill_n(back,4,0.f);
    if(!inside())return;
    room_camera_t c{};
    std::copy_n(eye,3,c.roomEye);
    float power=0;
    c=lampCamera(c,&power);
    std::copy_n(c.roomEye,3,at);std::copy_n(c.roomForward,3,way);
    at[3]=power;
    if(back)thrownBack(c,power,back);
}
bool phoneAt(float* top){
    if(!theatre.ready || !upstairs() || player.picked)return false;
    float lo[3]={1e9f,1e9f,1e9f},hi[3]={-1e9f,-1e9f,-1e9f};
    for(const auto& p:theatre.halls[1].parts)if(p.node==255)for(int i=0;i<3;i++){
        lo[i]=std::min(lo[i],p.lo[i]);hi[i]=std::max(hi[i],p.hi[i]);
    }
    if(hi[0]<lo[0])return false;
    top[0]=(lo[0]+hi[0])/2;top[1]=(lo[1]+hi[1])/2;top[2]=hi[2];
    return true;
}
Event focus() { return player.offer; }
bool reading(){
    return player.dark && !player.picked && player.hold>0 && player.item && !std::strcmp(player.item->key,"upstairs/jamb");
}

const char* prompt() {
    switch (focus()) {
        case Event::doorStuck: return "Open front doors";
        case Event::frontLift: return player.freed?"Open front doors":"Lift and push";
        case Event::stairOpen: return "Open stair door";
        case Event::boothOpen: return "Enter projection booth";
        case Event::seats: return "Check stalls";
        case Event::fire: case Event::paper: return "Read fire notice";
        case Event::jamb: return "Inspect marks";
        case Event::phone: return "Pick up phone";
        case Event::examine: return player.item?player.item->label:"Inspect";
        default: return "";
    }
}

const char* examined(){return player.used?player.used->key:"";}
namespace {
// The door is tried: it gives, or it sticks.
Event work(Event e,const Door& d) {
    auto& p=player;
    if(e==Event::refused)return e;
    const bool front=e==Event::doorStuck || e==Event::frontLift;
    if(front && !p.tried){
        p.tried=true;p.offer=Event::frontLift;feel(.7f);
        return Event::doorStuck;
    }
    if(front)e=Event::frontLift;
    auto& h=hinge(d);
    if(!p.drag || !front || !p.freed)feel(p.drag?.9f:.4f);      // by hand it comes free with a jerk
    if(front)p.freed=true;
    if(p.drag)return e;                                 // and goes where the finger goes
    const bool open=e!=Event::doorClose;
    h.goal=open?1.f:0.f;
    if(open && h.speed<.4f)h.speed=.5f;
    return e;
}
}
Event use(const Walk& w) {
    auto& p=player;
    if(p.liftedNode){p.lowering=true;return Event::none;}
    Event e=p.offer;
    const Door* leaf=std::exchange(p.leaf,nullptr);
    const bool tapped=leaf;
    if(e==Event::doorStuck || e==Event::frontLift || e==Event::stairOpen || e==Event::boothOpen){
        if(!leaf)for(auto& r:theatre.halls)for(auto& d:r.doors)
            if(e==Event::stairOpen?d.is("stair"):e==Event::boothOpen?d.is("booth"):d.is(w.x<0?"front1.l":"front1.r"))leaf=&d;
        p.offer=Event::none;p.used=nullptr;
        if(!leaf)return Event::none;
        if(tapped && !p.drag && hinge(*leaf).at>=.5f)e=Event::doorClose;    // one that stands open is pulled to
        if(!p.drag && hand.take(w,*leaf,e,false,false))return Event::none;
        return work(e,*leaf);
    }
    // The story has an answer for the doors that stay shut, and the hand tries them all the same.
    if(leaf && amount(*leaf)==0)hand.take(w,*leaf,!std::strncmp(leaf->name,"front",5)?Event::refused:Event::none,false,true);
    if(e!=Event::none)feel(e==Event::phone?.25f:.4f);
    p.used=nullptr;
    if(e==Event::examine || e==Event::fire || e==Event::paper || e==Event::jamb){
        if((p.used=p.item)){
            U node=!std::strcmp(p.item->key,"upstairs/loupe")?254:!std::strcmp(p.item->key,"upstairs/recorder")?253:0;
            if(node){
                float lo[3]={1e6f,1e6f,1e6f},hi[3]={-1e6f,-1e6f,-1e6f};
                for(auto& part:theatre.halls[1].parts)if(part.node==node){
                    for(int i=0;i<3;i++){lo[i]=std::min(lo[i],part.lo[i]);hi[i]=std::max(hi[i],part.hi[i]);}
                }
                if(lo[0]<hi[0]){
                    p.size=std::hypot(hi[0]-lo[0],hi[1]-lo[1],hi[2]-lo[2]);
                    for(int i=0;i<3;i++){p.center[i]=(lo[i]+hi[i])*.5f;p.turn[i]=0;}
                    p.turn[3]=1;p.amount=0;p.lowering=false;p.liftedNode=node;p.hold=0;
                }
            }
            if(!p.liftedNode && p.item->zoom>0){
                p.hold=p.item->hold;p.align=.62f;p.zoom=p.item->zoom;
                if(e==Event::jamb)p.target.z=8.96f;
            }
            if(!std::strcmp(p.item->key,"upstairs/switchboard") ||
               !std::strcmp(p.item->key,"lobby/booth.button"))p.flash=.75f;
        }
    }
    p.offer=Event::none;
    return e;
}

} // namespace rooms
