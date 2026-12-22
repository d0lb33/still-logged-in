"""Everybody whose hands are made here. A new person is one entry in PEOPLE; every script takes its name:  hands/rig.py NAME, hands/paint.py NAME, ...  (people/guide/hands.md tells the order)
HANDS_OUT=folder works somewhere else than build/hands, HANDS_PACK=folder packs somewhere else than packs/city/things: for trying things without touching what the game uses."""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; OUT = Path(os.environ.get("HANDS_OUT") or ROOT / "build/hands").resolve(); PACK = Path(os.environ.get("HANDS_PACK") or ROOT / "packs/city/things").resolve()

# The two sculpted hands everybody starts from. Measured on them once; nobody needs to change these.
# sit: where the joints are: (ring number along the finger) for the middle and end joints, how far behind ring 0 the knuckle is, its depth under the skin of the back
# palm, root: length of the middle bone of the palm and of the thumb's root, mm. nail: how big the nails are to begin the search with
BASES = dict(
    female=dict(sit=dict(thumb=(3.4, 4.5, 9.5), index=(3.45, 6.05, 17, 9.5), middle=(3.4, 6.1, 18, 9.5), ring=(2.85, 5.85, 15, 9.0), little=(2.55, 4.4, 13, 8.0)), palm=92, root=43, nail=1.0),
    male=dict(sit=dict(thumb=(3.4, 5, 10.5), index=(3.35, 6.0, 17, 10.5), middle=(3.35, 6.05, 18, 10.5), ring=(2.75, 5.8, 15, 10), little=(2.45, 4.35, 13, 9.0)), palm=97, root=46, nail=1.12))

# base:  female or male
# form:  long: length of the fingers, slim: their thickness, thumb: its length, size: the whole hand, little: thickness of the little finger; bony: 0 full .. 1 knuckles stand out, the back sinks in between the cords (left out: 0)
# skin:  skin, palm: light left in it (linear), red: how much redder knuckles and tips are, dark: 1 for dark skin (folds and knuckles darker, palm pale), vein, freckle, wear: how deep the folds over the knuckles are,
#        bed, edge: the nail and its free edge (linear), seed: another number, another person; age: 0 .. 1 loose fine folds, spots, ridged nails (left out: 0)
# prints: mm from one ridge of the fingerprint to the next
# set:   "player": the hands the player looks at from inside (every grip and movement). "stands": somebody seen from outside, with a phone at the ear and lowered to read
# sleeve: how wide the coat's sleeve is against the arm's, for the player's own sleeve and for the Blender pictures
# stand: where the shoulder is (pose stand, look), which way the elbow points, upper arm and forearm, metres in the body's own space; at: whose wrists (hands/standing_AT.json)
# plaster: a cloth plaster round this bone (11: the middle of the middle finger)
PEOPLE = dict(
    jules=dict(base="female", form=dict(long=1.05, slim=0.93, thumb=1.02, size=0.985, little=0.88), prints=0.47, set="player", sleeve=0.93,
               skin=dict(skin=(0.500, 0.325, 0.228), palm=(0.555, 0.350, 0.262), red=0.85, dark=0.0, vein=0.75, freckle=0.35, wear=0.35, bed=(0.60, 0.345, 0.275), edge=(0.70, 0.62, 0.52), seed=21)),
    sam=dict(base="male", form=dict(long=1.07, slim=0.97, thumb=1.03, size=1.03, little=0.97), prints=0.50, set="stands", sleeve=1.05, plaster=11,
             skin=dict(skin=(0.150, 0.080, 0.050), palm=(0.430, 0.262, 0.195), red=0.30, dark=1.0, vein=0.35, freckle=0.12, wear=0.6, bed=(0.40, 0.215, 0.160), edge=(0.62, 0.52, 0.42), seed=22),
             stand=dict(at="sam", arm=(0.280, 0.277), shoulder=dict(stand=(-0.150, -0.034, 1.444), look=(-0.147, 0.004, 1.434)), pole=dict(stand=(0.10, -0.30, -1.0), look=(-0.65, 0.45, -1.0)))),
    # nobody in the game: the worked example of the guide, a woman of about seventy who has worked with her hands
    example=dict(base="female", form=dict(long=1.00, slim=0.98, thumb=1.00, size=0.97, little=0.95, bony=0.8), prints=0.45, set="stands", sleeve=0.95,
                 skin=dict(skin=(0.520, 0.345, 0.245), palm=(0.560, 0.365, 0.275), red=0.70, dark=0.0, vein=1.25, freckle=0.30, wear=0.9, age=0.85, bed=(0.58, 0.375, 0.290), edge=(0.70, 0.62, 0.48), seed=23),
                 stand=dict(at="sam", arm=(0.280, 0.277), shoulder=dict(stand=(-0.150, -0.034, 1.444), look=(-0.147, 0.004, 1.434)), pole=dict(stand=(-0.55, -0.45, -1.0), look=(-0.65, 0.45, -1.0)))))


def asked():
    """The person named on the command line."""
    if len(sys.argv) > 1 and sys.argv[1] in PEOPLE: return sys.argv[1]
    sys.exit(f"{Path(sys.argv[0]).name}: whose hands? One of {', '.join(PEOPLE)} (they stand in hands/persons.py)")
