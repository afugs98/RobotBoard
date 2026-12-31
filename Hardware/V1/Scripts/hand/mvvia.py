"""mvvia.py BOARD NET x,y nx,ny: move the NET via at x,y to nx,ny, and every NET track end at x,y with it."""
import sys
import pcbnew as p
B, net = sys.argv[1], sys.argv[2]
x, y = map(float, sys.argv[3].split(",")); nx, ny = map(float, sys.argv[4].split(","))
b = p.LoadBoard(B)
new = p.VECTOR2I(p.FromMM(nx + 50), p.FromMM(ny + 50))
at = lambda q: abs(p.ToMM(q.x) - 50 - x) < 0.02 and abs(p.ToMM(q.y) - 50 - y) < 0.02
n = 0
for t in b.GetTracks():
    if t.GetNetname().split("/")[-1] != net:
        continue
    if t.Type() == p.PCB_VIA_T:
        if at(t.GetPosition()):
            t.SetPosition(new); n += 1; print("via moved")
        continue
    if at(t.GetStart()):
        t.SetStart(new); n += 1; print("track start moved", t.GetLayerName())
    if at(t.GetEnd()):
        t.SetEnd(new); n += 1; print("track end moved", t.GetLayerName())
print("moved", n)
b.Save(B)
