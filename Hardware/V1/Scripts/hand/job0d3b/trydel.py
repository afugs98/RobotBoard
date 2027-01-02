# trydel.py board NET@x,y ... : for each, the NET track/via items touching (x,y) (within 0.01): remove alone, keep out
# if the unconnected count holds
import sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); mm = p.ToMM
def unc():
    b.BuildConnectivity(); return b.GetConnectivity().GetUnconnectedCount(False)
keep = []
u0 = unc(); print("unconnected", u0)
for a in sys.argv[2:]:
    net, q = a.split("@"); x, y = [float(v) for v in q.split(",")]
    def at(v): return abs(mm(v.x)-x) < 0.011 and abs(mm(v.y)-y) < 0.011
    its = [t for t in b.GetTracks() if t.GetNetname().split("/")[-1] == net and
           ((t.Type() == p.PCB_VIA_T and at(t.GetPosition())) or (t.Type() != p.PCB_VIA_T and (at(t.GetStart()) or at(t.GetEnd()))))]
    for t in its:
        keep.append(t); b.Remove(t)
        if unc() > u0:
            b.Add(t); print("kept", net, a)
        else:
            print("took out", net, "via" if t.Type() == p.PCB_VIA_T else "track", a)
b.Save(sys.argv[1]); print("unconnected", unc())
