#!/usr/bin/env python3
"""Job 0d.3 (MainBoardMerge5, 2027-01-01), hand step: trim a stub. Moves the end of NET's track at (x, y) to (nx, ny),
a point on the same track where the net's other copper joins it, so the overhang past the joint goes. In place
(KiCad's bundled Python):

    job0d3_trim.py <board> NET x,y nx,ny ...      (KiCad mm; pairs repeat)
"""
import sys

import pcbnew as p

b = p.LoadBoard(sys.argv[1])
net = sys.argv[2]
a = sys.argv[3:]
for k in range(0, len(a), 2):
    x, y = [float(v) for v in a[k].split(",")]
    nx, ny = [float(v) for v in a[k + 1].split(",")]
    n = 0
    for t in b.GetTracks():
        if t.Type() == p.PCB_VIA_T or t.GetNetname().split("/")[-1] != net:
            continue
        for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            q = get()
            if abs(p.ToMM(q.x) - x) < 0.002 and abs(p.ToMM(q.y) - y) < 0.002:
                put(p.VECTOR2I(p.FromMM(nx), p.FromMM(ny)))
                n += 1
    assert n == 1, "%s: %d track ends at (%s, %s)" % (net, n, x, y)
    print("%s: end (%.3f, %.3f) -> (%.3f, %.3f)" % (net, x, y, nx, ny))
b.Save(sys.argv[1])
