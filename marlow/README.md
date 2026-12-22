# Marlow Free Roam

A first-person C++17 sandbox on the original 28-block harbor map. You start by the yellow door next to the bakery, opposite the Marlow, with the Halden just to your left. Take the car up Signal Hill, head down past the cannery and park by the theater. You can also cover the streets on foot.

The sandbox covers exterior exploration. The apartment and theater interiors, story interactions, characters and save system remain outside this build. It resets to the quay on launch. Traffic follows authored roads and signal timing. The Halden has a working instrument cluster, cabin lighting, steering, radio controls and synchronized wipers. Its three mirrors share a live rear camera in the cabin, so traffic moves in them but the angles are approximate.

## Rain and reflections

Walk into the street facing the Marlow and look down at the reflected lettering. Walk under the awning to see runoff around its curved edge. In the car, change to the cabin camera, drive past the theater, and look left as you pass. Larger drops merge and run along the side glass while the blades clear the windshield.

- [Storm](shaders/street.glsl) draws wind-driven sheets of rain. A 12 m patch near the camera uses 9,216 timed cells. Each cell shares a landing point and time between the falling drop, its splash, and its ripple. The ground shader fades to cheaper disturbance farther away. The roof map, marquee edge, streetlights and headlights control shelter and lighting.
- [Puddles](src/pond.cpp) keep a moving 24 m simulation around the player. Footfalls and tire contacts disturb the surface. Flow follows slopes and gutters. [Spray](src/atmosphere.cpp) also follows the car and nearby traffic.
- [Glass](src/glass_water.hpp) tracks beads and trails on each pane in millimeters. Wiper sweeps follow the two modeled blades. Refraction uses the previous resolved image and nearby panoramas at the edges.
- The renderer draws a reflected view of the city for level roads. Ultra also traces short rays against a precomputed half-meter grid of wall distances, heights and terrain. [Local reflections](shaders/local_rays.glsl) adjust the view into nearby panoramas using those hits. This gives wet paint, glass and sloping streets reflections outside the current view. The grid approximates the buildings. Thin props and moving cars can be absent in these lookups. This technique uses regular shaders and requires no hardware ray tracing.

## Play

| Action | Mac or Windows | iPhone and iPad |
| --- | --- | --- |
| Walk or steer | WASD, Shift to run | Drag left of center. Push fully to sprint or hold Sprint with a shorter push |
| Look | Click to capture the mouse, Esc to release, or use arrow keys | Drag on the right |
| Enter or exit | E beside the car or when stopped | Get in by the car, walking icon when stopped |
| Accelerate and brake | W and S | Right pedals. Slide up for more, down for less, or across to switch |
| Reverse | Keep holding S after stopping | Keep holding the shorter pedal after stopping |
| Handbrake, horn | Space, H | Hold the parking brake or horn button |
| Chase, cabin, bonnet | V | Camera button |
| Radio | Q | Radio button |
| Route | M, then click a road. Scroll to zoom | Tap the round map, pinch to zoom, drag to pan and tap a road |
| Return to the quay | R | Settings → Return to the quay |
| Full screen | F | Automatic |

Mac also has native **Drive** and **Navigate** menus with destinations and a command to locate the car. The map pauses the simulation. A gold line follows the shortest road route and updates when you take another turn. It clears on approach. The red dot marks the theater and the blue dot marks your parked car.

### iPhone controls and performance logs

The floating stick starts wherever your left thumb lands. A short drag walks. Full travel (52 points) ramps up to 4.05 m/s. Holding **Sprint** lets you reach the same speed without pushing that far. Drag with the other thumb to look.

In the car, slide your left thumb sideways to steer. Gas is the tall pedal on the right. The brake sits just to its left. A touch starts at 58% pressure. Both pedals respond to vertical movement, and you can slide directly between them. Open the gear menu to select slide, tilt or two-button steering and adjust steering speed. Tilt calibrates when you enter the car. Controls release on interruption or when you open the map.

- **Settings → Graphics** selects Ultra (the initial setting) or Balanced. The choice persists on iPhone. Ultra allows up to 2,880 pixels on the long edge and 3.9 million scene pixels. Balanced caps the long edge at 1,560 and the area at 1.6 million pixels, reduces reflection resolution and spray, and skips local rays. On Mac, toggle **Ultra Graphics** in the menu.
- When iOS reports serious or critical thermal pressure, the renderer uses Balanced until the state returns to nominal. **Graphics · Cooling** indicates the override. The **graphics** column of the Metal log reports the active setting.
- **Settings → Show measurements** displays FPS, 90th-percentile GPU frame time in milliseconds, render scale, iOS thermal state and Metal memory in MB.
- **Settings → Share Metal log** exports a CSV snapshot of the current session. The game keeps recording locally while you play. The five latest sessions are available under **Files → On My iPhone → Free Roam → Metal Logs**.
- The first six columns match the Swift heat test. Filter on `event=sample` for one row per second. Separate rows mark interruptions, thermal changes, exports and memory warnings. Late frames are counted cumulatively using the original 60 fps threshold. The file also records battery, charging, brightness, device model, OS, process footprint, camera mode, speed and in-game street. Heat values are iOS thermal categories. No temperature in degrees is inferred.

## Browser build

Run `tools/web.sh --verify` after preparing the city. Serve `build/web` over HTTP or HTTPS and choose **Enter city**. The browser runs the shared C++ game with WebAssembly, WebGL 2 and Web Audio. Desktop controls follow the table above. Press **G** to switch between Ultra and Balanced. On a touchscreen, use the left side to walk or steer, the right side to look and the on-screen controls to drive. Tap the minimap to plan a route.

The first transfer includes the full collision map, distant city, audio, weather and four nearby detailed blocks. High-detail streets stream as you approach them. The current city needs about 334 MiB to start on desktop and 212 MiB on a phone. See [browser setup and tests](platforms/PORTS.md#web) for build tools, caching and hosting.

## Apple builds

Use an Apple silicon Mac, Xcode with the iOS and macOS SDKs, XcodeGen and a Python 3 environment with NumPy, Pillow and Matplotlib. Run from this directory. The first cook fetches a checksum-verified, pinned sokol-shdc executable or accepts an existing path via SHDC.

The original baked city is required. The default source is the sibling checkout at `../../Still Logged In/game3d/packs/city`. Set CITY_PACK to an alternate complete directory with tiles, things, materials, terrain and street geometry. The scripts only read that directory. The illustrated maps, audio and hero textures come from this worktree's game3d and benchmark folders. Set COOK_PYTHON if the local Python path differs from /opt/miniconda3/bin/python3.

```sh
tools/prepare.sh
tools/apple.sh
open build/free-mac/Build/Products/Release/Marlow.app
tools/package.sh
```

- Prepare again after asset changes. The cook uses offline Swift/Metal for original ASTC textures and Apple audio tools for source recordings.
- `tools/apple.sh` regenerates shaders, stages only mobile texture levels for iOS and generates the Xcode project. Use `mac` or `ios` for a single target.
- The Mac app is locally signed for Apple silicon, macOS 14+. The device build targets arm64 iOS/iPadOS 17+. Sign the IPA before installation. Use the independent bundle identifier `com.stillloggedin.marlow.freeroam` or another ID distinct from the main game and the street prototype.
- `tools/package.sh` needs both Apple targets. It verifies platform, signature state, content and archive integrity. Outputs are grouped by build number, currently `build/releases/FreeRoam-04/`. Add `--all` after building [Windows and Android](platforms/PORTS.md) to include the Windows player and test APK.
- All runtime data is local. A complete build uses several GB of temporary space.

## Native UI boundary

[The C header](src/MarlowBridge.h) exposes the game state and commands with plain types and C linkage. [AppleControls.mm](src/AppleControls.mm) mounts the [Swift UIKit overlay](src/ios/FreeRoamControls.swift) and samples the [original Swift driving controls](src/ios/DriveControls.swift) before simulation. Swift calls the engine through [ControlsBridge.h](src/ios/ControlsBridge.h). The [AppKit menus](src/MacControls.mm) use Objective-C++. The artwork, minimap and route overlay draw on the same render surface on each platform.

The host reads a copied MarlowState and invokes MarlowInput for buttons, pedals and axes on the game thread. Send zero on release or cancellation. MarlowLook accepts deltas, MarlowDestination takes world metres east and north, and MarlowClearInput releases held controls on interruption. The engine owns player position, camera, collision and simulation. A host with a separate UI thread should marshal commands onto the game thread and publish snapshots back. No renderer or platform object crosses this interface. The Swift import check is in [BridgeCheck.swift](tests/BridgeCheck.swift).

## Testing

```sh
tools/bridge-test.sh
tools/controls-test.sh
tools/diagnostics-test.sh --gpu
tools/pond-test.sh
tools/test.sh
tools/test.sh mobile
tools/tour.sh --full
tools/tour.sh --full --desktop
tools/smoke.sh
tools/weather-tour.sh
```

The offscreen Mac Catalyst test checks the actual UIKit views at six phone sizes and orientations with a mock engine and no tilt sensor. It replays simultaneous steering and pedal gestures and verifies commands across the bridge. The diagnostics test checks sample windows, snapshots, log rotation and, with `--gpu`, timestamps from real Metal command buffers. The C++ control tests cover driver entry, camera changes, steering, automatic transmission, parking, collisions, exit and walking up to the doors. The short circuit runs at 30, 60 and 120 simulation steps per second. A separate traffic test checks routes and car poses. The capture tests use the production renderer on Mac Metal and write images in build. Each capture run replaces its previous images.

The glass test checks drop merging, airflow, wiper clearance and bounded storage. The Metal pond test measures water displacement, moving rings and foam after footsteps and vehicle crossings at both resolutions. The capture tests switch between Balanced and Ultra during a live session.

`tools/weather-tour.sh` replays a walk and drive at a fixed 30 Hz. It writes 300 PNGs and a synchronized stereo mix into `build/weather-frames`. Use `--preview` to keep just twelve sample frames in `build/weather-preview`. The result is a visual regression clip. Frame timing excludes the cost of saving images and gives no device performance measurements.

```sh
ffmpeg -framerate 30 -i build/weather-frames/frame-%04d.png \
    -f f32le -ar 44100 -ac 2 -i build/weather-frames/game.f32 \
    -c:v libx264 -crf 15 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart build/Marlow-Rain.mp4
```

The extended tour samples three frames per simulated second over about 2 km. It checks that all 28 detailed blocks appear, the cache stays bounded and all three views work across both orientations. This repeatable tour excludes traffic. To exercise the staged phone assets, copy build/tour into build/mobile after the Apple build and run it there with `--full`. The smoke test launches the real Mac app, enters the car, drives with traffic, switches camera and radio, opens and closes the map, then exits. Mobile settings on macOS do not establish device frame rates, touch feel or thermals.

## Engine layout

- [Drive](src/drive.cpp) and [Roads](src/roads.cpp) handle movement, wheel physics, collision fields, traffic and route planning. World coordinates are metres, Z up, yaw clockwise from north.
- [Blocks](src/blocks.cpp) reads distant geometry once. Detailed meshes, lighting and shared materials stream from disk on demand. The loader looks ahead 1.6 seconds and uploads on the render thread. Detail residency caps are eight on mobile and twelve on desktop. The renderer culls individual material groups by bounds and visibility.
- [Renderer](src/renderer.cpp) and [Vehicles](src/vehicles.cpp) share the HDR scene, reflections and camera. GLSL is translated to Metal, D3D11 and GLES 3 sources. Android needs renderable and filterable float buffers. [Sokol](https://github.com/floooh/sokol/tree/31978f3d7ab41157be054b6864322a51658ed9cd) supplies the graphics, windowing and audio APIs. Its headers and license are vendored in third_party, alongside the DejaVu font license.
- [Audio](src/ambience.cpp) mixes the engine, weather, tires, traffic, location sounds and two radio stations. FM tracks are compact mono versions of the original programs.
