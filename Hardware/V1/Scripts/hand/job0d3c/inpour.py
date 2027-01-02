# inpour.py board LAYER x,y ... : which zone's stored fill covers each point on LAYER
import sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); L = b.GetLayerID(sys.argv[2])
for s in sys.argv[3:]:
    x, y = map(float, s.split(",")); v = p.VECTOR2I(p.FromMM(x), p.FromMM(y)); hit = []
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(L) and z.GetFilledPolysList(L).Contains(v):
            hit.append(z.GetNetname().split("/")[-1])
    print(s, hit or "none")
