"""A fish crate, lid on, light enough to be knocked about. Modelled in blender/street.py.
  SHOT=look Blender -b --factory-startup -P things/crate.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from thing import *  # noqa
import street as S
thing("crate")
S.crate()
shot("look", (-0.81, -1.22, 0.67), (0, 0, 0.17), 40)
finish(parked=0)
