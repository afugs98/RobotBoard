#!/usr/bin/env python3
"""MainBoardRouteSmall fixes 2, hand step (the lead's D: "make the SW-pin-to-inductor link a small polygon"): for
each buck switch node, a small F.Cu pour over its routed F.Cu tracks, each segment widened to W mm (default the net's
need, route_width: 0.70 mm at 2.5 A). The fill keeps the board's clearances, so it is at least the SW pin's full
width at the pin, and route_rules.width_rule takes the tracks inside it as the pour's. KiCad's bundled Python, in
place; refill the zones afterwards:

    sw_pour.py <scripts dir> <board> [NET,NET] [--w=0.70] [--box=x0,y0,x1,y1]

--box (board mm): only the F.Cu tracks with both ends inside the box (used for 3V3 at U202's output pins, whose
0.5 mm pitch can't take a 0.51 mm track: a small pour joins pins 2 and 7 to the wide trunk).

A pour made by an earlier run (same net, name SWPOUR_<net>) is replaced.
"""
import sys

SD, B = sys.argv[1], sys.argv[2]
ARGS = sys.argv[3:]          # read before sys.argv is reset for route_width's import (the nets and options were lost)
sys.path.insert(0, SD)
sys.argv = [sys.argv[0], "--board=" + B]
import pcbnew as p           # noqa: E402
import route_width as W      # noqa: E402

NETS = [a for a in ARGS if not a.startswith("--")]
NETS = NETS[0].split(",") if NETS else ["BUCK_SW", "TRK_SW", "NVB_SW", "AUX_SW"]
OPT = dict(a[2:].split("=", 1) for a in ARGS if a.startswith("--") and "=" in a)

BOX = [float(v) for v in OPT["box"].split(",")] if "box" in OPT else None
b = p.LoadBoard(B)
for name in NETS:
    full = [n for n in b.GetNetsByNetcode().values() if n.GetNetname().split("/")[-1] == name][0]
    need = float(OPT.get("w", W.ipc_w(W.NET_AMPS[name][0])))
    need = max(need, W.BASE.get(name, 0.0))
    for z in list(b.Zones()):
        if z.GetZoneName() == "SWPOUR_" + name:
            b.Delete(z)                 # (Remove left the board's track list unreadable: SwigPyObject)
    ps = p.SHAPE_POLY_SET()
    n = 0
    for t in b.GetTracks():
        if t.Type() == p.PCB_VIA_T or t.GetNetCode() != full.GetNetCode() or t.GetLayer() != p.F_Cu:
            continue
        if BOX and not all(BOX[0] <= p.ToMM(q.x) - 50 <= BOX[2] and BOX[1] <= p.ToMM(q.y) - 50 <= BOX[3]
                           for q in (t.GetStart(), t.GetEnd())):
            continue
        seg = p.SHAPE_POLY_SET()
        w = max(t.GetWidth(), p.FromMM(need))
        tt = p.PCB_TRACK(b)
        tt.SetStart(t.GetStart())
        tt.SetEnd(t.GetEnd())
        tt.SetWidth(w)
        tt.SetLayer(p.F_Cu)
        tt.TransformShapeToPolygon(seg, p.F_Cu, 0, p.FromMM(0.01), p.ERROR_INSIDE)
        ps.BooleanAdd(seg)
        n += 1
    if not n:
        print("%s: no F.Cu tracks, no pour" % name)
        continue
    ps.Simplify()
    z = p.ZONE(b)
    z.SetLayer(p.F_Cu)
    z.SetNetCode(full.GetNetCode())
    z.SetZoneName("SWPOUR_" + name)
    z.SetAssignedPriority(20)
    z.SetPadConnection(p.ZONE_CONNECTION_FULL)
    z.SetMinThickness(p.FromMM(0.2))
    z.SetLocalClearance(p.FromMM(0.2))
    z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
    z.Outline().RemoveAllContours()
    for i in range(ps.OutlineCount()):
        z.Outline().AddOutline(ps.Outline(i))
    b.Add(z)
    bb = z.GetBoundingBox()
    print("%s: pour over %d F.Cu segments at %.2f mm, %d outline(s), box (%.1f, %.1f)-(%.1f, %.1f)" % (
        name, n, need, ps.OutlineCount(), p.ToMM(bb.GetX()) - 50, p.ToMM(bb.GetY()) - 50,
        p.ToMM(bb.GetRight()) - 50, p.ToMM(bb.GetBottom()) - 50))
b.Save(B)
