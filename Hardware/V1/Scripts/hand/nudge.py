#!/usr/bin/env python3
"""MainBoardRouteSmall hand step (2026-12-30), KiCad's bundled Python: move a via (and the track ends on it) by dx mm in x, for a clearance fix.
usage: nudge.py <board> x y dx NET
Keep the right .kicad_pro next to any board copy: a board loaded without it gets default netclasses."""
import pcbnew as p, sys
b = p.LoadBoard(sys.argv[1])
x0, y0, dx = p.FromMM(float(sys.argv[2]) + 50), p.FromMM(float(sys.argv[3]) + 50), p.FromMM(float(sys.argv[4]))
tol = p.FromMM(0.01); n = 0
for t in b.GetTracks():
    if t.GetNetname().split("/")[-1] != sys.argv[5]:
        continue
    if t.Type() == p.PCB_VIA_T:
        q = t.GetPosition()
        if abs(q.x - x0) < tol and abs(q.y - y0) < tol:
            t.SetPosition(p.VECTOR2I(q.x + dx, q.y)); n += 1
    else:
        for get, set_ in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            q = get()
            if abs(q.x - x0) < tol and abs(q.y - y0) < tol:
                set_(p.VECTOR2I(q.x + dx, q.y)); n += 1
print("moved", n, "items/ends"); b.Save(sys.argv[1])
