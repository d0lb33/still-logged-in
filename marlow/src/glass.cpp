#include "glass.hpp"
#include "glass_water.hpp"
#include "drive.hpp"
#include "vehicles.hpp"
#include "glass.glsl.h"
#include <stdexcept>

namespace glass {
namespace {
using namespace water;
constexpr int maxMarks=15000;
struct Mark {
    P start,end;
    float shape[4],details[4];
};
static_assert(sizeof(Mark)==48);
struct State {
    std::array<Pane,4> panes;
    std::vector<Mark> marks;
    sg_image image{};
    sg_view atlas{},target{};
    sg_shader shader{};
    sg_pipeline pipeline{};
    sg_buffer instances{};
    V velocity{},push{};
    float previous=-1,painted=-1;
    int width=0;
    bool mobile=false,near=false;
} g;

void drawPane(const Pane& pane,float clock){
    auto& m=g.marks;
    auto o=pane.origin;
    for(const auto& t:pane.trails)
        m.push_back({o+t.from,o+t.to,{t.width,smooth(0,.48f,t.life),0,0},{0,0,0,1}});
    for(const auto& w:pane.wipes){
        auto a=o+w.now.heel,b=o+w.now.tip;
        m.push_back({o+w.then.heel,o+w.then.tip,{a.x,a.y,b.x,b.y},{w.age,w.worn1,w.worn2,3}});
    }
    for(const auto& d:pane.rain){
        float r=d.r;
        if(d.age<.23f)r*=1+.5f*std::exp(-24*d.age)*std::cos(55*d.age);
        float v=d.go.length();
        P way=v>1?d.go*(1.f/v):P{1.1f*(d.seed-.5f),-1};
        if(v<=1)way=way*(1.f/way.length());
        m.push_back({o+d.at,way,{r,d.tail,d.seed,smooth(.38f,1.9f,r)},{0,0,0,0}});
    }
    if(!pane.front)return;
    for(const auto& b:pane.blades){
        P stride=(b.line.tip-b.line.heel)*(1.f/Blade::count);
        float dx=stride.length(),prev=0;
        for(int i=0;i<=Blade::count;++i) {
            float wide=i==Blade::count?0:Blade::width(b.water[i],dx);
            wide*=.94f+.15f*std::sin(i*1.03f+clock*6)+.08f*std::sin(i*2.8f-clock*9);
            if(i>0 && (prev>.5f || wide>.5f)){
                P edge=o+b.line.heel+stride*float(i);
                m.push_back({edge-stride,edge,{prev,wide,b.side,0},{0,0,0,2}});
            }
            prev=wide;
        }
    }
}

void simulate(const Drive& drive,const vehicles::Car& c,float dt,float rain,V wind) {
    const auto& car=drive.car;
    const V v{car.vx,car.vy,car.vz};
    if(dt>0 && g.near){
        auto accel=[&](float dv){return std::clamp(dv/dt,-14.f,14.f);};
        V d=v-g.velocity,a{accel(d.x),accel(d.y),accel(d.z)};
        g.push=g.push+(a-g.push)*sat(dt*7);
    }else g.push={};
    g.velocity=v;
    // In the model frame x faces the driver door and -y the bonnet.
    float sn=std::sin(c.yaw),cs=std::cos(c.yaw);
    auto local=[&](V a)->V {
        float x=-cs*a.x+sn*a.y,y=-sn*a.x-cs*a.y;
        return {x+c.roll*a.z,y-c.pitch*a.z,a.z-c.roll*x+c.pitch*y};
    };
    // Match the varying street gust. Wind and inertia project differently
    // onto the raked windshield and the near-vertical side windows.
    V pull=local(V{0,0,-9.81f}-g.push),air=local(wind-v);
    V fall=local({0,0,-7})+air;
    for(auto& p:g.panes){
        float hits=std::max(.04f,-fall.dot(p.n)/5.2f)*rain;
        float lee=air.dot(p.n)>.2f*std::abs(c.speed)?.12f:(p.front?1.3f:.75f);
        p.owed+=dt;
        // Full cadence on the windshield. Side and rear panes can skip frames.
        if(!p.front && p.owed<(g.mobile?.050f:.032f))continue;
        float due=p.owed;
        p.owed=0;
        int steps=std::max(1,int(std::ceil(due*30-.0001f)));
        for(int i=0;i<steps;++i)p.step(due/steps,p.project(pull),p.project(air)*lee,hits);
        if(p.front)p.wipe(due,c.wiper,hits);
    }
}
}

void load(bool mobile){
    g.mobile=mobile;
    g.width=mobile?1600:2400;
    g.marks.reserve(maxMarks);
    for(int i=0;i<4;++i) {
        auto& p=g.panes[i];
        p.init(i,mobile);
        // Build wet initial conditions at coarse intervals, before the car
        // is visible. Each frame after that advances only the elapsed time.
        for(int j=0;j<60;++j)p.step(.1f,p.project({0,0,-9.81f}),{},.8f);
    }
    sg_image_desc im{};
    im.width=g.width; im.height=1152*g.width/3200;
    im.pixel_format=SG_PIXELFORMAT_RGBA8;
    im.sample_count=1;im.usage.color_attachment=true;im.label="Halden glass";
    g.image=sg_make_image(im);
    sg_view_desc v{};v.texture.image=g.image;
    g.atlas=sg_make_view(v);
    v={};v.color_attachment.image=g.image;
    g.target=sg_make_view(v);
    sg_buffer_desc buffer{};
    buffer.size=maxMarks*sizeof(Mark);buffer.usage.write_transient=true;
    buffer.label="Glass splats";g.instances=sg_make_buffer(buffer);
    sg_pipeline_desc p{};
    p.shader=g.shader=sg_make_shader(glass_ink_shader_desc(sg_query_backend()));
    p.colors[0].pixel_format=SG_PIXELFORMAT_RGBA8;
    p.sample_count=1;p.depth.pixel_format=SG_PIXELFORMAT_NONE;
    auto& blend=p.colors[0].blend;
    blend.enabled=true;blend.src_factor_rgb=blend.src_factor_alpha=SG_BLENDFACTOR_ONE;
    blend.dst_factor_rgb=blend.dst_factor_alpha=SG_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
    p.primitive_type=SG_PRIMITIVETYPE_TRIANGLE_STRIP;
    p.layout.buffers[0].stride=sizeof(Mark);
    p.layout.buffers[0].step_func=SG_VERTEXSTEP_PER_INSTANCE;
    for(int i=0;i<3;++i)p.layout.attrs[i].format=SG_VERTEXFORMAT_FLOAT4;
    p.label="Water on glass";g.pipeline=sg_make_pipeline(p);
    if(sg_query_pipeline_state(g.pipeline)!=SG_RESOURCESTATE_VALID ||
       sg_query_buffer_state(g.instances)!=SG_RESOURCESTATE_VALID ||
       sg_query_view_state(g.target)!=SG_RESOURCESTATE_VALID ||
       sg_query_view_state(g.atlas)!=SG_RESOURCESTATE_VALID)
        throw std::runtime_error("Could not create wet glass pass");
}
void update(const Drive& drive,const vehicles::Car& car,float time,float rain,float windX,float windY) {
    const float dt=g.previous<0?1.f/60:std::clamp(time-g.previous,0.f,.1f);
    g.previous=time;
    const float distance=std::hypot(drive.camera.x-car.x,drive.camera.y-car.y);
    bool near=distance<22;
    if(near && dt>0)simulate(drive,car,dt,std::clamp(rain,0.f,1.f),{windX,windY,0});
    bool skip=!near || (car.view!=1 && distance>3 && time-g.painted<(g.mobile?.065f:.033f));
    if(g.painted>=0 && time>=g.painted && g.near==near && skip)return;
    g.near=near;
    g.painted=time;
    g.marks.clear();
    for(const auto& p:g.panes)drawPane(p,time);
    sg_write_buffer_desc write{};
    write.dst.buffer=g.instances;
    write.src.data={g.marks.data(),std::min(g.marks.size(),std::size_t(maxMarks))*sizeof(Mark)};
    if(write.src.data.size)sg_write_buffer_transient(write);
    sg_pass pass{};
    pass.attachments.colors[0]=g.target;
    pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;
    pass.action.colors[0].clear_value={0,0,0,0};
    sg_begin_pass(pass);
    if(write.src.data.size){
        sg_apply_pipeline(g.pipeline);
        sg_bindings b{};b.vertex_buffers[0]=g.instances;
        sg_apply_bindings(b);
        glass_transform_t tx{{2.f/3200,2.f/1152,sg_query_features().origin_top_left?-1.f:1.f,3200.f/g.width}};
        sg_range range{&tx,sizeof tx};
        sg_apply_uniforms(UB_glass_transform,range);
        sg_draw(0,4,int(write.src.data.size/sizeof(Mark)));
    }
    sg_end_pass();
}
sg_view waterSheet(){return g.atlas;}
void blade(int k,float* out){
    auto& l=g.panes[0].blades[k].line;
    out[0]=l.heel.x;out[1]=l.heel.y;out[2]=l.tip.x;out[3]=l.tip.y;
}
void release(){
    sg_destroy_pipeline(g.pipeline);sg_destroy_shader(g.shader);
    sg_destroy_buffer(g.instances);
    sg_destroy_view(g.atlas);sg_destroy_view(g.target);sg_destroy_image(g.image);
    g=State{};
}
} // namespace glass
