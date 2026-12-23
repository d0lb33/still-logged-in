#include "pond.hpp"
#include "assets.hpp"
#include "roads.hpp"
#include "pond.glsl.h"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <vector>

namespace pond {
namespace {
constexpr float width = 24;
constexpr int maxWheels = 40;

struct Texture {
    sg_image image{};
    sg_view sample{}, target{};

    void create(const sg_image_desc& desc) {
        image = sg_make_image(desc);
        sg_view_desc v{};
        v.texture.image = image;
        sample = sg_make_view(v);
        if (desc.usage.color_attachment) {
            v = {};
            v.color_attachment.image = image;
            target = sg_make_view(v);
        }
        if (sg_query_view_state(sample) != SG_RESOURCESTATE_VALID ||
            (desc.usage.color_attachment && sg_query_view_state(target) != SG_RESOURCESTATE_VALID))
            throw std::runtime_error("Cannot create water surface");
    }
    void destroy() {
        if (target.id) sg_destroy_view(target);
        if (sample.id) sg_destroy_view(sample);
        if (image.id) sg_destroy_image(image);
    }
};

struct Track {
    std::string model;
    float x, y;
    float contact[4][2];
};

struct State {
    sg_shader shader{};
    sg_pipeline pipeline{};
    sg_sampler nearest{}, linear{}, repeat{};
    Texture history[2], waves, material;
    int cells=0, current=0;
    float x=0, y=0, time=-1, foot=-1;
    unsigned seed=0;
    Track player{};
    std::vector<Track> traffic, next;
} s;

sg_sampler sampler(sg_filter filter, sg_wrap wrap) {
    sg_sampler_desc d{};
    d.min_filter = d.mag_filter = filter;
    d.wrap_u = d.wrap_v = wrap;
    return sg_make_sampler(d);
}

void materials() {
    // Keep only the surface classification byte from the city's existing
    // quarter-metre map. The terrain texture supplies height, kerb and roof.
    const auto src=readAsset("ground.bin");
    uint32_t size[2]{};
    if (src.size()>=8) std::memcpy(size,src.data(),8);
    if (size[0]!=2816 || size[1]!=2080 || src.size()!=8+3*size[0]*size[1])
        throw std::runtime_error("Invalid surface map for puddles");
    std::vector<uint8_t> pixels(size[0]*size[1]);
    for (size_t i=0; i<pixels.size(); ++i) pixels[i]=src[10+3*i];
    sg_image_desc d{};
    d.width=int(size[0]);
    d.height=int(size[1]);
    d.pixel_format=SG_PIXELFORMAT_R8;
    d.data={pixels.data(),pixels.size()};
    d.label="pond materials";
    s.material.create(d);
}

void disturb(pond_frame_t& p, const Drive& d, const Roads& roads, float dt,
             float stepX, float stepY, float stepTime) {
    int count=0;
    auto impact=[&](float x, float y, float X, float Y, float speed, bool tyre) {
        float* a=p.touchFrom[count];
        float* b=p.touchTo[count++];
        a[0]=x; a[1]=y; a[2]=tyre ? .13f:.12f; a[3]=tyre ? std::min(1.f,speed*.12f):1.f;
        b[0]=X; b[1]=Y; b[2]=tyre ? std::min(.5f,speed*.03f):.25f; b[3]=tyre ? 2.f:1.f;
    };
    auto wheels=[&](const Track& next, const Track& prev) {
        if (dt<=0 || dt>.1f || prev.model.empty()) return;
        for (int i=0; i<4 && count<maxWheels; ++i) {
            const auto& a=prev.contact[i];
            const auto& b=next.contact[i];
            float speed=std::hypot(b[0]-a[0],b[1]-a[1])/dt;
            // Reject camera cuts, respawns, and switching to a different car.
            if (speed>.15f && speed<65.f) impact(a[0],a[1],b[0],b[1],speed,true);
        }
    };
    if (d.driving) {
        Track player{"halden",d.car.x,d.car.y,{}};
        for (int i=0; i<4; ++i) {
            player.contact[i][0]=d.car.wheels[i].x;
            player.contact[i][1]=d.car.wheels[i].y;
        }
        wheels(player,s.player);
        s.player=player;
    } else {
        s.player.model.clear();
        if (stepTime>s.foot && dt>0 && stepTime>s.time-.3f)
            impact(stepX,stepY,stepX,stepY,1,false);
    }
    s.foot=stepTime;

    // Visibility can reorder cars at the edge of a block. Pair a model only
    // with its closest previous pose within one frame of plausible travel.
    s.next.clear();
    for (const auto& c:roads.visible) {
        if (std::max(std::abs(c.x-d.camera.x),std::abs(c.y-d.camera.y))>15) continue;
        auto& now=s.next.emplace_back();
        now.model=c.model;
        now.x=c.x; now.y=c.y;
        vehicles::wheelContacts(c,now.contact);
        const Track* prev=nullptr;
        float gap=std::max(.6f,45*dt);
        for (const auto& t:s.traffic) if (t.model==now.model) {
            float distance=std::hypot(t.x-now.x,t.y-now.y);
            if (distance<gap) { prev=&t; gap=distance; }
        }
        if (prev) wheels(now,*prev);
    }
    s.traffic.swap(s.next);
    p.count[0]=float(count);
}
} // namespace

void load(bool mobile) {
    s.cells=mobile ? 384:512;
    s.nearest=sampler(SG_FILTER_NEAREST,SG_WRAP_REPEAT);
    s.linear=sampler(SG_FILTER_LINEAR,SG_WRAP_CLAMP_TO_EDGE);
    s.repeat=sampler(SG_FILTER_LINEAR,SG_WRAP_REPEAT);
    materials();
    sg_image_desc d{};
    d.width=d.height=s.cells;
    d.usage.color_attachment=true;
    d.sample_count=1;
    d.pixel_format=SG_PIXELFORMAT_RGBA16F;
    d.label="pond height, velocity, foam and bed";
    for (auto& t:s.history) t.create(d);
    d.label="pond slope, lift and foam";
    s.waves.create(d);

    s.shader=sg_make_shader(pond_shader_desc(sg_query_backend()));
    sg_pipeline_desc pipe{};
    pipe.shader=s.shader;
    pipe.sample_count=1;
    pipe.depth.pixel_format=SG_PIXELFORMAT_NONE;
    pipe.color_count=2;
    pipe.colors[0].pixel_format=pipe.colors[1].pixel_format=d.pixel_format;
    pipe.label="rain pond";
    s.pipeline=sg_make_pipeline(pipe);
    if (sg_query_pipeline_state(s.pipeline)!=SG_RESOURCESTATE_VALID)
        throw std::runtime_error("Cannot create pond pipeline");
}

void update(const Drive& d, const Roads& roads, float time, sg_view water, sg_view terrain,
            float stepX, float stepY, float stepTime) {
    const float dx=width/s.cells;
    const float x=std::round(d.camera.x/dx), y=std::round(d.camera.y/dx), dt=time-s.time;
    if (!dt && x==s.x && y==s.y) return;
    const bool fresh=s.time<0 || dt<0 || dt>.75f;
    // Keep the fastest wave below the two-dimensional Courant limit, including
    // on a slow frame. Discard old water after cuts instead of replaying a pause.
    const float step=fresh ? -1.f:dt>.1f ? 1.f/60 : std::min({dt,dx,1.f/30});
    pond_frame_t u{{x,y,float(s.cells),dx},{s.x,s.y,step,float(++s.seed&0xffffffu)},{},{},{}};
    disturb(u,d,roads,fresh ? 0:dt,stepX,stepY,stepTime);
    s.x=x; s.y=y; s.time=time;

    sg_bindings bindings{};
    bindings.views[VIEW_pondHistory]=s.history[s.current].sample;
    bindings.views[VIEW_pondMaterials]=s.material.sample;
    bindings.views[VIEW_pondWater]=water;
    bindings.views[VIEW_pondTerrain]=terrain;
    bindings.samplers[SMP_pondNearest]=s.nearest;
    bindings.samplers[SMP_pondLinear]=s.linear;
    bindings.samplers[SMP_pondRepeat]=s.repeat;

    s.current^=1;
    sg_pass pass{};
    pass.attachments.colors[0]=s.history[s.current].target;
    pass.attachments.colors[1]=s.waves.target;
    pass.action.colors[0].load_action=pass.action.colors[1].load_action=SG_LOADACTION_DONTCARE;
    pass.label="pond step";
    sg_begin_pass(pass);
    sg_apply_pipeline(s.pipeline);
    sg_apply_bindings(bindings);
    sg_apply_uniforms(UB_pond_frame,{&u,sizeof u});
    sg_draw(0,3,1);
    sg_end_pass();
}

sg_view view() { return s.waves.sample; }

void release() {
    sg_destroy_pipeline(s.pipeline);
    sg_destroy_shader(s.shader);
    for (auto& t:s.history) t.destroy();
    s.waves.destroy();
    s.material.destroy();
    sg_destroy_sampler(s.nearest);
    sg_destroy_sampler(s.linear);
    sg_destroy_sampler(s.repeat);
    s={};
}
} // namespace pond
