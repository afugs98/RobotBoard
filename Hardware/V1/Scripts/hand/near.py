#!/usr/bin/env python3
"""MainBoardRouteSmall hand step (2026-12-30), KiCad's bundled Python: pads and tracks within r mm of a point (inspection).
usage: near.py <board> x y r
Keep the right .kicad_pro next to any board copy: a board loaded without it gets default netclasses."""
import pcbnew as p, sys
b = p.LoadBoard(sys.argv[1]); x0, y0, r = float(sys.argv[2]) + 50, float(sys.argv[3]) + 50, float(sys.argv[4])
for fp in b.GetFootprints():
    for pd in fp.Pads():
        q = pd.GetPosition()
        if abs(p.ToMM(q.x) - x0) < r and abs(p.ToMM(q.y) - y0) < r:
            print(fp.GetReference(), pd.GetNumber(), pd.GetNetname().split("/")[-1], round(p.ToMM(q.x)-50,2), round(p.ToMM(q.y)-50,2), round(p.ToMM(pd.GetSize().x),2), round(p.ToMM(pd.GetSize().y),2), "F" if pd.IsOnLayer(p.F_Cu) else "B")
for t in b.GetTracks():
    q = t.GetPosition() if t.Type() == p.PCB_VIA_T else t.GetStart()
    if abs(p.ToMM(q.x) - x0) < r and abs(p.ToMM(q.y) - y0) < r:
        print("  ", "via" if t.Type() == p.PCB_VIA_T else t.GetLayerName(), t.GetNetname().split("/")[-1], round(p.ToMM(t.GetWidth()),2), round(p.ToMM(q.x)-50,2), round(p.ToMM(q.y)-50,2))
