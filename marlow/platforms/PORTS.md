# Windows and Android

Run these commands from `marlow/` with CMake 3.22 or newer. First cook the assets on the Mac. If building on another machine, copy `build/content/` and the entire `build/generated/` folder into the same paths there. The generated headers contain both HLSL 5 and GLSL ES 3 shaders.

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

The APK runs a single native library through Android's `NativeActivity`. It uses OpenGL ES 3 and AAudio. Set `ANDROID_NDK_HOME` to your NDK folder, `ANDROID_HOME` to the SDK root and `KEYSTORE` to an existing Android signing keystore. Use a POSIX shell with Ninja, zip and a JDK available. Adjust the two SDK paths below to match installed versions.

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

For an x86-64 emulator, use `x86_64` in both ABI paths and configure a separate build directory. CMake stages the files in `assets/content/` so the same asset names work through `AAssetManager`.

### Local Android test package on a Mac

With the Android SDK, NDK, CMake, Ninja, zip and JDK installed, set `ANDROID_NDK_HOME`, `ANDROID_HOME` and `JAVA_HOME` as needed. The script defaults to NDK r30 under `build/ndk`, the SDK in `~/Library/Android/sdk`, and Android Studio's bundled JDK. It expects SDK platform 36.1 and build-tools 36.1.0.

```sh
tools/android-test.sh
```

This builds, aligns, signs and checks `build/droid/marlow-arm64-debug.apk` using a disposable test key. Each run generates a different key, so a previous test installation may need to be uninstalled before installing the next one. Use a stable key with the manual steps above for upgrades.

To compile and link the generated GLES programs on macOS with the Android emulator's ANGLE and SwiftShader libraries, run `python3 tests/check_gles.py` and `python3 tests/check_gles.py swift`. Neither launches the Android application.
