# segsnear.py board NET x y r : NET's tracks passing within r of (x, y)
import sys, math, pcbnew as p
b = p.LoadBoard(sys.argv[1]); net = sys.argv[2]; x, y, r = map(float, sys.argv[3:6]); mm = p.ToMM
for t in b.GetTracks():
    if t.GetNetname().split("/")[-1] != net: continue
    if t.Type() == p.PCB_VIA_T:
        q = t.GetPosition()
        if math.hypot(mm(q.x) - x, mm(q.y) - y) < r: print("via %.4f,%.4f d %.2f" % (mm(q.x), mm(q.y), mm(t.GetWidth(p.F_Cu))))
        continue
    ax, ay, bx, by = mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y)
    L2 = (bx - ax) ** 2 + (by - ay) ** 2; u = 0 if L2 == 0 else max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L2))
    d = math.hypot(ax + u * (bx - ax) - x, ay + u * (by - ay) - y)
    if d < r: print("%s %.4f,%.4f -> %.4f,%.4f w %.2f  d %.2f" % (t.GetLayerName(), ax, ay, bx, by, mm(t.GetWidth()), d))
