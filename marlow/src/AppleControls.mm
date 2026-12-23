#import <TargetConditionals.h>
#if TARGET_OS_IOS
#import <UIKit/UIKit.h>
#import <CoreMotion/CoreMotion.h>
#import <AVFoundation/AVFoundation.h>
#include "ambience.hpp"
#include "sokol_app.h"
#import "ios/ControlsBridge.h"
#import "Marlow-Swift.h"

static MRFreeRoamControls* overlay;
// The phone's own two speakers need another mix than a pair of headphones.
static void route() {
    bool head=false;
    for(AVAudioSessionPortDescription* port in AVAudioSession.sharedInstance.currentRoute.outputs)
        for(NSString* kind in @[AVAudioSessionPortHeadphones,AVAudioSessionPortBluetoothA2DP,AVAudioSessionPortBluetoothLE,
                                AVAudioSessionPortBluetoothHFP,AVAudioSessionPortUSBAudio])
            head|=[port.portType isEqualToString:kind];
    ambience::speakers(!head);
}
void MarlowInstallControls(void) {
    static dispatch_once_t once;
    dispatch_once(&once,^{
        [NSNotificationCenter.defaultCenter addObserverForName:AVAudioSessionRouteChangeNotification object:nil
            queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification*){route();}];
        route();
    });
    UIWindow* window=(__bridge UIWindow*)sapp_ios_get_window();
    UIView* root=window.rootViewController.view;
    if (!root || overlay) return;
    overlay=[[MRFreeRoamControls alloc] initWithFrame:root.bounds];
    [root addSubview:overlay];
    [overlay refresh:MarlowGetState()];
}
int MarlowSafeArea(float edges[4]) {
    UIWindow* window=(__bridge UIWindow*)sapp_ios_get_window();
    if (!window) return 0;
    const UIEdgeInsets s=window.safeAreaInsets;
    edges[0]=s.top;edges[1]=s.right;edges[2]=s.bottom;edges[3]=s.left;
    return 1;
}
float MarlowReadOption(MarlowOption key, float fallback) {
    return [MRPreferences read:(uint32_t)key fallback:fallback];
}
void MarlowWriteOption(MarlowOption key, float value) {
    [MRPreferences write:(uint32_t)key value:value];
    [overlay reloadPreferences];
}
int MarlowTiltAvailable(void) {
    if (overlay) return overlay.tiltAvailable;
    static const bool available = [CMMotionManager new].deviceMotionAvailable;
    return available;
}
void MarlowSampleControls(float dt) { [overlay sample:dt]; }
void MarlowCancelControls(void) { [overlay releaseInputs]; }
void MarlowRefreshControls(MarlowState state) {
    if (!overlay) MarlowInstallControls();
    [overlay refresh:state];
}
void MarlowRemoveControls(void) {
    [overlay releaseInputs];
    [overlay removeFromSuperview];
    overlay=nil;
}
#endif
