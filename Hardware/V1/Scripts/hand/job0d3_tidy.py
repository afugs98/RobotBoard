#!/usr/bin/env python3
"""Job 0d.3 (MainBoardMerge5, 2027-01-01), hand step after job0d3_safeprune.py: the last stubs, by hand, in place.
KiCad's bundled Python:

    job0d3_tidy.py <board>

- trim: an old track the reroute joined part-way along keeps an overhang past the joint (DRC track_dangling). Its
  free end moves to the joint (the new track's end there, within 0.1 mm of the old line).
- via: a via left with tracks on one layer only (DRC via_dangling) goes; a link on that layer joins the off-centre
  track end to the via's centre, inside the via's old copper.
Fails if a named end or via isn't there. Prints the board's unconnected count before and after (must not change).
"""
import sys

import pcbnew as p

B = sys.argv[1]
b = p.LoadBoard(B)
F = p.FromMM
TRIM = [("MDDS_OE_N", "B.Cu", (151.525, 124.525), (151.925, 125.025)),
        ("K1_Q4", "F.Cu", (146.725, 124.975), (147.275, 124.525)),
        ("START_GATE", "F.Cu", (120.975, 117.675), (121.875, 118.275)),
        ("OPT_B", "F.Cu", (128.175, 141.475), (122.475, 135.875))]
VIAS = [("OPT_B", (136.125, 151.775), "B.Cu", 0.2, (135.925, 151.875)),
        ("CON_PG", (146.575, 182.125), "B.Cu", 0.2, (146.775, 182.225)),
        ("WS2_FBT", (209.275, 89.125), "B.Cu", 0.2, (209.175, 88.925))]


def unc():
    b.BuildConnectivity()
    return b.GetConnectivity().GetUnconnectedCount(False)


def at(q, xy):
    return abs(q.x - F(xy[0])) <= F(0.002) and abs(q.y - F(xy[1])) <= F(0.002)


u0 = unc()
keep = []
for net, lay, old, new in TRIM:
    n = 0
    for t in b.GetTracks():
        if t.Type() == p.PCB_VIA_T or t.GetNetname().split("/")[-1] != net or b.GetLayerName(t.GetLayer()) != lay:
            continue
        for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            if at(get(), old):
                put(p.VECTOR2I(F(new[0]), F(new[1])))
                n += 1
    if n != 1:
        sys.exit("trim %s %s: %d ends at %s" % (net, lay, n, old))
    print("trimmed %s %s: end (%.3f, %.3f) -> (%.3f, %.3f)" % (net, lay, old[0], old[1], new[0], new[1]))
for net, c, lay, w, e in VIAS:
    v = [t for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and t.GetNetname().split("/")[-1] == net
         and at(t.GetPosition(), c)]
    if len(v) != 1:
        sys.exit("via %s at %s: %d found" % (net, c, len(v)))
    k = p.PCB_TRACK(b)
    k.SetStart(p.VECTOR2I(F(e[0]), F(e[1])))
    k.SetEnd(p.VECTOR2I(F(c[0]), F(c[1])))
    k.SetWidth(F(w))
    k.SetLayer(b.GetLayerID(lay))
    k.SetNetCode(v[0].GetNetCode())
    b.Add(k)
    keep.append(v[0])
    b.Remove(v[0])
    print("via %s (%.3f, %.3f) out; %s link (%.3f, %.3f)-(%.3f, %.3f)" % (net, c[0], c[1], lay, e[0], e[1], c[0], c[1]))
u1 = unc()
print("unconnected before %d, after %d" % (u0, u1))
if u1 != u0:
    sys.exit("connection lost")
p.ZONE_FILLER(b).Fill(b.Zones())
b.Save(B)
