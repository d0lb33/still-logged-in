"""A folding pavement sign, light enough to be knocked about. Modelled in blender/street.py.
  SHOT=look Blender -b --factory-startup -P things/sign.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from thing import *  # noqa
import street as S
thing("sign")
S.board()
shot("look", (-1.40, -2.20, 1.25), (0, 0, 0.48), 40)
finish(parked=0)
