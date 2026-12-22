"""A traffic cone with two white bands, light enough to be knocked about. Modelled in blender/street.py.
  SHOT=look Blender -b --factory-startup -P things/cone.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from thing import *  # noqa
import street as S
thing("cone")
S.cone()
shot("look", (-1.13, -1.75, 0.98), (0, 0, 0.34), 40)
finish(parked=0)
