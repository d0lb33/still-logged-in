#include "enlarge.hpp"
#import <Metal/Metal.h>
#import <TargetConditionals.h>
#if !TARGET_OS_SIMULATOR
#import <MetalFX/MetalFX.h>
#endif
namespace enlarge {
bool wanted=true;
#if TARGET_OS_SIMULATOR
sg_image make(int,int,int,int,sg_pixel_format){return {};}
void draw(sg_image,sg_image){}
#else
// Sokol's command buffers keep nothing alive. The last frames hold their scaler themselves:
// two can be in flight, and there is room for two pictures in each. It cannot hang on its
// texture: a scaler holds on to the textures it has seen, and neither would ever go.
static id<MTLFXSpatialScaler> scaler,held[4];
static int turn;
static id<MTLTexture> texture(sg_image image){
    const auto info=sg_mtl_query_image_info(image);
    return (__bridge id<MTLTexture>)info.tex[info.active_slot];
}
sg_image make(int w,int h,int wide,int high,sg_pixel_format format){
    scaler=nil;
    id<MTLDevice> device=(__bridge id<MTLDevice>)sg_mtl_device();
    const auto pixels=format==SG_PIXELFORMAT_BGRA8?MTLPixelFormatBGRA8Unorm:format==SG_PIXELFORMAT_RGBA8?MTLPixelFormatRGBA8Unorm:MTLPixelFormatInvalid;
    if(!wanted || pixels==MTLPixelFormatInvalid || ![MTLFXSpatialScalerDescriptor supportsDevice:device])return {};
    auto how=[MTLFXSpatialScalerDescriptor new];
    how.inputWidth=w;how.inputHeight=h;how.outputWidth=wide;how.outputHeight=high;
    how.colorTextureFormat=how.outputTextureFormat=pixels;
    how.colorProcessingMode=MTLFXSpatialScalerColorProcessingModePerceptual;
    auto t=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:pixels width:wide height:high mipmapped:NO];
    t.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite;
    t.storageMode=MTLStorageModePrivate;
    id<MTLTexture> large=[device newTextureWithDescriptor:t];
    if(!large)return {};
    large.label=@"Enlarged picture";
    scaler=[how newSpatialScalerWithDevice:device];
    if(!scaler)return {};
    sg_image_desc d{};
    d.width=wide;d.height=high;d.pixel_format=format;d.usage.color_attachment=true;
    d.mtl_texture=(__bridge const void*)large;d.label="Enlarged picture";
    return sg_make_image(d);
}
void draw(sg_image from,sg_image to){
    if(!to.id)scaler=nil;
    held[turn++&3]=scaler;
    if(!scaler)return;
    id<MTLCommandBuffer> commands=(__bridge id<MTLCommandBuffer>)sg_mtl_command_buffer();
    if(!commands)return;
    scaler.colorTexture=texture(from);
    scaler.outputTexture=texture(to);
    [scaler encodeToCommandBuffer:commands];
}
#endif
}
