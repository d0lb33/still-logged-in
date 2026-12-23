// Check the *GPU textures*, including colour space, dimensions, highest mip
// and every remaining byte. ASTC is already the source representation.
#import <Metal/Metal.h>
#define SOKOL_GFX_IMPL
#define SOKOL_LOG_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL
#include "samtex.hpp"
#include <cstdio>
#include <string>
#include <vector>

int main(){
    @autoreleasepool {
        auto device=MTLCreateSystemDefaultDevice();
        if(!device)return 2;
        sg_desc desc{};
        desc.environment.metal.device=(__bridge const void*)device;
        desc.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        desc.logger.func=slog_func;
        sg_setup(desc);
        for(auto stem:{"skin-c","skin-s","neck-c","neck-s","eye","crease0","crease1"}){
            sg_image image{};
            sg_view view{};
            if(!samtex::load(stem,image,view))return 3;
            auto info=sg_mtl_query_image_info(image);
            id<MTLTexture> tex=(__bridge id<MTLTexture>)info.tex[info.active_slot];
            auto src=readAsset((std::string("actor_sam_")+stem+".astc").c_str());
            auto width=tex.width;
            if(width!=(std::strncmp(stem,"skin",4)==0?4096:std::strcmp(stem,"eye")==0?1024:2048))return 4;
            const bool color=std::strstr(stem,"-c") || std::strcmp(stem,"eye")==0;
            if(tex.pixelFormat!=(color?MTLPixelFormatASTC_4x4_sRGB:MTLPixelFormatASTC_4x4_LDR))return 5;
            // Metal may choose private memory for the uploaded texture.
            id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
            auto cmd=[queue commandBuffer];
            auto blit=[cmd blitCommandEncoder];
            auto buffer=[device newBufferWithLength:src.size()+65536 options:MTLResourceStorageModeShared];
            size_t offset=0;
            for(NSUInteger i=0;i<tex.mipmapLevelCount;i++){
                auto n=width>>i;
                size_t stride=(16*((n+3)/4)+255)&~255ull;
                [blit copyFromTexture:tex sourceSlice:0 sourceLevel:i sourceOrigin:MTLOriginMake(0,0,0)
                   sourceSize:MTLSizeMake(n,n,1) toBuffer:buffer destinationOffset:offset
                   destinationBytesPerRow:stride destinationBytesPerImage:stride*((n+3)/4)];
                offset+=stride*((n+3)/4);
            }
            [blit endEncoding];[cmd commit];[cmd waitUntilCompleted];
            if(cmd.error){std::fprintf(stderr,"%s\n",cmd.error.localizedDescription.UTF8String);return 6;}
            size_t file=16;
            offset=0;
            for(NSUInteger i=0;i<tex.mipmapLevelCount;i++){
                auto blocks=((width>>i)+3)/4;
                size_t bytes=16*blocks,stride=(bytes+255)&~255ull;
                for(size_t row=0;row<blocks;row++){
                    if(std::memcmp(src.data()+file,(unsigned char*)buffer.contents+offset,bytes)!=0)return 7;
                    file+=bytes;offset+=stride;
                }
            }
            if(file!=src.size())return 8;
            std::printf("%s %lu × %lu, %lu exact levels on Metal\n",stem,width,width,tex.mipmapLevelCount);
            sg_destroy_view(view);sg_destroy_image(image);
        }
        sg_shutdown();
    }
}
