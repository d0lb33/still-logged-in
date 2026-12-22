"""Build one opening film and render it.

blender -b --factory-startup -P films/render.py -- FILM tall|wide [options]
  --shots a,b     only these shots
  --still 0.5,2   only the frames at these seconds
  --scale 40      percent of full size
  --samples 24    override quality
  --save          write films/FILM.blend and stop
"""
import argparse
import importlib
import os
import sys
import time
from pathlib import Path

import bpy

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import kit  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("film")
ap.add_argument("shape", choices=["tall", "wide"])
ap.add_argument("--shots")
ap.add_argument("--still")
ap.add_argument("--scale", type=int, default=100)
ap.add_argument("--samples", type=int)
ap.add_argument("--save", action="store_true")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :])
cache = Path(os.environ.get("FILM_CACHE", here / ".frames"))

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "METAL"
kit.portrait = args.shape == "tall"
film = importlib.import_module(args.film)
wanted = args.shots.split(",") if args.shots else None
shots = []
for build in film.SHOTS:
    if wanted and build.__name__ not in wanted:
        continue
    shots.append((build.__name__, build()))

if args.save:
    empty = [s for s in bpy.data.scenes if s.name == "Scene"]
    for s in empty:
        bpy.data.scenes.remove(s)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(here / f"{args.film}.blend"), compress=True)
    sys.exit()

for name, shot in shots:
    bpy.context.window.scene = shot.scene
    r = shot.scene.render
    r.resolution_percentage = args.scale
    if args.samples:
        shot.scene.cycles.samples = args.samples
    folder = cache / ("stills" if args.still else "") / args.film / args.shape / name
    folder.mkdir(parents=True, exist_ok=True)
    frames = (
        [max(1, min(shot.frames, round(float(t) * kit.FPS) + 1)) for t in args.still.split(",")]
        if args.still
        else range(1, shot.frames + 1)
    )
    for f in frames:
        path = folder / f"{f:04}.png"
        if path.exists() and not args.still:
            continue
        started = time.time()
        shot.scene.frame_set(f)
        r.filepath = str(path)
        bpy.ops.render.render(write_still=True, scene=shot.scene.name)
        print(f"FILM {args.film} {args.shape} {name} {f}/{shot.frames} {time.time() - started:.2f}s", flush=True)
