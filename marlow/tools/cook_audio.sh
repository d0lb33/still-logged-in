#!/bin/sh
# Use macOS's decoder at cook time. The player only needs interleaved 16-bit PCM.
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/content
exec python3 - <<'PY'
import math
from pathlib import Path
import struct
import subprocess
import tempfile
import wave

audio = Path("../game3d/audio")
content = Path("build/content")


def decode(name, channels):
    with tempfile.TemporaryDirectory(dir=content) as work:
        path = Path(work) / "clip.wav"
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@44100", audio / name, path], check=True)
        with wave.open(str(path), "rb") as clip:
            if (clip.getframerate(), clip.getsampwidth(), clip.getnchannels()) != (44100, 2, channels):
                raise ValueError(f"Unexpected format for {name}")
            return clip.readframes(clip.getnframes())


# Overlap the last quarter second with the first to hide any AAC padding.
rain = decode("bed_street.m4a", 2)
fade = 44100 // 4
loop = bytearray(rain[4 * fade:])
for i in range(fade):
    angle = (math.pi / 2) * i / (fade - 1)
    offset = len(loop) - 4 * (fade - i)
    tail = struct.unpack_from("<hh", loop, offset)
    head = struct.unpack_from("<hh", rain, 4 * i)
    pair = [round(a * math.cos(angle) + b * math.sin(angle)) for a, b in zip(tail, head)]
    struct.pack_into("<hh", loop, offset, *pair)
(content / "rain.pcm").write_bytes(loop)

for surface in ("asphalt", "pavement"):
    for i in range(1, 7):
        pcm = decode(f"step_{surface}_wet_{i}.caf", 1)
        (content / f"{surface}{i}.pcm").write_bytes(pcm)
print(f"Audio: {len(loop) / (4 * 44100):.2f}s rain loop and 12 wet steps")
PY
