#include "MarlowDiagnostics.h"
#if TARGET_OS_IOS || defined(MARLOW_DIAGNOSTICS_TEST)
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <algorithm>
#include <mutex>
#include <vector>

namespace {
// Match HeatTest.swift's first six columns, Governor's cadence-relative threshold,
// cumulative hitch count, and 90th percentile of completed GPU times.
NSString *const header =
    @"seconds,fps,gpu_ms,resolution_percent,heat,late_frames,event,frame_ms,p90_frame_ms,max_frame_ms,"
     "gpu_samples,gpu_errors,metal_mb,footprint_mb,thermal_state,battery_percent,charging,low_power,"
     "brightness_percent,width,height,mode,speed_kmh,street,blocks,device,ios,build,graphics,"
     "available_mb,memory_tier,location,picture_setting,tier,target_fps,mirror_percent,rain_budget\n";

struct Measurements {
    double fps=0, mean=0, p90=0, peak=0, gpu=0;
    int samples=0, errors=0, late=0;
};

struct Meter {
    std::mutex lock;
    std::vector<double> gpu, frames;
    int errors=0, late=0, windowLate=0, target=60;
    double previous=0, start=0;
    unsigned epoch=0;

    // Completion callbacks can run on a Metal worker thread, even after a pause.
    void complete(unsigned generation, double ms, bool failed) {
        std::lock_guard<std::mutex> guard(lock);
        if (generation!=epoch) return;
        if (failed) ++errors;
        else if (ms>0) gpu.push_back(ms);
    }
    void resetWindow(bool newSession=false) {
        std::lock_guard<std::mutex> guard(lock);
        ++epoch;
        if (newSession) errors=late=0;
        frames.clear();
        gpu.clear();
        previous=start=0;
        windowLate=0;
    }
    bool tick(double now, Measurements& result) {
        if (!previous) { previous=start=now; return false; }
        const double elapsed=now-previous;
        previous=now;
        frames.push_back(elapsed*1000);
        if (elapsed>1.6/target) { ++late; ++windowLate; }
        if (now-start<1.) return false;
        result={};
        result.late=windowLate;
        windowLate=0;
        result.fps=frames.size()/(now-start);
        result.mean=1000./result.fps;
        start=now;
        std::sort(frames.begin(),frames.end());
        result.p90=frames[(frames.size()-1)*9/10];
        result.peak=frames.back();
        frames.clear();
        std::lock_guard<std::mutex> guard(lock);
        result.samples=int(gpu.size());
        result.errors=errors;
        if (!gpu.empty()) {
            std::sort(gpu.begin(),gpu.end());
            result.gpu=gpu[(gpu.size()-1)*9/10];
            gpu.clear();
        }
        return true;
    }
};

Meter meter;
void measureGPU(id<MTLCommandBuffer> buffer) {
    unsigned generation=meter.epoch;
    [buffer addCompletedHandler:^(id<MTLCommandBuffer> command){
        double start=command.GPUStartTime, end=command.GPUEndTime;
        meter.complete(generation,start>0 ? (end-start)*1000. : 0,
                       command.status==MTLCommandBufferStatusError);
    }];
}

NSString *quoted(NSString *value) {
    NSString *escaped=[(value ?: @"") stringByReplacingOccurrencesOfString:@"\"" withString:@"\"\""];
    return [NSString stringWithFormat:@"\"%@\"",escaped];
}

NSURL *newLog(NSURL *directory) {
    NSFileManager *files=NSFileManager.defaultManager;
    NSError *error=nil;
    if (![files createDirectoryAtURL:directory withIntermediateDirectories:YES attributes:nil error:&error]) {
        NSLog(@"Cannot create Metal Logs folder: %@",error);
        return nil;
    }
    NSDateFormatter *utc=[NSDateFormatter new];
    utc.locale=[NSLocale localeWithLocaleIdentifier:@"en_US_POSIX"];
    utc.timeZone=[NSTimeZone timeZoneForSecondsFromGMT:0];
    utc.dateFormat=@"yyyyMMdd-HHmmss";
    NSString *file=[NSString stringWithFormat:@"Marlow-%@-%@.csv",[utc stringFromDate:NSDate.date],
                     [NSUUID.UUID.UUIDString substringToIndex:8]];
    NSURL *url=[directory URLByAppendingPathComponent:file];
    if (![header writeToURL:url atomically:YES encoding:NSUTF8StringEncoding error:&error]) {
        NSLog(@"Cannot create Metal log: %@",error);
        return nil;
    }
    // Only rotate our own session files. Keep unrelated documents in Files intact.
    NSArray *names=[files contentsOfDirectoryAtPath:directory.path error:nil];
    NSPredicate *match=[NSPredicate predicateWithFormat:@"SELF MATCHES %@",
        @"Marlow-[0-9]{8}-[0-9]{6}-[A-F0-9]{8}\\.csv"];
    names=[[names filteredArrayUsingPredicate:match] sortedArrayUsingSelector:@selector(compare:)];
    NSInteger older=NSInteger(names.count)-5;
    for (NSString *name in names) {
        if (older<=0) break;
        if ([name isEqualToString:file]) continue;
        NSURL *old=[directory URLByAppendingPathComponent:name];
        NSNumber *regular=nil;
        if ([old getResourceValue:&regular forKey:NSURLIsRegularFileKey error:nil] && regular.boolValue) {
            [files removeItemAtURL:old error:nil];
            --older;
        }
    }
    return url;
}

// Queue tiny writes, closing each row so a terminated game leaves a usable CSV.
// A snapshot for the share sheet is taken on this same queue between complete rows.
dispatch_queue_t writer() {
    static dispatch_queue_t queue=dispatch_queue_create("marlow.metal-log",DISPATCH_QUEUE_SERIAL);
    return queue;
}
void append(NSURL *file, NSString *line) {
    if (!file) return;
    dispatch_async(writer(), ^{
        NSError *error=nil;
        NSFileHandle *handle=[NSFileHandle fileHandleForWritingToURL:file error:&error];
        if (![handle seekToEndReturningOffset:nil error:&error] ||
            ![handle writeData:[line dataUsingEncoding:NSUTF8StringEncoding] error:&error])
            NSLog(@"Metal log write failed: %@",error);
        [handle closeAndReturnError:nil];
    });
}
NSURL *snapshot(NSURL *file) {
    if (!file) return nil;
    NSURL *copy=[[NSURL fileURLWithPath:NSTemporaryDirectory()] URLByAppendingPathComponent:
        [NSString stringWithFormat:@"%@-%@.csv",file.lastPathComponent.stringByDeletingPathExtension,
         [NSUUID.UUID.UUIDString substringToIndex:8]]];
    __block BOOL copied=NO;
    dispatch_sync(writer(), ^{
        copied=[NSFileManager.defaultManager copyItemAtURL:file toURL:copy error:nil];
    });
    return copied ? copy:nil;
}
}
#endif

#if TARGET_OS_IOS
#import <UIKit/UIKit.h>
#import <QuartzCore/QuartzCore.h>
#include <mach/mach.h>
#include <os/proc.h>
#include <string>
#include <sys/utsname.h>
#include "MarlowBridge.h"
#include "blocks.hpp"
#include "renderer.hpp"
#include "settings.hpp"
#include "rooms.hpp"
#include "sokol_app.h"

extern "C" const void *MarlowMetalCommandBuffer(void);
extern "C" void MarlowDisplayRate(int fps);

namespace {
NSURL *file;
NSString *deviceInfo, *memoryTier;
std::string frameText;
bool hot, lowPower;

// Mirrors Means.swift. The tier is established once. Available memory varies
// with residency and the memory the OS is willing to grant this process.
uint64_t availableMemory() {
    const auto available=os_proc_available_memory();
    return available ? available : NSProcessInfo.processInfo.physicalMemory/2;
}
void updatePower() {
    NSProcessInfo *process=NSProcessInfo.processInfo;
    lowPower=process.isLowPowerModeEnabled;
    hot=process.thermalState>=NSProcessInfoThermalStateSerious;
}
NSMutableArray *tokens;
double began;
bool wasMonitoring, active, first;

NSString *footprintMB() {
    task_vm_info_data_t vm{};
    mach_msg_type_number_t count=TASK_VM_INFO_COUNT;
    if (task_info(mach_task_self(), TASK_VM_INFO, reinterpret_cast<task_info_t>(&vm), &count)!=KERN_SUCCESS ||
        count<TASK_VM_INFO_REV1_COUNT) return @"";
    return [NSString stringWithFormat:@"%.1f",vm.phys_footprint/1e6];
}

void record(NSString *event, const Measurements *sample=nullptr) {
    NSProcessInfo *process=NSProcessInfo.processInfo;
    UIDevice *phone=UIDevice.currentDevice;
    UIWindow *window=(__bridge UIWindow *)sapp_ios_get_window();
    UIScreen *screen=window.windowScene.screen;
    NSString *thermal=@"unknown", *heat=@"Unknown";
    switch (process.thermalState) {
        case NSProcessInfoThermalStateNominal: thermal=@"nominal"; heat=@"Cool"; break;
        case NSProcessInfoThermalStateFair: thermal=@"fair"; heat=@"Warm"; break;
        case NSProcessInfoThermalStateSerious: thermal=@"serious"; heat=@"Hot"; break;
        case NSProcessInfoThermalStateCritical: thermal=@"critical"; heat=@"Too hot"; break;
        default: break;
    }
    id<MTLDevice> device=(__bridge id<MTLDevice>)sg_mtl_device();
    double metal=device.currentAllocatedSize/1e6;
    MarlowState state=MarlowGetState();
    int w=sapp_width(), h=sapp_height();
    int renderWidth=state.mapOpen?w:street::renderWidth();
    int percent=w>0 ? int(100.*renderWidth/w+.5):0;
    NSString *location=rooms::upstairs()?@"Upstairs":rooms::inside()?@"Marlow lobby":
                       [NSString stringWithUTF8String:state.street];
    if (!location.length) location=state.story?@"Marlow":@"City";
    double available=availableMemory()/1e6;
    NSString *fps=@"",*gpu=@"",*metrics=@",,,,";
    if (sample) {
        fps=[NSString stringWithFormat:@"%.1f",sample->fps];
        if (sample->samples) gpu=[NSString stringWithFormat:@"%.2f",sample->gpu];
        metrics=[NSString stringWithFormat:@"%.2f,%.2f,%.2f,%d,%d",sample->mean,sample->p90,
                 sample->peak,sample->samples,sample->errors];
        NSString *gpuLabel=sample->samples?[NSString stringWithFormat:@"%.1f ms",sample->gpu]:@"— ms";
        NSString *summary=[NSString stringWithFormat:@"%.0f fps  %@  %d%%  %@  %.0f MB (%.0f MB free, %@)  %@",
                           sample->fps,gpuLabel,percent,heat,metal,available,memoryTier,location];
        frameText=summary.UTF8String;
    }
    const float level=phone.batteryLevel;
    NSString *charge=phone.batteryState==UIDeviceBatteryStateUnknown ? @"" :
                     phone.batteryState==UIDeviceBatteryStateUnplugged ? @"0":@"1";
    NSString *mode=state.paused ? @"pause":state.mapOpen ? @"map":!state.driving ? @"walk":state.view==1 ? @"cabin":state.view==2 ? @"hood":@"chase";
    auto effort=performance::governor.effort();
    NSString *line=[NSString stringWithFormat:
        @"%.3f,%@,%@,%d,%@,%d,%@,%@,%.1f,%@,%@,%@,%@,%d,%.0f,%d,%d,%@,%.1f,%@,%d,%@,%@,%.1f,%@,%@,%.0f,%d,%d,%.0f,%d\n",
        CACurrentMediaTime()-began,fps,gpu,percent,heat,meter.late,event,metrics,metal,footprintMB(),thermal,
        level<0 ? @"":[NSString stringWithFormat:@"%.0f",level*100],charge,int(process.lowPowerModeEnabled),
        screen.brightness*100,w,h,mode,state.speedKmh,quoted([NSString stringWithUTF8String:state.street]),
        blocks::resident(),deviceInfo,street::isUltra()?@"Ultra":@"Balanced",
        available,memoryTier,quoted(location),MarlowReadOption(PrefPicture,0),
        performance::governor.tier,meter.target,effort.mirror*100,effort.drops];
    append(file,line);
}

void observe(NSNotificationName name, void(^handler)(NSNotification *)) {
    [tokens addObject:[NSNotificationCenter.defaultCenter addObserverForName:name object:nil
                                                                 queue:NSOperationQueue.mainQueue usingBlock:handler]];
}
}

void MarlowDiagnosticsStart(void) {
    if (tokens) return;
    began=CACurrentMediaTime();
    active=first=true;
    hot=false;
    updatePower();
    const auto available=availableMemory();
    memoryTier=available>4200000000ULL ? @"large":available>2500000000ULL ? @"middle":@"small";
    meter.resetWindow(true);
    tokens=[NSMutableArray array];
    UIDevice *phone=UIDevice.currentDevice;
    wasMonitoring=phone.batteryMonitoringEnabled;
    phone.batteryMonitoringEnabled=YES;
    struct utsname model{};
    uname(&model);
    NSString *build=[NSBundle.mainBundle objectForInfoDictionaryKey:@"CFBundleVersion"];
    deviceInfo=[NSString stringWithFormat:@"%@,%@,%@",quoted([NSString stringWithUTF8String:model.machine]),
                quoted(phone.systemVersion),quoted(build)];
    NSURL *documents=[NSFileManager.defaultManager URLsForDirectory:NSDocumentDirectory inDomains:NSUserDomainMask].firstObject;
    file=newLog([documents URLByAppendingPathComponent:@"Metal Logs" isDirectory:YES]);
    record(@"start");
    observe(NSProcessInfoThermalStateDidChangeNotification, ^(NSNotification *){updatePower();MarlowReviewQuality();record(@"thermal_change");});
    observe(NSProcessInfoPowerStateDidChangeNotification, ^(NSNotification *){updatePower();MarlowReviewQuality();record(@"power_change");});
    observe(UIApplicationDidReceiveMemoryWarningNotification, ^(NSNotification *){record(@"memory_warning");});
    observe(UIApplicationWillResignActiveNotification, ^(NSNotification *){
        active=false;
        meter.resetWindow();
        record(@"pause");
        dispatch_sync(writer(), ^{});
    });
    observe(UIApplicationDidBecomeActiveNotification, ^(NSNotification *){
        if (!active) {
            active=true;
            updatePower();MarlowReviewQuality();
            record(@"resume");
        }
    });
}

static void reviewQuality(double gpu,int missed){
    NSProcessInfo *process=NSProcessInfo.processInfo;
    auto& governor=performance::governor;
    governor.review(int(prefs::get(PrefPicture)),int(process.thermalState),
                    process.lowPowerModeEnabled,gpu,missed);
    street::setUltra(governor.tier<3);
}
void MarlowReviewQuality(void){reviewQuality(0,0);}
void MarlowDiagnosticsRate(int fps){
    meter.target=fps;
    MarlowDisplayRate(fps);
}

void MarlowDiagnosticsFrame(void) {
    if (!tokens || !active) return;
    id<MTLCommandBuffer> buffer=(__bridge id<MTLCommandBuffer>)MarlowMetalCommandBuffer();
    if (!buffer) return;
    double now=CACurrentMediaTime();
    if (first) { first=false; record(@"first_frame"); }
    measureGPU(buffer);
    Measurements result;
    if (meter.tick(now,result)) {
        record(@"sample",&result);
        // Never spend a pause or idle screen's spare capacity on a higher
        // gameplay tier. Still respond to changes in power and heat.
        bool playing=meter.target==performance::governor.effort().fps && !MarlowGetState().paused;
        reviewQuality(playing?result.gpu:0,result.late);
    }
}

void MarlowDiagnosticsStop(void) {
    if (!tokens) return;
    for (id token in tokens) [NSNotificationCenter.defaultCenter removeObserver:token];
    record(@"stop");
    meter.resetWindow();
    dispatch_sync(writer(), ^{});
    UIDevice.currentDevice.batteryMonitoringEnabled=wasMonitoring;
    tokens=nil;
    deviceInfo=memoryTier=nil;
    frameText.clear();
    file=nil;
}

int MarlowHot(void) {
    if (!tokens) updatePower();
    return hot || lowPower;
}
const char *MarlowFrameText(void) {
    return frameText.empty() ? "Measuring..." : frameText.c_str();
}

static void presentLog(UIView *anchor) {
    UIViewController *host=anchor.window.rootViewController;
    while (host.presentedViewController) host=host.presentedViewController;
    if (!tokens || !host || [host isKindOfClass:UIActivityViewController.class]) return;
    if (host.isBeingDismissed && host.transitionCoordinator) {
        // The menu is still going away. Re-resolve the presenter after dismissal.
        if ([host.transitionCoordinator animateAlongsideTransition:nil
                completion:^(id<UIViewControllerTransitionCoordinatorContext>) {
            dispatch_async(dispatch_get_main_queue(), ^{ presentLog(anchor); });
        }]) return;
    }
    record(@"export");
    NSURL *copy=snapshot(file);
    if (!copy) {
        UIAlertController *error=[UIAlertController alertControllerWithTitle:@"Couldn’t share the Metal log"
            message:@"Check available storage and look in Files under Free Roam → Metal Logs."
            preferredStyle:UIAlertControllerStyleAlert];
        [error addAction:[UIAlertAction actionWithTitle:@"OK" style:UIAlertActionStyleDefault handler:nil]];
        [host presentViewController:error animated:YES completion:nil];
        return;
    }
    UIActivityViewController *sheet=[[UIActivityViewController alloc] initWithActivityItems:@[copy] applicationActivities:nil];
    sheet.popoverPresentationController.sourceView=anchor;
    sheet.popoverPresentationController.sourceRect=anchor.bounds;
    sheet.completionWithItemsHandler=^(UIActivityType, BOOL, NSArray *, NSError *){
        [NSFileManager.defaultManager removeItemAtURL:copy error:nil];
    };
    [host presentViewController:sheet animated:YES completion:nil];
}

void MarlowShareLog(void) {
    MarlowClearInput();
    // Leave the game's event handler before presenting the system sheet.
    dispatch_async(dispatch_get_main_queue(), ^{
        UIWindow *window=(__bridge UIWindow *)sapp_ios_get_window();
        presentLog(window.rootViewController.view);
    });
}
#endif
