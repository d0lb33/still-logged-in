cmake_minimum_required(VERSION 3.22)
project(Marlow LANGUAGES C CXX)

if(NOT ANDROID AND NOT EMSCRIPTEN)
    include(CTest)
    if(BUILD_TESTING)
        add_executable(walk_test tests/walk_test.cpp src/walk.cpp)
        target_compile_features(walk_test PRIVATE cxx_std_17)
        add_test(NAME street_walk COMMAND walk_test "${CMAKE_CURRENT_SOURCE_DIR}/data/nav.bin")
    endif()
endif()

if(EMSCRIPTEN)
    add_executable(marlow)
    target_compile_definitions(marlow PRIVATE SOKOL_GLES3)
    # Asset I/O goes straight from streamed ArrayBuffers into C++ storage.
    # Keep browser callbacks alive after sokol_main registers its frame loop.
    target_compile_options(marlow PRIVATE "$<$<COMPILE_LANGUAGE:CXX>:-fwasm-exceptions>")
    target_link_options(marlow PRIVATE
        -fwasm-exceptions -sENVIRONMENT=web -sMODULARIZE=1 -sEXPORT_NAME=createMarlow
        -sEXPORTED_RUNTIME_METHODS=callMain -sEXPORTED_FUNCTIONS=_main,_emscripten_stack_get_current,__emscripten_stack_restore -sINVOKE_RUN=0 -sEXIT_RUNTIME=0
        -sMIN_WEBGL_VERSION=2 -sMAX_WEBGL_VERSION=2 -sGL_ENABLE_GET_PROC_ADDRESS=0
        -sALLOW_MEMORY_GROWTH=1 -sINITIAL_HEAP=201326592 -sSTACK_SIZE=4194304
        -sFILESYSTEM=0)
    set_target_properties(marlow PROPERTIES SUFFIX ".js"
        RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/build/web")
elseif(WIN32)
    add_executable(marlow WIN32)
    target_compile_definitions(marlow PRIVATE SOKOL_D3D11 NOMINMAX)
    target_link_libraries(marlow PRIVATE d3d11 dxgi kernel32 user32 shell32 gdi32 ole32)
    set(content_dir "$<TARGET_FILE_DIR:marlow>/content")
elseif(ANDROID)
    if(DEFINED ANDROID_PLATFORM_LEVEL AND ANDROID_PLATFORM_LEVEL LESS 26)
        message(FATAL_ERROR "Marlow uses AAudio. Select ANDROID_PLATFORM=android-26 or higher.")
    endif()
    add_library(marlow SHARED)
    target_compile_definitions(marlow PRIVATE SOKOL_GLES3)
    target_link_libraries(marlow PRIVATE GLESv3 EGL android log aaudio)
    set_target_properties(marlow PROPERTIES
        LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/lib/${ANDROID_ABI}")
    set(content_dir "${CMAKE_CURRENT_BINARY_DIR}/assets/content")
    find_package(Python3 REQUIRED COMPONENTS Interpreter)
else()
    message(STATUS "Only the standalone walking test is available on this host.")
    return()
endif()

set(cooked "${CMAKE_CURRENT_SOURCE_DIR}/build")
if(NOT EXISTS "${cooked}/generated/story_data.hpp" OR NOT EXISTS "${cooked}/content/episode.ui"
   OR NOT EXISTS "${cooked}/generated/things.hpp" OR NOT EXISTS "${cooked}/content/actor_jules_face.bin"
   OR NOT EXISTS "${cooked}/content/actor_jules_body.bin" OR NOT EXISTS "${cooked}/content/actor_sam_body.bin" OR NOT EXISTS "${cooked}/content/actor_jules_groom.bin"
   OR NOT EXISTS "${cooked}/generated/street.glsl.h" OR NOT EXISTS "${cooked}/content/street.bin"
   OR NOT EXISTS "${cooked}/content/tiles.bin" OR NOT EXISTS "${cooked}/content/sounds.bank"
   OR NOT EXISTS "${cooked}/content/plan.dat" OR NOT EXISTS "${cooked}/content/loose.bin"
   OR NOT EXISTS "${cooked}/content/frames.dat" OR NOT EXISTS "${cooked}/content/uproot.dat"
   OR NOT EXISTS "${cooked}/content/bent-halden.bin" OR NOT EXISTS "${cooked}/content/bent-art.bin"
   OR NOT EXISTS "${cooked}/content/city.font" OR NOT EXISTS "${cooked}/content/airlight.bin")
    message(FATAL_ERROR "Missing cooked Marlow assets or shader header. See platforms/PORTS.md.")
endif()

target_sources(marlow PRIVATE
    src/main.cpp src/rooms.cpp src/characters.cpp src/narration.cpp src/story.cpp src/story_ui.cpp src/episode.cpp src/renderer.cpp src/felled.cpp src/dark.cpp src/assets.cpp src/ambience.cpp src/din.cpp src/walk.cpp src/drive.cpp src/boarding.cpp src/seating.cpp src/companion.cpp src/crash.cpp src/roads.cpp src/blocks.cpp src/vehicles.cpp src/bent.cpp src/atmosphere.cpp src/pond.cpp src/glass.cpp src/rays.cpp src/hud.cpp src/sokol.c)
target_compile_features(marlow PRIVATE c_std_11 cxx_std_17)
target_include_directories(marlow PRIVATE third_party/sokol "${cooked}/generated")

if(EMSCRIPTEN)
    # tools/web.sh owns the compressed browser pack and HTML player.
    return()
endif()

# Refresh changed assets even when no code needs relinking.
if(ANDROID)
    # Keep the flat APK payload within aapt2's size limit. Do not include the
    # Apple-only HDR theater directory or local tests in build/mobile.
    add_custom_target(marlow_content
        COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tools/stage_mobile.py"
        COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tools/stage_phone.py"
            --android-dir "${content_dir}"
        VERBATIM)
    add_dependencies(marlow marlow_content)
    return()
endif()
file(GLOB content CONFIGURE_DEPENDS LIST_DIRECTORIES false "${cooked}/content/*")
list(FILTER content EXCLUDE REGEX "[.]astc$")
add_custom_target(marlow_content
    COMMAND "${CMAKE_COMMAND}" -E make_directory "${content_dir}"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different ${content} "${content_dir}"
    VERBATIM)
add_dependencies(marlow marlow_content)
