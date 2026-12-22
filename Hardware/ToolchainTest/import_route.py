"""Import Freerouting's .ses into the test board and save it as a new routed board.

Run with KiCad's bundled Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 import_route.py
Reads ToolchainTest.kicad_pcb + ToolchainTest.ses; writes ToolchainTest-routed.kicad_pcb (never overwrites the input).
"""
from pathlib import Path
import pcbnew as p

HERE = Path(__file__).resolve().parent
b = p.LoadBoard(str(HERE / 'ToolchainTest.kicad_pcb'))
print('tracks before:', len(b.GetTracks()))
print('SES import:', p.ImportSpecctraSES(b, str(HERE / 'ToolchainTest.ses')))
print('tracks after:', len(b.GetTracks()))
p.SaveBoard(str(HERE / 'ToolchainTest-routed.kicad_pcb'), b)
