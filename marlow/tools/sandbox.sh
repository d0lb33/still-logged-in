#!/bin/bash
# Build the independent Sam studio, with the same C++ actor rig as the game.
# tools/sandbox.sh [open|--test|--compare]    STORY_ROOT can point to a game3d checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
out="$PWD/build/sandbox"
resources="$out/resources"
source_root="${STORY_ROOT:-../../Still Logged In/game3d}"
root="$(cd "$source_root" && pwd)"
mkdir -p "$resources/content" "$resources/voice" "$out/generated"
if [[ tools/cook_characters.py -nt build/content/actor_sam.bin || ! -s build/content/actor_sam.bin || ! -s build/content/actor_sam_maps.bin ||
      ! -s build/content/actor_jules_face.bin || ! -s build/content/actor_walker_maps.bin || ! -s build/content/actor_sam_groom.bin || ! -s build/content/actor_sam_skin-c.bin ]]; then
    python="${COOK_PYTHON:-/opt/miniconda3/bin/python3}"
    [[ -x "$python" ]] || python=python3
    "$python" tools/cook_characters.py "$root/packs/city"
fi
python3 tools/cook_sam_astc.py "$root/packs/people/sam"
python3 tools/cook_sam_astc.py "$root/packs/people/jules"
# One HDR environment for the marquee test. Reuse the existing Metal KTX decoder.
probe="$root/packs/city/tiles/marlow/probe-3.ktx"
plate="$resources/content/studio_marlow.tex"
decoder=build/cook_vehicle_textures
if [[ ! -x "$decoder" || tools/cook_vehicle_textures.swift -nt "$decoder" ]]; then
    swiftc -module-cache-path build/vmodules tools/cook_vehicle_textures.swift -o "$decoder"
fi
if [[ ! -s "$plate" || "$probe" -nt "$plate" || "$decoder" -nt "$plate" ]]; then
    printf '%s\t%s\t512\t5\thdr\n' "$probe" "$plate" >"$out/studio-probe.tsv"
    "$decoder" "$out/studio-probe.tsv"
fi
shopt -s nullglob
cp -p build/content/actor_jules_*.bin build/content/actor_jules*.astc build/content/actor_walker_maps.bin build/content/actor_sam*.bin build/content/actor_sam*.astc "$root/packs/city/film.lut" "$resources/content/"
cp -p "$root/packs/people/sam/face.json" "$root"/Slice/{voices,lips}.json "$resources/"
cp -p "$root"/audio/voice/{s,j,x}.*.m4a "$resources/voice/"
python3 -c 'import os, sys; print(os.path.relpath(sys.argv[1],sys.argv[2]))' "$root" "$out" > "$resources/project"
tool="${SHDC:-build/tools/sokol-shdc}"
[[ -x "$tool" ]] || tools/shaders.sh
for shader in shaders/characters sandbox/Backdrop; do
    "$tool" -i "$shader.glsl" -o "$out/generated/${shader##*/}.glsl.h" --ifdef --no-log-cmdline -l metal_macos
done
xcodegen generate --spec sandbox/project.yml --project-root "$out" --project "$out" --quiet
xcodebuild -project "$out/Sam.xcodeproj" -scheme Sam -configuration Release \
    -destination 'platform=macOS' -derivedDataPath "$out/derived" \
    CONFIGURATION_BUILD_DIR="$out" COMPILER_INDEX_STORE_ENABLE=NO \
    CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual build >"$out/build.log" 2>&1 || {
        grep -E 'error:|Undefined symbols|warning:|ld: ' "$out/build.log" | tail -30
        exit 1
    }
echo "Built $out/Sam.app"
case "${1:-}" in
    --test|--compare)
        exe="$out/Sam.app/Contents/MacOS/Sam"
        seat=(-size 3840x2160 -light seat -round -32 -up 2 -zoom 1.20)
        close=(-size 1920x2160 -light studio -round -20 -up 5 -zoom 1.9)
        "$exe" -shot "$out/cpp-4k.png" "${seat[@]}" -check-preview
        "$exe" -shot "$out/cpp-close.png" "${close[@]}"
        sips -g pixelWidth -g pixelHeight "$out/cpp-4k.png" | grep -q 'pixelWidth: 3840'
        sips -g pixelHeight "$out/cpp-4k.png" | grep -q 'pixelHeight: 2160'
        if [[ "$1" == --compare ]]; then
            cp sandbox/Compare.html "$out/Compare.html"

            # Reference is invoked read-only with identical lighting and framing.
            original="$root/build/sandbox/People.app/Contents/MacOS/People"
            [[ -x "$original" ]] || original="$root/build/sandbox/Sam.app/Contents/MacOS/Sam"
            [[ -x "$original" ]] || { echo "Reference app missing from $root/build/sandbox" >&2; exit 1; }
            "$original" -who sam -shot "$out/swift-4k.png" "${seat[@]}"
            "$original" -who sam -shot "$out/swift-close.png" "${close[@]}"
            for renderer in cpp swift; do
                app="$exe"
                [[ "$renderer" == swift ]] && app="$original"
                "$app" -who sam -shot "$out/$renderer-portrait.png" -size 2160x2700 -light studio -line s.tv -at 1.25
                "$app" -who sam -shot "$out/$renderer-day.png" -size 2160x2700 -light day -round 8 -up 0 -zoom 1.3
                "$app" -who sam -shot "$out/$renderer-dash.png" -size 1600x1800 -light dash -round 10 -zoom 1.35 -up 1
                "$app" -who sam -film s.clock "$out/$renderer-drive.mp4" -size 1280x1440 -light drive -round -22 -up 2 -zoom 1.35
                for angle in 4k close portrait day dash; do
                    stem="$out/$renderer-$angle"
                    sips -Z 850 "$stem.png" --out "$stem-preview.png" >/dev/null
                done
            done
            # Preserve every frame and one dialogue track. Reject a changed
            # capture cadence before a comparison can hide missing frames.
            video_info(){
                ffprobe -v error -select_streams v:0 -show_entries stream=width,height,avg_frame_rate,nb_frames -of csv=p=0 "$1"
            }
            info="$(video_info "$out/swift-drive.mp4")"
            [[ "$info" == 1280,1440,60/1,* && "$info" == "$(video_info "$out/cpp-drive.mp4")" ]] || {
                echo "Drive comparison needs matching 60 fps captures" >&2; exit 1;
            }
            ffmpeg -loglevel error -y -i "$out/swift-drive.mp4" -i "$out/cpp-drive.mp4" \
                -filter_complex '[0:v][1:v]hstack=inputs=2[v]' -map '[v]' -map 0:a \
                -c:v libx264 -crf 14 -preset veryfast -c:a copy -movflags +faststart \
                -metadata title='Sam under streetlights · Swift left · C++ right' "$out/Sam-Swift-vs-CPP.mp4"
            [[ "$(video_info "$out/Sam-Swift-vs-CPP.mp4")" == "2560,${info#*,}" ]]
            for renderer in swift cpp; do
                ffmpeg -loglevel error -y -i "$out/$renderer-drive.mp4" -vf "select='eq(n,60)'" -frames:v 1 "$out/$renderer-drive.png"
            done
        fi
        "$exe" -shot "$out/portrait.png" -size 480x600 -light studio -line s.tv -at 1.25 -check-preview
        "$exe" -shot "$out/seat.png" -size 480x600 -round 25 -light seat -set jawOpen=.25
        "$exe" -film s.breath "$out/breath.mp4" -size 320x400 -light drive
        test -s "$out/portrait.png"
        test -s "$out/seat.png"
        test -s "$out/breath.mp4"
        if command -v ffprobe >/dev/null; then
            codecs="$(ffprobe -v error -show_entries stream=codec_name -of csv=p=0 "$out/breath.mp4")"
            [[ "$codecs" == *h264* && "$codecs" == *aac* ]]
        fi
        echo 'Sam preview, stills and dialogue film passed.'
        ;;
    open) open "$out/Sam.app" ;;
    "") ;;
    *) echo 'Usage: tools/sandbox.sh [--test|--compare|open]' >&2; exit 2 ;;
esac
