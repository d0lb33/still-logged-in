// Drive on the production physics clock and sample the production renderer
// intermittently. This exercises asynchronous tile streaming with no teleports.
#define crash carbonCrash   // Script.h has one of its own
#import <Metal/Metal.h>
#import <AppKit/AppKit.h>
#undef crash
#include <mach/mach.h>
#include <sys/resource.h>
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL
#include "blocks.hpp"
#include "circuit.hpp"
#include "renderer.hpp"
#include <cstring>
#include <set>
#include "settings.hpp"
namespace prefs { bool calm() { return false; } } // the app asks the system

namespace {
constexpr int hz=60;
constexpr int samplesPerSecond=3;
constexpr double MiB=1024*1024;
void expect(bool good,const char* message) {
    if (!good) throw std::runtime_error(message);
}

struct Target {
    const int width,height,stride;
    sg_image image;
    sg_pass pass{};
    id<MTLBuffer> pixels;
    Target(int w,int h,id<MTLDevice> device) : width(w),height(h),stride((w*4+255)&~255) {
        sg_image_desc d{};
        d.width=w; d.height=h; d.usage.color_attachment=true;
        d.pixel_format=SG_PIXELFORMAT_RGBA8;
        image=sg_make_image(d);
        sg_view_desc v{};
        v.color_attachment.image=image;
        pass.attachments.colors[0]=sg_make_view(v);
        pixels=[device newBufferWithLength:stride*height options:MTLResourceStorageModeShared];
        expect(pixels!=nil && sg_query_image_state(image)==SG_RESOURCESTATE_VALID,"tour render target");
    }
    ~Target() {
        sg_destroy_view(pass.attachments.colors[0]);
        sg_destroy_image(image);
    }
    void readback(int number,bool save) const {
        auto info=sg_mtl_query_image_info(image);
        id<MTLTexture> texture=(__bridge id<MTLTexture>)info.tex[info.active_slot];
        id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
        auto cmd=[queue commandBuffer];
        auto blit=[cmd blitCommandEncoder];
        [blit copyFromTexture:texture sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
                  sourceSize:MTLSizeMake(width,height,1) toBuffer:pixels destinationOffset:0
       destinationBytesPerRow:stride destinationBytesPerImage:stride*height];
        [blit endEncoding];
        [cmd commit];
        [cmd waitUntilCompleted];
        if (cmd.error) throw std::runtime_error(cmd.error.localizedDescription.UTF8String);

        auto* bytes=static_cast<unsigned char*>(pixels.contents);
        // A valid night view should have a spread of luminance through the middle
        // of the image, even in the cabin or a particularly dark part of the hill.
        int low=255,high=0;
        for (int y=height/4; y<height*3/4; y+=2) for (int x=width/6; x<width*5/6; x+=2) {
            const auto* rgb=bytes+y*stride+x*4;
            int luminance=(rgb[0]+2*rgb[1]+rgb[2])/4;
            low=std::min(low,luminance);
            high=std::max(high,luminance);
        }
        expect(high-low>=10,"flat or blank image");
        if (save) {
            auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&bytes pixelsWide:width pixelsHigh:height
                bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace
                bytesPerRow:stride bitsPerPixel:32];
            NSData* png=[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
            NSString* path=[NSString stringWithFormat:@"tour-frames/%04d.png",number];
            expect([png writeToFile:path atomically:YES],"could not write tour frame");
        }
    }
};

void tour(id<MTLDevice> device,bool mobile,bool save,bool full) {
    Target horizontal(640,360,device),vertical(360,640,device);
    Roads roads;
    roads.load(); // Lamps and signal positions. Traffic intentionally excluded from this route.
    Drive game;
    expect(game.load(),"city ground");
    const int limit=16; // City.swift counts none, only metres; the densest place has 13 within them
    int frames=0,peak=0,retired=0,missing=0,missingRun=0,portraitFrames=0,highestTick=0;
    double maxMetal=0,maxFootprint=0,sumMetal=0,sumFootprint=0;
    std::set<unsigned> active;
    std::set<const blocks::Tile*> encountered;
    std::set<int> cameras;

    marlow_test::circuit(game,hz,[&](const Drive& drive,int tick,bool portrait) {
        if (tick%(hz/samplesPerSecond)!=0) return;
        @autoreleasepool {
            const auto& target=portrait ? vertical:horizontal;
            street::draw(drive,roads,target.width,target.height,float(tick)/hz,target.pass,false);
            sg_commit();
            highestTick=tick;
            if (portrait) ++portraitFrames;
            if (drive.driving) cameras.insert(drive.view);
            const int count=blocks::resident();
            peak=std::max(peak,count);
            expect(count<=limit,"streaming exceeded detail block budget");
            expect(!blocks::visible().empty(),"no geometry submitted by streaming");
            bool detail=false;
            for (auto* tile:blocks::visible()) {
                expect(sg_query_buffer_state(tile->verts)==SG_RESOURCESTATE_VALID &&
                       sg_query_buffer_state(tile->indices)==SG_RESOURCESTATE_VALID &&
                       sg_query_image_state(tile->image)==SG_RESOURCESTATE_VALID &&
                       !tile->parts.empty(),"invalid tile binding");
                if (tile->detailed) {
                    encountered.insert(tile);
                    active.insert(tile->verts.id);
                    detail=true;
                }
            }
            if (!detail) { ++missing; ++missingRun; } else missingRun=0;
            expect(missingRun<=3,"missing near geometry for over one simulated second");
            for (auto it=active.begin(); it!=active.end();) {
                if (sg_query_buffer_state(sg_buffer{*it})!=SG_RESOURCESTATE_VALID) {
                    it=active.erase(it);
                    ++retired;
                } else ++it;
            }
            target.readback(frames,save);
            maxMetal=std::max(maxMetal,double(device.currentAllocatedSize)/MiB);
            sumMetal+=double(device.currentAllocatedSize)/MiB;
            task_vm_info_data_t vm{};
            mach_msg_type_number_t n=TASK_VM_INFO_COUNT;
            if (task_info(mach_task_self(),TASK_VM_INFO,reinterpret_cast<task_info_t>(&vm),&n)==KERN_SUCCESS)
                maxFootprint=std::max(maxFootprint,double(vm.phys_footprint)/MiB),sumFootprint+=double(vm.phys_footprint)/MiB;
            if (++frames%90==0 || frames==1) {
                std::printf("%ds: %.1f,%.1f | %d detail blocks | %d retired | %.1f MiB Metal | %.1f MiB footprint | %.1f MiB resident\n",
                    tick/hz,drive.camera.x,drive.camera.y,count,retired,device.currentAllocatedSize/MiB,
                    vm.phys_footprint/MiB,vm.resident_size/MiB);
                std::fflush(stdout);
            }
        }
    },full);

    rusage usage{};
    getrusage(RUSAGE_SELF,&usage);
    std::printf("Tour %s: %d samples at %d/s through %.1fs, %d portrait, %d landscape, %zu cameras\n",
        mobile?"mobile":"desktop",frames,samplesPerSecond,float(highestTick)/hz,portraitFrames,
        frames-portraitFrames,cameras.size());
    std::printf("Streaming: %zu distinct detailed tiles, %d blocks peak, %d retired buffers, %d frames with only far geometry\n",
        encountered.size(),peak,retired,missing);
    std::printf("Mac peak RSS %.1f MiB, sampled peak process footprint %.1f MiB, sampled peak Metal allocation %.1f MiB\n",
        usage.ru_maxrss/MiB,maxFootprint,maxMetal);
    std::printf("On average %.1f MiB footprint, %.1f MiB Metal\n",sumFootprint/std::max(1,frames),sumMetal/std::max(1,frames));
    expect(retired>0 && int(encountered.size())>peak,"no streaming turnover");
    expect(cameras.size()==3 && portraitFrames && portraitFrames<frames,"camera coverage");
    expect(frames>450,"tour stopped early");
    if (full) expect(encountered.size()==28,"extended drive missed a detailed city tile");
}
} // namespace

int main(int argc,char** argv) {
    @autoreleasepool {
        bool mobile=true,save=false,full=false;
        for (int i=1;i<argc;i++) {
            if (std::strcmp(argv[i],"--desktop")==0) mobile=false;
            else if (std::strcmp(argv[i],"--frames")==0) save=true;
            else if (std::strcmp(argv[i],"--full")==0) full=true;
            else {
                std::fprintf(stderr,"Usage: ./tour [--desktop] [--frames] [--full]\n");
                return 2;
            }
        }
        if (save) [NSFileManager.defaultManager createDirectoryAtPath:@"tour-frames"
                                        withIntermediateDirectories:YES attributes:nil error:nil];
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        if (!device) { std::fprintf(stderr,"A Metal device is required.\n"); return 2; }
        sg_desc d{};
        d.environment.metal.device=(__bridge const void*)device;
        d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        d.logger.func=slog_func;
        street::configure(d);
        sg_setup(d);
        int result=0;
        try {
            @autoreleasepool { street::load(SG_PIXELFORMAT_RGBA8,mobile); }
            tour(device,mobile,save,full);
        } catch (const std::exception& e) {
            std::fprintf(stderr,"Tour failed: %s\n",e.what());
            result=1;
        }
        street::release();
        sg_shutdown();
        return result;
    }
}
