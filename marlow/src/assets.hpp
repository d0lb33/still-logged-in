#pragma once
#include <cstddef>
#include <utility>
#include <vector>

// All platforms consume the same immutable, flat street package.
std::vector<unsigned char> readAsset(const char* name);

// The browser unpacks what belongs together when somebody asks for it, and says
// when all of it can be read. Until then the game does without. Elsewhere it is there.
#if defined(__EMSCRIPTEN__)
bool prepareBlock(const char* name);
#else
inline bool prepareBlock(const char*){return true;}
#endif

// A file looked at where it lies, without a copy in memory: the system fetches the pages that are touched
// and may drop them again. Where a file can not be mapped it is read whole.
class AssetView {
public:
    AssetView()=default;
    explicit AssetView(const char* name);
    AssetView(AssetView&& o) noexcept {swap(o);}
    AssetView& operator=(AssetView&& o) noexcept {AssetView t(static_cast<AssetView&&>(o));swap(t);return *this;}
    ~AssetView();
    const unsigned char* data() const {return at;}
    size_t size() const {return count;}
    bool mapped() const {return held!=nullptr;}
private:
    void swap(AssetView& o) {
        std::swap(at,o.at);std::swap(count,o.count);std::swap(held,o.held);copy.swap(o.copy);
    }
    const unsigned char* at=nullptr;
    size_t count=0;
    void* held=nullptr;                 // what has to be given back
    std::vector<unsigned char> copy;
};

// An Android phone which can not read compressed pictures takes the plain ones that lie beside them.
void plainPictures(bool);
