"""Clay picture of somebody's fallen clothes from four sides, before any painting. /opt/miniconda3/bin/python3 things/_sam_see.py NAME seat_a|stand|look [base|coarse] [views]   -> build/wardrobe/NAME/seen.png
base: after the first fall, coarse: after refine. Views as in things/_sam_peek.py: front,left,right,back; for the seat sside,sfront,sq,sback,eye,lap."""
import os
import subprocess
import sys
sys.dont_write_bytecode = True
who, pose = sys.argv[1:3]; more = sys.argv[3:]; kind = "base" if "base" in more else "coarse"; views = next((q for q in more if q not in ("base", "coarse")), "sside,sfront,sq,sback" if pose.startswith("seat") else "front,left,right,back"); sys.argv = sys.argv[:1]; os.environ["WHO"] = who
import numpy as np
import _sam_cut as C
import _sam_rig as S
W=S.WORK; d=np.load(W/f"{kind}_{pose}.npz"); o={"b|V":d["body"],"b|F":d["bodyT"],"b|C":(.6,.45,.35)}
for n in "LR": o[f"boot{n}|V"],o[f"boot{n}|F"],o[f"boot{n}|C"]=d["boot"+n],d["bootT"+n],(.25,.15,.1)
for g,c in (("jacket",(.25,.28,.18)),("trousers",(.3,.22,.17)),("shirt",(.7,.35,.25))):
    k=C.Cut(g,float(d[g+"_h"])); assert len(d[g+"_x"])==k.n; o[g+"|V"]=d[g+"_x"]; o[g+"|F"]=k.T; o[g+"|C"]=c
np.savez(W/"peek.npz",**{k:np.asarray(v) for k,v in o.items()})
r=subprocess.run([os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender"),"-b","--factory-startup","-P",str(S.ROOT/"things/_sam_peek.py"),"--",str(W/"seen.png"),str(W/"peek.npz"),views],capture_output=True,text=True); print(*[q for q in (r.stdout+r.stderr).split("\n") if "rror" in q] or [W/"seen.png"])
