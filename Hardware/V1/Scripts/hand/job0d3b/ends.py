# ends.py board NET x,y : what NET copper touches the point (tracks ends/bodies within half width, vias, pads)
import sys, pcbnew as p, math
b = p.LoadBoard(sys.argv[1]); net = sys.argv[2]; x, y = map(float, sys.argv[3].split(","))
P = p.VECTOR2I(p.FromMM(x), p.FromMM(y))
for t in b.GetTracks():
    if t.GetNetname().split("/")[-1] != net: continue
    if t.HitTest(P, p.FromMM(0.01)):
        s, e = t.GetStart(), t.GetEnd()
        print("hit", "via" if t.Type() == p.PCB_VIA_T else b.GetLayerName(t.GetLayer()), round(p.ToMM(s.x),4), round(p.ToMM(s.y),4), round(p.ToMM(e.x),4), round(p.ToMM(e.y),4))
for f in b.GetFootprints():
    for pd in f.Pads():
        if pd.GetNetname().split("/")[-1] == net and pd.HitTest(P):
            print("pad", f.GetReference(), pd.GetNumber())
