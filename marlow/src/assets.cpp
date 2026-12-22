#include "assets.hpp"
#include <cstdint>
#include <string>
#if defined(__EMSCRIPTEN__)
#include <emscripten.h>
#else
#include <filesystem>
#include <fstream>
#endif
#if defined(__APPLE__)
#include <CoreFoundation/CoreFoundation.h>
#elif defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#elif defined(__ANDROID__)
#include <android/asset_manager.h>
#include "sokol_app.h"
#endif

using Bytes = std::vector<unsigned char>;
constexpr std::int64_t kLimit = 128 * 1024 * 1024;

#if defined(__EMSCRIPTEN__)
// Query the size, allocate in C++, then get the current heap view in JS.
// The vector allocation can grow Wasm memory and replace that view.
EM_JS(int, browserAsset, (const char* name, unsigned char* out, int size), {
    return globalThis["MarlowAssets"]["read"](UTF8ToString(name), HEAPU8, out, size);
});
EM_JS(int, browserBlockReady, (const char* name), {
    return globalThis["MarlowAssets"]["blockReady"](UTF8ToString(name)) ? 1 : 0;
});
bool prepareBlock(const char* name) { return browserBlockReady(name) != 0; }

Bytes readAsset(const char* name) {
    const int n = browserAsset(name, nullptr, 0);
    if (n <= 0 || n > kLimit) return {};
    Bytes data(static_cast<size_t>(n));
    if (browserAsset(name, data.data(), n) != n) return {};
    return data;
}
#elif defined(__ANDROID__)
Bytes readAsset(const char* name) {
    auto* manager = static_cast<AAssetManager*>(const_cast<void*>(sapp_android_get_asset_manager()));
    if (!manager) return {};
    auto* file = AAssetManager_open(manager, (std::string("content/") + name).c_str(), AASSET_MODE_STREAMING);
    if (!file) return {};
    auto n = AAsset_getLength64(file);
    Bytes data;
    if (n > 0 && n <= kLimit) {
        data.resize(static_cast<size_t>(n));
        for (size_t i = 0; i < data.size();) {
            int got = AAsset_read(file, data.data() + i, data.size() - i);
            if (got <= 0) { data.clear(); break; }
            i += size_t(got);
        }
    }
    AAsset_close(file);
    return data;
}
#else
namespace fs = std::filesystem;
static fs::path contentDir() {
#if defined(__APPLE__)
    if (auto bundle = CFBundleGetMainBundle()) {
        if (auto url = CFBundleCopyResourcesDirectoryURL(bundle)) {
            UInt8 buf[4096] = {};
            auto ok = CFURLGetFileSystemRepresentation(url, true, buf, sizeof buf);
            CFRelease(url);
            if (ok) {
                auto dir = fs::path(reinterpret_cast<char*>(buf)) / "content";
                if (fs::is_directory(dir)) return dir;
            }
        }
    }
#elif defined(_WIN32)
    wchar_t exe[32768] = {};
    DWORD count = GetModuleFileNameW(nullptr, exe, 32768);
    if (count && count < 32768) return fs::path(exe).parent_path() / "content";
#endif
    return "content";
}

Bytes readAsset(const char* name) {
    static const auto dir = contentDir();
    std::ifstream in(dir / name, std::ios::binary | std::ios::ate);
    if (!in) return {};
    const std::int64_t n = in.tellg();
    if (n <= 0 || n > kLimit) return {};
    Bytes result(static_cast<size_t>(n));
    in.seekg(0);
    if (!in.read(reinterpret_cast<char*>(result.data()), n)) return {};
    return result;
}
#endif
