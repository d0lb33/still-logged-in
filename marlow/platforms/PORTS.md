# Web, Windows and Android

Run these commands from `marlow/` with CMake 3.22 or newer. First cook the assets on the Mac. If building on another machine, copy `build/content/`, `build/original/` and the entire `build/generated/` folder into the same paths there. The generated headers contain both HLSL 5 and GLSL ES 3 shaders.

## Every platform with one command

With Node 22 or later, on the Mac that cooks the assets:

```sh
node tools/lockstep/lockstep.mjs             # what is up to date, what is behind, and what this computer lacks
node tools/lockstep/lockstep.mjs make        # cook and build everything that is behind
node tools/lockstep/lockstep.mjs make web    # one platform, with what it is made from
```

It runs the scripts described below and in the [README](../README.md#apple-builds), in the right order and only where a file they read has changed. A platform whose tools are missing is left out, with the reason, and the others are still built. Activate the Python environment with NumPy first: `COOK_PYTHON` covers the cook, but CMake and some scripts take the `python3` they find. Output goes to `build/lockstep/logs`. Which platform is made from what stands in [lockstep.config.mjs](../lockstep.config.mjs); [the guide](../tools/lockstep/README.md) also explains how it tracks what the Swift game has that this engine does not.

A new `.cpp` file goes into `CMakeLists.txt`. The Xcode project takes all of `src/`, and `tools/win-cross.sh` reads the list from there.

## Web

Install Ninja and activate Emscripten. The build script also detects a local installation in `build/emsdk`. The following commands reproduce the tested compiler version in this checkout. The poster generator uses sips, ImageMagick or FFmpeg. Run the initial asset cook on a Mac as described in the [build instructions](../README.md#apple-builds).

```sh
git clone --depth 1 https://github.com/emscripten-core/emsdk.git build/emsdk
build/emsdk/emsdk install 7.0.5
build/emsdk/emsdk activate 7.0.5
tools/web.sh --verify
python3 -m http.server 8058 --bind 127.0.0.1 --directory build/web
```

Open [the local player](http://127.0.0.1:8058/). Use a browser with WebGL 2, floating-point color attachments, WebAssembly exception handling and gzip DecompressionStream. On desktop, click in the city for mouse look or use the arrow keys. The Controls dialog covers keyboard and touch input. Selecting **Play** starts the game and opens the story menu. Choose **Begin** for Voicemail or **Explore the city** for free roam.

To host the game, deploy only the files inside `build/web/`. Keep the four manifests under `assets/`. Serve `.wasm` as `application/wasm`. The player decodes the gzip payload of each `.pak` itself, so serve those bytes as ordinary binary files without a gzip Content-Encoding header. Pack filenames are content hashes and can be cached long term. Revalidate the player scripts, Wasm and manifests after updates. The client uses no virtual filesystem or shared memory.

`tools/pack_web.py` writes four manifests over shared packs. Computers read `manifest.json` (Highest) or `mobile.json` (Standard and Light), with plain pictures. Touchscreens with ASTC read `phone-full.json` or `phone.json`: `tools/squeeze_web.py` turns the pictures into 4x4 ASTC blocks, which take a quarter of the graphics memory. On computers whose browser samples HDR ASTC, the interiors use the original Metal light maps. The city's baked light comes as light in blocks to every browser that samples those, touchscreens too, and plainly as RGB9E5 to the others (`street+` and `t_*+` in the manifests). Android reads the same blocks where it reports `GL_KHR_texture_compression_astc_hdr`; Windows always gets RGB9E5.

A phone closes a tab that needs too much memory, without an error. So the page never unpacks everything:

- All packs of the launch are downloaded into the Cache API before **Play**. Without a cache, in a private window for example, they stay in memory compressed.
- `opening()` in `src/main.cpp` starts the game in six steps. Each step unpacks only its own files, and a file is dropped once the game has read it.
- `prepareBlock(name)` unpacks what is needed later: people close up, their clothes, broken cars, long sounds and streets. The game goes on without it until it is there. A failed transfer retries once, then again after 15 seconds.
- Voices and the recording are read a megabyte at a time around whatever plays (`src/narration.cpp`).

If a page dies while the game is opening, the next visit starts one detail step lower. On localhost and `*.ts.net` the page also requests `trace/...` paths, so the server log shows how far a device came. These requests return 404 by design.

With Node 22+ and Chrome installed, test all four pack profiles, interrupted transfers, revisits and the generated WebGL shaders. Set `CHROME` to override the browser path.

```sh
node tests/web-assets.mjs
node tests/webgl.mjs
```

## Windows

Use Visual Studio 2022 with the C++ desktop workload and Windows SDK.

```powershell
cmake -S . -B build/win -G "Visual Studio 17 2022" -A x64
cmake --build build/win --config Release
ctest --test-dir build/win -C Release --output-on-failure
.\build\win\Release\marlow.exe
```

Keep the `content` folder next to `marlow.exe`. Sokol uses Direct3D 11 and WASAPI.

### Cross-build from macOS

These commands install Zig into the local build directory and compile the x64 executable. If you already have Zig, set `ZIG` to the executable path and skip the install.

```sh
python3 -m pip install --target build/zig-tools --only-binary=:all: --no-deps ziglang==0.14.1
tools/win-cross.sh
```

For distribution, put `build/windows/marlow.exe` and the entire `build/content` folder in the same directory. The player loads `d3dcompiler_47.dll` at runtime to compile the HLSL shaders.

## Android

The APK runs a single native library through Android's `NativeActivity`. It uses OpenGL ES 3 and AAudio. Set `ANDROID_NDK_HOME` to your NDK folder, `ANDROID_HOME` to the SDK root and `KEYSTORE` to an existing Android signing keystore. Use a POSIX shell with Python 3, Ninja, zip and a JDK available. Adjust the two SDK paths below to match installed versions.

```sh
cmake -S . -B build/droid -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-26 -DANDROID_STL=c++_static
cmake --build build/droid

bt="$ANDROID_HOME/build-tools/36.1.0"
jar="$ANDROID_HOME/platforms/android-36.1/android.jar"
"$bt/aapt2" link -I "$jar" --manifest platforms/droid/AndroidManifest.xml \
  -A build/droid/assets --no-compress -o build/droid/base.apk
(cd build/droid && zip -0 -X base.apk lib/arm64-v8a/libmarlow.so)
"$bt/zipalign" -f -P 16 4 build/droid/base.apk build/droid/aligned.apk
"$bt/apksigner" sign --ks "$KEYSTORE" --out build/droid/marlow.apk build/droid/aligned.apk
"$bt/apksigner" verify build/droid/marlow.apk
"$ANDROID_HOME/platform-tools/adb" install -r build/droid/marlow.apk
```

For an x86-64 emulator, use `x86_64` in both ABI paths and configure a separate build directory. CMake runs `tools/stage_mobile.py` to place the mobile payload in `assets/content/` for `AAssetManager`. Keep the signed package under 2 GiB. The uncompressed desktop directory exceeds that limit.

### Local Android test package on a Mac

With the Android SDK, NDK, CMake, Ninja, zip and JDK installed, set `ANDROID_NDK_HOME`, `ANDROID_HOME` and `JAVA_HOME` as needed. The script defaults to NDK r30 under `build/ndk`, the SDK in `~/Library/Android/sdk`, and Android Studio's bundled JDK. It expects SDK platform 36.1 and build-tools 36.1.0.

```sh
tools/android-test.sh
```

This builds, aligns, signs and checks `build/droid/marlow-arm64-debug.apk` using a disposable test key. Each run generates a different key, so a previous test installation may need to be uninstalled before installing the next one. Use a stable key with the manual steps above for upgrades.

To compile and link the generated GLES programs on macOS with the Android emulator's ANGLE and SwiftShader libraries, run `python3 tests/check_gles.py` and `python3 tests/check_gles.py swift`. Neither launches the Android application.
