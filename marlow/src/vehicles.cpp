#include "vehicles.hpp"
#include "drive.hpp"
#include "assets.hpp"
#include "vehicles.glsl.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <vector>

namespace vehicles {
namespace {
constexpr float pi=3.14159265359f;
struct Vec {
    float x,y,z;
    Vec operator+(Vec r) const {return {x+r.x,y+r.y,z+r.z};}
    Vec operator-(Vec r) const {return {x-r.x,y-r.y,z-r.z};}
    Vec operator*(float s) const {return {x*s,y*s,z*s};}
    float dot(Vec b) const {return x*b.x+y*b.y+z*b.z;}
    float dot(const float* b) const {return x*b[0]+y*b[1]+z*b[2];}
};
struct Frame {
    Vec x{1,0,0},y{0,1,0},z{0,0,1},p{};
    Vec apply(Vec v) const {return x*v.x+y*v.y+z*v.z;}
    Frame operator*(Frame b) const {return {apply(b.x),apply(b.y),apply(b.z),apply(b.p)+p};}
};
struct Pivot {Vec p,a;};
Frame rotate(Pivot axis,float theta){
    const auto [x,y,z]=axis.a;
    float c=std::cos(theta),s=std::sin(theta),t=1-c;
    Frame r{{x*x*t+c,x*y*t+z*s,x*z*t-y*s},
            {x*y*t-z*s,y*y*t+c,y*z*t+x*s},
            {x*z*t+y*s,y*z*t-x*s,z*z*t+c}};
    r.p=axis.p-r.apply(axis.p);
    return r;
}
Frame worldFrame(const Car& c) {
    // In the baked models +X is the driver's side, -Y is forward.
    Frame f=rotate({{},{0,0,1}},pi-c.yaw)*rotate({{},{1,0,0}},-c.pitch)*rotate({{},{0,1,0}},-c.roll);
    f.p={c.x,c.y,c.z};
    return f;
}
struct Model {
    char name[16];
    std::uint32_t start, glass, end;
    Pivot joints[14];
};
struct Point {float x,y,z,w;};
static_assert(sizeof(Model)==364 && sizeof(Point)==16);
struct Instance {
    const Model* model;
    const Car* car;
    float distance;
    Frame frame;
    car_transform_t pose;
    car_light_t light;
};

void check(bool condition, const char* error) {
    if(!condition) throw std::runtime_error(error);
}
using Bytes=std::vector<unsigned char>;
struct Reader {
    Bytes bytes;
    std::size_t at=0;
    const unsigned char* take(std::size_t n){
        check(at<=bytes.size() && n<=bytes.size()-at,"Truncated vehicle data");
        const auto* p=bytes.data()+at;
        at+=n;
        return p;
    }
    std::uint32_t number(){
        std::uint32_t value=0;
        std::memcpy(&value,take(4),4);
        return value;
    }
    template<class T> void entries(std::vector<T>& result,std::size_t n){
        result.resize(n);
        std::memcpy(result.data(),take(n*sizeof(T)),n*sizeof(T));
    }
};

struct Map {
    sg_image image{};
    sg_view view{};
    void load(const char* path,bool array){
        Reader reader{readAsset(path)};
        auto w=reader.number(),h=reader.number(),levels=reader.number(),layers=array?reader.number():1;
        check(w>0 && w<=2048 && h>0 && h<=2048 && levels>0 && levels<=12 && layers>0 && layers<=256,path);
        std::size_t n=0;
        for(unsigned i=0;i<levels;i++) n+=std::size_t(4)*std::max(w>>i,1u)*std::max(h>>i,1u)*layers;
        check(n==reader.bytes.size()-reader.at,path);
        sg_image_desc img{};
        img.type=array?SG_IMAGETYPE_ARRAY:SG_IMAGETYPE_2D;
        img.width=int(w); img.height=int(h); img.num_mipmaps=int(levels); img.num_slices=int(layers);
        img.pixel_format=SG_PIXELFORMAT_RGBA8; img.label=path;
        img.data={reader.take(n),n};
        image=sg_make_image(img);
        sg_view_desc v{};
        v.texture.image=image;
        view=sg_make_view(v);
        check(sg_query_view_state(view)==SG_RESOURCESTATE_VALID,path);
    }
};
struct State {
    sg_pipeline pipelines[3]{};
    sg_shader shaders[3]{};
    sg_buffer vertices{},indices{};
    sg_sampler wrap{};
    Map maps[5];
    sg_view history{};
    Vec lastEye{}, lastForward{};
    float historyTime=-1;
    std::vector<Model> models;
    std::vector<Point> lamps,probes;
    std::vector<Instance> visible;
    float lastTime=-1,stroke=0,strokeDuration=.58f,pause=0;
    float doorTime=-1;
    bool seated=false;
} s;

void geometry(){
    Reader file{readAsset("vehicles.bin")};
    check(std::memcmp(file.take(4),"CAR1",4)==0,"Incorrect vehicle geometry version");
    auto nm=file.number(),nl=file.number(),np=file.number(),nv=file.number(),ni=file.number();
    check(nm>0 && nm<128 && nl>=4 && nl<8192 && np>=2 && np<=256 &&
          nv>0 && nv<2000000 && ni>0 && ni<6000000,"Vehicle count out of bounds");
    file.entries(s.models,nm); file.entries(s.lamps,nl); file.entries(s.probes,np);
    for(const auto& m:s.models) {
        check(m.name[15]==0 && m.start<m.glass && m.glass<=m.end && m.end<=ni,"Invalid vehicle mesh");
    }
    sg_buffer_desc b{};
    b.data={file.take(nv*40),nv*40}; b.label="Vehicle vertices";
    s.vertices=sg_make_buffer(b);
    b.usage.index_buffer=true;
    b.data={file.take(ni*4),ni*4}; b.label="Vehicle triangles";
    s.indices=sg_make_buffer(b);
    check(file.at==file.bytes.size() && sg_query_buffer_state(s.vertices)==SG_RESOURCESTATE_VALID &&
          sg_query_buffer_state(s.indices)==SG_RESOURCESTATE_VALID,"Could not load vehicle geometry");
    std::printf("Vehicles: %u models, %u probes, %u lights\n",nm,np,nl);
}
template<std::size_t N> auto closest(const std::vector<Point>& points,Vec p){
    struct Entry {float d2; Point point;};
    std::array<Entry,N> result{};
    for(auto& e:result) e.d2=1e20f;
    for(auto q:points){
        Vec d=p-Vec{q.x,q.y,q.z};
        float d2=d.dot(d);
        if(d2>=result[N-1].d2) continue;
        size_t i=N-1;
        for(;i>0 && result[i-1].d2>d2;--i) result[i]=result[i-1];
        result[i]={d2,q};
    }
    return result;
}

void put(float* dest,Vec v,float w) {
    dest[0]=v.x; dest[1]=v.y; dest[2]=v.z; dest[3]=w;
}
template<typename T> void bind(int slot,const T& u){
    sg_range data{&u,sizeof u};
    sg_apply_uniforms(slot,data);
}
void articulate(Instance& e){
    auto& c=*e.car;
    float angles[14]={0,0,0,0,0,-15*c.steer,
        -1.5f*pi*std::min(1.f,std::abs(c.speed)*2.237f/120),
        -1.5f*pi*std::min(1.f,c.rpm/7000),-c.wiper*pi*.5f,-c.wiper*pi*.5f,
        std::clamp(c.steer*c.speed*.18f,-.36f,.36f)+.026f*std::sin(e.pose.eyeTime[3]*3),
        c.gear==0?0.f:(c.gear>0 && c.gear%2?.155f:-.155f),c.gear==0?0.f:.296f,-c.door*1.08f};
    int num=c.individual || c.model=="halden" ? 14:5;
    for(int i=0;i<num;++i){
        Frame f=e.frame;
        Pivot pivot=e.model->joints[i];
        if(i>0 && i<=4){
            auto tire=c.individual?c.tires[i-1]:Car::Tire{i<3?c.steer:0.f,c.spin,0.f};
            Frame joint=rotate({pivot.p,{0,0,1}},-tire.steer)*rotate(pivot,tire.spin);
            joint.p.z+=tire.travel;
            f=f*joint;
        } else if(i>4) f=f*rotate(pivot,angles[i]);
        auto matrix=e.pose.joints+i*3;
        put(matrix[0],{f.x.x,f.y.x,f.z.x},f.p.x);
        put(matrix[1],{f.x.y,f.y.y,f.z.y},f.p.y);
        put(matrix[2],{f.x.z,f.y.z,f.z.z},f.p.z);
    }
}
void lights(Instance& e,bool mine){
    auto& c=*e.car;
    auto& q=e.light;
    std::copy_n(e.pose.eyeTime,4,q.viewTime);
    if(e.pose.camUp[3]<0) q.viewTime[2]=2*e.pose.plane[0]-q.viewTime[2];
    std::copy_n(c.paint,3,q.colorBrake);
    q.colorBrake[3]=c.brake;
    put(q.weather,{c.wipePhase,mine?1.f:0.f,e.pose.camUp[3]},e.pose.plane[0]);
    put(q.lamp,{c.lights,c.blink,float(c.view)},c.speed);
    Vec roof{c.x,c.y,c.z+1.35f};
    auto probes=closest<2>(s.probes,roof);
    float blend=.5f/(1.f+.055f*(probes[1].d2-probes[0].d2));
    put(q.probes,{probes[0].point.w,probes[1].point.w,blend},0);
    int i=0;
    for(auto v:closest<4>(s.lamps,roof)) std::memcpy(q.bulbs[i++],&v.point,16);
}
void marks(const Instance& e){
    auto& c=*e.car;
    auto& pose=e.pose;
    car_marks_t u{};
    std::copy_n(pose.eyeTime,4,u.markEye);
    std::copy_n(pose.camRight,4,u.markRight);
    std::copy_n(pose.camFront,4,u.markFront);
    std::copy_n(pose.camUp,4,u.markUp);
    const bool bus=c.model=="bus", lorry=c.model=="lorry";
    put(u.origin,e.frame.p+Vec{0,0,.024f},0);
    put(u.side,e.frame.x,bus?1.28f:lorry?1.1f:.89f);
    put(u.ahead,e.frame.y*(-1),bus?5.42f:lorry?3.48f:c.model=="hatch"?1.75f:2.25f);
    put(u.energy,{c.lights,c.brake,0},0);
    bind(UB_car_marks,u);
    bool player=e.light.weather[1]>.5f;
    sg_draw(0,4,c.lights>0 && !player?3:(c.brake+c.lights>0?2:1));
}
} // namespace

Car player(const Drive& d,float time){
    Car c;
    const auto& a=d.car;
    c.x=a.x; c.y=a.y; c.z=a.z; c.yaw=a.yaw; c.pitch=a.pitch; c.roll=a.roll;
    c.speed=a.speed; c.steer=a.steer; c.spin=a.spin;
    c.gear=d.driving?a.gear:0;
    c.rpm=d.driving?a.rpm:0;
    c.lights=(d.driving || std::hypot(d.camera.x-c.x,d.camera.y-c.y)<32)?1:0;
    c.brake=d.driving && a.braking?1:0;
    c.view=d.driving?d.view:0;
    c.individual=true;
    for(int i=0;i<4;i++) c.tires[i]={a.wheels[i].steer,a.wheels[i].turned,a.wheels[i].travel};
    // Advance once per visible frame, never once per mirror. Finish each
    // sweep before changing the interval so acceleration cannot snap a blade.
    const float dt=s.lastTime<0?0:std::clamp(time-s.lastTime,0.f,.1f);
    // The door and its glass, handle and winder share one hinge. Match
    // the half-second door latch sound on the transition to/from driving.
    if(s.lastTime>=0 && d.driving!=s.seated && time>=s.lastTime && time-s.lastTime<.25f)
        s.doorTime=time;
    s.seated=d.driving;
    if(time>=s.doorTime && time<s.doorTime+.47f){
        float t=(time-s.doorTime)/.47f;
        c.door=.68f*std::sin(t*pi);
    }
    s.lastTime=time;
    if(s.stroke>0) {
        s.stroke+=dt/s.strokeDuration;
        if(s.stroke>=2){s.stroke=0;s.pause=0;}
    } else {
        s.pause+=dt;
        float v=std::abs(c.speed);
        if(d.driving && s.pause>(v<3?1.7f:v<19?.12f:0.f)){
            s.strokeDuration=v<19?.58f:.39f;
            s.stroke=.0001f;
        }
    }
    c.wipePhase=s.stroke>0?s.stroke:2+s.pause/s.strokeDuration;
    c.wiper=.5f-.5f*std::cos(s.stroke*pi);
    return c;
}

void halos(const Car& c,float viewerX,float viewerY,float (&out)[2][4]){
    // Lens positions in the original models, mirrored across the car.
    struct Pair {const char* model; Vec head,tail;};
    static constexpr Pair lamps[]={
        {"sedan",  {.505f,-2.11f,.605f}, {.655f,2.12f,.705f}},
        {"halden", {.479f,-2.166f,.678f},{.620f,2.16f,.748f}},
        {"hatch",  {.479f,-1.72f,.582f}, {.590f,1.71f,.658f}},
        {"estate", {.485f,-2.19f,.623f}, {.645f,2.22f,.620f}},
        {"taxi",   {.560f,-2.31f,.682f}, {.693f,2.30f,.733f}},
        {"coupe",  {.400f,-2.09f,.569f}, {.545f,2.10f,.675f}},
        {"pickup", {.586f,-2.37f,.695f}, {.838f,2.40f,.705f}},
        {"van",    {.585f,-2.38f,.700f}, {.851f,2.46f,.770f}},
        {"bus",    {.850f,-5.36f,.689f}, {1.026f,5.37f,.775f}},
        {"lorry",  {.660f,-3.46f,.570f}, {.942f,3.38f,.515f}}
    };
    const Pair* model=&lamps[0]; // The police cruiser uses the sedan's body.
    for(const auto& entry:lamps) if(c.model==entry.model){model=&entry;break;}
    auto frame=worldFrame(c);
    Vec to{viewerX-c.x,viewerY-c.y,0};
    float facing=-frame.y.dot(to);
    bool head=facing>0;
    Vec local=head?model->head:model->tail;
    local.y+=head?-.054f:.054f;
    float glow=head?c.lights:-std::max(c.lights,c.brake);
    if(std::abs(facing)<.18f*std::sqrt(to.dot(to))) glow=0;
    put(out[0],frame.apply(local)+frame.p,glow);
    local.x=-local.x;
    put(out[1],frame.apply(local)+frame.p,glow);
}

void load(sg_pixel_format hdr,int samples){
    geometry();
    s.maps[VIEW_panoramas].load("v-probes.array",true);
    s.maps[VIEW_coach].load("v-halden_sheet.tex",false);
    s.maps[VIEW_cockpit].load("v-halden_more.tex",false);
    s.maps[VIEW_traffic].load("v-traffic_sheet.tex",false);
    s.maps[VIEW_upholstery].load("v-trim.array",true);
    sg_sampler_desc wrap{};
    wrap.mag_filter=wrap.min_filter=wrap.mipmap_filter=SG_FILTER_LINEAR;
    wrap.wrap_u=wrap.wrap_v=SG_WRAP_REPEAT;
    s.wrap=sg_make_sampler(wrap);
    auto backend=sg_query_backend();
    const sg_shader_desc* desc[]={auto_paint_shader_desc(backend),auto_glass_shader_desc(backend),
                                  auto_mark_shader_desc(backend)};
    for(int i=0;i<3;i++){
        sg_pipeline_desc p{};
        p.shader=s.shaders[i]=sg_make_shader(desc[i]);
        check(sg_query_shader_state(p.shader)==SG_RESOURCESTATE_VALID,"Vehicle shader failed");
        p.sample_count=samples;
        p.depth.pixel_format=SG_PIXELFORMAT_DEPTH;
        p.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;
        p.depth.write_enabled=i==0;
        p.colors[0].pixel_format=hdr;
        if(i>0){
            auto& b=p.colors[0].blend;
            b.enabled=true;
            b.src_factor_rgb=SG_BLENDFACTOR_ONE;
            b.dst_factor_rgb=SG_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
        }
        if(i==2) p.primitive_type=SG_PRIMITIVETYPE_TRIANGLE_STRIP;
        else {
            p.index_type=SG_INDEXTYPE_UINT32;
            p.layout.buffers[0].stride=40;
            p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
            p.layout.attrs[1].format=SG_VERTEXFORMAT_BYTE4N;
            p.layout.attrs[2].format=SG_VERTEXFORMAT_FLOAT2;
            p.layout.attrs[3].format=SG_VERTEXFORMAT_HALF4;
            p.layout.attrs[4].format=SG_VERTEXFORMAT_UBYTE4N;
            p.layout.attrs[5].format=SG_VERTEXFORMAT_UBYTE4N;
        }
        s.pipelines[i]=sg_make_pipeline(p);
        check(sg_query_pipeline_state(s.pipelines[i])==SG_RESOURCESTATE_VALID,"Vehicle pipeline failed");
    }
}

void draw(const float* eye,const float* right,const float* front,const float* up,
          const Car& mine,const std::vector<Car>& others,float mirrorZ,sg_view previousScene){
    if(s.models.empty()) return;
    s.visible.clear();
    const bool mirror=up[3]<0;
    // Only sample the previous resolved scene if the same cabin and drawable
    // survived this frame. Resizing, switching cameras or jumping resets it.
    bool history=false;
    if(!mirror){
        Vec at{eye[0],eye[1],eye[2]};
        Vec shift=at-s.lastEye;
        history=mine.view==1 && previousScene.id && s.history.id==previousScene.id &&
            shift.dot(shift)<9.f && s.lastForward.dot(front)>.94f &&
            eye[3]>=s.historyTime && eye[3]-s.historyTime<.125f;
        s.history=mine.view==1?previousScene:sg_view{};
        s.lastEye=at; s.lastForward={front[0],front[1],front[2]}; s.historyTime=eye[3];
    }
    auto include=[&](const Car& c,bool player){
        Vec delta{c.x-eye[0],c.y-eye[1],c.z+1.f-eye[2]};
        float d2=delta.dot(delta);
        float z=delta.dot(front);
        float radius=c.model=="bus"?6.f:c.model=="lorry"?4.f:3.f;
        if(d2>(mirror?110.f*110.f:185.f*185.f) || z < -radius ||
           std::abs(delta.dot(right))*right[3]>z+radius*(1+right[3])) return;
        auto model=std::find_if(s.models.begin(),s.models.end(),[&](const Model& m){return c.model==m.name;});
        if(model==s.models.end()) return;
        auto& item=s.visible.emplace_back();
        item.car=&c; item.model=&*model; item.distance=d2; item.frame=worldFrame(c);
        auto& pose=item.pose;
        std::copy_n(eye,4,pose.eyeTime); std::copy_n(right,4,pose.camRight);
        std::copy_n(front,4,pose.camFront); std::copy_n(up,4,pose.camUp);
        pose.plane[0]=mirrorZ;
        articulate(item);
        lights(item,player);
        if(player && history) item.light.probes[3]=sg_query_features().origin_top_left?-1.f:1.f;
    };
    include(mine,true);
    for(const auto& c:others) include(c,false);
    if(s.visible.empty()) return;
    std::sort(s.visible.begin(),s.visible.end(),[](const auto& a,const auto& b){return a.distance<b.distance;});
    if(!mirror){
        sg_apply_pipeline(s.pipelines[2]);
        for(auto& item:s.visible) if(item.distance<78.f*78.f) marks(item);
    }
    sg_bindings b{};
    b.vertex_buffers[0]=s.vertices;
    b.index_buffer=s.indices;
    b.samplers[SMP_wrapped]=s.wrap;
    for(int i=0;i<5;i++) b.views[i]=s.maps[i].view;
    for(int i=0;i<2;i++) {
        sg_apply_pipeline(s.pipelines[i]);
        if(i==1) {
            for(int j=1;j<5;++j) b.views[j]={};
            b.views[VIEW_lastScene]=history?previousScene:s.maps[VIEW_coach].view;
        }
        sg_apply_bindings(b);
        for(size_t j=0;j<s.visible.size();++j){
            auto& e=s.visible[i==0?j:s.visible.size()-1-j];
            const auto& m=*e.model;
            if(i==1 && (m.glass==m.end || e.distance>95.f*95.f)) continue;
            bind(UB_car_transform,e.pose);
            bind(UB_car_light,e.light);
            sg_draw(i==0?m.start:m.glass,i==0?m.glass-m.start:m.end-m.glass,1);
        }
    }
}

void release(){
    for(auto& map:s.maps){sg_destroy_view(map.view);sg_destroy_image(map.image);}
    sg_destroy_buffer(s.vertices); sg_destroy_buffer(s.indices); sg_destroy_sampler(s.wrap);
    for(auto p:s.pipelines) sg_destroy_pipeline(p);
    for(auto shader:s.shaders) sg_destroy_shader(shader);
    s=State{};
}
}
