#pragma once
#include <vector>

// All platforms consume the same immutable, flat street package.
std::vector<unsigned char> readAsset(const char* name);

#if defined(__EMSCRIPTEN__)
// Request both files of a detailed block. False keeps its far mesh visible.
bool prepareBlock(const char* name);
#endif
