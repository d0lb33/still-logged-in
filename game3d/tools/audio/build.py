"""Builds every sound for the first-person game and the catalogue the engine reads.

    /opt/miniconda3/bin/python3 game3d/tools/audio/build.py [names]     (a name can end in *)

Long loops carry half a second of themselves before and after the loop, so the seam never depends on
how the encoder pads the file. The engine plays from `start` for `frames`."""
import fnmatch
import json
import multiprocessing as mp
import sys

import lab as L

PRE = 22050
LIFT = 4   # one-shots against the beds, all together, in dB


def registry():
    import beds, doors, props, score, steps
    out = {}
    for part in (beds.LONG, score.LONG):
        out.update(part)
    for part in (beds.LOOPS, steps.SHOTS, doors.SHOTS, props.SHOTS):
        out.update(part)
    return out


def names(name, s):
    if "lufs" in s:
        return [f"{name}.m4a"]
    return [f"{name}.caf"] if s.get("takes", 1) == 1 else [f"{name}_{k + 1}.caf" for k in range(s["takes"])]


def make(job):
    name, k = job
    s = registry()[name]
    L.seed(f"{name}/{k}")
    path = L.AUDIO / names(name, s)[k]
    if "lufs" in s:
        x = s["make"]()
        if s.get("loop", True):
            x = L.master_loop(x, s["lufs"])
            n = x.shape[1]
            L.write(path, L.np.concatenate([x[:, -PRE:], x, x[:, :PRE]], 1), s.get("kbps", 128))
            return name, k, dict(start=PRE, frames=n, seconds=round(n / L.SR, 3))
        x = L.master_piece(x, s["lufs"], tail=s.get("tail", 1.5))
        L.write(path, x, s.get("kbps", 160))
        return name, k, dict(start=0, frames=x.shape[1], seconds=round(x.shape[1] / L.SR, 3))
    x = s["make"](k)
    if s.get("loop"):
        x = L.shape(L.np.atleast_2d(x), L.hp(32))[0]
        x = x * L.db(s.get("level", -20) - L.level50(L.np.concatenate([x, x[: L.SR]])))
        w = L.np.concatenate([x[-8192:], x, x[:8192]])
        x = L.S.limit(L.np.stack([w, w]), -2.5)[0][8192:-8192]
    else:
        x = L.master_shot(x, s.get("level", -18))
    L.write(path, x)
    return name, k, dict(frames=len(x), seconds=round(len(x) / L.SR, 3))


def main():
    reg = registry()
    want = [n for n in reg if any(fnmatch.fnmatch(n, a) for a in sys.argv[1:] or ["*"])]
    book_path = L.GAME / "Engine" / "sounds.json"
    book = json.loads(book_path.read_text()) if book_path.exists() else {}
    old = book.get("sounds", {})
    jobs = [(n, k) for n in want for k in range(reg[n].get("takes", 1))]
    made = {}
    with mp.Pool(min(20, len(jobs) or 1)) as pool:
        for name, k, info in pool.imap_unordered(make, jobs):
            made.setdefault(name, {})[k] = info
    sounds = {}
    for name, s in reg.items():
        long = "lufs" in s
        e = dict(file=names(name, s)[0], files=names(name, s), kind=s["group"], gain=s.get("gain", 0) + (0 if long else LIFT), loop=bool(s.get("loop", long)), stream=long, near=s.get("near", 1.5), about=s["about"])
        if s.get("caption"):
            e["caption"] = s["caption"]
        if name in made:
            info = made[name][0]
            e["seconds"] = max(v["seconds"] for v in made[name].values())
            if long:
                e["start"], e["frames"] = info["start"], info["frames"]
        elif name in old:
            e.update({k: old[name][k] for k in ("seconds", "start", "frames") if k in old[name]})
        sounds[name] = e
    import places
    book = dict(sampleRate=L.SR, sounds=sounds, zones=places.ZONES, surfaces=steps_of(sounds))
    book_path.write_text(json.dumps(book, indent=1, ensure_ascii=False) + "\n")
    keep = {f for s in sounds.values() for f in s["files"]}
    for f in L.AUDIO.iterdir():   # nothing left over from an earlier name
        if f.suffix in (".caf", ".m4a") and f.name not in keep:
            f.unlink()
    size = sum(f.stat().st_size for f in L.AUDIO.iterdir())
    print(f"{len(jobs)} files built, {len(sounds)} sounds, {size / 1e6:.1f} MB in all")


def steps_of(sounds):
    return sorted({n.removeprefix("step_").removesuffix("_wet") for n in sounds if n.startswith("step_")})


if __name__ == "__main__":
    main()
