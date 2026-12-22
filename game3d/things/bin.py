"""A wire litter bin, light enough to be knocked about. Modelled in blender/street.py.
  SHOT=look Blender -b --factory-startup -P things/bin.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from thing import *  # noqa
import street as S
thing("bin")
S.bin_wire(0.5, 2)
shot("look", (-1.22, -1.90, 1.07), (0, 0, 0.38), 40)
finish(parked=0)
