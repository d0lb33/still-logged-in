#!/bin/bash
# tools/tour.sh [city]   the app photographs its own screens, onto one page: build/live/tour.png
cd "$(dirname "$0")/.."
rm -rf build/tour
build/derived-mac/Build/Products/Release-maccatalyst/StillLoggedIn.app/Contents/MacOS/StillLoggedIn -newCity YES $([ "$1" = city ] && echo -cityTour || { [ "$1" = story ] && echo -storyTour || echo -tour; }) "$PWD/build/tour" "${@:2}" > build/tour.log 2>&1
/opt/miniconda3/bin/python3 - <<'P'
import glob
from PIL import Image, ImageDraw
f = sorted(glob.glob("build/tour/*.png")); wide = [p for p in f if "tall" not in p]; tall = [p for p in f if "tall" in p]
W, H = 852, 393; o = Image.new("RGB", (W * 2, H * ((len(wide) + 1) // 2)))
for i, p in enumerate(wide):
    o.paste(Image.open(p).convert("RGB").resize((W, H)), (i % 2 * W, i // 2 * H)); ImageDraw.Draw(o).text((i % 2 * W + 60, i // 2 * H + 4), p.split("/")[-1], fill=(255, 255, 0))
o.save("build/live/tour.png")
o = Image.new("RGB", (393 * len(tall), 852))
for i, p in enumerate(tall): o.paste(Image.open(p).convert("RGB").resize((393, 852)), (i * 393, 0))
o.save("build/live/tall.png")
P
