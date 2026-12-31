#!/usr/bin/env python3
"""MainBoardRouteSmall fixes 2, hand step: draw one net's track as a polyline (board mm), in place. KiCad's bundled
Python. DRC afterwards is the check:

    draw.py <board> NET LAYER WIDTH x0,y0 x1,y1 [x2,y2 ...] [--via=x,y,dia,drill]...

LAYER is F.Cu or B.Cu. --via adds a through via (for a hand step that needs one).
"""
import sys

import pcbnew as p

OX = OY = 50.0
B, NET, LAY, W = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
pts = [tuple(float(v) for v in a.split(",")) for a in sys.argv[5:] if not a.startswith("--")]
vias = [tuple(float(v) for v in a[6:].split(",")) for a in sys.argv[5:] if a.startswith("--via=")]
b = p.LoadBoard(B)
ni = [n for n in b.GetNetsByNetcode().values() if n.GetNetname().split("/")[-1] == NET][0]
layer = {"F.Cu": p.F_Cu, "B.Cu": p.B_Cu}[LAY]


def v(x, y):
    return p.VECTOR2I(p.FromMM(x + OX), p.FromMM(y + OY))


for a, c in zip(pts, pts[1:]):
    t = p.PCB_TRACK(b)
    t.SetStart(v(*a))
    t.SetEnd(v(*c))
    t.SetWidth(p.FromMM(W))
    t.SetLayer(layer)
    t.SetNetCode(ni.GetNetCode())
    b.Add(t)
for x, y, d, dr in vias:
    t = p.PCB_VIA(b)
    t.SetPosition(v(x, y))
    t.SetWidth(p.FromMM(d))
    t.SetDrill(p.FromMM(dr))
    t.SetLayerPair(p.F_Cu, p.B_Cu)
    t.SetViaType(p.VIATYPE_THROUGH)
    t.SetNetCode(ni.GetNetCode())
    b.Add(t)
print("%s: %d segments on %s at %.2f mm, %d vias" % (NET, max(0, len(pts) - 1), LAY, W, len(vias)))
b.Save(B)
