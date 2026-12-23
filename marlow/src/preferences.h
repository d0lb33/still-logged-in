#pragma once
#ifdef __cplusplus
extern "C" {
#endif
typedef enum MarlowOption {
    PrefLook, PrefInvert, PrefSteady, PrefTapDoors, PrefSprint, PrefSteering,
    PrefFeel, PrefMiles, PrefSound, PrefCaptions, PrefHaptics, PrefBrightness,
    PrefPicture, PrefStats, PrefNorth, PrefCount
} MarlowOption;
float MarlowReadOption(MarlowOption key,float fallback);
void MarlowWriteOption(MarlowOption key,float value);
void MarlowShareLog(void);
const char* MarlowFrameText(void);
int MarlowHot(void);
void MarlowReviewQuality(void);
int MarlowTiltAvailable(void);
#ifdef __cplusplus
}
#endif
