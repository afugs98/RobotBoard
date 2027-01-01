#!/usr/bin/env python3
"""MainBoardMerge5 step 3, hand step: take out named track segments of one net, in place (KiCad mm, KiCad's bundled
Python). Each x0,y0,x1,y1 names a segment by its end points (to 0.02 mm, either way round); every one must be found.

    rmseg.py <board> NET x0,y0,x1,y1 [...]
"""
import sys

import pcbnew as p

b = p.LoadBoard(sys.argv[1])
NET = sys.argv[2]
segs = [tuple(float(v) for v in a.split(",")) for a in sys.argv[3:]]
found = {}
for t in list(b.GetTracks()):
    if t.Type() != p.PCB_TRACE_T or t.GetNetname().split("/")[-1] != NET:
        continue
    a = (p.ToMM(t.GetStart().x), p.ToMM(t.GetStart().y), p.ToMM(t.GetEnd().x), p.ToMM(t.GetEnd().y))
    for s in segs:
        if all(abs(u - v) < 0.02 for u, v in zip(a, s)) or all(abs(u - v) < 0.02 for u, v in zip(a, s[2:] + s[:2])):
            found[s] = (b.GetLayerName(t.GetLayer()), p.ToMM(t.GetWidth()))
            b.Remove(t)
            break
miss = [s for s in segs if s not in found]
if miss:
    sys.exit("not found, board not saved: %s" % miss)
for s, (L, w) in found.items():
    print("%s %s %.2f mm (%.2f,%.2f)-(%.2f,%.2f) taken out" % (NET, L, w, *s))
b.Save(sys.argv[1])
