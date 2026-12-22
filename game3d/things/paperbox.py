"""A newspaper box, light enough to be knocked about. Modelled in blender/street.py.
  SHOT=look Blender -b --factory-startup -P things/paperbox.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from thing import *  # noqa
import street as S
thing("paperbox")
S.paper_box("red")
shot("look", (-1.49, -2.35, 1.34), (0, 0, 0.53), 40)
finish(parked=0)
