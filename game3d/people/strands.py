"""All the hair of one head, as people/cast/NAME.json describes it: people/strands.py NAME -> build/people/NAME_hair.npz (hair, brow, lash, loose for the single wet strands on the skin, and beard and stub if there is a beard; metres, y back)."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); from head import A; from describe import OUT, person; from coils import Head, beard, brows, coat, lashes, stubble; from waves import locks
STYLES = dict(coils=coat, locks=locks)          # head.hair.style


def make(name):
    me = person(name); st = me("hair"); h = Head(name); rng = np.random.default_rng(st.get("seed", 1)); o = STYLES[st["style"]](h, st, rng)
    if me("beard.full"): o["beard"] = beard(h, rng, me("beard"))
    if me("beard.full") or me("beard.stubble"): o["stub"] = stubble(h, rng)
    b = me("brows", {}); o["brow"] = brows(h, rng, b.get("count", 900), b); o["lash"] = lashes(h, rng, me("lashes", {}))
    np.savez(OUT / f"{name}_hair.npz", **{k: (v * A([1, -1, 1]) * 0.001).astype(np.float32) for k, v in o.items()}); print({k: v.shape for k, v in o.items()}, "lowest", o["hair"][..., 2].min().round(1))


if __name__ == "__main__": make(sys.argv[1])
