#!/usr/bin/env python3
"""Job 0d.3 (MainBoardMerge5, 2027-01-01), hand step: move track corners of one net, for a RAILGAP spot a reroute
would only make worse (a 2 mm power track). KiCad's bundled Python, in place:

    job0d3_nudge.py <board> NET@LAYER@dx,dy x,y x,y ...

Every track end of NET on LAYER at one of the points (KiCad mm, within 0.005 mm) moves by (dx, dy) mm. Fails if a
point matches no track end.
"""
import sys

import pcbnew as p

B = sys.argv[1]
b = p.LoadBoard(B)
net, lay, d = sys.argv[2].split("@")
dx, dy = [p.FromMM(float(v)) for v in d.split(",")]
pts = [tuple(float(v) for v in a.split(",")) for a in sys.argv[3:]]
tol = p.FromMM(0.005)
hit = set()
for t in b.GetTracks():
    if t.Type() == p.PCB_VIA_T or t.GetNetname().split("/")[-1] != net or b.GetLayerName(t.GetLayer()) != lay:
        continue
    for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
        q = get()
        for k, (x, y) in enumerate(pts):
            if abs(q.x - p.FromMM(x)) <= tol and abs(q.y - p.FromMM(y)) <= tol:
                put(p.VECTOR2I(q.x + dx, q.y + dy))
                hit.add(k)
                print("moved %s %s end (%.3f, %.3f)" % (net, lay, x, y))
                break
miss = [pts[k] for k in range(len(pts)) if k not in hit]
if miss:
    sys.exit("no track end at %s" % miss)
b.Save(B)
