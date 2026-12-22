# The Marlow · C++ street prototype

The player starts across the street from the theater. Cross the road, walk up onto the pavement, look under the bulbs and turn around toward the bakery and waterfront. The playable space ends at the street boundaries and closed lobby doors. The distant blocks are scenery. There are no story interactions, driving or saves in this build.

| Input | Walk | Look | Other |
| --- | --- | --- | --- |
| Desktop | WASD, hold Shift to run | Click to capture the mouse, or use the arrow keys | Esc releases the mouse, R resets, F toggles full screen |
| Phone or tablet | Drag anywhere on the left half | Drag on the right half | Both touches work at once in portrait or landscape |

## Build on Apple silicon

Use Xcode with the macOS and iOS SDKs, XcodeGen and Python 3. Run from this directory. The initial cook uses Metal to read the game's original ASTC assets and afconvert for the street audio. The shader script fetches a pinned, checksum-verified copy of sokol-shdc on first use, or accepts an existing executable via SHDC.

```sh
tools/prepare.sh
tools/apple.sh
open build/mac/Build/Products/Release/Marlow.app
tools/package.sh
```

- Run `tools/prepare.sh` again after changing source assets. `tools/apple.sh` regenerates the shader header and Xcode project and accepts `mac` or `ios` to build just one app.
- The Mac target is ad hoc signed and targets Apple silicon on macOS 14+. The device target is unsigned for arm64 iOS/iPadOS 17+. Sign the IPA before installation. Its display name is **Marlow Walk** and its bundle ID is `com.stillloggedin.marlow.cpp`. Keep it distinct from the main game when signing.
- `tools/package.sh` checks the Apple binaries, signature state and resources, then writes a ZIP, IPA and SHA-256 manifest under `build/releases/`. Both Apple targets must already be built.
- For [Windows and Android](platforms/PORTS.md), reuse `build/content/` and `build/generated/street.glsl.h`. After cross-building both on Mac, use `tools/package.sh --all` to include the Windows ZIP and Android test APK. The Windows executable needs its adjacent content folder.

## Verification

```sh
tools/test.sh
tools/test.sh mobile
build/mac/Build/Products/Release/Marlow.app/Contents/MacOS/Marlow --smoke
```

The first two runs exercise movement, collision, curbs, focus and multi-touch, then capture seven views in `build/*.png` using the production renderer on Mac Metal. The mobile option selects the lower resolution budget, reduced particle count and 2× MSAA. Each run replaces the previous captures. The last command opens the real Mac app, holds forward for 90 simulated frames and quits. It should report about 2.39 metres forward along the street's Y axis. Run on devices separately to assess sustained performance, thermal load and touch feel.

## Implementation

- C++17 owns the camera, movement, sound mixer and rendering. [Sokol](https://github.com/floooh/sokol/tree/31978f3d7ab41157be054b6864322a51658ed9cd) provides windowing, input, audio and the graphics API. The vendored headers and license are in `third_party/sokol`. The Apple backend compiles as Objective-C. Swift is only used by the offline texture tool.
- `shaders/street.glsl` feeds Metal, D3D11 and GLES 3 from the same shader source. The world is drawn from the player and from a mirrored camera. The road distorts the reflection with animated ripples. Glass, rain, bloom and the film lookup finish the frame. Lighting on static surfaces comes from the original night, house and neon layers combined at cook time.
- `../benchmark/Assets` supplies the Marlow geometry, lighting and materials. `../game3d/audio` supplies rain and footsteps. `data/` holds a snapshot of the original street navigation and additional quay and skyline geometry. `data/place.json` documents the coordinate system, spawn and navigation constants used in `src/walk.cpp`.
- The prototype keeps all scene assets resident. The portable files take about 428 MiB uncompressed. Smaller device textures and streaming would help before expanding the walkable area. Android needs a GLES 3 driver with renderable, filterable floating-point color buffers.
