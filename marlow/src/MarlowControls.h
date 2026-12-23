#pragma once
#include <stdint.h>

// Shared values for the portable renderer and native control hosts. Colours
// are unpremultiplied RGBA, dimensions are in logical points.
#define MARLOW_SURFACE 0x191c24ceu
#define MARLOW_SURFACE_TOP 0x353944d8u
#define MARLOW_EDGE 0xffffff38u
#define MARLOW_TYPE 0xfff6eaffu
#define MARLOW_ACCENT 0xffc585ffu
#define MARLOW_POSITIVE 0x169964ffu
#define MARLOW_NEGATIVE 0xe34547ffu
#define MARLOW_HIT 50
#define MARLOW_PRESS 0.955f
#define MARLOW_RELEASE_SECONDS 0.18f
