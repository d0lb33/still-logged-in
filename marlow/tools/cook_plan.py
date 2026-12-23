"""The city's plan as numbers: what the traffic, the guide, the map and loose things need.

    python3 tools/cook_plan.py [the baked city pack]

Writes build/content/plan.dat, plain text read by src/plan.inl. Every number
keeps all its digits: the traffic is checked against the native game's.
"""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
city = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "build/input/game3d/packs/city"
plan = json.loads((city / "city.json").read_text())
swift = (root.parent / "game3d/city/MapViews.swift").read_text()
out = root / "build/content/plan.dat"
lines = []


def put(*a):
    lines.append(" ".join(repr(float(x)) if isinstance(x, float) else str(x) for x in a))


def ring(p):
    put(len(p), *(float(c) for q in p for c in q))


def shapes(s):
    put(len(s))
    for one in s:
        put(1 + len(one["holes"]))
        for r in [one["poly"], *one["holes"]]:
            ring(r)


put("plan", 1)
names = sorted(plan["roads"])                       # the native game walks them in this order
put(len(names))
for n in names:
    r = plan["roads"][n]
    put(n, r["label"].replace(" ", "_"), float(r["width"]), r["lanes"], float(r["speed"]))
    ring(r["line"])
put(len(plan["nodes"]))
for n in plan["nodes"]:
    put(*map(float, n["at"]), int(n["signals"]), len(n["roads"]), *(names.index(r) for r in n["roads"]))
put(len(plan["edges"]))
for e in plan["edges"]:
    put(names.index(e["road"]), e["a"], e["b"], float(e["width"]), e["lanes"], float(e["speed"]))
    ring(e["points"])
put(len(plan["stops"]))
for s in plan["stops"]:
    put(names.index(s["road"]), float(s["s"]), s["way"])
shapes(plan["road"])
for k in ("land", "canal", "water"):
    ring(plan[k])
put(len(plan["blocks"]))
for b in plan["blocks"]:
    put(b["name"])
    shapes(b["lot"])
put(len(plan["loose"]))
for l in plan["loose"]:
    at = list(map(float, l["at"])) + [0.0] * (3 - len(l["at"]))
    put(l["kind"], *at, float(l["yaw"]))
put(len(plan["beacons"]))
for b in plan["beacons"]:
    put(*map(float, b["at"]), *map(float, b["color"]), float(b["size"]), float(b["every"]), b["kind"], float(b["phase"]))
put(len(plan["signals"]))
for s in plan["signals"]:
    put(s["node"], names.index(s["road"]))
# The named places, word for word from the native game's list.
number = r"([-\d.]+|\.pi)"
places = re.findall(r'\.init\(id: "(\w+)", name: "([^"]+)", line: "([^"]+)", at: SIMD2\(' + number + ", " + number
                    + r"\), kind: \.(\w+)(?:, facing: " + number + r")?(, landmark: false)?\)", swift)
assert len(places) == 17, len(places)
kinds = re.search(r"enum Kind: String, CaseIterable \{ case ([\w, ]+) \}", swift).group(1).split(", ")
put(len(places))
for i, name, line, x, y, kind, facing, small in places:
    face = 3.14159265 if facing == ".pi" else float(facing or 0)
    put(i, kinds.index(kind), float(x), float(y), face, int(not small))
    lines += [name, line]
new = out.with_suffix(".new")
new.write_text("\n".join(lines) + "\n", encoding="utf-8")
new.replace(out)
print(f"{out}: {len(names)} roads, {len(plan['loose'])} loose things, {len(places)} places, {out.stat().st_size // 1024} KB")
