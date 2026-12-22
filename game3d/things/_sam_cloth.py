"""Lets Sam's clothes fall on him. Blender -b --factory-startup -P things/_sam_cloth.py -- seat|stand|look ...   -> build/things/sam/NAME.npz (P, T, rest of each garment)
FRAMES=60. SKIP=1 leaves the cloth where the pose put it."""
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _sam_body as B  # noqa: E402
from _sam_body import RJ, V, ramp  # noqa: E402

OUT = B.ROOT / "build/things/sam"; OUT.mkdir(parents=True, exist_ok=True)
C = bpy.context


def mesh(name, P, T):
    d = bpy.data.meshes.new(name); d.from_pydata(P.tolist(), [], T.tolist()); d.update(); o = bpy.data.objects.new(name, d); C.scene.collection.objects.link(o); return o


def bump_into(o, thick=0.004, rub=12.0):
    m = o.modifiers.new("Hit", "COLLISION"); s = o.collision; s.thickness_outer = thick; s.thickness_inner = 0.02; s.cloth_friction = rub; s.damping = 0.4; s.use_normal = True


def read(o):
    e = o.evaluated_get(C.evaluated_depsgraph_get()).data; a = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get("co", a); return a.reshape(-1, 3).astype(float)


def drop(name, rest, start, T, pin, grow, stiff, bend, frames, solid, weight=0.35, free=0.004):
    """rest: how it is cut. start: where the pose carried it. It keeps the lengths it was cut with, plus a little ease, and gravity does the rest."""
    o = mesh(name, start, T); o.shape_key_add(name="Basis"); k = o.shape_key_add(name="Cut"); k.data.foreach_set("co", rest.astype(np.float32).ravel()); k.value = 0
    g = o.vertex_groups.new(name="Pin")
    for q in np.unique(np.round(pin[pin > 0.01], 2)): g.add(np.where(np.abs(np.round(pin, 2) - q) < 0.001)[0].tolist(), float(q), "REPLACE")
    m = o.modifiers.new("Cloth", "CLOTH"); s, c = m.settings, m.collision_settings
    s.quality, s.mass, s.time_scale = 6, weight, 1.0; s.air_damping = 2.0
    s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff * 0.5; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = 12; s.shear_damping = 8; s.bending_damping = 1.0
    s.vertex_group_mass = "Pin"; s.pin_stiffness = 1.0; s.rest_shape_key = k; s.shrink_min = -grow; s.use_dynamic_mesh = False
    c.collision_quality, c.distance_min, c.use_self_collision, c.self_distance_min, c.self_friction = 2, 0.004, True, free, 8
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    t = time.time()
    for f in range(1, frames + 1):
        C.scene.frame_set(f)
        if f in (2, 5) or f % 10 == 0: print(name, f, round(time.time() - t, 1), flush=True)
    P = read(o); d = np.linalg.norm(P - start, axis=1); print(name, "fell in", round(time.time() - t), "s; moved", d.mean().round(4), "most", d.max().round(3), flush=True)
    C.scene.frame_set(1); o.modifiers.clear(); bpy.data.objects.remove(o); return P


frames = int(os.environ.get("FRAMES", 60))
for pose in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context; C.scene.render.fps = 25; C.scene.gravity = (0, 0, -9.81)
    J, R, more = B.place(pose); bp, bt = B.body(pose); him = mesh("Him", bp, bt); bump_into(him); out = dict(body_P=bp, body_T=bt)
    if pose == "seat":
        a, b = np.radians(11), np.radians(20.5); lo = mesh("Pad", np.array([[x, y, 0.4465 - np.tan(a) * (y - 0.10)] for x in (-0.66, -0.06) for y in (-0.115, 0.5)]), np.array([[0, 2, 3], [0, 3, 1]])); hi = mesh("Pad back", np.array([[x, 0.366 + np.tan(b) * (z - 0.68), z] for x in (-0.66, -0.06) for z in (0.40, 1.0)]), np.array([[0, 1, 3], [0, 3, 2]]))
        for o in (lo, hi): bump_into(o, 0.003, 30)
    q, t = B.jeans(); at = B.move(q, J, R); pin = np.maximum(ramp(q[:, 2], 1.02, 1.04), 0.9 * ramp(q[:, 2], 0.085, 0.068))
    if pose == "look" and (OUT / "stand.npz").exists(): done = np.load(OUT / "stand.npz")["jeans_P"]
    else: done = drop("jeans", q, at, t, pin, 0.030, 18, 0.9, frames, him) if not os.environ.get("SKIP") else at
    out.update(jeans_P=done, jeans_T=t, jeans_0=q); bump_into(mesh("Jeans", done, t), 0.003, 14)
    q, t = B.jacket(); at = B.move(q, J, R); nk = q - RJ["neck"]
    edge = np.hypot(nk[:, 0] / 0.076, (nk[:, 1] + 0.012) / 0.080); pin = ramp(edge, 1.30, 1.08) * (nk[:, 2] > -0.12)
    for n in "LR": pin = np.maximum(pin, 0.95 * ramp((q - RJ["wrist" + n]) @ B.unit(RJ["wrist" + n] - RJ["elbow" + n]), -0.022, -0.006))
    # the body of the coat falls by itself, so that an arm held in front does not catch it; then each sleeve, over the body and the coat
    mid = q[t].mean(1); sl = np.zeros(len(t), int)
    for k, (n, s_) in enumerate((("L", 1), ("R", -1))): sl[((mid - RJ["shoulder" + n]) @ B.unit(RJ["elbow" + n] - RJ["shoulder" + n]) > 0.035) & (s_ * mid[:, 0] > 0.17)] = k + 1
    done = at.copy(); ring = np.zeros(len(q), int)
    for k in (0, 1, 2): ring[np.unique(t[sl == k])] += 1
    pin[ring > 1] = 1.0; bp2, bt2 = B.body(pose, False); bare = mesh("Bare", bp2, bt2); bump_into(bare); him.collision.use = False
    for k in (0, 1, 2):
        i, j = np.unique(t[sl == k], return_inverse=True); j = j.reshape(-1, 3)
        if k == 1: bare.collision.use = False; him.collision.use = True; bump_into(mesh("Coat", done, t[sl == 0]), 0.003, 10)
        done[i] = drop(("coat", "left sleeve", "right sleeve")[k], q[i], at[i], j, pin[i], 0.035 if k else 0.022, 14, 0.6, frames, him)
    out.update(jacket_P=done, jacket_T=t, jacket_0=q)
    q, t = B.shirt(); out.update(shirt_P=B.move(q, J, R), shirt_T=t, shirt_0=q); np.savez(OUT / f"{pose}.npz", **out); print("DONE", pose, flush=True)
