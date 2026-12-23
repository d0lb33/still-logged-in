#!/bin/sh
# All host-specific audio decoding is offline. The sandbox mixes 44.1 kHz
# footsteps, half-rate weather and motor loops, and quarter-rate FM radio.
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/content
exec python3 - "$@" <<'PY'
import json, os
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import wave

root = Path(os.environ.get("STORY_ROOT","../game3d"))
audio = root/"audio"
content = Path("build/content")
catalog = json.loads((root/"Engine/sounds.json").read_bytes())["sounds"]


def decode(name, channels, rate=44100):
    with tempfile.TemporaryDirectory(dir=content) as work:
        path = Path(work) / "clip.wav"
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{rate}", audio / name, path], check=True)
        with wave.open(str(path), "rb") as clip:
            if (clip.getframerate(), clip.getsampwidth(), clip.getnchannels()) != (rate, 2, channels):
                raise ValueError(f"Unexpected format for {name}")
            return clip.readframes(clip.getnframes())


def mulaw(name):
    # Each station runs continuously. One byte per mono sample lets both
    # programmes stay resident without any AAC decoder in the runtime.
    with tempfile.TemporaryDirectory(dir=content) as work:
        path = Path(work) / "station.wav"
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "ulaw@11025", audio / name, path], check=True)
        data = path.read_bytes()
        offset = 12
        valid = False
        while offset+8 <= len(data):
            tag, n = struct.unpack_from("<4sI", data, offset)
            offset += 8
            if tag == b"fmt ":
                kind, channels, rate = struct.unpack_from("<HHI", data, offset)
                if kind == 65534:
                    kind, = struct.unpack_from("<I", data, offset+24)
                valid = (kind, channels, rate) == (7, 1, 11025)
            if tag == b"data" and valid and offset+n <= len(data):
                return data[offset:offset+n]
            offset += n+(n&1)
        raise ValueError(f"Bad mono audio format for {name}")


# Overlap the last quarter second with the first to hide any AAC padding.
rain = decode("bed_street.m4a", 2, 22050)
fade = 22050 // 4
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

# Carry the sound designer's mix into the player. Each mono clip is prefixed
# by its gain, then packed little-endian signed 16-bit samples to EOF.
effects = ["traffic_pass", "traffic_bus"]
effects += [f"car_{rpm}_{load}" for rpm in ("idle",1500,2500,3500,4800) for load in ("off","on")]
effects += ["car_"+key for key in (
    "tyre_slow", "tyre_fast", "setts", "skid", "squeal", "scrape", "horn_hold", "roof_rain",
    "start", "stop", "gear", "door_open", "door_close", "kerb", "thump", "crash_light",
    "crash_heavy", "glass", "splash", "wipe_out", "wipe_back", "pop")]
count = 0
for name in effects:
    info = catalog[name]
    for i, filename in enumerate(info["files"][:3]):
        gain = struct.pack("<f", 10 ** (info["gain"]/20))
        (content / f"{name}_{i}.pcm").write_bytes(gain + decode(filename, 1, 22050))
        count += 1
for name in ("slack_water", "after_hours"):
    (content / (name+".ulaw")).write_bytes(mulaw("radio/"+name+".m4a"))
# Carry the level designers' point sources, including the storm drains,
# shop signs and the lighthouse. Reuse one audio file for each sound.
city = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("../../Still Logged In/game3d/packs/city")
places = []
for tile in sorted((city/"tiles").glob("*/room.json")):
    places.extend(json.loads(tile.read_bytes())["meta"]["sounds"])
# The theatre and Maya's waterfront are authored separately from the city.
for name, pos, volume in [
    ("loop_harbour", (-1, -28.6, -1.4), .5),
    ("loop_halyard", (8, -29.8, 3.4), .25),
    ("loop_bell", (1.2, -60, 0), .2),
    ("loop_neon", (0, -3.7, 4.6), .8),
    ("loop_gutter", (-6, -3.8, .3), .5),
]:
    places.append({"sound":name, "at":pos, "volume":volume})
names = sorted({p["sound"] for p in places})
if len(names) > 24:
    raise ValueError("Increase ambience.cpp's location tracks for this city")
with (content/"emitters.dat").open("w") as out:
    print(len(names),file=out)
    for i,name in enumerate(names):
        info = catalog[name]
        if not info["loop"]:
            raise ValueError("Non-looping sound at a fixed emitter: " + name)
        (content/f"location_{i}.ulaw").write_bytes(mulaw(info["file"]))
    for p in places:
        name = p["sound"]
        info = catalog[name]
        gain = 10 ** (info["gain"]/20) * p["volume"]
        print(names.index(name),*p["at"],info["near"],gain,file=out)
print(f"Locations: {len(places)} emitters sharing {len(names)} loops")
print(f"Audio: {len(loop)/(4*22050):.2f}s rain loop, 12 wet steps, {count} car effects and 2 stations")
PY
