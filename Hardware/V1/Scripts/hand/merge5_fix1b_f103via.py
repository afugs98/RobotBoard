#!/usr/bin/env python3
"""MainBoardMerge5 1b, hand step 13: MOTOR_BUS's via at (68.92, 139.93) (KiCad mm) touches F103's pad 2, which the
power step made the 2410 footprint's larger pad (to y 139.575): check_routing VIP (a via touching an SMD pad). The
via moves to (68.50, 140.45), 0.475 mm clear of the pad, taking the B.Cu trunk's end with it, and a 1.0 mm F.Cu
stub runs from it into the pad (both probed clear at 0.25 mm; GATE_12V runs just east, so it can't go right).

    merge5_fix1b_f103via.py <board>
"""
import sys

import pcbnew as p

B = sys.argv[1]
F = p.FromMM
b = p.LoadBoard(B)
mb = [c for c, n in b.GetNetsByNetcode().items() if n.GetNetname().split("/")[-1] == "MOTOR_BUS"][0]
VO, VN = (68.92, 139.93), p.VECTOR2I(F(68.50), F(140.45))
at = lambda q: abs(p.ToMM(q.x) - VO[0]) < 0.02 and abs(p.ToMM(q.y) - VO[1]) < 0.02
n = 0
for t in b.GetTracks():
    if t.GetNetCode() != mb:
        continue
    if t.Type() == p.PCB_VIA_T:
        if at(t.GetPosition()):
            t.SetPosition(VN); n += 1
        continue
    if at(t.GetStart()):
        t.SetStart(VN); n += 1
    if at(t.GetEnd()):
        t.SetEnd(VN); n += 1
k = p.PCB_TRACK(b)
k.SetStart(VN); k.SetEnd(p.VECTOR2I(F(68.50), F(139.20))); k.SetWidth(F(1.0)); k.SetLayer(p.F_Cu); k.SetNetCode(mb)
b.Add(k)
p.ZONE_FILLER(b).Fill(b.Zones())
b.Save(B)
print("MOTOR_BUS via (68.92, 139.93) -> (68.50, 140.45), %d items moved; F.Cu 1.0 mm stub into F103.2" % n)
