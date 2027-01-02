# graft.py dst src NET,...: replace dst's tracks and vias of these nets with src's; save dst.
import sys, pcbnew as p
d = p.LoadBoard(sys.argv[1]); s = p.LoadBoard(sys.argv[2]); nets = set(sys.argv[3].split(","))
keep = []
def nm(t): return t.GetNetname().split("/")[-1]
for t in list(d.GetTracks()):
    if nm(t) in nets: keep.append(t); d.Remove(t)
codes = {v.GetNetname(): k for k, v in d.GetNetsByNetcode().items()}
n = 0
for t in s.GetTracks():
    if nm(t) in nets:
        u = t.Duplicate(); u.SetParent(d); d.Add(u); u.SetNet(d.FindNet(t.GetNetname())); n += 1; keep.append(u)
d.BuildConnectivity(); print("grafted", n, "unconnected", d.GetConnectivity().GetUnconnectedCount(False))
d.Save(sys.argv[1])
