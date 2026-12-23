// Compile the file writer, GPU completion handler and timing logic without UIKit.
#define MARLOW_DIAGNOSTICS_TEST
#include "../src/MarlowDiagnostics.mm"
#include <cassert>
#include <cstring>
#include "../src/governor.hpp"
static void governorTest(){
    performance::Governor g;
    g.review(0,0,false);
    assert(g.tier==1 && g.effort().scale==.85f && g.effort().fps==60);
    g.review(0,0,false,15);
    assert(g.tier==1);
    g.review(0,0,false,15);
    assert(g.tier==2 && g.patience==16);
    for(int i=0;i<17;i++)g.review(0,0,false,3);
    assert(g.tier==2);
    g.review(0,0,false,3);
    assert(g.tier==1);
    for(int i=0;i<30;i++)g.review(0,1,false,2);
    assert(g.tier==1);
    g.review(0,2,false);
    assert(g.tier==3);
    g.review(0,3,false);
    assert(g.effort().fps==30);
    g.review(1,0,false);assert(g.tier==0);
    g.review(1,2,false);assert(g.tier==2);
    g.review(1,0,true);assert(g.tier==0); // Sharpest was asked for
    g.review(1,3,false);assert(g.tier==5 && g.lighter);
    g.review(1,0,false);assert(g.tier==0 && !g.lighter);
    g.review(1,2,false);assert(g.tier==2 && g.lighter);
    g.review(2,0,false);assert(g.tier==3 && g.lighter);
    g.review(3,0,false);assert(g.tier==5);
    g.review(0,0,false);assert(g.tier==1);
    g.review(0,0,false,10,8);g.review(0,0,false,10,8);
    assert(g.tier==2);
}

static void cadence() {
    Measurements result{};
    assert(!meter.tick(5.,result));
    for (int i=1;i<=60;i++) {
        meter.complete(meter.epoch,i,false);
        assert(meter.tick(5.+i/60.,result)==(i==60));
    }
    assert(result.fps==60 && result.gpu==54 && !result.late && !result.errors);
    assert(result.mean>16.6 && result.peak<16.7);
    meter.complete(meter.epoch,3,false);
    meter.resetWindow();
    // A buffer that completed after a pause must not contaminate the new window.
    meter.complete(meter.epoch-1,4,false);
    meter.complete(meter.epoch,5,true);
    assert(!meter.tick(25.,result));
    assert(meter.tick(26.,result));
    assert(result.late==1 && !result.samples && result.errors==1 && result.peak==1000.);
    meter.target=30;
    for(int i=1;i<=30;i++)meter.tick(26+i/30.,result);
    assert(result.late==0 && meter.late==1);
    meter.target=60;
}

static void csv() {
    assert([quoted(@"A, \"B\"") isEqualToString:@"\"A, \"\"B\"\"\""]);
    assert([header hasPrefix:@"seconds,fps,gpu_ms,resolution_percent,heat,late_frames,"]);
    NSFileManager *fs=NSFileManager.defaultManager;
    NSURL *folder=[fs.temporaryDirectory URLByAppendingPathComponent:NSUUID.UUID.UUIDString];
    NSURL *file=newLog(folder);
    assert(file);
    NSURL *other=[folder URLByAppendingPathComponent:@"user.csv"];
    assert([@"other" writeToURL:other atomically:YES encoding:NSUTF8StringEncoding error:nil]);
    for (int i=0;i<10;i++) file=newLog(folder);
    assert(file && [fs fileExistsAtPath:other.path]);
    assert([fs contentsOfDirectoryAtPath:folder.path error:nil].count==6);
    append(file,@"first\n");
    NSURL *copy=snapshot(file);
    assert(copy);
    append(file,@"second\n");
    dispatch_sync(writer(), ^{});
    NSString *before=[NSString stringWithContentsOfURL:copy encoding:NSUTF8StringEncoding error:nil];
    NSString *after=[NSString stringWithContentsOfURL:file encoding:NSUTF8StringEncoding error:nil];
    assert([before isEqualToString:[header stringByAppendingString:@"first\n"]]);
    assert([after isEqualToString:[header stringByAppendingString:@"first\nsecond\n"]]);
    assert([fs removeItemAtURL:copy error:nil]);
    assert([fs removeItemAtURL:folder error:nil]);
}

static void gpu() {
    id<MTLDevice> device=MTLCreateSystemDefaultDevice();
    assert(device && "Run --gpu on a Mac with access to Metal");
    id<MTLCommandQueue> queue=[device newCommandQueue];
    id<MTLBuffer> bytes=[device newBufferWithLength:2*1024*1024 options:MTLResourceStorageModePrivate];
    meter.resetWindow(true);
    Measurements result{};
    assert(!meter.tick(1.,result));
    dispatch_semaphore_t done=dispatch_semaphore_create(0);
    for (int i=0;i<30;i++) {
        id<MTLCommandBuffer> buffer=[queue commandBufferWithUnretainedReferences];
        [buffer enqueue];
        id<MTLBlitCommandEncoder> encoder=[buffer blitCommandEncoder];
        [encoder fillBuffer:bytes range:NSMakeRange(0,bytes.length) value:i];
        [encoder endEncoding];
        measureGPU(buffer);
        [buffer addCompletedHandler:^(id<MTLCommandBuffer>){
            dispatch_semaphore_signal(done);
        }];
        [buffer commit];
    }
    for (int i=0;i<30;i++)
        assert(!dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,5*NSEC_PER_SEC)));
    assert(bytes.length>0 && meter.tick(2.,result));
    assert(result.samples==30 && result.gpu>0 && result.errors==0);
    printf("%s sampled %d command buffers, GPU p90 %.3f ms\n",device.name.UTF8String,result.samples,result.gpu);
}

int main(int argc, const char **argv) {
    @autoreleasepool {
        governorTest();
        cadence();
        csv();
        if (argc==2 && !std::strcmp(argv[1],"--gpu")) gpu();
        puts("Metal diagnostics passed");
    }
}
