"""Makes every sound of the city and its car, and adds them to the catalogue the engine reads.

    /opt/miniconda3/bin/python3 game3d/city/sound/make.py [names]     (a name can end in *)
    /opt/miniconda3/bin/python3 game3d/city/sound/make.py --book      only puts the entries back in Engine/sounds.json

It writes only its own files and its own entries. The theatre's tools/audio/build.py rewrites the whole
catalogue and clears away files it does not know, so run this again, without names, after that one.
Everything is seeded by name: the same script gives the same sound."""
import fnmatch
import json
import multiprocessing as mp
import sys

import motor  # noqa: F401  finds the lab
import lab as L
import saloon
import smash
import streets

np = L.np
PRE, LIFT = 22050, 4        # as in tools/audio/build.py
REG = {**saloon.SOUNDS, **streets.SOUNDS, **smash.SOUNDS}
MARK = L.GAME / "city" / "sound" / "made.json"


def names(name):
    s = REG[name]
    if "lufs" in s:
        return [f"{name}.m4a"]
    n = s.get("takes", 1)
    return [f"{name}.caf"] if n == 1 else [f"{name}_{k + 1}.caf" for k in range(n)]


def make(job):
    name, k = job
    s = REG[name]
    L.seed(f"{name}/{k}")
    path = L.AUDIO / names(name)[k]
    if "lufs" in s:
        x = L.master_loop(s["make"](), s["lufs"])
        n = x.shape[1]
        L.write(path, np.concatenate([x[:, -PRE:], x, x[:, :PRE]], 1), s["kbps"])
        return name, k, dict(start=PRE, frames=n, seconds=round(n / L.SR, 3))
    x = s["make"](k)
    if s.get("loop"):
        x = L.shape(np.atleast_2d(x), lambda f: L.hp(32)(f) * L.lp(15000, 3)(f))[0]
        x = x * L.db(-20 - L.level50(np.concatenate([x, x[: L.SR]])))
        w = np.concatenate([x[-8192:], x, x[:8192]])
        x = L.S.limit(np.stack([w, w]), -2.5)[0][8192:-8192]
    else:
        x = L.master_shot(x, s.get("level", -18))
    L.write(path, x)
    return name, k, dict(frames=len(x), seconds=round(len(x) / L.SR, 3))


def main():
    asked = [a for a in sys.argv[1:] if a != "--book"]
    want = [] if "--book" in sys.argv else [n for n in REG if any(fnmatch.fnmatch(n, a) for a in asked or ["*"])]
    made = json.loads(MARK.read_text()) if MARK.exists() else {}
    with mp.Pool(14) as pool:
        for name, k, info in pool.imap_unordered(make, [(n, k) for n in want for k in range(REG[n].get("takes", 1))]):
            made.setdefault(name, {})[str(k)] = info
    made = {n: v for n, v in made.items() if n in REG}
    MARK.write_text(json.dumps(made, indent=0, sort_keys=True) + "\n")
    path = L.GAME / "Engine" / "sounds.json"
    book = json.loads(path.read_text())
    for name, s in REG.items():
        if name not in made:
            continue
        long, info = "lufs" in s, made[name]["0"]
        e = dict(file=names(name)[0], files=names(name), kind=s["group"], gain=s.get("gain", 0) + (0 if long else LIFT), loop=bool(s.get("loop", long)), stream=long, near=s.get("near", 1.5), about=s["about"])
        if s.get("caption"):
            e["caption"] = s["caption"]
        e["seconds"] = max(v["seconds"] for v in made[name].values())
        if long:
            e["start"], e["frames"] = info["start"], info["frames"]
        book["sounds"][name] = e
    book["zones"].update(streets.ZONES)
    path.write_text(json.dumps(book, indent=1, ensure_ascii=False) + "\n")
    files = [L.AUDIO / f for n in made for f in names(n)]
    print(f"{len(want)} sounds made; {len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.1f} MB of the city's own")


if __name__ == "__main__":
    main()
