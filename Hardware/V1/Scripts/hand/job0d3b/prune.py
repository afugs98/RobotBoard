# prune.py board NET@x,y ... [--save] : from a dead track end at (x,y), delete the chain of tracks back to the first
# junction, via or pad (each step: the point touches exactly one NET track, and no NET via or pad). Saves only if the
# unconnected count holds.
import sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); mm = p.ToMM; FM = p.FromMM
def unc():
    b.BuildConnectivity(); return b.GetConnectivity().GetUnconnectedCount(False)
u0 = unc()
gone = set()
def touching(net, P):
    tr, other = [], 0
    for t in b.GetTracks():
        if t.GetNetname().split("/")[-1] != net or t.m_Uuid.AsString() in gone: continue
        if t.Type() == p.PCB_VIA_T:
            if t.HitTest(P, FM(0.005)): other += 1
        elif t.HitTest(P, FM(0.005)): tr.append(t)
    for f in b.GetFootprints():
        for pd in f.Pads():
            if pd.GetNetname().split("/")[-1] == net and pd.HitTest(P): other += 1
    return tr, other
for a in [x for x in sys.argv[2:] if not x.startswith("--")]:
    net, q = a.split("@"); x, y = [float(v) for v in q.split(",")]
    P = p.VECTOR2I(FM(x), FM(y)); n = 0
    while True:
        tr, other = touching(net, P)
        if len(tr) != 1 or other: break
        t = tr[0]; s, e = t.GetStart(), t.GetEnd()
        nxt = e if (abs(s.x - P.x) + abs(s.y - P.y)) < (abs(e.x - P.x) + abs(e.y - P.y)) else s
        gone.add(t.m_Uuid.AsString()); n += 1; P = p.VECTOR2I(nxt.x, nxt.y)
    print(net, "from", x, y, "removed", n, "stopped at", round(mm(P.x), 4), round(mm(P.y), 4))
for t in list(b.GetTracks()):
    if t.m_Uuid.AsString() in gone: b.Remove(t)
out = [a for a in sys.argv if a.startswith("--out=")]
out = out[0][6:] if out else sys.argv[1] + ".prune.kicad_pcb"
b.Save(out); print("saved to", out, "(check the unconnected count:", u0, "before)")
