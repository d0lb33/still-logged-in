#pragma once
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
