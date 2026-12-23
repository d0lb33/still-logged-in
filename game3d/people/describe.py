"""Who somebody is: people/cast/NAME.json, one file per person. The head's makers read the part called "head", the body's makers the part called "body"; name, age and height stand at the top.
    from describe import person;  me = person("NAME");  me("hair.colour", default)          # looks in "head", then at the top"""
import json, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; HOME = Path(os.environ.get("PEOPLE_CAST", Path(__file__).parent / "cast"))          # PEOPLE_CAST: a folder of descriptions to try out
SHARED = ROOT / "build/people"                                            # what everybody is made from and nobody makes again: facekit.npz, head.npz
OUT = Path(os.environ.get("PEOPLE_OUT", SHARED)); ART = Path(os.environ.get("PEOPLE_ART", ROOT / "art/people"))      # set these two to try something without touching the finished files
OUT.mkdir(parents=True, exist_ok=True); ART.mkdir(parents=True, exist_ok=True)


def names(): return sorted(p.stem for p in HOME.glob("*.json"))


def person(name):
    f = HOME / f"{name}.json"
    if not f.exists(): raise SystemExit(f"There is no description of {name}. Copy the one nearest to them ({', '.join(f'people/cast/{n}.json' for n in names())}) to people/cast/{name}.json and change it.")
    try: d = json.loads(f.read_text())
    except json.JSONDecodeError as e: raise SystemExit(f"people/cast/{name}.json cannot be read: line {e.lineno}, {e.msg}")
    def get(path, other=None):
        for q in (d.get("head", {}), d):
            for k in path.split("."):
                if not isinstance(q, dict) or k not in q: break
                q = q[k]
            else: return q
        return other
    get.all = d; get.name = name; return get


# the body of somebody about whom nothing is said
PLAIN = dict(tall=1.75, cloth="plain", hands="hero", coat="parka", hood="down", trousers="jeans", shoes="boots", hat=None, collar=False, carry=None, walk=dict(Neutral=1), run=dict(Rushed=0.7, Neutral=0.3), stretch=1.08, stride=1.12, swing=1.25, more={}, stand=dict(Neutral=1), stoop=dict(mid=1, chest=1, neck=2, head=0), weight=None, walk_pockets=False,
             pockets=dict(L=dict(wrist=[0.150, -0.150, 1.020], elbow=[0.5, 1.0, -0.15]), R=dict(wrist=[0.150, -0.150, 1.010], elbow=[0.35, 1.0, -0.2])), dye={},
             build=dict(wide=0.97, arm=0.08, leg=0.06, trunk=0.04, waist=0.0, deep=0.02, belly=0.0, roomy=1.0))
WEAR = dict(coat=("parka", "blouson", "wool", "hoodie", "overshirt"), hood=("down", "up"), trousers=("jeans", "chinos", "suit"), shoes=("boots", "trainers", "shoes"), hat=(None, "beanie", "cap", "flatcap"), carry=(None, "bag", "backpack", "umbrella"))
HOODED = ("parka", "hoodie")                                              # the coats that have one
def body(name=None):
    """Everything about somebody's body, with PLAIN for what is not said. Without a name: whoever PERSON names."""
    name = name or os.environ.get("PERSON"); d = person(name).all.get("body", {}) if name else {}; bad = set(d) - set(PLAIN) | set(d.get("build", {})) - set(PLAIN["build"])
    if bad: raise SystemExit(f"people/cast/{name}.json, body: nobody knows {', '.join(sorted(bad))}; there are: {', '.join(PLAIN)}; build: {', '.join(PLAIN['build'])}")
    odd = [f"{k} is {d[k]}; there are: {', '.join(str(x) for x in v)}" for k, v in WEAR.items() if k in d and d[k] not in v]
    if d.get("hood") == "up" and d.get("coat", "parka") not in HOODED: odd.append(f"hood is up, but a {d['coat']} has none; coats with one: {', '.join(HOODED)}")
    if d.get("hood") == "up" and d.get("hat"): odd.append("a hat and a hood that is up: one of them")
    lost = set(d.get("dye", {})) - {"coat", "trousers", "shirt", "shoes", "hat", "bag", "backpack", "umbrella"}
    if lost: odd.append(f"dye: nobody knows {', '.join(sorted(lost))}; there are: coat, trousers, shirt, shoes, hat, bag, backpack, umbrella")
    if odd: raise SystemExit(f"people/cast/{name}.json, body: " + "; ".join(odd))
    return {**PLAIN, **d, "build": {**PLAIN["build"], **d.get("build", {})}}
def moves(name): return name, f"{name}_idle_pocket" if body(name)["pockets"] and "idle_pocket" not in body(name)["more"] else f"{name}_idle"          # their walk and their standing


if __name__ == "__main__":          # what a head needs before the first step; everything wrong at once
    import sys
    name = sys.argv[1]; me = person(name); bad = []
    for p, how in ((SHARED / "head.npz", "people/head.py"), (SHARED / "facekit.npz", "people/facekit.py makes it once from scans/people/facekit")): p.exists() or bad.append(f"shared file {p.relative_to(ROOT)} is missing ({how})")
    for k, why in (("skin.skin", "the skin's colour, three numbers in light, not as a screen shows it"), ("shape.measures", "how the skull and features differ from the middle, mm"), ("hair.style", "coils or locks"), ("hair.line", "where the hair begins")): me(k) is not None or bad.append(f"head.{k} is not given: {why}")
    if me("hair.style") not in (None, "coils", "locks"): bad.append(f"head.hair.style is {me('hair.style')}; there are: coils, locks")
    if me("hair.style") == "locks": bad += [f"head.hair.{k} is not given, and locks need it" for k in ("part", "top", "side", "back", "volume", "wave", "length") if me(f"hair.{k}") is None]
    odd = set(me("shape") or {}) - {"blend", "uneven", "measures", "far", "age", "full", "ears", "apple"}; odd and bad.append(f"head.shape: nobody knows {', '.join(sorted(odd))}; there are: blend, uneven, measures, far, age, full, ears, apple")
    bad += [f"head.{k} is {me(k)}; it goes from {a} to {b}" for k, a, b in (("shape.far", 0, 1.2), ("shape.age", 0, 1), ("shape.full", -1, 1), ("hair.grey", 0, 1), ("hair.even", 0, 1), ("beard.grey", 0, 1), ("brows.grey", 0, 1)) if me(k) is not None and not a <= me(k) <= b]
    eye = f"eye_{me('eyes.colour', 'dark')}.png"; (ROOT / "art/people" / eye).exists() or bad.append(f"no picture art/people/{eye}; there are: {', '.join(sorted(q.stem[4:] for q in (ROOT / 'art/people').glob('eye_*.png')))}")
    if bad: raise SystemExit(f"people/cast/{name}.json is not enough yet:\n  " + "\n  ".join(bad))
