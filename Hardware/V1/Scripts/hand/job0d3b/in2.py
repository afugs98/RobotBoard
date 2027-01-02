# in2.py board x0 y0 x1 y1 out.json : In2.Cu zone fills (by net) and vias/THT pads in the box
import sys, json, pcbnew as p
b = p.LoadBoard(sys.argv[1]); x0, y0, x1, y1 = map(float, sys.argv[2:6]); mm = p.ToMM
out = {"polys": [], "vias": []}
L = b.GetLayerID("In2.Cu")
for z in b.Zones():
    if not z.IsOnLayer(L): continue
    fp = z.GetFilledPolysList(L)
    for i in range(fp.OutlineCount()):
        o = fp.Outline(i); pts = [(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]
        if any(x0 - 2 < x < x1 + 2 and y0 - 2 < y < y1 + 2 for x, y in pts):
            holes = []
            for h in range(fp.HoleCount(i)):
                hh = fp.Hole(i, h); holes.append([(mm(hh.CPoint(j).x), mm(hh.CPoint(j).y)) for j in range(hh.PointCount())])
            out["polys"].append({"net": z.GetNetname().split("/")[-1], "pts": pts, "holes": holes, "area": fp.Outline(i).Area() / 1e12})
for t in b.GetTracks():
    if t.Type() == p.PCB_VIA_T:
        q = t.GetPosition(); x, y = mm(q.x), mm(q.y)
        if x0 < x < x1 and y0 < y < y1: out["vias"].append((x, y, mm(t.GetWidth(p.F_Cu)) / 2, t.GetNetname().split("/")[-1]))
json.dump(out, open(sys.argv[6], "w"))
