#!/usr/bin/env python3
"""Job 0d.3 (MainBoardMerge5, 2027-01-01), hand step: take out one net's tracks and vias near RAILGAP spots on K1's
nets, before a route_board.py --only run joins the pieces again inside the RAILGAP band. KiCad's bundled Python, in
place:

    job0d3_rip.py <board> NET@x,y,r[@LAYER] ...   or   NET@box=x0,y0,x1,y1[@LAYER]

Coordinates are KiCad mm (as rail_rule prints them). Every track of NET whose centre line comes within r of (x, y)
goes, and every via of NET whose centre is within r (LAYER: F.Cu or B.Cu tracks only; vias always). Pads and zones
are never touched. A box spec takes every track of NET with an end or its middle inside the box, and every via
inside it. Prints what it took out.
"""
import math
import sys

import pcbnew as p


def seg_d(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


B = sys.argv[1]
b = p.LoadBoard(B)
mm = p.ToMM
specs = []
for spec in sys.argv[2:]:
    parts = spec.split("@")
    if parts[1].startswith("box="):
        specs.append((parts[0], ("box", [float(v) for v in parts[1][4:].split(",")]), parts[2] if len(parts) > 2 else None))
    else:
        specs.append((parts[0], [float(v) for v in parts[1].split(",")], parts[2] if len(parts) > 2 else None))


def inbox(bx, x, y):
    return bx[0] <= x <= bx[2] and bx[1] <= y <= bx[3]


gone, take = [], []
for t in list(b.GetTracks()):        # one pass, then remove (removing while walking the board breaks SWIG)
    n = t.GetNetname().split("/")[-1]
    for net, geo, lay in specs:
        if n != net:
            continue
        if geo[0] == "box":
            bx = geo[1]
            if t.Type() == p.PCB_VIA_T:
                q = t.GetPosition()
                hit = inbox(bx, mm(q.x), mm(q.y))
            else:
                s, e = t.GetStart(), t.GetEnd()
                hit = (not lay or b.GetLayerName(t.GetLayer()) == lay) and any(
                    inbox(bx, X, Y) for X, Y in ((mm(s.x), mm(s.y)), (mm(e.x), mm(e.y)),
                                                 ((mm(s.x) + mm(e.x)) / 2, (mm(s.y) + mm(e.y)) / 2)))
            if hit:
                gone.append("%s %s (box)" % (net, "via" if t.Type() == p.PCB_VIA_T else b.GetLayerName(t.GetLayer())))
                take.append(t)
                break
            continue
        x, y, r = geo
        if t.Type() == p.PCB_VIA_T:
            q = t.GetPosition()
            if math.hypot(mm(q.x) - x, mm(q.y) - y) < r:
                gone.append("%s via (%.3f, %.3f)" % (net, mm(q.x), mm(q.y)))
                take.append(t)
                break
        else:
            if lay and b.GetLayerName(t.GetLayer()) != lay:
                continue
            s, e = t.GetStart(), t.GetEnd()
            if seg_d(x, y, mm(s.x), mm(s.y), mm(e.x), mm(e.y)) < r:
                gone.append("%s %s track (%.3f, %.3f)-(%.3f, %.3f) w %.2f" % (
                    net, b.GetLayerName(t.GetLayer()), mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth())))
                take.append(t)
                break
for t in take:
    b.Remove(t)
for g in gone:
    print("took out", g)
print("%d items" % len(gone))
b.Save(B)
