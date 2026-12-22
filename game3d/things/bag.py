"""A tied rubbish sack, light enough to be knocked about. Modelled in blender/street.py.
  SHOT=look Blender -b --factory-startup -P things/bag.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from thing import *  # noqa
import street as S
thing("bag")
S.bag()
shot("look", (-0.95, -1.45, 0.80), (0, 0, 0.24), 40)
finish(parked=0)
