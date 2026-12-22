"""A steel drum, light enough to be knocked about. Modelled in blender/street.py.
  SHOT=look Blender -b --factory-startup -P things/barrel.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from thing import *  # noqa
import street as S
thing("barrel")
S.barrel()
shot("look", (-1.29, -2.02, 1.14), (0, 0, 0.42), 40)
finish(parked=0)
