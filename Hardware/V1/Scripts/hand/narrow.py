#!/usr/bin/env python3
"""MainBoardMerge5 step 3, hand step: set every NET track wider than MIN mm to WIDTH mm, in place (KiCad's bundled
Python). Narrowing a track the router drew only opens its clearance, so the geometry stays legal; WIDTH must still be
at least the net's floor (check_routing WIDTH is the check).

    narrow.py <board> NET MIN WIDTH

Used for NUC_VIN's J1503.15 join: route_board found it only at 1.4 mm (w14; every narrower class ran out of its
budget on the 70 mm window), so the 1.4 mm path is drawn at 0.55 mm (the s6 class; NUC_VIN's floor is 0.40 mm).
"""
import sys

import pcbnew as p

b = p.LoadBoard(sys.argv[1])
NET, MIN, Wd = sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
n, L = 0, 0.0
for t in b.GetTracks():
    if t.Type() == p.PCB_TRACE_T and t.GetNetname().split("/")[-1] == NET and p.ToMM(t.GetWidth()) > MIN + 1e-6:
        t.SetWidth(p.FromMM(Wd))
        n += 1
        L += p.ToMM(t.GetLength())
print("%s: %d segments (%.1f mm) wider than %.2f mm set to %.2f mm" % (NET, n, L, MIN, Wd))
b.Save(sys.argv[1])
