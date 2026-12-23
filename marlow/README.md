# Marlow · The Last Showing

**Frozen since 2026-12-23, matching Swift Build 13.** How to start again, and what still differs: [platforms/FROZEN.md](platforms/FROZEN.md).
What the Swift game can take over from here: [platforms/NOTES-FOR-SWIFT.md](platforms/NOTES-FOR-SWIFT.md).

**Voicemail** is the opening episode of The Last Showing. Begin in the parked Halden on closing night. Follow the calls, explore the Marlow, listen to the recording and choose how to handle the drive with Sam. The phone, doors, recording and dialogue respond to your actions. Pause for a hint about what to try next.

Choose **Begin** or **Continue** for the story (Enter), or **Explore the city** (X) for the 28-block free roam. Exploring leaves the story checkpoint intact. **Start over** asks for confirmation. Story progress saves at checkpoints in the app’s Library/Application Support/Marlow folder on Apple platforms, LocalAppData/Marlow on Windows and private app storage on Android. Browsers use local storage under `marlow.voicemail.1` for the current origin. Set `MARLOW_SAVE_DIR` on desktop to isolate a test run.

The shared C++17 runtime handles the story, movement, voice timing, film grading, 3D characters and world. Traffic follows authored roads and signal timing. The Halden has a working cluster, opening window, cabin light, radio and synchronized wipers. Each of its three mirrors shows what the driver would see in that glass, the inside of the car included. One is drawn again every second picture.

## Story controls

| Action | Keyboard | Touch or mouse |
| --- | --- | --- |
| Inspect or use | E | Tap the object or its dot. Drag a door handle to swing it |
| Rotate a held item | Move the mouse while captured | Drag across the item. Tap again to put it back |
| Zoom in a room | Scroll | Pinch with two fingers on the look side |
| Open or put away the phone | P | Phone or close button |
| Call or hang up | C | Tap the call controls |
| Answer, call or wind down the window when prompted | Enter | Tap the prompt |
| Toggle the torch | T | Torch button |
| Listen or jump between sounds | Space, left and right arrows | Drag either waveform or use playback buttons |
| Choose a reply or evidence | Number keys | Tap an option |
| Close, release pointer or pause | Esc | Close or Pause |
| Reload story checkpoint | R | Settings → Reload checkpoint on iOS |

## Rain and reflections

Walk into the street facing the Marlow and look down at the reflected lettering. Walk under the awning to see runoff around its curved edge. In the car, change to the cabin camera, drive past the theater, and look left as you pass. Larger drops merge and run along the side glass while the blades clear the windshield.

- [Headlamps](shaders/headlamps.glsl): while the player's lamps burn, a 1024 by 1024 depth picture taken from between them decides where their light stops: blocks, posts, other cars, loose things and people, as in the Swift game. It is given back a few seconds after they go out.
- [Storm](shaders/street.glsl) draws wind-driven sheets of rain. [Atmosphere](src/atmosphere.cpp) keeps the drops that land near you, as many as the governor allows, and throws each one again where you look. A depth picture from straight above, 38 m wide, says what each one meets first: ground, step, wall, grass, car or person. It splashes there, and nothing falls under a roof or into the car. Drops on water also leave ripples in a 12 m patch near the camera, and the ground shader fades to cheaper disturbance farther away. Streetlights and headlights light them.
- [Puddles](src/pond.cpp) keep a moving 24 m simulation around the player. Footfalls and tire contacts disturb the surface. Flow follows slopes and gutters. [Spray](src/atmosphere.cpp) also follows the car and nearby traffic.
- [Glass](src/glass_water.hpp) tracks beads and trails on each pane in millimeters. Wiper sweeps follow the two modeled blades. Refraction uses the previous resolved image and nearby panoramas at the edges.
- The renderer draws a reflected view of the city for level roads. Ultra also traces short rays against a precomputed half-meter grid of wall distances, heights and terrain. [Local reflections](shaders/local_rays.glsl) adjust the view into nearby panoramas using those hits. This gives wet paint, glass and sloping streets reflections outside the current view. The grid approximates the buildings. Thin props and moving cars can be absent in these lookups. This technique uses regular shaders and requires no hardware ray tracing.

## Walking and driving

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
| Return to the quay in free roam | R | Settings → Return to the quay |
| Full screen | F | Automatic |

Mac also has native **Drive** and **Navigate** menus with destinations and a command to locate the car. The map pauses the simulation. A gold line follows the shortest road route and updates when you take another turn. It clears on approach. The red dot marks the theater and the blue dot marks your parked car.

### Shared menus and performance logs

The title, pause menu and settings are drawn in C++ on all platforms. Use Settings from the title screen or pause during play. Drag down from the top of a sheet to dismiss it. Preferences survive a story restart. On desktop and Android the game stores them next to the checkpoint, on the web in local storage, and on iOS in UserDefaults.

On desktop, web and Android, **Show measurements** displays frame rate, time per frame, render scale and picture quality. **Save frame log** exports up to 30 minutes of half-second samples to `Marlow-frames.csv`. The browser downloads it, desktop writes beside the checkpoint, and Android uses the app’s external files directory when available.

### iPhone controls and performance logs

Tap **Pause** for the current hint in the story, the map in free roam, or **Settings** in either mode. The opening car stays parked until you step outside. Follow the phone prompts and tap **Get out** when it appears.

On foot outdoors, tap the camera button to cycle through shoulder view, close orbit and first person. Stand still and drag on the right to orbit Jules. Indoor scenes stay in first person.

The floating stick starts wherever your left thumb lands. A short drag walks. Full travel (52 points) ramps up to 4.05 m/s. Indoors nobody runs: there it stays a walk, up to 1.75 m/s. Holding **Sprint** lets you reach the same speed without pushing that far. Drag with the other thumb to look.

In the car, slide your left thumb sideways to steer. Gas is the tall pedal on the right. The brake sits just to its left. A touch starts at 58% pressure. Both pedals respond to vertical movement, and you can slide directly between them. Open **Pause → Settings** to select slide, tilt or two-button steering and adjust steering speed. Tilt calibrates when you enter the car. Controls release on interruption or when you open the map.

- **Settings → Picture** offers Automatic, Sharpest, Balanced and Coolest. Coolest also limits rendering to 30 fps. Sharpest allows up to 2,880 pixels on the long edge and 3.9 million scene pixels. Balanced caps the long edge at 1,560 and the area at 1.6 million pixels, reduces reflection resolution and spray, and skips local rays. On Mac, toggle **Ultra Graphics** in the menu.
- On iPhone, Automatic starts at 85% scene resolution with half-size reflections. [MetalFX](src/enlarge.mm) enlarges the graded picture to the screen on iPhone and Mac. The simulator, Windows, Android and the web only stretch it, and so does the picture comparison with `PLAIN=1`. Once a second it reviews GPU time and missed frames. Sustained load reduces the scene scale, reflection size and rain budget, while the interface stays at native resolution. Low Power Mode and critical heat limit gameplay to 30 fps. The title, map, pause menu and idle phone also request 30 fps. Touching the phone returns to the gameplay rate.
- The in-game handset tracks taps and drags on the glass with Jules’s original reach data. On the landscape recording screen each thumb covers its own half. Rebuild older JUL2 character packs with `tools/episode.sh` on an authoring machine before deploying this version.
- **Settings → Show measurements** displays FPS, 90th-percentile GPU frame time in milliseconds, render scale, iOS thermal state, Metal memory, available memory, memory tier and current location.
- **Settings → Share Metal log** exports a CSV snapshot of the current session. The game keeps recording locally while you play. The five latest sessions are available under **Files → On My iPhone → Marlow → Metal Logs**.
- The first six columns match the Swift heat test. Filter on `event=sample` for one row per second. Separate rows mark interruptions, thermal changes, exports and memory warnings. Late frames are counted cumulatively against the active frame budget. Compare `tier` (0–5), `target_fps`, `mirror_percent` and `rain_budget` across the same route. The file also records battery, charging, brightness, device model, OS, process footprint, camera mode, speed and in-game street. Heat values are iOS thermal categories. No temperature in degrees is inferred.

## Browser build

Run `tools/web.sh --verify` after preparing the city. Serve `build/web` over HTTP or HTTPS and choose **Play**. The browser runs the shared C++ game with WebAssembly, WebGL 2 and Web Audio. Desktop controls follow the table above. Press **G** to switch between Ultra and Balanced. On a touchscreen, use the left side to walk or steer, the right side to look and the on-screen controls to drive. Tap the minimap to plan a route.

Choose **Highest**, **Standard** or **Light** before you play. Highest has every model and texture in full and is the default on computers. Standard keeps the same people and rooms with the smaller street textures of the iPhone game and is the default on touchscreens. Light has plainer strangers and a softer picture. The page remembers the choice. Settings > Picture works during play.

The first transfer includes the cast, interiors, dialogue, collision map, distant city, weather and four nearby detailed blocks. High-detail streets stream as you approach them. The web packer reports the initial download size for each preset. See [browser setup and tests](platforms/PORTS.md#web) for build tools, caching and hosting.

## Apple builds

Use an Apple silicon Mac, Xcode with the iOS and macOS SDKs, XcodeGen, FFmpeg and a Python 3 environment with NumPy, SciPy, Pillow and Matplotlib. Run from this directory. The first cook fetches a checksum-verified, pinned sokol-shdc executable or accepts an existing path via SHDC.

The initial asset cook needs a full checkout (about 5 GB). The finished art, voices and story files of `game3d/` are all in git since build 13. `tools/inputs.sh` freezes them in `build/input/game3d`; run it after each merge of main. Set `CITY_PACK` to the path to packs/city and optionally `STORY_ROOT` to the project containing the story and cast. The game reads the original files during cooking and bundles independent runtime copies. Set `COOK_PYTHON` if the environment differs from /opt/miniconda3/bin/python3.

```sh
tools/prepare.sh
tools/apple.sh
open build/free-mac/Build/Products/Release/Marlow.app
tools/package.sh
```

- Prepare again after asset changes. Use `tools/episode.sh --refresh` to refresh only the episode, cast and rooms. The cook uses offline Swift/Metal for original ASTC textures and Apple audio tools for source recordings.
- `tools/apple.sh` regenerates shaders, stages mobile city levels and complete character maps for iOS and generates the Xcode project. Use `mac` or `ios` for a single target.
- The Mac app is locally signed for Apple silicon, macOS 14+. The device build targets arm64 iOS/iPadOS 17+. Sign the IPA before installation. Use the independent bundle identifier `com.stillloggedin.marlow.freeroam` or another ID distinct from the main game and the street prototype.
- `tools/package.sh` needs both Apple targets. It verifies platform, signature state, content and archive integrity. Outputs are grouped by build number, currently `build/releases/Voicemail-05/`. Add `--all` after building [Windows and Android](platforms/PORTS.md) to include the Windows player and test APK.
- All runtime data is local. A complete build uses several GB of temporary space.

## Sam and Jules studio

Run `tools/sandbox.sh open` to build the separate Mac app in `build/sandbox/Sam.app`. Pick **Sam** or **Jules** under **Actor**. For a command-line capture, add `-who jules` to select Jules. Adjust the face controls, change the lighting, orbit the camera, play the included takes or export a still or dialogue clip. Custom **Say it** recording uses the original project’s configured voice service. Set `GAME3D` to that project if the studio moved. Playing and exporting bundled lines works offline.

`tools/sandbox.sh --compare` also needs an existing Swift People.app or Sam.app in the original game3d/build/sandbox. With ffmpeg and ffprobe on the path, it renders five stills and a synchronized 60 fps take under moving streetlights. Open `build/sandbox/Compare.html` to drag the split across each view or watch `build/sandbox/Sam-Swift-vs-CPP.mp4` with Swift on the left and C++ on the right. Run `python3 tests/face_lighting.py` with NumPy installed to compare brightness over the whole take. Pass `--previous path/to/cpp-drive.mp4` to include an earlier capture.

Both actors use two soft shadow maps, the original nine visibility coefficients for each skin vertex, and a two-pass diffusion filter scaled by the deformed skin's millimetres per texel. The regular mobile setting uses a 512² light map and Ultra uses 1024². Both keep the 4K material maps. The game skips the lighting passes when the head is outside both the camera and road reflection. Choose **Marlow marquee** in the studio to light Sam with the theater HDR panorama. The studio uses the same capture for the defocused backdrop and reflections. In the game, reflections use nearby façades and street panoramas, with the car windows controlling how much light enters the cabin.

For assets cooked before the eye and rain update, run `python3 tools/cook_characters.py --mesh-only "/path/to/game3d/packs/city"` once to include the visibility, tangent, tear film and rain trail data. The original packed face remains untouched. Regenerate staged mobile assets before running `tools/test_samtex.sh`.

For a local film export run

```sh
build/sandbox/Sam.app/Contents/MacOS/Sam -film s.clock build/sandbox/Sam-4K.mp4 -size 3840x2160 -light seat -round -22 -up 2 -zoom 1.25
build/sandbox/Sam.app/Contents/MacOS/Sam -film s.clock build/sandbox/Sam-Marlow.mp4 -size 1920x1200 -light marquee -round -6 -up -2 -zoom 1.25 -wet .7
```

The game and studio share the 60-channel rig, 4096×4096 skin maps, expressions, hair, glasses and wet skin. Ultra draws the entire groom within 2.5 m. Apple GPUs use the original ASTC blocks. The portable fallback preserves the texture dimensions and stores color in sRGB. Shape and crease data remain linear. The vendored Sokol changes enable ASTC 4×4 on Apple silicon Macs and native 6×6 material and HDR light layers on Apple GPU family 6 or newer. The portable theater uses RGBA maps, including full-size labels, 2048 light maps and 1024×512 reflection panoramas.

## Native UI boundary

[The C header](src/MarlowBridge.h) exposes the game state and commands with plain types and C linkage. [AppleControls.mm](src/AppleControls.mm) mounts the [Swift UIKit overlay](src/ios/FreeRoamControls.swift) and samples the [original Swift driving controls](src/ios/DriveControls.swift) before simulation. Swift calls the engine through [ControlsBridge.h](src/ios/ControlsBridge.h). The [AppKit menus](src/MacControls.mm) use Objective-C++. The artwork, minimap and route overlay draw on the same render surface on each platform.

The host reads a copied MarlowState and invokes MarlowInput for buttons, pedals and axes on the game thread. Send zero on release or cancellation. MarlowLook accepts deltas, MarlowDestination takes world metres east and north, and MarlowClearInput releases held controls on interruption. The engine owns player position, camera, collision and simulation. A host with a separate UI thread should marshal commands onto the game thread and publish snapshots back. No renderer or platform object crosses this interface. The Swift import check is in [BridgeCheck.swift](tests/BridgeCheck.swift).

### Adding a story control

Keep story rules in `episode.cpp`. [MarlowControls.h](src/MarlowControls.h) defines shared colors, press scale and release timing. The portable [button renderer](src/story_ui.cpp) draws the title, pause sheet, evidence and phones on every platform. It also draws gameplay controls on hosts without a native overlay. Give the control a stable action, label and icon. Use the original hit rectangle throughout the press animation.

For a new in-world action, add availability to `MarlowDialogue` and dispatch it through `MarlowChoose`. Check eligibility again at release. On iPhone, [StoryOverlay.swift](src/ios/StoryOverlay.swift) uses [CityOverlay.swift](src/ios/CityOverlay.swift) and native accessibility labels. Copy the strings returned by `MarlowGetDialogue` immediately on the game thread. Set `nativeHUD` only while the native overlay owns the in-world controls. Let touches on subtitles pass through to the camera.

Add the portable action to [handset.mm](tests/handset.mm) and check UIKit dispatch in [ControlsCheck.swift](tests/ControlsCheck.swift). The theater test walks the actual threshold, turns around, re-enters and checks continuous movement in both directions. Its captures are in `build/tour-story/entry-*.png`.

## Testing

With a cooked checkout, run the story checks from this directory. The Metal tours use private test saves under `build/tour-story` and produce screenshots containing spoilers.

```sh
tools/test_episode.sh
tools/test_quay.sh
tools/test_handset.sh
tools/test_samtex.sh
tools/test_tour.sh
MARLOW_TOUR_EARLY=1 MARLOW_TOUR_RELOAD=1 tools/test_tour.sh
MARLOW_TOUR_FERRY=1 tools/test_tour.sh
MARLOW_THRESHOLD=1 tools/test_tour.sh
MARLOW_TOUR_CRASHES=1 tools/test_tour.sh  # a crash every twenty seconds of the drive
```

The remaining checks exercise platform controls, logging, traffic and weather.

```sh
tools/bridge-test.sh
tools/controls-test.sh
tools/diagnostics-test.sh --gpu
tools/pond-test.sh
tools/parity-crash.sh
tools/parity-town.sh   # hours of driving, crashing, getting out and in, by both engines, and how often anything goes wrong
tools/parity-ride.sh   # five moments of a drive side by side in build/parity/b12-drive-*.jpg
tools/test.sh
tools/test.sh mobile
tools/tour.sh --full
tools/tour.sh --full --desktop
tools/smoke.sh
tools/weather-tour.sh
```

The offscreen Mac Catalyst test checks the actual UIKit views at eight phone and tablet layouts with a mock engine and no tilt sensor. It replays simultaneous steering and pedal gestures and verifies commands across the bridge. The diagnostics test checks sample windows, snapshots, log rotation and, with `--gpu`, timestamps from real Metal command buffers. The C++ control tests cover driver entry, camera changes, steering, automatic transmission, parking, collisions, exit and walking up to the doors. The short circuit runs at 30, 60 and 120 simulation steps per second. A separate traffic test checks routes and car poses. The capture tests use the production renderer on Mac Metal and write images in build. Each capture run replaces its previous images.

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
- [Blocks](src/blocks.cpp) reads distant geometry once. Detailed meshes, lighting and shared materials stream from disk on demand. The loader looks ahead 1.6 seconds and uploads on the render thread. iPhones keep every block within 75 m and drop it past 105 m, as Swift does; Mac and Windows 90 and 115 m. Android keeps at most eight unless the phone has much memory, the browser eight on phones and twelve on computers. The renderer culls individual material groups by bounds and visibility.
- Baked light is linear everywhere. A block has three pictures: light, age (red shades the colour, green shifts the roughness) and the direction the light leans. `h_*.tex` is the native game's own HDR ASTC, for chips that read it. `t_*.tex` is the same light plainly, half the size, as RGB9E5: exact to 0.05% where eight bits of logarithm were off by 5 to 10% at night. [pixels.hpp](src/pixels.hpp) lists the forms a `.tex` can have. Only the small far blocks, and the Marlow's front and the sky on phones without HDR ASTC, still hold a logarithm.
- [Renderer](src/renderer.cpp) and [Vehicles](src/vehicles.cpp) share the HDR scene, reflections and camera. GLSL is translated to Metal, D3D11 and GLES 3 sources. Android needs renderable and filterable float buffers. [Sokol](https://github.com/floooh/sokol/tree/31978f3d7ab41157be054b6864322a51658ed9cd) supplies the graphics, windowing and audio APIs. Its headers and license are vendored in third_party, alongside the DejaVu font license.
- [Audio](src/ambience.cpp) mixes the engine, weather, tires, traffic, location sounds and two radio stations. FM tracks are compact mono versions of the original programs.
- [Crash sounds](src/din.cpp) are made from what the metal does. `test_sound.sh --native` folds a car with the Swift engine and plays the same crash through both.
- [Shared sound engine](src/stage_sound.inl) mixes voices, engine loops, districts, reverb and the score. `tools/test_sound.sh --native` plays the same scenes through the Swift engine and compares them.
- [Car](src/motor.inl), [traffic](src/traffic.inl), [route guide](src/network.inl), [places](src/places.inl) and [loose things](src/loose.inl) follow the Swift city code. `tools/parity-city.sh` runs both side by side.
- Crashes follow the Swift code file by file: the [metal](src/crush.inl) that folds, [what it meets](src/smash.inl), [lamps, glass and steam](src/wreck.inl), [everybody else's cars](src/pileup.inl), [posts that give way](src/posts.inl) and [what lies about afterwards](src/shards.inl). [Ours](src/ours.inl) ties them to the player's car and fills [crash::scene](src/crash.hpp) for the renderer and `crash::sounds` for the audio. `tools/cook_crash.py` writes the shapes they need. `tools/parity-crash.sh` holds the numbers against the Swift benches, then crashes a car through the whole city and runs two hundred pile-ups. `tools/native-crash-tour.sh` prints the same tour from the Swift game. In a story, a car that gets nowhere for nine seconds is put back on the road.

The same-camera picture comparison is `tests/parity/swift.sh`, then `tests/parity/cpp.sh`, then `tests/parity/pairs.py`. Pictures and numbers go to `build/parity`. It reads what `tools/apple.sh` laid out for the phone and the Mac. `CONTENT=plain` reads the smaller plain pictures that Windows gets.

The rooms of the Marlow have theirs: `VIEWS=rooms.txt` before both scripts, then `python3 tests/parity/rooms.py` for the mean difference and colour of every view against the native game.

The hill's grass has its own views: `VIEWS=hill.txt`, with `tier=4` for a warm phone, and `SMALL=1` before `cpp.sh` for a phone with little memory. Such a phone ([means](src/means.hpp), and every browser on a touchscreen) reads only the front part of a block that says so in its last 12 bytes. Grass has its reach below zero in `t_*.bin` and ends sooner at the governor's lower levels.

What a crash does to the street is drawn by [felled](src/felled.cpp) (posts lifted out of their block's mesh, stubs, debris, marks on the road; cooked by `tools/cook_felled.py`) and [dark](src/dark.cpp) (lamps that are out). The baked light of a dead lamp is taken away with a depth atlas of six looks per lamp, made with the first damage; an undamaged city uses the old shaders. `tests/parity/cpp.sh damage NOTES OUT.png W H [mobile] [time=frames] [away]` draws one written-down crash and prints its memory and GPU time.

The eight-chapter case from the Swift title page ("The earlier version") is deliberately not part of this engine.
