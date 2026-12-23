#include "rays.hpp"
#include "assets.hpp"
#include <cmath>
#include <cstdint>
#include <cstring>
#include <stdexcept>

namespace rays {
namespace {
struct Map {
    sg_image image{};
    sg_view view{};
    void create(int w,int h,const uint8_t* data,const char* label) {
        sg_image_desc d{};
        d.width=w; d.height=h; d.pixel_format=SG_PIXELFORMAT_RGBA16F;
        d.label=label;
        d.data={data,size_t(w)*h*8};
        image=sg_make_image(d);
        sg_view_desc v{};
        v.texture.image=image;
        view=sg_make_view(v);
        if(sg_query_view_state(view)!=SG_RESOURCESTATE_VALID)
            throw std::runtime_error("Cannot upload local ray field");
    }
    void destroy() {
        if(view.id)sg_destroy_view(view);
        if(image.id)sg_destroy_image(image);
        image={};view={};
    }
};
Map scene, table;
sg_sampler linear{};
int layers=0;
float starts[176]{};
sg_view checked{};
} // namespace

void load(){
    constexpr int w=704,h=520;
    const auto data=readAsset("rays.bin");
    uint32_t header[3]{};
    if(data.size()>=16)std::memcpy(header,data.data()+4,sizeof header);
    if(header[0]!=w || header[1]!=h || header[2]<2 || header[2]>w ||
       data.size()!=16+8*w*(h*5+1) || std::memcmp(data.data(),"RAY1",4))
        throw std::runtime_error("Invalid ray field. Run tools/cook_rays.py");
    layers=int(header[2]);
    // Half floats. These are small whole numbers, so the exponent is all there is to undo.
    const auto* row=data.data()+16+8*w*(h*5);
    auto half=[&](int column,int part){
        uint16_t v;
        std::memcpy(&v,row+column*8+part*2,2);
        float size=std::ldexp(1.f+(v&1023)/1024.f,((v>>10)&31)-15);
        return v&0x7fff ? (v&0x8000?-size:size):0.f;
    };
    if(layers>176 || half(352,0)<=half(176,0))throw std::runtime_error("Old ray field. Run tools/cook_rays.py");
    for(int i=0;i<176;++i)starts[i]=half(528+i,0);
    scene.create(w*2,h*2,data.data()+16,"facade distance and height");
    table.create(w,h+1,data.data()+16+8*w*h*4,"probe pairs and centres");
    sg_sampler_desc d{};
    d.min_filter=d.mag_filter=d.mipmap_filter=SG_FILTER_LINEAR;
    d.wrap_u=SG_WRAP_REPEAT;
    d.wrap_v=d.wrap_w=SG_WRAP_CLAMP_TO_EDGE;
    linear=sg_make_sampler(d);
}

float first(int block){return block>=0 && block<176 ? starts[block]:0.f;}

void bind(sg_bindings& b,sg_view panoramas) {
    if(!checked.id || checked.id!=panoramas.id) {
        auto d=sg_query_image_desc(sg_query_view_image(panoramas));
        if(d.type!=SG_IMAGETYPE_ARRAY || d.num_slices!=layers)
            throw std::runtime_error("Panoramas do not match ray grid. Rebuild the city pack");
        checked=panoramas;
    }
    // Slot numbers correspond to local_rays.glsl shared by the street passes.
    b.views[14]=scene.view;
    b.views[15]=table.view;
    b.views[16]=panoramas;
    b.samplers[4]=linear;
}

void release(){
    checked={};
    layers=0;
    scene.destroy();
    table.destroy();
    if(linear.id)sg_destroy_sampler(linear);
    linear={};
}
} // namespace rays
