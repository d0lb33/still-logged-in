#include "glass.hpp"
#include "glass_water.hpp"
#include "drive.hpp"
#include "vehicles.hpp"
#include "glass.glsl.h"
#include <stdexcept>

namespace glass {
namespace {
using namespace water;
constexpr std::size_t maxMarks=26000;
constexpr int wide=3760,high=1152;
constexpr float tile=512/600.f,border=16;   // the endless pane: texels to a millimetre, and round it
struct Mark {
    P start,end;
    float shape[4],details[4];
};
static_assert(sizeof(Mark)==48);
struct State {
    std::array<Pane,5> panes;
    std::vector<Mark> marks;
    sg_image image{};
    sg_view atlas{},target{};
    // The sheet of fine beads, which is never cleared.
    sg_image fine{};
    sg_view fineSheet{},fineTarget{};
    sg_shader copyShader{};
    sg_pipeline copy{};
    sg_sampler crisp{};
    bool fresh=true;
    // How a film breaks up, and the look again in halves, quarters and so on.
    sg_image pattern{},less{},grime{};
    sg_view patternIn{},lessIn{},lessOut{},grimeIn{};
    sg_sampler linear{};
    int turns=0;                            // of the smallest ones. 0: none is there yet
    sg_shader shrinkShader{};
    sg_pipeline shrink{};
    sg_shader shader{};
    sg_pipeline pipeline{},films{};         // films: the thickest counts, not the sum
    sg_buffer instances{};
    V velocity{},push{};
    float previous=-1,painted=-1;
    int width=0;
    bool mobile=false,near=false;
} g;

// The endless pane is 512 texels wide, as the pattern of its beads is, and what
// hangs over one edge of it comes in again at the other.
void repeat(const Pane& pane,std::size_t first){
    auto& m=g.marks;
    const auto o=pane.origin;
    const auto fit=[&](P p){return o+(p-o)*tile;};
    for(auto i=first,end=m.size();i<end;i++){
        const int kind=int(m[i].details[3]+.5f);
        const P at=m[i].start-o;
        m[i].start=fit(m[i].start);
        if(kind)m[i].end=fit(m[i].end);
        if(kind==7)for(int j=0;j<4;j+=2){
            const P p=fit({m[i].shape[j],m[i].shape[j+1]});
            m[i].shape[j]=p.x;m[i].shape[j+1]=p.y;
        }else m[i].shape[0]*=tile;
        if(kind==7 && m[i].details[1]>1.5f)continue;
        constexpr float reach=40;
        const float x=at.x<reach?512:at.x>600-reach?-512:0,y=at.y<reach?512:at.y>600-reach?-512:0;
        const P off[3]={{x,0},{0,y},{x,y}};
        for(int j=0;j<3;j++){
            if((j!=1 && x==0) || (j!=0 && y==0))continue;
            Mark one=m[i];
            one.start=one.start+off[j];
            if(kind)one.end=one.end+off[j];
            if(kind==7)for(int n=0;n<4;n+=2){one.shape[n]+=off[j].x;one.shape[n+1]+=off[j].y;}
            m.push_back(one);
        }
    }
}
// All panes start as they would be after standing in the rain: beaded over.
// Kinds of mark: 0 drop, 1 film behind a run, 2 heap at the rubber, 3 film behind
// the rubber; on the sheet that stays, 4 spray, 5 a run's path, 6 the rubber's,
// 7 the beads into which film breaks.
void drawFine(Pane& pane){
    auto o=pane.origin;
    auto& m=g.marks;
    const auto first=m.size();
    if(g.fresh){
        // An endless pane has a little more round it, so that its smaller sizes are endless too.
        const float e=pane.wraps?border/tile:0;
        m.push_back({o+P{-e,-e},o+P{pane.size.x+e,-e},{o.x-e,o.y+pane.size.y+e,o.x+pane.size.x+e,o.y+pane.size.y+e},{0,2,0,7}});
    }
    for(const auto& t:pane.fine)m.push_back({o+t.a,o+t.b,{t.r,0,0,0},{0,0,0,t.kind==Fine::run?5.f:4.f}});
    for(const auto& t:pane.trails){
        // Drawn a quarter as wide again: its film is as broad as the drop was.
        P way=t.to-t.from;
        float l=way.length();
        if(l<.01f)continue;
        P side=way.across()*(t.width/l),a=o+t.to-side,b=o+t.to+side;
        m.push_back({o+t.from-side,o+t.from+side,{a.x,a.y,b.x,b.y},{std::max(0.f,.34f-t.loss),.34f-t.was,0,7}});
    }
    for(const auto& w:pane.wipes){
        auto a=o+w.now.heel,b=o+w.now.tip;
        const float k=w.blade*57.f+(w.back?13.f:0);
        if(w.was<0)m.push_back({o+w.then.heel,o+w.then.tip,{a.x,a.y,b.x,b.y},{w.worn1,w.worn2,k,6}});
        else m.push_back({o+w.then.heel,o+w.then.tip,{a.x,a.y,b.x,b.y},{w.loss,w.was,k+1000,7}});
    }
    if(pane.wraps)repeat(pane,first);
}
float roll(float x){
    const float i=std::floor(x),t=x-i;
    const auto h=[](float n){const float s=std::sin(n*12.9898f)*43758.547f;return s-std::floor(s);};
    return h(i)+(h(i+1)-h(i))*t*t*(3-2*t);
}
void drawFilm(const Pane& pane){
    auto& m=g.marks;
    const auto first=m.size();
    auto o=pane.origin;
    for(const auto& t:pane.trails)
        m.push_back({o+t.from,o+t.to,{t.width,std::max(0.f,.34f-t.loss),0,0},{0,0,0,1}});
    for(const auto& w:pane.wipes){
        auto a=o+w.now.heel,b=o+w.now.tip;
        m.push_back({o+w.then.heel,o+w.then.tip,{a.x,a.y,b.x,b.y},{w.loss,w.worn1,w.worn2+1000*(w.blade*2+w.back),3}});
    }
    if(pane.wraps)repeat(pane,first);
}
void drawPane(const Pane& pane,float clock){
    auto& m=g.marks;
    const auto first=m.size();
    auto o=pane.origin;
    for(const auto& d:pane.rain){
        float r=d.r;
        if(d.age<.23f)r*=1+.5f*std::exp(-24*d.age)*std::cos(55*d.age);
        float v=d.go.length(),lean=d.seed*1.3f-.65f;
        P way=v>1?d.go*(1.f/v):P{std::sin(lean),-std::cos(lean)};    // standing drops hang a little
        m.push_back({o+d.at,way,{r,d.tail,d.seed,d.r},{0,0,0,0}});
    }
    if(pane.wraps)repeat(pane,first);
    if(!pane.front)return;
    for(const auto& b:pane.blades){
        // The heap tumbles as it is pushed, and runs out past both ends.
        const P line=b.line.tip-b.line.heel;
        const float length=line.length(),each=length/Blade::count,fast=std::min(std::abs(b.rate),4.f),turn=clock*(1.5f+2*fast);
        const P along=line*(1/length);
        const auto heap=[&](float s){
            const float x=std::clamp(s/length*Blade::count-.5f,0.f,Blade::count-1.f);
            const int i=int(x);
            float k=x-i;k=k*k*(3-2*k);
            const float a=Blade::width(b.water[i],each),z=Blade::width(b.water[std::min(i+1,Blade::count-1)],each);
            return (a+(z-a)*k)*(.70f+.44f*roll(s*.026f+turn*.25f)+.16f*roll(s*.085f-turn*.6f))
                  *smooth(-6,5,s)*(1-smooth(length-3,length+8,s));
        };
        constexpr int pieces=96;
        const float step=(length+18)/pieces;
        float prev=0;
        for(int i=0;i<=pieces;++i){
            const float s=i*step-8,wide=heap(s);
            if(i>0 && (prev>.5f || wide>.5f)){
                const P edge=o+b.line.heel+along*s;
                m.push_back({edge-along*step,edge,{prev,wide,b.side,step},{s-step,clock,fast,2}});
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
    V fall=local({-.7f,-.15f,-7})-local(v);
    for(auto& p:g.panes){
        p.owed+=dt;
        if(p.wraps){
            if(p.owed>1/32.f){p.step(std::min(p.owed,1/15.f),{0,-9.2f},{},.25f*rain);p.owed=0;}
            continue;
        }
        float hits=std::max(.04f,-fall.dot(p.n)/5.2f)*rain;
        float lee=air.dot(p.n)>.2f*std::abs(c.speed)?.12f:(p.front?1.3f:.75f);
        // Full cadence on the windshield. Side and rear panes can skip frames.
        if(!p.front && p.owed<.032f)continue;
        float due=p.owed;
        p.owed=0;
        int steps=std::max(1,int(std::ceil(due*30-.0001f)));
        for(int i=0;i<steps;++i)p.step(due/steps,p.project(pull),p.project(air)*lee,hits);
        if(p.front)p.wipe(due,c.wiper,hits);
    }
}
}

// How a film breaks up: thousands of beads a millimetre across, each with the
// thinness at which it forms. Glass.swift, makePattern().
void loadPattern(){
    constexpr int n=512;
    std::vector<std::uint8_t> px(n*n*4);
    for(int i=0;i<n*n;i++){px[i*4]=px[i*4+1]=128;}
    std::vector<char> taken(n*n);
    Dice r{9001};
    for(int k=0;k<4200;k++){
        const bool big=k<800;
        const float a=r.unit(),s=big?1.5f+1.1f*a:.7f+.75f*a*a,x=r.unit()*n,y=r.unit()*n,t=.06f+.72f*r.unit();
        const int c=int(std::ceil(s+.5f));
        const auto each=[&](auto use){
            for(int j=-c;j<=c;j++)for(int i=-c;i<=c;i++){
                const int u=(int(x)+i+n)%n,v=(int(y)+j+n)%n;
                const float dx=float(int(x)+i)+.5f-x,dy=float(int(y)+j)+.5f-y,l=std::sqrt(dx*dx+dy*dy)/s;
                if(l<1.25f)use(v*n+u,dx/s,dy/s,l);
            }
        };
        bool free=true;
        each([&](int i,float,float,float){free=free && !taken[i];});
        if(!free)continue;
        each([&](int i,float dx,float dy,float l){
            taken[i]=1;
            const float cover=sat((1.25f-l)/.5f);
            const auto slope=[&](float d){return std::uint8_t(std::lround((std::clamp(d*.75f*cover,-1.f,1.f)*.5f+.5f)*255));};
            px[i*4]=slope(dx);px[i*4+1]=slope(dy);
            px[i*4+2]=std::uint8_t(cover*(big?221:161));px[i*4+3]=std::uint8_t(t*255);
        });
    }
    sg_image_desc d{};
    d.width=d.height=n;d.pixel_format=SG_PIXELFORMAT_RGBA8;d.label="How a film breaks up";
    d.data={px.data(),px.size()};
    g.pattern=sg_make_image(d);
    sg_view_desc v{};v.texture.image=g.pattern;
    g.patternIn=sg_make_view(v);
}
// Twelve winters of hands and dust, on the inside. r: smears and dust, g: fingerprints. Glass.swift, makeGrime().
void loadGrime(){
    constexpr int w=1024,h=512;
    std::vector<std::uint8_t> px(w*h*2);
    Dice r{4242};
    for(int i=0;i<w*h;i++)px[i*2]=std::uint8_t(26+26*r.unit());
    for(int n=0;n<26;n++){          // the arcs of a sleeve
        const float cx=r.unit()*w,cy=r.unit()*h,far=60+160*r.unit(),way=r.unit()*6.283f,k=.25f+.75f*r.unit();
        for(int y=std::max(0,int(cy-far-26));y<std::min(h,int(cy+far+26));y++)
            for(int x=std::max(0,int(cx-far-26));x<std::min(w,int(cx+far+26));x++){
                const float dx=float(x)-cx,dy=float(y)-cy,l=std::sqrt(dx*dx+dy*dy),ring=std::abs(l-far);
                if(ring>=26)continue;
                const float e=std::cos(std::atan2(dy,dx)-way);
                auto& c=px[size_t(y*w+x)*2];
                if(e>.55f)c=std::uint8_t(std::min(255.f,c+105*k*(1-ring/26)*(e-.55f)*(.6f+.4f*std::sin(l*1.9f))));
            }
    }
    for(int n=0;n<16;n++){          // whorls, a finger 15 mm wide
        const float cx=r.unit()*w,cy=r.unit()*h,t=r.unit()*3.14f,k=.35f+.65f*r.unit(),ph=r.unit()*6;
        for(int j=-14;j<=14;j++)for(int i=-10;i<=10;i++){
            const float a=float(i),b=float(j),e=a*a/90+b*b/180;
            const int x=int(cx+a*std::cos(t)-b*std::sin(t)),y=int(cy+a*std::sin(t)+b*std::cos(t));
            if(x<0 || y<0 || x>=w || y>=h || e>=1)continue;
            px[size_t(y*w+x)*2+1]=std::uint8_t(255*k*(1-e)*(.5f+.5f*std::sin(std::sqrt(a*a+(b+4)*(b+4)*.6f)*2.3f+ph)));
        }
    }
    sg_image_desc d{};
    d.width=w;d.height=h;d.pixel_format=SG_PIXELFORMAT_RG8;d.label="Hands and dust on the glass";
    d.data={px.data(),px.size()};
    g.grime=sg_make_image(d);
    sg_view_desc v{};v.texture.image=g.grime;
    g.grimeIn=sg_make_view(v);
}
void load(bool mobile){
    g.mobile=mobile;
    g.width=wide;
    g.marks.reserve(maxMarks);
    for(int i=0;i<int(g.panes.size());++i) {
        auto& p=g.panes[i];
        p.init(i,mobile);
        // Build wet initial conditions at coarse intervals, before the car
        // is visible. Each frame after that advances only the elapsed time.
        for(int j=0;j<(p.front?105:p.wraps?120:180);++j)p.step(1.f/15,p.wraps?P{0,-9.2f}:p.project({0,0,-9.81f}),{},p.wraps?.35f:.8f);
        p.fine.clear();p.trails.clear();
    }
    sg_image_desc im{};
    im.width=g.width; im.height=high*g.width/wide;
    im.pixel_format=SG_PIXELFORMAT_RGBA8;
    im.sample_count=1;im.usage.color_attachment=true;im.label="Halden glass";
    g.image=sg_make_image(im);
    sg_view_desc v{};v.texture.image=g.image;
    g.atlas=sg_make_view(v);
    v={};v.color_attachment.image=g.image;
    g.target=sg_make_view(v);
    im.label="Fine beads on the Halden";
    g.fine=sg_make_image(im);
    v={};v.texture.image=g.fine;g.fineSheet=sg_make_view(v);
    v={};v.color_attachment.image=g.fine;g.fineTarget=sg_make_view(v);
    im.width/=2;im.height=im.height*3/4;im.label="Halden glass, smaller";
    g.less=sg_make_image(im);
    v={};v.texture.image=g.less;g.lessIn=sg_make_view(v);
    v={};v.color_attachment.image=g.less;g.lessOut=sg_make_view(v);
    loadPattern();
    loadGrime();
    sg_sampler_desc linear{};
    linear.min_filter=linear.mag_filter=SG_FILTER_LINEAR;
    linear.wrap_u=linear.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
    g.linear=sg_make_sampler(linear);
    sg_sampler_desc crisp{};
    crisp.min_filter=crisp.mag_filter=SG_FILTER_NEAREST;
    crisp.wrap_u=crisp.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
    g.crisp=sg_make_sampler(crisp);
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
    blend.op_rgb=blend.op_alpha=SG_BLENDOP_MAX;blend.dst_factor_rgb=blend.dst_factor_alpha=SG_BLENDFACTOR_ONE;
    p.label="Film on glass";g.films=sg_make_pipeline(p);
    sg_pipeline_desc q{};
    q.shader=g.copyShader=sg_make_shader(glass_fine_shader_desc(sg_query_backend()));
    q.colors[0].pixel_format=SG_PIXELFORMAT_RGBA8;
    q.sample_count=1;q.depth.pixel_format=SG_PIXELFORMAT_NONE;
    q.label="Fine beads";g.copy=sg_make_pipeline(q);
    q.shader=g.shrinkShader=sg_make_shader(glass_less_shader_desc(sg_query_backend()));
    q.label="Glass, smaller";g.shrink=sg_make_pipeline(q);
    if(sg_query_pipeline_state(g.pipeline)!=SG_RESOURCESTATE_VALID ||
       sg_query_pipeline_state(g.films)!=SG_RESOURCESTATE_VALID ||
       sg_query_pipeline_state(g.copy)!=SG_RESOURCESTATE_VALID ||
       sg_query_pipeline_state(g.shrink)!=SG_RESOURCESTATE_VALID ||
       sg_query_view_state(g.lessIn)!=SG_RESOURCESTATE_VALID ||
       sg_query_view_state(g.lessOut)!=SG_RESOURCESTATE_VALID ||
       sg_query_view_state(g.patternIn)!=SG_RESOURCESTATE_VALID ||
       sg_query_view_state(g.fineTarget)!=SG_RESOURCESTATE_VALID ||
       sg_query_view_state(g.fineSheet)!=SG_RESOURCESTATE_VALID ||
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
    for(auto& p:g.panes)drawFine(p);
    const auto fine=g.marks.size();
    for(auto& p:g.panes){drawFilm(p);p.painted();}
    const auto film=g.marks.size();
    for(const auto& p:g.panes)drawPane(p,time);
    if(g.marks.size()>maxMarks)g.marks.resize(maxMarks);
    sg_write_buffer_desc write{};
    write.dst.buffer=g.instances;
    write.src.data={g.marks.data(),g.marks.size()*sizeof(Mark)};
    if(write.src.data.size)sg_write_buffer_transient(write);
    const glass_transform_t tx{{2.f/wide,2.f/high,sg_query_features().origin_top_left?-1.f:1.f,float(wide)/g.width}};
    auto ink=[&](sg_pipeline with,std::size_t from,std::size_t to){
        if(from==to)return;
        sg_apply_pipeline(with);
        sg_bindings b{};b.vertex_buffers[0]=g.instances;
        b.vertex_buffer_offsets[0]=int(from*sizeof(Mark));
        b.views[VIEW_breaks]=g.patternIn;b.samplers[SMP_exactly]=g.crisp;
        sg_apply_bindings(b);
        sg_range range{&tx,sizeof tx};
        sg_apply_uniforms(UB_glass_transform,range);
        sg_draw(0,4,int(to-from));
    };
    sg_pass pass{};
    pass.action.colors[0].clear_value={0,0,0,0};
    if(fine){
        pass.attachments.colors[0]=g.fineTarget;
        pass.action.colors[0].load_action=g.fresh?SG_LOADACTION_CLEAR:SG_LOADACTION_LOAD;
        sg_begin_pass(pass);
        ink(g.pipeline,0,fine);
        sg_end_pass();
        g.fresh=false;
    }
    // The beads that stay, then everything that moves over them.
    pass.attachments.colors[0]=g.target;
    pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;
    sg_begin_pass(pass);
    sg_apply_pipeline(g.copy);
    sg_bindings b{};b.views[VIEW_fineSheet]=g.fineSheet;b.samplers[SMP_fineNear]=g.crisp;
    sg_apply_bindings(b);
    glass_copy_t flip{{0,0,tx.sheet[2],0}};
    sg_range range{&flip,sizeof flip};
    sg_apply_uniforms(UB_glass_copy,range);
    sg_draw(0,3,1);
    ink(g.films,fine,film);
    ink(g.pipeline,film,g.marks.size());
    sg_end_pass();
    // Half as large, and beside that the smaller ones: a pixel of the street
    // is often wider than a drop. The two smallest read many texels for each of
    // theirs and hardly change from one picture to the next, so they take turns.
    const bool all=g.turns==0;
    pass.attachments.colors[0]=g.lessOut;
    pass.action.colors[0].load_action=all?SG_LOADACTION_CLEAR:SG_LOADACTION_LOAD;
    sg_begin_pass(pass);
    sg_apply_pipeline(g.shrink);
    b={};b.views[VIEW_whole]=g.atlas;b.samplers[SMP_between]=g.linear;
    sg_apply_bindings(b);
    const int across=g.width,up=high*g.width/wide;
    for(int level=1;level<5;level++){
        const int w=across>>level,h=up>>level,x=level==1?0:across/2-(across>>(level-1)),y=level==1?0:up/2;
        sg_apply_viewport(x,y,w,h,tx.sheet[2]<0);
        const int parts=all || level<3?1:4,turn=g.turns%parts,from=w*turn/parts;
        sg_apply_scissor_rect(x+from,y,w*(turn+1)/parts-from,h,tx.sheet[2]<0);
        const glass_less_t how{{1.f/across,1.f/up,float(1<<(level-1)),tx.sheet[2]<0?1.f:0.f}};
        sg_range r{&how,sizeof how};
        sg_apply_uniforms(UB_glass_less,r);
        sg_draw(0,3,1);
    }
    sg_end_pass();
    g.turns=g.turns%4+1;
}
sg_view waterSheet(){return g.atlas;}
sg_view waterSmaller(){return g.lessIn;}
sg_view grime(){return g.grimeIn;}
void blade(int k,float* out){
    auto& l=g.panes[0].blades[k].line;
    out[0]=l.heel.x;out[1]=l.heel.y;out[2]=l.tip.x;out[3]=l.tip.y;
}
void release(){
    sg_destroy_pipeline(g.pipeline);sg_destroy_pipeline(g.films);sg_destroy_shader(g.shader);
    sg_destroy_pipeline(g.copy);sg_destroy_shader(g.copyShader);sg_destroy_sampler(g.crisp);
    sg_destroy_view(g.fineSheet);sg_destroy_view(g.fineTarget);sg_destroy_image(g.fine);
    sg_destroy_pipeline(g.shrink);sg_destroy_shader(g.shrinkShader);sg_destroy_sampler(g.linear);
    sg_destroy_view(g.grimeIn);sg_destroy_image(g.grime);
    sg_destroy_view(g.patternIn);sg_destroy_image(g.pattern);
    sg_destroy_view(g.lessIn);sg_destroy_view(g.lessOut);sg_destroy_image(g.less);
    sg_destroy_buffer(g.instances);
    sg_destroy_view(g.atlas);sg_destroy_view(g.target);sg_destroy_image(g.image);
    g=State{};
}
} // namespace glass
