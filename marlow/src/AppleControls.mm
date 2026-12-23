#import <TargetConditionals.h>
#if TARGET_OS_IOS
#import <UIKit/UIKit.h>
#import <CoreMotion/CoreMotion.h>
#include "sokol_app.h"
#import "ios/ControlsBridge.h"
#import "Marlow-Swift.h"

static MRFreeRoamControls* overlay;
void MarlowInstallControls(void) {
    UIWindow* window=(__bridge UIWindow*)sapp_ios_get_window();
    UIView* root=window.rootViewController.view;
    if (!root || overlay) return;
    overlay=[[MRFreeRoamControls alloc] initWithFrame:root.bounds];
    [root addSubview:overlay];
    [overlay refresh:MarlowGetState()];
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
