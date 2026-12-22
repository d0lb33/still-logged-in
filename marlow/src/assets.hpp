#pragma once
#include <vector>

// All platforms consume the same immutable, flat street package.
std::vector<unsigned char> readAsset(const char* name);
