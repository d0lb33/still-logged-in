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
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <CoreFoundation/CoreFoundation.h>
#elif defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#elif defined(__ANDROID__)
#include <android/asset_manager.h>
#include <atomic>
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
static std::atomic<bool> plain{false};
void plainPictures(bool on) { plain = on; }
Bytes readAsset(const char* name) {
    auto* manager = static_cast<AAssetManager*>(const_cast<void*>(sapp_android_get_asset_manager()));
    if (!manager) return {};
    AAsset* file = nullptr;
    if (plain) file = AAssetManager_open(manager, (std::string("content/plain/") + name).c_str(), AASSET_MODE_STREAMING);
    if (!file) file = AAssetManager_open(manager, (std::string("content/") + name).c_str(), AASSET_MODE_STREAMING);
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

#if !defined(__ANDROID__)
void plainPictures(bool) {}
#endif

AssetView::AssetView(const char* name) {
#if defined(__APPLE__)
    const int file = ::open((contentDir() / name).c_str(), O_RDONLY | O_CLOEXEC);
    struct stat info {};
    if (file >= 0 && ::fstat(file, &info) == 0 && info.st_size > 0 && info.st_size <= kLimit) {
        void* p = ::mmap(nullptr, size_t(info.st_size), PROT_READ, MAP_PRIVATE, file, 0);
        if (p != MAP_FAILED) {
            held = p;
            at = static_cast<const unsigned char*>(p);
            count = size_t(info.st_size);
        }
    }
    if (file >= 0) ::close(file);
#elif defined(__ANDROID__)
    // Stored in the package as it is (tools/android-test.sh), so that this maps it as well.
    if (auto* manager = static_cast<AAssetManager*>(const_cast<void*>(sapp_android_get_asset_manager()))) {
        if (auto* file = AAssetManager_open(manager, (std::string("content/") + name).c_str(), AASSET_MODE_RANDOM)) {
            const auto n = AAsset_getLength64(file);
            const void* p = !AAsset_isAllocated(file) && n > 0 && n <= kLimit ? AAsset_getBuffer(file) : nullptr;
            if (p && !AAsset_isAllocated(file)) {
                held = file;
                at = static_cast<const unsigned char*>(p);
                count = size_t(n);
            } else AAsset_close(file);
        }
    }
#endif
    if (!held) {
        copy = readAsset(name);
        at = copy.data();
        count = copy.size();
    }
}
AssetView::~AssetView() {
    if (!held) return;
#if defined(__APPLE__)
    ::munmap(held, count);
#elif defined(__ANDROID__)
    AAsset_close(static_cast<AAsset*>(held));
#endif
}
