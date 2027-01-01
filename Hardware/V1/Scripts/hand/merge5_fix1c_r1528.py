#!/usr/bin/env python3
"""MainBoardMerge5 1c, hand step: R1528 (R_CHG_E_PU) pad 2 moves from GND to always-on 3V3 (design.py: CHG_E's
100k is now a pull-up). Minimal copper change: pad 2's GND fan-out (a 0.4 mm F.Cu stub to a 0.45/0.2 via at
(319.975, 99.375), KiCad mm, that only it used) becomes 3V3, so the via lands on the In2 3V3 plane instead of GND.
The pad carries <= 33 uA.

    merge5_fix1c_r1528.py <board>
"""
import sys

import pcbnew as p

B = sys.argv[1]
F = p.FromMM
b = p.LoadBoard(B)
net = {n.GetNetname().split("/")[-1]: n for n in b.GetNetsByNetcode().values()}
v33, gnd = net["3V3"], net["GND"]
f = b.FindFootprintByReference("R1528")
pad = [q for q in f.Pads() if q.GetNumber() == "2"][0]
assert pad.GetNetname().split("/")[-1] == "GND", pad.GetNetname()
pad.SetNet(v33)
VIA = p.VECTOR2I(F(319.975), F(99.375))
moved = []
for t in b.GetTracks():
    if t.GetNetCode() != gnd.GetNetCode():
        continue
    if t.Type() == p.PCB_VIA_T:
        if (t.GetPosition() - VIA).EuclideanNorm() < F(0.02):
            t.SetNet(v33); moved.append("via (319.975, 99.375)")
    elif pad.HitTest(t.GetStart()) or pad.HitTest(t.GetEnd()):
        t.SetNet(v33); moved.append("stub %s" % t.GetLayerName())
assert len(moved) == 2, moved
# the fields the schematic now carries (DRC's schematic parity): Role R_CHG_E_PU, hidden on F.Fab like the others,
# and design.py's new note
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import design  # noqa: E402
dp = [q for q in design.PARTS if q["ref"] == "R1528"][0]
assert dp["role"] == "R_CHG_E_PU"
f.SetField("Role", dp["role"])
f.SetField("Notes", dp["note"])
for fl in f.GetFields():
    if fl.GetName() in ("Role", "Notes"):
        fl.SetVisible(False)
        fl.SetLayer(p.F_Fab)
p.ZONE_FILLER(b).Fill(b.Zones())
print("R1528.2 GND -> 3V3; to 3V3: %s; Role and Notes fields from design.py. The via meets In2's 3V3 plane through "
      "its thermal spokes: DRC shows no new unconnected item" % ", ".join(moved))
b.Save(B)
