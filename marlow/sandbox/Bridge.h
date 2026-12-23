
#import <Metal/Metal.h>
#import <QuartzCore/CAMetalLayer.h>

NS_ASSUME_NONNULL_BEGIN
#ifdef __cplusplus
extern "C" {
#endif

// Physical units match the studio panel. The renderer owns all GPU state.
typedef struct {
    float time, delta, azimuth, elevation, distance, zoom;
    int light;
    float bright, warm, lampAzimuth, lampElevation, wet, lips, head;
    bool jules, glasses, old, lookAtMe, idle, scripted;
} StudioPose;

bool StudioStart(id<MTLDevice> device);
void StudioStop(void);
void StudioWaitForFrames(void);
// Samples have 65 channels, overrides have the 60 shape weights.
// Pass a drawable for live preview, nil to wait for an offscreen export.
void StudioPicture(StudioPose pose, const float *samples, const float *overrides,
                   id<MTLTexture> target, id<CAMetalDrawable> _Nullable drawable);

#ifdef __cplusplus
}
#endif
NS_ASSUME_NONNULL_END
