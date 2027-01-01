#!/usr/bin/env python3
"""MainBoardMerge5 1b, hand step: widen one net's track segments in place, in place on the board (KiCad mm):

    widen.py <board> NET WIDTH x0,y0,x1,y1 [...]

Each x0,y0,x1,y1 names a segment by its end points (to 0.02 mm, either way round). DRC and check_routing are the
checks. Used for TRK_VIN's 0.25 mm link at (229.93, 153.72-153.97): 1.0 -> 1.4 mm (F1101's 4 A trip, in a loop).
"""
import sys

import pcbnew as p

b = p.LoadBoard(sys.argv[1])
NET, Wd = sys.argv[2], float(sys.argv[3])
segs = [tuple(float(v) for v in a.split(",")) for a in sys.argv[4:]]
n = 0
for t in b.GetTracks():
    if t.Type() != p.PCB_TRACE_T or t.GetNetname().split("/")[-1] != NET:
        continue
    a = (p.ToMM(t.GetStart().x), p.ToMM(t.GetStart().y), p.ToMM(t.GetEnd().x), p.ToMM(t.GetEnd().y))
    for s in segs:
        if all(abs(u - v) < 0.02 for u, v in zip(a, s)) or all(abs(u - v) < 0.02 for u, v in zip(a, s[2:] + s[:2])):
            print("%s %s (%.2f,%.2f)-(%.2f,%.2f): %.2f -> %.2f mm" % (NET, b.GetLayerName(t.GetLayer()), *a, p.ToMM(t.GetWidth()), Wd))
            t.SetWidth(p.FromMM(Wd))
            n += 1
print("%d segments widened" % n)
b.Save(sys.argv[1])
