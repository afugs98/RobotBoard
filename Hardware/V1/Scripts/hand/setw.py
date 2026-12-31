"""setw.py BOARD NET LAYER WIDTH x,y [x,y ...]: set the width of the NET segments on LAYER whose start or end is at x,y (board mm)."""
import sys
import pcbnew as p
B, net, lay, w = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
pts = [tuple(map(float, a.split(","))) for a in sys.argv[5:]]
b = p.LoadBoard(B)
L = b.GetLayerID(lay)
n = 0
for t in b.GetTracks():
    if t.Type() != p.PCB_TRACE_T or t.GetLayer() != L or t.GetNetname().split("/")[-1] != net:
        continue
    for q in (t.GetStart(), t.GetEnd()):
        if any(abs(p.ToMM(q.x) - 50 - x) < 0.02 and abs(p.ToMM(q.y) - 50 - y) < 0.02 for x, y in pts):
            print("seg %.3f mm (%.3f, %.3f)-(%.3f, %.3f) -> %.2f" % (p.ToMM(t.GetWidth()), p.ToMM(t.GetStart().x) - 50, p.ToMM(t.GetStart().y) - 50, p.ToMM(t.GetEnd().x) - 50, p.ToMM(t.GetEnd().y) - 50, w))
            t.SetWidth(p.FromMM(w)); n += 1
            break
print("set", n)
b.Save(B)
