#!/bin/zsh
# Half an hour of traffic without a phone: checks, numbers, pictures.
#   Bench/traffic.sh [minutes] [seed] [crash] [patient] [crowd] [levels]      pictures and tables go to build/traffic
set -e
cd "${0:a:h}/.."
out=build/traffic; mkdir -p $out
# -wmo: City/Traffic.swift and this bench would otherwise both make a "traffic.o" on a disk that ignores case
swiftc -O -wmo -swift-version 5 City/Ground.swift City/Route.swift City/Car.swift City/Crush.swift City/Smash.swift City/Traffic.swift City/Crowd.swift City/CrowdTalk.swift City/CrowdLines.swift Bench/traffic.swift -o $out/traffic
ok=0
$out/traffic city/plan.json city/height.npy $out ${1:-30} ${2:-1} ${@:3} || ok=1
/opt/miniconda3/bin/python3 - $out <<'P'
import json, sys, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as Poly
O = sys.argv[1]; P = json.load(open("city/plan.json"))
ways, walks = np.loadtxt(O + "/ways.csv", delimiter=","), np.loadtxt(O + "/walks.csv", delimiter=",")
def base(a, dark=False):
    lot, tar, slab = ("#2a2620", "#3b3d40", "#5a554b") if dark else ("#a08f72", "#555", "#c9bfa8")
    a.set_facecolor(slab)
    for q in P["road"]:
        a.fill(*zip(*q["poly"]), tar)
        for h in q["holes"]: a.fill(*zip(*h), slab)
    for b in P["blocks"]:
        for l in b["lot"]: a.fill(*zip(*l["poly"]), lot)
    a.set_aspect("equal")
def lines(a, lw=.8):
    for i in np.unique(ways[:, 0]):
        q = ways[ways[:, 0] == i]; c = {0: "#fff", 1: "#6cf", 2: "#fc4", 3: "#5e5", 4: "#f4f"}[int(q[0, 1])]
        a.plot(q[:, 3], q[:, 4], c=c if q[0, 2] else "#f33", lw=lw)
    for i in np.unique(walks[:, 0]):
        q = walks[walks[:, 0] == i]; a.plot(q[:, 2], q[:, 3], c=["#06c", "#f0f", "#0aa"][int(q[0, 1])], lw=lw)
f, a = plt.subplots(figsize=(19, 14)); base(a); lines(a); a.set_title("lanes (white), turns (blue on, yellow left, green right, red: player only), pavements (blue), zebras people use (pink)"); f.tight_layout(); f.savefig(O + "/lanes.png", dpi=75); plt.close(f)
f, ax = plt.subplots(3, 3, figsize=(20, 20))
for a, (x, y) in zip(ax.flat, [(-96, -14), (-12, 62), (57, 140), (140, 232), (254, 58), (254, 155), (12, -14), (-290, 150), (-330, -14)]): base(a); lines(a, 1.2); a.set_xlim(x - 34, x + 34); a.set_ylim(y - 34, y + 34)
f.tight_layout(); f.savefig(O + "/crossings.png", dpi=70); plt.close(f)
f, ax = plt.subplots(2, 1, figsize=(17, 24)); t, w = np.loadtxt(O + "/trails.csv", delimiter=","), np.loadtxt(O + "/folk.csv", delimiter=",")
for a in ax: base(a, True)
s = ax[0].scatter(t[:, 1], t[:, 2], c=t[:, 3], s=3, cmap="plasma"); f.colorbar(s, ax=ax[0], label="m/s"); ax[0].set_title("cars, first ten minutes")
ax[1].scatter(w[:, 1], w[:, 2], c=np.array(["#fc6", "#6cf", "#f66", "#6f6"])[w[:, 3].astype(int)], s=3); ax[1].set_title("people: walking yellow, standing blue, at a kerb red, at the bus stop green")
f.tight_layout(); f.savefig(O + "/trails.png", dpi=60); plt.close(f)
f, ax = plt.subplots(2, 3, figsize=(27, 18))
for k, a in enumerate(ax.flat):
    base(a, True)
    for r in open(O + f"/snap{k}.csv"):
        n, *v = r.strip().split(","); x, y, h, hw, hl, sp, l, st = map(float, v)
        if n == "light": a.plot(x, y, "s", c=["r", "orange", "lime"][int(l)], ms=5 if l else 3); continue
        if n == "person": a.plot(x, y, "o", c="#fc6" if st == 0 or l == 0 else "#6cf", ms=3); continue
        u = np.array([np.cos(h), np.sin(h)]); s = np.array([-u[1], u[0]]); c = np.array([x, y])
        col = {"me": "#f0f", "bus": "#3a8", "taxi": "#fc2", "lorry": "#aaa", "police": "#fff", "van": "#8bd"}.get(n, "#e96")
        a.add_patch(Poly([c + u * hl + s * hw, c + u * hl - s * hw, c - u * hl - s * hw, c - u * hl + s * hw], color=col)); a.plot(*(c + u * hl), "o", c="w", ms=2)
        if n == "me": mx, my = x, y; a.plot([x, x + l * 25], [y, y + st * 25], c="#f0f", lw=1)
        elif int(l) & 2: a.plot(*(c - u * hl), "o", c="r", ms=4)
        if n != "me" and int(l) & 4: a.plot(*(c + u * hl + s * hw), "o", c="orange", ms=4)
        if n != "me" and int(l) & 8: a.plot(*(c + u * hl - s * hw), "o", c="orange", ms=4)
    a.set_xlim(mx - 130, mx + 130); a.set_ylim(my - 115, my + 115)
f.tight_layout(); f.savefig(O + "/snap.png", dpi=55); plt.close(f)
P
exit $ok
