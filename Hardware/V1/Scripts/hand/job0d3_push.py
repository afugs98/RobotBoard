#!/usr/bin/env python3
"""Job 0d.3 (MainBoardMerge5, 2027-01-01), hand step for WIDEGAP and RAILGAP spots short of 0.3 mm by a hair: push
one side's via or track away from the other. KiCad's bundled Python, in place:

    job0d3_push.py <board> [--dry] SAFE/OTHER@LAYER@x,y[@side] ...

For the pair's closest copper on LAYER within 1.5 mm of (x, y) (KiCad mm), it moves the OTHER net's via or track
(side "o", the default) or the SAFE net's (side "s") straight away from the other copper, by what the gap lacks of
0.3 mm plus 0.02 mm. A via moves with every same-net track end on it. A track moves both ends (with any same-net
track ends and via there); an end on a pad stays, so only the free end moves. A pad never moves: if the chosen
side's copper there is a pad, the other side moves. Prints each move; DRC and the gates judge the result.
"""
import math
import os
import sys

import pcbnew as p

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import rail_rule as RG  # noqa: E402

B = sys.argv[1]
DRY = "--dry" in sys.argv
b = p.LoadBoard(B)
mm, FM = p.ToMM, p.FromMM
TOL = 0.005
WANT = RG.GAP + 0.02


def pad_at(net, x, y):
    for f in b.GetFootprints():
        for pd in f.Pads():
            if RG.short(pd.GetNetname()) == net and pd.HitTest(p.VECTOR2I(FM(x), FM(y))):
                return True
    return False


def move_point(net, x, y, dx, dy, moved):
    """Move every track end and via of net at (x, y) by (dx, dy)."""
    for t in b.GetTracks():
        if RG.short(t.GetNetname()) != net:
            continue
        if t.Type() == p.PCB_VIA_T:
            q = t.GetPosition()
            if math.hypot(mm(q.x) - x, mm(q.y) - y) <= TOL and id(t) not in moved:
                t.SetPosition(p.VECTOR2I(FM(mm(q.x) + dx), FM(mm(q.y) + dy)))
                moved.add(id(t))
        else:
            for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
                q = get()
                if math.hypot(mm(q.x) - x, mm(q.y) - y) <= TOL and (id(t), get.__name__) not in moved:
                    put(p.VECTOR2I(FM(mm(q.x) + dx), FM(mm(q.y) + dy)))
                    moved.add((id(t), get.__name__))


for spec in [a for a in sys.argv[2:] if not a.startswith("--")]:
    parts = spec.split("@")
    sn, on = parts[0].split("/")
    L = {"F.Cu": p.F_Cu, "B.Cu": p.B_Cu}[parts[1]]
    x, y = [float(v) for v in parts[2].split(",")]
    side = parts[3] if len(parts) > 3 else "o"
    S = [it for it in RG.items(b, {sn}, L, False)]
    O = [it for it in RG.items(b, {on}, L, False)]
    best = None
    for si in S:
        for sg in si.segs:
            if min(math.hypot(sg[0] - x, sg[1] - y), math.hypot(sg[2] - x, sg[3] - y)) > 6:
                pass
            for oi in O:
                for og in oi.segs:
                    d, ps, po = RG._closest(sg, og)
                    if math.hypot(ps[0] - x, ps[1] - y) > 1.5:
                        continue
                    if best is None or d < best[0]:
                        best = (d, ps, po, si, oi)
    if best is None:
        print("%s: nothing within 1.5 mm" % spec)
        continue
    d, ps, po, si, oi = best
    if d >= WANT - 0.02:
        print("%s: already %.3f mm" % (spec, d))
        continue
    mv, fixed, a, c = (oi, si, po, ps) if side == "o" else (si, oi, ps, po)
    if mv.kind == "pad":
        mv, fixed, a, c = fixed, mv, c, a
    if mv.kind == "pad":
        print("%s: both sides are pads (%s, %s): can't push" % (spec, si.ref, oi.ref))
        continue
    ux, uy = a[0] - c[0], a[1] - c[1]
    n = math.hypot(ux, uy) or 1.0
    k = WANT - d
    dx, dy = ux / n * k, uy / n * k
    net = mv.net
    moved = set()
    if mv.kind == "via":
        vx, vy = mv.segs[0][0], mv.segs[0][1]
        what = "via (%.3f, %.3f)" % (vx, vy)
        if not DRY:
            move_point(net, vx, vy, dx, dy, moved)
    else:
        x0, y0, x1, y1, _ = mv.segs[0]
        ends = [(ex, ey) for ex, ey in ((x0, y0), (x1, y1)) if not pad_at(net, ex, ey)]
        what = "track (%.3f, %.3f)-(%.3f, %.3f), %d free end(s)" % (x0, y0, x1, y1, len(ends))
        if not DRY:
            for ex, ey in ends:
                move_point(net, ex, ey, dx, dy, moved)
    print("%s: gap %.3f; moved %s %s by (%.3f, %.3f)" % (spec, d, net, what, dx, dy))
if not DRY:
    b.Save(B)
