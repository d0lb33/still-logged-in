#pragma once
#include "assets.hpp"
#include "sokol_gfx.h"
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <string>

namespace samtex {
// Load the exact 4x4 ASTC blocks authored for Metal. The portable RGBA
// reconstruction is only needed on devices that cannot sample that format.
inline bool load(const char* stem,sg_image& image,sg_view& view,const char* actor="sam"){
#if defined(__EMSCRIPTEN__) || defined(SOKOL_D3D11)
    (void)stem;(void)image;(void)view;
    return false;
#else
    const bool srgb=std::strcmp(stem,"skin-c")==0 || std::strcmp(stem,"neck-c")==0 || std::strcmp(stem,"eye")==0 || std::strcmp(stem,"hand-c")==0;
    const auto format=srgb?SG_PIXELFORMAT_ASTC_4x4_SRGBA:SG_PIXELFORMAT_ASTC_4x4_RGBA;
    if(!sg_query_pixelformat(format).sample)return false;
    std::string name=std::string("actor_")+actor+"_"+stem+".astc";
    auto data=readAsset(name.c_str());
    if(data.empty())return false;
    uint32_t h[4]{};
    const char* message="Damaged Sam ASTC texture";
    if(data.size()<sizeof h)throw std::runtime_error(message);
    std::memcpy(h,data.data(),sizeof h);
    if(h[0]!=h[1] || h[0]<1024 || h[0]>4096 || (h[0]&(h[0]-1)) ||
       h[2]<11 || h[2]>13 || 1u<<(h[2]-1)!=h[0] || h[3]!=(srgb?0x93d0u:0x93b0u))
        throw std::runtime_error(message);
    size_t bytes=0;
    for(uint32_t i=0;i<h[2];++i){
        uint32_t n=((h[0]>>i)+3)/4;
        bytes+=16*n*n;
    }
    if(bytes+sizeof h!=data.size())throw std::runtime_error(message);
    sg_image_desc d{};
    d.width=int(h[0]);d.height=int(h[1]);d.num_mipmaps=int(h[2]);
    d.pixel_format=format;d.data={data.data()+sizeof h,bytes};d.label=name.c_str();
    image=sg_make_image(d);
    if(sg_query_image_state(image)!=SG_RESOURCESTATE_VALID)throw std::runtime_error(name);
    sg_view_desc vd{};vd.texture.image=image;
    view=sg_make_view(vd);
    if(sg_query_view_state(view)!=SG_RESOURCESTATE_VALID)throw std::runtime_error(name);
    return true;
#endif
}
}
