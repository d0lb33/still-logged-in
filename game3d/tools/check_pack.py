"""tools/check_pack.py [PACK]   Does the script only name things that exist, and can every record in the rooms be reached?"""
import json, re, sys
from pathlib import Path
root = Path(__file__).resolve().parents[1]
pack = root / "packs" / (sys.argv[1] if len(sys.argv) > 1 else "marlow")
P, S = (json.loads((pack / f).read_text()) for f in ("pack.json", "story.json"))
E = json.loads((pack / "evidence.json").read_text())
sounds = json.loads((root / "Engine/sounds.json").read_text())
sounds = set(sounds.get("sounds", sounds))
rooms, bad, missing = {}, [], []
for r, info in P["rooms"].items():
    f = pack / "rooms" / r / ("place.json" if info.get("baked") else "room.json")
    if f.exists(): rooms[r] = json.loads(f.read_text())["meta"]
    else: missing.append(r)
records = {i["id"]: i["unlock"] for i in S["items"]}

def ids(r, kind):
    m = rooms[r]
    if kind == "use": return {u["id"] for u in m["uses"]}
    if kind == "leaf": return {d["name"] for d in m["doors"] + (m.get("slides") or [])}
    if kind == "door": return {d.get("use") or "door." + d["name"] for d in m["doors"] + (m.get("slides") or [])}
    if kind == "node": return set(m["nodes"]) | ids(r, "leaf")
    if kind == "spot": return set(m["spots"])
    if kind == "sound": return {s["id"] for s in m["sounds"]}
def need(name, kinds, here, why):
    r, n = name.split("/", 1) if "/" in name else (here, name)
    if r is None: bad.append(f"{why}: {name} needs a room"); return
    if r not in P["rooms"]: bad.append(f"{why}: no room {r}"); return
    if r in rooms and not any(n in ids(r, k) for k in kinds): bad.append(f"{why}: no {' or '.join(kinds)} “{n}” in {r}")
found = {}
def steps(do, here, why):
    for s in do:
        if isinstance(s.get("at"), str): need(s["at"], ("use", "spot", "sound", "leaf"), here, why)
        for k in ("find", "open"):
            if k in s:
                if s[k] not in records: bad.append(f"{why}: no record {s[k]}")
                found.setdefault(s[k], []).append(why)
        for k in ("sound", "loop"):
            if k in s and s[k] not in sounds: bad.append(f"{why}: no sound {s[k]}")
        if "music" in s and s["music"] != "none" and s["music"] not in sounds: bad.append(f"{why}: no music {s['music']}")
        if "turn" in s: need(s["turn"], ("leaf",), here, why)
        for k in ("move", "hide", "show", "lift"):
            if k in s: need(s[k], ("node",), here, why)
        if "face" in s: need(s["face"], ("use", "spot"), here, why)
        if "go" in s: need(f"{s['go']}/{s.get('spot', '')}", ("spot",), here, why)
for t, rules in P["things"].items():
    r = t.split("/")[0]
    need(t, ("use", "door"), None, "thing")
    for q in rules: steps(q["do"], r, t)
for e in P["events"]:
    w = e["on"].split(" ", 1)
    here = w[1] if w[0] in ("enter", "load") else None
    if here and here not in P["rooms"]: bad.append(f"event {e['on']}: no such room")
    if w[0] == "near" and not missing and not any(w[1] in ids(r, "spot") for r in rooms): bad.append(f"event {e['on']}: no spot")
    steps(e["do"], here, "event " + e["on"])
for j in P["joins"]:
    d = j.get("door")
    if d and not any(r in rooms and d in ids(r, "door") | ids(r, "leaf") for r in (j["a"], j["b"])) and all(r in rooms for r in (j["a"], j["b"])): bad.append(f"join {j['a']}-{j['b']}: no door {d}")
doors = set().union(*(ids(r, "door") for r in rooms)) if rooms else set()
for l in P["locks"]:
    if not missing and l not in doors: bad.append(f"lock: no door {l}")
for r in rooms:
    for u in rooms[r]["uses"]:
        if u.get("record"): found.setdefault(u["record"], []).append(f"{r}/{u['id']}") if f"{r}/{u['id']}" not in P["things"] else None
        if f"{r}/{u['id']}" not in P["things"] and not u.get("record") and not u.get("lift") and u["id"] not in ids(r, "door"): print(f"note: {r}/{u['id']} (“{u['label']}”) has no line, so it is not offered")
    for s in rooms[r]["sounds"]:
        n = P.get("hums", {}).get(s["sound"], s["sound"]).replace(".", "_")
        if n not in sounds and "loop_" + n not in sounds: print(f"note: {r} hums with “{s['sound']}”, which is not a sound we have")
for w in E["worldFirst"]:
    if w not in found: bad.append(f"record {w} cannot be found anywhere")
if missing: print("rooms still to come:", ", ".join(missing))
print("\n".join(bad) or "The script and the rooms agree.")
sys.exit(1 if bad else 0)
