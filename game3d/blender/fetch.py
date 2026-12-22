"""Download the Poly Haven scans (all CC0) that the scenes use, into scans/. python3 -I fetch.py [--list]"""
import hashlib
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "scans"
TEXTURES = """terrazzo_tiles marble_tiles dark_paneled_wood walnut_veneer lacquered_cherry_wood floral_jacquard
quatrefoil_jacquard_fabric painted_plaster_wall ceiling_interior plastered_wall_04 decrepit_wallpaper old_wooden_floor_02
wood_floor_worn painted_concrete concrete_floor_worn_001 brick_wall_10 painted_brick square_tiled_wall long_white_tiles
floor_tiles_06 kitchen_wood wood_table_worn leather_red_02 brown_leather metal_plate rusty_painted_metal green_metal_rust
corrugated_iron concrete_wall_004 terry_cloth hessian_230 knitted_fleece old_linoleum_flooring_01 worn_brick_wall
poly_wool_herringbone peeling_painted_wall wood_cabinet_worn_long
large_red_bricks mixed_brick_wall brick_wall_006 church_bricks_03 castle_brick_07 white_sandstone_bricks sandstone_blocks_05 large_sandstone_blocks_01 painted_worn_brick
granite_tile concrete_panels concrete_slab_wall_02 concrete_block_wall_02 rectangular_facade_tiles_02 concrete_tile_facade blue_plaster_weathered red_plaster_weathered yellow_plaster
grey_roof_tiles_02 roof_slates_03 clay_roof_tiles_02 box_profile_metal_sheet painted_metal_shutter metal_grate_rusty rusty_metal_sheet
leafy_grass withered_grass forest_leaves_03 brown_mud_leaves_01 gravel_floor_02 rock_wall_08 bark_brown_02 bark_platanus weathered_planks concrete_moss cobblestone_floor_04 tarred_gravel""".split()
MODELS = """CashRegister_01 Television_01 television_02 filmstrip_projector_8mm fire_alarm korean_fire_extinguisher_01
mantel_clock_01 wall_clock vintage_telephone_wall_clock WoodenChair_01 painted_wooden_chair_01 dining_chair_02
round_wooden_table_01 GreenChair_01 ArmChair_01 Ottoman_01 metal_office_desk drawer_cabinet desk_lamp_arm_01 vintage_stapler
clipboard office_notepads binder_notebook book_encyclopedia_set_01 decorative_book_set_01 Shelf_01 steel_frame_shelves_01
cardboard_box_01 hanging_picture_frame_01 hanging_picture_frame_02 hanging_picture_frame_03 fancy_picture_frame_01
standing_picture_frame_01 security_camera_01 modular_pipes modular_industrial_pipes_01 modular_electric_cables
industrial_wall_lamp hanging_industrial_lamp industrial_caged_sconce mounted_fluorescent_lights power_box_01 utility_box_02
wooden_crate_01 plastic_crate_01 wooden_ladder hand_truck wooden_broom metal_stool_01 bar_chair_round_01 Camera_01
vintage_video_camera cassette_player vintage_flashlight vintage_electric_kettle electric_stove tea_set_01 wooden_spoon
wooden_cutting_board pot_enamel_01 jug_01 ceramic_vase_02 wicker_basket_01 long_life_food brass_pan_01 painted_wooden_cabinet
old_tyre modular_fire_escape exterior_aircon_unit lightbulb_01 WetFloorSign_01 wine_bottles_01 vintage_suitcase
throw_pillows_01 alarm_clock_01 modular_airduct_rectangular_01 rubber_boots Sofa_01 vintage_cabinet_01 stationery_supplies
metal_tool_chest pull_chain_light_socket multi_cleaner_bottle ornate_mirror_01
concrete_road_barrier concrete_road_barrier_02 lifebuoy barrel_03 Barrel_01 modular_electricity_poles modular_chainlink_fence shrub_01 shrub_03 rollershutter_door flood_lights
security_light rock_moss_set_01 coast_rocks_01 coast_rocks_03 tree_small_02 fir_tree_01 industrial_pipe_lamp garden_hose_wall_mounted_01 propane_tank""".split()
SKIES = []
MAPS = {"Diffuse": "color", "nor_gl": "normal", "Rough": "rough", "Displacement": "height", "AO": "ao", "Metal": "metal"}


def read(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"}), timeout=120).read()


def plan(name):
    files = json.loads(read(f"https://api.polyhaven.com/files/{name}"))
    if name in SKIES:
        f = files["hdri"]["4k"]["hdr"]
        return [(f"{name}/sky.hdr", f)]
    if name in TEXTURES:
        return [(f"{name}/{short}.jpg", files[k]["2k"]["jpg"]) for k, short in MAPS.items() if k in files and "jpg" in files[k].get("2k", {})]
    if "gltf" not in files:
        print("no gltf for", name, list(files))
        return []
    f = files["gltf"]["2k" if "2k" in files["gltf"] else "1k"]["gltf"]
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
