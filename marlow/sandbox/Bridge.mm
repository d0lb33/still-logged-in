#import "Bridge.h"

#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL

#include "characters.hpp"
#include "assets.hpp"
#include "rooms.hpp"
#include "Backdrop.glsl.h"

#include <algorithm>
#include <cmath>

// The film of the room somebody stands in. Only hands and phones ask for it, and
// the studio has neither those nor any rooms.
const float* rooms::film() {
    static constexpr float plain[9]={1,0,0,0,1,0,0,0,1};
    return plain;
}

namespace {
constexpr auto hdr=SG_PIXELFORMAT_RG11B10F;
constexpr auto display=SG_PIXELFORMAT_BGRA8;
constexpr int samples=4;

struct Pipeline {
    sg_shader shader{};
    sg_pipeline pipe{};
    void create(const sg_shader_desc* source,sg_pixel_format format,bool scene=false,float retained=0) {
        shader=sg_make_shader(source);
        sg_pipeline_desc d{};
        d.shader=shader;
        d.sample_count=scene?samples:1;
        d.colors[0].pixel_format=format;
        d.depth.pixel_format=scene?SG_PIXELFORMAT_DEPTH:SG_PIXELFORMAT_NONE;
        d.depth.compare=SG_COMPAREFUNC_ALWAYS;
        if (retained>0) {
            auto& blend=d.colors[0].blend;
            blend.enabled=true;
            blend.src_factor_rgb=SG_BLENDFACTOR_ONE;
            blend.dst_factor_rgb=SG_BLENDFACTOR_BLEND_COLOR;
            d.blend_color={retained,retained,retained,1};
        }
        pipe=sg_make_pipeline(d);
    }
    void clear() {
        sg_destroy_pipeline(pipe);
        sg_destroy_shader(shader);
    }
};

struct Target {
    int width=0,height=0;
    sg_image color{},ms{},depth{};
    sg_view view{};
    sg_attachments attachments{};
    void create(int w,int h,bool scene=false) {
        width=w; height=h;
        sg_image_desc d{};
        d.width=w; d.height=h; d.pixel_format=hdr;
        d.usage.color_attachment=!scene;
        d.usage.resolve_attachment=scene;
        color=sg_make_image(d);
        sg_view_desc v{};
        v.texture.image=color;
        view=sg_make_view(v);
        if (scene) {
            v={}; v.resolve_attachment.image=color;
            attachments.resolves[0]=sg_make_view(v);
            d.usage={}; d.usage.color_attachment=true; d.sample_count=samples;
            ms=sg_make_image(d);
            d.usage={}; d.usage.depth_stencil_attachment=true; d.pixel_format=SG_PIXELFORMAT_DEPTH;
            depth=sg_make_image(d);
            v={}; v.depth_stencil_attachment.image=depth;
            attachments.depth_stencil=sg_make_view(v);
        }
        v={}; v.color_attachment.image=scene?ms:color;
        attachments.colors[0]=sg_make_view(v);
    }
    void begin(bool keep=false) const {
        sg_pass p{};
        p.attachments=attachments;
        p.action.colors[0].load_action=keep?SG_LOADACTION_LOAD:SG_LOADACTION_DONTCARE;
        if (ms.id) p.action.colors[0].store_action=SG_STOREACTION_DONTCARE;
        p.action.depth.load_action=SG_LOADACTION_CLEAR;
        p.action.depth.clear_value=1;
        p.action.depth.store_action=SG_STOREACTION_DONTCARE;
        sg_begin_pass(p);
    }
    void clear() {
        if (!color.id) return;
        sg_destroy_view(view);
        sg_destroy_view(attachments.colors[0]);
        if (ms.id) {
            sg_destroy_view(attachments.depth_stencil);
            sg_destroy_view(attachments.resolves[0]);
            sg_destroy_image(ms);
            sg_destroy_image(depth);
        }
        sg_destroy_image(color);
        *this={};
    }
};

struct Studio {
    Pipeline back,down,up[5],film;
    sg_sampler sampler{};
    sg_image lut{};
    sg_view curve{},sky{};
    Target scene,glow[6];
    void resize(int w,int h) {
        if (scene.width==w && scene.height==h) return;
        scene.clear();
        scene.create(w,h,true);
        int shift=0;
        for (auto& t:glow) {
            ++shift;
            t.clear();
            t.create(std::max(1,w>>shift),std::max(1,h>>shift));
        }
    }
} app;

template<class T> void uniforms(int slot,const T& block) {
    sg_apply_uniforms(slot,{&block,sizeof block});
}

// Orbit about the eyes, Z up. The actor's forward direction is -Y.
void portrait(StudioPose p,const float* samplesIn,const float* overrides) {
    characters::Studio actor{};
    std::copy_n(samplesIn,65,actor.weights);
    std::copy_n(overrides,60,actor.extra);
    actor.height=float(app.scene.height);
    actor.light=p.light; actor.bright=p.bright; actor.warm=p.warm;
    actor.azimuth=p.lampAzimuth; actor.elevation=p.lampElevation;
    actor.wet=p.wet; actor.lips=p.lips; actor.head=p.head;
    actor.jules=p.jules; actor.glasses=p.glasses; actor.old=p.old; actor.lookAtMe=p.lookAtMe;
    actor.idle=p.idle; actor.scripted=p.scripted;
    constexpr float rad=.01745329252f;
    float aspect=float(app.scene.width)/app.scene.height;
    float sx=1.f/(std::tan(std::min(70.f,24.f/p.zoom)*rad*.5f)*std::max(1.f,aspect));
    float a=p.azimuth*rad,b=p.elevation*rad;
    float x=std::sin(a), y=std::cos(a), z=std::sin(b), r=std::cos(b);
    studio_back_t u{{y,x,0,sx},{-x*r,y*r,-z,sx*aspect},{-x*z,y*z,r,1},
                    {.002f,.0026f,.004f,1},{.004f,.007f,.016f,p.time}};
    if (p.light==5) {
        u.low[3]=2;u.high[3]=.155f*std::exp2(p.bright);
    } else if (p.light>=3) {
        float v=p.light==4? .14f:.014f, high=p.light==4? .24f:.044f;
        u.low[0]=v; u.low[1]=v*.77f; u.low[2]=v*.57f; u.low[3]=0;
        u.high[0]=high; u.high[1]=high*.77f; u.high[2]=high*.57f;
    }
    float eyeTime[]={p.distance*x*r,.02f-p.distance*y*r,-.03f+p.distance*z,p.time};
    characters::studio(actor,eyeTime,p.delta);
    app.scene.begin();
    sg_apply_pipeline(app.back.pipe);
    sg_bindings sky{};
    sky.views[VIEW_backgroundSky]=app.sky;
    sky.samplers[SMP_backgroundSampler]=app.sampler;
    sg_apply_bindings(sky);
    uniforms(UB_studio_back,u);
    sg_draw(0,3,1);
    characters::draw(eyeTime,u.right,u.front,u.up);
    sg_end_pass();
}

// Match the original studio lens. Reconstruct bloom from coarse to fine,
// preserving each target's energy with the pipeline's constant blend factor.
constexpr float spread[]={.36f,.14f,.18f,.10f,.12f,.10f};
void filter(const Target& source, Target& destination, const Pipeline& pass,
            bool keep, float first, float weight) {
    destination.begin(keep);
    sg_apply_pipeline(pass.pipe);
    sg_bindings b{};
    b.views[VIEW_source]=source.view;
    b.samplers[SMP_linearSampler]=app.sampler;
    sg_apply_bindings(b);
    uniforms(UB_pass_size,pass_size_t{{1.f/source.width,1.f/source.height,first,weight}});
    sg_draw(0,3,1);
    sg_end_pass();
}

void finish(sg_pass output) {
    for (int i=0;i<6;i++) {
        const auto& input=i?app.glow[i-1]:app.scene;
        filter(input,app.glow[i],app.down,false,i?0.f:1.f,1);
    }
    for (int i=4;i>=0;i--) {
        filter(app.glow[i+1],app.glow[i],app.up[i],true,0,i==4?spread[5]:1.f);
    }
    output.action.colors[0].load_action=SG_LOADACTION_DONTCARE;
    sg_begin_pass(output);
    sg_apply_pipeline(app.film.pipe);
    sg_bindings b{};
    b.views[VIEW_source]=app.scene.view;
    b.views[VIEW_bloom]=app.glow[0].view;
    b.views[VIEW_response]=app.curve;
    b.samplers[SMP_linearSampler]=app.sampler;
    sg_apply_bindings(b);
    sg_draw(0,3,1);
    sg_end_pass();
}
} // namespace

bool StudioStart(id<MTLDevice> device) {
    auto bytes=readAsset("film.lut");
    if (bytes.size()!=48*48*48*8 || ![device supportsTextureSampleCount:samples]) return false;
    sg_desc d{};
    d.environment.metal.device=(__bridge const void*)device;
    d.environment.defaults={display,SG_PIXELFORMAT_NONE,1};
    d.logger.func=slog_func;
    d.buffer_pool_size=256;
    d.image_pool_size=256;
    d.view_pool_size=512;
    d.uniform_buffer_size=4*1024*1024;
    sg_setup(d);
    auto backend=sg_query_backend();
    app.back.create(backdrop_shader_desc(backend),hdr,true);
    app.down.create(down_shader_desc(backend),hdr);
    for (int i=0;i<5;i++) app.up[i].create(up_shader_desc(backend),hdr,false,spread[i]);
    app.film.create(portrait_shader_desc(backend),display);
    sg_sampler_desc s{};
    s.wrap_u=s.wrap_v=s.wrap_w=SG_WRAP_CLAMP_TO_EDGE;
    s.min_filter=s.mag_filter=SG_FILTER_LINEAR;
    app.sampler=sg_make_sampler(s);
    sg_image_desc lut{};
    lut.type=SG_IMAGETYPE_3D;
    lut.width=lut.height=lut.num_slices=48;
    lut.pixel_format=SG_PIXELFORMAT_RGBA16;
    lut.data={bytes.data(),bytes.size()};
    app.lut=sg_make_image(lut);
    sg_view_desc view{}; view.texture.image=app.lut;
    app.curve=sg_make_view(view);
    characters::load(hdr,samples,false);
    app.sky=characters::loadStudioSky();
    return true;
}

void StudioStop() {
    if (!sg_isvalid()) return;
    characters::release();
    app.scene.clear();
    for (auto& t:app.glow) t.clear();
    sg_destroy_view(app.curve); sg_destroy_image(app.lut);
    sg_destroy_sampler(app.sampler);
    for (auto& up:app.up) up.clear();
    app.back.clear(); app.down.clear(); app.film.clear();
    sg_shutdown();
    app={};
}

void StudioWaitForFrames() {
    id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
    id<MTLCommandBuffer> fence=[queue commandBuffer];
    [fence commit]; [fence waitUntilCompleted];
}

void StudioPicture(StudioPose p,const float* samplesIn,const float* overrides,
                   id<MTLTexture> target,id<CAMetalDrawable> drawable) {
    int w=int(target.width),h=int(target.height);
    app.resize(w,h);
    portrait(p,samplesIn,overrides);
    sg_pass pass{};
    sg_image external{};
    if (drawable) {
        auto& sc=pass.swapchain;
        sc.width=w; sc.height=h; sc.sample_count=1;
        sc.color_format=display; sc.depth_format=SG_PIXELFORMAT_NONE;
        sc.metal.current_drawable=(__bridge const void*)drawable;
    } else {
        sg_image_desc d{};
        d.width=w; d.height=h; d.pixel_format=display;
        d.usage.color_attachment=true;
        d.mtl_texture=(__bridge const void*)target;
        external=sg_make_image(d);
        sg_view_desc v{}; v.color_attachment.image=external;
        pass.attachments.colors[0]=sg_make_view(v);
    }
    finish(pass);
    sg_commit();
    if (!drawable) {
        // Wait only when exporting. The live preview stays asynchronous.
        StudioWaitForFrames();
        sg_destroy_view(pass.attachments.colors[0]);
        sg_destroy_image(external);
    }
}
