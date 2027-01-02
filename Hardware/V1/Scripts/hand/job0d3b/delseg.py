# delseg.py board NET@x0,y0@x1,y1 ... : delete NET tracks with exactly these end points (either order); save
import sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); mm = p.ToMM; keep = []
def at(v, x, y): return abs(mm(v.x) - x) < 0.021 and abs(mm(v.y) - y) < 0.021
for a in sys.argv[2:]:
    net, p0, p1 = a.split("@"); x0, y0 = map(float, p0.split(",")); x1, y1 = map(float, p1.split(","))
    hit = 0
    for t in list(b.GetTracks()):
        if t.Type() == p.PCB_VIA_T or t.GetNetname().split("/")[-1] != net: continue
        s, e = t.GetStart(), t.GetEnd()
        if (at(s, x0, y0) and at(e, x1, y1)) or (at(s, x1, y1) and at(e, x0, y0)):
            keep.append(t); b.Remove(t); hit += 1
    print(a, "deleted", hit)
b.Save(sys.argv[1])
