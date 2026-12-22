#include "renderer.hpp"
#include "assets.hpp"
#include "street.glsl.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <string>
#include <vector>

namespace street {
namespace {
using Bytes = std::vector<unsigned char>;
void require(bool ok, const char* why) {
    if (!ok) throw std::runtime_error(why);
}
template<class T> T read(const Bytes& bytes, size_t offset) {
    require(offset <= bytes.size() && sizeof(T) <= bytes.size()-offset, "Truncated scene file");
    T value;
    std::memcpy(&value,bytes.data()+offset,sizeof value);
    return value;
}
struct Texture {
    sg_image image{};
    sg_view view{};
    void setup(const sg_image_desc& desc) {
        image = sg_make_image(desc);
        require(sg_query_image_state(image)==SG_RESOURCESTATE_VALID,"Texture creation failed");
        sg_view_desc v{};
        v.texture.image = image;
        view = sg_make_view(v);
    }
    void load(const char* name) {
        const auto data = readAsset(name);
        auto w=read<uint32_t>(data,0), h=read<uint32_t>(data,4), mips=read<uint32_t>(data,8);
        require(w>0 && h>0 && w<=4096 && h<=4096 && mips>=1 && mips<=13,name);
        size_t expected=12;
        for (unsigned i=0; i<mips; ++i) expected+=4*std::max(1u,w>>i)*std::max(1u,h>>i);
        require(expected==data.size(),name);
        sg_image_desc desc{};
        desc.width=int(w); desc.height=int(h); desc.num_mipmaps=int(mips);
        desc.pixel_format=SG_PIXELFORMAT_RGBA8;
        desc.data={data.data()+12,expected-12};
        desc.label=name;
        setup(desc);
    }
    void loadFilm() {
        // The original 48-cube output transform is RGBA16 UNORM. Use the same
        // curve at display precision, including on GLES without norm16.
        const auto data=readAsset("film.lut");
        require(data.size()==48*48*48*8,"Invalid film.lut");
        Bytes cube(data.size()/2);
        for (size_t i=0;i<cube.size();++i)
            cube[i]=uint8_t((unsigned(data[2*i])+unsigned(data[2*i+1])*256u+128u)/257u);
        sg_image_desc desc{};
        desc.type=SG_IMAGETYPE_3D;
        desc.width=desc.height=desc.num_slices=48;
        desc.pixel_format=SG_PIXELFORMAT_RGBA8;
        desc.data={cube.data(),cube.size()};
        setup(desc);
    }
    void clear() {
        if (view.id) sg_destroy_view(view);
        if (image.id) sg_destroy_image(image);
        *this={};
    }
};

struct Target {
    int w{}, h{};
    Texture color;
    sg_image depth{}, multi{};
    sg_attachments attach{};
    void create(int width, int height, sg_pixel_format format, bool z, int samples=1) {
        w=width; h=height;
        sg_image_desc d{};
        d.width=w; d.height=h; d.sample_count=1; d.pixel_format=format;
        d.usage.color_attachment=samples==1;
        d.usage.resolve_attachment=samples>1;
        color.setup(d);
        sg_view_desc v{};
        if(samples>1){
            v.resolve_attachment.image=color.image;
            attach.resolves[0]=sg_make_view(v);
            d.usage={}; d.usage.color_attachment=true; d.sample_count=samples;
            multi=sg_make_image(d);
        }
        v={};
        v.color_attachment.image=multi.id ? multi:color.image;
        attach.colors[0]=sg_make_view(v);
        if(z){
            d.usage={}; d.usage.depth_stencil_attachment=true;
            d.pixel_format=SG_PIXELFORMAT_DEPTH;
            depth=sg_make_image(d);
            v={}; v.depth_stencil_attachment.image=depth;
            attach.depth_stencil=sg_make_view(v);
        }
    }
    void begin() const {
        sg_pass pass{};
        pass.attachments=attach;
        pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;
        pass.action.colors[0].clear_value={0,0,0,1};
        if(multi.id) pass.action.colors[0].store_action=SG_STOREACTION_DONTCARE;
        pass.action.depth.load_action=SG_LOADACTION_CLEAR;
        pass.action.depth.clear_value=1;
        pass.action.depth.store_action=SG_STOREACTION_DONTCARE;
        sg_begin_pass(pass);
    }
    void clear(){
        if(attach.depth_stencil.id) sg_destroy_view(attach.depth_stencil);
        if(attach.colors[0].id) sg_destroy_view(attach.colors[0]);
        if(attach.resolves[0].id) sg_destroy_view(attach.resolves[0]);
        if(multi.id) sg_destroy_image(multi);
        if(depth.id) sg_destroy_image(depth);
        color.clear();
        *this={};
    }
};

struct Part { char name[16]; uint32_t start, count; };
static_assert(sizeof(Part)==24);
struct Mesh {
    sg_buffer vertices{},indices{};
    std::vector<Part> parts;
    void load(){
        auto data=readAsset("street.bin");
        uint32_t nv=read<uint32_t>(data,0), ni=read<uint32_t>(data,4), np=read<uint32_t>(data,8);
        require(nv>0 && nv<2000000 && ni<6000000 && np>=10 && np<=32,"Bad Marlow mesh header");
        size_t base=12+np*sizeof(Part), vsize=nv*32, isize=ni*4;
        require(data.size()==base+vsize+isize,"Truncated Marlow geometry");
        for (unsigned i=0;i<np;i++){
            auto p=read<Part>(data,12+i*sizeof(Part));
            require(p.name[15]==0 && p.count>0 && p.start<=ni && p.count<=ni-p.start,"Bad submesh");
            parts.push_back(p);
        }
        for(unsigned i=0;i<ni;i++) require(read<uint32_t>(data,base+vsize+i*4)<nv,"Bad triangle");
        sg_buffer_desc b{};
        b.data={data.data()+base,vsize};
        vertices=sg_make_buffer(b);
        b.usage.index_buffer=true;
        b.data={data.data()+base+vsize,isize};
        indices=sg_make_buffer(b);
        require(sg_query_buffer_state(vertices)==SG_RESOURCESTATE_VALID &&
                sg_query_buffer_state(indices)==SG_RESOURCESTATE_VALID,"Could not upload Marlow geometry");
        std::printf("Marlow: %u vertices, %u triangles\n",nv,ni/3);
    }
    sg_bindings binding() const {
        sg_bindings b{};
        b.vertex_buffers[0]=vertices; b.index_buffer=indices;
        return b;
    }
};

using ShaderFn = const sg_shader_desc* (*)(sg_backend);
enum class Geometry { screen, mesh, particles };
enum class Depth { none, read, write };
struct State {
    Mesh mesh;
    std::vector<Texture> plates; // parallel to mesh.parts, one per baked surface
    Texture sky, film, ground[6], dockLight, dockSigns;
    sg_sampler clamp{}, tiled{}, smooth{};
    sg_pipeline dock{}, solids{}, panes{}, skyPass{}, road{}, rain{}, ripple{}, blur{}, grade{};
    sg_pixel_format hdr{};
    int samples=1;
    bool mobile=false;
    float orientation=1;
    Target scene, reflection, waves, glow[6];
    float lastX=0,lastY=0,lastStep=-4;
    std::vector<sg_shader> shaders;
    std::vector<sg_pipeline> pipelines;
    sg_pipeline pipeline(ShaderFn fn, Geometry geometry, Depth depth, sg_pixel_format format,
                         bool additive=false, int n=1) {
        sg_pipeline_desc p{};
        p.shader=sg_make_shader(fn(sg_query_backend()));
        require(sg_query_shader_state(p.shader)==SG_RESOURCESTATE_VALID,"Shader compile failed");
        shaders.push_back(p.shader);
        p.colors[0].pixel_format=format;
        p.sample_count=n;
        p.depth.pixel_format=depth==Depth::none ? SG_PIXELFORMAT_NONE:SG_PIXELFORMAT_DEPTH;
        p.depth.compare=depth==Depth::none ? SG_COMPAREFUNC_ALWAYS:SG_COMPAREFUNC_LESS_EQUAL;
        p.depth.write_enabled=depth==Depth::write;
        if(additive){
            auto& b=p.colors[0].blend;
            b.enabled=true; b.src_factor_rgb=SG_BLENDFACTOR_ONE; b.dst_factor_rgb=SG_BLENDFACTOR_ONE;
        }
        if(geometry==Geometry::mesh){
            p.index_type=SG_INDEXTYPE_UINT32;
            p.layout.buffers[0].stride=32;
            p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
            p.layout.attrs[1].format=SG_VERTEXFORMAT_FLOAT3;
            p.layout.attrs[2].format=SG_VERTEXFORMAT_FLOAT2;
        } else if(geometry==Geometry::particles) p.primitive_type=SG_PRIMITIVETYPE_TRIANGLE_STRIP;
        auto result=sg_make_pipeline(p);
        require(sg_query_pipeline_state(result)==SG_RESOURCESTATE_VALID,"Pipeline creation failed");
        pipelines.push_back(result);
        return result;
    }
    void resize(int width, int height){
        const float ratio=std::min(1.f,(mobile ? 1840.f:2880.f)/std::max(width,height));
        int w=std::max(64,int(width*ratio)), h=std::max(64,int(height*ratio));
        if(scene.w==w && scene.h==h) return;
        scene.clear(); reflection.clear();
        for(auto& t:glow)t.clear();
        scene.create(w,h,hdr,true,samples);
        reflection.create(w/2,h/2,hdr,true,samples);
        for(auto& t:glow) {
            w=std::max(1,w/2); h=std::max(1,h/2);
            t.create(w,h,hdr,false);
        }
    }
} s;

sg_sampler makeSampler(bool wrap, bool mips) {
    sg_sampler_desc d{};
    d.min_filter=d.mag_filter=SG_FILTER_LINEAR;
    d.mipmap_filter=mips ? SG_FILTER_LINEAR:SG_FILTER_NEAREST;
    d.max_anisotropy=mips ? 4:1;
    d.wrap_u=d.wrap_v=d.wrap_w=wrap ? SG_WRAP_REPEAT:SG_WRAP_CLAMP_TO_EDGE;
    return sg_make_sampler(d);
}
template<typename T> void uniforms(int index,const T& block){
    sg_range range{&block,sizeof(T)};
    sg_apply_uniforms(index,range);
}

void setup(sg_pixel_format output,bool mobile){
    s.mobile=mobile;
    s.orientation=sg_query_features().origin_top_left ? 1.f:-1.f;
    s.hdr=SG_PIXELFORMAT_RG11B10F;
    auto good=[](sg_pixel_format fmt){
        auto f=sg_query_pixelformat(fmt);
        return f.render && f.filter && f.blend;
    };
    if(!good(s.hdr)) s.hdr=SG_PIXELFORMAT_RGBA16F;
    require(good(s.hdr),"Need filterable floating point color targets");
    // 4x is widely supported on Apple tile GPUs. Keep the same sample count
    // for both world passes so they share compiled pipelines.
    s.samples=sg_query_pixelformat(s.hdr).msaa && sg_query_pixelformat(SG_PIXELFORMAT_DEPTH).msaa
               ? (mobile ? 2:4):1;
#if defined(SOKOL_GLES3)
    s.samples=1;
#endif
    std::printf("Marlow: backend %d, HDR %d, samples %d\n",int(sg_query_backend()),int(s.hdr),s.samples);
    s.clamp=makeSampler(false,true); s.tiled=makeSampler(true,true); s.smooth=makeSampler(false,false);
    s.dock=s.pipeline(harbour_shader_desc,Geometry::mesh,Depth::write,s.hdr,false,s.samples);
    s.solids=s.pipeline(building_shader_desc,Geometry::mesh,Depth::write,s.hdr,false,s.samples);
    s.panes=s.pipeline(building_shader_desc,Geometry::mesh,Depth::read,s.hdr,true,s.samples);
    s.skyPass=s.pipeline(sky_shader_desc,Geometry::screen,Depth::read,s.hdr,false,s.samples);
    s.road=s.pipeline(road_shader_desc,Geometry::mesh,Depth::write,s.hdr,false,s.samples);
    s.rain=s.pipeline(rain_shader_desc,Geometry::particles,Depth::read,s.hdr,true,s.samples);
    s.ripple=s.pipeline(ripple_shader_desc,Geometry::screen,Depth::none,SG_PIXELFORMAT_RGBA16F);
    s.blur=s.pipeline(down_shader_desc,Geometry::screen,Depth::none,s.hdr);
    s.grade=s.pipeline(film_shader_desc,Geometry::screen,Depth::none,output);
    s.waves.create(mobile ? 256:512,mobile ? 256:512,SG_PIXELFORMAT_RGBA16F,false);
    s.mesh.load();
    for(const auto& part:s.mesh.parts) {
        s.plates.emplace_back();
        const std::string name(part.name);
        if(name=="dock" || name=="beacon" || name=="shop") continue;
        if(name=="name" || name=="trim" || name=="bulb" || name=="pane" || name=="ground") continue;
        require(name.find_first_not_of("abcdefghijklmnopqrstuvwxyz_")==std::string::npos,"Invalid plate name");
        s.plates.back().load((name+".tex").c_str());
    }
    const char* files[]={"ground.tex","water.tex","tar-color.tex","tar-shape.tex","slab-color.tex","slab-shape.tex"};
    for(int i=0;i<6;i++) s.ground[i].load(files[i]);
    s.dockLight.load("light.tex"); s.dockSigns.load("shop.tex");
    s.sky.load("sky.tex"); s.film.loadFilm();
}

vertex_frame_t camera(const Walk& p,float time,const Target& target,bool mirrored) {
    float w=float(target.w),h=float(target.h), aspect=w/h;
    float halfWide=std::max(.45f,.49f*aspect);
    float sy=std::sin(p.yaw),cy=std::cos(p.yaw),sp=std::sin(p.pitch),cp=std::cos(p.pitch);
    return {{p.x,p.y,p.z,time},{cy,-sy,0,1.f/halfWide},{sy*cp,cy*cp,sp,aspect/halfWide},
            {-sy*sp,-cy*sp,cp,mirrored ? -1.f:1.f},{w,h,1/w,1/h}};
}

void drawWorld(const Walk& p,float time,const Target& target,bool mirrored) {
    target.begin();
    vertex_frame_t cam=camera(p,time,target,mirrored);
    const auto eye=cam.eyeTime;
    const float sign=cam.camUp[3];
    auto drawPart=[&](const Part& part,sg_view sheet,float type,float power){
        auto bind=s.mesh.binding();
        bind.views[VIEW_sheet]=sheet;
        bind.samplers[SMP_linearSampler]=s.clamp;
        sg_apply_bindings(bind);
        uniforms(UB_material,material_t{{p.x,p.y,p.z*sign,time},{type,power,sign,0}});
        sg_draw(int(part.start),int(part.count),1);
    };
    sg_apply_pipeline(s.solids);
    uniforms(UB_vertex_frame,cam);
    for(size_t i=0;i<s.mesh.parts.size();++i){
        const auto& part=s.mesh.parts[i];
        if(s.plates[i].view.id) drawPart(part,s.plates[i].view,0,0);
        if(!std::strcmp(part.name,"trim")) drawPart(part,s.sky.view,1,6);
        if(!std::strcmp(part.name,"name")) drawPart(part,s.sky.view,1,9);
        if(!std::strcmp(part.name,"bulb")) drawPart(part,s.sky.view,2,0);
    }
    // Skip the detailed quay when its entire block lies behind the eye.
    const float reach=std::abs(cam.camFront[0])*74.f + std::abs(cam.camFront[2])*16.f;
    if(cam.camFront[1]*(-21.f-p.y)+reach>0.f) {
        sg_apply_pipeline(s.dock);
        auto b=s.mesh.binding();
        b.views[VIEW_sheet]=s.dockLight.view;
        b.views[VIEW_signs]=s.dockSigns.view;
        b.samplers[SMP_linearSampler]=s.clamp;
        sg_apply_bindings(b);
        uniforms(UB_vertex_frame,cam);
        for(const auto& part:s.mesh.parts){
            float kind=!std::strcmp(part.name,"dock") ? 0.f:
                       !std::strcmp(part.name,"beacon") ? 1.f:
                       !std::strcmp(part.name,"shop") ? 2.f:-1.f;
            if(kind<0.f)continue;
            uniforms(UB_dock_material,dock_material_t{{p.x,p.y,p.z*sign,time},{kind,sign,0,0}});
            sg_draw(int(part.start),int(part.count),1);
        }
    }
    if(!mirrored) {
        sg_apply_pipeline(s.road);
        auto b=s.mesh.binding();
        for(int i=0;i<6;i++) b.views[i]=s.ground[i].view;
        b.views[VIEW_waves]=s.waves.color.view;
        b.views[VIEW_mirrored]=s.reflection.color.view;
        b.samplers[SMP_linearSampler]=s.clamp; b.samplers[SMP_repeatSampler]=s.tiled;
        sg_apply_bindings(b);
        uniforms(UB_vertex_frame,cam);
        road_frame_t frame{{p.x,p.y,p.z,time},
            {cam.camRight[0],cam.camRight[1],0,cam.camRight[3]},
            {-cam.camRight[1],cam.camRight[0],0,cam.camFront[3]},
            {cam.extent[2],cam.extent[3],s.orientation,1},
            {s.lastX,s.lastY,s.lastStep,0}};
        uniforms(UB_road_frame,frame);
        for(const auto& part:s.mesh.parts) if(!std::strcmp(part.name,"ground"))sg_draw(int(part.start),int(part.count),1);
    }
    sg_apply_pipeline(s.skyPass);
    sg_bindings sky{};
    sky.views[VIEW_sheet]=s.sky.view;
    sky.samplers[SMP_linearSampler]=s.smooth;
    sg_apply_bindings(sky);
    sky_camera_t c{};
    std::copy_n(eye,4,c.skyEye);
    std::copy_n(cam.camRight,4,c.skyRight);
    std::copy_n(cam.camFront,4,c.skyFront);
    std::copy_n(cam.camUp,4,c.skyUp);
    uniforms(UB_sky_camera,c);
    sg_draw(0,3,1);
    if(!mirrored) {
        sg_apply_pipeline(s.panes);
        uniforms(UB_vertex_frame,cam);
        for(const auto& part:s.mesh.parts) if(!std::strcmp(part.name,"pane"))drawPart(part,s.sky.view,3,0);
        sg_apply_pipeline(s.rain);
        uniforms(UB_vertex_frame,cam);
        sg_draw(0,4,s.mobile ? 11250:16250);
    }
    sg_end_pass();
}
} // namespace

void load(sg_pixel_format outputFormat, bool mobile) { setup(outputFormat,mobile); }

void draw(const Walk& p,int width,int height,float time,sg_pass output) {
    s.resize(width,height);
    if(std::hypot(p.x-s.lastX,p.y-s.lastY)>.78f) {
        s.lastX=p.x; s.lastY=p.y; s.lastStep=time;
    }
    s.waves.begin();
    sg_apply_pipeline(s.ripple);
    uniforms(UB_weather,weather_t{{time,1,0,0}});
    sg_draw(0,3,1);
    sg_end_pass();
    drawWorld(p,time,s.reflection,true);
    drawWorld(p,time,s.scene,false);
    Target* previous=&s.scene;
    for(auto& t:s.glow){
        t.begin();
        sg_apply_pipeline(s.blur);
        sg_bindings b{};
        b.views[VIEW_sheet]=previous->color.view;
        b.samplers[SMP_linearSampler]=s.smooth;
        sg_apply_bindings(b);
        uniforms(UB_blur_frame,blur_frame_t{{1.f/previous->w,1.f/previous->h,-s.orientation,0}});
        sg_draw(0,3,1);
        sg_end_pass();
        previous=&t;
    }
    output.action.colors[0].load_action=SG_LOADACTION_DONTCARE;
    sg_begin_pass(output);
    sg_apply_pipeline(s.grade);
    sg_bindings b{};
    b.views[VIEW_sheet]=s.scene.color.view;
    for(int i=0;i<6;i++)b.views[i+1]=s.glow[i].color.view;
    b.views[VIEW_response]=s.film.view;
    b.samplers[SMP_linearSampler]=s.smooth;
    sg_apply_bindings(b);
    uniforms(UB_lens_frame,lens_frame_t{{time,-s.orientation,float(width),float(height)},
             {p.stickActive ? p.stickX:-1.f,p.stickY,p.knobX,p.knobY}});
    sg_draw(0,3,1);
    sg_end_pass();
}
void release() {
    s.scene.clear(); s.reflection.clear(); s.waves.clear();
    for(auto& g:s.glow)g.clear();
    for(auto& t:s.plates)t.clear();
    for(auto& t:s.ground)t.clear();
    s.sky.clear(); s.film.clear(); s.dockLight.clear(); s.dockSigns.clear();
    sg_destroy_buffer(s.mesh.vertices); sg_destroy_buffer(s.mesh.indices);
    sg_destroy_sampler(s.clamp); sg_destroy_sampler(s.tiled); sg_destroy_sampler(s.smooth);
    for(auto p:s.pipelines)sg_destroy_pipeline(p);
    for(auto h:s.shaders)sg_destroy_shader(h);
    s=State{};
}
} // namespace street
