"""Download the Poly Haven scans (all CC0) that the scenes use, into scans/. python3 -I fetch.py [--list]"""
import hashlib
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent / "scans"
TEXTURES = """asphalt_02 asphalt_track worn_plaster_wall concrete_wall_007 concrete_pavement rusty_metal_04
rosewood_veneer1 velour_velvet factory_brick marble_01""".split()
MODELS = """covered_car street_lamp_01 street_lamp_02 fire_hydrant water_manhole_cover modular_urban_apartments_facade
metal_trash_can Chandelier_02 Chandelier_03 modular_metal_gutter utility_box_01 standing_chalkboard_01 trashbag
modular_street_seating ornate_mirror_01 potted_plant_01""".split()
SKIES = ["kloofendal_overcast_puresky"]
MAPS = {"Diffuse": "color", "nor_gl": "normal", "Rough": "rough", "Displacement": "height", "AO": "ao", "Metal": "metal"}


def read(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"}), timeout=120).read()


def plan(name):
    files = json.loads(read(f"https://api.polyhaven.com/files/{name}"))
    if name in SKIES:
        f = files["hdri"]["4k"]["hdr"]
        return [(f"{name}/sky.hdr", f)]
    if name in TEXTURES:
        return [(f"{name}/{short}.jpg", files[k]["4k"]["jpg"]) for k, short in MAPS.items() if k in files and "jpg" in files[k].get("4k", {})]
    f = files["gltf"]["2k"]["gltf"]
    rows = [(f"{name}/{name}.gltf", f)]
    for path, extra in f["include"].items():
        if ".." in Path(path).parts or path.startswith("/"):
            raise SystemExit("unexpected path " + path)
        rows.append((f"{name}/{path}", extra))
    return rows


def get(row):
    path, f = row
    to = HERE / path
    if to.exists() and hashlib.md5(to.read_bytes()).hexdigest() == f["md5"]:
        return
    assert f["url"].startswith("https://dl.polyhaven.org/"), f["url"]
    data = read(f["url"])
    assert hashlib.md5(data).hexdigest() == f["md5"], "bad checksum " + path
    to.parent.mkdir(parents=True, exist_ok=True)
    to.write_bytes(data)


with ThreadPoolExecutor(8) as pool:
    rows = [r for rs in pool.map(plan, TEXTURES + MODELS + SKIES) for r in rs]
    print(len(rows), "files", round(sum(f["size"] for _, f in rows) / 1e6), "MB")
    if "--list" not in sys.argv:
        list(pool.map(get, rows))
        print("all checksums match")
