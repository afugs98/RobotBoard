#!/usr/bin/env python3
"""Job 0d.3 (MainBoardMerge5, 2027-01-01), hand step: add one through via, in place (KiCad's bundled Python).

    job0d3_addvia.py <board> NET x,y diameter drill      (mm)
"""
import sys

import pcbnew as p

b = p.LoadBoard(sys.argv[1])
net = [n for n in b.GetNetsByNetcode().values() if n.GetNetname().split("/")[-1] == sys.argv[2]][0]
x, y = [float(v) for v in sys.argv[3].split(",")]
v = p.PCB_VIA(b)
v.SetPosition(p.VECTOR2I(p.FromMM(x), p.FromMM(y)))
v.SetWidth(p.FromMM(float(sys.argv[4])))
v.SetDrill(p.FromMM(float(sys.argv[5])))
v.SetLayerPair(p.F_Cu, p.B_Cu)
v.SetNet(net)
b.Add(v)
b.Save(sys.argv[1])
print("%s: via (%.3f, %.3f) %s/%s" % (sys.argv[2], x, y, sys.argv[4], sys.argv[5]))
