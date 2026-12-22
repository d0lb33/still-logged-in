"""A folding café chair, light enough to be knocked about. Modelled in blender/street.py.
  SHOT=look Blender -b --factory-startup -P things/chair.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from thing import *  # noqa
import street as S
thing("chair")
S.cafe_chair("green")
shot("look", (-1.27, -1.99, 1.12), (0, 0, 0.41), 40)
finish(parked=0)
