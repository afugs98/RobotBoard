import sys, json, pcbnew as p
# dump.py board x0 y0 x1 y1 out.json : copper items in a KiCad-mm box
b = p.LoadBoard(sys.argv[1]); x0, y0, x1, y1 = map(float, sys.argv[2:6])
sh = lambda n: n.split("/")[-1]
box = p.BOX2I(p.VECTOR2I(p.FromMM(x0), p.FromMM(y0)), p.VECTOR2L(p.FromMM(x1 - x0), p.FromMM(y1 - y0)))
out = []
for t in b.GetTracks():
    if not t.GetBoundingBox().Intersects(box): continue
    if t.Type() == p.PCB_VIA_T:
        q = t.GetPosition(); out.append(["via", sh(t.GetNetname()), p.ToMM(q.x), p.ToMM(q.y), p.ToMM(t.GetWidth(p.F_Cu)) / 2])
    else:
        s, e = t.GetStart(), t.GetEnd()
        out.append(["trk", sh(t.GetNetname()), b.GetLayerName(t.GetLayer()), p.ToMM(s.x), p.ToMM(s.y), p.ToMM(e.x), p.ToMM(e.y), p.ToMM(t.GetWidth())])
for f in b.GetFootprints():
    for pd in f.Pads():
        if not pd.GetBoundingBox().Intersects(box): continue
        for L in (p.F_Cu, p.B_Cu):
            if pd.IsOnLayer(L) and pd.FlashLayer(L):
                ps = pd.GetEffectivePolygon(L, p.ERROR_INSIDE)
                if ps.OutlineCount():
                    o = ps.Outline(0); pts = [(p.ToMM(o.CPoint(k).x), p.ToMM(o.CPoint(k).y)) for k in range(o.PointCount())]
                    out.append(["pad", sh(pd.GetNetname()), b.GetLayerName(L), "%s.%s" % (f.GetReference(), pd.GetNumber()), pts])
json.dump(out, open(sys.argv[6], "w"))
print(len(out))
